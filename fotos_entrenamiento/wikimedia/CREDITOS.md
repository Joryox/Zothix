# Fotos de entrenamiento libres (Wikimedia Commons)

93 fotos de cielo nocturno con licencia libre (CC BY, CC BY-SA, CC0 o dominio público), bajadas de Wikimedia
Commons y reducidas a 1024 px de lado largo, sin metadatos (no llevan GPS ni datos de la cámara). Se usan para entrenar
y probar el paso 2 del sistema, «Separar el cielo». Cada foto lleva en `fotos.json` sus marcas: qué cuadritos de 32 px son
cielo (1) y cuáles no (0). Un programa las propuso y un asistente de inteligencia artificial las corrigió foto por foto;
en la pantalla «Fotos de entrenamiento» se pueden revisar y corregir.

21 fotos se apartan para la **prueba** y nunca se usan para entrenar. Las de un mismo autor están todas del mismo lado
(campo `grupo` de `fotos.json`; las del observatorio ESO cuentan como un solo autor), porque suelen ser del mismo lugar o de
la misma noche: si una se usara para entrenar y otra para probar, el modelo ya habría visto la respuesta. Para que la prueba
tuviera las mismas escenas que el resto, las 10 fotos que hubo que cambiar de lado por esa regla se repusieron al azar con
otras de su misma escena.

Para cargarlas: `cd backend && python manage.py importar_fotos ../fotos_entrenamiento/wikimedia --fuente wikimedia`.

| Archivo | Escena | Conjunto | Autor | Licencia | Página en Commons |
|---|---|---|---|---|---|
| `wm000.jpg` | edificios | entrenamiento | Astrobond | CC BY-SA 4.0 | [Assy-Turgen Observatory against the backdrop of the center of the Milky Way and the star-forming region around Antares.jpg](https://commons.wikimedia.org/wiki/File:Assy-Turgen_Observatory_against_the_backdrop_of_the_center_of_the_Milky_Way_and_the_star-forming_region_around_Antares.jpg) |
| `wm002.jpg` | edificios | entrenamiento | International Gemini Observatory/NOIRLab/NSF/AURA/P. Horálek (Institute of Physics in Opava) | CC BY 4.0 | [Grandeur Around Gemini South (iotw2446a).jpg](https://commons.wikimedia.org/wiki/File:Grandeur_Around_Gemini_South_(iotw2446a).jpg) |
| `wm017.jpg` | techo | entrenamiento | Preserved Light Photography | CC BY-SA 3.0 | [Northern Lights Over Red Roofed Cabins (63879565).jpeg](https://commons.wikimedia.org/wiki/File:Northern_Lights_Over_Red_Roofed_Cabins_(63879565).jpeg) |
| `wm020.jpg` | techo | entrenamiento | Sindre Skrede | CC BY 3.0 | [Starlight I (85196709).jpeg](https://commons.wikimedia.org/wiki/File:Starlight_I_(85196709).jpeg) |
| `wm021.jpg` | techo | entrenamiento | Sindre Skrede | CC BY 3.0 | [Starlight Ii (85196707).jpeg](https://commons.wikimedia.org/wiki/File:Starlight_Ii_(85196707).jpeg) |
| `wm022.jpg` | nubes | entrenamiento | Timo Newton-Syms from Helsinki, Finland and Chalfont St Giles, Buckinghamshire, England | CC BY-SA 2.0 | [Stars and clouds in the night sky over Chalfont St Giles.jpg](https://commons.wikimedia.org/wiki/File:Stars_and_clouds_in_the_night_sky_over_Chalfont_St_Giles.jpg) |
| `wm023.jpg` | edificios | entrenamiento | W.carter | CC BY-SA 4.0 | [Stars over houses in Loddebo.jpg](https://commons.wikimedia.org/wiki/File:Stars_over_houses_in_Loddebo.jpg) |
| `wm028.jpg` | otra | prueba | MLapsar | CC BY 4.0 | [Тоже является частью вселенной.jpg](https://commons.wikimedia.org/wiki/File:%D0%A2%D0%BE%D0%B6%D0%B5_%D1%8F%D0%B2%D0%BB%D1%8F%D0%B5%D1%82%D1%81%D1%8F_%D1%87%D0%B0%D1%81%D1%82%D1%8C%D1%8E_%D0%B2%D1%81%D0%B5%D0%BB%D0%B5%D0%BD%D0%BD%D0%BE%D0%B9.jpg) |
| `wm029.jpg` | edificios | entrenamiento | ESO/B. Tafreshi | CC BY 4.0 | [Ancient Constellations over ALMA.jpg](https://commons.wikimedia.org/wiki/File:Ancient_Constellations_over_ALMA.jpg) |
| `wm031.jpg` | arboles | entrenamiento | W.carter | CC BY 4.0 | [Constellation Orion over a house at night in Tuntorp.jpg](https://commons.wikimedia.org/wiki/File:Constellation_Orion_over_a_house_at_night_in_Tuntorp.jpg) |
| `wm034.jpg` | despejado | entrenamiento | John Brighenti from Rockville, MD, United States | CC BY 2.0 | [Orion Over Chincoteague Island (45997514214).jpg](https://commons.wikimedia.org/wiki/File:Orion_Over_Chincoteague_Island_(45997514214).jpg) |
| `wm035.jpg` | despejado | prueba | Jason Amunwa | CC BY 3.0 | [Orion Over Scion (85533795).jpeg](https://commons.wikimedia.org/wiki/File:Orion_Over_Scion_(85533795).jpeg) |
| `wm036.jpg` | despejado | prueba | Zion National Park | Public domain | [Orion Over Zion (6834083754).jpg](https://commons.wikimedia.org/wiki/File:Orion_Over_Zion_(6834083754).jpg) |
| `wm037.jpg` | despejado | prueba | Dario Giannobile/IAU OAE | CC BY 4.0 | [Orion Rises Over Mount Etna (ann22042ag).jpg](https://commons.wikimedia.org/wiki/File:Orion_Rises_Over_Mount_Etna_(ann22042ag).jpg) |
| `wm039.jpg` | edificios | entrenamiento | ESO/A. Russell | CC BY 3.0 | [Orion Watching Over ALMA.jpg](https://commons.wikimedia.org/wiki/File:Orion_Watching_Over_ALMA.jpg) |
| `wm040.jpg` | edificios | entrenamiento | ESO/Y. Beletsky | CC BY 4.0 | [Orion above the VLT.png](https://commons.wikimedia.org/wiki/File:Orion_above_the_VLT.png) |
| `wm041.jpg` | otra | entrenamiento | Anthony's astro | CC BY 4.0 | [Orion lake red.jpg](https://commons.wikimedia.org/wiki/File:Orion_lake_red.jpg) |
| `wm043.jpg` | arboles | entrenamiento | Daniel Schwen | CC BY-SA 2.5 | [Orion over Arches UT.jpg](https://commons.wikimedia.org/wiki/File:Orion_over_Arches_UT.jpg) |
| `wm045.jpg` | arboles | prueba | Nico Carver (NebulaPhotos.com) | CC BY-SA 2.0 | [Orion over the First Snow of the Year - Flickr - nicocarver.jpg](https://commons.wikimedia.org/wiki/File:Orion_over_the_First_Snow_of_the_Year_-_Flickr_-_nicocarver.jpg) |
| `wm046.jpg` | arboles | entrenamiento | W.carter | CC BY 4.0 | [Orion over the forest in Tuntorp 1.jpg](https://commons.wikimedia.org/wiki/File:Orion_over_the_forest_in_Tuntorp_1.jpg) |
| `wm047.jpg` | arboles | entrenamiento | W.carter | CC BY 4.0 | [Orion over the forest in Tuntorp 2.jpg](https://commons.wikimedia.org/wiki/File:Orion_over_the_forest_in_Tuntorp_2.jpg) |
| `wm048.jpg` | arboles | entrenamiento | W.carter | CC BY 4.0 | [Orion over the forest in Tuntorp 3.jpg](https://commons.wikimedia.org/wiki/File:Orion_over_the_forest_in_Tuntorp_3.jpg) |
| `wm049.jpg` | arboles | entrenamiento | W.carter | CC BY 4.0 | [Orion over the forest in Tuntorp 4.jpg](https://commons.wikimedia.org/wiki/File:Orion_over_the_forest_in_Tuntorp_4.jpg) |
| `wm050.jpg` | despejado | entrenamiento | H. Dahle/ESO | CC BY 4.0 | [Orion raising over petroglyphs (dsc 5993-cc).jpg](https://commons.wikimedia.org/wiki/File:Orion_raising_over_petroglyphs_(dsc_5993-cc).jpg) |
| `wm054.jpg` | arboles | entrenamiento | Anthony's astro | CC0 | [Orion snow.jpg](https://commons.wikimedia.org/wiki/File:Orion_snow.jpg) |
| `wm057.jpg` | edificios | prueba | Askeuhd | CC BY-SA 4.0 | [Sirius and Orion over Odense Harbour at night.jpg](https://commons.wikimedia.org/wiki/File:Sirius_and_Orion_over_Odense_Harbour_at_night.jpg) |
| `wm058.jpg` | despejado | entrenamiento | Great Sand Dunes National Park and Preserve | Public domain | [The Constellation Orion over a Dune Ridge (52547949146).jpg](https://commons.wikimedia.org/wiki/File:The_Constellation_Orion_over_a_Dune_Ridge_(52547949146).jpg) |
| `wm061.jpg` | edificios | prueba | J. Glaspey and NOIRLab/NSF/AURA | CC BY 4.0 | [The Orion constellation as seen over the Mayall 4-meter Telescope on Kitt Peak (noao0803a).jpg](https://commons.wikimedia.org/wiki/File:The_Orion_constellation_as_seen_over_the_Mayall_4-meter_Telescope_on_Kitt_Peak_(noao0803a).jpg) |
| `wm065.jpg` | despejado | entrenamiento | Great Sand Dunes National Park and Preserve | Public domain | [Big Dipper Constellation Over Dunes (38836718054).jpg](https://commons.wikimedia.org/wiki/File:Big_Dipper_Constellation_Over_Dunes_(38836718054).jpg) |
| `wm066.jpg` | arboles | entrenamiento | Orange Floyd | CC BY-SA 3.0 | [Big Dipper Orangefloyd.jpg](https://commons.wikimedia.org/wiki/File:Big_Dipper_Orangefloyd.jpg) |
| `wm067.jpg` | nubes | prueba | Eric Kilby | CC BY-SA 2.0 | [Big Dipper Shining Through Clouds.jpg](https://commons.wikimedia.org/wiki/File:Big_Dipper_Shining_Through_Clouds.jpg) |
| `wm071.jpg` | despejado | entrenamiento | John Fowler | CC BY 2.0 | [Big Dipper over Bisti De-Na-Zin Wilderness.jpg](https://commons.wikimedia.org/wiki/File:Big_Dipper_over_Bisti_De-Na-Zin_Wilderness.jpg) |
| `wm074.jpg` | otra | entrenamiento | W.carter | CC0 | [Big Dipper over Sandvik - natural.jpg](https://commons.wikimedia.org/wiki/File:Big_Dipper_over_Sandvik_-_natural.jpg) |
| `wm075.jpg` | edificios | prueba | Ali.matinfar | CC BY-SA 4.0 | [Big dipper over the historic Bahram Carvansaray.jpg](https://commons.wikimedia.org/wiki/File:Big_dipper_over_the_historic_Bahram_Carvansaray.jpg) |
| `wm079.jpg` | arboles | entrenamiento | Stephen Rahn from Macon, GA, USA | CC0 | [Northeast Sky over Georgia (33162200435).jpg](https://commons.wikimedia.org/wiki/File:Northeast_Sky_over_Georgia_(33162200435).jpg) |
| `wm080.jpg` | otra | entrenamiento | W.carter | CC BY-SA 4.0 | [Stars in winter over Brofjorden at Sandvik 1.jpg](https://commons.wikimedia.org/wiki/File:Stars_in_winter_over_Brofjorden_at_Sandvik_1.jpg) |
| `wm081.jpg` | edificios | entrenamiento | Kevin Cho | CC BY-SA 4.0 | [The-big-dipper-over-the-old-uppsala-church-gamla-uppsala-kyrka.jpg](https://commons.wikimedia.org/wiki/File:The-big-dipper-over-the-old-uppsala-church-gamla-uppsala-kyrka.jpg) |
| `wm082.jpg` | edificios | entrenamiento | W.carter | CC BY-SA 4.0 | [The Big Dipper and some electricity pylons in Tuntorp, Brastad.jpg](https://commons.wikimedia.org/wiki/File:The_Big_Dipper_and_some_electricity_pylons_in_Tuntorp,_Brastad.jpg) |
| `wm084.jpg` | nubes | entrenamiento | W.carter | CC BY-SA 4.0 | [Thin clouds and the Big Dipper over Brastad 1.jpg](https://commons.wikimedia.org/wiki/File:Thin_clouds_and_the_Big_Dipper_over_Brastad_1.jpg) |
| `wm085.jpg` | nubes | entrenamiento | W.carter | CC BY-SA 4.0 | [Thin clouds and the Big Dipper over Brastad 2.jpg](https://commons.wikimedia.org/wiki/File:Thin_clouds_and_the_Big_Dipper_over_Brastad_2.jpg) |
| `wm086.jpg` | nubes | entrenamiento | W.carter | CC BY-SA 4.0 | [Thin clouds and the Big Dipper over Brastad 3.jpg](https://commons.wikimedia.org/wiki/File:Thin_clouds_and_the_Big_Dipper_over_Brastad_3.jpg) |
| `wm087.jpg` | nubes | entrenamiento | Raimond Spekking | CC BY-SA 4.0 | [Ursa Major over Saint-Hugues-de-Chartreuse, France-7423.jpg](https://commons.wikimedia.org/wiki/File:Ursa_Major_over_Saint-Hugues-de-Chartreuse,_France-7423.jpg) |
| `wm088.jpg` | nubes | entrenamiento | Tero Karppinen from Finland | CC BY 2.0 | [(Night Clouds , 20240404-A7202924.JPG) - Flickr - Tero Karppinen.jpg](https://commons.wikimedia.org/wiki/File:(Night_Clouds_,_20240404-A7202924.JPG)_-_Flickr_-_Tero_Karppinen.jpg) |
| `wm089.jpg` | edificios | entrenamiento | ESO | CC BY 4.0 | [AT4 under the night sky (eso-paranal-lv3).jpg](https://commons.wikimedia.org/wiki/File:AT4_under_the_night_sky_(eso-paranal-lv3).jpg) |
| `wm092.jpg` | edificios | entrenamiento | ESO/Y. Beletsky | CC BY 4.0 | [An Emu in the Sky over Paranal.jpg](https://commons.wikimedia.org/wiki/File:An_Emu_in_the_Sky_over_Paranal.jpg) |
| `wm094.jpg` | nubes | prueba | Ben Njeri | CC BY-SA 3.0 | [Camping under the stars.jpg](https://commons.wikimedia.org/wiki/File:Camping_under_the_stars.jpg) |
| `wm097.jpg` | edificios | entrenamiento | J. Rodrigues/ESO | CC BY 4.0 | [Dark clouds and a starry night sky (potw2639a).jpg](https://commons.wikimedia.org/wiki/File:Dark_clouds_and_a_starry_night_sky_(potw2639a).jpg) |
| `wm099.jpg` | nubes | entrenamiento | Makia Minich | CC BY-SA 3.0 | [Day 005 Photo365 Night (94991051).jpeg](https://commons.wikimedia.org/wiki/File:Day_005_Photo365_Night_(94991051).jpeg) |
| `wm102.jpg` | edificios | entrenamiento | ESO/Yuri Beletsky (ybialets at eso.org) | CC BY 4.0 | [Laser Towards Milky Ways Centre.jpg](https://commons.wikimedia.org/wiki/File:Laser_Towards_Milky_Ways_Centre.jpg) |
| `wm103.jpg` | edificios | prueba | Kevin M. Gill | CC BY 2.0 | [Lighting, Stars, and Houses (36962357236).jpg](https://commons.wikimedia.org/wiki/File:Lighting,_Stars,_and_Houses_(36962357236).jpg) |
| `wm104.jpg` | arboles | entrenamiento | Mmfgh | CC BY 4.0 | [Night Sky Over the Maple Trees.jpg](https://commons.wikimedia.org/wiki/File:Night_Sky_Over_the_Maple_Trees.jpg) |
| `wm105.jpg` | nubes | entrenamiento | W.carter | CC BY-SA 4.0 | [Perseids and clouds over east Tuntorp.jpg](https://commons.wikimedia.org/wiki/File:Perseids_and_clouds_over_east_Tuntorp.jpg) |
| `wm107.jpg` | nubes | entrenamiento | Oka Photo | CC BY 3.0 | [Sky And Clouds And Tree (125029693).jpeg](https://commons.wikimedia.org/wiki/File:Sky_And_Clouds_And_Tree_(125029693).jpeg) |
| `wm108.jpg` | nubes | prueba | Mitchell Lawler dalawler | CC0 | [Soccer goal construction with night sky clouds (Unsplash).jpg](https://commons.wikimedia.org/wiki/File:Soccer_goal_construction_with_night_sky_clouds_(Unsplash).jpg) |
| `wm109.jpg` | despejado | entrenamiento | Omar Zakaria | CC BY-SA 4.0 | [Song of stars, clouds and rocks.jpg](https://commons.wikimedia.org/wiki/File:Song_of_stars,_clouds_and_rocks.jpg) |
| `wm110.jpg` | arboles | prueba | John Pretorius | CC BY-SA 3.0 | [Stars And Clouds Of Horses (110203005).jpeg](https://commons.wikimedia.org/wiki/File:Stars_And_Clouds_Of_Horses_(110203005).jpeg) |
| `wm111.jpg` | otra | entrenamiento | Joshua Tree National Park | Public domain | [Stars and Clouds Over Headstone Rock (30230087163).jpg](https://commons.wikimedia.org/wiki/File:Stars_and_Clouds_Over_Headstone_Rock_(30230087163).jpg) |
| `wm112.jpg` | nubes | entrenamiento | Chad Ajamian | CC BY 3.0 | [Stars and clouds (175372013).jpg](https://commons.wikimedia.org/wiki/File:Stars_and_clouds_(175372013).jpg) |
| `wm114.jpg` | nubes | entrenamiento | Takeshi Kuboki from Amagasaki, Japan | CC BY 2.0 | [Stars visible through the clouds - Takeshi DSC 7269 (9322232183).jpg](https://commons.wikimedia.org/wiki/File:Stars_visible_through_the_clouds_-_Takeshi_DSC_7269_(9322232183).jpg) |
| `wm115.jpg` | nubes | entrenamiento | Takeshi Kuboki from Amagasaki, Japan | CC BY 2.0 | [Stars visible through the clouds - Takeshi DSC 7289 (9308898811).jpg](https://commons.wikimedia.org/wiki/File:Stars_visible_through_the_clouds_-_Takeshi_DSC_7289_(9308898811).jpg) |
| `wm116.jpg` | edificios | entrenamiento | IRAM-gre | CC BY-SA 4.0 | [The IRAM 30-meter telescope scanning the night sky.jpg](https://commons.wikimedia.org/wiki/File:The_IRAM_30-meter_telescope_scanning_the_night_sky.jpg) |
| `wm117.jpg` | nubes | prueba | Paul VanDerWerf from Brunswick, Maine, USA | CC BY 2.0 | [The Stars At Night Are Big And Bright (35868666531).jpg](https://commons.wikimedia.org/wiki/File:The_Stars_At_Night_Are_Big_And_Bright_(35868666531).jpg) |
| `wm118.jpg` | edificios | entrenamiento | ESO/Y. Beletsky | CC BY 4.0 | [Zodiacal Glow Lightens Paranal Sky.jpg](https://commons.wikimedia.org/wiki/File:Zodiacal_Glow_Lightens_Paranal_Sky.jpg) |
| `wm121.jpg` | edificios | prueba | Hino555 | CC BY-SA 4.0 | [Chapel of the Holy Cross under the starry sky.jpg](https://commons.wikimedia.org/wiki/File:Chapel_of_the_Holy_Cross_under_the_starry_sky.jpg) |
| `wm125.jpg` | techo | prueba | InDancingLight | CC BY-SA 4.0 | [Fruita Schoolhouse with night sky.jpg](https://commons.wikimedia.org/wiki/File:Fruita_Schoolhouse_with_night_sky.jpg) |
| `wm145.jpg` | edificios | entrenamiento | ESO/J. Girard | CC BY 3.0 | [Laser Guide Star Sweeps Across a Starry Sky.jpg](https://commons.wikimedia.org/wiki/File:Laser_Guide_Star_Sweeps_Across_a_Starry_Sky.jpg) |
| `wm147.jpg` | techo | entrenamiento | Kulish Kateryna | CC BY 4.0 | [Night sky in Carpathians.jpg](https://commons.wikimedia.org/wiki/File:Night_sky_in_Carpathians.jpg) |
| `wm148.jpg` | despejado | entrenamiento | John Fowler from Placitas, NM, USA | CC BY 2.0 | [Red Mountain at Night - Flickr - snowpeak.jpg](https://commons.wikimedia.org/wiki/File:Red_Mountain_at_Night_-_Flickr_-_snowpeak.jpg) |
| `wm150.jpg` | edificios | entrenamiento | Oliver Griebl | CC BY 3.0 | [Tower And The Starry Sky (195432691).jpeg](https://commons.wikimedia.org/wiki/File:Tower_And_The_Starry_Sky_(195432691).jpeg) |
| `wm151.jpg` | edificios | entrenamiento | Helmuts Rudzītis from Rīga, Latvia | CC BY-SA 2.0 | [Tujas nakts zvaigznes augusts (10) (20853163776).jpg](https://commons.wikimedia.org/wiki/File:Tujas_nakts_zvaigznes_augusts_(10)_(20853163776).jpg) |
| `wm154.jpg` | despejado | entrenamiento | Helmuts Rudzītis from Rīga, Latvia | CC BY-SA 2.0 | [Tujas nakts zvaigznes augusts (16) (20258407593).jpg](https://commons.wikimedia.org/wiki/File:Tujas_nakts_zvaigznes_augusts_(16)_(20258407593).jpg) |
| `wm157.jpg` | edificios | entrenamiento | diluted88 | CC BY-SA 3.0 | [Пад зорным небам -) ... Under starry sky -) - panoramio.jpg](https://commons.wikimedia.org/wiki/File:%D0%9F%D0%B0%D0%B4_%D0%B7%D0%BE%D1%80%D0%BD%D1%8B%D0%BC_%D0%BD%D0%B5%D0%B1%D0%B0%D0%BC_-)_..._Under_starry_sky_-)_-_panoramio.jpg) |
| `wm159.jpg` | despejado | entrenamiento | Rami Ammoun | CC BY 3.0 | [Hello Milky Way (220754185).jpeg](https://commons.wikimedia.org/wiki/File:Hello_Milky_Way_(220754185).jpeg) |
| `wm160.jpg` | arboles | entrenamiento | Benjamin Inouye | CC BY 4.0 | [Joshua Tree Milky Way.jpg](https://commons.wikimedia.org/wiki/File:Joshua_Tree_Milky_Way.jpg) |
| `wm161.jpg` | arboles | entrenamiento | Chalizham | CC BY-SA 4.0 | [Majestic Milky Way.jpg](https://commons.wikimedia.org/wiki/File:Majestic_Milky_Way.jpg) |
| `wm162.jpg` | arboles | entrenamiento | Joshua Tree National Park | Public domain | [Milky Way, Jupiter, and night sky over Queen Valley (50836084491).jpg](https://commons.wikimedia.org/wiki/File:Milky_Way,_Jupiter,_and_night_sky_over_Queen_Valley_(50836084491).jpg) |
| `wm164.jpg` | arboles | prueba | Wilson Alexander Nicklaus | CC BY-SA 4.0 | [Milky Way Forest Horizon.jpg](https://commons.wikimedia.org/wiki/File:Milky_Way_Forest_Horizon.jpg) |
| `wm167.jpg` | despejado | entrenamiento | Rami Ammoun | CC BY 3.0 | [Milky Way Joshua Tree (220895735).jpeg](https://commons.wikimedia.org/wiki/File:Milky_Way_Joshua_Tree_(220895735).jpeg) |
| `wm168.jpg` | arboles | prueba | Arjola Dema | CC BY 4.0 | [Milky Way Prevalla.jpg](https://commons.wikimedia.org/wiki/File:Milky_Way_Prevalla.jpg) |
| `wm169.jpg` | arboles | entrenamiento | Gayinspandex1 | CC BY-SA 4.0 | [Milky Way and Joshua Trees Mojave National Preserve in California.jpg](https://commons.wikimedia.org/wiki/File:Milky_Way_and_Joshua_Trees_Mojave_National_Preserve_in_California.jpg) |
| `wm170.jpg` | arboles | entrenamiento | ImagePerson | CC BY 4.0 | [Milky Way from Grand Canyon Lodge North Rim 9959.jpg](https://commons.wikimedia.org/wiki/File:Milky_Way_from_Grand_Canyon_Lodge_North_Rim_9959.jpg) |
| `wm171.jpg` | arboles | prueba | Amirreza Kamkar/IAU OAE | CC BY 4.0 | [Milky Way over Avenue of Baobabs (ann22042n).jpg](https://commons.wikimedia.org/wiki/File:Milky_Way_over_Avenue_of_Baobabs_(ann22042n).jpg) |
| `wm173.jpg` | arboles | entrenamiento | Sebas FL | CC BY-SA 4.0 | [Milky Way over Dry Tree.jpg](https://commons.wikimedia.org/wiki/File:Milky_Way_over_Dry_Tree.jpg) |
| `wm175.jpg` | arboles | entrenamiento | Paul Harrison | CC BY-SA 4.0 | [Milky Way over North Rim, Grand Canyon.jpg](https://commons.wikimedia.org/wiki/File:Milky_Way_over_North_Rim,_Grand_Canyon.jpg) |
| `wm177.jpg` | arboles | entrenamiento | John Brighenti from Rockville, MD, United States | CC BY 2.0 | [Milky Way over Western Pennsylvania Trees (44451751612).jpg](https://commons.wikimedia.org/wiki/File:Milky_Way_over_Western_Pennsylvania_Trees_(44451751612).jpg) |
| `wm178.jpg` | arboles | prueba | CazzJj | CC BY 4.0 | [Milky Way over melaleuca tree (54606104222).jpg](https://commons.wikimedia.org/wiki/File:Milky_Way_over_melaleuca_tree_(54606104222).jpg) |
| `wm181.jpg` | arboles | entrenamiento | Joshua Tree National Park | Public domain | [Milky Way through a Joshua Tree (36773577222).jpg](https://commons.wikimedia.org/wiki/File:Milky_Way_through_a_Joshua_Tree_(36773577222).jpg) |
| `wm182.jpg` | arboles | entrenamiento | jason jenkins from stockton, california | CC BY-SA 2.0 | [Milky way above tree.jpg](https://commons.wikimedia.org/wiki/File:Milky_way_above_tree.jpg) |
| `wm183.jpg` | arboles | entrenamiento | Simon Weise | CC BY-SA 4.0 | [Milky way tree.jpg](https://commons.wikimedia.org/wiki/File:Milky_way_tree.jpg) |
| `wm184.jpg` | arboles | entrenamiento | W.carter | CC0 | [Stars and Milky Way at Holma Marina 1.jpg](https://commons.wikimedia.org/wiki/File:Stars_and_Milky_Way_at_Holma_Marina_1.jpg) |
| `wm189.jpg` | arboles | entrenamiento | Joshua Tree National Park | Public domain | [Teddy Bear Cholla and the Milky Way (53433933301).jpg](https://commons.wikimedia.org/wiki/File:Teddy_Bear_Cholla_and_the_Milky_Way_(53433933301).jpg) |
| `wm193.jpg` | arboles | entrenamiento | Joshua Tree National Park | Public domain | [The Milky Way over the Oasis of Mara (29954101654).jpg](https://commons.wikimedia.org/wiki/File:The_Milky_Way_over_the_Oasis_of_Mara_(29954101654).jpg) |
| `wm194.jpg` | arboles | prueba | arbitragery | CC BY-SA 2.0 | [The Milky Way rises over pine trees (29213310230).jpg](https://commons.wikimedia.org/wiki/File:The_Milky_Way_rises_over_pine_trees_(29213310230).jpg) |
