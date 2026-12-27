# Fotos de la Luna y de focos

60 fotos de noche de Wikimedia Commons con licencia libre: 30 con la Luna, y 30 con focos encendidos y sin Luna. Sirven para saber dos cosas: si el sistema encuentra la Luna y si confunde un foco con ella.

## Cómo se eligieron

1. De 50 categorías de Commons («Full moon», «Moonrises», «Crescent Moon», «Street lights in Mexico», «Night in Mexico City»…) se tomaron 1 789 fotos, a lo más 50 de cada una.
2. Quedaron las que, según sus datos, se tomaron entre las 7 de la noche y las 6 de la mañana. Se pusieron en un orden al azar, con una sola por autor, y se bajaron 202.
3. Mirando esas 202 se escogieron las 60, **antes de correr el programa**:
   - **Con la Luna:** se ve completa, mide a lo más un tercio del lado largo y el cielo ya está oscuro. No se aceptaron fotos impresas y luego escaneadas.
   - **Con focos:** hay al menos un foco encendido junto al cielo o delante de él, y no sale la Luna.
4. En las 30 de la Luna se marcó a ojo su centro y su radio, también antes de correr el programa. Están en `luna.json`.

Tres de las fotos de la Luna salieron de las categorías de focos.

## Para qué se usa cada grupo

Un sorteo las repartió así:

| Grupo | Archivos | Para qué |
|---|---|---|
| Ajuste (20) | `luna01` a `luna10` y `foco01` a `foco10` | Con ellas se corrigió el programa. También se usaron las 142 que no se escogieron, que no están aquí |
| Examen (40) | `luna11` a `luna30` y `foco11` a `foco30` | Solo califican. Con ellas no se corrigió nada |

Las 60 son de autores distintos y ninguna se usó para entrenar los modelos.

Las imágenes están reducidas a 1 024 píxeles de lado largo, igual que lo hace el sistema, y sin datos EXIF: el programa no sabe la fecha ni el lugar. `python manage.py evaluar` las mide y escribe el resultado en `docs/generado/reconocimiento.json`.

## Créditos

| Archivo | Autor | Licencia | Página en Commons |
|---|---|---|---|
| `luna01.jpg` | A-Reck | CC BY-SA 3.0 | [Evening Moon - panoramio](https://commons.wikimedia.org/wiki/File:Evening_Moon_-_panoramio.jpg) |
| `luna02.jpg` | Shehal Joseph from Maharagama, Sri Lanka | CC BY 2.0 | [Binara Poya 2007 - 2 (1444436368)](https://commons.wikimedia.org/wiki/File:Binara_Poya_2007_-_2_%281444436368%29.jpg) |
| `luna03.jpg` | ernan Miranda | CC BY-SA 2.0 | [Aarhus Domkirke, nat](https://commons.wikimedia.org/wiki/File:Aarhus_Domkirke,_nat.jpg) |
| `luna04.jpg` | Jimmy Baikovicius from Montevideo, Uruguay | CC BY-SA 2.0 | [Decade’s first supermoon Super Snow Moon 200208-5492-jikatu (49509811167)](https://commons.wikimedia.org/wiki/File:Decade%E2%80%99s_first_supermoon_Super_Snow_Moon_200208-5492-jikatu_%2849509811167%29.jpg) |
| `luna05.jpg` | Adilson concerva | CC BY-SA 4.0 | [A NOITE NO ARAGUAIA](https://commons.wikimedia.org/wiki/File:A_NOITE_NO_ARAGUAIA.JPG) |
| `luna06.jpg` | Alexandre Wesp Castro | CC BY-SA 4.0 | [Pescando numa noite de lua](https://commons.wikimedia.org/wiki/File:Pescando_numa_noite_de_lua.jpg) |
| `luna07.jpg` | LudwigSebastianMicheler | CC BY-SA 4.0 | [Full moon behind clouds seen from a bus stop in Germany (Marburg, Gladenbacher Weg) 2016-11-14](https://commons.wikimedia.org/wiki/File:Full_moon_behind_clouds_seen_from_a_bus_stop_in_Germany_%28Marburg,_Gladenbacher_Weg%29_2016-11-14.jpg) |
| `luna08.jpg` | Rémih | CC BY-SA 4.0 | [De Panne moonlight](https://commons.wikimedia.org/wiki/File:De_Panne_moonlight.jpg) |
| `luna09.jpg` | HuKi001 | CC BY-SA 4.0 | [2016 11 14 Supermoon of November 2016 2304](https://commons.wikimedia.org/wiki/File:2016_11_14_Supermoon_of_November_2016_2304.jpg) |
| `luna10.jpg` | sagesolar | CC BY 2.0 | [Cloudy Moon at Night](https://commons.wikimedia.org/wiki/File:Cloudy_Moon_at_Night.jpg) |
| `luna11.jpg` | CulmSee-Axel-acad.2161 | CC BY-SA 4.0 | [Full Moon 2012-09-30 Germany](https://commons.wikimedia.org/wiki/File:Full_Moon_2012-09-30_Germany.jpg) |
| `luna12.jpg` | IndianSplendid | CC BY-SA 4.0 | [Full moon view](https://commons.wikimedia.org/wiki/File:Full_moon_view.jpg) |
| `luna13.jpg` | Robertson S. de Oliveira from Curitiba, Brazil | CC BY-SA 2.0 | [Super Lua (7002119344)](https://commons.wikimedia.org/wiki/File:Super_Lua_%287002119344%29.jpg) |
| `luna14.jpg` | Alan Jamieson | CC BY-SA 3.0 | [Foresterhill, Cornhill and Stockethill - panoramio](https://commons.wikimedia.org/wiki/File:Foresterhill,_Cornhill_and_Stockethill_-_panoramio.jpg) |
| `luna15.jpg` | Sungmin Yun | CC BY-SA 2.0 | [6월 23일 슈퍼 (9117713418)](https://commons.wikimedia.org/wiki/File:6%EC%9B%94_23%EC%9D%BC_%EC%8A%88%ED%8D%BC_%289117713418%29.jpg) |
| `luna16.jpg` | Shagil Kannur | CC BY 3.0 | [Blue Moon of January 2018 2](https://commons.wikimedia.org/wiki/File:Blue_Moon_of_January_2018_2.jpg) |
| `luna17.jpg` | Peter Alfred Hess from United States | CC BY 2.0 | [Full Moon on a Cloudy New Year's Night (24885912647)](https://commons.wikimedia.org/wiki/File:Full_Moon_on_a_Cloudy_New_Year%27s_Night_%2824885912647%29.jpg) |
| `luna18.jpg` | The Eloquent Peasant | CC BY 4.0 | [Blue moon from San Sebastian, Puerto Rico 02](https://commons.wikimedia.org/wiki/File:Blue_moon_from_San_Sebastian,_Puerto_Rico_02.jpg) |
| `luna19.jpg` | Santiago Lap | CC BY-SA 3.0 | [Electrica Mahonesa Port Mahon Minorca night - panoramio](https://commons.wikimedia.org/wiki/File:Electrica_Mahonesa_Port_Mahon_Minorca_night_-_panoramio.jpg) |
| `luna20.jpg` | Maximilian Ott | Public domain | ["Supermond" (30683255830)](https://commons.wikimedia.org/wiki/File:%22Supermond%22_%2830683255830%29.jpg) |
| `luna21.jpg` | nom06231 | Public domain | [DSC 9130 20161115 18933 (25388768929)](https://commons.wikimedia.org/wiki/File:DSC_9130_20161115_18933_%2825388768929%29.jpg) |
| `luna22.jpg` | LordToran | Public domain | [Bochum-ggp-mond-18](https://commons.wikimedia.org/wiki/File:Bochum-ggp-mond-18.jpg) |
| `luna23.jpg` | Han Zheng | CC BY-SA 2.0 | [Aurora night in Edmonds, WA (53717639863)](https://commons.wikimedia.org/wiki/File:Aurora_night_in_Edmonds,_WA_%2853717639863%29.jpg) |
| `luna24.jpg` | Juanedc from Zaragoza, España | CC BY 2.0 | [Luna llena (8147503440)](https://commons.wikimedia.org/wiki/File:Luna_llena_%288147503440%29.jpg) |
| `luna25.jpg` | MarcoMileu | CC BY-SA 3.0 | [Baia do Seixal - panoramio (1)](https://commons.wikimedia.org/wiki/File:Baia_do_Seixal_-_panoramio_%281%29.jpg) |
| `luna26.jpg` | Doni Fernandes from Brasil | CC BY 2.0 | [Mon (31025332275)](https://commons.wikimedia.org/wiki/File:Mon_%2831025332275%29.jpg) |
| `luna27.jpg` | jetsun | CC BY-SA 3.0 | [- panoramio (3537)](https://commons.wikimedia.org/wiki/File:-_panoramio_%283537%29.jpg) |
| `luna28.jpg` | Ladislaus Hoffner | CC BY-SA 4.0 | [2012 Funchal](https://commons.wikimedia.org/wiki/File:2012_Funchal.jpg) |
| `luna29.jpg` | Petteri Sulonen, Flickr | CC BY 2.0 | [Aarhus docklands by night2](https://commons.wikimedia.org/wiki/File:Aarhus_docklands_by_night2.jpg) |
| `luna30.jpg` | ליזי שאנן | CC BY 2.5 | [152287 full moon night - kfar blum PikiWiki Israel](https://commons.wikimedia.org/wiki/File:152287_full_moon_night_-_kfar_blum_PikiWiki_Israel.jpg) |
| `foco01.jpg` | https://www.flickr.com/photos/blok70/ | CC BY 2.0 | [Azul Histórico Terraza](https://commons.wikimedia.org/wiki/File:Azul_Hist%C3%B3rico_Terraza.jpg) |
| `foco02.jpg` | Wutsje | CC BY-SA 4.0 | [20141113 Kantorencomplex Kempkensberg Groningen NL](https://commons.wikimedia.org/wiki/File:20141113_Kantorencomplex_Kempkensberg_Groningen_NL.jpg) |
| `foco03.jpg` | Cahiro | CC BY-SA 4.0 | [Catedral noche Viernes Santo 2008](https://commons.wikimedia.org/wiki/File:Catedral_noche_Viernes_Santo_2008.jpg) |
| `foco04.jpg` | Funke | CC BY-SA 4.0 | [23 Roißgasse abends](https://commons.wikimedia.org/wiki/File:23_Roi%C3%9Fgasse_abends.jpg) |
| `foco05.jpg` | Vmzp85 | CC BY-SA 4.0 | [MMPS1](https://commons.wikimedia.org/wiki/File:MMPS1.jpg) |
| `foco06.jpg` | Travellers travel photobook from Melbourne, Australia, Australia | CC BY 2.0 | [Adelaide (25092993957)](https://commons.wikimedia.org/wiki/File:Adelaide_%2825092993957%29.jpg) |
| `foco07.jpg` | Dmitry G | CC BY-SA 3.0 | [Working LED 021](https://commons.wikimedia.org/wiki/File:Working_LED_021.JPG) |
| `foco08.jpg` | Isaacvp | CC BY-SA 4.0 | [5 de mayo street at night in Mexico City](https://commons.wikimedia.org/wiki/File:5_de_mayo_street_at_night_in_Mexico_City.jpg) |
| `foco09.jpg` | Rasielom Ameisenhaufen | CC BY-SA 3.0 | [500px photo (151306179)](https://commons.wikimedia.org/wiki/File:500px_photo_%28151306179%29.jpeg) |
| `foco10.jpg` | Famartin | CC BY-SA 4.0 | [2020-01-15 01 33 30 Fog at night at the Franklin Farm Village Shopping Center in the Franklin Farm section of Oak Hill, Fairfax County, Virginia](https://commons.wikimedia.org/wiki/File:2020-01-15_01_33_30_Fog_at_night_at_the_Franklin_Farm_Village_Shopping_Center_in_the_Franklin_Farm_section_of_Oak_Hill,_Fairfax_County,_Virginia.jpg) |
| `foco11.jpg` | Pato Garza | CC BY 2.0 | [Steel mill Fundidora Park](https://commons.wikimedia.org/wiki/File:Steel_mill_Fundidora_Park.jpg) |
| `foco12.jpg` | kdgabbo | CC BY-SA 3.0 | [Palacio de Gobierno - panoramio - kdgabbo (1)](https://commons.wikimedia.org/wiki/File:Palacio_de_Gobierno_-_panoramio_-_kdgabbo_%281%29.jpg) |
| `foco13.jpg` | Miko101 | CC BY-SA 4.0 | [Poznań ulica Jana Henryka Dąbrowskiego przy stacji BP - nowe latarnie (2022)](https://commons.wikimedia.org/wiki/File:Pozna%C5%84_ulica_Jana_Henryka_D%C4%85browskiego_przy_stacji_BP_-_nowe_latarnie_%282022%29.jpg) |
| `foco14.jpg` | Ricardo Ricote Rodrí… | CC BY 3.0 | [Apocalipsis - panoramio](https://commons.wikimedia.org/wiki/File:Apocalipsis_-_panoramio.jpg) |
| `foco15.jpg` | Wilfredo Rodríguez (Wilfredor) | CC BY-SA 4.0 | [Avenida Paulista 33](https://commons.wikimedia.org/wiki/File:Avenida_Paulista_33.jpg) |
| `foco16.jpg` | Rodrigo SanSs | CC BY-SA 3.0 | [Catedral, México - panoramio](https://commons.wikimedia.org/wiki/File:Catedral,_M%C3%A9xico_-_panoramio.jpg) |
| `foco17.jpg` | Juan Carlos Fonseca Mata | CC BY-SA 4.0 | [Av. Francisco I. Madero y Calle Isabel la Católica, Ciudad de México - Noche](https://commons.wikimedia.org/wiki/File:Av._Francisco_I._Madero_y_Calle_Isabel_la_Cat%C3%B3lica,_Ciudad_de_M%C3%A9xico_-_Noche.jpg) |
| `foco18.jpg` | annita83 | CC BY-SA 3.0 | [Aachen, Germany - panoramio - annita83](https://commons.wikimedia.org/wiki/File:Aachen,_Germany_-_panoramio_-_annita83.jpg) |
| `foco19.jpg` | Jimmy Gómez N | CC BY-SA 3.0 | [Bogotá centro - panoramio (1)](https://commons.wikimedia.org/wiki/File:Bogot%C3%A1_centro_-_panoramio_%281%29.jpg) |
| `foco20.jpg` | BiGabry | CC BY-SA 4.0 | [Corso Roma](https://commons.wikimedia.org/wiki/File:Corso_Roma.jpg) |
| `foco21.jpg` | Andrés Nieto Porras from Palma de Mallorca, España | CC BY-SA 2.0 | [Insomnio (4857543227)](https://commons.wikimedia.org/wiki/File:Insomnio_%284857543227%29.jpg) |
| `foco22.jpg` | Vivicald | CC BY-SA 3.0 | [Ortona Porto](https://commons.wikimedia.org/wiki/File:Ortona_Porto.jpg) |
| `foco23.jpg` | Delusion23 | CC BY-SA 4.0 | [Abbey Hey F.C. vs F.C. United of Manchester 16 Nov 2016 (1)](https://commons.wikimedia.org/wiki/File:Abbey_Hey_F.C._vs_F.C._United_of_Manchester_16_Nov_2016_%281%29.jpg) |
| `foco24.jpg` | Eden, Janine and Jim from New York City | CC BY 2.0 | [Black Lives Matter (50880073017)](https://commons.wikimedia.org/wiki/File:Black_Lives_Matter_%2850880073017%29.jpg) |
| `foco25.jpg` | Mihael Grmek | CC BY-SA 3.0 | [Ljubljana 156](https://commons.wikimedia.org/wiki/File:Ljubljana_156.jpg) |
| `foco26.jpg` | Dwight Burdette | CC BY 3.0 | [Ann Arbor Michigan Skyline at Night](https://commons.wikimedia.org/wiki/File:Ann_Arbor_Michigan_Skyline_at_Night.JPG) |
| `foco27.jpg` | mroszewski | CC BY-SA 3.0 | [Aachen, Germany - panoramio - mroszewski (4)](https://commons.wikimedia.org/wiki/File:Aachen,_Germany_-_panoramio_-_mroszewski_%284%29.jpg) |
| `foco28.jpg` | Rubén R Ortega | CC BY-SA 3.0 | [A Través Del Azar Walking Through Randomness (155682377)](https://commons.wikimedia.org/wiki/File:A_Trav%C3%A9s_Del_Azar_Walking_Through_Randomness_%28155682377%29.jpeg) |
| `foco29.jpg` | Polarsken | CC BY-SA 4.0 | [Dom and Domhof in Aachen](https://commons.wikimedia.org/wiki/File:Dom_and_Domhof_in_Aachen.JPG) |
| `foco30.jpg` | Martin Fisch from Wiesbaden, Germany | CC BY 2.0 | ["floodlight" (3902390591)](https://commons.wikimedia.org/wiki/File:%22floodlight%22_%283902390591%29.jpg) |
