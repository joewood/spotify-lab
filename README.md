# Spotify Lab

Like a song once and let it find its way into the playlists you listen to.
Spotify Lab turns **Liked Songs** into a collection you can browse by discovery
date, release date, genre, artist or season. You decide what belongs in each
playlist by writing rules in [run.md](run.md). The same song can belong in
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

Run `uv run --locked python auto-list.py duplicates --musicbrainz` to compare
saved listings with matching primary artist, normalized title and explicit flag.
The command sends candidate ISRCs to the public MusicBrainz API and caches
results locally for 30 days. No MusicBrainz login is required.

For artists tagged classical, the report also considers performances more
than five seconds apart and checks the linked work. It flags possible remixes
and uncertain matches for review. Outside classical, a shared composition
alone cannot establish a duplicate. This report does not change Spotify or
automatic cleanup decisions.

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
They remain eligible for artist, genre and decade playlists. Any rule using
`added-after` automatically excludes Noise. Other rules can opt in with
`exclude-noise`.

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

These are the roles in the [current collection](run.md). Names below omit the
automatic ` (A)` suffix. The rules run in order, so a playlist can use the
results of one built earlier in the same run.

### Discoveries and new releases

| Playlist | What you'll find |
| --- | --- |
| **New In Review** | The last 13 days of likes, a short list for giving discoveries another listen. |
| **Recently Added** | Likes from the last six calendar months, excluding New In Review and the separately curated **Classical** playlist. Both discovery lists exclude Noise and Holiday Songs. |
| **Good Year** | Music released in the last 365 days, whenever you liked it. |
| **New Mix Takes** | The same release window after taking out Movies, Guitarra Clasica and Classical Music. |
| **Genreless** | Tracks with no genre tags in the available artist and album metadata. A place to find music the genre rules miss. |

### Genres, decades and artists

**Movies** collects scores and soundtrack music first. **Guitarra Clasica**
then selects guitar, tango and related music, excluding Movies. **Classical Music** excludes both earlier selections and the curated **Shaken And Stirred**
playlist. Separating these collections keeps a film score from turning up in
every orchestral mix. Explicit artist additions can override exclusions.

The other genre playlists answer more specific listening questions.

| Playlists | Selection |
| --- | --- |
| **Neo Mellow**, **Folky**, **Singer Songwriter** | Three overlapping takes on quieter songwriting, folk and acoustic music. |
| **Trance**, **British Jazz** | Dance and electronic music in the first, jazz, trip hop and downtempo in the second. |
| **First Wave**, **Brit-Pop**, **New Rock** | New wave and New Romantic music, Britpop and Madchester, and rock released since 2010 respectively. |
| **Big Band** | Vocal jazz and standards. |

**1960s** through **2020s** use the release date of the Spotify album listing.
The first bucket includes everything before 1970. All seven exclude Movies,
Guitarra Clasica and Classical Music. A reissue can land in a later decade
than the original recording.

The [artist rules](run.md#artists) use three different approaches.

| Approach | Playlists |
| --- | --- |
| Follow one artist | Tangerine Dream, Massive Attack, Doves, Laura Marling, Depeche Mode, Madonna, Ludovico Einaudi and Pink Floyd. |
| Follow a band or family into related projects | Radiohead, Duran Duran, Michael Jackson, Tears For Fears, Beatles, Genesis and Alison Moyet. Beatles includes Wings and solo work. Radiohead reaches into The Smile and Modeselektor. |
| Put artists in conversation | Pet Shop Boys & Erasure, Queen & Bowie, Sade & Corinne and Blur vs Oasis pair favourites. Bubble Grunge 2 brings together six handpicked artists. |

### Seasonal listening

**Holiday Songs** and **December Songs** are curated sources. **December**
combines the liked tracks in either list. Only Holiday Songs is excluded
by default from everyday mixes. The seasonal rules explicitly allow it.

| Playlist | Role |
| --- | --- |
| **December Classical** | The classical, orchestral, soundtrack and guitar selections. |
| **December This Year** | Seasonal tracks liked in the last 370 days, including older recordings. |
| **December New** | Seasonal releases from the last 900 days. |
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
3. Adapt [run.md](run.md) to your library. Create **Noise** and **Holiday Songs**
   and check the other named sources, or change the rules to use your own lists.
   A missing source can stop a batch. **Spotify Lab creates new playlists as public.**
4. Generate and review the plan before your first sync. On the first command
   that contacts Spotify, sign in interactively. The local cache and login
   live in the `.spotilab` directory under your home folder.

## Write a rule, then choose what to sync

Here is the current Recently Added rule in [run.md](run.md).

```markdown
### Recently Added

The last six months of discoveries, once they've had their turn on New In Review.

- exclude: New In Review (A) | Classical
- exclude-noise
- added-after: T-6M
```

The heading supplies the name. The optional first paragraph becomes the
Spotify description. Wrapped lines join with spaces. Later paragraphs stay
local. Spotify Lab fills a blank description only after checking it on Spotify.
Existing text stays intact, even if you change the paragraph.

Use `|` to separate choices and the full Spotify name when referencing another
playlist. An `include` narrows Liked Songs to tracks found in any listed source.
An `exclude` removes matches. Artists combined with genres, named albums and
named tracks can add songs back from the whole library. Dates accept
`YYYY-MM-DD`, `T-13` for days or `T-6M` for calendar months. Relative dates are
evaluated when the plan runs.

**Generate offline** and inspect [run.yaml](run.yaml). Regeneration replaces
edits made directly in YAML. Live commands use the saved YAML as reviewed.

```sh
uv run --locked python auto-list.py generate
```

**Choose one live command.** Use `batch` to sync generated playlists while
leaving Liked Songs and Noise alone. Use `maintain` for the full routine,
including duplicate cleanup and Noise expiry before the same playlist sync.

| Task | Command |
| --- | --- |
| Sync playlists only | `uv run --locked python auto-list.py batch` |
| Run full maintenance | `uv run --locked python auto-list.py maintain` |
| Sync just the seasonal playlists | `uv run --locked python auto-list.py batch --group Holidays` |
| Validate existing YAML offline | `uv run --locked python auto-list.py batch --yaml run.yaml --compile-only` |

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

The [resolver](recordings.py) checks titles, playability and explicit status.
It normalizes soundtrack credits and curly quotes. Conflicting artist credits
or linked ISRCs require a unique popularity leader. If distinct listings
differ by more than five seconds, the leader must also be the longest.
Uncertain groups stay in Liked Songs for review.

Before removing duplicate likes, maintenance backs up saved IDs and dates to
a local JSON file. It verifies the preferred listing is saved before removing
other copies and checks again afterwards. A failure can leave earlier groups
updated. Re-liking a track can change its saved date.

## Inspect and troubleshoot

Prefix these commands with `uv run --locked python auto-list.py`.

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

## Development

Run `uv run --locked python -m unittest` for the offline tests. Manage direct
dependencies with `uv add` and `uv remove`. Commit both `pyproject.toml` and
`uv.lock` when dependencies change.
