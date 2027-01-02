# Daily Spotify playlists

The first paragraph under each playlist title is its Spotify description.
The indented expression below it selects the recordings. See [AGENTS.md](AGENTS.md) for details.

Use `genre-bucket:"Movies"` to reference a [local genre bucket](genre-buckets.md).
Buckets include holiday music. Subtract `playlist:"Holiday Songs"` in everyday
playlists that should exclude it.

## Debug

### Genreless

Recordings still looking for a home after genre rules and manual picks, excluding Holiday Songs.

    library
    - genre-bucket:"Movies"
    - genre-bucket:"Guitarra Clasica"
    - genre-bucket:"Classical Music"
    - genre-bucket:"Other Instrumental"
    - genre-bucket:"Jazz & Swing"
    - genre-bucket:"Easy Listening"
    - genre-bucket:"Eletronica"
    - genre-bucket:"New Wave & Synthpop"
    - genre-bucket:"Indie and Rock"
    - genre-bucket:"Pop"
    - playlist:"Holiday Songs"

## Autos

Mood music

### First Wave

New wave, post-punk, synthpop and the original alternative sound of 1977–1992.

    ((genre-bucket:"New Wave & Synthpop" | genre:"college rock" | genre:"gothic rock"
      | genre:"ska revival" | genre:"2 tone" | artist:"The Specials" | artist:"Madness"
      | artist:"R.E.M." | artist:"The Smiths" | artist:"The B-52's" | artist:"The Psychedelic Furs")
     & released >= 1977-01-01 & released < 1993-01-01)
    - (genre:"grunge" | genre:"britpop" | genre:"synthwave" | genre:"post-punk revival")
    - playlist:"Holiday Songs"

### Brit-Pop

From Madchester to jangling guitars, shoegaze and the softer edges of indie pop

    (genre-bucket:"Indie and Rock" & released >= 1990-01-01)
    - genre-bucket:"Jazz & Swing"
    - playlist:"Holiday Songs"

### Dinner Party

Quiet grooves for coffee, cooking and long conversations over dinner

    genre-bucket:"Easy Listening"
    - instrumentalness > 0.82
    - genre-bucket:"Other Instrumental"
    - genre-bucket:"Eletronica"
    - genre-bucket:"Classical Music"
    - genre-bucket:"Pop"
    - playlist:"Holiday Songs"

### New Dinner Party

The same quiet grooves for coffee, cooking and dinner, from the past five years.

    (playlist:"Dinner Party (A)" & released >= T-60M)

### Instrumentals

Instrumental favourites beyond the classical collection.

    (genre-bucket:"Other Instrumental" | instrumentalness > 0.8)
    - genre-bucket:"Classical Music"
    - genre-bucket:"Movies"
    - playlist:"Holiday Songs"

### Bubble Grunge

Wolf Alice, Wet Leg, English Teacher, CMAT, The Last Dinner Party and Suki Waterhouse. Guitars with a wicked sense of humour.

    (artist:"Wolf Alice" | artist:"English Teacher" | artist:"Wet Leg" | artist:"CMAT"
     | artist:"The Last Dinner Party" | artist:"Suki Waterhouse")
    - playlist:"Holiday Songs"

### Classical

Concertos, chamber works, opera and choral music, from early music to living composers.

    (library & (genre-bucket:"Classical Music"))
    - playlist:"Holiday Songs"


## Recent releases

### New In Review

The last 13 days of discoveries. Catch them here before they graduate to Recently Added.

    (library & added >= T-13)
    - playlist:"Noise"
    - playlist:"Holiday Songs"

### Recently Added

The last six months of discoveries, once they've had their turn on New In Review.

    (library & added >= T-6M)
    - playlist:"New In Review (A)"
    - genre-bucket:"Guitarra Clasica"
    - genre-bucket:"Classical Music"
    - playlist:"Noise"
    - playlist:"Holiday Songs"

### Good Year

A rolling year of new releases, all the way from yesterday back to this time last year.

    (library & released >= T-365)
    - (genre-bucket:"Guitarra Clasica"
    | genre-bucket:"Classical Music"
    | genre-bucket:"Movies"   )
    - playlist:"Holiday Songs"

### New Mix Takes

The past year's releases after the film scores, classical music and Spanish guitar have gone to their own playlists.

    (library & released >= T-365)
    - genre-bucket:"Guitarra Clasica"
    - genre-bucket:"Classical Music"
    - genre-bucket:"Movies"
    - playlist:"Holiday Songs"

## Decades

### 1960s

The sixties and a few earlier arrivals. A head start on the decade playlists.

    (library & released < 1970-01-01)
    - genre-bucket:"Guitarra Clasica"
    - genre-bucket:"Classical Music"
    - genre-bucket:"Movies"
    - playlist:"Holiday Songs"

### 1970s

The seventies, one record at a time. Plenty of room for a long instrumental break.

    (library & released >= 1970-01-01 & released < 1980-01-01)
    - genre-bucket:"Guitarra Clasica"
    - genre-bucket:"Classical Music"
    - genre-bucket:"Movies"
    - playlist:"Holiday Songs"

### 1980s

The eighties as I remember them, plus the records I wish I'd heard the first time around.

    (library & released >= 1980-01-01 & released < 1990-01-01)
    - genre-bucket:"Guitarra Clasica"
    - genre-bucket:"Classical Music"
    - genre-bucket:"Movies"
    - playlist:"Holiday Songs"

### 1990s

The nineties, when a great mixtape still meant getting the end of side A just right.

    (library & released >= 1990-01-01 & released < 2000-01-01)
    - genre-bucket:"Guitarra Clasica"
    - genre-bucket:"Classical Music"
    - genre-bucket:"Movies"
    - playlist:"Holiday Songs"

### 2000s

The first decade of the new millennium, from the CD wallet to the iPod.

    (library & released >= 2000-01-01 & released < 2010-01-01)
    - genre-bucket:"Guitarra Clasica"
    - genre-bucket:"Classical Music"
    - genre-bucket:"Movies"
    - playlist:"Holiday Songs"

### 2010s

Ten years of favourites from the 2010s. The decade the record collection moved into a pocket.

    (library & released >= 2010-01-01 & released < 2020-01-01)
    - genre-bucket:"Guitarra Clasica"
    - genre-bucket:"Classical Music"
    - genre-bucket:"Movies"
    - playlist:"Holiday Songs"

### 2020s

The twenties so far. Still collecting, still changing my mind about the best year.

    (library & released >= 2020-01-01 & released < 2030-01-01)
    - genre-bucket:"Guitarra Clasica"
    - genre-bucket:"Classical Music"
    - genre-bucket:"Movies"
    - playlist:"Holiday Songs"

## Artists

### Radiohead

Radiohead and the roads out of Oxford, via Thom Yorke, Jonny Greenwood, The Smile and Modeselektor.

    (artist:"Radiohead" | artist:"Thom Yorke" | artist:"Jonny Greenwood"
     | artist:"Modeselektor" | artist:"The Smile")
    - playlist:"Holiday Songs"
    | (track:"Faust Arp" | track:"Fake Plastic Trees" | track:"Idioteque"
     | track:"Exit Music" | track:"Everything in Its Right Place"
     | track:"True Love Waits" | track:"Exit Music (For A Film)" | track:"Weird Fishes")

### Tangerine Dream

Long sequences, slow changes and a view of the stars. Tangerine Dream for the journey home.

    artist:"Tangerine Dream"
    - playlist:"Holiday Songs"

### Massive Attack

Bristol basslines, voices in the half-light and the unmistakable sound of Massive Attack.

    artist:"Massive Attack"
    - playlist:"Holiday Songs"

### Duran Duran

Duran Duran on the dance floor, with a detour into Arcadia.

    (artist:"Duran Duran" | artist:"Arcadia")
    - playlist:"Holiday Songs"


### Michael Jackson

A family affair with Michael, Janet, The Jacksons and The Jackson 5.

    (artist:"Michael Jackson" | artist:"Janet Jackson" | artist:"The Jacksons"
     | artist:"The Jackson 5")
    - playlist:"Holiday Songs"

### Pet Shop Boys & Erasure

Two great synth-pop duos sharing a dance floor, with room for Electronic.

    (artist:"Pet Shop Boys" | artist:"Tennant" | artist:"Lowe" | artist:"Erasure"
     | artist:"Electronic")
    - playlist:"Holiday Songs"

### Laura Marling

Laura Marling's songs reward a second listen. And a third.

    artist:"Laura Marling"
    - playlist:"Holiday Songs"

### Tears For Fears

Roland Orzabal and Curt Smith, together and apart. Big choruses with plenty going on underneath.

    (artist:"Tears For Fears" | artist:"Roland Orzabal" | artist:"Curt Smith")
    - playlist:"Holiday Songs"

### Beatles

The four Beatles, their solo years, Wings and a little help from George Martin.

    (artist:"The Beatles" | artist:"Paul McCartney" | artist:"John Lennon"
     | artist:"Ringo Starr" | artist:"George Harrison" | artist:"Wings"
     | artist:"George Martin"
     | album:"Across The Universe" | album:"Instant Karma" | album:"Abbey Road"
     | album:"Beatles" | track:"Hard Day" | track:"Got to Get You Into My Life"
     | track:"Dear Prudence" | track:"Strawberry Fields" | track:"Maybe I'm Amazed"
     | track:"Golden Slumbers" | track:"Here Comes the Sun" | track:"A Day in the Life")
    - playlist:"Holiday Songs"

### Queen & Bowie

Freddie Mercury and David Bowie share the bill. Queen bring the harmonies.

    (artist:"Queen" | artist:"Freddie Mercury" | artist:"David Bowie")
    - playlist:"Holiday Songs"

### Genesis

Genesis and the solo paths of Peter Gabriel and Phil Collins.

    (artist:"Phil Collins" | artist:"Genesis" | artist:"Peter Gabriel")
    - playlist:"Holiday Songs"

### Sade & Corinne

Sade and Corinne Bailey Rae for the hour when the lights go down and the conversation gets quieter.

    (artist:"Sade" | artist:"Corinne Bailey Rae")
    - playlist:"Holiday Songs"

### Depeche Mode

From bright early synths to the darker end of the dance floor with Depeche Mode.

    artist:"Depeche Mode"
    - playlist:"Holiday Songs"


### Blur vs Oasis

The Britpop rivalry continues into the solo years, with Beady Eye, High Flying Birds and Gorillaz joining in.

    (artist:"Oasis" | artist:"Noel Gallagher" | artist:"Liam Gallagher"
     | artist:"Beady Eye" | artist:"Noel Gallagher's High Flying Birds" | artist:"Blur"
     | artist:"Gorillaz")
    - playlist:"Holiday Songs"

### Alison Moyet

That voice, from the synths of Yazoo to Alison Moyet's solo records.

    (artist:"Alison Moyet" | artist:"Yazoo")
    - playlist:"Holiday Songs"



## Holidays

### December

The whole December collection, from the first hint of winter to the last of the Christmas songs.

    (playlist:"December Songs" | playlist:"Holiday Songs")

### December Classical

Winter music for strings, voices and orchestra, with a little classical guitar by the fire.

    (playlist:"December Songs" | playlist:"Holiday Songs") & (genre-bucket:"Guitarra Clasica"
    | genre-bucket:"Classical Music"
    | genre-bucket:"Movies"   )

### December This Year

New to my December collection in the last 370 days, however old the recording.

    ((playlist:"December Songs" | playlist:"Holiday Songs") & added >= T-370)
    - (genre-bucket:"Guitarra Clasica"
    | genre-bucket:"Classical Music"
    | genre-bucket:"Movies"   )
    - playlist:"Noise"

### December New

Recent additions to the holiday songbook, released within the past 600 days.

    ((playlist:"December Songs" | playlist:"Holiday Songs") & released >= T-600)
    - (genre-bucket:"Guitarra Clasica"
    | genre-bucket:"Classical Music"
    | genre-bucket:"Movies"   )

### December Classics

Christmas and winter favourites released before 1990, with the orchestral selections kept for December Classical.

    ((playlist:"December Songs" | playlist:"Holiday Songs") & released < 1990-01-01)
    - (genre-bucket:"Guitarra Clasica"
    | genre-bucket:"Classical Music"
    | genre-bucket:"Movies"   )
    - playlist:"December Classical (A)"

### December Pop

The pop side of December, with the classical pieces and Christmas variations set aside.

    (playlist:"December Songs" | playlist:"Holiday Songs")
    - (genre-bucket:"Guitarra Clasica"
    | genre-bucket:"Classical Music"
    | genre-bucket:"Movies"   )

### December New Pop

The latest two Christmas seasons and a little change. December pop released in the last 740 days.

    ((playlist:"December Songs" | playlist:"Holiday Songs") & released >= T-740)
    - (genre-bucket:"Guitarra Clasica"
    | genre-bucket:"Classical Music"
    | genre-bucket:"Movies"   )

