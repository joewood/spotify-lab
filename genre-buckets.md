# Local genre buckets

These sets classify liked recordings across all dates, including holiday music.
[Playlist rules](playlists.md) decide when to exclude Holiday Songs.

A recording can match multiple buckets. To correct a match, add the recording
to one or more linked `genre-` playlists. Those assignments replace automatic
matches until you remove them. Daily maintenance can add up to five Genreless
recordings across these playlists using MusicBrainz. It never removes picks.

The `genre:"NONE"` groups give untagged recordings a default bucket by artist.
These artists had at least four distinct liked recordings across the first two
credits when selected. The lists are fixed until we review them again.

## Genres

### Movies

Opening titles, closing credits and the music that made me stay in my seat.

Manual override · [genre-Movies](https://open.spotify.com/playlist/3fSv6JTj2w1ohrYYBi0q3u)

    (genre:"soundtrack" | genre:"score" | genre:"orchestral soundtrack" | genre:"scorecore"
     | genre:"british soundtrack" | genre:"classic soundtrack"
     | (genre:"NONE" &
       (artist:"Christian Lundberg" | artist:"Craig Armstrong" | artist:"Dan Levy"
        | artist:"Solomon Grey")))

### Guitarra Clasica

Spanish and classical guitar, from a quiet nylon-string recital to the pulse of flamenco.

Manual override · [genre-Guitarra Clasica](https://open.spotify.com/playlist/0DdEjor7pm9UdhbdvWaldY)

    (genre:"classical guitar" | genre:"guitarra clasica" | genre:"flamenco"
     | genre:"spanish classical" | genre:"tango"
     | artist:"José Méndez" | artist:"Christina Sandsengen"
     | (genre:"NONE" &
       (artist:"Ana Vidović" | artist:"Federico Moreno Torroba" | artist:"Francisco Tárrega"
        | artist:"Manuel Barrueco" | artist:"Rodrigo y Gabriela" | artist:"Roland Dyens"
        | artist:"Xuefei Yang")))
    - genre-bucket:"Movies"

### Classical Music

Concertos, chamber works, opera and choral music, from early music to living composers.

Manual override · [genre-Classical Music](https://open.spotify.com/playlist/1tmko06v3e1HggbD3RLbFY)

    (genre:"classical" | genre:"contemporary classical" | genre:"orchestral"
     | genre:"orchestra" | genre:"symphony" | genre:"chamber music"
     | genre:"string quartet" | genre:"concerto" | genre:"classical piano" | genre:"opera"
     | genre:"ballet" | genre:"choral" | genre:"early music" | genre:"renaissance"
     | genre:"baroque" | genre:"impressionism" | genre:"post-romantic era"
     | genre:"classical crossover" | genre:"japanese classical" | genre:"expressionism"
     | genre:"gregorian chant"
     | (genre:"NONE" &
       (artist:"Jess Gillam")))
    - genre-bucket:"Movies"
    - genre-bucket:"Guitarra Clasica"
    - playlist:"Shaken And Stirred"

### Other Instrumental

Music without a singer taking centre stage. Solo piano, ambient textures and slow-building instrumental pieces.

Manual override · [genre-Other Instrumental](https://open.spotify.com/playlist/0MZcKJvgJN1SUhnEzf2Vcm)

    (genre:"neoclassical" | genre:"minimalism" | genre:"new age" | genre:"ambient"
     | genre:"space music" | genre:"electroacoustic" | genre:"electronic classical"
     | genre:"instrumental" | genre:"solo piano"
     | (genre:"NONE" &
       (artist:"Colin Stetson" | artist:"Dardust" | artist:"Kfir Ochaion"
        | artist:"Yann Tiersen")))
    - genre-bucket:"Movies"
    - genre-bucket:"Guitarra Clasica"
    - genre-bucket:"Classical Music"

### Jazz & Swing

Jazz in small clubs and big ballrooms, from intimate vocal standards to full swing orchestras.

Manual override · [genre-Jazz & Swing](https://open.spotify.com/playlist/1FiRvnU0vLYZq5daVEN9RO)

    (genre:"jazz" | genre:"british jazz" | genre:"cool jazz" | genre:"hard bop"
     | genre:"jazz fusion" | genre:"jazz funk" | genre:"nu jazz" | genre:"acid jazz"
     | genre:"soul jazz" | genre:"indie jazz" | genre:"experimental jazz"
     | genre:"free jazz" | genre:"ambient jazz" | genre:"smooth jazz"
     | genre:"vocal jazz" | genre:"latin jazz" | genre:"brazilian jazz"
     | genre:"afro-cuban jazz" | genre:"french jazz" | genre:"boogie-woogie"
     | genre:"ragtime" | genre:"big band" | genre:"swing music"
     | genre:"adult standards" | genre:"swing" | genre:"electro swing"
     | (genre:"NONE" &
       (artist:"Jon Batiste" | artist:"Melanie De Biasio")))

### Easy Listening

Acoustic songwriting, folk, soul and R&B alongside laid-back lounge and coffeehouse favourites.

Manual override · [genre-Easy Listening](https://open.spotify.com/playlist/0BOXt0cJFPkfA5vQgy7a3o)

    (genre:"folk" | genre:"indie folk" | genre:"traditional folk"
     | genre:"british folk" | genre:"irish folk" | genre:"folk rock"
     | genre:"folk pop" | genre:"ambient folk" | genre:"anti-folk" | genre:"celtic"
     | genre:"americana" | genre:"alt country" | genre:"singer-songwriter"
     | genre:"british singer-songwriter" | genre:"singer songwriter"
     | genre:"uk singer songwriter" | genre:"acoustic pop" | genre:"celtic rock"
     | genre:"bluegrass" | genre:"christian folk" | genre:"country blues"
     | genre:"country rock" | genre:"fado" | genre:"folk punk"
     | genre:"folk québécois" | genre:"italian singer-songwriter" | genre:"neofolk"
     | genre:"newgrass" | genre:"roots rock" | genre:"sad sierreño"
     | genre:"sea shanties" | genre:"traditional music" | genre:"lounge"
     | genre:"easy listening" | genre:"downtempo" | genre:"bossa nova"
     | genre:"jazz ballads" | genre:"smooth jazz" | genre:"cool jazz"
     | genre:"jazz pop" | genre:"quiet storm" | genre:"soft pop" | genre:"neo mellow"
     | genre:"chillwave" | genre:"chanson québécoise" | genre:"exotica"
     | genre:"jazz beats" | genre:"lo-fi beats" | genre:"lo-fi hip hop"
     | genre:"soul" | genre:"classic soul" | genre:"motown" | genre:"northern soul"
     | genre:"retro soul" | genre:"philly soul" | genre:"neo soul"
     | genre:"indie soul" | genre:"r&b" | genre:"alternative r&b" | genre:"uk r&b"
     | genre:"funk" | genre:"disco" | genre:"new jack swing" | genre:"soul blues"
     | genre:"pop soul" | genre:"afro soul" | genre:"afro r&b" | genre:"afrobeat"
     | genre:"classic blues" | genre:"contemporary r&b" | genre:"doo-wop"
     | genre:"modern blues" | genre:"post-disco" | genre:"afrobeats"
     | (genre:"NONE" &
       (artist:"Agnes Obel" | artist:"Aimee Mann" | artist:"Amy Winehouse" | artist:"Ane Brun"
        | artist:"Arlo Parks" | artist:"Ásgeir" | artist:"Beatrix" | artist:"Birdy"
        | artist:"Celeste" | artist:"Chaka Khan" | artist:"Corinne Bailey Rae" | artist:"Dido"
        | artist:"Dionne Warwick" | artist:"Duffy" | artist:"Dusty Springfield"
        | artist:"Eva Cassidy" | artist:"Feist" | artist:"Hozier" | artist:"James Morrison"
        | artist:"Joan As Police Woman" | artist:"Jonathan Jeremiah" | artist:"Kali Uchis"
        | artist:"Kathryn Joseph" | artist:"Katie Melua" | artist:"Kings of Convenience"
        | artist:"Kwabs" | artist:"Leona Naess" | artist:"Lisa Hannigan"
        | artist:"London Grammar" | artist:"Lucinda Chua" | artist:"Lucy Spraggan"
        | artist:"Patrick Watson" | artist:"Rag'n'Bone Man" | artist:"Ray LaMontagne"
        | artist:"Sade" | artist:"Seal" | artist:"serpentwithfeet" | artist:"Tammy Adams"
        | artist:"The Breath" | artist:"This Is The Kit" | artist:"Villagers")))

### Eletronica

Ambient synths and trip hop through to house, trance and dance-floor anthems.

Manual override · [genre-Eletronica](https://open.spotify.com/playlist/0VjAGIoVK6moMG5LYF5rNr)

    (genre:"electronic" | genre:"electronica" | genre:"trip hop" | genre:"idm"
     | genre:"glitch" | genre:"electro" | genre:"dub techno" | genre:"dark ambient"
     | genre:"drone" | genre:"indietronica" | genre:"plunderphonics"
     | genre:"breakcore" | genre:"drift phonk" | genre:"dubstep"
     | genre:"electrocumbia" | genre:"future bass" | genre:"indie electronic"
     | genre:"melodic bass" | genre:"musique concrète" | genre:"phonk"
     | genre:"vaporwave" | genre:"witch house" | genre:"trance"
     | genre:"progressive trance" | genre:"rave" | genre:"edm" | genre:"eurodance"
     | genre:"house" | genre:"progressive house" | genre:"french house"
     | genre:"disco house" | genre:"acid house" | genre:"melodic house"
     | genre:"tech house" | genre:"techno" | genre:"melodic techno"
     | genre:"breakbeat" | genre:"big beat" | genre:"drum and bass"
     | genre:"alternative dance" | genre:"indie dance" | genre:"nu disco"
     | genre:"hi-nrg" | genre:"tropical house" | genre:"lo-fi house"
     | genre:"uk garage" | genre:"jazz house" | genre:"deep house"
     | genre:"electro house" | genre:"acid techno" | genre:"afro house"
     | genre:"afro tech" | genre:"ballroom vogue" | genre:"big room"
     | genre:"brazilian bass" | genre:"chicago house" | genre:"drumstep"
     | genre:"future house" | genre:"gabber" | genre:"happy hardcore"
     | genre:"hard house" | genre:"hip house" | genre:"italo dance" | genre:"jungle"
     | genre:"latin house" | genre:"minimal techno" | genre:"moombahton"
     | genre:"new rave" | genre:"organic house" | genre:"psytrance"
     | genre:"stutter house" | genre:"tribal house" | genre:"uk funky"
     | artist:"Röyksopp"
     | (genre:"NONE" &
       (artist:"Gidge" | artist:"Gorillaz" | artist:"Hannah Peel" | artist:"Imogen Heap"
        | artist:"James Blake" | artist:"Jamie xx" | artist:"Jungle" | artist:"M83"
        | artist:"Public Service Broadcasting" | artist:"R Plus" | artist:"Robot Koch"
        | artist:"Thom Yorke")))

### New Wave & Synthpop

Sharp guitars, sequencers and pop hooks, wherever and whenever they were recorded.

Manual override · [genre-New Wave & Synthpop](https://open.spotify.com/playlist/6DG9eC9tswLJY7gEgnNyfc)

    (genre:"new wave" | genre:"new romantic" | genre:"permanent wave" | genre:"synthpop"
     | genre:"synthwave" | genre:"darkwave" | genre:"cold wave" | genre:"post-punk"
     | genre:"electroclash" | genre:"electropop" | genre:"neue deutsche welle"
     | genre:"deathrock" | genre:"ebm" | genre:"industrial" | genre:"italo disco"
     | (genre:"NONE" &
       (artist:"Blondie" | artist:"BROODS" | artist:"Fine Young Cannibals" | artist:"INXS"
        | artist:"Nik Kershaw" | artist:"Pretenders" | artist:"The Police" | artist:"YAZ")))

### Indie and Rock

Jangling indie guitars, Britpop and shoegaze alongside classic rock, punk and metal.

Manual override · [genre-Indie and Rock](https://open.spotify.com/playlist/0xY81y1elBh5yVaMhZnbic)

    (genre:"indie" | genre:"indie rock" | genre:"indie pop" | genre:"britpop"
     | genre:"madchester" | genre:"jangle pop" | genre:"shoegaze" | genre:"dream pop"
     | genre:"chamber pop" | genre:"bedroom pop" | genre:"neo-psychedelic"
     | genre:"slowcore" | genre:"lo-fi indie" | genre:"egg punk"
     | genre:"german indie" | genre:"hindi indie" | genre:"indonesian indie"
     | genre:"latin alternative" | genre:"latin indie" | genre:"rock"
     | genre:"classic rock" | genre:"alternative rock" | genre:"art rock"
     | genre:"progressive rock" | genre:"psychedelic rock" | genre:"space rock"
     | genre:"glam rock" | genre:"hard rock" | genre:"blues rock"
     | genre:"garage rock" | genre:"grunge" | genre:"post-grunge" | genre:"punk"
     | genre:"pop punk" | genre:"post-rock" | genre:"gothic rock"
     | genre:"industrial rock" | genre:"alternative metal" | genre:"proto-punk"
     | genre:"funk rock" | genre:"rockabilly" | genre:"acid rock" | genre:"aor"
     | genre:"djent" | genre:"drone metal" | genre:"emo" | genre:"hardcore"
     | genre:"hardcore punk" | genre:"indie punk" | genre:"indorock"
     | genre:"industrial metal" | genre:"k-rock" | genre:"krautrock"
     | genre:"math rock" | genre:"mathcore" | genre:"metal" | genre:"metalcore"
     | genre:"midwest emo" | genre:"nu metal" | genre:"progressive metal"
     | genre:"psychobilly" | genre:"queercore" | genre:"rap rock"
     | genre:"riot grrrl" | genre:"rock and roll" | genre:"rock québécois"
     | genre:"ska punk" | genre:"sludge metal" | genre:"southern rock"
     | genre:"stoner rock"
     | (genre:"NONE" &
       (artist:"Aqualung" | artist:"Bastille" | artist:"Bruce Springsteen" | artist:"C Duncan"
        | artist:"Chris Isaak" | artist:"Coldplay" | artist:"Damon Albarn"
        | artist:"Deacon Blue" | artist:"Death Cab for Cutie" | artist:"Ed O'Brien"
        | artist:"Elbow" | artist:"English Teacher" | artist:"Father John Misty"
        | artist:"Freddie Mercury" | artist:"Garbage" | artist:"Julia Jacklin"
        | artist:"Karen O" | artist:"Keane" | artist:"Kings of Leon" | artist:"Lowly"
        | artist:"mary in the junkyard" | artist:"Not For Radio" | artist:"Palace Winter"
        | artist:"Paul McCartney" | artist:"Phoebe Bridgers" | artist:"Scouting For Girls"
        | artist:"Sinéad O'Connor" | artist:"Snow Patrol" | artist:"Suki Waterhouse"
        | artist:"Tessa Rose Jackson" | artist:"The 88" | artist:"The Dandy Warhols"
        | artist:"The Favors" | artist:"The Fratellis" | artist:"The Magnetic North"
        | artist:"White Rabbits" | artist:"Wings")))

### Pop

Big choruses and left-field pop, with room for a soft spot or two.

Manual override · [genre-Pop](https://open.spotify.com/playlist/2yFl852A5rDfqPun9BMUus)

    (genre:"pop" | genre:"art pop" | genre:"baroque pop" | genre:"power pop"
     | genre:"soft pop" | genre:"electropop" | genre:"swedish pop" | genre:"norwegian pop"
     | genre:"french pop" | genre:"indie pop" | genre:"hyperpop" | genre:"yacht rock"
     | genre:"soft rock" | genre:"nederpop" | genre:"dansk pop" | genre:"dance pop"
     | genre:"malaysian pop" | genre:"afropop" | genre:"bangla pop"
     | genre:"bubblegum pop" | genre:"chanson" | genre:"dansktop" | genre:"finnish pop"
     | genre:"flamenco pop" | genre:"french indie pop" | genre:"iskelmä"
     | genre:"moroccan pop" | genre:"pop québécoise" | genre:"retro pop"
     | genre:"schlager" | genre:"schlagerparty" | genre:"variété française"
     | (genre:"NONE" &
       (artist:"ABBA" | artist:"Billie Eilish" | artist:"Cyndi Lauper"
        | artist:"Ellie Goulding" | artist:"Elton John" | artist:"FINNEAS"
        | artist:"George Michael" | artist:"Harry Styles" | artist:"Jessie Buckley"
        | artist:"Lana Del Rey" | artist:"Lily Allen" | artist:"Lorde" | artist:"Madonna"
        | artist:"Michael Jackson" | artist:"Nancy Sinatra" | artist:"Neneh Cherry"
        | artist:"Olivia Newton-John" | artist:"Paul Young" | artist:"Pharrell Williams"
        | artist:"Robbie Williams" | artist:"Sia" | artist:"Tina Turner" | artist:"Tom Odell")))
