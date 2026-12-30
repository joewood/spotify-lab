import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import pandas as pd

from library_review import digest, review_with_codex


class ReviewTests(unittest.TestCase):
    def test_windows_and_exclusions(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            plan = root / "plan.yaml"
            plan.write_text("- name: Test\n  options: {genre: [folk]}\n")
            frame = pd.DataFrame([
                dict(name="Song", track_uri=str(i), original_uri=None, isrc=str(i), artist="Artist",
                     artist_id="artist", artist_id_1=None, album_id="album", added_at=day)
                for i, day in enumerate(["2026-03-01", "2026-02-01", "2026-02-28",
                                         "2026-03-15", "2026-03-10", "2026-01-31"])
            ])
            frame.to_parquet(root / "mytracks.parquet")
            frame.iloc[[3]].to_parquet(root / "Noise.parquet")
            frame.iloc[[4]].to_parquet(root / "Holiday Songs.parquet")
            pd.DataFrame([dict(artist_id="artist", genres=["folk"])]).to_parquet(root / "artists.parquet")
            pd.DataFrame([dict(album_id="album", album_genres=["folk"])]).to_parquet(root / "myalbums.parquet")
            result = digest(root, plan, pd.Timestamp("2026-03-29", tz="UTC"))
            self.assertIn("Latest 28 days: 1. Previous 28 days: 2.", result)
            self.assertIn("folk | 1 | 2 | 4 | True", result)

    @patch("library_review.subprocess.run")
    def test_review_has_no_maintenance_or_spotify_environment(self, command):
        with patch.dict(os.environ, {"SPOTIPY_CLIENT_ID": "secret", "SPOTIFY_TOKEN": "secret"}):
            review_with_codex("sample summary")
        command.assert_called_once()
        args, kwargs = command.call_args
        self.assertEqual(args[0][:4], ["codex", "exec", "--sandbox", "read-only"])
        self.assertTrue(kwargs["input"].endswith("sample summary"))
        self.assertNotIn("SPOTIPY_CLIENT_ID", kwargs["env"])
        self.assertNotIn("SPOTIFY_TOKEN", kwargs["env"])
        self.assertNotIn("maintain", args[0])
