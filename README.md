# bedsizer.com

Mattress sizes drawn to scale, and a room-fit tool. Static site, no server.

## Build and test

```
python3 src/build.py        # writes dist/
python3 -m pytest -q        # builds again and checks everything
```

Needs Python 3.10+ and Node 18+ (Node only runs `static/draw.js` to pre-render the drawings).

## Where things live

| Path | What |
|---|---|
| `data/beds.json` | Every mattress size, its source, the comparison pairs and the room sizes. Change numbers here only. |
| `static/draw.js` | All drawing code. Same file runs in the browser and at build time. |
| `static/app.js` | Interactivity: mattress buttons, room steppers, units, compare ghost. |
| `static/style.css` | Design (palette B2). |
| `src/build.py` | Page generator. Settings at the top: `ADS_ENABLED`, `ADSENSE_CLIENT`, `CONTACT_EMAIL`. |
| `src/geo.py` | llms.txt, robots.txt and the JSON-LD for the tools, the publisher and the brand table. Generated from the data. |
| `tests/test_site.py` | Checks that block publishing. |
| `.github/workflows/publish.yml` | On every push to `main`: build, test, publish to GitHub Pages, ping IndexNow. |
| `data/lastmod.json` | Fingerprint and date per page for the sitemap `<lastmod>`. Commit it after building. |

## Publishing

GitHub Pages, same as the calendar sites. Settings › Pages › Source: GitHub Actions; custom domain bedsizer.com.
DNS lives in Vercel: 4 A + 4 AAAA records to GitHub Pages and `www` CNAME `davarooo.github.io`.

## Before launch

- [x] Contact email set (same as the calendar sites).
- [x] Submit `https://bedsizer.com/sitemap.xml` in Search Console and Bing Webmaster Tools.
- [x] `ADSENSE_CLIENT`, ads.txt and the verification tag (Dec 19, 2026).
- [ ] After AdSense approval: the real slot ids in `ad()` and `ADS_ENABLED = True`.

## Tool links

`?bed=king&w=10.5&l=12&vs=queen&frame=4x8` opens the first tool on any page with that setup (room in feet, frame in inches added to width x length). The "Copy a link" button makes these.
