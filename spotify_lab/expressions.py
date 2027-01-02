"""Parse and evaluate playlist set expressions without executing user code."""
import json
import operator
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import pandas as pd

from .like_history import like_dates


def parse_date(value, now=None):
    now = now or datetime.now(UTC).replace(tzinfo=None)
    if re.fullmatch(r"T-\d+M", value):
        return now - pd.DateOffset(months=int(value[2:-1]))
    if re.fullmatch(r"T-\d+", value):
        return now - timedelta(days=int(value[2:]))
    return datetime.strptime(value, "%Y-%m-%d")


@dataclass(frozen=True, order=True)
class Source:
    kind: str
    value: str = ""
    comparison: str = ""

    def __str__(self):
        if self.comparison:
            return f"{self.kind} {self.comparison} {self.value}"
        if not self.value:
            return self.kind
        value = json.dumps(self.value, ensure_ascii=False) if self.kind in NAMES else self.value
        return f"{self.kind}:{value}"


OPS = {"|": operator.or_, "-": operator.sub, "&": operator.and_}
PRIORITY = {"|": 1, "-": 2, "&": 3}
COMPARISONS = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge}
LEGACY_DATES = {"added-after": ("added", ">="), "released-before": ("released", "<"),
                "released-after": ("released", ">=")}
DURATIONS = {"min-duration_ms", "max-duration_ms"}
NAMES = {"genre", "artist", "album", "track", "playlist", "genre-bucket"}
TOKEN = re.compile(
    r'\s*([()&|-]|[<>]=?|genre-bucket|added-after|released-before|released-after|'
    r'min-duration_ms|max-duration_ms|[a-z]+|"(?:[^"\\]|\\.)*"|:|T-\d+M?|\d{4}-\d\d-\d\d|\d+(?:\.\d+)?)'
)


def parse_expression(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Missing expression")
    text = text.strip()
    tokens = []
    pos = 0
    while pos < len(text):
        match = TOKEN.match(text, pos)
        if not match:
            raise ValueError(f"Invalid expression near {text[pos:pos+32]!r}")
        tokens.append(match[1])
        pos = match.end()
    tokens.reverse()

    def pop():
        if not tokens:
            raise ValueError("Unexpected end of expression")
        return tokens.pop()

    def parse(minimum):
        kind = pop()
        if kind == "(":
            node = parse(1)
            if pop() != ")":
                raise ValueError("Expected closing parenthesis")
        elif kind in {"library", "assigned", "manual", "video"}:
            node = Source(kind)
        elif kind == "instrumentalness":
            comparison, value = pop(), pop()
            if comparison not in COMPARISONS or not re.fullmatch(r"0(?:\.\d+)?|1(?:\.0+)?", value):
                raise ValueError("Expected instrumentalness comparison with a score from 0 to 1")
            node = Source(kind, value, comparison)
        elif kind in {"added", "released"} or kind in LEGACY_DATES:
            comparison = pop()
            if kind in LEGACY_DATES and comparison == ":":
                kind, comparison = LEGACY_DATES[kind]
            elif kind in LEGACY_DATES or comparison not in COMPARISONS:
                raise ValueError(f"Invalid date comparison for {kind}")
            value = pop()
            parse_date(value)
            node = Source(kind, value, comparison)
        elif kind in NAMES | DURATIONS:
            if pop() != ":":
                raise ValueError(f"Expected ':' after {kind}")
            value = pop()
            if kind in NAMES:
                if not value.startswith('"') or not (value := json.loads(value)).strip():
                    raise ValueError(f"{kind} requires a quoted name")
            elif not value.isdigit():
                raise ValueError("Expected duration in milliseconds")
            node = Source(kind, value)
        else:
            raise ValueError(f"Unknown set {kind!r}")
        while tokens and PRIORITY.get(tokens[-1], 0) >= minimum:
            op = pop()
            node = (op, node, parse(PRIORITY[op] + 1))
        return node

    tree = parse(1)
    if tokens:
        raise ValueError(f"Unexpected token {tokens[-1]!r}")
    return tree


def dependencies(tree):
    if isinstance(tree, Source):
        return {tree}
    return dependencies(tree[1]) | dependencies(tree[2])


def evaluate(tree, source, trace=None):
    if isinstance(tree, Source):
        return source(tree)
    op, left, right = tree
    a = evaluate(left, source, trace)
    b = evaluate(right, source, trace)
    result = OPS[op](a, b)
    if trace:
        trace(f"{len(a)} {op} {right if isinstance(right, Source) else 'group'} ({len(b)}) = {len(result)}")
    return result


class LibrarySets:
    """Reuse recording sets across a batch, preserving library order at output."""

    def __init__(self, spot):
        self.spot = spot
        self.frame = spot._lib
        self.keys = self.frame.track_uri.map(spot._index.key)
        self.all = set(self.keys)
        self.cache = {Source("library"): self.all}
        self.now = datetime.now(UTC).replace(tzinfo=None)

    def source(self, ref):
        if ref in self.cache:
            return self.cache[ref]
        kind, value = ref.kind, ref.value
        frame = self.frame
        if kind in {"playlist", "genre-bucket"}:
            name = value if kind == "playlist" else "genre-bucket:" + value
            ids = self.spot._client.playlist_identifiers(name)
            mask = self.spot._index.matches(frame, ids)
        elif kind == "genre":
            mask = frame.genres.map(lambda tags: value in tags if tags else value == "NONE")
        elif kind == "artist":
            mask = frame.artist.eq(value) | frame.artist_1.eq(value)
        elif kind in {"album", "track"}:
            mask = frame["album" if kind == "album" else "name"].eq(value)
        elif kind in {"added", "released"}:
            date = parse_date(value, self.now)
            if kind == "added":
                dates = like_dates(frame)
                date = pd.Timestamp(date, tz="UTC")
            else:
                dates = frame.get("recording_date", frame.release_date)
            mask = COMPARISONS[ref.comparison](dates, date)
        elif kind == "instrumentalness":
            mask = COMPARISONS[ref.comparison](frame.instrumentalness, float(value))
        elif kind in DURATIONS:
            mask = frame.duration_ms >= int(value) if kind.startswith("min") else frame.duration_ms <= int(value)
        else:
            raise ValueError(f"Unbound source {ref}")
        self.cache[ref] = set(self.keys[mask])
        return self.cache[ref]


def run_expressions(spot, commands, read_video_tracks, explain=None, *, classify=False):
    """Compute the whole selected graph before syncing any Spotify playlist."""
    from .genre_discovery import classify_genreless
    from .batch import target

    sets = LibrarySets(spot)
    results = _compute(sets, commands, read_video_tracks, explain)
    if explain:
        return
    if classify and classify_genreless(sets, commands):
        results = _compute(sets, commands, read_video_tracks, explain)
    outputs = []
    for cmd, rows, videos in results:
        if cmd.bucket:
            spot._client.save_bucket(cmd.name, rows)
            print(f"Stored {cmd.name}: {len(sets.cache[target(cmd)])} recordings")
        elif cmd.publish:
            outputs.append((cmd, rows, videos))
    for i, (cmd, rows, videos) in enumerate(outputs, 1):
        print(f"[{i}/{len(outputs)}] Updating playlist {cmd.name}...", flush=True)
        spot._client.update_playlist(lib=spot._lib, playlist_name=target(cmd).value,
            new_tracks_df=rows, video_uris=videos, description=cmd.description)


def _compute(sets, commands, read_video_tracks, explain):
    from .batch import target

    spot = sets.spot
    outputs = []
    for cmd in commands:
        assigned = Source("assigned")
        if assigned in cmd.refs and assigned not in sets.cache:
            sets.cache[assigned] = set().union(*(sets.source(r) for r in sorted(cmd.overrides)))
        if Source("manual") in cmd.refs:
            sets.cache[Source("manual")] = sets.source(Source("playlist", cmd.override))
        videos = None
        if Source("video") in cmd.refs:
            videos = read_video_tracks(cmd.video_file)
            mask = sets.frame.track_uri.isin(videos)
            if not mask.any():
                raise ValueError(f"{cmd.name}: no video listings match this library")
            sets.cache[Source("video")] = set(sets.keys[mask])
        trace = print if cmd.name == explain else None
        try:
            selected = evaluate(cmd.tree, sets.source, trace)
        except (ValueError, KeyError) as exc:
            raise ValueError(f"{cmd.name}: {exc}") from exc
        rows = sets.frame.loc[sets.keys.isin(selected)]
        if videos is not None:
            # A video match needs the exact listing. Preserve non-video union members.
            video_keys = sets.cache[Source("video")]
            rows = rows.loc[~rows.track_uri.map(spot._index.key).isin(video_keys) | rows.track_uri.isin(videos)]
            if not selected <= video_keys:
                videos = videos | set(rows.track_uri)
        if cmd.sort:
            date = "first_liked_at" if "first_liked_at" in rows else "added_at"
            rows = rows.sort_values([cmd.sort, date], ascending=cmd.ascending, kind="stable")
        if cmd.limit:
            rows = rows.loc[~rows.track_uri.map(spot._index.key).duplicated()].head(cmd.limit)
            selected = set(rows.track_uri.map(spot._index.key))
        sets.cache[target(cmd)] = selected
        if trace:
            print(f"{cmd.name}: {len(selected)} recordings")
        outputs.append((cmd, rows, videos))
    return outputs
