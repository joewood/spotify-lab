from tempfile import TemporaryDirectory
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from urllib.error import HTTPError

from musicbrainz_review import Lookup, evidence


def performance(recording, work="movement"):
    return [{"id": recording, "relations": [{"type": "performance", "work": {"id": work}}]}]


class MusicBrainzTests(TestCase):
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

    @patch("musicbrainz_review.urlopen")
    def test_outage_stops_requests_without_caching_failure(self, fetch):
        fetch.side_effect = HTTPError("url", 503, "busy", {}, None)
        with TemporaryDirectory() as folder:
            lookup = Lookup(Path(folder))
            self.assertEqual(lookup("US2S72249005"), [])
            self.assertEqual(lookup("US2S72249075"), [])
            fetch.assert_called_once()
            self.assertFalse(list(lookup.folder.iterdir()))
