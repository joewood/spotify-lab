"""MusicBrainz evidence and scoped cross-ISRC cleanup plans."""
import json
import re
import time
from itertools import combinations
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pandas as pd

from .recordings import MAX_DURATION_GAP_MS, recording_title


class Lookup:
    next_request = 0

    def __init__(self, root, *, genres=False):
        self.genres = genres
        self.folder = root / ("musicbrainz-genres" if genres else "musicbrainz")
        self.folder.mkdir(exist_ok=True)
        self.error = None

    def __call__(self, code):
        if not isinstance(code, str) or not re.fullmatch("[A-Z]{2}[A-Z0-9]{3}[0-9]{7}", code):
            return []
        include = "artists+genres" if self.genres else "work-rels+recording-rels"
        return self._fetch(code, f"isrc/{code}?inc={include}", "recordings")

    def artist_genres(self, mbid):
        if not isinstance(mbid, str) or not re.fullmatch(
            r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}", mbid
        ):
            return []
        return self._fetch(mbid, f"artist/{mbid}?inc=genres", "genres")

    def _fetch(self, code, query, field):
        path = self.folder / (code + ".json")
        if path.exists() and time.time() - path.stat().st_mtime < 30 * 86400:
            return json.loads(path.read_text(encoding="utf8"))
        if self.error:
            return []
        request = Request(
            f"https://musicbrainz.org/ws/2/{query}&fmt=json",
            headers={"User-Agent": "SpotifyLab/0.1.0 (personal music library manager)"},
        )
        time.sleep(max(0, self.next_request - time.monotonic()))
        Lookup.next_request = time.monotonic() + 1.1
        try:
            with urlopen(request, timeout=12) as response:
                rows = json.load(response)[field]
                if not isinstance(rows, list):
                    raise ValueError("Unexpected MusicBrainz response")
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
    r"variation\w*|transcription|adaptation|excerpt|abridged|partial|medley|cover)\b", re.IGNORECASE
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


def pair_evidence(group, lookup, *, reviewed=False):
    """A reviewed pair can use close Spotify metadata when a code is absent."""
    if len(group) != 2 or group.isrc.nunique() != 2:
        return False, "expected exactly one saved listing per code"
    titles = group.name.map(recording_title)
    if (group.artist_id.nunique() != 1 or titles.nunique() != 1 or not titles.iloc[0]
            or group.explicit.nunique() != 1 or group.explicit.isna().any()):
        return False, "different artist, title or explicit flag"
    title = titles.iloc[0]
    if VARIANT.search(title):
        return False, "possible reinterpretation"
    classical = any("classical" in tag for tags in group.genres
                    if pd.api.types.is_list_like(tags) for tag in tags)
    gap = group.duration_ms.max() - group.duration_ms.min()
    if not classical and gap > MAX_DURATION_GAP_MS:
        return False, "duration gap exceeds five seconds"
    left, right = (lookup(code) for code in group.isrc)
    result = evidence(left, right, classical, title)
    if result in {"same recording", "same classical work"}:
        return True, result
    if (reviewed and not classical and not lookup.error and (not left or not right)
            and max(len(left), len(right)) <= 1 and gap <= MAX_DURATION_GAP_MS
            and group.artist_id_1.fillna("").nunique() == 1):
        return True, "reviewed pair, matching Spotify metadata, missing MusicBrainz entry"
    return False, result


def cross_choices(library, lookup, pair=None):
    """Plan only isolated pairs. Never sweep unrelated duplicates into a scoped run."""
    from .recordings import resolve
    tracks = library.copy()
    codes = tracks.isrc.astype("string").str.upper()
    if pair:
        groups = [tracks[codes.isin(pair)]]
    else:
        groups = (g for _, g in tracks.groupby(
            [tracks.artist_id, tracks.name.map(recording_title), tracks.explicit]
        ) if len(g) > 1 and g.isrc.nunique() > 1)
    accepted, review = set(), []
    for group in groups:
        label = " / ".join(pair or sorted(group.isrc.dropna().unique()))
        if len(group) == 2:
            label += f" {group.iloc[0].artist} - {group.iloc[0]['name']}"
        ok, reason = pair_evidence(group, lookup, reviewed=bool(pair))
        if not ok:
            review.append((label, reason))
            continue
        print(f"{label}: {reason}")
        uris = frozenset(group.track_uri)
        tracks.loc[group.index, "linked_uris"] = " ".join(sorted(uris))
        accepted.add(uris)
    choices, skipped = resolve(tracks)
    scoped = [c for c in choices if frozenset(c.listings) in accepted]
    if len(scoped) != len(accepted):
        review.extend(skipped)
        review.append(("Cross-ISRC", "unresolved or overlapping group, left unchanged"))
    return tracks, scoped, review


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
