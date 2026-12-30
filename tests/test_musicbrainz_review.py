from email.message import Message
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch
from urllib.error import HTTPError

from spotify_lab.like_history import with_first_likes
from spotify_lab.musicbrainz_review import Lookup, cross_choices, evidence
from spotify_lab.recordings import apply_cleanup, resolve
from spotify_lab.spotidf import playlist_changes
from tests.test_batch import library


def performance(recording, work="movement"):
    return [{"id": recording, "relations": [{"type": "performance", "work": {"id": work}}]}]


class MusicBrainzTests(TestCase):
    def setUp(self):
        self.frame = library().assign(artist_id_1=None, added_at=["2020-01-01", "2026-12-30"])
        self.frame.loc[1, "isrc"] = "GBABC1234567"
        self.codes = self.frame.isrc.tolist()
        self.lookup = Mock(return_value=[], error=None)

    def test_reviewed_pair_persists_after_cleanup(self):
        frame, choices, _ = cross_choices(self.frame, self.lookup, self.codes)
        old, winner = frame.track_uri
        self.assertEqual(choices[0].keep, winner)
        self.assertEqual(choices[0].remove, (old,))
        with TemporaryDirectory() as folder:
            root = Path(folder)
            with_first_likes(frame, root, save_to=root)
            client = Mock(cache_dir=root)
            client._spotify.current_user_saved_tracks_contains.side_effect = [[True, True], [True, False]]
            apply_cleanup(client, frame, choices)
            remaining = with_first_likes(self.frame.iloc[1:], root)
            self.assertEqual(remaining.first_liked_at.iloc[0].year, 2020)
            restored = with_first_likes(self.frame, root)
            self.assertEqual(resolve(restored)[0], choices)
            existing = self.frame.iloc[[1, 1]]
            self.assertEqual(playlist_changes(restored, restored.iloc[::-1], existing), ([winner], [winner]))
            self.assertEqual(playlist_changes(remaining, remaining, existing.iloc[:1]), ([], []))

    def test_cross_code_requires_evidence_or_review(self):
        self.assertFalse(cross_choices(self.frame, self.lookup)[1])
        self.lookup.return_value = performance("a")
        self.assertEqual(len(cross_choices(self.frame, self.lookup)[1]), 1)
        self.lookup.side_effect = [performance("a"), performance("b")]
        self.assertFalse(cross_choices(self.frame, self.lookup, self.codes)[1])

    def test_pair_guards(self):
        for field, value in [("name", "Song - Remix"), ("artist_id", "other"),
                             ("duration_ms", 185001), ("explicit", True), ("popularity", 22)]:
            frame = self.frame.copy()
            frame.loc[1, field] = value
            self.assertFalse(cross_choices(frame, self.lookup, self.codes)[1], field)
        self.lookup.error = "503"
        self.assertFalse(cross_choices(self.frame, self.lookup, self.codes)[1])

    def test_performances_and_covers(self):
        a, b = performance("a"), performance("b")
        self.assertEqual(evidence(a, b, True, "Adagio"), "same classical work")
        self.assertIn("keep separate", evidence(a, b, False, "Song"))
        self.assertIn("different works", evidence(a, performance("c", "other"), True, "Adagio"))
        self.assertEqual(evidence(a, a, False, "Song"), "same recording")

    def test_ambiguous_and_remixed(self):
        a, b = performance("a"), performance("b")
        for rows in ([], a + b):
            self.assertIn("review", evidence(a, rows, True, "Adagio"))
        b[0]["relations"].append({"type": "remix"})
        self.assertIn("review", evidence(a, b, True, "Adagio"))

    @patch("spotify_lab.musicbrainz_review.urlopen")
    def test_outage_stops_requests_without_caching_failure(self, fetch):
        fetch.side_effect = HTTPError("url", 503, "busy", Message(), None)
        with TemporaryDirectory() as folder:
            lookup = Lookup(Path(folder))
            self.assertEqual(lookup("US2S72249005"), [])
            self.assertEqual(lookup("US2S72249075"), [])
            fetch.assert_called_once()
            self.assertFalse(list(lookup.folder.iterdir()))
