# Traspaso: bedsizer.com

Última actualización: 19 dic 2026.

## Estado
- En línea en https://bedsizer.com desde el 15 dic 2026. 61 páginas.
- Hosting: GitHub Pages (repo público Davarooo/bedsizer), igual que calendariohoy.com y thecalendartoday.com.
- DNS en Vercel: 4 A y 4 AAAA a GitHub Pages, `www` CNAME `davarooo.github.io`, TXT de Search Console. Se borró el ALIAS automático de Vercel en la raíz (mandaba a un 404 de Vercel).
- HTTPS forzado en Settings › Pages.
- Search Console: propiedad de dominio verificada, sitemap enviado el 15 dic (Correcto).
- Bing Webmaster: sitio agregado, sitemap Correcto. IndexNow: clave en `static/<clave>.txt`; el workflow envía solo las URL cuyo HTML cambió (dist/hashes.json contra el que estaba en línea).
- Cloudflare Web Analytics: beacon en todas las páginas (token público en `src/build.py`, CF_BEACON).
- Contacto: calendars261@gmail.com.

## Cómo se publica
Push a `main` → GitHub Actions construye (`python src/build.py`), corre `pytest` y, si todo pasa, publica en Pages y avisa a IndexNow.

## Pendiente
- Indexación pedida el 16 dic: portada, queen, king, twin, full, full-vs-queen, twin-vs-twin-xl, queen-vs-king, full-vs-queen-vs-king. Falta king-vs-california-king (cuota agotada).
- Borrar en Cloudflare lo que quedó del intento con Pages: token `github-actions-bedsizer`, zona inactiva bedsizer.com y proyecto bedsizer.pages.dev (necesita el sí de Juanda).
- Herramienta: hechos el 16 dic medidas exactas (acepta 10'6", 126 in, 320 cm), base o cabecera (+2, +4, +4×8 in) y enlace para compartir (?bed=&w=&l=&vs=&frame=). Faltan plano PDF y ¿pasa por la puerta? Hecha el 16 dic la calculadora "¿qué cama me cabe?" en /rooms/ (todos los tamaños, con base o cabecera). Desde el 16 dic, menos de 12 in a los lados o 18 in al pie cuenta como "Won't fit".
- Contenido nuevo del 16 dic: /bed-frame-sizes/ y una página por tamaño (Ahrefs: frame dimensions >1.000, Easy), /sheet-sizes/ con fuentes (Wayfair, Sleep Foundation, Casper, Tuft & Needle) y calculadora de bolsillo, /mattress-sizes-by-brand/ con data/brands.json (fuente y fecha por marca; revisar cada 6 meses). Imagen para compartir static/og.png.
- Ahrefs 16 dic: puerta y escalera <100 por frase (calculadora en espera; mockup en el lienzo).
- Contenido: respuesta corta y preguntas frecuentes en queen, king, twin, full, twin XL y California king (16 dic). Faltan bases y cabeceras, ropa de cama y tabla de medidas por marca.
- Pinterest: al final, por decisión de Juanda (16 dic).
- Dibujos de colchón sueltos (fila "lado a lado") más trabajados; etiquetas que se montan en cuartos pequeños; borde del tapete más oscuro.
- AdSense: enviar en enero. Desde el 19 dic el sitio ya lleva ads.txt, la meta google-adsense-account y el script de AdSense (pub-1997024368338369) en todas las páginas; `ADS_ENABLED` sigue en False, así que no sale ningún espacio de anuncio. Tras la aprobación: poner los slot ids reales en ad() y `ADS_ENABLED = True`.

## 16 dic 2026 (tarde): planificador de cuarto completo
- Página nueva /room-planner/ ("Bedroom layout planner"): cama + mesitas, cómoda, escritorio, armario, banca, silla y piezas con medida propia. Se arrastran, se giran con un toque, puerta en 3 paredes, enlace para compartir (?plan=base64), unidades in/cm.
- Mide cada paso: lados y pie de la cama, y entre muebles. Reglas: 24 in cómodo, 30 in al pie, menos de 12 in = no pasa. Choques y piezas fuera del cuarto se marcan en rojo; la puerta que golpea un mueble sale en ámbar.
- Código: static/planner.js (UMD, mismo dibujo en Node y navegador), planner_page() en src/build.py, estilos al final de style.css, 2 pruebas nuevas (32 en total).
- Enlazada en el menú principal y desde /rooms/.
- Pendiente: pedir indexación de /room-planner/ en Search Console.

## 19 dic 2026: preparación para AdSense
- AdSense: `ADSENSE_CLIENT` puesto, ads.txt generado en el build (`ADS_TXT`), meta + script en el `<head>` de todas las páginas (verificación y mensaje de consentimiento de Google). Prueba nueva que exige las tres cosas y que no haya espacios de anuncio mientras `ADS_ENABLED` sea False.
- Sitemap con `<lastmod>` real: `data/lastmod.json` guarda huella y fecha por página; solo cambia la fecha si cambia el HTML. **Hacer commit de data/lastmod.json después de construir**; si no, el build de GitHub pone la fecha del día a las páginas cambiadas en cada publicación.
- About y How we measure ampliados (por qué existe, qué hay, de dónde salen los números, que no hay estándar federal salvo cunas, clearances como regla práctica, pruebas antes de publicar, independencia). `REVIEWED` en build.py = fecha de revisión de How we measure.
- Full: nota con las diferencias por marca (Casper e IKEA 53 × 75, Tempur-Pedic 53 × 74, Raymour & Flanigan 52 × 75) enlazando a la tabla por marca.
- Páginas de cuarto: sección "Furnishing a W×L bedroom" calculada con planner.js en Node (room_layouts): cama más grande que deja pasillos de 24 in con mesitas + cómoda (o solo mesitas), puerta probada en las 3 paredes, aviso del escritorio y enlace al planificador con ese plano. Enlaces a los cuartos vecinos. Similitud mediana entre cuartos 0,53 → 0,50 (el bloque de la herramienta es idéntico en todas, por eso no baja más).
- Páginas de tamaño: enlace a su página de base (bed-frame-sizes) y a la de sábanas.
- Dibujo: la fila "lado a lado" ahora dibuja cada colchón con cabecero, almohadas y edredón doblado (draw.js single()), etiquetas alineadas, escala 2.0 en la portada. En cuartos estrechos la medida lateral gira y baja por el pasillo en vez de montarse sobre la pared. Botones de colchón en móviles <420 px sin cortes de línea.
- 37 pruebas (5 nuevas).
- Segunda tanda (mismo día, rama graficos-y-busquedas fusionada en listo-adsense):
  - Dibujos con el estilo realista del planificador en todo el sitio: `defs()`, `bedArt()` y `pill()` en draw.js (suelo de roble, alfombra, mesitas con lámpara, cama vestida, etiquetas de medida). Tarjetas de comparación con la segunda medida en discontinua y la diferencia escrita.
  - Páginas nuevas: /mattress-size-by-dimensions/ (buscador inverso en in/cm), /pillow-sizes/ (Sleep Foundation + Casper, `PILLOWS`, `PILLOW_BEDS`) y /headboard-sizes/ (ancho de Casper, rango de Saatva, `HEADBOARDS`), con dibujos a escala (`pillowBed()` y `headboard()` en draw.js, tipos `pillows` y `headboard` en render.js). Enlazadas desde páginas de tamaño, sábanas, el índice de tamaños y el pie.
  - 40 pruebas.
- Tercera tanda (19 dic, rama paginas-especiales): /bunk-bed-sizes/ (CPSC 16 CFR 1513: barandilla ≥5 in sobre el colchón), /rv-mattress-sizes/ (Sleep Foundation), /murphy-bed-dimensions/ (rangos de Amerisleep; columna propia = abierta + 24 in), /bed-height/ (Casper: ~25 in, colchones 8-14 in). Dibujos nuevos en draw.js: `bunk()`, `murphy()`, `bedSide()` (vista lateral/frontal con `scene()` y `vline()`). Sección de normas de cuna en /bed-sizes/crib/ (Federal Register 15 feb 2022: interior ~28 × 52⅜, colchón ≥27¼ × 51⅝, holgura ≤1⅜ in). Indexación pedida el 19 dic para 7 URL (ver /indexacion/ en archivos del proyecto).
- 19 dic (rama plano-descargable): botones "Download the plan (PNG)" y "Print or save as PDF" en la herramienta de cuarto y el planificador (app.js, `[data-dl]`): PNG 1480 px con franja de texto; la impresión clona la figura en `.print-root` con ids renombrados (-p) para que patrones y sombras se vean.
- Pendiente: pedir indexación de /room-planner/, compare/king-vs-california-king/, /bed-frame-sizes/, /sheet-sizes/ /mattress-sizes-by-brand/, /mattress-size-by-dimensions/, /pillow-sizes/ y /headboard-sizes/ (repartir por la cuota de ~11/día); limpieza de Cloudflare con el sí de Juanda.

## 19 dic (noche): navegación
- Menú superior: Bed sizes, Comparisons, Room sizes, Guides, Room planner. En móvil son botones en dos filas (antes había un scroll horizontal que escondía enlaces). "How we measure" sigue en el pie.
- Nueva página /guides/ (guides_page) con 12 tarjetas dibujadas (guides() en build.py, reutiliza draw.js). La portada muestra 8 tras la herramienta. Las tarjetas usan ids "g-<cama>" para no chocar con el lineup.

## 22 dic: escenas interactivas y gráficos (publicado el 22 dic)
- Cada guía tiene una escena a escala hecha con divs (posiciones en %), dibujada en el servidor y movida por app.js. La misma geometría está en Python y en JS: si cambias una, cambia la otra.
  - /pillow-sizes/: `pillow_scene()` + `PillowScene` (`ps_geom`, marco 760 × 640 a 6 px/in). Cama, almohadas, mesas, tapete; sobra o se montan.
  - /bunk-bed-sizes/: `bunk_scene()` + `BunkScene` (`bs_geom`). Techo 7-10 ft, colchón 5-8 in; techo ≥33 in bien, 28-32 justo; baranda ≥5 in (CPSC); marco de ejemplo: plataforma 52 in, baranda 64 in.
  - /headboard-sizes/: `headboard_scene()` + `HeadboardScene` (`hs_geom`). Sobresale por lado: 0-3 in bien, 3-6 justo, más o menos de 0 mal; pared = cabecero + 42 in.
  - /bed-height/: `height_scene()` + `HeightScene` (`ht_calc`). Rodilla = 0,25 × estatura + 1 in; el borde se hunde 4 in; −2 a +4 in = buena altura.
  - /murphy-bed-dimensions/: `murphy_scene()` + `MurphyScene` (`MB_SIZES`, extremo alto de Amerisleep). Pasillo ≥30 in bien, 24-29 justo. El atributo es `data-mbroom`: `data-room` lo reescribe applyUnits.
- Personas por partes (`.hu`, `.hu-kid`) en literas y abatibles; persona sentada de perfil en altura.
- draw.js y planner.js con materiales nuevos: tablas de roble, tapete verde con borde crema, cobija con acolchado, cabecero tapizado, almohadas con volumen, lámparas, persona acostada (`personTop`). Cambia la portada, las páginas de cada cama, comparaciones, bases y el planificador.
- Se quitó la herramienta de cuarto (la de la portada) de almohadas, literas, cabeceros y altura: queda un enlace al planificador.
- Pendiente: pedir reindexación de las 5 guías y la portada; el 12 ene comparar en Cloudflare el tiempo en esas páginas.

## 23 dic: tamaños internacionales (publicado el 23 dic)
- Seis páginas nuevas: /super-king-size/, /bed-sizes-in-cm/, /uk-bed-sizes/, /european-bed-sizes/, /australian-bed-sizes/, /ikea-bed-sizes/.
- Datos en `data/international.json` (cm tal como se venden; IKEA EE. UU. en pulgadas), con fuente por país y fecha. `us` = tamaño de EE. UU. con el que se compara.
- `static/intl.js` (Node y navegador): comparador a escala (`data-intl`), veredicto de sábana (±1,5 in = "Close fit"; más pequeña = "Too small"; más grande = "Loose") y buscador en cm (`data-cmlook`). Las tablas de build.py usan los mismos cálculos (`intl_run()`), así no pueden contradecirse. Debe cargar después de draw.js.
- intl.js e intl.css solo se cargan en esas páginas y no se tocó el pie: así las páginas que no cambian conservan su `<lastmod>`.
- Enlaces entrantes: /guides/, /bed-sizes/, king, queen y How we measure. `cm()` redondea 190,5 a 191 igual que el navegador (antes el texto decía 190 en twin y full).
- Publicado con el sí de Juanda el 23 dic. Falta pedir la indexación (super king, cm e IKEA primero, según la cuota).
- 80 pruebas.

## 23 dic: enlaces internos (rama enlaces-internos, publicado el 23 dic)
- Motivo: Search Console (datos al 17 dic) tenía 45 páginas "Descubierta: sin indexar", y las comparaciones no enlazaban ni a sus tamaños ni entre ellas.
- Comparaciones: bloque "Keep comparing" (`compare_more()`): medidas de cada tamaño, su base y las demás comparaciones que comparten tamaño.
- Páginas de tamaño: "Rooms a … fits" (`rooms_for()`, con la misma regla de `fit()`) y las comparaciones de tres.
- Portada y planificador: enlaces a los 16 cuartos; la portada también a las comparaciones de tres y a los tamaños de otros países.
- Bases, cabeceros, sábanas, literas, murphy, buscador por medidas y marcas: enlaces a páginas afines sin indexar.
- `an()` ya escribe "an RV"; `bed_lower()` cubre todos los tamaños.
- No se tocó style.css ni el menú ni el pie, para no cambiar el `<lastmod>` de las páginas que no cambian.
- 84 pruebas (4 nuevas: ninguna página de contenido con menos de 3 enlaces desde otras).

## 23 dic: revisión de errores (misma rama, publicado el 23 dic)
- Móvil: las tablas medían 600 px como mínimo y dejaban columnas fuera de la pantalla (el veredicto de cada cuarto, por ejemplo). Ahora caben a 360 px; solo la de marcas se desliza. En móvil se ocultan columnas secundarias (`hide-sm`).
- Botones de colchón: los nombres largos se parten en dos líneas en vez de salirse (RV Short Queen desbordaba la página 3 px).
- Fuentes: Sleep Doctor redirige a su portada, así que full, queen y king citan ahora a Saatva. Sleep Number ya no publica queen ni king en su guía. IKEA enlaza a su ficha de producto y coincide con /ikea-bed-sizes/. Raymour & Flanigan da tres anchos para el full (52, 53 y 54). Marcas revisadas el 23 dic.
- Edredón de California king: 90–110 × 92–108 in (Sleep Foundation). Cuna: se quitó "no más de 6 in de grosor", que la fuente citada no respalda.
- Textos: "an Alaskan King" y "an RV…" también en la herramienta y en el texto alternativo; dos descripciones de más de 160 caracteres acortadas.
- `fingerprint()`: un cambio de CSS o JS ya no cambia el `<lastmod>` de todas las páginas.
- 88 pruebas.

## 23 dic: datos para buscadores e IA (rama geo-citas, en PR)
- `src/geo.py` genera llms.txt, robots.txt (bots de búsqueda e IA nombrados) y el JSON-LD nuevo: Organization + WebSite + WebApplication en la portada, WebApplication en /room-planner/ y Dataset en /mattress-sizes-by-brand/.
- Respuesta corta de 40 a 60 palabras con marcas enlazadas y "Last verified" en la portada (debajo de la herramienta), /bed-sizes/ y los 6 tamaños estándar. `answer_box()` saca marcas, cuarto mínimo y fecha de los datos; la fecha es `checked` de data/brands.json. **Cambiarla solo después de volver a revisar las marcas.**
- Full: se quitó "the most common figure", que la tabla de marcas no respalda (solo Purple y Saatva listan 54 × 75).
- Sin `sameAs` a Pinterest: la cuenta es la misma de los calendarios y uniría las webs.
- Cambian 11 páginas; el resto conserva su `<lastmod>`.
- 100 pruebas.

## 23 dic: camas contra las dos paredes (rama cuartos-dos-paredes, en PR)
- Error corregido: los cuartos solo se medían con la cabecera en la primera pared. Ahora `best_wall()` prueba las dos y se queda con la que deja más espacio. Cambian de resultado 10×11 y 10×12 (de California king a king) y el cuarto mínimo del king (de 11×11 a 10×11, con la cabecera en la pared de 11 ft).
- Lo usan las páginas de cuartos, la calculadora de /rooms/ (también en app.js), las tablas de comparaciones, las de tamaños, las de bases, la portada y llms.txt. El dibujo sigue poniendo la cabecera en "Room width": los enlaces y el dibujo inicial ya llegan girados.
- Cada cuarto responde "Will a king bed fit in a WxL room?" y la misma pregunta para queen, con FAQPage.
- La sección "Furnishing" usa su propio planificador y no cambió.

## 25 dic: repaso AdSense (contenido propio)
- src/editorial_more.py: respuesta + FAQ en 14 comparaciones (COMPARE_MORE, se mezcla con EDITORIAL), nota propia en 16 cuartos (ROOM_NOTES) y en 6 marcos por tamaño (FRAME_NOTES).
- About con "Who runs it" (bedsizer team), contacto, privacidad y términos ampliados. La privacidad menciona el mensaje de consentimiento de Google: activarlo en AdSense antes de mostrar anuncios.
- Similitud (5-gramas en main): páginas >= 0,50 de 37 a 12 (solo cuartos, por la herramienta y la tabla).

## 2 ene 2027: planos en las páginas de cuartos (borrador, sin publicar)
- Diagnóstico con Search Console del 31 dic: 2 clics, ~11.000 impresiones y posición media 60 en 28 días; 0 enlaces externos. El problema es la posición, no los textos.
- Las 16 páginas de cuartos apuntaban a "what size bed fits in a 10x10 room" (10-100 búsquedas al mes en EE. UU.); la gente busca "10x10 bedroom layout" (100-1.000).
- Cambio: título y H1 "10x12 Bedroom Layout", y 3 o 4 planos a escala por cuarto en vez de la sección "Furnishing". `PLAN_SETS`, `room_plans()` y `plans_section()` en build.py; los dibujos los hace planner.js y salen como archivos /plans/*.svg. URL sin cambios.
