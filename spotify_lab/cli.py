import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd

from .expressions import parse_date, run_expressions
from .spotilab import Spotilab

feature_list = [
    #     "energy",
    #     "popularity",
    #     "danceability",
    #     "valence",
    #     "acousticness",
    #     "instrumentalness",
    #     "liveness",
    #     "speechiness",
    #     "loudness",
    #     "tempo",
    "duration_ms",
]


def read_video_tracks(path):
    """Accept one Spotify track URL, URI or bare ID per line."""
    tracks = set()
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.fullmatch(
            r"(?:spotify:track:|https://open\.spotify\.com/(?:intl-[\w-]+/)?track/)?"
            r"([a-zA-Z0-9]{22})/?(?:[?#].*)?",
            line,
        )
        if not match:
            raise ValueError(f"Invalid Spotify track in {path} on line {number}")
        tracks.add("spotify:track:" + match[1])
    if not tracks:
        raise ValueError(f"No video tracks in {path}")
    return tracks


def run_playlist(spot, args, parser):
    video_uris = None
    if args.video_only:
        try:
            video_uris = read_video_tracks(args.video_file)
        except (OSError, ValueError) as error:
            parser.error(f"{error}. See README for the video badge helper.")
    print(f"Updating playlist {args.name}...")
    new_tracks_df = spot._lib
    # print the number of rows in new_tracks_df
    released_between = (
        None
        if (args.released_before is None and args.released_after is None)
        else (args.released_after, args.released_before)
    )
    for feature in feature_list:
        if args.__dict__["min_" + feature] is not None:
            new_tracks_df = new_tracks_df.loc[
                new_tracks_df[feature] >= args.__dict__["min_" + feature]
            ]
        if args.__dict__["max_" + feature] is not None:
            new_tracks_df = new_tracks_df.loc[
                new_tracks_df[feature] <= args.__dict__["max_" + feature]
            ]
    spot.update_playlist(
        args.name + " (A)",
        description=getattr(args, "description", None),
        new_tracks_df=new_tracks_df,
        limit=args.limit,
        video_uris=video_uris,
        update_cache=args.update_cache,
        include_genres=args.genre,
        artists=args.artist,
        # artists_like=args.artist_like,
        sort_key=args.sort,
        tracks=args.track,
        albums=args.album,
        exclude_noise=args.exclude_noise,
        exclude_holiday=not args.include_holidays,
        sort_ascending=args.sort_ascending,
        exclude_playlists=args.exclude,
        exclude_genres=args.exclude_genre,
        include_playlists=args.include,
        released_between=released_between,
        added_after=args.added_after,
    )


def _track_selector(value):
    if not re.fullmatch(r"(?:spotify:track:)?[A-Za-z0-9]{22}", value):
        raise argparse.ArgumentTypeError("Expected a Spotify track ID or URI")
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(prog="spotify-lab", description="Spotify Lab")
    subparsers = parser.add_subparsers(
        required=True,
        title="subcommands",
        description="valid subcommands",
        help="additional help",
    )

    ##### SUB-COMMAND: update cache
    parser_update_cache = subparsers.add_parser(
        "update-cache",
        help="Update the music library cache. Do this once before executing other commands.",
    )
    parser_update_cache.add_argument(
        "--playlist", action="append", help="The name of the playlist to update"
    )
    parser_update_cache.add_argument(
        "--full",
        action="store_true",
        help="Rebuild tracks, albums and artists from scratch. Clear playlist caches and reload named playlists.",
    )
    parser_update_cache.set_defaults(subcommand="update_cache")

    ##### SUB-COMMAND: duplicates
    parser_duplicates = subparsers.add_parser(
        "duplicates",
        help="Scan for duplicates in the music library. Do this once before executing other commands.",
    )
    parser_duplicates.add_argument(
        "--ambiguous",
        action="store_true",
        help="List skipped recordings, reasons and saved IDs from the local cache only",
    )
    parser_duplicates.add_argument(
        "--musicbrainz",
        action="store_true",
        help="Review cross-ISRC matches using public MusicBrainz data (no Spotify writes)",
    )
    parser_duplicates.set_defaults(subcommand="duplicates")

    #### SUB-COMMAND: to update a playlist
    parser_update_playlist = subparsers.add_parser(
        "playlist", help="Update or Create a playlist from the music library"
    )
    parser_update_playlist.add_argument(
        "name", type=str, help="The name of the playlist to update or create"
    )
    parser_update_playlist.add_argument(
        "--video-only",
        action="store_true",
        help="Only include exact Spotify listings in the video track file",
    )
    parser_update_playlist.add_argument(
        "--video-file",
        type=Path,
        default=Path("spotify-videos.txt"),
        help="Track links or IDs from the Spotify video badge helper (default: spotify-videos.txt)",
    )
    # add a repeating argument for "genre" that is stored into a string list
    parser_update_playlist.add_argument(
        "--limit",
        type=int,
        help="The limit on the number of tracks to include in the playlist",
    )
    parser_update_playlist.add_argument(
        "--sort",
        type=str,
        help="Sort the tracks by this feature attribute",
        choices=feature_list,
        default=None,
    )
    parser_update_playlist.add_argument(
        "--sort-ascending",
        help="If specified sorts the sort attribute in ascending order, otherwise descending order",
        action="store_true",
        default=False,
    )
    parser_update_playlist.add_argument(
        "--update-cache",
        help="Update the cached playlist after calculating (useful when the playlist is being used as an input for another playlist)",
        action="store_true",
        default=False,
    )
    parser_update_playlist.add_argument(
        "--exclude-noise",
        help='Exclude the playlist "noise"',
        action="store_true",
        default=False,
    )
    parser_update_playlist.add_argument(
        "--include-holidays",
        help="Include the holiday playlist",
        action="store_true",
        default=False,
    )

    parser_update_playlist.add_argument(
        "--genre", action="append", help="The genre(s) to include from the playlist"
    )
    parser_update_playlist.add_argument(
        "--exclude-genre",
        action="append",
        help="The genre(s) to exclude from the playlist",
    )
    parser_update_playlist.add_argument(
        "--artist",
        action="append",
        help="The names of the artists whose tracks will be included in the playlist",
    )
    # parser_update_playlist.add_argument(
    #     "--artist-like", action="append", help="Include some tracks from artists who are associated with these artists"
    # )
    parser_update_playlist.add_argument(
        "--track", action="append", help="Include specific track names"
    )
    parser_update_playlist.add_argument(
        "--album", action="append", help="Include specific named albums"
    )
    parser_update_playlist.add_argument(
        "--exclude",
        action="append",
        help="The names of the playlists with tracks that should be excluded from the playlist",
    )
    parser_update_playlist.add_argument(
        "--include",
        action="append",
        help="The names of the playlists with tracks that be used instead of the entire library",
    )

    for feature in feature_list:
        parser_update_playlist.add_argument(
            "--min-" + feature,
            type=float,
            help=f"The minimum value for the {feature} feature",
        )
        parser_update_playlist.add_argument(
            "--max-" + feature,
            type=float,
            help=f"The maximum value for the {feature} feature",
        )

    parser_update_playlist.add_argument(
        "--released-after",
        type=parse_date,
        default=None,
        help="The release date (YYYY-MM-DD) after which tracks should be included in the playlist",
    )
    parser_update_playlist.add_argument(
        "--released-before",
        type=parse_date,
        default=None,
        help="The release date (YYYY-MM-DD) before which tracks should be included in the playlist",
    )
    parser_update_playlist.add_argument(
        "--added-after",
        type=parse_date,
        default=None,
        help="The library added date (YYYY-MM-DD) or relative date such as T-14 (days) or T-6M (calendar months), after which tracks should be included in the playlist",
    )

    # add a repeating argument for "artist" that is stored into a string list
    parser_update_playlist.set_defaults(subcommand="update_playlist")

    # sub-command to show track information
    parser_show_track_info = subparsers.add_parser(
        "show-track-info", help="show track information"
    )
    parser_show_track_info.add_argument(
        "track", type=str, help="Name or part name of the track to show information for"
    )
    parser_show_track_info.set_defaults(subcommand="show_track_info")

    # sub-command to show music library summary
    parser_show_library_summary = subparsers.add_parser(
        "show-library-summary", help="show music library summary"
    )
    parser_show_library_summary.set_defaults(subcommand="show_library_summary")

    generate = subparsers.add_parser(
        "generate", help="Compile Markdown to YAML offline"
    )
    generate.set_defaults(subcommand="batch", compile_only=True, yaml=None, group=None)
    generate.add_argument("--source", type=Path, default=Path("playlists.md"))
    generate.add_argument("--output", type=Path, default=Path("playlists.yaml"))

    maintain = subparsers.add_parser(
        "maintain",
        aliases=["maintenance"],
        help="Run Spotify library maintenance and sync playlists from reviewed YAML",
    )
    maintain.set_defaults(
        subcommand="batch", compile_only=False, maintain=True, cached=False
    )
    maintain.add_argument("--yaml", type=Path, default=Path("playlists.yaml"))
    maintain.add_argument(
        "--full", action="store_true", help="Rebuild the library cache"
    )
    maintain.add_argument(
        "--group", help="Limit playlist sync to one group after library maintenance"
    )

    batch = subparsers.add_parser(
        "batch", help="Sync playlists from YAML or validate offline"
    )
    batch.set_defaults(subcommand="batch")
    inputs = batch.add_mutually_exclusive_group()
    inputs.add_argument("--source", type=Path, help="Markdown input for --compile-only")
    inputs.add_argument("--yaml", type=Path, help="Run a previously compiled YAML plan")
    batch.add_argument("--output", type=Path, default=Path("playlists.yaml"))
    batch.add_argument("--group", help="Run only the named Markdown section")
    batch.add_argument(
        "--maintain",
        action="store_true",
        help="Expire old Noise entries and replace duplicate likes before syncing",
    )
    mode = batch.add_mutually_exclusive_group()
    mode.add_argument(
        "--compile-only", action="store_true", help="Validate offline and exit"
    )
    mode.add_argument("--cached", action="store_true", help="Reuse the saved library")
    mode.add_argument(
        "--full", action="store_true", help="Rebuild the cache once before running"
    )

    cleanup = subparsers.add_parser(
        "clean-library", help="Review duplicate likes by recording"
    )
    cleanup.set_defaults(subcommand="clean_library")
    cross = cleanup.add_mutually_exclusive_group()
    cross.add_argument(
        "--promote-relinks",
        nargs="?",
        const=False,
        type=_track_selector,
        metavar="TRACK_ID",
        help="Replace relinked likes with their playable listings. Optionally scope to either track ID or URI.",
    )
    cross.add_argument(
        "--musicbrainz",
        action="store_true",
        help="Only cross-ISRC pairs confirmed by MusicBrainz",
    )
    cross.add_argument(
        "--cross-isrc",
        nargs=2,
        type=str.upper,
        metavar=("CODE1", "CODE2"),
        help="Only this reviewed pair, allowing matching metadata for missing codes",
    )
    cleanup.add_argument(
        "--apply",
        action="store_true",
        help="Remove verified extra likes after backing up saved IDs",
    )

    review = subparsers.add_parser(
        "review", help="Summarize saved music from local caches"
    )
    review.set_defaults(subcommand="review")
    review.add_argument("--yaml", type=Path, default=Path("playlists.yaml"))
    review.add_argument(
        "--codex",
        action="store_true",
        help="Send the digest to Codex for a read-only review",
    )

    for action in ("graph", "explain"):
        inspect = subparsers.add_parser(
            action,
            help=(
                "Inspect dependencies offline"
                if action == "graph"
                else "Show a selection without syncing Spotify"
            ),
        )
        inspect.add_argument("target", nargs="?" if action == "graph" else None)
        if action == "graph":
            inspect.add_argument(
                "--mermaid", action="store_true", help="Print a Mermaid flowchart"
            )
        inspect.add_argument("--yaml", type=Path, default=Path("playlists.yaml"))
        inspect.set_defaults(subcommand=action, group=None, compile_only=True)

    subparsers.add_parser(
        "genre-report", help="Write the offline genre coverage report"
    ).set_defaults(subcommand="genre_report")
    args = parser.parse_args(argv)

    if args.subcommand == "genre_report":
        from .genre_report import main as genre_report

        genre_report()
    elif args.subcommand == "review":
        from .library_review import digest, review_with_codex
        from .spotidf import CONFIG_ROOT

        try:
            summary = digest(Path(CONFIG_ROOT), args.yaml)
        except FileNotFoundError as error:
            parser.error(str(error))
        if args.codex:
            review_with_codex(summary)
        else:
            print(summary)
    elif args.subcommand == "update_cache":
        # code to update cache
        print("Updating cache...")
        spot = Spotilab()
        if args.full:
            spot.full_refresh(args.playlist or [])
        else:
            spot.fetch_library(cache_only=False)
            for playlist_name in args.playlist or []:
                print(f"Updating Cache For {playlist_name}...")
                spot.fetch_track_uris(playlist_name, dirty_cache=True)
        print("Complete")
        raise SystemExit(0)

    elif args.subcommand == "clean_library":
        from .recordings import apply_cleanup, catalog_choices, relink_choices, resolve
        from .spotidf import SpotifyClient

        client = SpotifyClient(library_write=args.apply)
        library = client.fetch_library_dataframe(cache_only=False)
        if args.promote_relinks is not None:
            choices, review = relink_choices(
                client, library, args.promote_relinks, verify=args.apply
            )
            if not args.promote_relinks and not args.apply:
                print(
                    "Relink candidates only. Direct listings are checked on apply or by track ID."
                )
            if args.promote_relinks and not choices and not review:
                print("No relinked save found for this track.")
        elif args.cross_isrc or args.musicbrainz:
            from .musicbrainz_review import Lookup, cross_choices

            lookup = Lookup(client.cache_dir)
            library, choices, review = cross_choices(library, lookup, args.cross_isrc)
            if lookup.error:
                print(f"MusicBrainz unavailable: {lookup.error}")
        else:
            choices, review = resolve(library)
        if args.promote_relinks is None:
            choices = catalog_choices(client, library, choices)
        for code, label in review:
            print(f"Review only: {code} {label}")
        for choice in choices:
            print(
                f"{choice.label}: {'save' if choice.new_like else 'keep'} {choice.keep}, "
                f"remove {', '.join(choice.remove)}{' (add to Noise)' if choice.noise else ''}"
            )
        print(
            f"{len(choices)} confirmed groups, {len(review)} skipped, "
            f"{sum(c.new_like for c in choices)} new likes, {sum(c.noise for c in choices)} for Noise"
        )
        if args.apply and choices:
            try:
                apply_cleanup(client, library, choices)
            finally:
                client.fetch_library_dataframe(cache_only=False)

    elif args.subcommand == "duplicates" and (args.ambiguous or args.musicbrainz):
        from .recordings import report_ambiguous
        from .spotidf import CONFIG_ROOT

        cache = Path(CONFIG_ROOT) / "mytracks.parquet"
        if not cache.is_file():
            parser.error("No track cache found. Run update-cache first.")
        tracks = pd.read_parquet(cache)
        if args.ambiguous:
            report_ambiguous(tracks)
        if args.musicbrainz:
            from .musicbrainz_review import report

            report(tracks, cache.parent)

    elif args.subcommand == "duplicates":
        print("Scanning library for duplicates...")
        spot = Spotilab()
        spot.fetch_library(cache_only=True)

        # Get the keys of the groups with more than one entry
        counts = spot._lib.groupby(["artist", "name", "duration_ms"]).size()
        duplicate_keys = counts[counts > 1].index.to_frame(index=False)

        # Print the duplicate keys
        print("Duplicate keys with more than one entry:")
        print(duplicate_keys)

        artist_dupe = spot._lib.groupby(["artist", "name"]).filter(lambda x: len(x) > 1)
        print(f"DUPLICATE BY ARTIST/NAME: {len(artist_dupe)}")
        group_uri = spot._lib.groupby(["track_uri"]).filter(lambda x: len(x) > 1)
        print(f"DUPLICATE BY URIs: {len(group_uri)}")
        original_uris = spot._lib["original_uri"].dropna().unique()
        print(f"ORIGINAL URIS: {len(original_uris)}")

        raise SystemExit(0)

    elif args.subcommand == "update_playlist":
        spot = Spotilab()
        spot.fetch_library(cache_only=True)
        run_playlist(spot, args, parser)

    elif args.subcommand in ("graph", "explain"):
        from .batch import load_plan, print_graph

        commands = load_plan(args, parser)
        if args.subcommand == "graph":
            print_graph(commands, args.mermaid)
        else:
            spot = Spotilab()
            spot.fetch_library(cache_only=True)
            spot.start_batch(commands=commands)
            run_expressions(spot, commands, read_video_tracks, args.target)

    elif args.subcommand == "batch":
        from .batch import load_plan

        commands = load_plan(args, parser)
        buckets = sum(cmd.bucket for cmd in commands)
        outputs = sum(c.publish and not c.bucket for c in commands)
        summary = f"{outputs} playlists and {buckets} local genre buckets"
        print(f"Validated {summary}")
        if args.compile_only and not args.yaml:
            print(f"Generated {args.output} for review")
            if args.output.name == "playlists.yaml":
                print(f"Generated {args.output.with_name('genre-buckets.yaml')} for review")
        if not args.compile_only:
            if args.maintain and args.cached:
                parser.error("--maintain requires a fresh library")
            spot = Spotilab(library_write=args.maintain)
            if args.full:
                spot.full_refresh()
            else:
                spot.fetch_library(cache_only=args.cached)
            if args.maintain:
                spot.maintain()
            spot.start_batch(date_budget=12 if args.maintain else 0,
                             commands=commands, cache_only=args.cached)
            run_expressions(spot, commands, read_video_tracks, classify=args.maintain)
            print(f"Completed {summary}")

    elif args.subcommand == "show_track_info":
        # code to show track information
        spot = Spotilab()
        new_tracks_df = spot.fetch_library(cache_only=True)
        track_df = new_tracks_df.loc[
            new_tracks_df["name"].str.contains(
                args.track, case=False, regex=False, na=False
            )
        ]
        print("Showing information for track")
        rows = track_df.to_dict(orient="records")
        for row in rows:
            genres = set[str]()
            print(f"Track: {row['name']} by {row['artist']}")
            xx = row.get("album_genres", [])
            tt = row.get("genres_artist1", [])
            genres.update(
                row["genres"] if isinstance(row["genres"], (list, np.ndarray)) else []
            )
            genres.update(tt if isinstance(tt, (list, np.ndarray)) else [])
            genres.update(xx if isinstance(xx, (list, np.ndarray)) else [])
            print(f"\t GENRES: {list(genres)}")

            # for key in row:
            #     if row[key] is not None and (not isinstance(row[key],numbers.Number) or not math.isnan(row[key])):
            #         print(f"{key}: {row[key]}")

    elif args.subcommand == "show_library_summary":
        # code to show music library summary
        print("Showing music library summary...")
