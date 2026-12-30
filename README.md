# **Spotify Lab:** Auto Playlists in Spotify

A Python CLI that builds Spotify playlists from your saved tracks.

## To Run

Set your Spotify client ID in PowerShell.

```powershell
$env:SPOTIPY_CLIENT_ID = "your-client-id"
```


## Daily playlists

Edit [run.md](run.md). The first paragraph under a playlist heading becomes
its description. Wrapped lines join with spaces. Start with rule bullets to
omit the description. Later paragraphs are notes and stay out of Spotify. Generate
the plan offline and review [run.yaml](run.yaml) before running maintenance.

```sh
uv run --locked python auto-list.py generate
```

When ready to change Spotify, use the reviewed file directly.

```sh
uv run --locked python auto-list.py maintain
```

Generation never logs into Spotify. Maintenance never regenerates YAML. Use
`generate --source custom.md --output custom.yaml` and `maintain --yaml custom.yaml`
for a separate plan. Use `batch --yaml run.yaml --compile-only` for offline
validation and `batch` for live playlist sync without library maintenance.

New playlists use the YAML description. Existing playlists get one only when
Spotify confirms a null, empty or whitespace-only description. Existing text
including old Generated labels stays untouched. Missing YAML descriptions
are optional. Regenerating YAML replaces any edits made only in the YAML.

Each batch shares one Spotify client, joined library and recording index.
Later rules can use earlier results in memory. Add `--full` for a fresh cache.
Use `--group Holidays` to limit the playlist sync. With `maintain`, library
maintenance still runs for the entire library.

## Raspberry Pi and Codex CLI

Copy the Python files, pyproject.toml, uv.lock, run.md, run.yaml, AGENTS.md
and shell scripts to the Pi. Configure SPOTIPY_CLIENT_ID in the job environment.
Make sure uv is on cron's PATH. Run `uv sync --locked` and authenticate
interactively once as the user that owns the cron job. A copy of .env alone
does not export variables. Keep the current working cron environment.

Run `sh ./run.sh` for daily maintenance. This directly runs `maintain`
and uses the saved YAML. It can change Liked Songs, Noise and playlists.
It needs no model call. Use the separate `batch` command for playlist-only sync.

## Review your library

Preview the digest locally without accessing Spotify or Codex.

```sh
uv run --locked python auto-list.py review
```

For a read-only AI report, install and sign in to Codex CLI and run
`sh ./review-library.sh` or `uv run --locked python auto-list.py review --codex`.
It sends the digest to Codex, including playlist rules, recent artist names,
genre totals and ambiguous titles. It excludes cached Noise and Holiday Songs
from trends when available. The report compares two 28-day windows of saved
tracks, suggests new playlists and flags possible duplicates. Review suggestions
manually. The review never launches maintenance.

Example cron entries for daily maintenance and an optional Sunday report follow.
Use the existing cron environment and replace the old daily command instead of
scheduling it twice. Daily maintenance works even if Codex
is unavailable. Both use the same lock to avoid reading a half-refreshed cache.

```cron
0 5 * * * cd /home/joe/spotify_lab && flock -n .daily.lock sh ./run.sh >> daily.log 2>&1
0 8 * * 0 cd /home/joe/spotify_lab && flock .daily.lock sh ./review-library.sh >> library-reviews.md 2>> review.log
```

To have Codex edit rules without syncing Spotify, run this in the repository.

```sh
codex exec --sandbox workspace-write "Read AGENTS.md. Add a jazz playlist for the last 90 days by release date. Compile run.yaml and run the offline tests only."
```

See [Codex non-interactive usage](https://developers.openai.com/codex/noninteractive/)
for the execution model. Review changes before deploying the updated files.

## Preferred listings and Noise

Run `uv run --locked python auto-list.py duplicates --ambiguous` to list only
the groups skipped by the resolver, including all reasons, album names,
durations and saved IDs. An arrow shows a Spotify relink. This command reads
the last local track cache without logging in or changing Spotify.

```sh
uv run --locked python auto-list.py clean-library
uv run --locked python auto-list.py batch --maintain
```

The first command previews the matching decisions. The second runs daily
maintenance and the playlist sync. Without `--maintain` the batch only writes
generated playlists. The standalone `clean-library --apply` handles duplicate
likes without running the suite or expiring old Noise entries.

Maintenance groups saved releases by ISRC and shared playable Spotify URI.
The pure function `recordings.choose_winner(group)` takes a DataFrame of track
metadata and returns a playable URI and reason, or `None` and an explanation.
Saved tracks and US catalog results use the same rules.

- Artist credit conflicts or linked ISRCs require a unique popularity leader.
  Spotify popularity estimates demand. It does not report lifetime streams.
- For distinct playable listings more than five seconds apart, the most popular
  must also be strictly the longest. Ties and missing scores go to review.
- Different ISRCs need a shared playable listing. Different titles across
  distinct listings stay separate even if the code matches. Soundtrack credits
  and curly quotes are normalized. Explicit status and playability still matter.

Normal playlist updates prefer the selected listing, including upgrades of
existing entries. Spotify relinks and video-only matches are respected.

Library writes may require a new login. A JSON backup in ~/.spotilab records
the old IDs and dates. The runner saves and verifies a new preferred listing
before dropping duplicate likes, then checks membership again. A changed
library is refreshed once before the playlist run. Failures can leave earlier
groups updated. Re-liking or replacing an entry changes its date.

New likes for recordings first saved at least 14 days ago are added to Noise
before removal of the earlier likes. The earliest original saved date controls
this rule. Entries older than one calendar year in Noise expire during
maintenance. If any copy of the same stored ID is recent or undated, it stays.
Noise expiry never removes a like.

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

See [run.md](run.md) for examples or run `uv run python auto-list.py playlist --help`.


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
