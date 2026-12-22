"""Checks that block publishing. Run: python -m pytest -q"""
import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
sys.path.insert(0, str(ROOT / "src"))
import build  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def site():
    build.build()
    return DIST


def pages():
    return sorted(DIST.rglob("index.html"))


# ---------------------------------------------------------------- data

EXPECTED = {  # inches, checked against the sources listed in data/beds.json
    "twin": (38, 75), "twin-xl": (38, 80), "full": (54, 75), "full-xl": (54, 80), "queen": (60, 80),
    "olympic-queen": (66, 80), "king": (76, 80), "california-king": (72, 84), "wyoming-king": (84, 84),
    "texas-king": (80, 98), "alaskan-king": (108, 108), "crib": (27.25, 51.625),
}


@pytest.mark.parametrize("bid,size", EXPECTED.items())
def test_known_dimensions(bid, size):
    b = build.BY_ID[bid]
    assert (b["w"], b["l"]) == size


def test_every_bed_has_a_source():
    for b in build.BEDS:
        assert b["source"] in build.SOURCES, b["id"]


def test_comparisons_reference_real_beds_and_are_unique():
    seen = set()
    for a, b in build.DATA["comparisons"]:
        assert a in build.BY_ID and b in build.BY_ID and a != b
        key = tuple(sorted((a, b)))
        assert key not in seen, key
        seen.add(key)


def test_fit_rule():
    q = build.BY_ID["queen"]
    assert build.fit(q, 10, 12)[2] == "good"      # 30 in each side, 60 in at the foot
    assert build.fit(build.BY_ID["king"], 10, 12)[2] == "tight"
    assert build.fit(build.BY_ID["alaskan-king"], 8, 10)[2] == "no"


# ---------------------------------------------------------------- pages

class Collector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.ids, self.titles, self.h1 = [], [], [], 0
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "h1":
            self.h1 += 1
        if tag == "title":
            self._in_title = True

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, d):
        if self._in_title:
            self.titles.append(d)


def parse(p):
    c = Collector()
    c.feed(p.read_text(encoding="utf-8"))
    return c


def test_page_count():
    assert len(pages()) >= 50


def test_no_unfilled_placeholders():
    for p in pages() + [DIST / "404.html"]:
        t = p.read_text(encoding="utf-8")
        assert "{{SVG:" not in t, p
        assert "None" not in re.sub(r"<script.*?</script>", "", t, flags=re.S), p


def test_one_h1_and_unique_titles():
    titles = {}
    for p in pages():
        c = parse(p)
        assert c.h1 == 1, p
        title = "".join(c.titles)
        assert title and title not in titles, (p, titles.get(title))
        titles[title] = p
        assert len(title) <= 75, (title, len(title))


def test_unique_ids_per_page():
    for p in pages():
        ids = parse(p).ids
        dup = {i for i in ids if ids.count(i) > 1}
        assert not dup, (p, dup)


def test_internal_links_resolve():
    for p in pages():
        for href in parse(p).links:
            if href.startswith("/") and not href.startswith("//"):
                path = href.split("#")[0].split("?")[0]
                target = DIST / path.strip("/") / "index.html" if path.endswith("/") else DIST / path.strip("/")
                if path == "/":
                    target = DIST / "index.html"
                assert target.exists(), (p, href)


def test_sitemap_matches_pages():
    xml = (DIST / "sitemap.xml").read_text()
    locs = re.findall(r"<loc>https://bedsizer.com(.*?)</loc>", xml)
    assert len(locs) == len(pages())
    for loc in locs:
        f = DIST / loc.strip("/") / "index.html" if loc != "/" else DIST / "index.html"
        assert f.exists(), loc


def test_every_page_has_canonical_and_description():
    for p in pages():
        t = p.read_text(encoding="utf-8")
        assert '<link rel="canonical" href="https://bedsizer.com/' in t, p
        m = re.search(r'<meta name="description" content="([^"]+)"', t)
        assert m and 50 <= len(m.group(1)) <= 200, (p, m and len(m.group(1)))


# ---------------------------------------------------------------- drawings

def test_drawing_is_to_scale():
    """The bed rectangle in the room SVG must be exactly the mattress size in inches."""
    spec = {"t": {"kind": "room", "id": "t", "roomW": 10, "roomL": 12, "unit": "in", "nightstands": False, "person": False,
                  "bed": {"id": "queen", "name": "Queen", "w": 60, "l": 80}}}
    out = subprocess.run(["node", str(ROOT / "src" / "render.js")], input=json.dumps(spec),
                         capture_output=True, text=True, check=True)
    svg = json.loads(out.stdout)["t"]
    assert 'x="30" y="4" width="60" height="80"' in svg     # centered on a 120 in wall
    assert ">30 in<" in svg and ">60 in<" in svg             # side and foot labels


def test_static_svg_present_on_tool_pages():
    for rel in ["index.html", "bed-sizes/queen/index.html", "compare/queen-vs-king/index.html", "rooms/10x12-bedroom/index.html"]:
        t = (DIST / rel).read_text(encoding="utf-8")
        assert '<div class="tool-drawing"><svg' in t, rel


def test_editorial_pages_exist_and_numbers_match():
    from editorial import EDITORIAL
    for slug in EDITORIAL:
        path = DIST / "bed-sizes" / slug[4:] if slug.startswith("bed:") else DIST / "compare" / slug
        assert (path / "index.html").exists(), slug
        assert "{room}" not in (path / "index.html").read_text(), slug
    q, k = build.BY_ID["queen"], build.BY_ID["king"]
    assert k["w"] - q["w"] == 16 and k["l"] == q["l"] == 80
    f = build.BY_ID["full"]
    assert (q["w"] - f["w"], q["l"] - f["l"]) == (6, 5) and f["w"] / 2 == 27
    c = build.BY_ID["california-king"]
    assert (k["w"] - c["w"], c["l"] - k["l"]) == (4, 4) and k["w"] * k["l"] == 6080 and c["w"] * c["l"] == 6048
    t, x = build.BY_ID["twin"], build.BY_ID["twin-xl"]
    assert x["l"] - t["l"] == 5 and 2 * x["w"] == k["w"] and x["l"] == k["l"]
    assert build.fit(k, 10, 12)[0] == 22 and build.fit(q, 10, 12)[0] == 30
    assert build.fit(f, 10, 10)[0] == 33


def test_comparison_sentences_read_naturally():
    B = build.BY_ID
    assert build.diff_sentence(B["queen"], B["king"]) == "A King is 16 in wider than a Queen and the same length."
    assert build.diff_sentence(B["twin"], B["twin-xl"]) == "A Twin XL is 5 in longer than a Twin and the same width."
    assert build.diff_sentence(B["full"], B["queen"]) == "A Queen is 6 in wider and 5 in longer than a Full."
    for p in pages():
        assert "the same length than" not in p.read_text() and "the same width and" not in p.read_text(), p


def test_room_claims_in_editorial_follow_the_fit_rule():
    B, f = build.BY_ID, build.fit
    assert build.min_room(B["king"]) == (11, 11) and f(B["king"], 10, 10)[0] == 22
    assert f(B["california-king"], 10, 10)[2] == "good" and f(B["california-king"], 10, 10)[0] == 24
    assert f(B["queen"], 9, 10)[0] == 24 and f(B["queen"], 9, 10)[1] == 36 and f(B["queen"], 10, 10)[0] == 30


def test_assets_are_versioned_so_browsers_reload_them():
    t = (DIST / "index.html").read_text()
    for f in ("style.css", "draw.js", "app.js"):
        assert f'/{f}?v=' in t, f


def test_share_image_on_every_page():
    assert (DIST / "og.png").exists()
    for p in pages():
        assert '<meta property="og:image" content="https://bedsizer.com/og.png">' in p.read_text(), p


def test_brand_data_is_sourced_and_dated():
    import datetime
    datetime.date.fromisoformat(build.BRANDS["checked"])
    for br in build.BRANDS["brands"]:
        assert br["url"].startswith("https://"), br["name"]
        for sz, v in br["sizes"].items():
            assert sz in build.BY_ID and len(v) == 2 and 30 < v[0] < 120 and 70 < v[1] < 120, (br["name"], sz)


def test_room_planner_page():
    html = (DIST / "room-planner" / "index.html").read_text()
    assert "Bedroom layout planner" in html and "/planner.js?v=" in html
    assert 'data-piece="bed"' in html and "FAQPage" in html
    assert 'href="/room-planner/"' in (DIST / "index.html").read_text()


def test_planner_measures_walkways():
    import subprocess, json as _j
    js = ("const P=require(process.argv[1]);const s=P.defaults(144,144,'queen');"
          "const v=P.verdict(s,'in');process.stdout.write(JSON.stringify(v))")
    v = _j.loads(subprocess.run(["node", "-e", js, str(ROOT / "static" / "planner.js")], capture_output=True, text=True, check=True).stdout)
    # Queen 60 in on a slim frame (62 in wide) in a 144 in room: 41 in each side.
    sides = [round(g["gap"]) for g in v["gaps"] if g.get("bedSide") in ("left", "right")]
    assert sides == [41, 41]
    js2 = ("const P=require(process.argv[1]);const s=P.defaults(144,144,'queen');P.add(s,'wardrobe');"
           "process.stdout.write(JSON.stringify(P.analyze(s).problems.length))")
    assert subprocess.run(["node", "-e", js2, str(ROOT / "static" / "planner.js")], capture_output=True, text=True, check=True).stdout == "0"


# ---------------------------------------------------------------- AdSense readiness (dec 2026)

def test_adsense_verification_on_every_page_and_ads_txt():
    pub = build.ADSENSE_CLIENT.replace("ca-", "")
    assert (DIST / "ads.txt").read_text().strip() == f"google.com, {pub}, DIRECT, f08c47fec0942fa0"
    for f in pages():
        h = f.read_text()
        assert f'<meta name="google-adsense-account" content="{build.ADSENSE_CLIENT}">' in h, f
        assert f"adsbygoogle.js?client={build.ADSENSE_CLIENT}" in h, f
        if not build.ADS_ENABLED:
            assert "<ins class=\"adsbygoogle\"" not in h, f"ad slot shown before approval: {f}"


def test_sitemap_lastmod_is_a_real_date_for_every_url():
    xml = (DIST / "sitemap.xml").read_text()
    urls = re.findall(r"<url><loc>[^<]+</loc><lastmod>(\d{4}-\d{2}-\d{2})</lastmod></url>", xml)
    assert len(urls) == len(pages())
    stored = json.loads(build.LASTMOD.read_text())
    assert set(stored) == set(re.findall(r"<loc>https://bedsizer.com(.*?)</loc>", xml))


def test_room_pages_have_a_computed_furniture_layout():
    for w, l in build.ROOMS:
        h = (DIST / "rooms" / f"{w}x{l}-bedroom" / "index.html").read_text()
        assert f"Furnishing" in h and "/room-planner/?plan=" in h, (w, l)
        plan = re.search(r'/room-planner/\?plan=([A-Za-z0-9+/=]+)', h).group(1)
        import base64
        s = json.loads(base64.b64decode(plan))
        assert s["W"] == w * 12 and s["L"] == l * 12 and s["items"], (w, l)


def test_size_pages_link_to_their_frame_page():
    for bid in build.FRAME_SIZES:
        h = (DIST / "bed-sizes" / bid / "index.html").read_text()
        assert f'href="/bed-frame-sizes/{bid}/"' in h, bid


def test_trust_pages_have_substance():
    for slug, minimum in (("about", 250), ("how-we-measure", 400)):
        h = (DIST / slug / "index.html").read_text()
        body = re.sub(r"<script[\s\S]*?</script>|<(nav|footer|header)[\s\S]*?</\1>|<[^>]+>", " ", h)
        assert len(body.split()) >= minimum, (slug, len(body.split()))


def test_dimensions_lookup_page_lists_every_size():
    h = (DIST / "mattress-size-by-dimensions" / "index.html").read_text()
    for b in build.BEDS:
        assert f'href="/bed-sizes/{b["id"]}/"' in h, b["id"]
    assert "76 × 80 in is a <b>King</b>" in h


def test_pillow_and_headboard_pages_have_scale_drawings_sources_and_links():
    p = (DIST / "pillow-sizes" / "index.html").read_text()
    h = (DIST / "headboard-sizes" / "index.html").read_text()
    assert "data-ps" in p and p.count('class="ps-pil"') == 3 and "Two queen pillows" in p and "King: 3 × standard" in p
    assert "20 × 36 in" in p and "sleepfoundation.org" in p
    assert "data-hs" in h and "62 in headboard" in h and "62–64 in" in h and "casper.com" in h and "saatva.com" in h
    sm = (DIST / "sitemap.xml").read_text()
    assert "/pillow-sizes/" in sm and "/headboard-sizes/" in sm
    q = (DIST / "bed-sizes" / "queen" / "index.html").read_text()
    assert 'href="/pillow-sizes/"' in q and 'href="/headboard-sizes/"' in q


def test_pillow_counts_fit_the_mattress():
    P = {x[0]: x for x in build.PILLOWS}
    for bid, pid, n in build.PILLOW_BEDS:
        # pillows may overlap a little but never run more than 3 in past the mattress
        assert n * P[pid][3] <= build.BY_ID[bid]["w"] + 3, (bid, pid)


@pytest.mark.parametrize("path,needle,src", [
    ("bunk-bed-sizes", "at least 5 in above the mattress", "cpsc.gov"),
    ("rv-mattress-sizes", "60 × 75 in", "sleepfoundation.org"),
    ("murphy-bed-dimensions", "85–87 in", "amerisleep.com"),
    ("bed-height", "about 25 in", "casper.com"),
])
def test_special_bed_pages_have_drawings_answer_and_source(path, needle, src):
    h = (DIST / path / "index.html").read_text()
    assert "<svg" in h and needle in h and src in h
    assert f"/{path}/" in (DIST / "sitemap.xml").read_text()
    assert f'href="/{path}/"' in (DIST / "bed-sizes" / "index.html").read_text()


def test_crib_page_explains_the_federal_rule():
    h = (DIST / "bed-sizes" / "crib" / "index.html").read_text()
    assert "1⅜ in" in h and "govinfo.gov" in h


def test_plan_download_buttons_on_tool_and_planner():
    for path in ("index.html", "room-planner/index.html", "rooms/10x12-bedroom/index.html"):
        h = (DIST / path).read_text()
        assert 'data-dl="png"' in h and 'data-dl="print"' in h, path
    assert "data-dl" in (DIST / "app.js").read_text()


def test_pinterest_domain_verification_on_home():
    assert 'name="p:domain_verify"' in (DIST / "index.html").read_text()


def test_guides_hub_and_menu():
    home = (DIST / "index.html").read_text()
    hub = (DIST / "guides" / "index.html").read_text()
    assert 'href="/guides/">Guides</a>' in home and 'class="guide-grid"' in home
    for path in ["/bunk-bed-sizes/", "/rv-mattress-sizes/", "/murphy-bed-dimensions/", "/bed-height/", "/pillow-sizes/", "/headboard-sizes/", "/room-planner/"]:
        assert f'href="{path}"' in hub
    assert "https://bedsizer.com/guides/" in (DIST / "sitemap.xml").read_text()


def test_bunk_scene_checks_ceiling_and_guardrail():
    h = (DIST / "bunk-bed-sizes" / "index.html").read_text()
    assert "data-bs" in h and "38 in to ceiling" in h and "Rail +6 in" in h
    head, rail, low, _, _ = build.bs_geom(38, 38, 84, 6)
    assert (head, rail, low) == (26, 6, 31)
    assert build.bs_verdicts(26, 6)[0][0] == "no" and build.bs_verdicts(38, 4)[1][0] == "no"


def test_headboard_scene_flags_wrong_widths():
    assert build.hs_verdict((62 - 60) / 2)[0] == "good"
    assert build.hs_verdict((62 - 54) / 2)[0] == "tight"
    assert build.hs_verdict((80 - 60) / 2)[0] == "no" and build.hs_verdict((74 - 76) / 2)[0] == "no"


def test_height_scene_runs_the_knee_test():
    h = (DIST / "bed-height" / "index.html").read_text()
    assert "data-ht" in h and "26 in from the floor" in h
    top, seat, pop, *_ = build.ht_calc(14, 12, 68)
    assert build.ht_verdict(seat - pop)[0] == "good"
    top, seat, pop, *_ = build.ht_calc(7, 8, 72)
    assert build.ht_verdict(seat - pop)[0] in ("tight", "no")


def test_murphy_scene_checks_the_walkway():
    h = (DIST / "murphy-bed-dimensions" / "index.html").read_text()
    assert "data-mb" in h and "87 in from the wall" in h and "33 in walkway" in h
    assert build.mb_verdict(120 - 87)[0] == "good" and build.mb_verdict(108 - 87)[0] == "no"
    assert build.mb_verdict(111 - 87)[0] == "tight"
