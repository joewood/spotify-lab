from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

import pandas as pd

from spotify_lab.like_history import with_first_likes
from spotify_lab.spotilab import Spotilab


def song(uri, date="2026-12-30", name="Song", original=None, code="USABC1234567"):
    return {"track_uri": uri, "name": name, "added_at": date, "original_uri": original, "isrc": code}


class LikeHistoryTests(TestCase):
    def test_discovery_uses_first_like_even_if_new_listing_wins(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            old = pd.DataFrame([song("single", "2020-01-01")])
            old.to_json(root / "liked-backup-1.json", orient="records")
            tracks = pd.DataFrame([song("album"), song("single"), song("other", name="Different")])
            lab = Spotilab.__new__(Spotilab)
            lab._client = Mock()
            lab._client.playlist_identifiers.return_value = set()
            lab._batch = True
            lab._lib = with_first_likes(tracks, root)
            self.assertEqual(lab._lib.added_at.tolist(), tracks.added_at.tolist())
            lab.update_playlist("Review", added_after=pd.Timestamp("2026-12-17"))
            selected = lab._client.update_playlist.call_args.kwargs["new_tracks_df"]
            self.assertEqual(selected.track_uri.tolist(), ["other"])

    def test_relink_survives_removal_and_staged_refresh(self):
        with TemporaryDirectory() as folder, TemporaryDirectory() as stage:
            root = Path(folder)
            old = pd.DataFrame([song("old", "2020-01-01", code=None)])
            old.to_parquet(root / "mytracks.parquet")
            current = pd.DataFrame([song("playable", original="old")])
            with_first_likes(current, root, save_to=root)
            with_first_likes(current.iloc[:0], root, save_to=Path(stage))
            new = with_first_likes(pd.DataFrame([song("compilation")]), Path(stage))
            self.assertEqual(new.first_liked_at.iloc[0], pd.Timestamp("2020-01-01", tz="UTC"))
