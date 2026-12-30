# Daily Spotify playlists

The first paragraph under each playlist title is its Spotify description.
The bullets below it define the selection rules. See [AGENTS.md](AGENTS.md) for details.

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

Opening titles, closing credits and the bits that made me stay in my seat.

- genre: orchestral soundtrack | soundtrack | scorecore | theme | british soundtrack | classic soundtrack

### Guitarra Clasica

Classical guitar, Spanish and Latin American favourites, with a little tango in the mix.

- genre: tango | guitarra clasica | choral | classical guitar | spanish classical | symfonicky orchestr
- exclude: Movies (A)
- artist: José Méndez | Christina Sandsengen

### Classical Music

From chamber-sized conversations to the full orchestra. A place for symphonies, opera and the odd overture.

- genre: orchestra | orchestral | symphony | post-romantic era | classical | opera | baroque
- exclude: Movies (A) | Guitarra Clasica (A) | Shaken And Stirred

### Neo Mellow

Easygoing singer-songwriters for a slow start or a long drive home.

- genre: neo mellow | singer songwriter | uk singer songwriter

### Trance

Trance, rave and electronica, with a standing invitation for Röyksopp.

- genre: trance | rave | dance | electronica
- artist: Röyksopp

### British Jazz

British jazz takes the scenic route through trip hop, downtempo and late-night electronics.

- genre: trip hop | downtempo | neo-synthpop | new tribe | indietronica | british jazz
- exclude: Guitarra Clasica (A) | Classical Music (A) | Movies (A)

### Folky

Acoustic guitars, close harmonies and stories from both sides of the Irish Sea.

- genre: british folk | folk | chamber pop | irish folk

### Singer Songwriter

A good tune and a story worth hearing, with a soft spot for British songwriters.

- genre: british singer-songwriter | singer-songwriter

### First Wave

New wave and New Romantics. Sharp suits, sharper synths and a very good fringe.

- genre: new wave | new romantic | permanent wave

### Brit-Pop

From the clubs of Madchester to the great Britpop singalong.

- genre: britpop | madchester

### New Rock

Guitars turned up, starting in 2010 and running right up to the present.

- genre: rock
- released-after: 2010-01-01

### Big Band

Standards, swing and vocal jazz for an evening with the best table in the house.

- genre: adult standards | vocal jazz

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
