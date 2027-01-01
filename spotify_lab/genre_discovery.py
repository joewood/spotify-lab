"""Small, append-only MusicBrainz pass for daily maintenance."""
import re
import time

import pandas as pd

from .expressions import Source, evaluate
from .musicbrainz_review import Lookup
from .recordings import MAX_DURATION_GAP_MS, recording_title


def genres_for(row, records, lookup):
    if len(records) != 1:
        return set()
    record = records[0]
    credits = record.get("artist-credit") or []
    length = record.get("length")
    if (not credits or not recording_title(row.name)
            or recording_title(record.get("title")) != recording_title(row.name)
            or not isinstance(length, int) or pd.isna(row.duration_ms)
            or abs(length - row.duration_ms) > MAX_DURATION_GAP_MS):
        return set()
    artist = credits[0].get("artist") or {}
    if str(row.artist).casefold() not in {
        str(name).casefold() for name in (artist.get("name"), credits[0].get("name")) if name
    }:
        return set()
    genres = record.get("genres") or []
    minimum = 1
    if not genres and len(credits) == 1 and pd.isna(row.artist_1):
        genres = lookup.artist_genres(artist.get("id"))
        minimum = 2
    return {g["name"].casefold() for g in genres if g.get("count", 0) >= minimum}


def destination(sets, buckets, key, genres):
    """Apply the compiled genre rules to one recording, including exclusions."""
    if not genres:
        return None
    matches = {}

    def source(ref):
        if ref.kind == "genre":
            return {key} if ref.value.casefold() in genres else set()
        if ref.kind == "genre-bucket":
            return matches[ref.value]
        if ref.kind == "manual":
            return set()
        return {key} & sets.source(ref)

    for cmd in buckets:
        matches[cmd.name] = evaluate(cmd.tree, source)
    choices = [cmd.override for cmd in buckets if matches[cmd.name]]
    return choices[0] if len(choices) == 1 else None


def classify_genreless(sets, commands):
    if not any(c.name == "Genreless" and c.publish and not c.bucket for c in commands):
        return 0
    buckets = [c for c in commands if c.bucket]
    if not buckets or not all(c.override for c in buckets):
        return 0
    client = sets.spot._client
    holiday = Source("playlist", "Holiday Songs")
    assigned = Source("assigned")
    if holiday not in sets.cache or assigned not in sets.cache:
        return 0
    eligible = (sets.cache[Source("playlist", "Genreless (A)")]
                - sets.cache[assigned] - sets.cache[holiday])
    for cmd in buckets:
        eligible -= sets.cache[Source("genre-bucket", cmd.name)]
    if not eligible:
        return 0

    lookup = Lookup(client.cache_dir, genres=True)
    history = lookup.folder / "added.txt"
    previous = set(history.read_text().splitlines()) if history.exists() else set()
    pending = {}
    for row in sets.frame.loc[sets.keys.isin(eligible)].itertuples(index=False):
        code = row.isrc
        if (not isinstance(code, str) or not re.fullmatch("[A-Z]{2}[A-Z0-9]{3}[0-9]{7}", code)
                or code in previous or code in sets.spot._index.blocked
                or pd.isna(row.is_playable) or not row.is_playable):
            continue
        path = lookup.folder / (code + ".json")
        modified = path.stat().st_mtime if path.exists() else 0
        if time.time() - modified >= 30 * 86400:
            pending.setdefault(sets.spot._index.key(row.track_uri), (modified, row))

    proposals = []
    checked = 0
    for key, (_, row) in sorted(pending.items(), key=lambda item: item[1][0])[:5]:
        checked += 1
        try:
            genres = genres_for(row, lookup(row.isrc), lookup)
        except (ValueError, TypeError, KeyError, AttributeError, OSError) as exc:
            print(f"MusicBrainz genre lookup skipped: {exc}")
            break
        if lookup.error:
            print(f"MusicBrainz unavailable ({lookup.error}), pausing genre lookups")
            break
        name = destination(sets, buckets, key, genres)
        if name:
            proposals.append((name, key, row))

    if proposals:
        names = {c.override for c in buckets} | {"Holiday Songs"}
        ids = client.unchanged_playlist_ids(names)
        if not ids:
            print("Skipping genre additions because a source changed or is ambiguous")
            return 0
        with history.open("a", encoding="ascii") as log:
            for name, key, row in proposals:
                client.append_override(name, ids[name], row.track_uri)
                log.write(row.isrc + "\n")
                log.flush()
                sets.cache[Source("playlist", name)].add(key)
                sets.cache[assigned].add(key)
                print(f"MusicBrainz: {row.artist} - {row.name} -> {name}")
    print(f"MusicBrainz genres: checked {checked}, added {len(proposals)}")
    return len(proposals)
