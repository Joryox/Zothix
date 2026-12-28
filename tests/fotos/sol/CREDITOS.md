# Fotos para reconocer el Sol

Son fotos de Wikimedia Commons con licencia libre, casi todas de día, del amanecer o del atardecer. Hay dos listas, y ninguna foto ni ningún autor está en las dos:

| Lista | Fotos | Para qué |
|---|---|---|
| `aprendizaje.json` | 1 138: 351 con el Sol y 787 sin él | Con ellas aprendieron las tres redes neuronales. Pesan 276 MB y no están aquí; la lista dice de dónde se bajó cada una |
| `examen.json` | 40: 20 con el Sol y 20 sin él | Solo califican. Son las imágenes de esta carpeta |

Las que no tienen el Sol también hacen falta: enseñan lo que se le parece y no es él, como una nube blanca, el horizonte al atardecer, un foco o la Luna.

## Cómo se eligieron

1. De 129 categorías de Commons («Sunsets of Mexico», «Sunrises», «Cumulus clouds», «Blue hour», «Moonrises»…) se tomaron fotos, casi siempre 50 de cada una o menos, y quedaron las que, según sus datos, se hicieron entre las 5 de la mañana y las 9 de la noche.
2. Se pusieron en un orden al azar, con una sola por autor, y se bajaron 1 280 en tres partes. La tercera es solo para aprender: se agregó después del primer examen, porque con más fotos las redes fallan menos.
3. Se miraron una por una y se marcó a ojo el centro y el radio del Sol. En la tercera parte, el programa propuso cada marca y se revisó o se corrigió a ojo. No se usaron las que lo tienen escondido detrás de una nube o de un árbol, las que no se tomaron desde el suelo ni las de un autor repetido con otro nombre.
4. Las del examen son las primeras de la segunda parte, en el orden en que salieron: 20 con el Sol y 20 sin él (en 7 sale la Luna). Se escogieron y se marcaron **antes de correr el programa** con ellas.
5. También se agregaron 109 fotos de noche a la lista de aprendizaje: focos encendidos y la Luna. Son de las que se bajaron para la Luna y no se escogieron (`tests/fotos/luna/CREDITOS.md`). Dicen `noche`, igual que 3 de la tercera parte. Hicieron falta porque, al probar con fotos de noche que no son de ningún examen, el programa tomó algunos focos por el Sol.

En `aprendizaje.json` la marca del Sol va en partes del ancho y del alto de la foto; en `examen.json`, en píxeles.

## Hubo dos exámenes

- **El primero salió mal.** El programa buscaba el Sol con reglas escritas a mano, corregidas con pocas fotos. En 20 fotos nuevas con el Sol solo lo encontró en 3, aunque nunca lo inventó en las 20 sin él. Los resultados están en `primer_examen.json`.
- **Se cambió la forma de hacerlo**, en lugar de corregir las reglas mirando esas fotos: ahora deciden tres redes neuronales que aprendieron con cientos de fotos. Las 40 del primer examen pasaron a la lista de aprendizaje (dicen `primer_examen`), porque ya no eran nuevas.
- **El segundo examen** se hizo con 40 fotos que el programa nunca había visto, y una sola vez: encontró el Sol en 18 de 20 y no lo inventó en ninguna de las 20 sin él. El detalle está en `docs/generado/reconocimiento.json`.

Las imágenes del examen están reducidas a 1 024 píxeles de lado largo, igual que lo hace el sistema, y sin datos EXIF: el programa no sabe la fecha ni el lugar. El único dato que se conservó es `exposicion`, cuánta luz había según la cámara, porque una foto recién tomada con el celular lo trae (36 de las 40 lo tenían). `python manage.py evaluar` las mide con ese dato y sin él.

## Créditos de las fotos del examen

Los de las otras 1 138 están en `aprendizaje.json`: título, autor, licencia y dirección de cada una.

| Archivo | Autor | Licencia | Página en Commons |
|---|---|---|---|
| `sol01.jpg` | May Hachem93 | CC BY-SA 3.0 | [Sundawn In India](https://commons.wikimedia.org/wiki/File:Sundawn_In_India.JPG) |
| `sol02.jpg` | Axel Bührmann | CC BY 4.0 | [Cape Agulhas sunrise](https://commons.wikimedia.org/wiki/File:Cape_Agulhas_sunrise.jpg) |
| `sol03.jpg` | John D. from Pasadena, USA | CC BY 2.0 | [Sunset - Oceanside, CA (52677139485)](https://commons.wikimedia.org/wiki/File:Sunset_-_Oceanside,_CA_%2852677139485%29.jpg) |
| `sol04.jpg` | Sneha G Gupta | CC BY-SA 4.0 | [Silhouette of Luxmivilas Palace at the sunrise](https://commons.wikimedia.org/wiki/File:Silhouette_of_Luxmivilas_Palace_at_the_sunrise.jpg) |
| `sol05.jpg` | Eric Kilby | CC BY-SA 2.0 | [Salt Lake Sunset](https://commons.wikimedia.org/wiki/File:Salt_Lake_Sunset.jpg) |
| `sol06.jpg` | MICROLARM | CC BY-SA 3.0 | [SERRA DE CAXAMBU By., VMR - panoramio](https://commons.wikimedia.org/wiki/File:SERRA_DE_CAXAMBU_By.,_VMR_-_panoramio.jpg) |
| `sol07.jpg` | U.S. Naval Forces Central Command/U.S. Fifth Fleet | CC BY 2.0 | [USS Makin Island (LHD 8) 141030-M-HU038-032 (15504099237)](https://commons.wikimedia.org/wiki/File:USS_Makin_Island_%28LHD_8%29_141030-M-HU038-032_%2815504099237%29.jpg) |
| `sol08.jpg` | Winniepix | CC BY 2.0 | [DSC 0558 (8352977927)](https://commons.wikimedia.org/wiki/File:DSC_0558_%288352977927%29.jpg) |
| `sol09.jpg` | Jchs | CC BY-SA 3.0 | [Coveñas (232781711)](https://commons.wikimedia.org/wiki/File:Cove%C3%B1as_%28232781711%29.jpeg) |
| `sol10.jpg` | Palsciuk | CC BY-SA 4.0 | [State Flag Square in Minsk](https://commons.wikimedia.org/wiki/File:State_Flag_Square_in_Minsk.jpg) |
| `sol11.jpg` | Glenn Beltz | CC BY 2.0 | [Platform Holly, Isla Vista, California at sunset](https://commons.wikimedia.org/wiki/File:Platform_Holly,_Isla_Vista,_California_at_sunset.jpg) |
| `sol12.jpg` | Jcninoo | CC BY 4.0 | [Sunset over Guimaras Strait from Punta Taytay, Bacolod City 2019-04-19](https://commons.wikimedia.org/wiki/File:Sunset_over_Guimaras_Strait_from_Punta_Taytay,_Bacolod_City_2019-04-19.jpg) |
| `sol13.jpg` | Avya.clicks | CC BY-SA 4.0 | [Rising winter Sun](https://commons.wikimedia.org/wiki/File:Rising_winter_Sun.jpg) |
| `sol14.jpg` | Chandu Saragadam | CC BY-SA 4.0 | [Vanjangi paderu](https://commons.wikimedia.org/wiki/File:Vanjangi_paderu.jpg) |
| `sol15.jpg` | MOs810 | CC BY 4.0 | [Twilight Cvilín](https://commons.wikimedia.org/wiki/File:Twilight_Cvil%C3%ADn.jpg) |
| `sol16.jpg` | holachetumal | CC BY 3.0 | [Atardecer en el Boulevard Bahía, Chetumal, Q. Roo - panoramio](https://commons.wikimedia.org/wiki/File:Atardecer_en_el_Boulevard_Bah%C3%ADa,_Chetumal,_Q._Roo_-_panoramio.jpg) |
| `sol17.jpg` | iezalel williams | CC0 | [Isle of Pines in New Caledonia1](https://commons.wikimedia.org/wiki/File:Isle_of_Pines_in_New_Caledonia1.jpg) |
| `sol18.jpg` | Sflexas | CC BY-SA 4.0 | [Tecpetrol VacaMuerta](https://commons.wikimedia.org/wiki/File:Tecpetrol_VacaMuerta.jpg) |
| `sol19.jpg` | S. Kleinmichel | CC BY 4.0 | [Verkhnyaya Pyshma at sunrise](https://commons.wikimedia.org/wiki/File:Verkhnyaya_Pyshma_at_sunrise.jpg) |
| `sol20.jpg` | MelisAbralcı | CC BY-SA 4.0 | [KÖPRÜDE GÜN BATIMI](https://commons.wikimedia.org/wiki/File:K%C3%96PR%C3%9CDE_G%C3%9CN_BATIMI.jpg) |
| `otra01.jpg` | Gabriel Perazzo from Sao Paulo, Brazil | CC BY 2.0 | [Lisboa - Bairro Alto (5420830711)](https://commons.wikimedia.org/wiki/File:Lisboa_-_Bairro_Alto_%285420830711%29.jpg) |
| `otra02.jpg` | My father | CC0 | [Chersonesos, Sevastopol - 2025-9 11](https://commons.wikimedia.org/wiki/File:Chersonesos,_Sevastopol_-_2025-9_11.jpg) |
| `otra03.jpg` | METOKARA | CC BY-SA 3.0 | [Скопје, Р. Македонија , Skopje, R. of Macedonia 01.04.2013 - panoramio (33)](https://commons.wikimedia.org/wiki/File:%D0%A1%D0%BA%D0%BE%D0%BF%D1%98%D0%B5,_%D0%A0._%D0%9C%D0%B0%D0%BA%D0%B5%D0%B4%D0%BE%D0%BD%D0%B8%D1%98%D0%B0_,_Skopje,_R._of_Macedonia_01.04.2013_-_panoramio_%2833%29.jpg) |
| `otra04.jpg` | Karlheinz Klingbeil | CC BY 4.0 | [Marstrand sunset](https://commons.wikimedia.org/wiki/File:Marstrand_sunset.jpg) |
| `otra05.jpg` | Randall L. Ortega | CC BY-SA 4.0 | [Birdwatching in Costa Rica Banner](https://commons.wikimedia.org/wiki/File:Birdwatching_in_Costa_Rica_Banner.jpg) |
| `otra06.jpg` | Thomas Fuhrmann | CC BY-SA 4.0 | [Ethiopia - Lake Assale](https://commons.wikimedia.org/wiki/File:Ethiopia_-_Lake_Assale.jpg) |
| `otra07.jpg` | Suiem | CC BY-SA 4.0 | [ON A BEAUTIFUL SUNSET](https://commons.wikimedia.org/wiki/File:ON_A_BEAUTIFUL_SUNSET.jpg) |
| `otra08.jpg` | Teddybear41422 | CC BY-SA 4.0 | [The endless beauty of clouds](https://commons.wikimedia.org/wiki/File:The_endless_beauty_of_clouds.jpg) |
| `otra09.jpg` | Canaturephoto | CC BY-SA 4.0 | [Impressionen aus dem Schellbruch 33](https://commons.wikimedia.org/wiki/File:Impressionen_aus_dem_Schellbruch_33.jpg) |
| `otra10.jpg` | IlyshaBuss | CC BY-SA 4.0 | [Farmers Market Plaza at Sunset](https://commons.wikimedia.org/wiki/File:Farmers_Market_Plaza_at_Sunset.jpg) |
| `otra11.jpg` | Arlington National Cemetery | Public domain | [32nd Wreaths Across America Day at Arlington National Cemetery on December 16, 2023 - 2](https://commons.wikimedia.org/wiki/File:32nd_Wreaths_Across_America_Day_at_Arlington_National_Cemetery_on_December_16,_2023_-_2.jpg) |
| `otra12.jpg` | Octagon | CC BY 3.0 | [Sentinel at Hout Bay South Africa](https://commons.wikimedia.org/wiki/File:Sentinel_at_Hout_Bay_South_Africa.jpeg) |
| `otra13.jpg` | Luis Miguel Bugallo Sánchez | CC BY-SA 4.0 | [2026 Barcos pesqueiros solapándose no porto de Portosín. Goiáns. O Porto do Son. Galiza](https://commons.wikimedia.org/wiki/File:2026_Barcos_pesqueiros_solap%C3%A1ndose_no_porto_de_Portos%C3%ADn._Goi%C3%A1ns._O_Porto_do_Son._Galiza.jpg) |
| `otra14.jpg` | mbtrama | CC BY 2.0 | [Chilly Fall race morning the sun is about to rise (54161419412)](https://commons.wikimedia.org/wiki/File:Chilly_Fall_race_morning_the_sun_is_about_to_rise_%2854161419412%29.jpg) |
| `otra15.jpg` | HLI-Photography | CC0 | [Moonlight serenade (53283296000)](https://commons.wikimedia.org/wiki/File:Moonlight_serenade_%2853283296000%29.jpg) |
| `otra16.jpg` | Hasparmar | CC BY-SA 4.0 | [Full Moon Night Sight](https://commons.wikimedia.org/wiki/File:Full_Moon_Night_Sight.jpg) |
| `otra17.jpg` | diego_cue | CC BY-SA 3.0 | [Moonrise in Soria - Spain - panoramio](https://commons.wikimedia.org/wiki/File:Moonrise_in_Soria_-_Spain_-_panoramio.jpg) |
| `otra18.jpg` | Great Sand Dunes National Park and Preserve | Public domain | [Full Moon Rising over Blanca Peak (Sisnaajini) (47824866692)](https://commons.wikimedia.org/wiki/File:Full_Moon_Rising_over_Blanca_Peak_%28Sisnaajini%29_%2847824866692%29.jpg) |
| `otra19.jpg` | Prashanth Vj | CC BY-SA 4.0 | [Wolf Moon](https://commons.wikimedia.org/wiki/File:Wolf_Moon.jpg) |
| `otra20.jpg` | AnRo0002 | CC0 | [20260522Mond1](https://commons.wikimedia.org/wiki/File:20260522Mond1.jpg) |
