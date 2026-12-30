# Hachís Apaleao — archivo recuperado (2006–2012)

**Hachís Apaleao** fue un blog de música hecho desde Madrid entre 2006 y 2012, alojado en
`hachisapaleao.crilax.com`. Cuando el dominio desapareció, la web se perdió. Este repositorio la
reconstruye a partir de lo que guardó la [Wayback Machine](https://web.archive.org/) de Internet Archive.

**👉 Web del archivo: https://jamm87.github.io/hachis-apaleao-archivo/**

| | |
|---|---|
| Entradas recuperadas | **469** (más 6 páginas), del 22/10/2006 al 11/12/2012 |
| Comentarios | 66, en 43 entradas |
| Categorías / etiquetas | 35 / 116 |
| Imágenes | 270 recuperadas (copia de seguridad propia, Wayback y direcciones que seguían vivas) y 85 huecos cubiertos con una imagen equivalente, avisado en su pie |
| Reproductores de audio y vídeo | 133 convertidos a reproductores actuales, 109 sustituidos por copias resubidas y 359 añadidos por lo que se enlazaba para descargar |

---

## El blog y su época

Hachís Apaleao empezó en 2006 (el primer autor que firma es *e150*) y acabó siendo un
pequeño colectivo. Según su página "somos…", lo formaban **JMontero aka E150** (contenidos),
**Jose aka Esekienes/Eseneka** (colaborador habitual), **Hugo aka Raytrax** (alojamiento y ayuda técnica
desde [Crilax](http://crilax.com)) y colaboraciones de **Yapo**, *Rapatita* y *Paket Durden*.

Era un blog de los de entonces: WordPress, escrito por gusto, sin publicidad y muy pegado a lo que pasaba
en los clubes y en la red. Por número de entradas, de lo que más se habló fue:

- **Descargas** (145 entradas), **mixes y sesiones** (95), **bass music** (99) y **electrónica** (83).
- **Breaks, dubstep, drum and bass, UK funky, bassline**, el sonido británico que en 2009–2011 se movía
  entre Rinse FM, los podcasts y los clubes.
- **Rap** nacional y americano, **funk & soul** y algo de **rock** (Them Crooked Vultures, Black Sabbath,
  Fu Manchu…).
- **Cumbia digital y "global bass"**: ZZK, Generation Bass, Toy Selectah, Uproot Andy… (las series
  *H.A. Extra*).
- **Eventos** en Madrid (70 entradas): carteles, sorteos de entradas y crónicas.
- Series propias: **H.A. Classics** (joyas de los 90, como el maxi de D-La o la recopilación *Generation Next*
  de Pepsi), los **Especial 1989**, las fiestas **Sugar SugART** en La Fábrica (Villalba) y los
  **SweatCast**, los podcasts del propio blog, firmados por JMontero, Malaria Thomson, Bomba Lapa o Automan.
  En 2011 llegó incluso un microsello, **Hachís Apaleao Recs.** (HATP-001: TP Familia – Demo 2011).

Ese ecosistema también explica por qué tanto se ha perdido:

- **Las descargas vivían en Megaupload, Rapidshare o Mediafire.** Era la forma normal de compartir discos y
  sesiones en la blogosfera musical de aquellos años. Megaupload cerró en enero de 2012 y el resto borró sus
  ficheros con el tiempo. En esta copia esos enlaces se han retirado (ver más abajo).
- **La música sonaba en reproductores Flash** de MySpace, Goear, Podomatic, Dailymotion o las primeras versiones
  de SoundCloud y Mixcloud. A finales de 2020 dejó de tener soporte y los navegadores lo bloquearon.
- **MySpace** era el perfil de cualquier artista. En 2019 reconoció que había perdido en una migración de servidores la música subida entre 2003 y 2015.
- **Muchos vídeos de YouTube** se borraron por reclamaciones de derechos o porque sus autores cerraron la
  cuenta.

## Cómo se ha hecho

Todo el proceso es reproducible con los scripts de [`scripts/`](scripts/) (detalle en [LEEME.md](LEEME.md)):

1. **Inventario de capturas.** Con la API CDX de la Wayback Machine se listaron las 1.217 capturas del dominio
   (de 2010 a 2013), que quedaron en 972 únicas tras quitar duplicados.
2. **Descarga.** Se bajaron todas sin la barra de la Wayback (sufijo `id_`), a una petición cada 1–2 segundos,
   con reintentos y de forma reanudable.
3. **Extracción.** De cada captura (portadas, archivos mensuales, categorías, entradas sueltas y el feed RSS) se
   sacaron las entradas por su ID de WordPress, con título, fecha, autor, categorías, etiquetas, contenido y
   comentarios. El blog usó tres temas distintos, y el extractor entiende los tres. Cuando una entrada aparece
   en varias capturas, se elige la versión más completa: el feed RSS trae el texto entero; las portadas, a
   veces solo el extracto.
4. **Imágenes.** Primero se usaron las de una copia de seguridad propia de `wp-content/uploads`, y solo las que
   faltaban se bajaron de la Wayback Machine.
5. **Reproductores.** Se comprobó con oEmbed qué vídeos y pistas de YouTube, SoundCloud, Mixcloud y Vimeo
   siguen existiendo, y los reproductores Flash se convirtieron a los actuales.
6. **Resubidas.** De lo que ya no existe se recuperó el título original (Wayback Machine, URL o texto de la
   entrada) y se buscaron copias en YouTube y Mixcloud. Solo se aplicaron las coincidencias claras (99 de 162),
   y cada una lleva un pie que avisa de que es una copia subida por otra persona.
7. **Lo que se enlazaba para descargar.** Se buscó en SoundCloud, YouTube, Mixcloud y archive.org lo que había tras
   los enlaces de descarga retirados y se añadieron 359 mixes, discos y temas a 123 entradas: cada uno
   justo debajo de la línea a la que le falta el enlace o, si no corresponde a ninguna, al final, en «Para escuchar
   hoy». Si la copia no es exactamente lo mismo (un fragmento, un tema suelto…), el pie lo avisa.
8. **Generación.** Una web estática sin dependencias (gráfica por meses, buscador, entrada al azar, categorías, etiquetas y
   navegación entre entradas) y un **export WXR** para importar el blog en un WordPress nuevo.
9. **Copia pública.** Antes de publicar se ocultaron los correos de terceros y se retiraron los enlaces de
   descarga.

## Qué falta

- Calculo que en torno al **20 % de las entradas anteriores a 2010** no se archivó nunca: hay 17 enlazadas
  desde otras que no tienen captura. De otras 4 solo queda el extracto, y de 1 ni eso.
- **182 imágenes** alojadas en webs externas no se pudieron recuperar: 85 huecos llevan un equivalente y el resto, un aviso.
- 10 vídeos o audios y 8 reproductores Flash de otros servicios no tienen sustituto.
- Los comentarios solo están donde la captura los recogió.

## Contenido del repositorio

```
web/       la web del archivo (HTML estático; se publica en GitHub Pages)
datos/     las entradas en JSON (posts.json y una por fichero en entradas/), el export WXR de
           WordPress, y los datos de imágenes, reproductores y resubidas
scripts/   el proceso completo, en Python
LEEME.md   documentación técnica: estadísticas, carencias y cómo regenerarlo todo
```

Las capturas en bruto de la Wayback Machine (`raw/`) no se suben al repositorio.

## Copia pública: qué se ha cambiado

- Las direcciones de correo de terceros aparecen como `xxxx@xxx.com`.
- Los enlaces de descarga (Megaupload, Rapidshare, Mediafire, ficheros .mp3/.zip/.rar…) se han retirado y
  aparecen como «[aquí había un enlace de descarga]». Se conserva el texto que acompañaba al enlace.
- Los enlaces a YouTube, SoundCloud, Mixcloud y Vimeo se mantienen.

Los textos, imágenes y mezclas son de sus autores. Este archivo existe para conservar la memoria del blog.
