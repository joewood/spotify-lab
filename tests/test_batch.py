import json
import unittest
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import pandas as pd
import yaml

from spotify_lab.batch import compile_rules, compile_sources
from spotify_lab.cli import main
from spotify_lab.recordings import (
    apply_cleanup,
    catalog_choices,
    choose_winner,
    expired_noise,
    resolve,
)
from spotify_lab.spotidf import SpotifyClient


def library():
    return pd.DataFrame(
        [
            {
                "track_uri": "spotify:track:" + letter * 22,
                "original_uri": None,
                "artist": "Singer",
                "artist_id": "artist",
                "artist_1": None,
                "name": "Song",
                "isrc": "USABC1234567",
                "album_type": "album",
                "duration_ms": 180000,
                "is_playable": True,
                "explicit": False,
                "popularity": score,
                "added_at": "2020",
                "genres": ["rock"],
                "album_genres": [],
                "genres_artist1": [],
            }
            for letter, score in [("a", 22), ("b", 81)]
        ]
    )


class BatchTests(unittest.TestCase):
    def test_committed_plan(self):
        jobs = compile_sources(Path("playlists.md"))
        buckets = yaml.safe_load(Path("genre-buckets.yaml").read_text(encoding="utf-8"))
        playlists = yaml.safe_load(Path("playlists.yaml").read_text(encoding="utf-8"))
        self.assertEqual([j for j in jobs if j["group"] == "Genres"], buckets)
        self.assertEqual([j for j in jobs if j["group"] != "Genres"], playlists)
        self.assertTrue(all(j["override"] == "genre-" + j["name"] for j in buckets))
        self.assertFalse(
            any('playlist:"Holiday Songs"' in j["expression"] for j in buckets)
        )

    def test_genre_source_does_not_overwrite_playlists(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            source = folder / "genre-buckets.md"
            source.write_text('## Genres\n### Jazz\n    genre:"jazz"\n')
            output = folder / "playlists.yaml"
            output.write_text("reviewed")
            with patch(
                "sys.argv",
                [
                    "spotify-lab",
                    "generate",
                    "--source",
                    str(source),
                    "--output",
                    str(output),
                ],
            ):
                main()
            self.assertEqual(output.read_text(), "reviewed")
            self.assertEqual(
                yaml.safe_load((folder / "genre-buckets.yaml").read_text())[0]["name"], "Jazz"
            )

    def test_local_bucket_override_and_consumer(self):
        client = SpotifyClient.__new__(SpotifyClient)
        frame = library()
        client.fetch_library_dataframe = Mock(return_value=frame)
        client._fetch_named_playlist = Mock(return_value={"id": "mix"})
        client._fetch_playlist_tracks = Mock(
            side_effect=lambda name: (
                frame.iloc[:1] if name == "genre-Jazz" else pd.DataFrame()
            )
        )
        client._spotify = Mock()
        with TemporaryDirectory() as temp:
            client._cache_dir = Path(temp)
            plan = Path(temp) / "playlists.yaml"
            plan.write_text(
                '- name: One\n  group: Mixes\n  expression: \'genre-bucket:"Jazz" - genre-bucket:"Rock"\'\n'
            )
            plan.with_name("genre-buckets.yaml").write_text(
                "- name: Rock\n  group: Genres\n  expression: 'genre:\"rock\"'\n"
                "- name: Jazz\n  group: Genres\n  override: genre-Jazz\n  expression: 'genre:\"jazz\"'\n"
            )
            with (
                patch("spotify_lab.spotilab.SpotifyClient", return_value=client),
                patch(
                    "sys.argv",
                    ["spotify-lab", "batch", "--yaml", str(plan), "--group", "Mixes"],
                ),
            ):
                main()
            self.assertEqual(
                client.bucket_path("Rock").name, "genre-bucket-Rock.parquet"
            )
            self.assertTrue(pd.read_parquet(client.bucket_path("Rock")).empty)
            self.assertEqual(
                set(pd.read_parquet(client.bucket_path("Jazz")).track_uri),
                set(frame.track_uri),
            )
            client._fetch_named_playlist.assert_called_once_with("One (A)")
            client._spotify.playlist_add_items.assert_called_once_with(
                "mix", [frame.track_uri.iloc[1]], position=0
            )

    def test_one_read_and_dependency(self):
        client = SpotifyClient.__new__(SpotifyClient)
        client.fetch_library_dataframe = Mock(return_value=library())
        client._fetch_named_playlist = Mock(return_value={"id": "mix"})
        client._fetch_playlist_tracks = Mock(return_value=pd.DataFrame())
        client._spotify = Mock()
        with TemporaryDirectory() as temp:
            source = Path(temp) / "source.md"
            source.write_text(
                '## Mixes\n### Two\n    genre:"rock" - playlist:"One (A)"\n'
                '### One\n    genre:"rock"'
            )
            argv = [
                "spotify-lab",
                "generate",
                "--source",
                str(source),
                "--output",
                str(source.with_suffix(".yaml")),
            ]
            with (
                patch("spotify_lab.spotilab.SpotifyClient") as login,
                patch("sys.argv", argv),
            ):
                main()
                login.assert_not_called()
            with (
                patch("spotify_lab.spotilab.SpotifyClient", return_value=client),
                patch("sys.argv", ["spotify-lab", "batch", "--yaml", argv[-1]]),
            ):
                main()
        client.fetch_library_dataframe.assert_called_once_with(False)
        self.assertEqual(client._fetch_playlist_tracks.call_count, 2)
        client._spotify.playlist_add_items.assert_called_once_with(
            "mix", ["spotify:track:" + "b" * 22], position=0
        )

    def test_invalid_plan_before_login(self):
        with TemporaryDirectory() as temp:
            source = Path(temp) / "source.md"
            source.write_text(
                '## Mixes\n### One\n    playlist:"Two (A)"\n### Two\n    playlist:"One (A)"'
            )
            with (
                patch("spotify_lab.spotilab.SpotifyClient") as client,
                patch("sys.argv", ["spotify-lab", "generate", "--source", str(source)]),
                self.assertRaises(ValueError),
            ):
                main()
            client.assert_not_called()

    def test_ambiguous_recordings(self):
        for key, value in [
            ("explicit", True),
            ("name", "Song (Live)"),
            ("duration_ms", 190000),
            ("is_playable", False),
        ]:
            frame = library()
            frame.loc[0, key] = value
            self.assertFalse(resolve(frame)[0])

    def test_relinked_delete_only_saved_original(self):
        frame = library()
        original = frame.loc[1, "track_uri"]
        frame.loc[1, "original_uri"] = original
        frame.loc[1, "track_uri"] = frame.loc[0, "track_uri"]
        choices, review = resolve(frame)
        self.assertFalse(review)
        client = Mock()
        api = client._spotify
        api.current_user_saved_tracks_contains.side_effect = [
            [True, True],
            [True, False],
        ]
        with TemporaryDirectory() as folder:
            client.cache_dir = Path(folder)
            apply_cleanup(client, frame, choices)
            self.assertEqual(len(list(Path(folder).glob("liked-backup-*.json"))), 1)
        api.current_user_saved_tracks_delete.assert_called_once_with([original])

    def test_changed_likes_abort(self):
        frame = library()
        client = Mock()
        client._spotify.current_user_saved_tracks_contains.return_value = [False, True]
        with TemporaryDirectory() as folder, self.assertRaises(RuntimeError):
            client.cache_dir = Path(folder)
            apply_cleanup(client, frame, resolve(frame)[0])
        client._spotify.current_user_saved_tracks_delete.assert_not_called()

    def test_catalog_promotion_and_noise_age(self):
        frame = library()
        now = datetime(2026, 12, 30, tzinfo=UTC)
        client = Mock()
        api = client._spotify
        uri = "spotify:track:" + "c" * 22
        song = {
            "uri": uri,
            "name": "Song",
            "artists": [{"id": "artist"}],
            "popularity": 99,
            "duration_ms": 180000,
            "is_playable": True,
            "album": {"album_type": "album"},
            "explicit": False,
            "external_ids": {"isrc": "USABC1234567"},
        }
        api.search.return_value = {"tracks": {"items": [song]}}
        for day, expected in [(17, False), (16, True), (1, True)]:
            frame["added_at"] = [f"2026-12-{day:02d}", "2026-12-29"]
            choices = catalog_choices(client, frame, resolve(frame)[0], now)
            self.assertEqual(choices[0].keep, uri)
            self.assertTrue(choices[0].new_like)
            self.assertEqual(choices[0].noise, expected)
        client._fetch_named_playlist.return_value = {"id": "noise"}
        client.playlist_identifiers.side_effect = [set(), {uri}]
        api.current_user_saved_tracks_contains.side_effect = [
            [False, True, True],
            [True, True, True],
            [True, False, False],
        ]
        with TemporaryDirectory() as folder:
            client.cache_dir = Path(folder)
            apply_cleanup(client, frame, choices)
            links = json.loads((Path(folder) / "recording-links.json").read_text())
            self.assertTrue(
                any({uri, *frame.track_uri}.issubset(set(group)) for group in links)
            )
        client._add_tracks.assert_called_once()
        api.current_user_saved_tracks_add.assert_called_once_with([uri])
        api.current_user_saved_tracks_delete.assert_called_once_with(
            list(frame.track_uri)
        )

    def test_expire_only_entirely_old_noise_entries(self):
        frame = pd.DataFrame(
            {
                "track_uri": ["old", "repeat", "repeat", "exact", "unknown"],
                "original_uri": ["stored", None, None, None, None],
                "added_at": [
                    "2024-02-20",
                    "2020-01-01",
                    "2025-12-31",
                    "2025-12-30",
                    None,
                ],
            }
        )
        self.assertEqual(
            expired_noise(frame, datetime(2026, 12, 30, tzinfo=UTC)), ["stored"]
        )

    def test_promote_once_and_accept_spotify_relink(self):
        from spotify_lab.spotidf import playlist_changes

        frame = library()
        primary = frame.iloc[[1]]
        existing = frame.iloc[[0]].copy()
        pref = {frame.track_uri.iloc[1]}
        self.assertEqual(
            playlist_changes(frame, primary, existing, preferred_uris=pref),
            ([frame.track_uri.iloc[0]], list(pref)),
        )
        existing["original_uri"] = frame.track_uri.iloc[1]
        self.assertEqual(
            playlist_changes(frame, primary, existing, preferred_uris=pref), ([], [])
        )

    def test_ambiguous_cli_uses_cache_only(self):
        import contextlib
        import io

        frame = library()
        frame["album"] = ["First", "Second"]
        frame.loc[0, "duration_ms"] = 185001
        frame.loc[1, "name"] = "Other version"
        output = io.StringIO()
        with (
            TemporaryDirectory() as folder,
            patch("spotify_lab.spotidf.CONFIG_ROOT", folder),
            patch(
                "spotify_lab.spotidf.SpotifyClient.__init__",
                side_effect=AssertionError("Unexpected login"),
            ),
            patch("sys.argv", ["spotify-lab", "duplicates", "--ambiguous"]),
        ):
            frame.to_parquet(Path(folder) / "mytracks.parquet")
            with contextlib.redirect_stdout(output):
                main()
        for value in [
            "Ambiguous groups: 1",
            "different titles",
            "duration gap 5.001s",
            "First",
            "Second",
            *frame.track_uri,
        ]:
            self.assertIn(value, output.getvalue())

    def test_credit_and_duration_boundary(self):
        frame = library()
        frame["name"] = [
            "Crockett's Theme",
            "Crockett\u2019s Theme - From \u201cMiami Vice II\u201d Soundtrack",
        ]
        frame.loc[1, "duration_ms"] = 185000
        self.assertEqual(len(resolve(frame)[0]), 1)
        frame.loc[1, "duration_ms"] = 185001
        self.assertTrue(resolve(frame)[0])
        frame.loc[0, "popularity"] = 99
        self.assertFalse(resolve(frame)[0])

    def test_version_labels_survive_soundtrack_normalization(self):
        from spotify_lab.recordings import recording_title

        for suffix in [
            ' (From "Film")',
            " [Original Motion Picture Soundtrack]",
            " - Film OST",
        ]:
            self.assertEqual(recording_title("Song" + suffix), "song")
        for suffix in [
            " - Live",
            " (Soundtrack Remix)",
            " - Radio Edit",
            ' - Live (From "Film")',
        ]:
            self.assertNotEqual(recording_title("Song" + suffix), "song")

    def test_artist_conflict_uses_popularity_and_is_pure(self):
        frame = library()
        frame.loc[0, "artist_id"] = "other"
        before = frame.copy()
        expected = (frame.track_uri.iloc[1], "highest popularity")
        self.assertEqual(choose_winner(frame), expected)
        self.assertEqual(choose_winner(frame.iloc[::-1]), expected)
        pd.testing.assert_frame_equal(frame, before)
        frame["popularity"] = 10
        self.assertIsNone(choose_winner(frame)[0])

    def test_different_songs_stay_separate(self):
        frame = library()
        frame.loc[1, ["name", "artist_id", "duration_ms"]] = [
            "Other",
            "someone",
            300000,
        ]
        self.assertIsNone(choose_winner(frame)[0])

    def test_cross_code_group_needs_shared_listing(self):
        frame = library()
        frame.loc[1, "isrc"] = "GBABC1234567"
        self.assertIsNone(choose_winner(frame)[0])
        frame.loc[0, "original_uri"] = frame.loc[0, "track_uri"]
        frame.loc[0, "track_uri"] = frame.loc[1, "track_uri"]
        choices, review = resolve(frame)
        self.assertFalse(review)
        self.assertEqual(choices[0].keep, frame.loc[1, "track_uri"])
        self.assertEqual(choices[0].remove, (frame.loc[0, "original_uri"],))

    def test_longer_needs_a_strict_lead(self):
        frame = library()
        frame.loc[1, "duration_ms"] = 230000
        self.assertEqual(choose_winner(frame)[0], frame.track_uri.iloc[1])
        for score in [1, 22, None]:
            frame.loc[1, "popularity"] = score
            self.assertIsNone(choose_winner(frame)[0])

    def test_catalog_cannot_replace_long_winner_with_shorter_hit(self):
        frame = library()
        frame["added_at"] = "2020-01-01"
        frame.loc[1, "duration_ms"] = 210000
        client = Mock()
        song = {
            "uri": "spotify:track:" + "c" * 22,
            "name": "Song",
            "artists": [{"id": "other"}],
            "popularity": 99,
            "explicit": False,
            "duration_ms": 180000,
            "is_playable": True,
            "album": {"album_type": "album"},
            "external_ids": {"isrc": "USABC1234567"},
        }
        client._spotify.search.return_value = {"tracks": {"items": [song]}}
        choices, _ = resolve(frame)
        self.assertEqual(
            catalog_choices(client, frame, choices)[0].keep, frame.track_uri.iloc[1]
        )
        song["duration_ms"] = 211000
        self.assertEqual(catalog_choices(client, frame, choices)[0].keep, song["uri"])

    def test_maintenance_consumes_reviewed_yaml_without_regeneration(self):
        with TemporaryDirectory() as folder:
            plan = Path(folder) / "reviewed.yaml"
            data = "- name: Mix\n  group: Test\n  description: Reviewed text\n  expression: 'genre:\"rock\"'\n"
            plan.write_text(data)
            with (
                patch("spotify_lab.cli.Spotilab") as lab,
                patch("spotify_lab.batch.compile_rules") as compile_mock,
                patch("sys.argv", ["spotify-lab", "maintain", "--yaml", str(plan)]),
            ):
                main()
                compile_mock.assert_not_called()
                lab.return_value.maintain.assert_called_once()
                self.assertEqual(
                    lab.return_value._client.update_playlist.call_args.kwargs[
                        "description"
                    ],
                    "Reviewed text",
                )
            self.assertEqual(plan.read_text(), data)

    def test_only_fill_confirmed_blank_descriptions(self):
        for cached, live, should_write in [
            ("", {"description": ""}, True),
            (None, {"description": None}, True),
            ("  ", {"description": "  "}, True),
            ("Generated Mix", {"description": ""}, False),
            ("My own description", {"description": ""}, False),
            ("", {"description": "Just edited"}, False),
            ("", {"id": "x"}, False),
        ]:
            with self.subTest(cached=cached, live=live):
                client = SpotifyClient.__new__(SpotifyClient)
                client._spotify = Mock()
                client._spotify.playlist.return_value = live
                client._playlists_cache = [
                    {"name": "Mix", "id": "x", "description": cached}
                ]
                client._fetch_playlist_tracks = Mock(return_value=library().head(1))
                for _ in range(2):
                    client.update_playlist(
                        library(), "Mix", library().head(1), description="Draft"
                    )
                write = client._spotify.playlist_change_details
                if should_write:
                    write.assert_called_once_with("x", description="Draft")
                else:
                    write.assert_not_called()
                client._spotify.playlist_add_items.assert_not_called()
                client._spotify.playlist_remove_all_occurrences_of_items.assert_not_called()

    def test_creation_uses_description_once(self):
        client = SpotifyClient.__new__(SpotifyClient)
        client._spotify = Mock()
        client._playlists_cache = []
        client._create_playlist = Mock(return_value={"id": "x"})
        client._fetch_playlist_tracks = Mock(return_value=library().head(1))
        client.update_playlist(library(), "Mix", library().head(1), description="Draft")
        client._create_playlist.assert_called_once_with(name="Mix", description="Draft")
        client._spotify.playlist_change_details.assert_not_called()

    def test_rolling_calendar_months(self):
        from spotify_lab.expressions import parse_date as parse

        self.assertEqual(parse("T-6M", datetime(2026, 12, 30)), datetime(2026, 6, 30))
        self.assertEqual(
            parse("T-6M", datetime(2024, 8, 31, 12)), datetime(2024, 2, 29, 12)
        )
        self.assertEqual(parse("T-6M", datetime(2025, 8, 31)), datetime(2025, 2, 28))
        self.assertEqual(parse("T-13", datetime(2026, 1, 2)), datetime(2025, 12, 20))

    def test_first_paragraph_only(self):
        jobs = compile_rules("""## Recent
### First

A wrapped description
with a colon: and a | pipe.

This note stays local.
    genre:"jazz"

### Second

    genre:"rock"

Local note only.
### Third
Older format

    genre:"pop"
""")
        self.assertEqual(
            [j["description"] for j in jobs],
            ["A wrapped description with a colon: and a | pipe.", None, "Older format"],
        )
        self.assertEqual(jobs[0]["expression"], 'genre:"jazz"')

    def test_reject_two_description_sources(self):
        with self.assertRaises(ValueError):
            compile_rules(
                "## Group\n### Title\nParagraph\n- description: Second\n- genre: jazz"
            )

    def test_release_metadata_never_decides_the_winner(self):
        frame = library()
        frame["added_at"] = ["2020", "2021"]
        for release in ("single", "compilation", "album"):
            with self.subTest(release=release):
                frame["album_type"] = [release, "album"]
                frame["album"] = ["Greatest Hits", "Original Release"]
                frame["popularity"] = [50, 50]
                self.assertEqual(resolve(frame)[0][0].keep, frame.track_uri.iloc[0])
                frame["popularity"] = [51, 50]
                self.assertEqual(choose_winner(frame)[0], frame.track_uri.iloc[0])
