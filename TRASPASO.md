# Traspaso: bedsizer.com

Última actualización: 15 dic 2026.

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
- Pedir indexación en Search Console (cuota diaria agotada el 15 dic): portada, queen, king, twin, full, full-vs-queen, twin-vs-twin-xl, queen-vs-king, full-vs-queen-vs-king, king-vs-california-king.
- Borrar en Cloudflare lo que quedó del intento con Pages: token `github-actions-bedsizer`, zona inactiva bedsizer.com y proyecto bedsizer.pages.dev (necesita el sí de Juanda).
- Herramienta: medidas exactas del cuarto, base y cabecera, enlace para compartir, plano PDF, ¿pasa por la puerta?
- Contenido: bases y cabeceras, ropa de cama, tabla de medidas por marca, textos a mano para queen, king, twin y full.
- Dibujos de colchón sueltos (fila "lado a lado") más trabajados; etiquetas que se montan en cuartos pequeños; borde del tapete más oscuro.
- AdSense: pedirlo cuando haya indexación y algo de tráfico. `ADS_ENABLED` está en False.
