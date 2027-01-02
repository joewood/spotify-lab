# Spotify Lab

Like a song once and let it find its way into the playlists you listen to.
Spotify Lab turns **Liked Songs** into a collection you can browse by discovery
date, release date, genre, artist or season. You decide what belongs in each
playlist by writing rules in [playlists.md](playlists.md). The same song can belong in
several places.

Suppose you discover a 1994 single today. On the next sync it can appear in
**New In Review**, **1990s** and a favourite artist's playlist. After 13 days
it leaves New In Review and can move into **Recently Added**. Six months after
you liked it, it leaves Recently Added too. You still have the song in Liked
Songs, and it still qualifies for the decade and artist playlists.

That distinction between *new to me* and *newly released* drives the collection.

## What you curate and what the tool manages

| Collection | Role |
| --- | --- |
| **Liked Songs** | The music you want to keep. This is the starting point for every selection. Full maintenance can consolidate duplicate likes. |
| **Source playlists** | Lists you curate to give the rules extra context. For example, putting a liked song in **Holiday Songs** normally keeps it out of everyday mixes. |
| **Noise** | A temporary exclusion list for familiar tracks that would otherwise look like new discoveries. You and the maintenance job can both add to it. |
| **Playlists ending in (A)** | Automatically maintained selections. Change their rules to make lasting changes. A manual addition or removal can be reversed on the next sync. |

The tool finds playlists by name. It adds missing tracks at the top, removes
tracks that no longer qualify and leaves unchanged entries in place. That
preserves the date each continuing track joined the playlist. A replacement
listing gets a new date. Removing a rule stops managing its playlist without
deleting it.

## Checking different recording codes

Run `uv run --locked spotify-lab duplicates --musicbrainz` to compare
saved listings with matching primary artist, normalized title and explicit flag.
The command sends candidate ISRCs to the public MusicBrainz API and caches
results locally for 30 days. No MusicBrainz login is required.

For artists tagged classical, the report also considers performances more
than five seconds apart and checks the linked work. It flags possible remixes
and uncertain matches for review. Outside classical, a shared composition
alone cannot establish a duplicate. This report does not change Spotify or
automatic cleanup decisions.

Use `uv run --locked spotify-lab clean-library --musicbrainz` for a preview
restricted to isolated pairs confirmed by a common recording or classical
work. The usual winner and playback checks still apply. For a specific
reviewed pair use `clean-library --cross-isrc CODE1 CODE2`. This also permits
a missing MusicBrainz entry for matching non-classical tracks with the same
artist credits, normalized title and explicit flag within five seconds.
Conflicting MusicBrainz evidence blocks that fallback.

Append `--apply` to either preview command to change Liked Songs. The tool
backs up the library, verifies the preferred listing and records approved
Spotify URI links in `~/.spotilab/recording-links.json`. Keep that file with
your first-like history. Subsequent syncs recognize both listings in Noise,
discovery rules and ordinary duplicate cleanup. Run the preview on the
machine that performs maintenance so it uses the same local files.

## Why Noise exists

Spotify can list one recording on a single, an album and a compilation.
If maintenance replaces two older likes with a better listing, Spotify may
give that listing today's saved date. A song you've known for years could
suddenly appear at the top of your discovery playlists.

Discovery playlists use the earliest known like across listings of the same
recording. Saving another release or re-liking the same track doesn't restart
the clock. The first refresh builds `first-likes.parquet` from the library,
the previous cache and local Liked Songs backups. Full refreshes preserve it.
Copy this file when moving to another machine. If no snapshot captured an
earlier like, the tool can't recover that date from Spotify.

**Noise lets you keep a song while hiding it from discovery.** You can also
add tracks yourself, for example after saving a whole album of old favourites.
They remain eligible for artist, genre and decade playlists. Discovery rules
subtract `playlist:"Noise"` explicitly. A date filter alone only tests age.

Three dates control what happens during maintenance.

- **First liked.** If the earliest like in a duplicate group is at least 14 days
  old, a newly liked replacement goes into Noise. More recent discoveries stay
  eligible. Keeping a listing you already liked doesn't reset its saved date.
- **Added to Noise.** Entries expire after one calendar year. A recent or
  undated copy of the same stored ID protects it from removal. Expiry only
  removes the entry from Noise.
- **Saved on Spotify.** The tool keeps the current listing's saved date for
  verification. Recently Added measures its six calendar months from the
  recording's first known like, even after Noise expires.

## A guide to the playlists

These are the roles in the [current collection](playlists.md). Names below omit the
automatic ` (A)` suffix. Rules can appear in any order. The dependency graph
computes each selection before the rules that consume it.

### Discoveries and new releases

| Playlist | What you'll find |
| --- | --- |
| **New In Review** | The last 13 days of likes, a short list for giving discoveries another listen. |
| **Recently Added** | Likes from the last six calendar months, excluding New In Review and the separately curated **Classical** playlist. Both discovery lists exclude Noise and Holiday Songs. |
| **Good Year** | Music released in the last 365 days, whenever you liked it. |
| **New Mix Takes** | The same release window after taking out Movies, Guitarra Clasica and Classical Music. |
| **Genreless** | Liked recordings outside all ten genre buckets after manual assignments, excluding Holiday Songs. Add a recording to a linked `genre-` playlist to classify it. |

### Genres, decades and artists

Run `uv run --locked spotify-lab genre-report` to write a private, Git-ignored
`genre-report.md` from the latest local library and bucket snapshots. The
report separates unreferenced tags from uncategorized recordings. It counts
Holiday Songs as coverage even when a track has no genre bucket. Tags in
the review section stay out of the suggested automatic changes.
It includes proposed expressions, examples and an agent brief. Review the
counts before editing rules. `genre-suggestions.yaml` supplies editorial
suggestions only and has no effect on maintenance.

[genre-buckets.md](genre-buckets.md) defines local sets of liked
recordings. Generation writes these rules to [genre-buckets.yaml](genre-buckets.yaml).
Each batch builds the required buckets and stores their identifiers under
`~/.spotilab/genres/genre-bucket-<name>.parquet`. Only the selections in [playlists.yaml](playlists.yaml)
become automatic Spotify playlists.

Use `genre-bucket:"Jazz & Swing" | genre-bucket:"Easy Listening"` to take the union of two sets,
or `library - genre-bucket:"Movies"` to filter film music out. You can mix these
references with actual Spotify playlist names. A bucket can use another
bucket, so Movies takes precedence over automatic Classical Music matches.

The linked **genre-** playlists take priority. Adding a liked song to
one or more of them replaces its automatic bucket assignments. Removing the
last assignment restores tag matching. The Genres group applies this policy
automatically. Both automatic and manual selections include holiday music.
Subtract `playlist:"Holiday Songs"` in individual playlist expressions to keep
it out of everyday mixes.

### Gradual Genreless cleanup

When maintenance includes Genreless, it checks up to five playable recordings
per run against [MusicBrainz](https://musicbrainz.org/doc/MusicBrainz_API).
It sends the ISRC and, when needed, a MusicBrainz artist ID. A unique recording
must match the title, primary artist and duration within five seconds. When
a solo recording has no genres, artist genres need at least two votes.

Only a single matching bucket under the current rules qualifies. Maintenance
adds the track to that existing **genre-** playlist and recalculates the
selections before syncing. It never removes override entries. To correct a
choice, remove it from that playlist and put it in the desired one.
The local `musicbrainz-genres/added.txt` history prevents adding the same
ISRC again on that machine. Other lookups rotate after 30 days, with
unchecked recordings first. An outage pauses the lookups without blocking
the playlist sync. Ordinary `batch`, reports and previews skip this step.

**1960s** through **2020s** use the same dates as `released >=` and
`released <`. The first bucket includes everything before 1970. All seven
exclude Movies, Guitarra Clasica and Classical Music.

For tracks or albums marked as remasters, both filters prefer an earlier
MusicBrainz first release date when the ISRC identifies one recording, the
title matches and available durations agree within five seconds. A year alone
counts from January 1 and a month from its first day, without moving an
existing Spotify date earlier within that same year or month. Spotify's album
date remains the fallback. MusicBrainz can lack earlier releases of a recording,
so even a matched remaster can still fall in a later decade.

Maintenance checks up to 12 ISRCs per run, prioritizing uncached remasters
(newest listings first) before refreshing the oldest cached results. Other batches use only cached evidence. The original Spotify metadata
and the date you liked the song stay unchanged.

The [artist rules](playlists.md#artists) use three different approaches.

| Approach | Playlists |
| --- | --- |
| Follow one artist | Tangerine Dream, Massive Attack, Doves, Laura Marling, Depeche Mode, Madonna, Ludovico Einaudi and Pink Floyd. |
| Follow a band or family into related projects | Radiohead, Duran Duran, Michael Jackson, Tears For Fears, Beatles, Genesis and Alison Moyet. Beatles includes Wings and solo work. Radiohead reaches into The Smile and Modeselektor. |
| Put artists in conversation | Pet Shop Boys & Erasure, Queen & Bowie, Sade & Corinne and Blur vs Oasis pair favourites. Bubble Grunge 2 brings together six handpicked artists. |

### Seasonal listening

**Holiday Songs** and **December Songs** are curated sources. **December**
combines the liked tracks in either list. Everyday expressions explicitly subtract Holiday Songs.

| Playlist | Role |
| --- | --- |
| **December Classical** | The classical, orchestral, soundtrack and guitar selections. |
| **December This Year** | Seasonal tracks liked in the last 370 days, including older recordings. |
| **December New** | Seasonal releases from the last 600 days. |
| **December Classics** | Pre-1990 releases outside December Classical. |
| **December Pop** | The collection minus December Classical and the curated **Variations on a Christmas Theme**. |
| **December New Pop** | The pop selection limited to releases from the last 740 days. |
| **Christmas Orphans** | A checklist of tracks missing from Christmas Blanket, Gen Xmas 🎄, Variations on a Christmas Theme, Modern Indie Christmas, Christmas Classics and December Chill. |

## Set up your own collection

1. Install Python 3.12 or later and [uv](https://docs.astral.sh/uv/). Run
   `uv sync --locked` in the project directory.
2. Configure your Spotify app with the redirect URI
   `http://127.0.0.1:8000/hub/oauth_callback` or set `SPOTIPY_REDIRECT_URI` to
   your registered callback. Set `SPOTIPY_CLIENT_ID` in the environment.
   For example, in PowerShell use `$env:SPOTIPY_CLIENT_ID = "your-client-id"`.
3. Adapt [playlists.md](playlists.md) and [genre-buckets.md](genre-buckets.md) to your library. Create **Noise** and **Holiday Songs**
   and check the other named sources, or change the rules to use your own lists.
   A missing source can stop a batch. **Spotify Lab creates new playlists as public.**
4. Generate and review the plan before your first sync. On the first command
   that contacts Spotify, sign in interactively. The local cache and login
   live in the `.spotilab` directory under your home folder.

## Run the CLI

Run `uv run --locked spotify-lab --help` from the project root. The installed
`spotify-lab` command and `python -m spotify_lab` use the same entry point.
The CLI resolves Markdown, YAML and video inputs relative to the working
directory. The shell and batch launchers switch to the project root for you.

## Write a rule, then choose what to sync

Here is the current Recently Added rule in [playlists.md](playlists.md).

```markdown
### Recently Added

The last six months of discoveries, once they've had their turn on New In Review.

    (library & added >= T-6M)
    - playlist:"New In Review (A)"
    - playlist:"Classical"
    - playlist:"Noise"
    - playlist:"Holiday Songs"
```

The heading supplies the name. The optional first paragraph becomes the
Spotify description. Wrapped lines join with spaces. Later paragraphs stay
local. Spotify Lab fills a blank description only after checking it on Spotify.
Existing text stays intact, even if you change the paragraph.

Indent the expression by four spaces. Each source selects recordings in Liked
Songs. Use double quotes for names, including names containing punctuation.
The operators in order of precedence are intersection (`&`), difference (`-`)
and union (`|`). Operators of equal precedence group from the left. Use
parentheses to specify another order. For example, `(artist:"Queen" |
artist:"David Bowie") - playlist:"Noise"` excludes Noise from both artists.

| Source | Selects |
| --- | --- |
| `library` | All liked recordings |
| `playlist:"Classical"` | Membership in a Spotify source |
| `playlist:"New In Review (A)"` | Result of a generated playlist in this run |
| `genre-bucket:"Jazz & Swing"` | A local bucket defined in genre-buckets.yaml |
| `genre:"jazz"`, `genre:"NONE"` | Merged genre tags or missing tags |
| `artist:"Sade"`, `album:"Avalon"`, `track:"Magic"` | Exact artist, album or title matches |
| `added >= T-6M` | First known like on or after the cutoff |
| `released >= T-365`, `released < 1990-01-01` | Recording release date. Both date fields accept `<`, `<=`, `>` and `>=` |
| `min-duration_ms:60000`, `max-duration_ms:300000` | Inclusive duration bounds |
| `instrumentalness > 0.8` | Spotify's estimate from 0 to 1. Supports `<`, `<=`, `>` and `>=`. Missing scores match no comparison. |
| `video` | Confirmed listings in the local video file |

When selected rules use `instrumentalness`, maintenance and fresh batches fetch
missing audio features in groups of up to 100 tracks. Successful pages persist
in `features.parquet` across refreshes. A Spotify 403 stops feature requests
for that run. Cached batches and explanations use only saved scores.
New Dinner Party inherits Dinner Party's instrumentalness exclusion. Instrumentals
also accepts Other Instrumental picks with missing scores.

Dates accept `YYYY-MM-DD`, `T-13` for days or `T-6M` for calendar months.
Outside the indented expression, optional bullets `- sort: popularity` or
`- sort: duration_ms`, `- sort-ascending`, `- limit: 100` and
`- video-file: path/to/file` set top-level YAML fields. Sorting precedes limiting.

The runner combines both YAML files into one dependency graph. A cycle or
unknown bucket or generated target fails validation before Spotify login.
A group run computes upstream results and publishes only the selected group's
Spotify playlists. Playlist writes begin after all selected rules evaluate.
Library cleanup in maintenance still comes before playlist evaluation.

```sh
# Offline, omit the name to inspect the entire graph
uv run --locked spotify-lab graph "Recently Added"
uv run --locked spotify-lab graph "Recently Added" --mermaid
# Cached likes and current playlist inputs, without editing Spotify
uv run --locked spotify-lab explain "Recently Added"
```

**Generate offline** and inspect [playlists.yaml](playlists.yaml) and [genre-buckets.yaml](genre-buckets.yaml). Regeneration replaces
edits made directly in YAML. Live commands use the saved YAML as reviewed.

```sh
uv run --locked spotify-lab generate
```

**Choose one live command.** Use `batch` to sync generated playlists while
leaving Liked Songs and Noise alone. Use `maintain` for the full routine,
including duplicate cleanup and Noise expiry before the same playlist sync.

| Task | Command |
| --- | --- |
| Rebuild local buckets from cached likes and current playlist inputs | `uv run --locked spotify-lab batch --yaml genre-buckets.yaml --cached` |
| Sync playlists only | `uv run --locked spotify-lab batch` |
| Run full maintenance | `uv run --locked spotify-lab maintain` |
| Sync just the seasonal playlists | `uv run --locked spotify-lab batch --group Holidays` |
| Validate existing YAML offline | `uv run --locked spotify-lab batch --yaml playlists.yaml --compile-only` |

Each run shares a Spotify client and a loaded library. A changed library is
refreshed after duplicate cleanup for verification. For a scheduled daily run,
use `maintain` with the same environment and account as the interactive setup.
Avoid overlapping runs. The `run.sh` shortcut runs maintenance and
`run.bat` runs playlist-only sync.

## How duplicate cleanup works

A Spotify URI identifies a listing. An ISRC identifies a recording, and
Spotify can redirect several listings to one playable URI. Spotify Lab
uses both signals to group possible duplicates and searches the US catalog
for a preferred listing. Spotify's popularity score is a proxy for demand.
It isn't a lifetime play count. Album names and release types play no part in
matching or ranking, even when popularity scores tie.

The [resolver](spotify_lab/recordings.py) checks titles, playability and explicit status.
It normalizes soundtrack credits and curly quotes. Conflicting artist credits
or linked ISRCs require a unique popularity leader. If distinct listings
differ by more than five seconds, the leader must also be the longest.
Uncertain groups stay in Liked Songs for review.

Before removing duplicate likes, maintenance backs up saved IDs and dates to
a local JSON file. It verifies the preferred listing is saved before removing
other copies and checks again afterwards. A failure can leave earlier groups
updated. Re-liking a track can change its saved date.

### When Spotify plays a different listing

[Spotify relinking](https://developer.spotify.com/business/documentation/web-api/concepts/track-relinking)
can leave the original ID saved while a different ID plays in the US.
To preview moving one like to its playable listing, use either ID or track URI.

```sh
uv run --locked spotify-lab clean-library --promote-relinks TRACK_ID
```

Add `--apply` to save the verified direct listing and confirm both likes
before removing the original. Local history keeps the first known like date.
Replacements first liked at least 14 days ago also go to Noise.
Omitting the ID previews all candidates without checking each destination.
Applying without an ID verifies all candidates and can reset many Spotify
saved dates. Daily maintenance leaves single relinked likes alone.

## Inspect and troubleshoot

Prefix these commands with `uv run --locked spotify-lab`.

| Command | What it does |
| --- | --- |
| `clean-library` | Preview duplicate decisions using fresh Spotify data. Adding `--apply` changes Liked Songs and can add replacements to Noise. |
| `duplicates --ambiguous` | Show skipped groups, reasons, durations and saved IDs from the local cache. |
| `update-cache` | Refresh saved tracks and reuse cached album and artist details. Append `--playlist "Noise"` to refresh that list too. |
| `update-cache --full` | Rebuild the data cache while retaining the login. Current playlist caches reload on demand. |
| `playlist --help` | Show filters for individual playlists. |
| `review` | Compare the latest 28 days of saves with the previous 28 days using local data. |

### Optional library review

`review --codex` sends the digest to Codex CLI for a read-only report. It
includes playlist rules, recent artist names, genre totals and ambiguous
titles. Trends exclude cached Noise and Holiday Songs when available. The
report suggests new playlists and highlights recordings to check. It never
runs maintenance. See [AGENTS.md](AGENTS.md) for the operator instructions.

### Video-only playlists (experimental)

The filter uses a local list of exact Spotify track IDs. To collect them, open
Liked Songs in the English Spotify web player. First check that a known video
shows a **Music video** or **Video** badge in its row. If so, review and run
[video-badges.js](tools/video-badges.js) as a browser DevTools Sources snippet on
that page. Keep the tab active while it scrolls. It reads displayed labels
and downloads a text file locally. Compare the logged scan count with your
library size before replacing an earlier file. Slow loading can skip rows.

Put the downloaded `spotify-videos.txt` in the project directory, then run

```sh
uv run spotify-lab playlist "Videos" --video-only --include-holidays
```

Alternatively, supply `--video-file "path/to/list.txt"` with one Spotify track
link, URI or ID per line. You can maintain this manually if badges are hidden.
Use the audio track listing that has the video option. The command filters
before applying the limit. It does not force Spotify to play in video mode.

Repeat the scan to pick up new videos. Neither cache refresh option updates
this file. Missing listings are excluded, so a partial scan can remove tracks
from the generated playlist. A video flag on one release does not carry over
to another release with the same recording code.

## Development

Run `uv run --locked ruff check .` for linting, `uv run --locked ty check` for type checking,
and `uv run --locked python -m unittest` for the offline tests. Manage direct
dependencies with `uv add` and `uv remove`. Commit both `pyproject.toml` and
`uv.lock` when dependencies change.
