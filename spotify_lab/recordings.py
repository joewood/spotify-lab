"""Choose among saved releases. Only remove distinct, verified saved IDs."""

import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from itertools import batched

import pandas as pd

MAX_DURATION_GAP_MS = 5_000
_CREDIT = re.compile(
    r"(?:\s+[-\u2013\u2014]\s+(.+)|\s*\(([^()]+)\)|\s*\[([^\[\]]+)\])$"
)
_VERSION = re.compile(
    r"\b(live|remix|mix|edit|version|demo|acoustic|instrumental|extended|alternate)\b"
)


def recording_title(title):
    """Ignore a trailing film credit without changing the displayed track name."""
    if not isinstance(title, str):
        return ""
    text = " ".join(
        title.casefold()
        .translate(str.maketrans("\u2018\u2019\u201c\u201d", "''\"\""))
        .split()
    )
    match = _CREDIT.search(text)
    if match and match.start() > 0:
        credit = next(part for part in match.groups() if part)
        if not _VERSION.search(credit) and (
            re.fullmatch(r'from (?:the )?"[^"]+"', credit)
            or re.search(r"\b(?:soundtrack|ost|motion picture|film score)\b", credit)
        ):
            return text[: match.start()].strip()
    return text


@dataclass(frozen=True)
class Choice:
    code: str
    label: str
    playable: str
    keep: str
    remove: tuple[str, ...]
    listings: tuple[str, ...]
    new_like: bool = False
    noise: bool = False


def saved_uri(row):
    original = getattr(row, "original_uri", None)
    return original if isinstance(original, str) and original else row.track_uri


def choose_winner(group: pd.DataFrame) -> tuple[str | None, str]:
    """Return a playable URI and explanation using only the supplied metadata."""
    if group.empty:
        return None, "no candidates"
    reasons = []
    codes = group.isrc.astype("string").str.strip().str.upper()
    if not codes.str.fullmatch(r"[A-Z]{2}[A-Z0-9]{3}[0-9]{7}", na=False).all():
        reasons.append("invalid ISRC")
    if not group.track_uri.str.fullmatch(
        r"spotify:track:[A-Za-z0-9]{22}", na=False
    ).all():
        reasons.append("invalid playable URI")
    if group.artist_id.isna().any():
        reasons.append("missing artist IDs")
    if (
        "explicit" not in group
        or group.explicit.isna().any()
        or group.explicit.nunique() != 1
    ):
        reasons.append("different or missing explicit flags")
    if (
        "is_playable" not in group
        or group.is_playable.isna().any()
        or not group.is_playable.all()
    ):
        reasons.append("unplayable or unknown availability")

    # Different credits and titles can refer to exactly the same Spotify listing.
    # Across distinct URIs, require a matching title for every ISRC link.
    titles = group.name.map(recording_title)
    if not titles.all():
        reasons.append("missing title")
    for _, part in group.groupby(codes):
        if (
            part.track_uri.nunique() > 1
            and part.name.map(recording_title).nunique() > 1
        ):
            reasons.append("different titles")
            break
    if codes.nunique() > 1:
        from .spotidf import TrackIndex

        index = TrackIndex(group.drop(columns=["original_uri"], errors="ignore"))
        if group.track_uri.map(index.key).nunique() != 1:
            reasons.append("unlinked ISRCs")
        if (
            "linked_uris" in group
            and group.linked_uris.notna().any()
            and (titles.nunique() != 1 or group.artist_id.nunique() != 1)
        ):
            reasons.append("linked listings disagree on artist or title")

    scores = pd.to_numeric(
        group.get("popularity", pd.Series(index=group.index, dtype=float)),
        errors="coerce",
    )
    leaders = scores.eq(scores.max()).fillna(False)
    decisive = scores.notna().all() and leaders.sum() == 1
    conflict = group.artist_id.nunique() > 1 or codes.nunique() > 1
    if conflict and not decisive:
        reasons.append("artist or ISRC conflict without a clear popularity winner")

    long_gap = False
    if group.duration_ms.isna().any() or group.duration_ms.min() <= 0:
        reasons.append("invalid duration")
    else:
        gap = group.duration_ms.max() - group.duration_ms.min()
        long_gap = gap > MAX_DURATION_GAP_MS
        if (
            long_gap
            and group.track_uri.nunique() > 1
            and (
                not decisive
                or group.loc[leaders, "duration_ms"].iloc[0]
                <= group.loc[~leaders, "duration_ms"].max()
            )
        ):
            reasons.append(
                f"duration gap {gap / 1000:.3f}s without a longer popularity winner"
            )
    if reasons:
        return None, ", ".join(reasons)

    # On ties prefer direct listings, then older likes, regardless of release type.
    def rank(row):
        score = getattr(row, "popularity", None)
        return (
            -float(score) if score is not None and pd.notna(score) else 1,
            saved_uri(row) != row.track_uri,
            str(getattr(row, "added_at", "")),
            saved_uri(row),
            row.track_uri,
        )

    winner = group.iloc[min(range(len(group)), key=lambda i: rank(group.iloc[i]))]
    if long_gap and group.track_uri.nunique() > 1:
        reason = "longest and most popular"
    elif decisive:
        reason = "highest popularity"
    else:
        reason = "listing tie-break"
    uri = winner.track_uri
    return (None if pd.isna(uri) else str(uri), reason)


def resolve(library):
    """Group liked IDs by recording code and Spotify's playable URI."""
    from .spotidf import TrackIndex

    choices = []
    review = []
    stored = library["original_uri"].fillna(library["track_uri"])
    ambiguous = set(stored[stored.duplicated(keep=False)])
    index = TrackIndex(library.drop(columns=["original_uri"], errors="ignore"))
    keys = library.track_uri.map(index.key)
    candidates = library.loc[keys.duplicated(keep=False)]
    for _, group in candidates.groupby(keys.loc[candidates.index]):
        ids = set(group.original_uri.fillna(group.track_uri))
        if len(ids) < 2:
            continue
        first = group.iloc[0]
        label = f"{first.artist} - {first['name']}"
        code = " / ".join(sorted(set(group.isrc.fillna("").str.strip().str.upper())))
        uri, reason = choose_winner(group)
        if ids & ambiguous:
            uri, reason = None, "repeated saved ID"
        if any(
            not isinstance(i, str)
            or not re.fullmatch(r"spotify:track:[A-Za-z0-9]{22}", i)
            for i in ids
        ):
            uri, reason = None, "invalid saved URI"
        if uri is None:
            review.append((code, f"{label} ({reason})"))
            continue
        # Prefer the direct saved ID when several likes relink to the winner.
        keep = (
            uri
            if uri in ids
            else min(
                saved_uri(row)
                for row in group.itertuples(index=False)
                if row.track_uri == uri
            )
        )
        choices.append(
            Choice(
                code,
                label,
                uri,
                keep,
                tuple(sorted(ids - {keep})),
                tuple(group.track_uri),
            )
        )
    return choices, review


def relink_choices(client, library, track=None, *, verify=False, now=None):
    """Promote a single saved original to Spotify's exact playable replacement."""
    from .like_history import like_dates
    from .spotidf import MARKET, TrackIndex

    cutoff = (now or datetime.now(UTC)) - timedelta(days=14)
    index = TrackIndex(library)
    keys = library.track_uri.map(index.key)
    multiple = keys.duplicated(keep=False)
    dates = like_dates(library)
    candidates = library.original_uri.notna() & library.original_uri.ne(
        library.track_uri
    )
    if track:
        uri = "spotify:track:" + track.removeprefix("spotify:track:")
        candidates &= library.original_uri.eq(uri) | library.track_uri.eq(uri)

    metadata = {}
    choices, review = [], []
    for i, row in library.loc[candidates].iterrows():
        original, playable = row.original_uri, row.track_uri
        label = f"{row.artist} - {row['name']}"
        reason = None
        if multiple.loc[i]:
            reason = "multiple saved listings, use normal duplicate cleanup"
        elif not re.fullmatch(r"spotify:track:[A-Za-z0-9]{22}", str(original)):
            reason = "invalid original URI"
        elif pd.isna(dates.loc[i]):
            reason = "missing first-like date"
        else:
            winner, why = choose_winner(library.loc[[i]])
            if winner != playable:
                reason = why
        if reason:
            review.append((row.isrc, f"{label} ({reason})"))
            continue
        metadata[playable] = row.explicit
        choices.append(
            Choice(
                row.isrc,
                label,
                playable,
                playable,
                (original,),
                (playable,),
                new_like=True,
                noise=bool(dates.loc[i] <= cutoff),
            )
        )
    if verify or track:
        api = client._spotify
        verified = []
        for group in batched(choices, 20):
            targets = [c.keep for c in group]
            direct = (
                [api.track(targets[0], market=MARKET)]
                if len(group) == 1
                else api.tracks(targets, market=MARKET)["tracks"]
            )
            pairs = [uri for c in group for uri in (c.keep, *c.remove)]
            saved = api.current_user_saved_tracks_contains(pairs)
            for c, item, flags in zip(group, direct, batched(saved, 2), strict=True):
                if (
                    not item
                    or item.get("uri") != c.keep
                    or item.get("linked_from")
                    or item.get("is_playable") is not True
                    or item.get("explicit") != metadata[c.keep]
                    or (item.get("external_ids") or {}).get("isrc") != c.code
                ):
                    review.append((c.code, f"{c.label} (no matching direct listing)"))
                elif flags != (False, True):
                    review.append((c.code, f"{c.label} (saved membership changed)"))
                else:
                    verified.append(c)
        return verified, review
    return choices, review


def catalog_choices(client, library, choices, now=None):
    """Expand each saved group with US releases, then use the same decision rule."""
    from .like_history import like_dates
    from .spotidf import MARKET

    cutoff = (now or datetime.now(UTC)) - timedelta(days=14)
    planned = []
    saved = library.original_uri.fillna(library.track_uri)
    stored = set(saved)
    for choice in choices:
        ids = {choice.keep, *choice.remove}
        group = library.loc[saved.isin(ids)]
        extra = {}
        for code in sorted(set(group.isrc.str.strip().str.upper())):
            results = client._spotify.search(
                q="isrc:" + code, type="track", market=MARKET, limit=10
            )["tracks"]
            while True:
                for track in results["items"]:
                    if (
                        not track
                        or not track.get("is_playable")
                        or not track.get("artists")
                        or not track.get("uri")
                        or track["uri"] in choice.listings
                        or (track.get("external_ids") or {}).get("isrc", "").upper()
                        != code
                    ):
                        continue
                    candidate = {
                        "track_uri": track["uri"],
                        "original_uri": None,
                        "artist_id": track["artists"][0]["id"],
                        "name": track.get("name"),
                        "isrc": code,
                        "duration_ms": track.get("duration_ms"),
                        "explicit": track.get("explicit"),
                        "is_playable": True,
                        "popularity": track.get("popularity"),
                        "added_at": "9999",
                    }
                    extra[track["uri"]] = candidate
                if not results.get("next"):
                    break
                results = client._next_market_page(results)["tracks"]

        def combined(rows, group=group):
            return pd.concat([group, pd.DataFrame(rows)], ignore_index=True)

        # A catalog collision must not disqualify verified saved copies.
        eligible = [
            row
            for row in extra.values()
            if choose_winner(combined([row]))[0] == row["track_uri"]
        ]
        keep, _ = choose_winner(combined(eligible) if eligible else group)
        if not keep:
            keep = choice.playable
        if keep in stored - ids:
            raise ValueError(f"Conflicting saved recording for {choice.label}")
        new = keep not in ids
        oldest = like_dates(group).min()
        if pd.isna(oldest):
            raise ValueError(f"Missing saved date for {choice.label}")
        planned.append(
            Choice(
                choice.code,
                choice.label,
                keep,
                keep,
                tuple(sorted(ids - {keep})),
                choice.listings,
                new,
                new and oldest <= cutoff,
            )
        )
    return planned


def expired_noise(tracks, now=None):
    """Delete by stored URI only when all occurrences have expired."""
    if tracks.empty:
        return []
    cutoff = (now or datetime.now(UTC)) - pd.DateOffset(years=1)
    dates = pd.to_datetime(tracks.added_at, utc=True, errors="coerce", format="mixed")
    stored = tracks.original_uri.fillna(tracks.track_uri)
    expired = (dates < cutoff).groupby(stored, sort=False).all()
    return list(expired[expired].index)


def purge_noise(client, now=None):
    playlist = client._fetch_named_playlist("Noise")
    if not playlist:
        raise RuntimeError("Missing Noise playlist")
    tracks = client._fetch_playlist_tracks("Noise")
    expired = expired_noise(tracks, now)
    if expired:
        client._delete_tracks(playlist["id"], expired)
        tracks = client._fetch_playlist_tracks("Noise", dirty_cache=True)
        if expired_noise(tracks, now):
            raise RuntimeError("Could not verify Noise expiry")
    print(f"Noise: expired {len(expired)} stored listings")
    return tracks


def apply_cleanup(client, library, choices):
    if not choices:
        return
    api = client._spotify
    path = client.cache_dir / (
        "liked-backup-" + datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ") + ".json"
    )
    backup = library[
        ["track_uri", "original_uri", "added_at", "isrc", "name", "artist"]
    ]
    path.write_text(
        backup.to_json(orient="records", force_ascii=False), encoding="utf-8"
    )
    print(f"Saved library backup to {path}")
    all_ids = [uri for c in choices for uri in (c.keep, *c.remove)]
    if len(set(all_ids)) != len(all_ids):
        raise ValueError("Conflicting saved IDs in cleanup plan")
    noise = [c.keep for c in choices if c.noise]
    if noise:
        playlist = client._fetch_named_playlist("Noise")
        if not playlist:
            raise RuntimeError("Noise is missing")
        present = client.playlist_identifiers("Noise")
        missing = [uri for uri in noise if uri not in present]
        if missing:
            client._add_tracks(playlist["id"], missing)
            present = client.playlist_identifiers("Noise", dirty_cache=True)
            if not set(noise).issubset(present):
                raise RuntimeError("Could not verify Noise additions")
    # Keep each membership check within 40 IDs, even for bulk promotions.
    size = 20 if all(c.new_like and len(c.remove) == 1 for c in choices) else 1
    for group in batched(choices, size):
        uris = [uri for c in group for uri in (c.keep, *c.remove)]
        if len(uris) > 40:
            raise ValueError(f"Invalid cleanup group {group[0].code}")
        expected = [
            flag for c in group for flag in [not c.new_like] + [True] * len(c.remove)
        ]
        if api.current_user_saved_tracks_contains(uris) != expected:
            raise RuntimeError(
                f"Saved IDs changed near {group[0].label}. Refresh and retry."
            )
        additions = [c.keep for c in group if c.new_like]
        if additions:
            api.current_user_saved_tracks_add(additions)
            if api.current_user_saved_tracks_contains(uris) != [True] * len(uris):
                raise RuntimeError(f"Could not verify new likes near {group[0].label}")
        from .like_history import remember_links

        for c in group:
            remember_links(client.cache_dir, [c.keep, *c.listings, *c.remove])
        api.current_user_saved_tracks_delete([uri for c in group for uri in c.remove])
        final = [flag for c in group for flag in [True] + [False] * len(c.remove)]
        if api.current_user_saved_tracks_contains(uris) != final:
            raise RuntimeError(
                f"Could not verify batch near {group[0].label}. Check Liked Songs and {path}."
            )
        for choice in group:
            print(f"Kept {choice.keep} for {choice.label}")


def report_ambiguous(library):
    """Use the same matching decisions as live maintenance, with no API calls."""
    if "isrc" not in library:
        raise ValueError("Legacy cache. Run update-cache first.")
    _, review = resolve(library)
    codes = library.isrc.astype("string").str.strip().str.upper()
    print(f"Ambiguous groups: {len(review)}")
    for code, label in review:
        print(f"\n{code}  {label}")
        for row in library.loc[codes.isin(code.split(" / "))].itertuples(index=False):
            uri = saved_uri(row)
            link = f" -> {row.track_uri}" if uri != row.track_uri else ""
            print(f"  {row.artist} - {row.name} | {row.album} | {row.duration_ms} ms")
            print(f"  {uri}{link}")
