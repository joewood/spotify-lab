from datetime import datetime
from typing import Literal, cast

import numpy as np
import pandas as pd

from .like_history import like_dates
from .spotidf import (
    SpotifyClient,
    TrackIndex,
)


def _genre_in_list(track_genres: list[str] | None, test_genres: list[str]):
    if track_genres is None or len(track_genres) == 0:
        return "NONE" in test_genres
    for test_genre in test_genres:
        if test_genre in track_genres:
            return True
    return False


def _merge_genres(
    track: str,
    track_genres: list[str] | None,
    artist_genres: list[str] | None,
    album_genres: list[str] | None,
) -> list[str]:
    try:
        genres = set[str]()
        genres.update(
            track_genres if isinstance(track_genres, (list, np.ndarray)) else []
        )
        genres.update(
            artist_genres if isinstance(artist_genres, (list, np.ndarray)) else []
        )
        genres.update(
            album_genres if isinstance(album_genres, (list, np.ndarray)) else []
        )
        return list(genres)
    except (TypeError, ValueError) as e:
        print("Error merging genres: " + track)
        print(e)
        return []


class Spotilab:
    _lib: pd.DataFrame
    _client: SpotifyClient
    _index: TrackIndex
    _batch: bool

    def __init__(self, *, library_write=False) -> None:
        self._client = SpotifyClient(library_write=library_write)

    def maintain(self):
        from .recordings import apply_cleanup, catalog_choices, purge_noise, resolve

        choices, review = resolve(self._lib)
        planned = catalog_choices(self._client, self._lib, choices)
        print(
            f"Duplicate groups: {len(planned)}, skipped: {len(review)}, "
            f"new likes: {sum(c.new_like for c in planned)}, "
            f"for Noise: {sum(c.noise for c in planned)}"
        )
        purge_noise(self._client)
        if planned:
            try:
                apply_cleanup(self._client, self._lib, planned)
            finally:
                self.fetch_library(cache_only=False)
            saved = set(self._lib.original_uri.fillna(self._lib.track_uri))
            if any(
                c.keep not in saved or saved.intersection(c.remove) for c in planned
            ):
                raise RuntimeError("Spotify library did not match verified cleanup")

    def start_batch(self, *, date_budget=0, commands=(), cache_only=True):
        from .recordings import resolve
        from .release_dates import release_dates

        choices, review = resolve(self._lib)
        print(f"Preferred saved recordings: {len(choices)}, for review: {len(review)}")
        self._index = TrackIndex(
            self._lib,
            blocked=[code for codes, _ in review for code in codes.split(" / ")],
        )
        self._client.begin_batch(choices, self._index)
        self._lib = self._lib.copy()
        if any(ref.kind == "instrumentalness" for cmd in commands for ref in cmd.refs):
            ids = self._lib.track_id
            features = self._client._get_features(set(ids.dropna()), cache_only)
            scores = features.set_index("track_id").instrumentalness
            self._lib["instrumentalness"] = pd.to_numeric(ids.map(scores), errors="coerce")
            print(f"Instrumentalness available for {self._lib.instrumentalness.count()}/{len(ids)} tracks")
        if {"release_date", "name", "album", "isrc"} <= set(self._lib):
            self._lib["recording_date"] = release_dates(
                self._lib, self._client.cache_dir, budget=date_budget
            )
        self._lib["genres"] = (
            self._lib.apply(
                lambda row: _merge_genres(
                    row["name"],
                    row["genres"],
                    row["genres_artist1"],
                    row["album_genres"],
                ),
                axis=1,
            )
            if not self._lib.empty
            else None
        )
        self._batch = True

    def full_refresh(self, playlists=()):
        self._lib = self._client.full_refresh(playlists)
        return self._lib

    def fetch_library(self, cache_only=False) -> pd.DataFrame:
        self._lib = self._client.fetch_library_dataframe(cache_only)
        return self._lib

    def _exclude_playlists(
        self, df: pd.DataFrame, exclude_playlists: list[str], dirty_cache=False
    ) -> pd.DataFrame:
        if exclude_playlists is None or len(exclude_playlists) == 0:
            return df
        uris = {
            uri
            for playlist_name in exclude_playlists
            for uri in self._client.playlist_identifiers(playlist_name, dirty_cache)
        }
        index = getattr(self, "_index", None) or TrackIndex(df)
        mask = index.matches(df, uris)
        df = df.loc[~mask]
        return df

    def _include_playlists(
        self, df: pd.DataFrame, include_playlists: list[str]
    ) -> pd.DataFrame:
        if include_playlists is None or len(include_playlists) == 0:
            return df
        uris = {
            uri
            for playlist_name in include_playlists
            for uri in self._client.playlist_identifiers(playlist_name)
        }
        index = getattr(self, "_index", None) or TrackIndex(df)
        mask = index.matches(df, uris)
        df = df.loc[mask]
        return df

    def update_playlist(
        self,
        playlist_name: str,
        new_tracks_df: pd.DataFrame | None = None,
        exclude_holiday=True,
        exclude_noise=False,
        added_after=None,
        released_between: tuple[datetime | None, datetime | None] | None = None,
        sort_key: Literal["popularity"] | None = None,
        sort_ascending=False,
        limit: int | None = None,
        artists: list[str] | None = None,
        # artists_like: list[str] | None = None,
        albums: list[str] | None = None,
        tracks: list[str] | None = None,
        include_genres: list[str] | None = None,
        include_playlists: list[str] | None = None,
        exclude_genres: list[str] | None = None,
        update_cache: bool = False,
        exclude_playlists: list[str] | None = None,
        video_uris: set[str] | None = None,
        description: str | None = None,
    ):
        if new_tracks_df is None:
            new_tracks_df = self._lib

        excluding = [*(exclude_playlists or [])]

        if include_playlists is not None and len(include_playlists) > 0:
            new_tracks_df = self._include_playlists(new_tracks_df, include_playlists)
        if exclude_holiday:
            excluding.append("Holiday Songs")
        if exclude_noise or added_after is not None:
            excluding.append("Noise")
        new_tracks_df = self._exclude_playlists(new_tracks_df, excluding, update_cache)

        if not getattr(self, "_batch", False) and not new_tracks_df.empty:
            new_tracks_df = new_tracks_df.copy()
        if include_genres is not None and len(include_genres) > 0:
            mask = new_tracks_df["genres"].apply(
                lambda genres: _genre_in_list(genres, include_genres)
            )
            new_tracks_df = cast(pd.DataFrame, new_tracks_df.loc[mask])
        if exclude_genres is not None and len(exclude_genres) > 0:
            mask = new_tracks_df["genres"].apply(
                lambda genres: _genre_in_list(genres, exclude_genres)
            )
            new_tracks_df = cast(pd.DataFrame, new_tracks_df.loc[~mask])

        if released_between is not None:
            if released_between[0] is not None:
                new_tracks_df = cast(
                    pd.DataFrame,
                    new_tracks_df.loc[
                        new_tracks_df["release_date"] >= released_between[0]
                    ],
                )
            if released_between[1] is not None:
                new_tracks_df = cast(
                    pd.DataFrame,
                    new_tracks_df.loc[
                        new_tracks_df["release_date"] < released_between[1]
                    ],
                )
        if added_after is not None:
            new_tracks_df = cast(
                pd.DataFrame,
                new_tracks_df.loc[
                    like_dates(new_tracks_df) >= pd.to_datetime(added_after, utc=True)
                ],
            )

        if artists is not None and len(artists) > 0:
            # filter the new_tracks_df dataframe to only include rows where the artist or artist_1 column is in the artists list
            if include_genres is not None and len(include_genres) > 0:
                new_tracks_df = cast(
                    pd.DataFrame,
                    pd.concat(
                        [
                            new_tracks_df,
                            self._lib[
                                self._lib["artist"].isin(artists)
                                | self._lib["artist_1"].isin(artists)
                            ],
                        ]
                    ),
                )
            else:
                new_tracks_df = cast(
                    pd.DataFrame,
                    new_tracks_df[
                        new_tracks_df["artist"].isin(artists)
                        | new_tracks_df["artist_1"].isin(artists)
                    ],
                )

        if albums is not None and len(albums) > 0:
            new_tracks_df = cast(
                pd.DataFrame,
                pd.concat(
                    [new_tracks_df, self._lib[(self._lib["album"].isin(albums))]]
                ),
            )

        if tracks is not None and len(tracks) > 0:
            new_tracks_df = cast(
                pd.DataFrame,
                pd.concat([new_tracks_df, self._lib[(self._lib["name"].isin(tracks))]]),
            )

        if video_uris is not None:
            # Video availability is listing-specific, even with a shared ISRC.
            if not self._lib["track_uri"].isin(video_uris).any():
                raise ValueError(
                    "No video listings match this library. Check the video file."
                )
            new_tracks_df = cast(
                pd.DataFrame,
                new_tracks_df.loc[new_tracks_df["track_uri"].isin(video_uris)],
            )

        if sort_key is not None:
            new_tracks_df = new_tracks_df.sort_values(
                by=[
                    sort_key,
                    (
                        "first_liked_at"
                        if "first_liked_at" in new_tracks_df
                        else "added_at"
                    ),
                ],
                ascending=sort_ascending,
            )
        if limit is not None:
            index = TrackIndex(self._lib, new_tracks_df)
            unique = ~new_tracks_df["track_uri"].map(index.key).duplicated()
            new_tracks_df = cast(pd.DataFrame, new_tracks_df.loc[unique].head(limit))
        return self._client.update_playlist(
            lib=self._lib,
            playlist_name=playlist_name,
            new_tracks_df=new_tracks_df,
            update_cache=update_cache,
            video_uris=video_uris,
            description=description,
        )

    def fetch_track_uris(self, playlist_name: str, dirty_cache=False):
        return self._client.fetch_playlist_track_uris(playlist_name, dirty_cache)

    def get_library_duplicates(self) -> pd.DataFrame:
        """Get a DataFrame of duplicate tracks in the user's library"""
        # check the library dataframe for duplicates based on the song title and artist name
        duplicates = self._lib[
            self._lib.duplicated(subset=["name", "artist"], keep=False)
        ]
        print(duplicates.head(30))
        return duplicates
