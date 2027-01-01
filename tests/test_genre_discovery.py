import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch
from urllib.error import URLError

import pandas as pd

from spotify_lab.batch import validate
from spotify_lab.expressions import run_expressions
from spotify_lab.genre_discovery import genres_for
from spotify_lab.spotidf import SpotifyClient, TrackIndex
from tests.test_batch import library
from tests.test_expressions import rule


def recording(*tags):
    return dict(title="Song", length=180000, **{
        "artist-credit": [{"artist": {"name": "Singer"}}],
        "genres": [{"name": tag, "count": 1} for tag in tags],
    })


class DiscoveryTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.spot = Mock()
        frame = pd.concat([library().iloc[:1]] * 8, ignore_index=True)
        frame["isrc"] = [f"USABC123456{i}" for i in range(8)]
        frame["track_uri"] = ["spotify:track:" + str(i)*22 for i in range(8)]
        frame["genres"] = [[] for _ in range(8)]
        self.spot._lib = frame
        self.spot._index = TrackIndex(frame)
        self.client = client = SpotifyClient.__new__(SpotifyClient)
        self.spot._client = client
        client._cache_dir = Path(folder.name)
        client.begin_batch([], self.spot._index)
        client._batch_members = {"genre-Rock": set(), "genre-Pop": {frame.track_uri[0]},
                                 "Holiday Songs": {frame.track_uri[1]}}
        client._playlists_cache = [dict(name=n, id=n, snapshot_id="old")
                                   for n in client._batch_members]
        client.fetch_playlists = Mock(return_value=client._playlists_cache)
        client._spotify = Mock()
        client.save_bucket = Mock()
        client.update_playlist = Mock()
        self.commands = validate([
            rule("Rock", 'genre:"rock"', "Genres", override="genre-Rock"),
            rule("Pop", 'genre:"pop"', "Genres", override="genre-Pop"),
            rule("Genreless", 'library - genre-bucket:"Rock" - genre-bucket:"Pop" - playlist:"Holiday Songs"'),
        ])
        self.fetch = self.enterContext(patch("spotify_lab.musicbrainz_review.urlopen"))
        self.enterContext(patch("spotify_lab.musicbrainz_review.time.sleep"))
        self.reply(recording("rock"))

    def reply(self, *records):
        self.fetch.return_value.__enter__.return_value.read.return_value = json.dumps(
            {"recordings": records})

    def sync(self, classify=True):
        run_expressions(self.spot, self.commands, None, classify=classify)
        return list(self.client.update_playlist.call_args.kwargs["new_tracks_df"].index)

    def test_daily_only_cap_and_same_run_recalculation(self):
        self.assertEqual(self.sync(False), list(range(2, 8)))
        self.fetch.assert_not_called()
        self.assertEqual(self.sync(), [7])
        self.assertEqual(self.fetch.call_count, 5)
        self.assertEqual(self.client._spotify.playlist_add_items.call_count, 5)
        self.assertEqual(self.client._batch_members["genre-Rock"], set(self.spot._lib.track_uri[2:7]))
        self.client._batch_members["genre-Rock"].clear()
        for path in (self.client.cache_dir / "musicbrainz-genres").glob("*.json"):
            path.unlink()
        self.assertEqual(self.sync(), list(range(2, 7)))
        self.assertEqual(self.fetch.call_count, 6)

    def test_conflicts_rotate_out_and_outage_does_not_stop_sync(self):
        self.reply(recording("rock", "pop"))
        self.assertEqual(self.sync(), list(range(2, 8)))
        self.fetch.side_effect = URLError("offline")
        self.assertEqual(self.sync(), list(range(2, 8)))
        self.assertEqual(self.fetch.call_count, 6)
        self.assertIn("USABC1234567", self.fetch.call_args.args[0].full_url)
        self.client._spotify.playlist_add_items.assert_not_called()

    def test_changed_snapshot_skips_writes(self):
        self.client.fetch_playlists.return_value = [
            dict(p, snapshot_id="new") for p in self.client._playlists_cache]
        self.sync()
        self.client._spotify.playlist_add_items.assert_not_called()

    def test_recording_identity_and_artist_votes(self):
        row = next(self.spot._lib.itertuples(index=False))
        lookup = Mock()
        for records in [[], [recording(), recording()], [dict(recording(), title="Other")],
                        [dict(recording(), length=190000)], [dict(recording(), **{
                            "artist-credit": [{"artist": {"name": "Other"}}]})]]:
            self.assertFalse(genres_for(row, records, lookup))
        lookup.artist_genres.assert_not_called()
        lookup.artist_genres.return_value = [dict(name="rock", count=2), dict(name="pop", count=1)]
        self.assertEqual(genres_for(row, [recording()], lookup), {"rock"})
