# **Spotify Lab:** Auto Playlists in Spotify

A Python CLI that builds Spotify playlists from your saved tracks.

## To Run

Set your Spotify client ID in PowerShell.

```powershell
$env:SPOTIPY_CLIENT_ID = "your-client-id"
```


## Refreshing the cache

Run `uv run python auto-list.py update-cache` for a normal refresh. To rebuild
saved tracks, albums and artists from scratch, run

```sh
uv run python auto-list.py update-cache --full
```

This keeps your Spotify login and clears cached tracks for current playlists.
They reload on next use. To reload specific playlists immediately, append
`--playlist "Noise" --playlist "Holiday Songs"`. The refresh only reads Spotify.
If downloading fails, the previous cache stays in place.

## Creating Playlists

See [run.bat](run.bat) for examples or run `uv run python auto-list.py playlist --help`.


### Video-only playlists (experimental)

The filter uses a local list of exact Spotify track IDs. To collect them, open
Liked Songs in the English Spotify web player. First check that a known video
shows a **Music video** or **Video** badge in its row. If so, review and run
[video-badges.js](video-badges.js) as a browser DevTools Sources snippet on
that page. Keep the tab active while it scrolls. It reads displayed labels
and downloads a text file locally. Compare the logged scan count with your
library size before replacing an earlier file. Slow loading can skip rows.

Put the downloaded `spotify-videos.txt` in the project directory, then run

```sh
uv run python auto-list.py playlist "Videos" --video-only --include-holidays
```

Alternatively, supply `--video-file "path/to/list.txt"` with one Spotify track
link, URI or ID per line. You can maintain this manually if badges are hidden.
Use the audio track listing that has the video option. The command filters
before applying the limit. It does not force Spotify to play in video mode.

Repeat the scan to pick up new videos. Neither cache refresh option updates
this file. Missing listings are excluded, so a partial scan can remove tracks
from the generated playlist. A video flag on one release does not carry over
to another release with the same recording code.

## Install and Develop on Windows

```cmd
rem if necessary
winget install -e --id git.git
winget install -e --id Python.Python.3.13
winget install -e --id astral-sh.uv

rem install/update dependencies from pyproject.toml + uv.lock
uv sync --locked

rem run without activating .venv
uv run python auto-list.py duplicates
uv run python auto-list.py playlist "Genreless" --genre "NONE"
```

## Dependency Management

Use `uv add <package>` or `uv remove <package>` to manage direct dependencies.
Commit both `pyproject.toml` and `uv.lock`. Run `uv sync --locked` to install
the locked versions and `uv run python -m unittest` to run the offline tests.
