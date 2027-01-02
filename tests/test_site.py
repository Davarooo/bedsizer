"""Checks that block publishing. Run: python -m pytest -q"""
import html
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
    assert build.min_room(B["king"]) == (10, 11) and f(B["king"], 11, 10)[0] == 28 and f(B["king"], 10, 10)[0] == 22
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


def test_room_pages_have_scale_plans_that_match_their_drawings():
    import base64
    import html as H
    for w, l in build.ROOMS:
        h = (DIST / "rooms" / f"{w}x{l}-bedroom" / "index.html").read_text()
        plans = re.findall(r'/room-planner/\?plan=([A-Za-z0-9+/=]+)', h)
        imgs = re.findall(r'src="(/plans/[^"]+\.svg)"', h)
        assert len(plans) == len(imgs) == len(set(imgs)) >= 3, (w, l, imgs)
        assert f"<title>{w}x{l} Bedroom Layout: {len(plans)} Plans" in h
        for plan, img in zip(plans, imgs):
            s = json.loads(base64.b64decode(H.unescape(plan)))
            assert sorted((s["W"], s["L"])) == sorted((w * 12, l * 12)), (w, l)
            assert f"-{s['bed']}-" in img
            svg = (DIST / img.strip("/")).read_text()
            assert svg.startswith("<svg xmlns=") and "NaN" not in svg


def test_room_plans_never_overlap_and_say_when_they_are_tight():
    for w, l in build.ROOMS:
        h = (DIST / "rooms" / f"{w}x{l}-bedroom" / "index.html").read_text()
        plans = build.room_plans(w, l)
        assert all(p["v"]["level"] != "no" for p in plans), (w, l)
        assert h.count("Tight: at least one walkway") == sum(p["v"]["level"] == "tight" for p in plans)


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


# ---------------------------------------------------------------- sizes outside the US (dec 2026)

INTL_EXPECTED = {  # cm, checked against the retailers listed in data/international.json
    "uk-single": [90, 190], "uk-small-double": [120, 190], "uk-double": [135, 190], "uk-king": [150, 200], "uk-super-king": [180, 200],
    "uk-emperor": [200, 200], "eu-90": [90, 200], "eu-140": [140, 200], "eu-160": [160, 200], "eu-180": [180, 200],
    "au-single": [92, 188], "au-king-single": [107, 203], "au-double": [138, 188], "au-queen": [153, 203], "au-king": [183, 203], "au-super-king": [203, 203],
}
INTL_PATHS = [g[0] for g in build.INTL_GUIDES]


def intl_html(path):
    return (DIST / path.strip("/") / "index.html").read_text(encoding="utf-8")


@pytest.mark.parametrize("bid,cm", INTL_EXPECTED.items())
def test_international_dimensions(bid, cm):
    b = build.INTL_BY_ID[bid]
    assert b["cm"] == cm and abs(b["w"] * 2.54 - cm[0]) < 0.02 and abs(b["l"] * 2.54 - cm[1]) < 0.02


def test_international_data_is_sourced_and_never_clashes_with_us_ids():
    assert not set(build.INTL_BY_ID) & set(build.BY_ID)
    for r in build.INTL["regions"]:
        assert r["sources"] and all(build.INTL["sources"][s][1].startswith("https://") for s in r["sources"]), r["id"]
        assert all(b["us"] in build.US_CMP for b in r["sizes"])


def test_closest_us_size_is_never_beaten_by_another():
    for b in build.INTL_BY_ID.values():
        gap = lambda u: abs(b["w"] - build.BY_ID[u]["w"]) + abs(b["l"] - build.BY_ID[u]["l"])
        assert gap(b["us"]) <= min(map(gap, build.US_CMP)) + 0.1, b["id"]  # 0.1: a 180 or 183 cm king ties with the California king


def test_sheet_verdicts():
    run = build.intl_run()
    v = {i: run[i]["w"]["sheet"]["level"] for i in build.INTL_BY_ID}
    assert v["uk-super-king"] == "tight" and v["uk-king"] == v["uk-double"] == v["au-queen"] == "good"
    assert v["eu-160"] == v["eu-140"] == v["uk-emperor"] == v["au-king-single"] == "no"
    assert all(v[f"ikea-{s}"] == "good" for s in ("twin", "full", "queen", "king"))


def test_comparator_drawing_is_to_scale():
    s = build.intl_run()["uk-super-king"]["svg"]
    assert 'data-us x="37" y="21" width="76" height="80"' in s
    assert 'width="70.87" height="78.74"' in s


@pytest.mark.parametrize("path,needle", [
    ("/super-king-size/", "180 × 200 cm"), ("/bed-sizes-in-cm/", "152 × 203 cm"), ("/uk-bed-sizes/", "150 × 200 cm"),
    ("/european-bed-sizes/", "160 × 200 cm"), ("/australian-bed-sizes/", "107 × 203 cm"), ("/ikea-bed-sizes/", "59⅞ × 79½ in")])
def test_international_pages(path, needle):
    h = intl_html(path)
    assert needle in h and 'data-intl' in h and "FAQPage" in h and "<h2>Sources</h2>" in h and h.index("/draw.js?v=") < h.index("/intl.js?v=") and "/intl.css?v=" in h
    assert f'href="{path}"' in (DIST / "bed-sizes" / "index.html").read_text() and f'href="{path}"' in (DIST / "guides" / "index.html").read_text()
    for other in INTL_PATHS:
        assert other == path or f'href="{other}"' in h, (path, other)


def test_claims_written_in_the_international_pages():
    I, B, inch = build.INTL_BY_ID, build.BY_ID, lambda a, b, k: abs(a[k] - b[k])
    sk, k, ck = I["uk-super-king"], B["king"], B["california-king"]
    assert sk["w"] * sk["l"] < k["w"] * k["l"] and round(inch(sk, k, "w")) == 5 and round(inch(sk, k, "l")) == 1
    assert round(inch(ck, sk, "l")) == 5 and I["au-super-king"]["w"] > k["w"]
    assert round(k["w"] * 2.54) - 180 == 13 and round(k["l"] * 2.54) - 200 == 3
    assert round(inch(I["eu-160"], B["queen"], "w")) == 3 and 3.5 < inch(I["eu-140"], B["full"], "l") < 4
    assert round(inch(I["au-king"], k, "w")) == 4 and round(inch(I["au-king"], ck, "l")) == 4 and inch(I["au-king"], ck, "w") < 0.1
    assert max(inch(I["au-queen"], B["queen"], "w"), inch(I["au-queen"], B["queen"], "l")) < 0.25
    assert round(I["au-king-single"]["w"] - B["twin-xl"]["w"]) == 4 and round(I["uk-emperor"]["w"] - k["w"]) == 3
    for s in ("twin", "full", "queen", "king"):
        assert inch(I["ikea-" + s], B[s], "w") < 1 and inch(I["ikea-" + s], B[s], "l") < 1
    for d in ("w", "l"):
        assert inch(I["uk-double"], B["full"], d) < 1


def test_metric_lookup():
    js = ("const I=require(process.argv[1]);const A=JSON.parse(process.argv[2]);const f=(w,l,u)=>{const k=u==='cm'?2.54:1;return I.answer(w/k,l/k,u,A)};"
          "process.stdout.write(JSON.stringify([f(180,200,'cm'),f(200,180,'cm'),f(76,80,'in'),f(170,195,'cm'),f(5,5,'cm')]))")
    out = json.loads(subprocess.run(["node", "-e", js, str(ROOT / "static" / "intl.js"), json.dumps(build.intl_data())], capture_output=True, text=True, check=True).stdout)
    assert "UK Super King" in out[0] and "European 180 × 200" in out[0] and out[0] == out[1]
    assert "US King" in out[2] and "IKEA King" in out[2] and "closest" not in out[2]
    assert "not a standard size" in out[3] and "Check the numbers" in out[4]


# ---------------------------------------------------------------- internal links

def main_links(path):
    """Links in the page's own content, without the menu and footer that every page repeats."""
    h = (DIST / path.strip("/") / "index.html").read_text()
    h = re.sub(r"<(header|footer|nav|script)\b[\s\S]*?</\1>", "", h)
    return {x.split("#")[0].split("?")[0] for x in re.findall(r'href="(/[^"]*)"', h)}


def test_comparisons_link_to_their_sizes_and_to_each_other():
    for ids in [*build.DATA["comparisons"], *build.TRIOS]:
        links = main_links(f"/compare/{'-vs-'.join(ids)}/")
        assert {f"/bed-sizes/{i}/" for i in ids} <= links, ids
        assert f"/compare/{'-vs-'.join(ids)}/" not in links, ids
        assert len([x for x in links if x.startswith("/compare/") and x != "/compare/"]) >= 2, ids


def test_every_content_page_has_links_from_other_pages():
    """At least three other pages link to it from their own content, so it is never reachable only from a hub."""
    skip = {"/", "/about/", "/contact/", "/privacy/", "/terms/", "/how-we-measure/", "/guides/", "/compare/"}  # in the menu or footer
    paths = ["/" + str(p.parent.relative_to(DIST)).strip(".") + "/" for p in pages()]
    paths = [p.replace("//", "/") for p in paths]
    inbound = {p: 0 for p in paths}
    for p in paths:
        for x in main_links(p) - {p}:
            if x in inbound:
                inbound[x] += 1
    assert not {p: n for p, n in inbound.items() if n < 3 and p not in skip}


def test_rooms_named_on_size_pages_follow_the_fit_rule():
    for b in build.BEDS:
        h = build.rooms_for(b)
        good, _, tight = h.partition("tight squeeze")
        for part, level in ((good, "good"), (tight, "tight")):
            for w, l in re.findall(r"/rooms/(\d+)x(\d+)-bedroom/", part):
                assert build.best_wall(b, int(w), int(l))[2] == level, (b["id"], w, l)


def test_home_and_planner_link_to_every_room_page():
    rooms = {f"/rooms/{w}x{l}-bedroom/" for w, l in build.ROOMS}
    assert rooms <= main_links("/") and rooms <= main_links("/room-planner/")


def test_articles_before_size_names():
    """"an Alaskan King", "an RV Short Queen": also in the alt text of the drawings."""
    for p in pages():
        m = re.search(r"\b[Aa] (Alaskan|Olympic|RV |IKEA)", p.read_text())
        assert not m, (p, m and m.group(0))


def test_descriptions_fit_a_search_result():
    for p in pages():
        d = html.unescape(re.search(r'<meta name="description" content="([^"]+)"', p.read_text()).group(1))
        assert len(d) <= 160, (p, len(d))


def test_ikea_figures_agree_between_pages():
    ikea = next(b for b in build.BRANDS["brands"] if b["name"] == "IKEA")["sizes"]
    for size, (w, l) in ikea.items():
        b = build.INTL_BY_ID["ikea-" + size]
        assert abs(b["w"] - w) <= 0.5 and abs(b["l"] - l) <= 0.5, size


def test_css_or_js_edits_do_not_change_page_dates():
    assert build.fingerprint('<link href="/style.css?v=11111111">') == build.fingerprint('<link href="/style.css?v=22222222">')


# ---------------------------------------------------------------- llms.txt, robots.txt, JSON-LD and short answers

def ld(path):
    t = (DIST / path / "index.html").read_text(encoding="utf-8")
    return [json.loads(x) for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S)]


def test_llms_txt_links_and_numbers():
    t = (DIST / "llms.txt").read_text(encoding="utf-8")
    assert t.startswith("# bedsizer\n\n> ")
    links = re.findall(r"\]\(https://bedsizer\.com/([^)]*)\)", t)
    assert len(links) > 20
    for p in links:
        assert (DIST / p / "index.html").exists(), p
    for b in build.BEDS:
        assert f"- {b['name']}: {build.fmt(b['w'])} x {build.fmt(b['l'])} in" in t, b["id"]


def test_robots_allows_search_and_ai_bots():
    from urllib.robotparser import RobotFileParser
    t = (DIST / "robots.txt").read_text()
    rp = RobotFileParser()
    rp.parse(t.splitlines())
    for bot in ("OAI-SearchBot", "ChatGPT-User", "PerplexityBot", "Googlebot", "Google-Extended", "ClaudeBot", "Claude-SearchBot", "SomeOtherBot"):
        assert rp.can_fetch(bot, "https://bedsizer.com/bed-sizes/queen/"), bot
    assert "Disallow" not in t and "Sitemap: https://bedsizer.com/sitemap.xml" in t


def test_structured_data():
    assert {x["@type"] for x in ld("")[0]["@graph"]} == {"Organization", "WebSite", "WebApplication"}
    assert {"WebApplication", "FAQPage", "BreadcrumbList"} == {x["@type"] for x in ld("room-planner")}
    data = {x["@type"]: x for x in ld("mattress-sizes-by-brand")}
    assert {"Dataset", "FAQPage", "BreadcrumbList"} == set(data)
    assert data["Dataset"]["dateModified"] == build.BRANDS["checked"] and len(data["Dataset"]["citation"]) == len(build.BRANDS["brands"])


@pytest.mark.parametrize("path", ["", "bed-sizes"] + ["bed-sizes/" + b["id"] for b in build.STANDARD])
def test_short_answers_are_brief_dated_and_filled_in(path):
    t = (DIST / path / "index.html").read_text(encoding="utf-8")
    boxes = re.findall(r'<div class="answer">(.*?)</div>', t, re.S)
    assert len(boxes) == 1
    text = html.unescape(re.sub("<[^>]+>", "", boxes[0])).replace("Short answer.", "").replace("×", "")
    assert 40 <= len(text.split()) <= 60, text
    assert "Last verified " + build.long_date(build.BRANDS["checked"]) in text and "{" not in text and "<" not in text


def test_full_size_claim_matches_the_brand_table():
    sizes = {b["name"]: b["sizes"].get("full") for b in build.BRANDS["brands"]}
    assert [b["name"] for b in build.brands_listing("full")] == ["Purple", "Saatva"]
    assert sizes["Casper"] == [53, 75] and sizes["Tempur-Pedic"] == [53, 74]
    for p in pages():
        assert "54 × 75 in is the most common figure" not in p.read_text(encoding="utf-8"), p


def test_beds_are_tried_against_both_walls():
    k = build.BY_ID["king"]
    assert build.fit(k, 10, 12)[:2] == (22, 60) and build.best_wall(k, 10, 12) == (34, 36, "good", 12)
    assert build.best_bed(10, 12)["id"] == "king" and build.min_room(k) == (10, 11)
    for w, l in build.ROOMS:
        assert build.best_wall(k, w, l)[2] == build.best_wall(k, l, w)[2]


@pytest.mark.parametrize("w,l", [tuple(r) for r in build.ROOMS])
def test_room_pages_answer_the_king_question(w, l):
    t = (DIST / "rooms" / f"{w}x{l}-bedroom" / "index.html").read_text(encoding="utf-8")
    faq = next(x for x in ld(f"rooms/{w}x{l}-bedroom") if x["@type"] == "FAQPage")["mainEntity"]
    assert faq[0]["name"].startswith("Will a king bed fit in") and html.escape(faq[0]["acceptedAnswer"]["text"]) in t
    lvl = build.best_wall(build.BY_ID["king"], w, l)[2]
    assert faq[0]["acceptedAnswer"]["text"].startswith({"good": "Yes, comfortably", "tight": "Only just", "no": "Not really"}[lvl])
