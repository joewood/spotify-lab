import logging
import os
import threading
import webbrowser
from collections import Counter
from copy import copy
from datetime import datetime
from pathlib import Path
from queue import Empty, Queue
from tempfile import TemporaryDirectory
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse

import pandas as pd
from flask import Flask, request
from spotipy import Spotify
from spotipy.cache_handler import CacheFileHandler
from spotipy.exceptions import SpotifyException
from spotipy.oauth2 import SpotifyPKCE
from werkzeug.serving import make_server

MARKET = "US"

# This is not a secret - don't worry
SPOTILAB_REDIRECT_URI = "http://127.0.0.1:8000/hub/oauth_callback"
CONFIG_ROOT = (
    f"{os.environ.get('HOME', os.environ.get('HOMEPATH', '.'))}{os.sep}.spotilab"
)


client_id = os.environ.get("SPOTIPY_CLIENT_ID", "")
redirect_uri = os.environ.get("SPOTIPY_REDIRECT_URI", SPOTILAB_REDIRECT_URI)
requests_timeout = int(os.environ.get("SPOTIFY_REQUESTS_TIMEOUT", "20"))
retries = int(os.environ.get("SPOTIFY_RETRIES", "5"))
status_retries = int(os.environ.get("SPOTIFY_STATUS_RETRIES", "5"))
backoff_factor = float(os.environ.get("SPOTIFY_BACKOFF_FACTOR", "0.5"))
status_forcelist = [429, 500, 502, 503, 504]
scope = [
    "user-read-private",
    "user-read-email",
    "playlist-modify-public",
    "playlist-modify-private",
    "user-library-read",
    "playlist-read-private",
    "playlist-read-collaborative",
]


class SpotifyOAuthCallbackServer(threading.Thread):
    """Run a minimal Flask server to capture Spotify's OAuth callback."""

    def __init__(self, host: str, port: int, path: str, result_queue: Queue):
        super().__init__(daemon=True)
        self.host = host
        self.port = port
        self.path = path
        self._result_queue = result_queue
        self._ready_event = threading.Event()

        self.app = Flask(__name__)

        @self.app.route(self.path, methods=["GET"])
        def callback():  # type: ignore[valid-type]
            error = request.args.get("error")
            if error:
                self._result_queue.put({"error": error})
            else:
                self._result_queue.put(
                    {
                        "code": request.args.get("code"),
                        "state": request.args.get("state"),
                    }
                )
            return (
                "<html><body><h1>Authorization complete</h1>"
                "<p>You can close this window and return to the application.</p>"
                "</body></html>"
            )

        self._server = make_server(self.host, self.port, self.app)
        self._ctx = self.app.app_context()
        self._ctx.push()

    def run(self) -> None:
        self._ready_event.set()
        self._server.serve_forever()

    def wait_until_ready(self, timeout: float = 5.0) -> None:
        self._ready_event.wait(timeout)

    def shutdown(self) -> None:
        self._server.shutdown()
        self._ctx.pop()


def _identifier(value):
    return value.strip() if isinstance(value, str) else ""


def _original_uri(track):
    linked = track.get("linked_from") or {}
    if linked.get("uri"):
        return linked["uri"]
    if linked.get("id"):
        return f"spotify:track:{linked['id']}"
    return None


class TrackIndex:
    """Join playable URIs, saved originals and recording codes transitively."""

    def __init__(self, *frames, blocked=()):
        self.blocked = set(blocked)
        self.parents = {}
        self.extend(*frames)

    def extend(self, *frames):
        for frame in frames:
            for row in frame.itertuples(index=False):
                uri = _identifier(row.track_uri)
                if not uri:
                    continue
                code = _identifier(getattr(row, "isrc", None)).upper()
                if code in self.blocked:
                    code = ""
                original = _identifier(getattr(row, "original_uri", None))
                self.parents.setdefault(uri, uri)
                linked = _identifier(getattr(row, "linked_uris", None)).split()
                for alias in (original, "isrc:" + code if code else "", *linked):
                    if alias:
                        self.parents[self.key(alias)] = self.key(uri)

    def key(self, uri):
        while self.parents.get(uri, uri) != uri:
            self.parents[uri] = self.parents[self.parents[uri]]
            uri = self.parents[uri]
        return uri

    def matches(self, frame, identifiers):
        return frame["track_uri"].map(self.key).isin({self.key(i) for i in identifiers})


def playlist_changes(
    lib,
    target,
    existing,
    dedupe=True,
    video_uris=None,
    library_index=None,
    preferred_uris=(),
):
    if library_index is None:
        index = TrackIndex(lib, target, existing)
    else:
        # Playlist-specific links must not contaminate subsequent comparisons.
        index = copy(library_index)
        index.parents = library_index.parents.copy()
        index.extend(existing)
    wanted = {}
    for uri in target["track_uri"]:
        if _identifier(uri):
            wanted.setdefault(index.key(uri), uri)

    remove = []
    stored = {}
    for row in existing.itertuples(index=False):
        if _identifier(row.track_uri):
            original = _identifier(getattr(row, "original_uri", None))
            if video_uris is not None and row.track_uri not in video_uris:
                if original and original == wanted.get(index.key(row.track_uri)):
                    raise ValueError(
                        f"Spotify relinked {original} to {row.track_uri}, which has no "
                        "confirmed video. Refresh the video list before syncing."
                    )
                remove.append(original or row.track_uri)
                continue
            key = index.key(row.track_uri)
            if (
                video_uris is None
                and wanted.get(key) in preferred_uris
                and wanted[key] not in (row.track_uri, original)
            ):
                remove.append(original or row.track_uri)
                continue
            stored.setdefault(key, []).append(original or row.track_uri)

    for key, uris in stored.items():
        if key not in wanted:
            remove.extend(uris)
        elif dedupe and len(uris) > 1:
            # Spotify removes every occurrence of a stored URI. Keep a singleton
            # if possible, otherwise restore one playable copy after removal.
            counts = Counter(uris)
            keep = next((uri for uri, n in counts.items() if n == 1), None)
            remove.extend(uri for uri in counts if uri != keep)
            if keep is not None:
                del wanted[key]
        else:
            del wanted[key]
    return list(dict.fromkeys(remove)), list(wanted.values())


class SpotifyClient:
    _cache_dir: Path
    _history_root: Path
    _spotify: Any
    _playlists_cache: list[dict[str, Any]]

    def __init__(self, *, library_write=False) -> None:
        self.logger = logging.getLogger("spotidf.spotify_client")
        os.makedirs(CONFIG_ROOT, exist_ok=True)

        if not client_id:
            raise RuntimeError("SPOTIPY_CLIENT_ID must be set in the environment")

        self.cache_path = f"{CONFIG_ROOT}{os.sep}.spotilab_token.json"
        cache_handler = CacheFileHandler(cache_path=self.cache_path)

        self.auth_manager = SpotifyPKCE(
            client_id=client_id,
            redirect_uri=redirect_uri,
            scope=" ".join([*scope, "user-library-modify"] if library_write else scope),
            cache_handler=cache_handler,
            open_browser=False,
        )

        self._ensure_token_available()

        self._spotify = Spotify(
            auth_manager=self.auth_manager,
            requests_timeout=requests_timeout,
            retries=retries,
            status_retries=status_retries,
            backoff_factor=backoff_factor,
            status_forcelist=status_forcelist,
        )
        self._playlists_cache = self.fetch_playlists()

    def _normalize_artist_id_for_lookup(self, artist_identifier: Any) -> str | None:
        """Return a bare Spotify artist ID, or None if identifier is invalid."""
        if not isinstance(artist_identifier, str):
            return None

        artist_identifier = artist_identifier.strip()
        if not artist_identifier:
            return None

        if artist_identifier.startswith("spotify:artist:"):
            return artist_identifier.split(":")[-1]

        if artist_identifier.startswith(("http://", "https://")):
            parsed = urlparse(artist_identifier)
            if parsed.path.startswith("/artist/"):
                return parsed.path.split("/")[-1]

        return artist_identifier

    def _ensure_token_available(self) -> dict[str, Any]:
        token_info = self.auth_manager.cache_handler.get_cached_token()
        token_info = self.auth_manager.validate_token(token_info)

        if token_info is None:
            token_info = self._run_authorization_flow(self.auth_manager)

        if token_info is None:
            raise RuntimeError("Unable to obtain Spotify authorization token")

        return token_info

    def _run_authorization_flow(
        self, auth_manager: SpotifyPKCE, timeout: int = 180
    ) -> dict[str, Any]:
        parsed_uri = urlparse(redirect_uri)
        host = parsed_uri.hostname or "127.0.0.1"
        port = parsed_uri.port or 8000
        path = parsed_uri.path or "/callback"

        result_queue: Queue = Queue()
        callback_server = SpotifyOAuthCallbackServer(host, port, path, result_queue)
        callback_server.start()
        callback_server.wait_until_ready()

        auth_url = auth_manager.get_authorize_url()
        print("Starting Spotify authorization flow...")
        print(f"If your browser doesn't open automatically, visit:\n{auth_url}\n")

        if not self._open_authorization_url(auth_url):
            self.logger.warning("Unable to open browser automatically")
            if self._is_ssh_or_headless_session():
                print(
                    "Detected SSH/headless session. Open the URL above in a desktop browser. "
                    "If needed, forward callback port 8000 with: ssh -L 8000:127.0.0.1:8000 <host>"
                )

        try:
            result = result_queue.get(timeout=timeout)
        except Empty as exc:
            raise TimeoutError("Spotify authorization timed out") from exc
        finally:
            callback_server.shutdown()

        error = result.get("error")
        if error:
            raise RuntimeError(f"Spotify authorization failed: {error}")

        code = result.get("code")
        if not code:
            raise RuntimeError(
                "Spotify authorization failed: missing authorization code"
            )

        auth_manager.get_access_token(code, check_cache=False)
        token_info = auth_manager.cache_handler.get_cached_token()
        if not token_info:
            raise RuntimeError(
                "Spotify authorization failed to return token information"
            )

        return token_info

    def _open_authorization_url(self, auth_url: str) -> bool:
        """Open Spotify auth URL in a real desktop browser where possible."""
        if self._is_ssh_or_headless_session():
            return False

        if os.name == "nt":
            try:
                os.startfile(auth_url)  # type: ignore[attr-defined]
                return True
            except OSError:
                pass

            try:
                webbrowser.get("windows-default").open(auth_url, new=2)
                return True
            except webbrowser.Error:
                pass

        try:
            return bool(webbrowser.open(auth_url, new=2, autoraise=True))
        except webbrowser.Error:
            return False

    def _is_ssh_or_headless_session(self) -> bool:
        if os.environ.get("SSH_CONNECTION") or os.environ.get("SSH_TTY"):
            return True

        return bool(
            os.name != "nt"
            and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
        )

    def _next_market_page(self, page):
        # Preserve Spotify's pagination parameters even if the link omits market.
        url = urlparse(page["next"])
        params = [
            (k, v)
            for k, v in parse_qsl(url.query, keep_blank_values=True)
            if k != "market"
        ]
        params.append(("market", MARKET))
        link = url._replace(query=urlencode(params)).geturl()
        return self._spotify.next({**page, "next": link})

    @property
    def cache_dir(self):
        return getattr(self, "_cache_dir", Path(CONFIG_ROOT))

    def full_refresh(self, playlists=()):
        """Build from an empty data cache without moving the OAuth token."""
        root = self.cache_dir
        with TemporaryDirectory(dir=root) as temp:
            fresh = copy(self)
            fresh._cache_dir = Path(temp)
            fresh._history_root = root
            library = fresh.fetch_library_dataframe(cache_only=False)
            for name in playlists:
                fresh._fetch_playlist_tracks(name)

            # Only invalidate playlist files belonging to known playlists.
            for filename in ("myalbums.parquet", "artists.parquet"):
                if library.empty:
                    (root / filename).unlink(missing_ok=True)
            for playlist in self._playlists_cache:
                name = playlist["name"]
                if Path(name).name != name:
                    continue
                path = root / f"{name}.parquet"
                if not (fresh.cache_dir / path.name).exists() and path.is_file():
                    path.unlink()
            for path in fresh.cache_dir.glob("*.parquet"):
                path.replace(root / path.name)
        return library

    def _saved_track_rows(self):
        # Offset pagination can shift during a refresh. Restart from page one
        # so a retry never combines rows from two different snapshots.
        for attempt in range(2):
            results = self._spotify.current_user_saved_tracks(limit=50, market=MARKET)
            expected = results["total"]
            rows = []
            total = expected
            while results is not None:
                total = results.get("total", expected)
                if total != expected:
                    break
                for item in results["items"]:
                    track = item["track"]
                    row = {
                        "track_id": track["id"],
                        "track_uri": track["uri"],
                        "name": track["name"],
                        "artist": track["artists"][0]["name"],
                        "artist_id": track["artists"][0]["id"],
                        "artist_1": (
                            track["artists"][1]["name"]
                            if len(track["artists"]) > 1
                            else None
                        ),
                        "artist_id_1": (
                            track["artists"][1]["id"]
                            if len(track["artists"]) > 1
                            else None
                        ),
                        "album": track["album"]["name"],
                        "album_id": track["album"]["id"],
                        "added_at": item["added_at"],
                        "popularity": track.get("popularity"),
                        "explicit": track.get("explicit"),
                        "is_playable": track.get("is_playable"),
                        "isrc": (track.get("external_ids") or {}).get("isrc"),
                        "original_id": (track.get("linked_from") or {}).get("id", None),
                        "original_uri": _original_uri(track),
                        "duration_ms": track.get("duration_ms", 0),
                    }
                    rows.append(row)
                if not results["next"]:
                    break
                results = self._next_market_page(results)

            saved = {row["original_uri"] or row["track_uri"] for row in rows}
            if total == expected == len(rows) == len(saved):
                return rows
            problem = (
                f"Incomplete saved tracks response (expected {expected}, "
                f"latest total {total}, received {len(rows)}, unique saves {len(saved)})"
            )
            if attempt:
                raise RuntimeError(f"{problem}, keeping previous cache")
            print(f"{problem}, retrying from the first page", flush=True)

    def _get_library_tracks(self, cache_only=False):
        from .like_history import with_first_likes

        # Set up the SpotifyOAuth object
        library = self.cache_dir / "mytracks.parquet"
        # Get the user's library tracks
        library_df: pd.DataFrame = pd.DataFrame(
            columns=[
                "track_id",
                "track_uri",
                "name",
                "artist",
                "artist_id",
                "artist_1",
                "artist_id_1",
                "album",
                "album_id",
                "added_at",
                "popularity",
                "original_id",
                "original_uri",
                "isrc",
                "duration_ms",
            ]
        )
        # Saved items can share a playable ID, and checking that ID can miss
        # the saved original. Read each page once instead of probing every ID.
        if cache_only and os.path.exists(library):
            cached = pd.read_parquet(library)
            return with_first_likes(cached, self.cache_dir)
        rows = self._saved_track_rows()
        if rows:
            library_df = pd.DataFrame(rows).drop_duplicates()
        print(f"Loaded {len(library_df)} saved tracks")
        library_df = with_first_likes(
            library_df,
            getattr(self, "_history_root", self.cache_dir),
            save_to=self.cache_dir,
        )
        library_df.to_parquet(library)
        return library_df

    def _get_albums(self, album_id_set: set[str], cache_only=False):
        cache_file_path = self.cache_dir / "myalbums.parquet"
        df: pd.DataFrame = pd.DataFrame(
            columns=["album_id", "release_date", "album_type"]
        )
        if os.path.exists(cache_file_path):
            df = pd.read_parquet(cache_file_path)
            if cache_only:
                return df
        for id in df["album_id"].to_list():
            album_id_set.discard(id)
        album_ids = list(album_id_set)
        if (len(album_ids)) == 0:
            return df
        print(f"Reading {len(album_ids)} albums from Spotify")
        # Get the user's library tracks
        for chunks in [album_ids[i : i + 20] for i in range(0, len(album_ids), 20)]:
            results = self._spotify.albums(chunks, market=MARKET)
            page: list[dict[str, Any]] = []
            if results is None or len(results["albums"]) != len(chunks):
                raise RuntimeError("Incomplete Spotify albums response")
            for item in results["albums"]:
                release_date = datetime.strptime(
                    str(item["release_date"]),
                    (
                        "%Y"
                        if (item["release_date_precision"] == "year")
                        else (
                            "%Y-%m"
                            if (item["release_date_precision"] == "month")
                            else "%Y-%m-%d"
                        )
                    ),
                )
                row = {
                    "album_id": item["id"],
                    "release_date": pd.to_datetime(release_date).floor("D"),
                    "album_type": item["album_type"],
                    "album_genres": item["genres"],
                }
                page.append(row)
            if len(page) > 0:
                new_albums_df = pd.DataFrame(page)
                df["release_date"] = df["release_date"].apply(
                    lambda x: pd.to_datetime(x).floor("D")
                )
                df = pd.concat([df, new_albums_df], ignore_index=True)
        df.to_parquet(cache_file_path)
        return df

    # def _get_features(self, ids: set[str], cache_only: bool):
    #     """Get the audio features for the tracks in the user's library, fetching what is missing."""
    #     # Set up the SpotifyOAuth object
    #     os.makedirs(CONFIG_ROOT, exist_ok=True)
    #     features_cache_path = f"{CONFIG_ROOT}{os.sep}features.parquet"
    #     df: pd.DataFrame = pd.DataFrame()
    #     if os.path.exists(features_cache_path):
    #         df = pd.read_parquet(features_cache_path)
    #         if cache_only:
    #             return df
    #         # df.drop("release_date", axis=1, inplace=True)
    #     if not df.empty:
    #         for id in df["track_id"].to_list():
    #             if id in ids:
    #                 ids.remove(id)
    #     track_ids = list(ids)
    #     if (len(track_ids)) == 0:
    #         return df
    #     print(f"Reading {len(track_ids)} features from Spotify")
    #     # Get the user's library tracks
    #     for chunks in [track_ids[i : i + 100] for i in range(0, len(track_ids), 100)]:
    #         results = self._spotify.audio_features(chunks)
    #         features_list: List[dict[str, Any]] = []
    #         if results is None:
    #             continue
    #         for item in results:
    #             if item is None:
    #                 continue
    #             feature = {
    #                 "track_id": item["id"],
    #                 "loudness": item["loudness"],
    #                 "tempo": item["tempo"],
    #                 "danceability": item["danceability"],
    #                 "energy": item["energy"],
    #                 "valence": item["valence"],
    #                 "acousticness": item["acousticness"],
    #                 "instrumentalness": item["instrumentalness"],
    #                 "liveness": item["liveness"],
    #                 "speechiness": item["speechiness"],
    #                 "time_signature": item["time_signature"],
    #                 "minor": item["mode"] == 1,
    #                 "key": item["key"],
    #                 "valence": item["valence"],
    #                 "duration_ms": item["duration_ms"],
    #             }
    #             features_list.append(feature)
    #         print(f"\tRead {len(df)}")
    #         df = pd.concat([df, pd.DataFrame(features_list)])
    #     df.to_parquet(features_cache_path)
    #     return df

    def _get_artists(self, ids: set[str], cache_only: bool):
        """Get the audio artists for the tracks in the user's library, fetching what is missing."""
        # Set up the SpotifyOAuth object
        os.makedirs(CONFIG_ROOT, exist_ok=True)
        clean_ids = {
            artist_id
            for artist_id in (
                self._normalize_artist_id_for_lookup(artist_identifier)
                for artist_identifier in ids
            )
            if artist_id is not None
        }
        artists_cache_path = self.cache_dir / "artists.parquet"
        df: pd.DataFrame = pd.DataFrame()
        if os.path.exists(artists_cache_path):
            df = pd.read_parquet(artists_cache_path)
            if cache_only:
                return df
            # df.drop("release_date", axis=1, inplace=True)
        if not df.empty:
            for artist_identifier in df["artist_id"].to_list():
                cached_artist_id = self._normalize_artist_id_for_lookup(
                    artist_identifier
                )
                clean_ids.discard(cached_artist_id)
        artist_ids = list(clean_ids)
        if (len(artist_ids)) == 0:
            return df
        print(f"Reading {len(artist_ids)} artists from Spotify")
        # Get the user's library tracks
        artist_pages: list[pd.DataFrame] = []
        for chunks in [artist_ids[i : i + 50] for i in range(0, len(artist_ids), 50)]:
            results = self._spotify.artists(chunks)
            artist_list: list[dict[str, Any]] = []
            if results is None or len(results["artists"]) != len(chunks):
                raise RuntimeError("Incomplete Spotify artists response")
            for item in results["artists"]:
                artist = {
                    "artist_id": item["id"],
                    "genres": item["genres"],
                    "popularity": item["popularity"],
                    "followers": item["followers"]["total"],
                    "artist_uri": item["uri"],
                }
                artist_list.append(artist)
            print(f"\tRead {len(df)}")
            if artist_list:
                artist_pages.append(pd.DataFrame(artist_list))

        if artist_pages:
            df = pd.concat([df, *artist_pages], ignore_index=True)

        df.to_parquet(artists_cache_path)
        return df

    def fetch_artists_like(self, artist_uri: str):
        res = self._spotify.artist_related_artists(artist_uri)
        return res

    def fetch_library_dataframe(self, cache_only: bool):
        df = self._get_library_tracks(cache_only)
        if df.empty:
            return df.reindex(
                columns=[
                    *df.columns,
                    "release_date",
                    "album_genres",
                    "genres",
                    "genres_artist1",
                ]
            )
        # print length of df
        album_ids_set = set(df["album_id"].to_list())
        albums = self._get_albums(album_ids_set, cache_only)
        df = pd.merge(df, albums, left_on="album_id", right_on="album_id", how="left")
        # Read the Features
        # features = self._get_features(set(df["track_id"].to_list()), cache_only)
        # df = pd.merge(df, features, left_on="track_id", right_on="track_id", how="left")
        # create a single set from columns artist_id and artist_id_1 in dataframe df
        artists_set = set(df["artist_id_1"].to_list())
        artists_set.update(df["artist_id"].to_list())
        artists = self._get_artists(artists_set, cache_only)
        df = pd.merge(
            df,
            artists,
            left_on="artist_id",
            right_on="artist_id",
            how="left",
            suffixes=("", "_artist"),
        )
        df = pd.merge(
            df,
            artists,
            left_on="artist_id_1",
            right_on="artist_id",
            how="left",
            suffixes=("", "_artist1"),
        )
        return df

    def _add_tracks(self, playlist_id: str, uris: list[str]):
        clean_uris = [uri for uri in uris if isinstance(uri, str) and uri]
        for start in range(0, len(clean_uris), 100):
            self._spotify.playlist_add_items(
                playlist_id, clean_uris[start : start + 100], position=start
            )

    def _delete_tracks(self, playlist_id: str, uris: list[str]):
        clean_uris = [uri for uri in uris if isinstance(uri, str) and uri]
        for chunks in [clean_uris[i : i + 100] for i in range(0, len(clean_uris), 100)]:
            self._spotify.playlist_remove_all_occurrences_of_items(playlist_id, chunks)

    def _create_playlist(self, name: str, description: str) -> dict[str, Any]:
        print(f"Creating playlist {name}")
        user_id = self._spotify.me()["id"]
        self._spotify.user_playlist_create(
            user=user_id, name=name, description=description, public=True
        )
        created = self._fetch_named_playlist(name, force_update=True)
        if created is None:
            raise RuntimeError(f"Spotify did not return newly created playlist {name}")
        return created

    def fetch_playlists(self) -> list[dict[str, Any]]:
        """
        Fetches the user's playlists from Spotify and returns a list of dictionaries containing information about each playlist.

        Args:
            access_token (str): The user's Spotify access token.

        Returns:
            List[dict[str, Any]]: A list of dictionaries containing information about each playlist, including the playlist's
            name, ID, and other metadata.
        """
        results = self._spotify.current_user_playlists()
        items = results["items"]
        while results is not None and results["next"]:
            results = self._spotify.next(results)
            items.extend(results["items"])
        return items

    def _fetch_playlist_tracks(
        self, playlist_name: str, dirty_cache=False
    ) -> pd.DataFrame | None:
        playlist = self._fetch_named_playlist(playlist_name, force_update=dirty_cache)
        if playlist is None:
            print(f"Couldn't find playlist {playlist_name}")
            return None
        snapshot_id = playlist["snapshot_id"]
        if (playlist.get("items") or playlist.get("tracks") or {}).get("total") == 0:
            return pd.DataFrame()
        os.makedirs(CONFIG_ROOT, exist_ok=True)
        if Path(playlist_name).name != playlist_name:
            raise ValueError(f"Invalid playlist cache name: {playlist_name}")
        playlist_cache_path = self.cache_dir / f"{playlist_name}.parquet"
        df: pd.DataFrame = pd.DataFrame()
        if not dirty_cache and os.path.exists(playlist_cache_path):
            df = pd.read_parquet(playlist_cache_path)
            if (
                "isrc" in df
                and len(df) > 0
                and df["snapshot_id"].iloc[0] == snapshot_id
            ):
                return df
        print(f"\tFetching tracks for {playlist_name}")
        results = self._spotify.playlist_items(
            playlist["id"], market=MARKET, additional_types=("track",)
        )
        tracks = results["items"]
        while results is not None and results["next"]:
            results = self._next_market_page(results)
            tracks.extend(results["items"])

        data: list[dict[str, Any]] = []
        for item in tracks:
            track = item.get("track") or item.get("item")
            if (
                not track
                or not track.get("uri")
                or track.get("type", "track") != "track"
            ):
                continue
            data.append(
                {
                    "snapshot_id": snapshot_id,
                    "track_id": track["id"],
                    "name": track["name"],
                    "track_uri": track["uri"],
                    "isrc": (track.get("external_ids") or {}).get("isrc"),
                    "original_id": (track.get("linked_from") or {}).get("id", None),
                    "original_uri": _original_uri(track),
                    "added_at": item["added_at"],
                }
            )
        df = pd.DataFrame(data)
        print("\tUpdating Playlist cache")
        df.to_parquet(playlist_cache_path)
        return df

    def _fetch_named_playlist(
        self, playlist_name: str, force_update=False
    ) -> dict[str, Any] | None:
        if force_update:
            self._playlists_cache = self.fetch_playlists()
        _playlists = self._playlists_cache
        if _playlists is None:
            raise ValueError("No playlists found")
        return next(
            (playlist for playlist in _playlists if playlist["name"] == playlist_name),
            None,
        )

    def unchanged_playlist_ids(self, names):
        """Require unique, unchanged source snapshots before appending overrides."""
        def snapshots(items):
            return sorted((p["name"], p["id"], p["snapshot_id"])
                          for p in items if p["name"] in names)

        before = snapshots(self._playlists_cache)
        after = snapshots(self.fetch_playlists())
        if before != after or len(after) != len(names) or {p[0] for p in after} != names:
            return {}
        return {name: pid for name, pid, _ in after}

    def append_override(self, name, playlist_id, uri):
        if not name.startswith("genre-"):
            raise ValueError(f"Not a genre override: {name}")
        playable = self._preferred.get(uri) or uri
        self._add_tracks(playlist_id, [playable])
        self._batch_members[name].update((uri, playable))

    def fetch_playlist_track_uris(
        self, playlist_name: str, dirty_cache=False
    ) -> set[str]:
        tracks_df = self._fetch_playlist_tracks(playlist_name, dirty_cache)
        if tracks_df is None or tracks_df.empty:
            return set()
        return set(tracks_df["track_uri"])

    def begin_batch(self, choices, index):
        self._batch_index = index
        self._batch_members = {}
        self._preferred = {
            uri: choice.playable for choice in choices for uri in choice.listings
        }

    def bucket_path(self, name):
        from urllib.parse import quote

        return (
            self.cache_dir
            / "genres"
            / ("genre-bucket-" + quote(name, safe=" &-") + ".parquet")
        )

    def save_bucket(self, name, tracks):
        from tempfile import NamedTemporaryFile

        path = self.bucket_path(name)
        path.parent.mkdir(exist_ok=True)
        with NamedTemporaryFile(dir=path.parent, delete=False) as temp:
            tmp = Path(temp.name)
        try:
            tracks[["track_uri", "original_uri", "isrc"]].drop_duplicates().to_parquet(
                tmp, index=False
            )
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)
        self._batch_members.pop("genre-bucket:" + name, None)

    def playlist_identifiers(self, playlist_name, dirty_cache=False):
        members = getattr(self, "_batch_members", None)
        if playlist_name.startswith("genre-bucket:"):
            if members is not None and playlist_name in members:
                return members[playlist_name]
            tracks = pd.read_parquet(
                self.bucket_path(playlist_name.removeprefix("genre-bucket:"))
            )
            identifiers = set(tracks.track_uri)
            if members is not None:
                members[playlist_name] = identifiers
            return identifiers
        if members is not None:
            if playlist_name not in members:
                tracks = self._fetch_playlist_tracks(playlist_name)
                if tracks is None:
                    raise ValueError(f"Missing source playlist {playlist_name}")
                members[playlist_name] = set(TrackIndex(tracks).parents)
            return members[playlist_name]
        tracks = self._fetch_playlist_tracks(playlist_name, dirty_cache)
        return set() if tracks is None else set(TrackIndex(tracks).parents)

    def _fill_blank_description(self, playlist, description):
        if not description or not description.strip():
            return
        if (playlist.get("description") or "").strip():
            return
        # Check again just before writing. An omitted field is not evidence of a blank.
        details = self._spotify.playlist(
            playlist["id"], fields="description", market=MARKET
        )
        if (
            not details
            or "description" not in details
            or (details["description"] or "").strip()
        ):
            return
        self._spotify.playlist_change_details(
            playlist["id"], description=description.strip()
        )
        playlist["description"] = description.strip()
        print(f"Filled blank description for {playlist['name']}")

    def update_playlist(
        self,
        lib: pd.DataFrame,
        playlist_name: str,
        new_tracks_df: pd.DataFrame,
        description: str | None = None,
        dedupe: bool = True,
        update_cache: bool = False,
        video_uris: set[str] | None = None,
    ) -> pd.DataFrame:
        playlist = self._fetch_named_playlist(playlist_name)
        if playlist is None:
            playlist = self._create_playlist(
                name=playlist_name, description=description or ""
            )
        elif description:
            self._fill_blank_description(playlist, description)
        existing = None
        try:
            existing = self._fetch_playlist_tracks(playlist_name)
        except SpotifyException as exc:
            if exc.http_status != 404:
                raise

        if existing is None:
            # The cached target can outlive the playlist itself. Refresh once,
            # recreate the managed target, and continue against the real ID.
            self._playlists_cache = self.fetch_playlists()
            playlist = self._fetch_named_playlist(playlist_name)
            if playlist is None:
                playlist = self._create_playlist(
                    name=playlist_name, description=description or ""
                )
            elif description:
                self._fill_blank_description(playlist, description)
            existing = self._fetch_playlist_tracks(playlist_name, dirty_cache=True)
            if existing is None:
                raise RuntimeError(f"Cannot read playlist {playlist_name}")
        preferred = getattr(self, "_preferred", {})
        if preferred and video_uris is None:
            new_tracks_df = new_tracks_df.copy()
            new_tracks_df["track_uri"] = new_tracks_df["track_uri"].replace(preferred)
        direct = (
            set(new_tracks_df.loc[new_tracks_df["original_uri"].isna(), "track_uri"])
            if ("original_uri" in new_tracks_df)
            else set()
        )
        remove, add = playlist_changes(
            lib,
            new_tracks_df,
            existing,
            dedupe,
            video_uris,
            getattr(self, "_batch_index", None),
            preferred_uris=direct | set(preferred.values()),
        )
        print(f"{playlist_name}: removing {len(remove)}, adding {len(add)}")
        try:
            if remove:
                self._delete_tracks(playlist["id"], remove)
            if add:
                self._add_tracks(playlist["id"], add)
        except SpotifyException as exc:
            if exc.http_status != 404:
                raise
            print(f"{playlist_name}: target disappeared; refreshing and recreating")
            self._playlists_cache = self.fetch_playlists()
            playlist = self._fetch_named_playlist(playlist_name)
            if playlist is None:
                playlist = self._create_playlist(
                    name=playlist_name, description=description or ""
                )
            elif description:
                self._fill_blank_description(playlist, description)
            existing = self._fetch_playlist_tracks(playlist_name, dirty_cache=True)
            if existing is None:
                raise RuntimeError(f"Cannot read playlist {playlist_name}")
            remove, add = playlist_changes(
                lib,
                new_tracks_df,
                existing,
                dedupe,
                video_uris,
                getattr(self, "_batch_index", None),
                preferred_uris=direct | set(preferred.values()),
            )
            print(f"{playlist_name}: retry removing {len(remove)}, adding {len(add)}")
            if remove:
                self._delete_tracks(playlist["id"], remove)
            if add:
                self._add_tracks(playlist["id"], add)
        if hasattr(self, "_batch_members"):
            # Later rules need membership only. Spotify snapshots invalidate
            # changed on-disk caches on the next run.
            self._batch_members[playlist_name] = set(TrackIndex(new_tracks_df).parents)
        elif remove or add or update_cache:
            self._fetch_playlist_tracks(playlist_name, dirty_cache=True)
        return new_tracks_df
