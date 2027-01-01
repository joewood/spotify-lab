import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

import pandas as pd

from spotify_lab.expressions import LibrarySets, parse_expression
from spotify_lab.release_dates import release_dates


class ReleaseTests(TestCase):
    def test_comparison_boundaries(self):
        frame = pd.DataFrame(dict(track_uri=["a"], release_date=[pd.Timestamp("1990-01-01")],
                                  added_at=["2020-01-01"], first_liked_at=["1990-01-01"]))
        sets = LibrarySets(SimpleNamespace(_lib=frame, _index=SimpleNamespace(key=str)))
        for field in ("added", "released"):
            for op in ("<", "<=", ">", ">="):
                with self.subTest(field=field, op=op):
                    ref = parse_expression(f"{field}{op}1990-01-01")
                    self.assertEqual(sets.source(ref), {"a"} if "=" in op else set())

    def test_remaster_uses_matching_date_on_both_sides(self):
        frame = pd.DataFrame(
            [
                {
                    "name": "Song (2022 Remaster)",
                    "album": "Hits",
                    "track_uri": "a",
                    "duration_ms": 180000,
                    "isrc": "USABC2200001",
                    "release_date": pd.Timestamp("2022-04-01"),
                }
            ]
        )
        match = {"title": "Song", "first-release-date": "1984", "length": 181000}
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "musicbrainz"
            folder.mkdir()
            path = folder / "USABC2200001.json"
            for rows in (
                [],
                [match, match],
                [dict(match, title="Song (Live)")],
                [dict(match, length=220000)],
                [dict(match, **{"first-release-date": "2022"})],
            ):
                path.write_text(json.dumps(rows))
                self.assertTrue(release_dates(frame, root).equals(frame.release_date))
            path.write_text(json.dumps([match]))
            frame["recording_date"] = release_dates(frame, root)
        sets = LibrarySets(SimpleNamespace(_lib=frame, _index=SimpleNamespace(key=str)))
        self.assertEqual(sets.source(parse_expression("released < 1990-01-01")), {"a"})
        self.assertFalse(sets.source(parse_expression("released >= 1990-01-01")))
        self.assertEqual(frame.release_date.iloc[0].year, 2022)

    def test_album_remaster_budget_and_cache_only(self):
        frame = pd.DataFrame(
            [
                {
                    "name": "Song",
                    "album": "Hits (Remastered)",
                    "isrc": f"USABC220000{i}",
                    "release_date": pd.Timestamp("2022-04-01"),
                }
                for i in range(3)
            ]
        )
        with (
            TemporaryDirectory() as tmp,
            patch("spotify_lab.release_dates.Lookup.__call__") as request,
        ):
            self.assertTrue(release_dates(frame, Path(tmp)).equals(frame.release_date))
            request.assert_not_called()
            release_dates(frame, Path(tmp), budget=1)
            request.assert_called_once()
