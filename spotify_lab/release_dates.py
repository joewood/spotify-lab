"""Recording dates for remasters, independent of Spotify album metadata."""

import json
import re
import time
from datetime import datetime

import pandas as pd

from .musicbrainz_review import Lookup
from .recordings import MAX_DURATION_GAP_MS

_MARK = r"\bre-?master(?:ed)?\b"
_SUFFIX = re.compile(
    r"\s*(?:[-??]|\(|\[)\s*(?:(?:\d{4}|digital(?:ly)?|hd|stereo|mono)\s+)*"
    + _MARK
    + r"(?:\s+\d{4})?[\])]?\s*$",
    re.IGNORECASE,
)


def _title(text):
    return " ".join(_SUFFIX.sub("", text).casefold().split())


def recording_date(row, records):
    fallback = row.release_date
    if len(records) != 1:
        return fallback
    match = records[0]
    if not match.get("title") or _title(row.name) != _title(match["title"]):
        return fallback
    length = match.get("length")
    if length and abs(length - row.duration_ms) > MAX_DURATION_GAP_MS:
        return fallback
    raw = match.get("first-release-date") or ""
    fmt = {4: "%Y", 7: "%Y-%m", 10: "%Y-%m-%d"}.get(len(raw))
    if not fmt:
        return fallback
    try:
        date = datetime.strptime(raw, fmt)
    except ValueError:
        return fallback
    # A partial date cannot justify moving a release earlier within that period.
    if pd.notna(fallback) and fallback.strftime(fmt) <= raw:
        return fallback
    return pd.Timestamp(date)


def release_dates(frame, root, *, budget=0):
    dates = frame.release_date.copy()
    if frame.empty:
        return dates
    marked = frame.name.str.contains(
        _MARK, case=False, na=False
    ) | frame.album.str.contains(_MARK, case=False, na=False)
    candidates = frame.loc[marked].sort_values("release_date", ascending=False)
    lookup = Lookup(root)
    pending = []
    for code, group in candidates.groupby("isrc", sort=False):
        if not re.fullmatch("[A-Z]{2}[A-Z0-9]{3}[0-9]{7}", str(code)):
            continue
        path = lookup.folder / f"{code}.json"
        modified = path.stat().st_mtime if path.exists() else 0
        pending.append((modified, code, group, path))
    for modified, code, group, path in sorted(pending, key=lambda entry: entry[0]):
        if budget and not lookup.error and time.time() - modified >= 30 * 86400:
            budget -= 1
            lookup(code)
            if lookup.error:
                print(
                    f"MusicBrainz unavailable ({lookup.error}), using cached dates and Spotify"
                )
        if not path.exists():
            continue
        records = json.loads(path.read_text(encoding="utf8"))
        for row in group.itertuples():
            dates.at[row.Index] = recording_date(row, records)
    return dates
