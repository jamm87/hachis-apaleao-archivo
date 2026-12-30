# Hachís Apaleao — recuperado de la Wayback Machine

Reconstrucción del blog WordPress `hachisapaleao.crilax.com` (2006–2012) a partir de las capturas de
web.archive.org, hecha el 26/12/2026. No existía base de datos ni export XML: todo el texto sale de la Wayback.

## Cómo abrir la web

Abre **`web\index.html`** con doble clic (funciona sin servidor y sin conexión). Desde ahí:
índice cronológico con filtro por título, páginas por **categoría**, por **etiqueta**, las **páginas** fijas
(About, Aviso legal, Radios on line, Hachís Apaleao Recs…) y una página por entrada con navegación anterior/siguiente.
Al pie de cada entrada pone de qué captura de la Wayback sale el texto, con un enlace a ella.

## Qué se ha recuperado

| | |
|---|---|
| Entradas | **469** (más 6 páginas fijas) |
| Rango de fechas | **22/10/2006 → 11/12/2012** |
| Texto completo | 464 entradas |
| Solo extracto | 4 (Benji B @ BBC1Xtra, Recomendaciones Spotify, H.A. Classics#1 Jungle Warfare, Aquasella 2012) |
| Sin texto (solo título) | 1 (IV Jornadas Culturales @ Club Musical Delta, 17/03/2010) |
| Comentarios | 66, repartidos en 43 entradas |
| Categorías / etiquetas | 35 / 116 |

Entradas por año: 2006: 8 · 2007: 97 · 2008: 32 · 2009: 86 · 2010: 138 · 2011: 60 · 2012: 48.

"Completo" significa que el texto viene de la página de la propia entrada, de un feed con contenido
completo, o de un listado o archivo mensual sin marca de corte ("seguir leyendo", `[...]`). Algún texto
sacado de un listado podría estar cortado sin que se note.

## Qué falta o quedó incompleto

- **Entradas no archivadas.** La Wayback empezó a guardar el sitio en febrero de 2010. Lo anterior sale de
  los archivos mensuales capturados entonces, pero solo de su primera página. En marzo de 2010 la portada
  tenía unas 33 páginas (~330 entradas) y hay unas 265 entradas recuperadas hasta esa fecha, o sea
  **alrededor del 80 %**. De 2008 y principios de 2009 hay pocas (meses con 1–2 entradas o ninguna). Para
  2011–2012 no hay forma de saber el total. Las cifras bajas pueden deberse a que se publicaba menos o a
  que faltan capturas.
- **17 entradas enlazadas pero perdidas.** Otras capturas las enlazan, pero ellas no están archivadas.
  Están en `datos/entradas_perdidas.json` con la URL y el texto del enlace.
- **Autor**: 224 entradas no lo tienen, porque el tema de 2007–2009 no lo mostraba en los archivos.
  Las demás conservan el autor que firmaba (e150, Eseneka, Rapatita y otros).
- **Imágenes**: hay 497 imágenes o enlaces a imagen.
  - 139 son del propio blog y se han copiado del backup local (`Web 2013\Back UP\wp-content\uploads`).
  - 85 se han bajado de la Wayback.
  - 46 seguían vivas en su dirección original y se copiaron el 30/12/2026 (`source: en-linea-2026-12-30`).
    Las de Photobucket llevan su marca de agua.
  - **182 imágenes externas no se han podido recuperar** (Flickr, MySpace, Fotolog, Facebook…). Donde había una
    relación clara con la entrada se ha puesto un **equivalente** (85 huecos): portada del disco, foto del artista o
    imagen del propio archivo, con un pie que avisa de que no es la original y enlaza a la fuente. En el resto
    (fotos personales, carteles de fiestas…) queda el aviso «[aquí había una imagen que no se conserva]».
    La selección está en `datos/imagenes_equivalentes.json` (clave `ID|URL original`) y la aplica `04_web.py`.
    `posts.json` y el WXR conservan el HTML original.
  - Hay 45 enlaces a imágenes externas que no se tocan.
- **Reproductores** (ver la sección siguiente): 46 vídeos o audios ya no existen y 22 reproductores Flash
  de otros servicios (MySpace, Podomatic, Goear, Dailymotion…) ya no funcionan. En su lugar sale un aviso.
  Los enlaces de descarga (Megaupload, Rapidshare, Mediafire…) se dejan tal cual, aunque casi todos están muertos.
- Los enlaces internos a cosas no recuperadas (búsquedas, páginas de autor…) apuntan a la Wayback Machine.
- La entrada del 11/12/2012 (ID 2353) no tiene título: es solo un GIF.

## Reproductores de audio y vídeo (añadido el 27/12/2026)

Casi todos los reproductores originales eran **Flash** (`<object>`/`<embed>`), que ningún navegador actual
ejecuta. Al generar la web se sustituyen por reproductores actuales, comprobando antes con el servicio
oficial de cada plataforma (oEmbed) si el vídeo o la pista sigue existiendo:

- **154 reproductores convertidos** (YouTube, SoundCloud, Mixcloud, Vimeo). YouTube se incrusta en modo
  `youtube-nocookie`.
- **46 marcados como "ya no disponible"**, con enlace a la dirección original.
- **22 reproductores Flash de otros servicios** sustituidos por un aviso.
- **57 reproductores añadidos** en 26 entradas que solo *enlazaban* a un vídeo o mix que sigue online.
  Van al final de la entrada, en un bloque "Reproductores de los enlaces de esta entrada" marcado como
  añadido.

De cada plataforma se comprobaron 165 vídeos de YouTube, 87 pistas de SoundCloud, 35 mixes de Mixcloud y
20 vídeos de Vimeo. El resultado está en `datos/embeds.json`.
El oEmbed de SoundCloud responde "no existe" también con algunas pistas que siguen vivas. Por eso los
reproductores de SoundCloud que ya estaban en la entrada se mantienen siempre: si la pista ya no está, es
el propio reproductor el que lo dice.
Todo esto se hace al generar la web: `datos/posts.json` y el WXR conservan el HTML original sin tocar.
Los reproductores necesitan conexión a Internet.

### Resubidas de lo perdido (aplicado el 27/12/2026)

Para los **162 vídeos, audios y reproductores Flash que ya no existen** (incluidos los enlaces a vídeos
borrados) se han buscado copias subidas por otras personas:

- El título original se sacó de la Wayback Machine en 34 vídeos de YouTube/Vimeo. En el resto se usó la URL
  (SoundCloud/Mixcloud), el texto del enlace o el título de la entrada, con consultas corregidas a mano
  en `datos/resubidas_consultas_manual.json`.
- Se buscó en YouTube y, si era audio, también en Mixcloud (hay candidatos para 157 de 162).
- **Se han aplicado 99 coincidencias claras** (`datos/resubidas_aprobadas.json`): el título de la copia
  contiene el artista y el tema buscados, o coincide con el título original. Se repasaron una a una: se
  descartaron otras canciones del mismo artista, versiones en directo y remixes cuando el original no lo era,
  y casos en los que solo se conocía el artista o la búsqueda era una suposición.
  Son 96 en la web, porque en 3 entradas la misma copia servía para el reproductor y para el enlace.
- Cada copia sustituye al aviso de "ya no disponible", con un pie que dice que es una copia subida por
  otra persona y enlaza a ella. Las que eran enlaces van al bloque de reproductores del final de la entrada.
- Varios SweatCast de la cuenta HachisApaleao de Mixcloud están resubidos en la cuenta "Malaria".
- Quedaban 13 vídeos/audios con aviso y 12 reproductores Flash de otros servicios sin sustituto claro; tras la
  búsqueda de descargas (siguiente apartado) quedan 10 y 8.

Aviso: abierta desde el servidor local (`127.0.0.1`), YouTube no deja reproducir incrustados muchos vídeos
con música de sello ("Este vídeo no está disponible"). Publicada en GitHub Pages sí se reproducen. En cualquier
caso, el pie de cada copia enlaza al vídeo.

Para cambiar la selección: `web/revision-resubidas.html` (con el servidor local:
http://127.0.0.1:8765/revision-resubidas.html) muestra todos los candidatos y parte de la selección actual.
Marca o desmarca, pulsa «Descargar selección», guarda `resubidas_aprobadas.json` en `datos/` y vuelve a
ejecutar `04_web.py`.

### Página «H.A. Recs.»

La página se ha reconstruido con el catálogo de https://hachisapaleao.bandcamp.com/ (posterior al blog, marcado
como añadido) y las tres referencias que tenía en 2011.
La lista es una rejilla de portadas y cada referencia tiene su página en `web/discos/`, con portada, reproductor
incrustado, artista, fecha, notas, créditos y etiquetas. En las
notas y créditos se ocultan correos y móviles y se retiran los enlaces de descarga, como en el resto de la copia pública.
Bandcamp solo pone 16 discos en el HTML de `/music`; el resto se lee de su atributo `data-client-items`. Los dos SWEATcast enlazan a
su entrada del archivo, donde se pueden escuchar; la portada del #1 no se conserva. `datos/posts.json` y el WXR mantienen la página original.
Para actualizar el catálogo: `06b_bandcamp.py` y después `04_web.py`.

### Lo que se enlazaba para descargar (aplicado el 29 y el 30/12/2026)

Las resubidas solo cubrían reproductores perdidos. Aquí se buscó también lo que había detrás de los enlaces de
descarga retirados, y esta vez en **SoundCloud, YouTube, Mixcloud y archive.org**:

- `scripts/10_buscar_descargas.py` lanza las consultas de `datos/descargas_consultas.txt` y guarda los candidatos en
  `datos/descargas_candidatos.json` (caché que no se sube al repositorio). No decide nada: la elección es a mano.
- Lo elegido está en `datos/descargas_aprobadas.json` (id de entrada → lista): **374 mixes, discos y temas en
  134 entradas**. `04_web.py` se salta lo que la entrada ya reproduce.
  Con `hueco` (número de «[aquí había un enlace de descarga]» dentro de la entrada, desde 0) el reproductor va justo
  debajo de esa línea; con más de 8 en una entrada, van plegados. Sin `hueco`, al final, en «Para escuchar hoy».
  Con `nota`, el pie avisa de que no es exactamente lo mismo (74 casos: temas sueltos de un disco, otra sesión del
  mismo artista, dudas).
  Con `solo_enlace` va sin reproductor, porque no se deja incrustar.
- Las que sustituyen a un reproductor concreto están en `resubidas_aprobadas.json` (12 más; 109 en la web).
- Se comprobó que cada enlace existe y se puede incrustar, y que título, autor y fecha encajan con el texto de la
  entrada. No se han escuchado enteras.
- Los 133 temas de T-FREE (entrada 200) salen del archivo que el propio sello, Tilt-Recordings, subió a
  [archive.org](https://archive.org/details/T-FREE).
- De los 442 huecos, 299 tienen ya reproductor en su línea. Quedan 2 entradas con descarga retirada y sin nada que
  escuchar: 66 (mdema – demo 0.1, sin rastro en línea) y 231 («cosas», que no dice qué se descargaba).
- La 1468 usa el reproductor de RTVE. Su servidor liga cada audio a la IP que lo pide: desde una red que cambia de IP
  en cada petición (este contenedor, por ejemplo) puede dar 410 aunque el audio exista.

Para añadir otra, basta una línea con `url` y `titulo` bajo el id de la entrada y volver a ejecutar `04_web.py`.

## Versión pública (GitHub)

Repositorio: https://github.com/jamm87/hachis-apaleao-archivo · Web: https://jamm87.github.io/hachis-apaleao-archivo/

La web (`web/`) se publica sola en GitHub Pages con cada push a `main` (`.github/workflows/pages.yml`). Para esa copia pública:

- Las **direcciones de correo de terceros** se han sustituido por `xxxx@xxx.com` (se mantienen las del blog).
- Los **móviles** que salían en el texto se han sustituido por `xxx xxx xxx`.
- Se ha retirado una entrada de 2008 con contenido personal.
- Los **enlaces de descarga** (Megaupload, Rapidshare, Mediafire y similares, ficheros .mp3/.zip/.rar, o
  enlaces cuyo texto decía "descarga") se han retirado y aparecen como «[aquí había un enlace de descarga]».
  Los enlaces a YouTube, SoundCloud, Mixcloud y Vimeo se mantienen.
- Lo hace `scripts/02c_censura.py`, sobre `datos/posts.json` (y con ello la web y el WXR).
- `raw/` (las capturas originales y `raw/posts_sin_censura.json`, la copia sin censurar) **no se sube**:
  solo existe en esta carpeta local. Sin `raw/` no se pueden repetir los pasos 01–02, pero sí todos los demás.

## Estructura

```
raw/        capturas tal cual de la Wayback (sin barra de Wayback, sufijo id_)
  cdx/          listado completo de capturas (API CDX): 1.217 capturas, 972 únicas
  capturas/     972 ficheros HTML/feeds/imágenes; manifest.jsonl = qué es cada uno
  imagenes/     copia de las imágenes bajadas de la Wayback
  *.log         registros de descarga
datos/
  posts.json              todas las entradas y páginas (título, fecha, autor, categorías, etiquetas,
                          términos del feed, HTML original, comentarios, captura de origen)
  entradas/NNNNN.json     lo mismo, un fichero por entrada (NNNNN = ID de WordPress)
  hachisapaleao-wxr.xml   export WXR 1.2 para importar en WordPress (Herramientas → Importar → WordPress)
  imagenes.json           URL original de cada imagen → copia local
  imagenes_equivalentes.json   sustitutas de las imágenes perdidas, con pie, autoría y fuente
  embeds.json             vídeos/audios detectados y si siguen online
  bandcamp.json           referencias de hachisapaleao.bandcamp.com (título, artista, fecha, temas, portada, notas, créditos, etiquetas)
  medios_perdidos.json    vídeos/audios/Flash perdidos con el contexto de su entrada
  resubidas.json          candidatos a resubida encontrados para cada uno
  resubidas_consultas_manual.json   consultas de búsqueda corregidas a mano
  resubidas_aprobadas.json          resubidas aplicadas a la web
  descargas_consultas.txt           búsquedas de lo que se enlazaba para descargar
  descargas_aprobadas.json          lo encontrado, por id de entrada, aplicado a la web
  entradas_perdidas.json  entradas enlazadas pero no archivadas
  estadisticas.json       recuento por año y mes, etc.
web/        la web estática (index.html, entradas/, categorias/, etiquetas/, media/)
scripts/    los scripts que lo generan todo
  plantilla/              diseño de la web: estilo.css, blog.js y ui/ (logo, trama y tipografías).
                          04_web.py lo copia a web/: los cambios de diseño se hacen aquí
```

**Sobre el WXR**: conserva los IDs, slugs, fechas, autores, categorías (con su jerarquía), etiquetas y
comentarios originales. El contenido lleva las URLs originales (`http://hachisapaleao.crilax.com/wp-content/uploads/...`).
Como ese dominio ya no existe, para que las imágenes se vean en un WordPress nuevo hay que subir la carpeta
`uploads` del backup y reemplazar el dominio (por ejemplo con el plugin "Better Search Replace").

## Regenerar

Hace falta Python 3 con `beautifulsoup4` y `lxml` (`pip install beautifulsoup4 lxml`). Desde la carpeta
`Recuperado Wayback`:

```
python scripts/01_descargar.py .      # reanudable: solo baja lo que falte (lee raw/manifest.jsonl)
python scripts/02_extraer.py .        # raw → datos/posts.json
python scripts/02c_censura.py .       # oculta correos y retira enlaces de descarga (copia pública)
python scripts/02b_perdidas.py .
python scripts/03_imagenes.py . "..\Web 2013\Back UP\wp-content\uploads"   # añade --sin-red para no descargar
python scripts/06_embeds.py .         # comprueba qué vídeos/audios siguen online (reanudable)
python scripts/06b_bandcamp.py .      # catálogo y portadas de Bandcamp para la página «H.A. Recs.»
python scripts/07_perdidos.py .       # lista lo perdido con su contexto
python scripts/08_resubidas.py .      # busca resubidas en YouTube/Mixcloud (reanudable, lento)
python scripts/10_buscar_descargas.py .   # busca lo de las descargas retiradas (reanudable)
python scripts/04_web.py .            # datos → web/ y WXR (aplica reproductores y resubidas aprobadas)
python scripts/09_revision.py .       # genera web/revision-resubidas.html
python scripts/05_estadisticas.py .
```

No se ha copiado nada del backup salvo las imágenes de `uploads` (en particular, nada de `wp-config.php`).
