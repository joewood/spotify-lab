from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

import pandas as pd
from spotipy.exceptions import SpotifyException

from spotify_lab.batch import read_plan
from spotify_lab.expressions import LibrarySets, Source, evaluate, parse_expression
from spotify_lab.spotidf import SpotifyClient, TrackIndex
from spotify_lab.spotilab import Spotilab
from tests.test_batch import library


class InstrumentalnessTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.client = SpotifyClient.__new__(SpotifyClient)
        self.client._cache_dir = Path(folder.name)
        self.fetch = Mock()
        self.client._spotify = Mock(audio_features=self.fetch)

    def test_partial_cache_and_retry(self):
        ids = {f"{i:03}" for i in range(201)}
        self.fetch.side_effect = [
            [None, {"id": "000", "instrumentalness": 0}, {"id": "001", "instrumentalness": 0.95},
             {"id": "bad", "instrumentalness": 1}, {"id": "003", "instrumentalness": 2}],
            SpotifyException(403, -1, "forbidden"),
        ]
        self.assertTrue(self.client._get_features(ids, True).empty)
        self.fetch.assert_not_called()
        result = self.client._get_features(ids, False)
        self.assertEqual(list(result.track_id), ["000", "001"])
        self.assertEqual(self.fetch.call_count, 2)
        self.assertEqual(len(self.fetch.call_args.args[0]), 100)
        self.fetch.reset_mock(side_effect=True)
        self.fetch.return_value = [{"id": "002", "instrumentalness": 0.75}]
        self.client._get_features({"000", "001", "002"}, False)
        self.fetch.assert_called_once_with(["002"])
        self.assertEqual(len(self.client._get_features(ids, True)), 3)

    def test_batch_joins_by_id(self):
        spot = Spotilab.__new__(Spotilab)
        spot._client = self.client
        spot._lib = library().assign(track_id=["one", "two"])
        self.fetch.return_value = [{"id": "two", "instrumentalness": 0.9}]
        spot.start_batch(commands=[Mock(refs={parse_expression("instrumentalness>0.8")})],
                         cache_only=False)
        self.assertTrue(pd.isna(spot._lib.instrumentalness.iloc[0]))
        self.assertEqual(spot._lib.instrumentalness.iloc[1], 0.9)

    def test_rules_at_cutoffs_and_missing_scores(self):
        frame = pd.DataFrame(dict(track_uri=list("abcdefgh"),
                                  instrumentalness=[0.8, 0.82, 0.83, None, None, 1, 1, 1],
                                  release_date=pd.Timestamp.now()))
        sets = LibrarySets(Mock(_lib=frame, _index=TrackIndex(frame)))
        for bucket in ["Eletronica", "Pop", "Other Instrumental", "Classical Music", "Easy Listening"]:
            sets.cache[Source("genre-bucket", bucket)] = set()
        sets.cache[Source("genre-bucket", "Easy Listening")] = sets.all
        sets.cache[Source("genre-bucket", "Other Instrumental")] = set("ef")
        sets.cache[Source("genre-bucket", "Classical Music")] = {"f"}
        sets.cache[Source("genre-bucket", "Movies")] = {"h"}
        sets.cache[Source("playlist", "Holiday Songs")] = {"g"}
        rules = {j["name"]: j["expression"] for j in read_plan(Path("playlists.yaml"))}
        for name, expected in [("Dinner Party", "abd"), ("New Dinner Party", "abd"),
                               ("Instrumentals", "bce")]:
            selected = evaluate(parse_expression(rules[name]), sets.source)
            self.assertEqual(selected, set(expected))
            sets.cache[Source("playlist", name + " (A)")] = selected

    def test_invalid_scores(self):
        for suffix in ["> 1.01", "< -0.1", ":0.9", "> T-6M", "> 0.9.9"]:
            with self.subTest(suffix=suffix), self.assertRaises(ValueError):
                parse_expression("instrumentalness" + suffix)
