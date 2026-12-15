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
| `tests/test_site.py` | Checks that block publishing. |
| `.github/workflows/publish.yml` | On every push to `main`: build, test, publish to Cloudflare Pages. |

## Publishing

The workflow publishes only when the repo has the secret `CLOUDFLARE_API_TOKEN` (Cloudflare Pages: Edit). The account id is in the workflow file.
Without them it still builds and tests, and skips the publish step.

## Before launch

- [ ] Set `CONTACT_EMAIL` in `src/build.py`.
- [ ] Create the Cloudflare Pages project `bedsizer` and add the two secrets.
- [ ] Point bedsizer.com to Cloudflare Pages. If DNS moves away from Vercel, copy the Search Console TXT record first.
- [ ] Submit `https://bedsizer.com/sitemap.xml` in Search Console and Bing Webmaster Tools.
- [ ] After AdSense approval: set `ADSENSE_CLIENT`, the real slot ids, and `ADS_ENABLED = True`.
