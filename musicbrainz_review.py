"""Read-only evidence for saved tracks with different recording codes."""
import json
import re
import time
from itertools import combinations
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pandas as pd

from recordings import MAX_DURATION_GAP_MS, recording_title


class Lookup:
    def __init__(self, root):
        self.folder = root / "musicbrainz"
        self.folder.mkdir(exist_ok=True)
        self.next_request = 0
        self.error = None

    def __call__(self, code):
        if not isinstance(code, str) or not re.fullmatch("[A-Z]{2}[A-Z0-9]{3}[0-9]{7}", code):
            return []
        path = self.folder / (code + ".json")
        if path.exists() and time.time() - path.stat().st_mtime < 30 * 86400:
            return json.loads(path.read_text(encoding="utf8"))
        if self.error:
            return []
        request = Request(
            f"https://musicbrainz.org/ws/2/isrc/{code}?inc=work-rels+recording-rels&fmt=json",
            headers={"User-Agent": "SpotifyLab/0.1.0 (personal music library manager)"},
        )
        time.sleep(max(0, self.next_request - time.monotonic()))
        self.next_request = time.monotonic() + 1.1
        try:
            with urlopen(request, timeout=12) as response:
                rows = json.load(response)["recordings"]
        except HTTPError as exc:
            if exc.code != 404:
                self.error = str(exc)
                return []
            rows = []
        except (OSError, ValueError, KeyError) as exc:
            self.error = str(exc)
            return []
        path.write_text(json.dumps(rows), encoding="utf8")
        return rows


VARIANT = re.compile(
    r"\b(remix|mix|edit|arr|arranged|arrangement|rework\w*|reimagined|"
    r"variation\w*|transcription|adaptation|excerpt|abridged|partial|medley|cover)\b", re.I
)


def evidence(left, right, classical, title):
    if len(left) != 1 or len(right) != 1:
        return "review - missing or ambiguous recording"
    a, b = left[0], right[0]
    if a.get("id") and a["id"] == b.get("id"):
        return "same recording"
    if not classical:
        return "keep separate - different recordings"
    works = []
    for row in (a, b):
        relations = row.get("relations", [])
        labels = [title, row.get("title", ""), row.get("disambiguation", "")]
        for rel in relations:
            labels.extend([rel["type"], *rel.get("attributes", [])])
        if VARIANT.search(" ".join(labels)):
            return "review - possible reinterpretation"
        ids = [r["work"]["id"] for r in relations if r["type"] == "performance" and r.get("work")]
        if len(ids) != 1:
            return "review - missing or multiple works"
        works.append(ids[0])
    return "same classical work" if works[0] == works[1] else "keep separate - different works"


def report(tracks, root):
    lookup = Lookup(root)
    artists = root / "artists.parquet"
    genres = pd.read_parquet(artists).set_index("artist_id").genres.to_dict() if artists.exists() else {}
    groups = tracks.assign(title=tracks.name.map(recording_title)).groupby(
        ["artist_id", "title", "explicit"]
    )
    count = 0
    for (artist, title, _), group in groups:
        if not title or len(group) < 2:
            continue
        classical = any("classical" in tag for tag in genres.get(artist, []))
        for a, b in combinations(group.itertuples(), 2):
            if a.track_uri == b.track_uri or a.isrc == b.isrc:
                continue
            gap = abs(a.duration_ms - b.duration_ms)
            if not classical and gap > MAX_DURATION_GAP_MS:
                continue
            result = evidence(lookup(a.isrc), lookup(b.isrc), classical, title)
            count += 1
            print(f"{a.artist} - {a.name} | {a.isrc} / {b.isrc} | {gap/1000:.2f}s | {result}")
    print(f"Reviewed {count} candidate pairs")
    if lookup.error:
        print(f"MusicBrainz unavailable ({lookup.error}). Uncached matches remain unverified.")
