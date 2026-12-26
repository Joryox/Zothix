# Fotos del examen

101 imágenes de Wikimedia Commons con licencia libre. Sirven para saber cómo le va al sistema con fotos **nuevas**: no se usaron para entrenar los modelos ni para corregir el programa.

## Cómo se eligieron

Se hicieron 36 búsquedas en Commons («starry night», «Orion constellation night sky», «cielo estrellado», «Sternenhimmel»…), que dieron 1 032 resultados distintos. De ahí salieron 104 fotos:

1. **De celular (34):** las 60 tomadas con un teléfono, según sus datos, menos las 26 cuyo título dice que no son del cielo de noche (techos, edificios, pinturas).
2. **De cámara (70):** una muestra al azar entre las que mencionan estrellas, cielo o constelaciones en el título, sin las que anuncian trazos, telescopio, auroras o pinturas.

Se quitaron 3: una ya estaba entre las fotos de desarrollo, otra era la versión editada de una foto de la misma muestra y otra era el retrato de una persona.

## Cómo se clasificaron

Antes de correr el programa por primera vez se miró cada foto y se anotó en `examen.json` si es **apta**: una foto normal del cielo de noche en la que se distinguen al menos 10 estrellas. Hay 64 aptas (24 de celular y 40 de cámara) y 37 que no lo son (de día, sin estrellas, trazos de estrellas, telescopio, varias fotos unidas, dibujos). La razón está en `nota`.

Después de correrlo se revisó a ojo cada foto reconocida, con las constelaciones dibujadas encima. `verificado` es el centro de la foto (ascensión recta y declinación, en grados) que se comprobó así.

Una de ellas (`cel002`) descubrió, antes de medir, que el sistema rechazaba los JPEG con una segunda imagen adentro que guardan algunos celulares. Es lo único que se corrigió gracias a estas fotos.

Las imágenes están reducidas a 1 024 píxeles de lado largo, igual que lo hace el sistema, y sin datos EXIF: el programa no sabe la fecha, el lugar ni el lente. `python manage.py evaluar` las mide y escribe el resultado en `docs/generado/reconocimiento.json`.

## Créditos

| Archivo | Autor | Licencia | Página en Commons |
|---|---|---|---|
| `cel000.jpg` | Lucy Yunxi Hu/IAU OAE | CC BY 4.0 | [Sailing the Celestial Seas (ann23043z)](https://commons.wikimedia.org/wiki/File:Sailing_the_Celestial_Seas_%28ann23043z%29.jpg) |
| `cel001.jpg` | Jianfeng Dai/IAU OAE | CC BY 4.0 | [The Geminid Fireball (ann23043v)](https://commons.wikimedia.org/wiki/File:The_Geminid_Fireball_%28ann23043v%29.jpg) |
| `cel002.jpg` | Wilson Alexander Nicklaus | CC BY-SA 4.0 | [Stars and Silhouettes of Trees on the Horizon](https://commons.wikimedia.org/wiki/File:Stars_and_Silhouettes_of_Trees_on_the_Horizon.jpg) |
| `cel003.jpg` | Shyamal L. | CC BY-SA 4.0 | [Wynaad night sky 20211212 230741](https://commons.wikimedia.org/wiki/File:Wynaad_night_sky_20211212_230741.jpg) |
| `cel004.jpg` | Habbib HOBBIT | CC BY 4.0 | [Taurus and Orion Constellation on a starry night sky with Milky Way](https://commons.wikimedia.org/wiki/File:Taurus_and_Orion_Constellation_on_a_starry_night_sky_with_Milky_Way.jpg) |
| `cel005.jpg` | Bhaiyaji Smile 123 | CC BY 4.0 | [Orion constellation in night sky](https://commons.wikimedia.org/wiki/File:Orion_constellation_in_night_sky.jpg) |
| `cel006.jpg` | Doc James | CC BY-SA 4.0 | [PXL 20201025 175727046.NIGHT](https://commons.wikimedia.org/wiki/File:PXL_20201025_175727046.NIGHT.jpg) |
| `cel007.jpg` | Ox1997cow | CC BY-SA 4.0 | [서울에서 촬영한 북두칠성](https://commons.wikimedia.org/wiki/File:%EC%84%9C%EC%9A%B8%EC%97%90%EC%84%9C_%EC%B4%AC%EC%98%81%ED%95%9C_%EB%B6%81%EB%91%90%EC%B9%A0%EC%84%B1.jpg) |
| `cel009.jpg` | YagnKambariya | CC0 | [Venus,Moon,Orion](https://commons.wikimedia.org/wiki/File:Venus,Moon,Orion.jpg) |
| `cel010.jpg` | ShaniaJ | CC BY-SA 4.0 | [Wadi Shawka night sky 03](https://commons.wikimedia.org/wiki/File:Wadi_Shawka_night_sky_03.jpg) |
| `cel011.jpg` | ShaniaJ | CC BY-SA 4.0 | [Wadi Shawka night sky 01](https://commons.wikimedia.org/wiki/File:Wadi_Shawka_night_sky_01.jpg) |
| `cel012.jpg` | Maekate13 | CC BY-SA 4.0 | [Be a witness in this beautiful night sky](https://commons.wikimedia.org/wiki/File:Be_a_witness_in_this_beautiful_night_sky.jpg) |
| `cel013.jpg` | Bimal khatri311 | CC BY-SA 4.0 | [Sky at night](https://commons.wikimedia.org/wiki/File:Sky_at_night.jpg) |
| `cel014.jpg` | Shyamal L. | CC BY-SA 4.0 | [Wynaad night sky 20211212 230907](https://commons.wikimedia.org/wiki/File:Wynaad_night_sky_20211212_230907.jpg) |
| `cel015.jpg` | Shyamal L. | CC BY-SA 4.0 | [Wynaad night sky 20211212 230221](https://commons.wikimedia.org/wiki/File:Wynaad_night_sky_20211212_230221.jpg) |
| `cel016.jpg` | Shyamal L. | CC BY-SA 4.0 | [Wynaad night sky 20211213 141548](https://commons.wikimedia.org/wiki/File:Wynaad_night_sky_20211213_141548.jpg) |
| `cel017.jpg` | Shyamal L. | CC BY-SA 4.0 | [Wynaad night sky 20211212 230821](https://commons.wikimedia.org/wiki/File:Wynaad_night_sky_20211212_230821.jpg) |
| `cel018.jpg` | Moussaoubrahim Abdelwadoua | CC BY-SA 4.0 | [PXL 20211224 123726392.NIGHT](https://commons.wikimedia.org/wiki/File:PXL_20211224_123726392.NIGHT.jpg) |
| `cel019.jpg` | Bkemaoe HOMA | CC BY-SA 4.0 | [HK night 佐敦 Jordan 西貢街 Saigon Street night sky view July 2022 Px3 01](https://commons.wikimedia.org/wiki/File:HK_night_%E4%BD%90%E6%95%A6_Jordan_%E8%A5%BF%E8%B2%A2%E8%A1%97_Saigon_Street_night_sky_view_July_2022_Px3_01.jpg) |
| `cel020.jpg` | Nelynnnnn | CC BY-SA 4.0 | [Nights sight Gurkha Hut](https://commons.wikimedia.org/wiki/File:Nights_sight_Gurkha_Hut.jpg) |
| `cel021.jpg` | DDwivedi2003 | CC0 | [Night and the sky](https://commons.wikimedia.org/wiki/File:Night_and_the_sky.jpg) |
| `cel022.jpg` | Shajinss | CC BY-SA 4.0 | [Night sky with beautiful moon](https://commons.wikimedia.org/wiki/File:Night_sky_with_beautiful_moon.jpg) |
| `cel023.jpg` | UNI279 | CC BY-SA 4.0 | [Night Sky 2025-04-22](https://commons.wikimedia.org/wiki/File:Night_Sky_2025-04-22.jpg) |
| `cel024.jpg` | Avya.clicks | CC BY-SA 4.0 | [Royal Night Sky](https://commons.wikimedia.org/wiki/File:Royal_Night_Sky.jpg) |
| `cel025.jpg` | Brandon Ghany / Horizon Productions SFL | Public domain | [PXL 20241002 110953897.MP (54062297694)](https://commons.wikimedia.org/wiki/File:PXL_20241002_110953897.MP_%2854062297694%29.jpg) |
| `cel026.jpg` | I Gede Krisna Dharmayudha | CC BY-SA 4.0 | [Orion and Sirius in the Sky (Bali)](https://commons.wikimedia.org/wiki/File:Orion_and_Sirius_in_the_Sky_%28Bali%29.jpg) |
| `cel027.jpg` | Saggittarius A | CC BY-SA 4.0 | [Campomarino cielo stellato 2](https://commons.wikimedia.org/wiki/File:Campomarino_cielo_stellato_2.jpg) |
| `cel028.jpg` | Saggittarius A | CC BY-SA 4.0 | [Campomarino cielo stellato 1](https://commons.wikimedia.org/wiki/File:Campomarino_cielo_stellato_1.jpg) |
| `cel029.jpg` | Горбунова М.С. | CC BY-SA 4.0 | [Night sky in Semion](https://commons.wikimedia.org/wiki/File:Night_sky_in_Semion.jpg) |
| `cel030.jpg` | Ezra Milaa | CC BY-SA 4.0 | [Rasi Orion Di Waktu Subuh](https://commons.wikimedia.org/wiki/File:Rasi_Orion_Di_Waktu_Subuh.jpg) |
| `cel031.jpg` | SPJ777 | CC BY 4.0 | [Orion Constellation 26-10-25](https://commons.wikimedia.org/wiki/File:Orion_Constellation_26-10-25.jpg) |
| `cel032.jpg` | SPJ777 | CC BY 4.0 | [Orion constellation , Jupiter, and Aldebaran](https://commons.wikimedia.org/wiki/File:Orion_constellation_,_Jupiter,_and_Aldebaran.jpg) |
| `cel033.jpg` | Петров Денис Александрович | CC BY 4.0 | [Night starry sky](https://commons.wikimedia.org/wiki/File:Night_starry_sky.jpg) |
| `cam034.jpg` | ESO/B. Tafreshi (twanight.org) | CC BY 4.0 | [Orion the Hunter Watches Over ALMA](https://commons.wikimedia.org/wiki/File:Orion_the_Hunter_Watches_Over_ALMA.jpg) |
| `cam035.jpg` | MARELBU | CC BY 3.0 | [Santa Cruz, CA USA - Big Dipper 85th Anniversary - Santa Cruz Beach Boardwalk - panoramio (2)](https://commons.wikimedia.org/wiki/File:Santa_Cruz,_CA_USA_-_Big_Dipper_85th_Anniversary_-_Santa_Cruz_Beach_Boardwalk_-_panoramio_%282%29.jpg) |
| `cam036.jpg` | Aperture Vintage aperturevintage | CC0 | [Stars over the mountain (Unsplash)](https://commons.wikimedia.org/wiki/File:Stars_over_the_mountain_%28Unsplash%29.jpg) |
| `cam037.jpg` | J.Colosimo (www.colosimophotography.com)/ESO | CC BY 4.0 | [Cloaked in Stars](https://commons.wikimedia.org/wiki/File:Cloaked_in_Stars.jpg) |
| `cam038.jpg` | W.carter | CC0 | [Stars and Milky Way over Åbyfjorden 4](https://commons.wikimedia.org/wiki/File:Stars_and_Milky_Way_over_%C3%85byfjorden_4.jpg) |
| `cam039.jpg` | Jordan McQueen jordanfmcqueen | CC0 | [Yosemite cliff under stars (Unsplash)](https://commons.wikimedia.org/wiki/File:Yosemite_cliff_under_stars_%28Unsplash%29.jpg) |
| `cam040.jpg` | Cmuelle8 | CC0 | [Sternenhimmel am Aussichtspunkt Eythra des Zwenkauer Sees -Zenitblick u. a. mit Sternbild Schwan bzw. Cygnus- September 2024](https://commons.wikimedia.org/wiki/File:Sternenhimmel_am_Aussichtspunkt_Eythra_des_Zwenkauer_Sees_-Zenitblick_u._a._mit_Sternbild_Schwan_bzw._Cygnus-_September_2024.jpg) |
| `cam041.jpg` | Philaidn | CC BY-SA 4.0 | [Sternen-Session I](https://commons.wikimedia.org/wiki/File:Sternen-Session_I.jpg) |
| `cam042.jpg` | nanamori | CC BY 3.0 | [Big Dipper and wind farms 北斗七星と風力発電所 山口県下関市豊北町白滝山 - panoramio](https://commons.wikimedia.org/wiki/File:Big_Dipper_and_wind_farms_%E5%8C%97%E6%96%97%E4%B8%83%E6%98%9F%E3%81%A8%E9%A2%A8%E5%8A%9B%E7%99%BA%E9%9B%BB%E6%89%80_%E5%B1%B1%E5%8F%A3%E7%9C%8C%E4%B8%8B%E9%96%A2%E5%B8%82%E8%B1%8A%E5%8C%97%E7%94%BA%E7%99%BD%E6%BB%9D%E5%B1%B1_-_panoramio.jpg) |
| `cam043.jpg` | Holger Uwe Schmitt | CC BY-SA 4.0 | [Sternenhimmel über dem Deutschordensschloss Bad Mergentheim. 03](https://commons.wikimedia.org/wiki/File:Sternenhimmel_%C3%BCber_dem_Deutschordensschloss_Bad_Mergentheim._03.jpg) |
| `cam044.jpg` | msdte | CC BY 3.0 | [Сыктывкар. Полночь. Звездное небо, и, кажется, северное сияние у самого горизонта - panoramio](https://commons.wikimedia.org/wiki/File:%D0%A1%D1%8B%D0%BA%D1%82%D1%8B%D0%B2%D0%BA%D0%B0%D1%80._%D0%9F%D0%BE%D0%BB%D0%BD%D0%BE%D1%87%D1%8C._%D0%97%D0%B2%D0%B5%D0%B7%D0%B4%D0%BD%D0%BE%D0%B5_%D0%BD%D0%B5%D0%B1%D0%BE,_%D0%B8,_%D0%BA%D0%B0%D0%B6%D0%B5%D1%82%D1%81%D1%8F,_%D1%81%D0%B5%D0%B2%D0%B5%D1%80%D0%BD%D0%BE%D0%B5_%D1%81%D0%B8%D1%8F%D0%BD%D0%B8%D0%B5_%D1%83_%D1%81%D0%B0%D0%BC%D0%BE%D0%B3%D0%BE_%D0%B3%D0%BE%D1%80%D0%B8%D0%B7%D0%BE%D0%BD%D1%82%D0%B0_-_panoramio.jpg) |
| `cam045.jpg` | Teddy Kelley | CC0 | [MountainsWithStars](https://commons.wikimedia.org/wiki/File:MountainsWithStars.jpg) |
| `cam047.jpg` | ImagePerson | CC BY 4.0 | [Constellation Orion, Pleiades Starfield 7244](https://commons.wikimedia.org/wiki/File:Constellation_Orion,_Pleiades_Starfield_7244.jpg) |
| `cam048.jpg` | Astroval1 | CC BY-SA 4.0 | [Big Dipper Ursa Major over Old Faithful geyser Yellowstone National Park Wyoming Astrophotography](https://commons.wikimedia.org/wiki/File:Big_Dipper_Ursa_Major_over_Old_Faithful_geyser_Yellowstone_National_Park_Wyoming_Astrophotography.jpg) |
| `cam050.jpg` | Giles Laurent | CC BY-SA 4.0 | [036 Milky Way during Perseids seen from Oeschinensee with water reflections Photo by Giles Laurent](https://commons.wikimedia.org/wiki/File:036_Milky_Way_during_Perseids_seen_from_Oeschinensee_with_water_reflections_Photo_by_Giles_Laurent.jpg) |
| `cam051.jpg` | Lion's the Tiger | CC BY-SA 4.0 | [Chinese Constellations](https://commons.wikimedia.org/wiki/File:Chinese_Constellations.jpg) |
| `cam052.jpg` | Isaac Ramos Chavira | CC0 | [Constelación de Orión en la Zona del Silencio](https://commons.wikimedia.org/wiki/File:Constelaci%C3%B3n_de_Ori%C3%B3n_en_la_Zona_del_Silencio.jpg) |
| `cam053.jpg` | Nuno Morão from Lisboa, Portugal | CC BY-SA 2.0 | [Céu estrelado, Évora, 2012.08.09 (12880238413)](https://commons.wikimedia.org/wiki/File:C%C3%A9u_estrelado,_%C3%89vora,_2012.08.09_%2812880238413%29.jpg) |
| `cam054.jpg` | Carsten Plein | CC BY-SA 3.0 | [Sternenhimmel über Haltern am See (inkl. Sternschnuppe) - panoramio](https://commons.wikimedia.org/wiki/File:Sternenhimmel_%C3%BCber_Haltern_am_See_%28inkl._Sternschnuppe%29_-_panoramio.jpg) |
| `cam055.jpg` | Maurício Fanfa from Santa Maria, Rio Grande do Sul, Brasil | CC BY-SA 2.0 | [Céu estrelado no topo de edifício abandonado (14697854856)](https://commons.wikimedia.org/wiki/File:C%C3%A9u_estrelado_no_topo_de_edif%C3%ADcio_abandonado_%2814697854856%29.jpg) |
| `cam056.jpg` | USFWS Mountain-Prairie | Public domain | [Orion viewed from Patzer WPA (15477418552)](https://commons.wikimedia.org/wiki/File:Orion_viewed_from_Patzer_WPA_%2815477418552%29.jpg) |
| `cam057.jpg` | Pasquisupertramp | CC BY-SA 4.0 | [Vecchio Pino Loricato e cielo stellato](https://commons.wikimedia.org/wiki/File:Vecchio_Pino_Loricato_e_cielo_stellato.jpg) |
| `cam058.jpg` | Allysson Macario | CC BY-SA 4.0 | [Paisagem em composição com o céu](https://commons.wikimedia.org/wiki/File:Paisagem_em_composi%C3%A7%C3%A3o_com_o_c%C3%A9u.jpg) |
| `cam059.jpg` | Taavi Niittee | CC0 | [Orion constellation](https://commons.wikimedia.org/wiki/File:Orion_constellation.jpg) |
| `cam060.jpg` | NPS | Public domain | [Black and white photo of the Milky Way and a constellation of stars over snow-capped Wheeler Peak at Great Basin National Park. (0d575687-1dd8-b71b-0beb-5db03efaf04b)](https://commons.wikimedia.org/wiki/File:Black_and_white_photo_of_the_Milky_Way_and_a_constellation_of_stars_over_snow-capped_Wheeler_Peak_at_Great_Basin_National_Park._%280d575687-1dd8-b71b-0beb-5db03efaf04b%29.jpg) |
| `cam061.jpg` | ESO/F. Char | CC BY 4.0 | [Stars Circle over the Residencia at Cerro Paranal](https://commons.wikimedia.org/wiki/File:Stars_Circle_over_the_Residencia_at_Cerro_Paranal.jpg) |
| `cam062.jpg` | Thomas Bresson | CC BY 3.0 | [2012-09-18 05-35-02-orion-taurus-and-10c-22f-25d-30o](https://commons.wikimedia.org/wiki/File:2012-09-18_05-35-02-orion-taurus-and-10c-22f-25d-30o.jpg) |
| `cam063.jpg` | Talesofaviewfinder | CC BY-SA 4.0 | [Starry night 2025](https://commons.wikimedia.org/wiki/File:Starry_night_2025.jpg) |
| `cam064.jpg` | Giles Laurent | CC BY-SA 4.0 | [008 Milky way aligned with the Matterhorn reflecting in Stellisee Photo by Giles Laurent](https://commons.wikimedia.org/wiki/File:008_Milky_way_aligned_with_the_Matterhorn_reflecting_in_Stellisee_Photo_by_Giles_Laurent.jpg) |
| `cam065.jpg` | Korney Violin reka | CC0 | [Starry sky over rough mountains (Unsplash)](https://commons.wikimedia.org/wiki/File:Starry_sky_over_rough_mountains_%28Unsplash%29.jpg) |
| `cam066.jpg` | European Space Agency (ESA/Hubble). Credit ESA/Hubble in any reuse of this image | CC BY 4.0 | [Starsinthesky](https://commons.wikimedia.org/wiki/File:Starsinthesky.jpg) |
| `cam067.jpg` | Thomas Bresson | CC BY 3.0 | [2012-02-21 21-01-50-orion-78f-12d-11o](https://commons.wikimedia.org/wiki/File:2012-02-21_21-01-50-orion-78f-12d-11o.jpg) |
| `cam068.jpg` | Xaviaranda | CC BY-SA 4.0 | [La constel·lació de Orió i l'estrella Betelgeuse](https://commons.wikimedia.org/wiki/File:La_constel%C2%B7laci%C3%B3_de_Ori%C3%B3_i_l'estrella_Betelgeuse.jpg) |
| `cam069.jpg` | Giovanni Battista Fontana | CC0 | [Giovanni Battista Fontana, Allegory of the Starry Sky](https://commons.wikimedia.org/wiki/File:Giovanni_Battista_Fontana,_Allegory_of_the_Starry_Sky.jpg) |
| `cam070.jpg` | Herr K aus W | CC BY-SA 4.0 | [Sylter Ellenbogen Anfang Mai 2024; zwei Leuchttürme, Sternenhimmel Nordlichter](https://commons.wikimedia.org/wiki/File:Sylter_Ellenbogen_Anfang_Mai_2024%3B_zwei_Leuchtt%C3%BCrme,_Sternenhimmel_Nordlichter.jpg) |
| `cam071.jpg` | Thomas Bresson | CC BY 3.0 | [2012-02-27 21-34-00-pano-orion-28f-41d-8o](https://commons.wikimedia.org/wiki/File:2012-02-27_21-34-00-pano-orion-28f-41d-8o.jpg) |
| `cam072.jpg` | Joe Martin | CC BY 2.0 | [Night sky - Flickr - Joe Martin Photography](https://commons.wikimedia.org/wiki/File:Night_sky_-_Flickr_-_Joe_Martin_Photography.jpg) |
| `cam073.jpg` | Andrew Smith from Seattle, WA, USA | CC BY-SA 2.0 | [The Sky at Night (4624115213)](https://commons.wikimedia.org/wiki/File:The_Sky_at_Night_%284624115213%29.jpg) |
| `cam074.jpg` | Oliver Gutiérrez Suárez (StarlightHunter.com) | CC BY-SA 4.0 | [Orion Belt dual narrowband](https://commons.wikimedia.org/wiki/File:Orion_Belt_dual_narrowband.jpg) |
| `cam075.jpg` | W.carter | CC0 | [Stars and Milky Way over Åbyfjorden 2](https://commons.wikimedia.org/wiki/File:Stars_and_Milky_Way_over_%C3%85byfjorden_2.jpg) |
| `cam076.jpg` | G. Lamar | CC BY 2.0 | [Starry Starry Night...Now I Understand (In Explorer May 2020) - Flickr - G. Lamar](https://commons.wikimedia.org/wiki/File:Starry_Starry_Night...Now_I_Understand_%28In_Explorer_May_2020%29_-_Flickr_-_G._Lamar.jpg) |
| `cam077.jpg` | Jean-François Millet | Public domain | [Starry Night by Jean-François Millet](https://commons.wikimedia.org/wiki/File:Starry_Night_by_Jean-Fran%C3%A7ois_Millet.jpeg) |
| `cam078.jpg` | Alex Conu/IAU OAE | CC BY 4.0 | [Romanian Orion (ann22042i)](https://commons.wikimedia.org/wiki/File:Romanian_Orion_%28ann22042i%29.jpg) |
| `cam079.jpg` | Igor da Bari | CC BY 4.0 | [The Orion Constellation](https://commons.wikimedia.org/wiki/File:The_Orion_Constellation.jpg) |
| `cam080.jpg` | W.carter | CC0 | [Stars and Milky Way over Åbyfjorden 6](https://commons.wikimedia.org/wiki/File:Stars_and_Milky_Way_over_%C3%85byfjorden_6.jpg) |
| `cam081.jpg` | Giles Laurent | CC BY-SA 4.0 | [050 Matterhorn with plane flying night sky Photo by Giles Laurent](https://commons.wikimedia.org/wiki/File:050_Matterhorn_with_plane_flying_night_sky_Photo_by_Giles_Laurent.jpg) |
| `cam082.jpg` | Thomas Bresson | CC BY 3.0 | [2012-12-31 21-10-15-orion-taurus-5c-25im-21d-27o](https://commons.wikimedia.org/wiki/File:2012-12-31_21-10-15-orion-taurus-5c-25im-21d-27o.jpg) |
| `cam083.jpg` | Tomás Andonie | CC BY 4.0 | [Nebulosa de Orión y polvo interestelar](https://commons.wikimedia.org/wiki/File:Nebulosa_de_Ori%C3%B3n_y_polvo_interestelar.jpg) |
| `cam084.jpg` | Marica Massaro | CC BY-SA 4.0 | [Cielo stellato ad Avezzano](https://commons.wikimedia.org/wiki/File:Cielo_stellato_ad_Avezzano.jpg) |
| `cam085.jpg` | Fernando da Rosa (Fedaro) | CC BY-SA 3.0 | [OrionSouth](https://commons.wikimedia.org/wiki/File:OrionSouth.jpg) |
| `cam086.jpg` | Cmuelle8 | CC0 | [Sternenhimmel am Aussichtspunkt Eythra des Zwenkauer Sees -Nordblick u. a. mit Sternenzug Großer Wagen- September 2024](https://commons.wikimedia.org/wiki/File:Sternenhimmel_am_Aussichtspunkt_Eythra_des_Zwenkauer_Sees_-Nordblick_u._a._mit_Sternenzug_Gro%C3%9Fer_Wagen-_September_2024.jpg) |
| `cam087.jpg` | Pessoa André | CC BY-SA 4.0 | [Pedra Furada no sertão do Piauí com céu cheio de estrelas](https://commons.wikimedia.org/wiki/File:Pedra_Furada_no_sert%C3%A3o_do_Piau%C3%AD_com_c%C3%A9u_cheio_de_estrelas.jpg) |
| `cam088.jpg` | Scanned by David Stapleton (Dsmdgold) of work by unknown 9th century artist | Public domain | [LeidenArateaFOlio48vOrion](https://commons.wikimedia.org/wiki/File:LeidenArateaFOlio48vOrion.jpg) |
| `cam089.jpg` | Takashi Hososhima from Tokyo, Japan | CC BY-SA 2.0 | [Day 4- Stars -2 (8431511862)](https://commons.wikimedia.org/wiki/File:Day_4-_Stars_-2_%288431511862%29.jpg) |
| `cam090.jpg` | Frank Chandler | CC BY-SA 4.0 | [The Big Dipper over Poulnabrone Portal Tomb,](https://commons.wikimedia.org/wiki/File:The_Big_Dipper_over_Poulnabrone_Portal_Tomb,.jpg) |
| `cam091.jpg` | Uroš Novina from Semič, Slovenia | CC BY 2.0 | [Sirius, Orion and Venus (49788085662)](https://commons.wikimedia.org/wiki/File:Sirius,_Orion_and_Venus_%2849788085662%29.jpg) |
| `cam092.jpg` | Andrew E. Weber (published on Flickr by account named www.Pixel.la Free Stock Ph | CC0 | [Beach-night-stars-usa (24216497582)](https://commons.wikimedia.org/wiki/File:Beach-night-stars-usa_%2824216497582%29.jpg) |
| `cam093.jpg` | Likai Lin/IAU OAE | CC BY 4.0 | [Watchtower and Paddy Fields Under the Starry Sky (ann22042j)](https://commons.wikimedia.org/wiki/File:Watchtower_and_Paddy_Fields_Under_the_Starry_Sky_%28ann22042j%29.jpg) |
| `cam094.jpg` | E. Slawik/NOIRLab/NSF/AURA | CC BY 4.0 | [Wide-angle image showing the area of sky (noirlab2027d)](https://commons.wikimedia.org/wiki/File:Wide-angle_image_showing_the_area_of_sky_%28noirlab2027d%29.jpg) |
| `cam095.jpg` | Hypatia Alexandria from Santa Fe | CC BY 2.0 | [Starclouds (49829380866)](https://commons.wikimedia.org/wiki/File:Starclouds_%2849829380866%29.jpg) |
| `cam096.jpg` | Fabien ChA~Xreau, Rob Spearman, Johan Meuris, Matthew Gates, Johannes Gajdosik, | CC BY-SA 4.0 | [Big Dipper - Signpost](https://commons.wikimedia.org/wiki/File:Big_Dipper_-_Signpost.jpg) |
| `cam097.jpg` | Gitti83 | CC BY-SA 4.0 | [Castelgrande - Osservatorio astronomico TT1 ed il cielo stellato](https://commons.wikimedia.org/wiki/File:Castelgrande_-_Osservatorio_astronomico_TT1_ed_il_cielo_stellato.jpg) |
| `cam098.jpg` | BreakdownDiode | CC BY-SA 3.0 | [Orion taken in New Taipei City,Taiwan October 21,2012](https://commons.wikimedia.org/wiki/File:Orion_taken_in_New_Taipei_City,Taiwan_October_21,2012.jpg) |
| `cam099.jpg` | 101_blickwinkel | CC0 | [Landappbw 859229 4871 Nächtlicher Ausblick auf den Sternenhimmel vom Aussichtspunkt Aussichtspunkt am Skulpturenpfad Meßstetten](https://commons.wikimedia.org/wiki/File:Landappbw_859229_4871_N%C3%A4chtlicher_Ausblick_auf_den_Sternenhimmel_vom_Aussichtspunkt_Aussichtspunkt_am_Skulpturenpfad_Me%C3%9Fstetten.jpg) |
| `cam100.jpg` | John Flamsteed | Public domain | [1776 - John Flamsteed - L'Eridan, Orion et Le Lievre (Eridanus Orion and Lepus)](https://commons.wikimedia.org/wiki/File:1776_-_John_Flamsteed_-_L'Eridan,_Orion_et_Le_Lievre_%28Eridanus_Orion_and_Lepus%29.jpg) |
| `cam101.jpg` | Giorgia Hofer/IAU OAE | CC BY 4.0 | [Most Brightest Stars of the Sky (ann22042ac)](https://commons.wikimedia.org/wiki/File:Most_Brightest_Stars_of_the_Sky_%28ann22042ac%29.jpg) |
| `cam102.jpg` | EduardoMSNeves | CC BY-SA 4.0 | [Pedra Azul Milky Way](https://commons.wikimedia.org/wiki/File:Pedra_Azul_Milky_Way.jpg) |
| `cam103.jpg` | Arkelin | CC BY 4.0 | [Sternenhimmel (Robin Sager 2021) (Friedhof Brunnenwiese Wettingen – Kindergrabfeld) 02](https://commons.wikimedia.org/wiki/File:Sternenhimmel_%28Robin_Sager_2021%29_%28Friedhof_Brunnenwiese_Wettingen_%E2%80%93_Kindergrabfeld%29_02.jpg) |
