# Daily Spotify playlists

The first paragraph under each playlist title is its Spotify description.
The bullets below it define the selection rules. See [AGENTS.md](AGENTS.md) for details.

**[Genre buckets](#genres) · draft for review.** Each bucket spans all release dates. The first paragraph is the proposed playlist description. The genre tags are alternatives. A match on any one tag qualifies a track, subject to the exclusions below.

**How to correct a track.** Add the liked recording to the linked `genre-` playlist. The proposal is to use its manual buckets in place of Spotify's genre guesses for that recording. Add it to two lists to keep it in both. Removing the last manual assignment restores automatic matching. Ordinary automatic matches can overlap.

For example, put a quiet Röyksopp track in *genre-Dinner & Coffee Lounge* to move it out of the dance selection. Put a piece of film music in *genre-Movies* if the artist's classical tags send it to Classical Music. The holiday exclusion still applies. Noise only affects rules that use it.

The links are instructions for the proposed override feature. The current tool ignores these notes. The manual playlists are inputs you curate and should never be rebuilt by the daily job.

## Recent music

### Genreless

The ones Spotify couldn't put a label on. Probably best to hit shuffle.

- genre: NONE

### New In Review

The last 13 days of discoveries. Catch them here before they graduate to Recently Added.

- added-after: T-13
- exclude-noise

### Recently Added

The last six months of discoveries, once they've had their turn on New In Review.

- exclude: New In Review (A) | Classical
- exclude-noise
- added-after: T-6M

### Good Year

A rolling year of new releases, all the way from yesterday back to this time last year.

- released-after: T-365

## Genres

### Movies

Opening titles, closing credits and the music that made me stay in my seat.

Manual override · [genre-Movies](https://open.spotify.com/playlist/3fSv6JTj2w1ohrYYBi0q3u)

- genre: soundtrack | score | orchestral soundtrack | scorecore | british soundtrack | classic soundtrack

### Guitarra Clasica

Spanish and classical guitar, from a quiet nylon-string recital to the pulse of flamenco.

Manual override · [genre-Guitarra Clasica](https://open.spotify.com/playlist/0DdEjor7pm9UdhbdvWaldY)

- genre: classical guitar | guitarra clasica | flamenco | spanish classical | tango
- exclude: Movies (A)
- artist: José Méndez | Christina Sandsengen

### Classical Music

Concertos, chamber works, opera and choral music, from early music to living composers.

Manual override · [genre-Classical Music](https://open.spotify.com/playlist/1tmko06v3e1HggbD3RLbFY)

- genre: classical | contemporary classical | orchestral | orchestra | symphony | chamber music | string quartet | concerto | classical piano | opera | ballet | choral | early music | renaissance | baroque | impressionism | post-romantic era | classical crossover | japanese classical
- exclude: Movies (A) | Guitarra Clasica (A) | Shaken And Stirred

### Other Instrumental

Music without a singer taking centre stage. Solo piano, ambient textures and slow-building instrumental pieces.

Manual override · [genre-Other Instrumental](https://open.spotify.com/playlist/0MZcKJvgJN1SUhnEzf2Vcm)

- genre: neoclassical | minimalism | new age | ambient | space music | electroacoustic | electronic classical | instrumental | solo piano
- exclude: Movies (A) | Guitarra Clasica (A) | Classical Music (A)

### Jazz

Small groups, big improvisations and jazz from all over the map, from hard bop to jazz fusion.

Manual override · [genre-Jazz](https://open.spotify.com/playlist/1FiRvnU0vLYZq5daVEN9RO)

- genre: jazz | british jazz | cool jazz | hard bop | jazz fusion | jazz funk | nu jazz | acid jazz | soul jazz | indie jazz | experimental jazz | free jazz | ambient jazz | smooth jazz | vocal jazz | latin jazz | brazilian jazz | afro-cuban jazz | french jazz

### Big Band

Swing, brass sections, standards and the singers who can hold their own in front of a full band.

Manual override · [genre-Big Band](https://open.spotify.com/playlist/523jO7v0rWAIkdbIkR6PvH)

- genre: big band | swing music | adult standards | vocal jazz | swing

### Dinner & Coffee Lounge

Quiet grooves for coffee, cooking and long conversations over dinner.

Manual override · [genre-Dinner & Coffee Lounge](https://open.spotify.com/playlist/6wLCWxt48rHgpevoMDVqWA)

- genre: lounge | easy listening | downtempo | bossa nova | jazz ballads | smooth jazz | cool jazz | jazz pop | quiet storm | soft pop | neo mellow | chillwave

### Trance & Dance

A steady build, a big release and enough energy to keep the floor moving.

Manual override · [genre-Trance & Dance](https://open.spotify.com/playlist/4oe7gEylBHEu3WijHKJ6Vf)

- genre: trance | progressive trance | rave | edm | eurodance | house | progressive house | french house | disco house | acid house | melodic house | tech house | techno | melodic techno | breakbeat | big beat | drum and bass | alternative dance | indie dance | nu disco | hi-nrg
- artist: Röyksopp

### Electronic

Trip hop, intricate beats and electronic experiments for headphones as much as speakers.

Manual override · [genre-Electronic](https://open.spotify.com/playlist/0VjAGIoVK6moMG5LYF5rNr)

- genre: electronic | electronica | trip hop | idm | glitch | electro | dub techno | dark ambient | drone | indietronica | plunderphonics

### Folk & Singer Songwriter

Storytelling, close harmonies and acoustic arrangements, from traditional folk to modern songwriters.

Manual override · [genre-Folk & Singer Songwriter](https://open.spotify.com/playlist/0BOXt0cJFPkfA5vQgy7a3o)

- genre: folk | indie folk | traditional folk | british folk | irish folk | folk rock | folk pop | ambient folk | anti-folk | celtic | americana | alt country | singer-songwriter | british singer-songwriter | singer songwriter | uk singer songwriter | acoustic pop

### New Wave & Synthpop

Sharp guitars, sequencers and pop hooks, wherever and whenever they were recorded.

Manual override · [genre-New Wave & Synthpop](https://open.spotify.com/playlist/6DG9eC9tswLJY7gEgnNyfc)

- genre: new wave | new romantic | permanent wave | synthpop | synthwave | darkwave | cold wave | post-punk | electroclash | electropop | neue deutsche welle

### Indie & Britpop

From Madchester to jangling guitars, shoegaze and the softer edges of indie pop.

Manual override · [genre-Indie & Britpop](https://open.spotify.com/playlist/0xY81y1elBh5yVaMhZnbic)

- genre: indie | indie rock | indie pop | britpop | madchester | jangle pop | shoegaze | dream pop | chamber pop | bedroom pop | neo-psychedelic | slowcore

### Rock

Guitars turned up, from blues and classic rock to alternative, progressive and heavier sounds.

Manual override · [genre-Rock](https://open.spotify.com/playlist/5uvslJISJcGMVo8M5ocRWz)

- genre: rock | classic rock | alternative rock | art rock | progressive rock | psychedelic rock | space rock | glam rock | hard rock | blues rock | garage rock | grunge | post-grunge | punk | pop punk | post-rock | gothic rock | industrial rock | alternative metal

### Pop

Big choruses and left-field pop, with room for a soft spot or two.

Manual override · [genre-Pop](https://open.spotify.com/playlist/2yFl852A5rDfqPun9BMUus)

- genre: pop | art pop | baroque pop | power pop | soft pop | electropop | swedish pop | norwegian pop | french pop | indie pop | hyperpop | yacht rock | soft rock

### Soul & R&B

Soul singers, funk grooves and R&B, from Motown to neo soul.

Manual override · [genre-Soul & R&B](https://open.spotify.com/playlist/1O3GdLqnVgBUQHSNCnMN0B)

- genre: soul | classic soul | motown | northern soul | retro soul | philly soul | neo soul | indie soul | r&b | alternative r&b | uk r&b | quiet storm | funk | disco | new jack swing | soul blues

## Recent releases

### New Mix Takes

The past year's releases after the film scores, classical music and Spanish guitar have gone to their own playlists.

- released-after: T-365
- exclude: Guitarra Clasica (A) | Classical Music (A) | Movies (A)

## Decades

### 1960s

The sixties and a few earlier arrivals. A head start on the decade playlists.

- released-before: 1970-01-01
- exclude: Guitarra Clasica (A) | Classical Music (A) | Movies (A)

### 1970s

The seventies, one record at a time. Plenty of room for a long instrumental break.

- released-after: 1970-01-01
- released-before: 1980-01-01
- exclude: Guitarra Clasica (A) | Classical Music (A) | Movies (A)

### 1980s

The eighties as I remember them, plus the records I wish I'd heard the first time around.

- released-after: 1980-01-01
- released-before: 1990-01-01
- exclude: Guitarra Clasica (A) | Classical Music (A) | Movies (A)

### 1990s

The nineties, when a great mixtape still meant getting the end of side A just right.

- released-after: 1990-01-01
- released-before: 2000-01-01
- exclude: Guitarra Clasica (A) | Classical Music (A) | Movies (A)

### 2000s

The first decade of the new millennium, from the CD wallet to the iPod.

- released-after: 2000-01-01
- released-before: 2010-01-01
- exclude: Guitarra Clasica (A) | Classical Music (A) | Movies (A)

### 2010s

Ten years of favourites from the 2010s. The decade the record collection moved into a pocket.

- released-after: 2010-01-01
- released-before: 2020-01-01
- exclude: Guitarra Clasica (A) | Classical Music (A) | Movies (A)

### 2020s

The twenties so far. Still collecting, still changing my mind about the best year.

- released-after: 2020-01-01
- released-before: 2030-01-01
- exclude: Guitarra Clasica (A) | Classical Music (A) | Movies (A)

## Artists

### Radiohead

Radiohead and the roads out of Oxford, via Thom Yorke, Jonny Greenwood, The Smile and Modeselektor.

- artist: Radiohead | Thom Yorke | Jonny Greenwood | Modeselektor | The Smile
- track: Faust Arp | Fake Plastic Trees | Idioteque | Exit Music | Everything in Its Right Place | True Love Waits | Exit Music (For A Film) | Weird Fishes

### Tangerine Dream

Long sequences, slow changes and a view of the stars. Tangerine Dream for the journey home.

- artist: Tangerine Dream

### Massive Attack

Bristol basslines, voices in the half-light and the unmistakable sound of Massive Attack.

- artist: Massive Attack

### Duran Duran

Duran Duran on the dance floor, with a detour into Arcadia.

- artist: Duran Duran | Arcadia

### Doves

Big skies, big choruses and a little Manchester rain. My Doves collection.

- artist: Doves

### Michael Jackson

A family affair with Michael, Janet, The Jacksons and The Jackson 5.

- artist: Michael Jackson | Janet Jackson | The Jacksons | The Jackson 5

### Pet Shop Boys & Erasure

Two great synth-pop duos sharing a dance floor, with room for Electronic.

- artist: Pet Shop Boys | Tennant | Lowe | Erasure | Electronic

### Laura Marling

Laura Marling's songs reward a second listen. And a third.

- artist: Laura Marling

### Tears For Fears

Roland Orzabal and Curt Smith, together and apart. Big choruses with plenty going on underneath.

- artist: Tears For Fears | Roland Orzabal | Curt Smith

### Beatles

The four Beatles, their solo years, Wings and a little help from George Martin.

- artist: The Beatles | Paul McCartney | John Lennon | Ringo Starr | George Harrison | Wings | George Martin
- album: Across The Universe | Instant Karma | Abbey Road | Beatles
- track: Hard Day | Got to Get You Into My Life | Dear Prudence | Strawberry Fields | Maybe I'm Amazed | Golden Slumbers | Here Comes the Sun | A Day in the Life

### Queen & Bowie

Freddie Mercury and David Bowie share the bill. Queen bring the harmonies.

- artist: Queen | Freddie Mercury | David Bowie

### Genesis

Genesis and the solo paths of Peter Gabriel and Phil Collins.

- artist: Phil Collins | Genesis | Peter Gabriel

### Sade & Corinne

Sade and Corinne Bailey Rae for the hour when the lights go down and the conversation gets quieter.

- artist: Sade | Corinne Bailey Rae

### Depeche Mode

From bright early synths to the darker end of the dance floor with Depeche Mode.

- artist: Depeche Mode

### Madonna

Madonna through the years. A different sound for practically every trip to the dance floor.

- artist: Madonna

### Ludovico Einaudi

A little space between the notes. Piano and strings from Ludovico Einaudi.

- artist: Ludovico Einaudi

### Blur vs Oasis

The Britpop rivalry continues into the solo years, with Beady Eye, High Flying Birds and Gorillaz joining in.

- artist: Oasis | Noel Gallagher | Liam Gallagher | Beady Eye | Noel Gallagher's High Flying Birds | Blur | Gorillaz

### Alison Moyet

That voice, from the synths of Yazoo to Alison Moyet's solo records.

- artist: Alison Moyet | Yazoo

### Pink Floyd

Headphones on, lights low. A wander through the Pink Floyd collection.

- artist: Pink Floyd

### Bubble Grunge 2

Wolf Alice, Wet Leg, English Teacher, CMAT, The Last Dinner Party and Suki Waterhouse. Guitars with a wicked sense of humour.

- artist: Wolf Alice | English Teacher | Wet Leg | CMAT | The Last Dinner Party | Suki Waterhouse

## Holidays

### December

The whole December collection, from the first hint of winter to the last of the Christmas songs.

- include: December Songs | Holiday Songs
- include-holidays

### December Classical

Winter music for strings, voices and orchestra, with a little classical guitar by the fire.

- include: December Songs | Holiday Songs
- genre: orchestra | orchestral | symphony | post-romantic era | classical | orchestral soundtrack | soundtrack | guitarra clasica | british modern classical | german romanticism | string quartet | russian romanticism | ukrainian classical | classical guitar
- include-holidays

### December This Year

New to my December collection in the last 370 days, however old the recording.

- include: December Songs | Holiday Songs
- added-after: T-370
- include-holidays
- exclude-noise

### December New

Recent additions to the holiday songbook, released within the past 900 days.

- include: December Songs | Holiday Songs
- released-after: T-900
- include-holidays
- exclude-noise

### December Classics

Christmas and winter favourites released before 1990, with the orchestral selections kept for December Classical.

- include: December Songs | Holiday Songs
- released-before: 1990-01-01
- exclude: December Classical (A)
- include-holidays

### December Pop

The pop side of December, with the classical pieces and Christmas variations set aside.

- include: December Songs | Holiday Songs
- exclude: December Classical (A) | Variations on a Christmas Theme
- include-holidays

### December New Pop

The latest two Christmas seasons and a little change. December pop released in the last 740 days.

- released-after: T-740
- include: December Songs | Holiday Songs
- exclude: December Classical (A) | Variations on a Christmas Theme
- include-holidays
- exclude-noise

### Christmas Orphans

The Christmas songs that slipped through the cracks of my other festive mixes. Every one deserves a home.

- include: December Songs | Holiday Songs
- exclude: Christmas Blanket | Gen Xmas 🎄 | Variations on a Christmas Theme | Modern Indie Christmas | Christmas Classics | December Chill
- include-holidays
