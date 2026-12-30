"""Preserve a recording's earliest observed like across Spotify listing changes."""
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd
from pyarrow import ArrowInvalid

from .recordings import recording_title


HISTORY = "first-likes.parquet"
LINKS = "recording-links.json"
FIELDS = ["track_uri", "original_uri", "isrc", "name", "added_at"]


def like_dates(frame):
    """UTC timestamps for discovery filters. Preserve Spotify's raw added_at."""
    dates = pd.to_datetime(frame.added_at, utc=True, format="mixed", errors="coerce")
    if "first_liked_at" in frame:
        earlier = pd.to_datetime(frame.first_liked_at, utc=True, format="mixed", errors="coerce")
        dates = dates.where(earlier.isna() | (dates <= earlier), earlier)
    return dates


def _observations(frame):
    observations = frame.reindex(columns=FIELDS).copy()
    observations["added_at"] = like_dates(frame)
    return observations.dropna(subset=["track_uri", "added_at"])


def remember_links(root, uris):
    """Keep approved listing links separate from Spotify's relinking metadata."""
    path = root / LINKS
    groups = json.loads(path.read_text(encoding="utf8")) if path.exists() else []
    merged = set(uris)
    remaining = []
    for group in groups:
        if merged.intersection(group):
            merged.update(group)
        else:
            remaining.append(group)
    with NamedTemporaryFile("w", dir=root, delete=False, encoding="utf8") as tmp:
        json.dump([*remaining, sorted(merged)], tmp)
    Path(tmp.name).replace(path)


def with_first_likes(tracks, root: Path, *, save_to=None):
    """Bootstrap from earlier snapshots once, then retain aliases even after removal."""
    from .spotidf import TrackIndex

    history = root / HISTORY
    frames = [_observations(tracks)]
    if history.exists():
        frames.append(pd.read_parquet(history))
    else:
        previous = root / "mytracks.parquet"
        if save_to is not None and previous.exists():
            try:
                frames.append(_observations(pd.read_parquet(previous)))
            except ArrowInvalid:
                # A full rebuild can be used to recover a corrupt track cache.
                pass
        for path in sorted(root.glob("liked-backup-*.json")):
            backup = pd.DataFrame(json.loads(path.read_text(encoding="utf-8")))
            if not backup.empty:
                frames.append(_observations(backup))

    aliases = pd.concat(frames, ignore_index=True).sort_values("added_at")
    aliases = aliases.drop_duplicates(FIELDS[:-1], ignore_index=True)
    # A shared URI is strong evidence. A bare ISRC is not: unrelated songs
    # can carry the same code. Qualify ISRC edges with the normalized title.
    links = aliases[["track_uri", "original_uri"]].copy()
    codes = aliases.isrc.astype("string").str.strip().str.upper()
    titles = aliases.name.map(recording_title)
    valid = codes.str.fullmatch(r"[A-Z]{2}[A-Z0-9]{3}[0-9]{7}", na=False) & titles.ne("")
    links["isrc"] = (codes + "|" + titles).where(valid)
    path = root / LINKS
    if path.exists():
        groups = json.loads(path.read_text(encoding="utf8"))
        mapping = {uri: " ".join(group) for group in groups for uri in group}
        links["linked_uris"] = links.track_uri.map(mapping)
        tracks = tracks.assign(linked_uris=tracks.track_uri.map(mapping))
    index = TrackIndex(links)
    earliest = aliases.added_at.groupby(aliases.track_uri.map(index.key)).min()
    first = like_dates(tracks) if earliest.empty else tracks.track_uri.map(index.key).map(earliest)

    if save_to is not None:
        with NamedTemporaryFile(dir=save_to, delete=False) as temp:
            tmp = Path(temp.name)
        try:
            aliases.to_parquet(tmp, index=False)
            tmp.replace(save_to / HISTORY)
        finally:
            tmp.unlink(missing_ok=True)
    return tracks.assign(first_liked_at=first)
