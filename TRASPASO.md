# Traspaso: bedsizer.com

Última actualización: 16 dic 2026.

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
- AdSense: pedirlo cuando haya indexación y algo de tráfico. `ADS_ENABLED` está en False.

## 16 dic 2026 (tarde): planificador de cuarto completo
- Página nueva /room-planner/ ("Bedroom layout planner"): cama + mesitas, cómoda, escritorio, armario, banca, silla y piezas con medida propia. Se arrastran, se giran con un toque, puerta en 3 paredes, enlace para compartir (?plan=base64), unidades in/cm.
- Mide cada paso: lados y pie de la cama, y entre muebles. Reglas: 24 in cómodo, 30 in al pie, menos de 12 in = no pasa. Choques y piezas fuera del cuarto se marcan en rojo; la puerta que golpea un mueble sale en ámbar.
- Código: static/planner.js (UMD, mismo dibujo en Node y navegador), planner_page() en src/build.py, estilos al final de style.css, 2 pruebas nuevas (32 en total).
- Enlazada en el menú principal y desde /rooms/.
- Pendiente: pedir indexación de /room-planner/ en Search Console.
