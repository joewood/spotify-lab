import unittest
from unittest.mock import Mock, patch

import pandas as pd
from spotipy.exceptions import SpotifyException

from spotify_lab.cli import main
from spotify_lab.spotidf import SpotifyClient, playlist_changes
from spotify_lab.spotilab import Spotilab


def tracks(*rows):
    return pd.DataFrame(rows, columns=["track_uri", "original_uri", "isrc"])


class PlaylistTests(unittest.TestCase):
    def setUp(self):
        self.client = SpotifyClient.__new__(SpotifyClient)
        self.api = Mock()
        self.client._spotify = self.api
        self.client._playlists_cache = [{"name": "mix", "id": "123"}]

    def test_repeated_sync(self):
        target = tracks(("us", "saved", None), ("uk", "saved", None))
        returned = tracks(("fr", "us", None))
        self.client._fetch_playlist_tracks = Mock(
            side_effect=[tracks(), returned, returned]
        )
        for _ in range(2):
            self.client.update_playlist(target, "mix", target)
        self.api.playlist_add_items.assert_called_once_with("123", ["us"], position=0)
        self.api.playlist_remove_all_occurrences_of_items.assert_not_called()

    def test_symmetric_aliases(self):
        a = tracks(("us", "original", None))
        for b in [tracks(("original", None, None)), tracks(("uk", "original", None))]:
            self.assertEqual(playlist_changes(a, a, b), ([], []))
            self.assertEqual(playlist_changes(b, b, a), ([], []))

    def test_recording_code_and_missing_values(self):
        target = tracks(("a", None, "USABC1234567"), ("b", pd.NA, None))
        old = tracks(("c", None, "usabc1234567"), ("d", "saved", float("nan")))
        self.assertEqual(playlist_changes(target, target, old), (["saved"], ["b"]))

    def test_duplicate_cleanup(self):
        target = tracks(("a", None, None))
        old = tracks(("a", "x", None), ("a", "x", None))
        self.assertEqual(playlist_changes(target, target, old), (["x"], ["a"]))
        old.loc[2] = ["a", "y", None]
        self.assertEqual(playlist_changes(target, target, old), (["x"], []))
        self.assertEqual(playlist_changes(target, target, old, False), ([], []))

    def test_filters_and_limit(self):
        lab = Spotilab.__new__(Spotilab)
        lab._client = self.client
        lab._lib = tracks(("a", "x", None), ("b", "x", None), ("c", None, None))
        for col in ["name", "genres", "album_genres", "genres_artist1"]:
            lab._lib[col] = None
        self.client._fetch_playlist_tracks = Mock(return_value=tracks(("y", "x", None)))
        self.assertEqual(
            list(lab._include_playlists(lab._lib, ["mix"]).track_uri), ["a", "b"]
        )
        self.assertEqual(
            list(lab._exclude_playlists(lab._lib, ["mix"]).track_uri), ["c"]
        )
        self.client.update_playlist = Mock()
        lab.update_playlist("mix", exclude_holiday=False, limit=2)
        self.assertEqual(
            list(
                self.client.update_playlist.call_args.kwargs["new_tracks_df"].track_uri
            ),
            ["a", "c"],
        )

    def test_batch_order(self):
        self.client._add_tracks("123", [str(i) for i in range(201)])
        calls = self.api.playlist_add_items.call_args_list
        self.assertEqual([c.kwargs["position"] for c in calls], [0, 100, 200])

    @patch("sys.argv", ["spotify-lab", "duplicates"])
    @patch("spotify_lab.cli.Spotilab")
    def test_duplicate_report_is_read_only(self, lab):
        lab.return_value._lib = pd.DataFrame(
            [
                {
                    "artist": "x",
                    "name": "a",
                    "duration_ms": 1,
                    "track_uri": "us",
                    "original_uri": "uk",
                }
            ]
        )
        with self.assertRaises(SystemExit):
            main()
        self.assertEqual(lab.return_value._client.mock_calls, [])

    def test_cache_round_trip(self):
        from tempfile import TemporaryDirectory

        api = self.api
        song = {
            "id": "us",
            "uri": "spotify:track:us",
            "name": "song",
            "album": {"id": "album", "name": "album"},
            "artists": [{"id": "artist", "name": "artist"}],
            "linked_from": {"id": "saved"},
            "external_ids": {"isrc": "GBABC1234567"},
        }
        api.current_user_saved_tracks.return_value = {
            "items": [{"track": song, "added_at": "today"}],
            "total": 1,
            "next": None,
        }
        self.client._playlists_cache[0].update(snapshot_id="one", items={"total": 2})
        other = dict(song, id="uk", uri="spotify:track:uk", linked_from=None)
        api.playlist_items.return_value = {
            "items": [{"item": other, "added_at": "today"}, {"track": None}],
            "next": None,
        }
        with (
            TemporaryDirectory() as folder,
            patch("spotify_lab.spotidf.CONFIG_ROOT", folder),
        ):
            self.client._get_library_tracks()
            self.client._fetch_playlist_tracks("mix")
            lib = self.client._get_library_tracks(cache_only=True)
            self.assertEqual(lib.original_uri.iloc[0], "spotify:track:saved")
            self.client.update_playlist(lib, "mix", lib)
            api.playlist_items.assert_called_once()
            api.playlist_add_items.assert_not_called()
            api.playlist_remove_all_occurrences_of_items.assert_not_called()

    def test_incomplete_library_restarts_from_first_page(self):
        fetch = self.api.current_user_saved_tracks
        fetch.side_effect = [
            {"total": 1, "items": [], "next": None},
            {"total": 0, "items": [], "next": None},
        ]
        self.assertEqual(self.client._saved_track_rows(), [])
        self.assertEqual(fetch.call_count, 2)

    def test_incomplete_library_preserves_cache(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        fetch = self.api.current_user_saved_tracks
        fetch.return_value = {"total": 2, "items": [], "next": None}
        with (
            TemporaryDirectory() as folder,
            patch("spotify_lab.spotidf.CONFIG_ROOT", folder),
        ):
            cache = Path(folder) / "mytracks.parquet"
            cache.write_bytes(b"previous")
            with self.assertRaisesRegex(RuntimeError, "expected 2.*received 0"):
                self.client._get_library_tracks()
            self.assertEqual(cache.read_bytes(), b"previous")
            self.assertEqual(fetch.call_count, 2)

    def test_us_market(self):
        from tempfile import TemporaryDirectory

        api = self.api
        page = {
            "items": [],
            "total": 0,
            "next": "https://api.spotify.com/v1/me/tracks?offset=50",
        }
        api.current_user_saved_tracks.return_value = page
        api.next.return_value = {"items": [], "next": None}
        api.albums.return_value = {
            "albums": [
                {
                    "id": "album",
                    "release_date": "2020",
                    "release_date_precision": "year",
                    "album_type": "album",
                    "genres": [],
                }
            ]
        }
        self.client._playlists_cache[0].update(snapshot_id="one", items={"total": 1})
        api.playlist_items.return_value = {
            "items": [],
            "next": page["next"] + "&market=GB",
        }
        with (
            TemporaryDirectory() as folder,
            patch("spotify_lab.spotidf.CONFIG_ROOT", folder),
        ):
            self.client._get_library_tracks()
            self.client._get_albums({"album"})
            self.client._fetch_playlist_tracks("mix")
        for method in (api.current_user_saved_tracks, api.albums, api.playlist_items):
            self.assertEqual(method.call_args.kwargs["market"], "US")
        self.assertEqual(api.next.call_count, 2)
        for call in api.next.call_args_list:
            self.assertEqual(call.args[0]["next"], page["next"] + "&market=US")

    def test_added_after_before_2023(self):
        from datetime import datetime

        lab = Spotilab.__new__(Spotilab)
        lab._client = Mock()
        lab._client.playlist_identifiers.return_value = set()
        lab._lib = tracks(("old", None, None), ("keep", None, None))
        lab._lib["added_at"] = ["2020-01-01T00:00:00Z", "2022-01-01T00:00:00Z"]
        for col in ["name", "genres", "album_genres", "genres_artist1"]:
            lab._lib[col] = None
        lab.update_playlist("mix", added_after=datetime(2021, 1, 1))
        selected = lab._client.update_playlist.call_args.kwargs["new_tracks_df"]
        self.assertEqual(list(selected.track_uri), ["keep"])

    def test_only_new_tracks_are_prepended(self):
        target = tracks(("new", None, None), ("keep", None, None))
        existing = tracks(("keep", None, None), ("obsolete", None, None))
        self.client._fetch_playlist_tracks = Mock(side_effect=[existing, target])
        self.client.update_playlist(target, "mix", target)
        api = self.api
        api.playlist_add_items.assert_called_once_with("123", ["new"], position=0)
        api.playlist_remove_all_occurrences_of_items.assert_called_once_with(
            "123", ["obsolete"]
        )

    def test_full_refresh_rebuilds_from_empty_cache(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        api = self.api
        song = {
            "id": "t",
            "uri": "spotify:track:t",
            "name": "song",
            "album": {"id": "a", "name": "album"},
            "artists": [{"id": "b", "name": "artist"}],
        }
        item = {"track": song, "added_at": "today"}
        api.current_user_saved_tracks.return_value = {
            "items": [item],
            "total": 1,
            "next": None,
        }
        api.albums.return_value = {
            "albums": [
                {
                    "id": "a",
                    "release_date": "2020",
                    "release_date_precision": "year",
                    "album_type": "album",
                    "genres": [],
                }
            ]
        }
        api.artists.return_value = {
            "artists": [
                {
                    "id": "b",
                    "genres": [],
                    "popularity": 1,
                    "followers": {"total": 1},
                    "uri": "spotify:artist:b",
                }
            ]
        }
        self.client._playlists_cache[0].update(snapshot_id="one", items={"total": 1})
        self.client._playlists_cache.append({"name": "later"})
        api.playlist_items.return_value = {"items": [item], "next": None}
        with (
            TemporaryDirectory() as folder,
            patch("spotify_lab.spotidf.CONFIG_ROOT", folder),
        ):
            root = Path(folder)
            for name in (
                "mytracks",
                "myalbums",
                "artists",
                "mix",
                "later",
                "unrelated",
            ):
                (root / f"{name}.parquet").write_bytes(b"stale")
            token = root / ".spotilab_token.json"
            token.write_bytes(b"login")
            self.client.full_refresh(["mix"])
            for name in ("mytracks", "myalbums", "artists", "mix"):
                self.assertEqual(len(pd.read_parquet(root / f"{name}.parquet")), 1)
            self.assertFalse((root / "later.parquet").exists())
            self.assertEqual(token.read_bytes(), b"login")
            self.assertEqual((root / "unrelated.parquet").read_bytes(), b"stale")
            api.albums.side_effect = RuntimeError("offline")
            song["id"] = "new"
            with self.assertRaisesRegex(RuntimeError, "offline"):
                self.client.full_refresh()
            self.assertEqual(
                self.client._get_library_tracks(True).track_id.iloc[0], "t"
            )

    @patch("sys.argv", ["spotify-lab", "update-cache", "--full", "--playlist", "mix"])
    @patch("spotify_lab.cli.Spotilab")
    def test_full_refresh_cli(self, lab):
        with self.assertRaises(SystemExit) as result:
            main()
        self.assertEqual(result.exception.code, 0)
        lab.return_value.full_refresh.assert_called_once_with(["mix"])

    def test_video_listing_sync(self):
        audio = tracks(("audio", None, "same"))
        video = tracks(("video", None, "same"))
        self.assertEqual(playlist_changes(video, video, audio), ([], []))
        self.assertEqual(
            playlist_changes(video, video, audio, video_uris={"video"}),
            (["audio"], ["video"]),
        )
        self.assertEqual(
            playlist_changes(video, video, video, video_uris={"video"}), ([], [])
        )
        with self.assertRaisesRegex(ValueError, "relinked"):
            playlist_changes(
                video, video, tracks(("audio", "video", "same")), video_uris={"video"}
            )

    def test_video_filter_before_limit(self):
        lab = Spotilab.__new__(Spotilab)
        lab._client = Mock()
        lab._lib = tracks(("audio", None, "same"), ("video", None, "same"))
        for col in ["name", "genres", "album_genres", "genres_artist1"]:
            lab._lib[col] = None
        lab.update_playlist("mix", exclude_holiday=False, limit=1, video_uris={"video"})
        args = lab._client.update_playlist.call_args.kwargs
        self.assertEqual(list(args["new_tracks_df"].track_uri), ["video"])
        self.assertEqual(args["video_uris"], {"video"})

    def test_video_cli(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from spotify_lab.cli import read_video_tracks

        with TemporaryDirectory() as folder, patch("spotify_lab.cli.Spotilab") as lab:
            path = Path(folder) / "videos.txt"
            track = "a" * 22
            path.write_text(
                f"https://open.spotify.com/track/{track}?si=test\n{track}\n"
            )
            with patch(
                "sys.argv",
                [
                    "spotify-lab",
                    "playlist",
                    "Videos",
                    "--video-only",
                    "--video-file",
                    str(path),
                ],
            ):
                main()
            kwargs = lab.return_value.update_playlist.call_args.kwargs
            self.assertEqual(kwargs["video_uris"], {"spotify:track:" + track})
            for invalid in ("", "not-a-track"):
                path.write_text(invalid)
                with self.assertRaises(ValueError):
                    read_video_tracks(path)

    def test_deleted_playlist_is_recreated_and_synced(self):
        target = tracks(("new", None, None))
        existing = tracks(("old", None, None))
        self.client._fetch_named_playlist = Mock(
            side_effect=[
                {"name": "mix", "id": "old-id"},
                None,
            ]
        )
        self.client._fetch_playlist_tracks = Mock(
            side_effect=[existing, tracks(), tracks()]
        )
        self.client.fetch_playlists = Mock(return_value=[])
        self.client._create_playlist = Mock(
            return_value={"name": "mix", "id": "new-id"}
        )
        self.client._delete_tracks = Mock(
            side_effect=SpotifyException(404, -1, "Resource not found")
        )
        self.client._add_tracks = Mock()

        self.client.update_playlist(target, "mix", target)

        self.client._create_playlist.assert_called_once_with(name="mix", description="")
        self.client._delete_tracks.assert_called_once_with("old-id", ["old"])
        self.client._add_tracks.assert_called_once_with("new-id", ["new"])
