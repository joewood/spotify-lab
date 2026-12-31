from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, call, patch

import pandas as pd

from spotify_lab.like_history import with_first_likes
from spotify_lab.recordings import apply_cleanup, relink_choices, resolve
from tests.test_batch import library


class RelinkTests(TestCase):
    def setUp(self):
        self.client = Mock()
        self.api = self.client._spotify
        self.frame = library().iloc[:1].copy()
        self.original = "spotify:track:" + "x" * 22
        self.playable = self.frame.track_uri.iloc[0]
        self.frame["original_uri"] = self.original
        self.frame["added_at"] = "2026-12-30T22:05:04Z"
        self.now = datetime(2026, 12, 31, tzinfo=UTC)
        self.api.track.return_value = {
            "uri": self.playable,
            "is_playable": True,
            "explicit": False,
            "external_ids": {"isrc": self.frame.isrc.iloc[0]},
        }
        self.api.current_user_saved_tracks_contains.return_value = [False, True]

    def test_preview_and_verified_swap(self):
        self.assertFalse(resolve(self.frame)[0])
        for selector in (self.original, self.playable.split(":")[-1]):
            choices, review = relink_choices(
                self.client, self.frame, selector, now=self.now
            )
            self.assertFalse(review)
            self.assertEqual(choices[0].remove, (self.original,))
            self.assertEqual(choices[0].keep, self.playable)
            self.assertFalse(choices[0].noise)
        self.api.track.assert_called_with(self.playable, market="US")
        self.api.current_user_saved_tracks_add.assert_not_called()
        self.api.current_user_saved_tracks_delete.assert_not_called()
        self.api.reset_mock()
        self.api.current_user_saved_tracks_contains.side_effect = [
            [False, True],
            [True, True],
            [True, False],
        ]
        pair = [self.playable, self.original]
        with TemporaryDirectory() as folder:
            self.client.cache_dir = root = Path(folder)
            with_first_likes(self.frame, root, save_to=root)
            apply_cleanup(self.client, self.frame, choices)
            self.assertEqual(
                self.api.method_calls,
                [
                    call.current_user_saved_tracks_contains(pair),
                    call.current_user_saved_tracks_add([self.playable]),
                    call.current_user_saved_tracks_contains(pair),
                    call.current_user_saved_tracks_delete([self.original]),
                    call.current_user_saved_tracks_contains(pair),
                ],
            )
            direct = self.frame.assign(original_uri=None, added_at="2026-12-31")
            refreshed = with_first_likes(direct, root)
            self.assertEqual(refreshed.first_liked_at.iloc[0].day, 30)
            self.assertFalse(relink_choices(self.client, refreshed)[0])

    def test_bulk_checks_every_save_before_deleting(self):
        second = self.frame.assign(
            track_uri="spotify:track:" + "y" * 22,
            original_uri="spotify:track:" + "z" * 22,
            isrc="USABC2600001",
            name="Another",
        )
        frame = pd.concat([self.frame, second], ignore_index=True)
        self.api.tracks.return_value = {
            "tracks": [
                self.api.track.return_value,
                dict(
                    self.api.track.return_value,
                    uri=second.track_uri.iloc[0],
                    external_ids={"isrc": "USABC2600001"},
                ),
            ]
        }
        check = self.api.current_user_saved_tracks_contains
        check.side_effect = [
            [False, True] * 2,
            [False, True] * 2,
            [True, True, False, True],
        ]
        choices, review = relink_choices(self.client, frame, verify=True, now=self.now)
        self.assertFalse(review)
        self.assertEqual(len(choices), 2)
        with TemporaryDirectory() as folder, self.assertRaises(RuntimeError):
            self.client.cache_dir = Path(folder)
            apply_cleanup(self.client, frame, choices)
        self.api.current_user_saved_tracks_delete.assert_not_called()

    def test_first_like_controls_noise(self):
        self.frame["first_liked_at"] = "2026-12-17"
        choices, _ = relink_choices(self.client, self.frame, now=self.now)
        self.assertTrue(choices[0].noise)
        self.api.track.assert_not_called()

    def test_skip_indirect_unavailable_or_changed_target(self):
        for change in (
            {"linked_from": {"uri": self.original}},
            {"is_playable": False},
            {"explicit": True},
            {"external_ids": {}},
            {"uri": self.original},
        ):
            with patch.dict(self.api.track.return_value, change):
                self.assertFalse(
                    relink_choices(self.client, self.frame, verify=True)[0]
                )
        self.api.current_user_saved_tracks_contains.return_value = [True, True]
        self.assertFalse(relink_choices(self.client, self.frame, verify=True)[0])

    def test_skip_groups_and_unrelated_ids(self):
        group = library()
        group.loc[0, "original_uri"] = self.original
        self.assertFalse(relink_choices(self.client, group)[0])
        self.assertFalse(relink_choices(self.client, self.frame, "z" * 22)[0])

    def test_failed_save_never_deletes_original(self):
        choices, _ = relink_choices(self.client, self.frame, verify=True, now=self.now)
        with TemporaryDirectory() as folder, self.assertRaises(RuntimeError):
            self.client.cache_dir = Path(folder)
            apply_cleanup(self.client, self.frame, choices)
        self.api.current_user_saved_tracks_delete.assert_not_called()
