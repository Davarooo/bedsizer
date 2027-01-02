"""Static site generator for bedsizer.com.

python src/build.py  ->  dist/

Every drawing is produced by static/draw.js (run through Node) so the HTML that
search engines and no-JS visitors see is the same picture the live tool draws.
"""
import html
import base64
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import geo  # noqa: E402
from editorial import EDITORIAL, TRIOS  # noqa: E402
from editorial_more import COMPARE_MORE, ROOM_NOTES, FRAME_NOTES  # noqa: E402
EDITORIAL = {**COMPARE_MORE, **EDITORIAL}

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
SITE = "https://bedsizer.com"
NAME = "bedsizer"
ADS_ENABLED = False          # turn on after AdSense approval; slots keep their size either way
ADSENSE_CLIENT = "ca-pub-1997024368338369"
PINTEREST_META = '<meta name="p:domain_verify" content="0340618c513fd910e8429e32921cc6ff"/>'  # same Pinterest business account as the calendar sites  # same publisher as the calendar sites; the head tag lets AdSense verify the site
ADS_TXT = "google.com, pub-1997024368338369, DIRECT, f08c47fec0942fa0\n"
CONTACT_EMAIL = "calendars261@gmail.com"
YEAR = 2026
REVIEWED = "December 23, 2026"  # date How we measure was last checked against the sources
CF_BEACON = "9e7a45b17c0d4aa59f3e25e243a7d741"  # Cloudflare Web Analytics (public token)

DATA = json.loads((ROOT / "data" / "beds.json").read_text(encoding="utf-8"))
BEDS = DATA["beds"]
BY_ID = {b["id"]: b for b in BEDS}
BRANDS = json.loads((ROOT / "data" / "brands.json").read_text(encoding="utf-8"))
SOURCES = DATA["sources"]
STANDARD = [b for b in BEDS if b["group"] == "standard"]
INTL = json.loads((ROOT / "data" / "international.json").read_text(encoding="utf-8"))
for _r in INTL["regions"]:  # one shape for every size: w and l in inches, like the US beds
    for _b in _r["sizes"]:
        _b["r"], _b["group"] = _r["id"], "intl"
        _b["w"], _b["l"] = [round(n / 2.54, 4) for n in _b["cm"]] if "cm" in _b else _b["in"]
REGIONS = {r["id"]: r for r in INTL["regions"]}
INTL_BY_ID = {b["id"]: b for r in INTL["regions"] for b in r["sizes"]}
ROOMS = sorted(DATA["rooms"], key=lambda r: (r[0] * r[1], r[0]))

e = html.escape


def fmt(n):
    return ("%g" % n) if n != int(n) else str(int(n))


def inches(n):
    return f'<span data-len="{n}">{fmt(round(n, 2)) if n % 1 else int(n)} in</span>'


def cm(n):
    """Whole centimeters, halves up, like the browser: 75 in = 190.5 cm = 191."""
    return int(n * 2.54 + 0.5)


def dims(b):
    return f'<span data-dims="{b["w"]}x{b["l"]}">{fmt(b["w"])} in × {fmt(b["l"])} in</span>'


def area(b):
    return f'<span data-area="{b["w"]}x{b["l"]}">{b["w"] * b["l"] / 144:.1f} sq ft</span>'


def ft_in(n):
    f, i = divmod(round(n), 12)
    return f"{f} ft {i} in" if i else f"{f} ft"


def fit(b, w, l):
    W, L = w * 12, l * 12
    side, foot = (W - b["w"]) / 2, L - 4 - b["l"]
    level = "good"
    if side < 12 or foot < 18:  # nobody can walk past: counts as not fitting
        level = "no"
    elif side < 24 or foot < 30:
        level = "tight"
    return side, foot, level


VERDICT = {"good": "Fits comfortably", "tight": "Tight squeeze", "no": "Won't fit"}


RANK = {"no": 0, "tight": 1, "good": 2}


def best_wall(b, w, l):
    """(side, foot, level, wall): the bed against whichever wall leaves more comfortable space. A tie keeps the first wall."""
    a, c = fit(b, w, l), fit(b, l, w)
    return (*c, l) if RANK[c[2]] > RANK[a[2]] else (*a, w)


def oriented(b, w, l):
    """Room as the drawing tool needs it: headboard wall first."""
    return (l, w) if best_wall(b, w, l)[3] != w else (w, l)


def min_room(b):
    for w, l in ROOMS:
        if best_wall(b, w, l)[2] == "good":
            return w, l
    return None


def wall_note(b, w, l):
    """Says which wall, only when the bed has to go on the longer one."""
    wall = best_wall(b, w, l)[3]
    return f" with the headboard on the {wall} ft wall" if wall != w else ""


def room_text(b):
    w, l = min_room(b)
    return f"{w} × {l} ft{wall_note(b, w, l)}"


def an(word):
    return ("an " if word[:1].lower() in "aeiou" or word.startswith("RV") else "a ") + word


def An(word):
    w = an(word)
    return w[0].upper() + w[1:]


def long_date(iso):
    from datetime import date
    d = date.fromisoformat(iso)
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def brands_listing(bid):
    """Brands that publish exactly our figure. IKEA is left out: its table entry is rounded."""
    b = BY_ID[bid]
    return [x for x in BRANDS["brands"] if x["name"] != "IKEA" and x["sizes"].get(bid) == [b["w"], b["l"]]]


def answer_box(text, bid=None):
    """Short factual answer under the title. {room} and {brands} come from the data; the date is when the brand pages were last checked."""
    out = e(text)
    if bid:
        links = [f'<a href="{e(x["url"])}" rel="nofollow">{e(x["name"])}</a>' for x in brands_listing(bid)]
        out = out.replace("{room}", room_text(BY_ID[bid])).replace("{brands}", join_and(links))
    return f'<div class="answer"><b>Short answer.</b> {out} Last verified {long_date(BRANDS["checked"])}.</div>'


def pair_slug(a, b):
    return f"{a}-vs-{b}"


def drawing_js_beds(extra=()):
    return json.dumps([{"id": b["id"], "name": b["name"], "w": b["w"], "l": b["l"], "group": b["group"],
                        "split": b["id"] == "split-king"} for b in [*BEDS, *extra]], separators=(",", ":"))


class Page:
    def __init__(self, path, title, desc, body, crumbs=None, schema=None, head="", beds=(), tail=""):
        self.path, self.title, self.desc, self.body = path, title, desc, body
        self.crumbs, self.schema = crumbs or [], schema
        self.head, self.beds, self.tail = head, beds, tail  # extra <head> tags; beds from abroad for the room tool; scripts that need draw.js loaded first


SPECS = {}


def svg(key, spec):
    SPECS[key] = spec
    return "{{SVG:" + key + "}}"


def jsbed(b):
    return {"id": b["id"], "name": b["name"], "w": b["w"], "l": b["l"], "split": b["id"] == "split-king"}


def tool(key, bed, room_w, room_l, ghost="none", heading="h2", frame="0x0", only=None):
    """The interactive room planner, rendered statically and enhanced by app.js.
    only: ids for the mattress buttons (US or international) instead of the standard US row."""
    look = {**{i: {**b, "name": intl_named(b)} for i, b in INTL_BY_ID.items()}, **BY_ID}
    btns = [look[i] for i in only] if only else list(STANDARD)
    if bed not in [b["id"] for b in btns]:
        btns.append(look[bed])
    if ghost != "none" and ghost not in [b["id"] for b in btns]:
        btns.append(look[ghost])
    cfg = json.dumps({"bed": bed, "ghost": ghost, "roomW": room_w, "roomL": room_l, "frame": frame})
    b = look[bed]
    side, foot, level = fit(b, room_w, room_l)
    line = ((f"{An(b['name'])} is bigger than this room." if side < 0 or foot < 0 else
             f"{An(b['name'])} leaves only {round(max(0, min(side, foot)))} in to walk past: too tight to use.") if level == "no" else
            f"{An(b['name'])} leaves {round(side)} in on each side and {round(foot)} in at the foot.")
    bed_buttons = "".join(
        f'<button type="button" data-bed="{x["id"]}" aria-pressed="{"true" if x["id"] == bed else "false"}" '
        f'style="--g:{x["w"]}"><span>{e(x["name"].replace("California King", "Cal King").replace("Super King (UK)", "UK Super").replace("Super King (Australia)", "AU Super"))}</span>'
        f'<span data-len="{x["w"]}">{fmt(x["w"] if x["id"] in BY_ID else round(x["w"]))} in</span></button>' for x in btns)
    ghost_opts = '<option value="none">Nothing</option>' + "".join(
        f'<option value="{x["id"]}"{" selected" if x["id"] == ghost else ""}>{e(x["name"])}</option>' for x in [*BEDS, *(b for b in btns if b["id"] not in BY_ID)])
    presets = "".join(f'<button type="button" data-preset="{w}x{l}" data-room="{w}x{l}">{w}×{l}</button>' for w, l in [[9, 10], [10, 10], [10, 12], [12, 12], [12, 14]])
    drawing = svg(key, {"kind": "room", "id": key, "roomW": room_w, "roomL": room_l, "bed": jsbed(b),
                        "ghost": jsbed(look[ghost]) if ghost != "none" else None,
                        "nightstands": True, "person": True, "unit": "in"})
    return f'''
<div class="tool" id="{key}" data-tool='{cfg}'>
  <div class="tool-controls">
    <div class="needs-js">
      <div class="label" id="{key}-mat">Mattress <span style="text-transform:none;letter-spacing:0">· widths drawn to scale</span></div>
      <div class="beds" role="group" aria-labelledby="{key}-mat">{bed_buttons}</div>
      <p class="more-beds"><a href="/bed-sizes/">All {len(BEDS)} sizes, including oversized and crib</a></p>
    </div>
    <div class="needs-js">
      <div class="steppers">
        <div class="stepper"><div class="label">Room width</div><div class="row">
          <button type="button" data-step="w:-0.5" aria-label="Narrower room">−</button><input class="size-input" data-value="w" inputmode="decimal" aria-label="Room width" value="{room_w} ft">
          <button type="button" data-step="w:0.5" aria-label="Wider room">+</button></div></div>
        <div class="stepper"><div class="label">Room length</div><div class="row">
          <button type="button" data-step="l:-0.5" aria-label="Shorter room">−</button><input class="size-input" data-value="l" inputmode="decimal" aria-label="Room length" value="{room_l} ft">
          <button type="button" data-step="l:0.5" aria-label="Longer room">+</button></div></div>
      </div>
      <p class="hint">Type your exact size (10\' 6", 126 in or 320 cm) or use − and +. The headboard goes against the width wall.</p>
      <div class="presets"><span>Common rooms <span data-unit-label>(ft)</span>:</span> {presets}</div>
    </div>
    <div class="toggles needs-js">
      <button type="button" class="toggle" data-toggle="nightstands" aria-pressed="true"><span class="track" aria-hidden="true"></span><span>Nightstands (<span data-len="20">20 in</span> each)</span></button>
      <button type="button" class="toggle" data-toggle="person" aria-pressed="true"><span class="track" aria-hidden="true"></span><span>Show a <span data-height="69">5′9″</span> person for scale</span></button>
      <label class="ghost-pick"><span>Bed frame</span><span class="select"><select data-frame>
        <option value="0x0">Mattress only</option>
        <option value="2x2">Slim frame, +2 in</option>
        <option value="4x4">Platform bed, +4 in</option>
        <option value="4x8">Head and footboard, +4 × 8 in</option>
      </select></span></label>
      <label class="ghost-pick"><span>Compare with</span><span class="select"><select data-ghost>{ghost_opts}</select></span></label>
      <div class="share-box"><button type="button" class="share" data-share><svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true"><path d="M10 14a5 5 0 0 0 7.07 0l3-3a5 5 0 0 0-7.07-7.07l-1.5 1.5M14 10a5 5 0 0 0-7.07 0l-3 3a5 5 0 0 0 7.07 7.07l1.5-1.5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg><span>Copy a link to this room</span></button>
      <p class="share-note">Opens this page with your mattress, room size, frame and comparison already set. Paste it in a message or a moving checklist.</p>
      <input class="share-url" type="text" readonly aria-label="Link to this room" hidden></div>
      <div class="dl-row"><button type="button" class="ghost-btn" data-dl="png">Download the plan (PNG)</button><button type="button" class="ghost-btn" data-dl="print">Print or save as PDF</button></div>
    </div>
  </div>
  <figure class="tool-figure">
    <div class="drawing-box"><div class="tool-drawing">{drawing}</div></div>
    <figcaption class="verdict-row"><span class="tool-verdict" data-level="{level}">{VERDICT[level]}</span>
      <span class="tool-line">{e(line)}</span></figcaption>
    <p class="fine">Comfortable means 24 in (61 cm) beside the bed and 30 in (76 cm) at the foot, measured past a 4 in (10 cm) headboard. Door swing shown for reference.</p>
  </figure>
</div>'''


def ad(slot):
    if not ADS_ENABLED or not ADSENSE_CLIENT:
        return ""
    return (f'<div class="ad"><ins class="adsbygoogle" style="display:block;width:100%;height:100%" '
            f'data-ad-client="{ADSENSE_CLIENT}" data-ad-slot="{slot}"></ins>'
            '<script>(adsbygoogle=window.adsbygoogle||[]).push({});</script></div>')


def lineup(beds, scale=1.6):
    items = []
    for b in beds:
        items.append(f'<a href="/bed-sizes/{b["id"]}/">'
                     + svg(f"single-{b['id']}-{scale}", {"kind": "single", "bed": jsbed(b), "scale": scale, "selected": False})
                     + f'<strong>{e(b["name"])}</strong><span class="mono">{dims(b)}</span></a>')
    return '<div class="lineup">' + "".join(items) + "</div>"


def pair_card(a, b):
    A, B = BY_ID[a], BY_ID[b]
    return (f'<a class="card" href="/compare/{pair_slug(a, b)}/">'
            + svg(f"pair-{a}-{b}", {"kind": "pair", "a": jsbed(A), "b": jsbed(B), "size": 80})
            + f'<span class="t">{e(A["name"])} vs {e(B["name"])}</span><span class="d">{e(diff_sentence(A, B))}</span>'
              f'<span class="go">See both in a room →</span></a>')


def diff_sentence(A, B):
    dw, dl = B["w"] - A["w"], B["l"] - A["l"]
    if dw == 0 and dl == 0:
        return f"{An(B['name'])} has the same outside size as {an(A['name'])}."
    w = f"{fmt(abs(dw))} in {'wider' if dw > 0 else 'narrower'}" if dw else ""
    l = f"{fmt(abs(dl))} in {'longer' if dl > 0 else 'shorter'}" if dl else ""
    if w and l:
        return f"{An(B['name'])} is {w} and {l} than {an(A['name'])}."
    if w:
        return f"{An(B['name'])} is {w} than {an(A['name'])} and the same length."
    return f"{An(B['name'])} is {l} than {an(A['name'])} and the same width."


def size_table(beds):
    rows = "".join(
        f'<tr><td><a href="/bed-sizes/{b["id"]}/">{e(b["name"])}</a></td><td class="m">{dims(b)}</td>'
        f'<td class="m hide-sm">{ft_in(b["w"])} × {ft_in(b["l"])}</td><td class="m hide-sm">{area(b)}</td><td>{e(b["best"])}</td></tr>'
        for b in beds)
    return ('<div class="table-wrap"><table><thead><tr><th>Size</th><th>Width × length</th><th class="hide-sm">In feet</th>'
            '<th class="hide-sm">Surface</th><th>Good for</th></tr></thead><tbody>' + rows + "</tbody></table></div>")


# ---------------------------------------------------------------- pages

def guides():
    """Every guide page, for the Guides hub, the home page block and the top menu. Drawings reuse draw.js kinds."""
    Q, K, T, C = jsbed(BY_ID["queen"]), jsbed(BY_ID["king"]), jsbed(BY_ID["twin"]), jsbed(BY_ID["crib"])
    g = lambda b: dict(b, id="g-" + b["id"])  # own SVG ids, so the cards can share a page with the size lineup
    bunk = {"key": "g", "upper": {"name": "Twin", "w": 38}, "lower": {"name": "Full", "w": 54}, "ceil": 96, "lowDeck": 10, "upDeck": 52, "mt": 6, "lmt": 8, "guard": 6}
    return [
        ("/room-planner/", "Room planner", "Place the bed, nightstands and dresser in your room and download the plan.",
         {"kind": "room", "id": "g-plan", "roomW": 11, "roomL": 12, "bed": Q, "ghost": None, "nightstands": True, "unit": "in"}),
        ("/mattress-size-by-dimensions/", "What size is my bed?", "Type the numbers from a label or a tape measure and get the size.",
         {"kind": "single", "bed": g(Q), "scale": 1.1, "selected": True}),
        ("/bed-frame-sizes/", "Bed frame sizes", "How much floor a frame really takes, beyond the mattress.",
         {"kind": "pair", "a": g(Q), "b": g(K), "size": 70}),
        ("/sheet-sizes/", "Sheets, comforters and duvets", "Fitted, flat, comforter and duvet sizes for every bed.",
         {"kind": "pillows", "bed": Q, "pillow": {"id": "queen", "name": "Queen", "w": 30, "d": 20}, "n": 2, "scale": 1.3}),
        ("/pillow-sizes/", "Pillow sizes", "Standard, queen, king and euro, and how many fit across each bed.",
         {"kind": "pillows", "bed": K, "pillow": {"id": "king", "name": "King", "w": 36, "d": 20}, "n": 2, "scale": 1.1}),
        ("/headboard-sizes/", "Headboard sizes", "Width and height for twin, full, queen and king.",
         {"kind": "headboard", "bed": Q, "hb": {"w": 62, "h": 28}, "scale": 1.2}),
        ("/bunk-bed-sizes/", "Bunk beds", "Twin over twin, twin over full and the ceiling height you need.",
         {"kind": "bunk", "spec": bunk, "scale": 1.15}),
        ("/murphy-bed-dimensions/", "Murphy beds", "Wall space, depth closed and floor taken when open.",
         {"kind": "murphy", "spec": {"key": "g", "name": "Vertical queen", "h": 88, "d": 16, "p": 86}, "scale": 1.15}),
        ("/bed-height/", "Bed height", "Standard frame and mattress heights, and what suits you.",
         {"kind": "bedside", "spec": {"key": "g", "f": 14, "t": 11}, "scale": 1.5}),
        ("/rv-mattress-sizes/", "RV mattresses", "Short queen, RV king, bunk and three-quarter sizes.",
         {"kind": "single", "bed": g(jsbed(BY_ID["rv-short-queen"])), "scale": 1.1, "selected": False}),
        ("/bed-sizes/crib/", "Crib mattresses", "The federal crib size and the two-finger gap test.",
         {"kind": "single", "bed": g(C), "scale": 1.6, "selected": False}),
        ("/mattress-sizes-by-brand/", "Sizes by brand", "Casper, Purple, Saatva and others, inch by inch.",
         {"kind": "pair", "a": g(T), "b": g(jsbed(BY_ID["twin-xl"])), "size": 70}),
    ] + [(path, t, d, {"kind": "pair", "a": g(abroad(a)), "b": g(jsbed(BY_ID[u])), "size": 70}) for path, t, d, a, u in INTL_GUIDES]


def guide_cards(limit=None):
    items = guides()[:limit] if limit else guides()
    return '<div class="guide-grid">' + "".join(
        f'<a class="guide" href="{path}"><span class="guide-art">{svg("guide-" + path.strip("/").replace("/", "-"), spec)}</span>'
        f'<span class="t">{e(t)}</span><span class="d">{e(d)}</span></a>' for path, t, d, spec in items) + "</div>"


def guides_page():
    body = f'''<section class="wrap" style="padding-top:8px">
  <h1>Bed guides</h1>
  <p class="lead">Everything around the mattress, measured and drawn to scale: frames, bedding, headboards, special beds and a planner for your room.</p>
  {guide_cards()}
</section>'''
    return Page("/guides/", "Bed Guides: Frames, Bedding, Bunk, Murphy and RV Sizes | bedsizer",
                "Every bedsizer guide in one place: bed frames, sheets and pillows, headboards, bunk, murphy and RV beds, bed height and a room planner.",
                body, crumbs=[("Guides", "/guides/")])


def home():
    q, k = BY_ID["queen"], BY_ID["king"]
    n = len(brands_listing("queen"))
    answer = answer_box(f"A queen mattress is {fmt(q['w'])} × {fmt(q['l'])} in and a king is {fmt(k['w'])} × {fmt(k['l'])} in. Leaving 24 in on each side, a queen fits rooms from {room_text(q)} "
                        f"and a king from {room_text(k)}, before adding a frame. Checked against {n} brands, including Casper and Saatva.")
    body = f'''
<section class="wrap" style="padding-top:24px">
  <h1>Will it fit?</h1>
  <p class="lead">Drop any mattress into a room your size and see the floor you'd really have left. Every inch is drawn to scale.</p>
  {tool("home-tool", "queen", 11, 12, "king")}
  {answer}
  <p class="finder-cta"><a href="/rooms/">Not sure which size? Type your room and see every bed that fits →</a></p>
  <p style="max-width:760px;margin:0 0 32px">Common bedrooms, already worked out: {room_links()}.</p>
</section>
<section class="wrap section" style="padding-top:8px">
  <h2>Guides for everything around the bed</h2>
  <p class="sub">Frames, bedding, headboards and special beds, each drawn to scale.</p>
  {guide_cards(8)}
  <p style="margin-top:18px"><a href="/guides/">All guides →</a></p>
</section>
{ad("home-1")}
<section class="section-alt"><div class="wrap section">
  <h2>Every size, side by side</h2>
  <p class="sub">Same scale, headboards lined up. Open any size for its full measurements.</p>
  {lineup(STANDARD, 2.0)}
</div></section>
<section class="wrap section">
  <h2>The comparisons people search for</h2>
  <p class="sub">Both mattresses drawn at the same scale.</p>
  <div class="grid">{"".join(pair_card(a, b) for a, b in DATA["comparisons"][:8])}</div>
  <p style="margin-top:18px"><a href="/compare/">All {len(DATA["comparisons"]) + len(TRIOS)} comparisons</a>, or three at a time: {join_and(map(compare_link, TRIOS))}.</p>
</section>
{ad("home-2")}
<section class="wrap section" style="padding-top:0">
  <h2>US mattress size chart</h2>
  <p class="sub">Standard dimensions. Brands can vary by about an inch, so check the listing before you buy.</p>
  {size_table(STANDARD)}
  <p style="margin-top:18px"><a href="/bed-sizes/">Every size, including oversized kings and crib mattresses</a></p>
  <p>Outside the US: {join_and(f'<a href="{p}">{e(t[0].lower() + t[1:] if t[:2] in ("Su", "Be") else t)}</a>' for p, t, *_ in INTL_GUIDES)}.</p>
</section>'''
    return Page("/", "Bed Size Comparison: Will It Fit Your Room? | bedsizer",
                "Compare every US mattress size to scale and see how much floor space a twin, full, queen or king leaves in your bedroom.",
                body, schema=geo.home_schema(sys.modules[__name__]))


def sizes_hub():
    groups = [("standard", "Standard sizes"), ("uncommon", "Less common sizes"), ("oversized", "Oversized kings"), ("kids", "Baby")]
    parts = []
    for g, title in groups:
        beds = [b for b in BEDS if b["group"] == g]
        parts.append(f'<h2 style="margin:40px 0 16px">{title}</h2>' + size_table(beds))
    sizes = join_and(f"{b['name'] if b['name'][0] == 'C' else bed_lower(b)} ({fmt(b['w'])} × {fmt(b['l'])})" for b in STANDARD)
    answer = answer_box(f"The {len(STANDARD)} standard US mattress sizes, in inches, are {sizes}. No federal rule sets adult sizes, so we check them against "
                        f"{len(BRANDS['brands'])} brands. Only cribs are regulated (16 CFR part 1241).")
    body = f'''<section class="wrap" style="padding-top:24px">
  <h1>Bed sizes</h1>
  {answer}
  <p class="lead">All {len(BEDS)} mattress sizes sold in the US, with width, length, area and who each one suits. A frame adds more: see <a href="/bed-frame-sizes/">bed frame sizes</a>. For bedding, see <a href="/sheet-sizes/">sheet sizes</a> and <a href="/pillow-sizes/">pillow sizes</a>; for the headboard, <a href="/headboard-sizes/">headboard sizes</a>. Brands differ a little: see <a href="/mattress-sizes-by-brand/">sizes by brand</a>. Have only the numbers from a label? <a href="/mattress-size-by-dimensions/">Look up the size by its dimensions</a>. Special beds: <a href="/bunk-bed-sizes/">bunk beds</a>, <a href="/rv-mattress-sizes/">RV mattresses</a>, <a href="/murphy-bed-dimensions/">murphy beds</a> and <a href="/bed-height/">bed height</a>. Shopping abroad or with metric bedding? See <a href="/bed-sizes-in-cm/">bed sizes in cm</a>, <a href="/super-king-size/">super king</a>, <a href="/uk-bed-sizes/">UK</a>, <a href="/european-bed-sizes/">European</a>, <a href="/australian-bed-sizes/">Australian</a> and <a href="/ikea-bed-sizes/">IKEA</a> sizes.</p>
  {"".join(parts)}
  <h2 style="margin:48px 0 18px">To scale</h2>
  {lineup([b for b in BEDS if b["group"] != "kids"], 0.9)}
</section>'''
    return Page("/bed-sizes/", "Bed Sizes and Dimensions Chart (All US Mattress Sizes) | bedsizer",
                "Every US mattress size in one chart: twin, full, queen, king, California king, oversized kings and crib, in inches and centimeters.",
                body, crumbs=[("Bed sizes", "/bed-sizes/")])


CRIB_EXTRA = ("<h2>Crib mattress rules</h2><p>Crib mattresses are the only US mattress size set by federal rule. A full-size crib has an inside space of about 28 × 52⅜ in, "
              "and its mattress must measure at least 27¼ × 51⅝ in, so the side gap stays at 1⅜ in or less. If you can fit more than two fingers between the mattress "
              "and the crib side, the mattress is too small.</p><p>Mini and portable cribs have no single standard size: buy the mattress the crib maker lists, "
              "or one at least as big as the one it came with. Play yard mattresses are limited to 1½ in thick.</p>"
              '<p class="fine">Source: <a href="https://www.govinfo.gov/content/pkg/FR-2022-02-15/html/2022-02414.htm" rel="nofollow">CPSC safety standard for crib mattresses, Federal Register, Feb 15, 2022</a>. The <a href="https://www.ecfr.gov/current/title-16/chapter-II/subchapter-B/part-1241" rel="nofollow">current rule</a>, updated in 2026, keeps the same minimum size.</p>')
SIZE_LINES = {  # one line to the special-bed or guide page that belongs with a size
    "twin": '<p>Stacking two? See <a href="/bunk-bed-sizes/">bunk bed sizes</a> and the ceiling height they need.</p>',
    "full": '<p>Buying from IKEA? Its full is about an inch narrower: see <a href="/ikea-bed-sizes/">IKEA bed sizes</a>.</p>',
    "crib": '<p>The next bed is usually a <a href="/bed-sizes/twin/">twin</a>. For how high it should sit, see <a href="/bed-height/">bed height</a>.</p>',
}
RV_LINE = '<p>Campers use other sizes too: see every <a href="/rv-mattress-sizes/">RV mattress size</a>.</p>'


def size_page(b):
    room = min_room(b)
    rw, rl = room if room else (16, 16)
    pairs = [p for p in DATA["comparisons"] if b["id"] in p]
    note = (f'<p class="fine">{e(b["note"])}</p>'.replace("sizes by brand table", '<a href="/mattress-sizes-by-brand/">sizes by brand table</a>')
            if b.get("note") else "")
    ed = EDITORIAL.get("bed:" + b["id"])
    answer = ""
    if ed:
        answer = answer_box(ed["answer"], b["id"])
    faq, faq_schema = faq_html("bed:" + b["id"])
    aka = f' It is also called {e(an(b["aka"]))}.' if b.get("aka") else ""
    src = SOURCES[b["source"]]
    src_html = (f'<a href="{e(src["url"])}" rel="nofollow">{e(src["title"])}</a>' if src["url"] else e(src["title"]))
    rooms_line = (f"The smallest common room where it fits comfortably is {rw} × {rl} ft." if room else
                  "None of the common room sizes we check (up to 16 × 16 ft) leaves comfortable space around it.")
    if ed:
        rooms_line = ""  # the short answer already gives the room
    body = f'''<section class="wrap" style="padding-top:8px">
  <h1>{e(b["name"])} size</h1>
  <p class="lead">{e(An(b["name"]))} mattress is {dims(b)}.{aka} {rooms_line}</p>
  {answer}
  <div class="facts">
    <div><span>Width</span><b>{inches(b["w"])}</b></div>
    <div><span>Length</span><b>{inches(b["l"])}</b></div>
    <div><span>In feet</span><b>{ft_in(b["w"])} × {ft_in(b["l"])}</b></div>
    <div><span>Surface</span><b>{area(b)}</b></div>
  </div>
  {note}
  <h2>See {e(an(b["name"]))} in your room</h2>
  {tool("size-tool", b["id"], *oriented(b, rw, rl))}
</section>
{ad("size-1")}
<section class="wrap section" style="padding-top:0">
  <div class="prose">
    <h2>Who it's for</h2>
    <p>{e(b["best"])}.</p>
    {frame_line(b)}{CRIB_EXTRA if b["id"] == "crib" else ""}{RV_LINE if b["id"] == "rv-short-queen" else ""}{INTL_LINES.get(b["id"], "")}{SIZE_LINES.get(b["id"], "")}
    {rooms_for(b)}
    <p class="fine">Measurement source: {src_html}.</p>
  </div>
  {('<h2 style="margin:40px 0 18px">Compare it</h2><div class="grid">' + "".join(pair_card(x, y) for x, y in pairs) + "</div>" + trio_links(b["id"])) if pairs else ""}
  {faq}
</section>'''
    title = f"{b['name']} Size Bed Dimensions: {fmt(b['w'])} x {fmt(b['l'])} Inches | bedsizer"
    desc = (f"{An(b['name'])} mattress measures {fmt(b['w'])} x {fmt(b['l'])} inches ({cm(b['w'])} x {cm(b['l'])} cm). "
            f"See it to scale in your bedroom and check the room size you need.")
    return Page(f"/bed-sizes/{b['id']}/", title, desc, body, schema=faq_schema, crumbs=[("Bed sizes", "/bed-sizes/"), (b["name"], f"/bed-sizes/{b['id']}/")])


def frame_line(b):
    if b["id"] not in FRAME_SIZES:
        return ""
    nl = {"california-king": "California king", "twin-xl": "twin XL"}.get(b["id"], b["name"].lower())
    return (f'<p>The frame takes more floor than the mattress: about {fmt(b["w"] + 2)} × {fmt(b["l"] + 2)} in on a slim frame and '
            f'{fmt(b["w"] + 4)} × {fmt(b["l"] + 8)} in with a headboard and footboard. See every option in <a href="/bed-frame-sizes/{b["id"]}/">{e(nl)} bed frame dimensions</a>, '
            f'the sheets that fit it in the <a href="/sheet-sizes/">sheet size chart</a>, and its <a href="/pillow-sizes/">pillows</a> and <a href="/headboard-sizes/">headboard</a>.</p>')


def dims_page():
    """Reverse lookup: people search the numbers on a label ("76x80 mattress size", "what size bed is 38 x 75")."""
    beds = [b for b in BEDS]
    rows = "".join(
        f'<tr><td class="m">{fmt(b["w"])} × {fmt(b["l"])} in</td><td class="m hide-sm">{cm(b["w"])} × {cm(b["l"])} cm</td>'
        f'<td><a href="/bed-sizes/{b["id"]}/">{e(b["name"])}</a>{(" (" + e(b["aka"]) + ")") if b.get("aka") else ""}</td></tr>'
        for b in sorted(beds, key=lambda x: (x["w"] * x["l"])))
    data = json.dumps([{"id": b["id"], "n": b["name"], "w": b["w"], "l": b["l"]} for b in beds], separators=(",", ":"))
    faq = [
        ("What size bed is 76 x 80?", "A 76 × 80 inch mattress is a standard king (also called an Eastern king). A split king is the same size, made of two twin XL halves."),
        ("What size is a 60 x 80 mattress?", "60 × 80 inches is a queen, the most popular size in the US."),
        ("What size bed is 38 x 75?", "38 × 75 inches is a twin. A 38 × 80 inch mattress is a twin XL, the same width but 5 inches longer."),
        ("What size is 54 x 75?", "54 × 75 inches is a full, also called a double. Some brands list it at 53 × 75."),
        ("What size is 72 x 84?", "72 × 84 inches is a California king: 4 inches narrower and 4 inches longer than a standard king."),
        ("Is the first number the width or the length?", "Mattress sizes are written width × length, so 60 × 80 means 60 inches wide and 80 inches long. If a listing shows the bigger number first, flip it."),
    ]
    faq_h, schema = faq_html("dims", faq)
    body = f'''<section class="wrap" style="padding-top:24px">
  <h1>What size bed is it? Look up any mattress by its dimensions</h1>
  <p class="lead">Type the numbers from a label, a listing or your tape measure, in inches or centimeters, and see which standard size it is.</p>
  <div class="answer"><b>Short answer.</b> 38 × 75 in is a twin, 38 × 80 a twin XL, 54 × 75 a full, 60 × 80 a queen, 76 × 80 a king and 72 × 84 a California king.</div>
  <div class="finder dims-finder">
    <div class="finder-in"><label><span class="label">Width</span><input class="finder-input" data-dw inputmode="decimal" value="76" aria-label="Width"></label>
      <span class="finder-x" aria-hidden="true">×</span>
      <label><span class="label">Length</span><input class="finder-input" data-dl inputmode="decimal" value="80" aria-label="Length"></label>
      <label class="ghost-pick finder-frame"><span>Units</span><span class="select"><select data-du><option value="in">inches</option><option value="cm">cm</option></select></span></label></div>
    <p class="finder-best" data-dout>76 × 80 in is a <b>King</b>. <a href="/bed-sizes/king/">See it in a room →</a></p>
    <p class="fine">Matches within about an inch (2–3 cm), since real mattresses vary that much. The order doesn't matter: 80 × 76 works too.</p>
  </div>
  <h2 style="margin:40px 0 16px">Every size by its dimensions</h2>
  <div class="table-wrap"><table><thead><tr><th>Width × length</th><th class="hide-sm">In cm</th><th>Size</th></tr></thead><tbody>{rows}</tbody></table></div>
  <p>A metric size that isn't here, such as 90 × 200 or 160 × 200 cm, is probably from abroad: see <a href="/bed-sizes-in-cm/">bed sizes in cm</a> and <a href="/european-bed-sizes/">European bed sizes</a>.</p>
  {faq_h}
</section>
<script>(function(){{var B={data};var f=document.querySelector('.dims-finder');if(!f)return;
var W=f.querySelector('[data-dw]'),L=f.querySelector('[data-dl]'),U=f.querySelector('[data-du]'),O=f.querySelector('[data-dout]');
function num(v){{v=parseFloat(String(v).replace(',','.'));return isNaN(v)?null:v;}}
function go(){{var a=num(W.value),b=num(L.value);if(a===null||b===null){{O.textContent='Type both numbers.';return;}}
var k=U.value==='cm'?1/2.54:1,w=Math.min(a,b)*k,l=Math.max(a,b)*k,best=null,d=1e9;
B.forEach(function(x){{var e=Math.abs(x.w-w)+Math.abs(x.l-l);if(e<d){{d=e;best=x;}}}});
var t=Math.round(a*10)/10+' × '+Math.round(b*10)/10+' '+U.value;
if(best&&d<=2.2){{O.innerHTML=t+' is a <b>'+best.n+'</b>'+(d>0.6?' (standard: '+best.w+' × '+best.l+' in)':'')+'. <a href="/bed-sizes/'+best.id+'/">See it in a room →</a>';}}
else if(best){{O.innerHTML=t+' is not a standard US size. The closest is a <a href="/bed-sizes/'+best.id+'/">'+best.n+'</a>, '+best.w+' × '+best.l+' in.';}}}}
[W,L,U].forEach(function(el){{el.addEventListener('input',go);el.addEventListener('change',go);}});}})();</script>'''
    return Page("/mattress-size-by-dimensions/", "What Size Bed Is It? Mattress Size by Dimensions (in and cm) | bedsizer",
                "Look up a mattress by its numbers: 76 x 80 is a king, 60 x 80 a queen, 54 x 75 a full, 38 x 75 a twin. Type inches or centimeters.",
                body, schema=schema, crumbs=[("Bed sizes", "/bed-sizes/"), ("Size by dimensions", "/mattress-size-by-dimensions/")])


# ---------------------------------------------------------------- links between related pages

def vs_name(ids):
    return " vs ".join(bed_lower(BY_ID[i]) for i in ids)


def compare_link(ids):
    return f'<a href="/compare/{"-vs-".join(ids)}/">{e(vs_name(ids))}</a>'


def size_link(bid, base="/bed-sizes/", tail=""):
    return f'<a href="{base}{bid}/">{e(bed_lower(BY_ID[bid]) + tail)}</a>'


def room_link(r):
    return f'<a href="/rooms/{r[0]}x{r[1]}-bedroom/">{r[0]} × {r[1]} ft</a>'


def join_and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def room_links():
    """Every room page, smallest first (home page and room planner)."""
    return ", ".join(room_link(r) for r in ROOMS)


def rooms_for(b):
    """Rooms a size fits, from the same rule as the room pages: the five smallest comfortable ones and every tight one."""
    if b["group"] == "kids":
        return ""
    good = [r for r in ROOMS if best_wall(b, *r)[2] == "good"][:5]
    tight = [r for r in ROOMS if best_wall(b, *r)[2] == "tight"]
    name = bed_lower(b)
    parts = []
    if good:
        parts.append(f"{e(An(name))} fits comfortably in {'a room of ' if len(good) == 1 else 'rooms such as '}{join_and(map(room_link, good))}.")
    if tight:
        parts.append(f"It is a tight squeeze in {join_and(map(room_link, tight))}.")
    return f'<h2>Rooms {e(an(name))} fits</h2><p>{" ".join(parts)}</p>' if parts else ""


def trio_links(bid):
    trios = [t for t in TRIOS if bid in t]
    return f'<p style="margin-top:18px">Choosing between three? See {join_and(map(compare_link, trios))}.</p>' if trios else ""


def compare_more(ids):
    """Next steps from a comparison: each size on its own, its frame, and the other comparisons that share a size."""
    rows = [f"<li>Full measurements: {join_and(size_link(i) for i in ids)}.</li>"]
    framed = [i for i in ids if i in FRAME_SIZES]
    if framed:
        rows.append(f"<li>With a frame: {join_and(size_link(i, '/bed-frame-sizes/', ' bed frame') for i in framed)}.</li>")
    seen = {tuple(ids)}
    trios = [t for t in TRIOS if t != list(ids) and len(set(t) & set(ids)) >= 2]
    if trios:
        rows.append(f"<li>Three at a time: {join_and(map(compare_link, trios))}.</li>")
    for i in ids:
        others = [p for p in DATA["comparisons"] if i in p and tuple(p) not in seen]
        seen.update(map(tuple, others))
        if others:
            rows.append(f"<li>More with {e(an(bed_lower(BY_ID[i])))}: {join_and(map(compare_link, others))}.</li>")
    return f'<div class="prose"><h2>Keep comparing</h2><ul>{"".join(rows)}</ul></div>'


def compare_hub():
    body = f'''<section class="wrap" style="padding-top:24px">
  <h1>Bed size comparisons</h1>
  <p class="lead">Two mattresses at the same scale, headboards aligned, with the exact difference in width and length.</p>
  <h2 style="margin:32px 0 16px">Three at a time</h2>
  <div class="grid">{"".join(f'<a class="card" href="/compare/{"-vs-".join(t)}/"><span class="t">{e(" vs ".join(BY_ID[i]["name"] for i in t))}</span><span class="d">{e(" · ".join(f"{fmt(BY_ID[i]['w'])}×{fmt(BY_ID[i]['l'])} in" for i in t))}</span><span class="go">Compare all three →</span></a>' for t in TRIOS)}</div>
  <h2 style="margin:40px 0 16px">Two at a time</h2>
  <div class="grid">{"".join(pair_card(a, b) for a, b in DATA["comparisons"])}</div>
</section>'''
    return Page("/compare/", "Mattress Size Comparisons Drawn to Scale | bedsizer",
                "Queen vs king, full vs queen, twin vs full and more: each pair of mattress sizes drawn at the same scale.",
                body, crumbs=[("Comparisons", "/compare/")])


def faq_html(slug, faq=None):
    ed = {"faq": faq} if faq else EDITORIAL.get(slug)
    if not ed:
        return "", None
    items = "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in ed["faq"])
    schema = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in ed["faq"]]}
    return f'<div class="prose faq"><h2>Questions people ask</h2>{items}</div>', schema


def compare_page(*ids):
    beds = [BY_ID[i] for i in ids]
    slug = "-vs-".join(ids)
    names = " vs ".join(b["name"] for b in beds)
    big = max(b["w"] for b in beds) > 80
    rooms = [r for r in ROOMS if (r[0] >= 12 if big else 9 <= r[0] <= 14)][:8]
    rows = ""
    for w, l in rooms:
        cells = "".join(f'<td class="lvl-{best_wall(X, w, l)[2]}">{VERDICT[best_wall(X, w, l)[2]]}</td>' for X in beds)
        rows += f'<tr><td><a href="/rooms/{w}x{l}-bedroom/">{w} × {l} ft</a></td>{cells}</tr>'
    ed = EDITORIAL.get(slug, {})
    if len(beds) == 2:
        A, B = beds
        da, db = A["w"] * A["l"], B["w"] * B["l"]
        more = (f"{abs(db - da) / da * 100:.0f}% more" if db > da else f"{abs(db - da) / da * 100:.0f}% less") if da != db else "the same"
        lead = f"{diff_sentence(A, B)} That's {more} sleeping surface."
        facts = (f'<div><span>{e(A["name"])}</span><b>{dims(A)}</b></div><div><span>{e(B["name"])}</span><b>{dims(B)}</b></div>'
                 f'<div><span>Width difference</span><b>{inches(abs(B["w"] - A["w"]))}</b></div>'
                 f'<div><span>Length difference</span><b>{inches(abs(B["l"] - A["l"]))}</b></div>')
        visual = ""
        tool_html = tool("compare-tool", ids[0], 12 if not big else 14, 12 if not big else 14, ids[1])
        desc = f"{diff_sentence(A, B)} See {an(A['name'])} and {an(B['name'])} drawn to scale and check which one fits your bedroom."
        if len(desc) > 160:
            desc = f"{diff_sentence(A, B)} See both drawn to scale and check which one fits your bedroom."
    else:
        lead = "Three sizes side by side at the same scale, with the room each one needs."
        facts = "".join(f'<div><span>{e(b["name"])}</span><b>{dims(b)}</b></div>' for b in beds)
        visual = '<h2>Side by side, to scale</h2>' + lineup(beds, 1.6)
        tool_html = tool("compare-tool", ids[1], 11, 12, ids[2])
        desc = (" vs ".join(f"{b['name']} {fmt(b['w'])}x{fmt(b['l'])} in" for b in beds)
                + ". All three drawn to scale, with the room size each one needs.")
    answer = f'<div class="answer"><b>Short answer.</b> {e(ed["answer"])}</div>' if ed.get("answer") else ""
    faq, faq_schema = faq_html(slug)
    head = "".join(f"<th>{e(b['name'])}</th>" for b in beds)
    suits = "".join(f'<p><b>{e(b["name"])}:</b> {e(b["best"])}.</p>' for b in beds)
    body = f'''<section class="wrap" style="padding-top:8px">
  <h1>{e(names)} size</h1>
  <p class="lead">{e(lead)}</p>
  {answer}
  <div class="facts">{facts}</div>
  {visual}
  <h2>See them in your room</h2>
  {tool_html}
</section>
{ad("compare-1")}
<section class="wrap section" style="padding-top:0">
  <h2 style="margin-bottom:16px">Which fits your room?</h2>
  <div class="table-wrap"><table><thead><tr><th>Room</th>{head}</tr></thead><tbody>{rows}</tbody></table></div>
  <p class="fine">Comfortable means 24 in beside the bed and 30 in at the foot, with the headboard on the wall that leaves more space.</p>
  <div class="prose"><h2>Who each one suits</h2>{suits}</div>
  {faq}
  {compare_more(ids)}
</section>'''
    title = f"{names} Size: Dimensions Compared to Scale | bedsizer"
    if len(title) > 70:
        title = f"{names}: Size Compared to Scale | bedsizer"
    if len(title) > 70:
        title = f"{names} Size | bedsizer"
    return Page(f"/compare/{slug}/", title, desc, body, schema=faq_schema,
                crumbs=[("Comparisons", "/compare/"), (names, f"/compare/{slug}/")])


FINDER_BEDS = ["twin", "twin-xl", "full", "full-xl", "queen", "olympic-queen", "king", "california-king",
               "wyoming-king", "texas-king", "alaskan-king"]


def finder_rows(w, l):
    rows = []
    for bid in FINDER_BEDS:
        b = BY_ID[bid]
        side, foot, lvl, wall = best_wall(b, w, l)
        turn = " · on the longer wall" if wall != w and lvl != "no" else ""
        space = (f"{inches(side)} each side · {inches(foot)} at the foot{turn}" if lvl != "no" else
                 "Bigger than the room" if side < 0 or foot < 0 else f"Only {inches(max(0, min(side, foot)))} to walk past")
        rows.append(f'<li data-bed-row="{bid}" data-level="{lvl}"><span class="fn">{e(b["name"])}<small>{dims(b)}</small></span>'
                    f'<span class="fs">{space}</span><span class="fv" data-level="{lvl}">{VERDICT[lvl]}</span>'
                    f'<a class="fo" href="/?bed={bid}&amp;w={oriented(b, w, l)[0]}&amp;l={oriented(b, w, l)[1]}#home-tool">See it</a></li>')
    return "".join(rows)


def finder(w=11, l=12):
    best = best_bed(w, l)
    return f'''
<div class="finder" data-finder='{{"w":{w},"l":{l}}}'>
  <div class="finder-in">
    <label><span>Room width</span><input class="finder-input" data-f="w" inputmode="decimal" value="{w} ft" aria-label="Room width"></label>
    <span class="finder-x" aria-hidden="true">×</span>
    <label><span>Room length</span><input class="finder-input" data-f="l" inputmode="decimal" value="{l} ft" aria-label="Room length"></label>
    <label class="ghost-pick finder-frame"><span>Bed frame</span><span class="select"><select data-frame>
      <option value="0x0">Mattress only</option><option value="2x2">Slim frame, +2 in</option>
      <option value="4x4">Platform bed, +4 in</option><option value="4x8">Head and footboard, +4 × 8 in</option>
    </select></span></label>
    <button type="button" class="finder-go" data-finder-go>Show beds that fit</button>
  </div>
  <p class="finder-hint">Examples: 10, 10' 6", 126 in, 320 cm. The list updates as you type.</p>
  <p class="finder-best">Largest standard bed that fits comfortably: <b data-best>{e(best["name"]) if best else "none, even a twin is tight"}</b></p>
  <p class="finder-extra" data-extra>{("Bigger, less common sizes that also fit: " + e(", ".join(BY_ID[i]["name"] for i in FINDER_BEDS if BY_ID[i]["group"] != "standard" and best_wall(BY_ID[i], w, l)[2] == "good" and (not best or BY_ID[i]["w"] * BY_ID[i]["l"] > best["w"] * best["l"])))) if (", ".join(BY_ID[i]["name"] for i in FINDER_BEDS if BY_ID[i]["group"] != "standard" and best_wall(BY_ID[i], w, l)[2] == "good" and (not best or BY_ID[i]["w"] * BY_ID[i]["l"] > best["w"] * best["l"]))) else ""}</p>
  <ul class="finder-list">{finder_rows(w, l)}</ul>
  <p class="fine">Type feet and inches (10' 6"), inches (126 in) or centimeters (320 cm). Comfortable means 24 in beside the bed and 30 in at the foot, past a 4 in headboard. Each bed is tried against both walls.</p>
</div>'''


def rooms_hub():
    rows = "".join(f'<tr><td><a href="/rooms/{w}x{l}-bedroom/">{w} × {l} ft</a></td><td class="m">{w * l} sq ft</td>'
                   f'<td>{e(best_bed(w, l)["name"]) if best_bed(w, l) else "Twin is already tight"}</td></tr>' for w, l in ROOMS)
    body = f'''<section class="wrap" style="padding-top:24px">
  <h1>What size bed fits my room?</h1>
  <p class="lead">Type your room size and see every mattress that fits, from twin to Alaskan king, with the space left around it.</p>
  {finder()}
  <p class="lead" style="margin-top:28px">Adding a dresser, desk or wardrobe? Place them with the bed in the <a href="/room-planner/">bedroom layout planner</a> and see every walkway measured.</p>
  <h2 style="margin:48px 0 16px">Common bedroom sizes</h2>
  <div class="table-wrap"><table><thead><tr><th>Room</th><th>Floor area</th><th>Largest comfortable bed</th></tr></thead><tbody>{rows}</tbody></table></div>
</section>'''
    return Page("/rooms/", "What Size Bed Fits My Room? Calculator | bedsizer",
                "Type your bedroom size and see which mattress fits, from twin to king, with the inches left on each side and at the foot.",
                body, crumbs=[("Room sizes", "/rooms/")])


def best_bed(w, l):
    ok = [b for b in BEDS if b["group"] == "standard" and best_wall(b, w, l)[2] == "good"]
    return max(ok, key=lambda b: (b["w"] * b["l"], b["w"])) if ok else None


# Furniture sets tried in every room page, and how each plan is titled and described.
PLAN_SETS = {
    "bed": ((), "just the bed", ""),
    "ns": (("nightstands",), "two nightstands", ""),
    "ns-dresser": (("nightstands", "dresser"), "two nightstands and a 60 in dresser", " and a dresser"),
    "ns-wardrobe": (("nightstands", "wardrobe"), "two nightstands and a 40 in wardrobe", " and a wardrobe"),
    "ns-desk": (("nightstands", "desk"), "two nightstands and a 48 in desk", " and a desk"),
    "ns-dresser-desk": (("nightstands", "dresser", "desk"), "two nightstands, a 60 in dresser and a 48 in desk", ", a dresser and a desk"),
}


def room_layouts():
    """Every standard bed with each furniture set, placed by the same planner code the browser uses.
    Both headboard walls are tried, and the door on each wall (corner and middle): the best result is kept, since a door can be moved in the planner."""
    beds = [b["id"] for b in sorted((x for x in BEDS if x["group"] == "standard"), key=lambda x: -(x["w"] * x["l"]))]
    jobs = [{"key": f"{w}x{l}", "walls": [[w * 12, l * 12]] + ([[l * 12, w * 12]] if w != l else []), "beds": beds,
             "sets": {k: list(v[0]) for k, v in PLAN_SETS.items()}} for w, l in ROOMS]
    js = """const P=require(process.argv[1]);const jobs=JSON.parse(require('fs').readFileSync(0,'utf8'));const out={};
const R={good:0,tight:1,no:2};const low=v=>Math.min(...v.gaps.map(g=>g.gap));
for(const j of jobs){out[j.key]=[];for(const [name,set] of Object.entries(j.sets))for(const bed of j.beds){let best=null;
for(const [W,L] of j.walls)for(const wall of ['left','right','bottom'])for(const at of [1,0.5]){const s={W:W,L:L,bed:bed,frame:'2x2',door:{wall:wall,at:at,w:32},items:[]};
set.forEach(k=>P.add(s,k));const v=P.verdict(s,'in');const d=best?R[v.level]-R[best.v.level]:-1;
if(d<0||(d===0&&low(v)>low(best.v)+0.5))best={set:name,s:s,v:v};}
best.svg=P.draw(best.s,'in','p');out[j.key].push(best);}}
process.stdout.write(JSON.stringify(out));"""
    res = subprocess.run(["node", "-e", js, str(ROOT / "static" / "planner.js")], input=json.dumps(jobs),
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


_LAYOUTS = None


def bed_lower(b):
    """Size name as it reads mid-sentence: queen, twin XL, Texas king."""
    return {"california-king": "California king", "twin-xl": "twin XL", "full-xl": "full XL", "olympic-queen": "Olympic queen",
            "rv-short-queen": "RV short queen", "wyoming-king": "Wyoming king", "texas-king": "Texas king",
            "alaskan-king": "Alaskan king"}.get(b["id"], b["name"].lower())


def _tries(w, l):
    global _LAYOUTS
    if _LAYOUTS is None:
        _LAYOUTS = room_layouts()
    return _LAYOUTS[f"{w}x{l}"]


def pick_layout(w, l, name, levels=("good",), skip=()):
    """Biggest bed that works with a furniture set, leaving out the sizes in skip."""
    for level in levels:
        for t in _tries(w, l):  # beds biggest first
            if t["set"] == name and t["v"]["level"] == level and t["s"]["bed"] not in skip:
                return t
    return None


def room_plans(w, l):
    """Three or four different plans for a room: biggest bed first, then the biggest bed for each furniture set.
    No size appears more than twice, so a large room also shows plans for smaller beds."""
    plans = []

    def take(*names, levels=("good",)):
        used = [p["s"]["bed"] for p in plans]
        skip = {b for b in used if used.count(b) >= 2}
        if skip & {"king", "california-king"}:
            skip |= {"king", "california-king"}
        for n in names:
            t = pick_layout(w, l, n, levels, skip)
            if t and t not in plans:
                plans.append(t)
                return
    take("ns", "bed")
    take("ns-dresser")
    take("ns-dresser-desk")
    take("ns-wardrobe")
    take("ns-desk")
    if len(plans) < 3:
        for n in ("ns", "ns-wardrobe", "ns-desk", "ns-dresser", "bed"):
            if len(plans) < 3 and n not in [p["set"] for p in plans]:
                take(n, levels=("good", "tight"))
    return plans[:4]


def plan_link(s):
    return "/room-planner/?plan=" + base64.b64encode(json.dumps(s, separators=(",", ":"), ensure_ascii=False).encode()).decode()


def plan_slug(w, l, t):
    return f"{w}x{l}-bedroom-layout-{t['s']['bed']}-{t['set']}"


def plan_files():
    """Each plan as its own SVG file, so image search can find it and the page stays light."""
    return {f"{plan_slug(w, l, t)}.svg": t["svg"] for w, l in ROOMS for t in room_plans(w, l)}


def plans_section(w, l, a):
    cards = ""
    plans = room_plans(w, l)
    for n, t in enumerate(plans, 1):
        s, v, bed = t["s"], t["v"], BY_ID[t["s"]["bed"]]
        _, names, extra = PLAN_SETS[t["set"]]
        title = f"{bed['name']} bed{extra}"
        wall = "" if w == l else f" Headboard on the {s['W'] // 12} ft wall."
        gaps = "".join(f'<li data-level="{g["level"]}"><span>{e(g["label"][0].upper() + g["label"][1:])}{(" (" + g["bedSide"] + ")") if g.get("bedSide") and g["bedSide"] != "foot" else ""}</span>'
                       f'<b>{inches(g["gap"])}</b></li>' for g in v["gaps"])
        note = "Every walkway is comfortable." if v["level"] == "good" else "Tight: at least one walkway is under the comfortable size."
        vw, vh = (round(92 + x * 4.5) for x in (s["W"], s["L"]))
        alt = f"{w}x{l} bedroom layout with {an(bed_lower(bed))} bed" + (f" and {names}" if t["set"] != "bed" else "") + ", top view drawn to scale"
        cards += f'''<li class="plan">
  <h3>{n}. {e(title)}</h3>
  <img src="/plans/{plan_slug(w, l, t)}.svg" width="{vw}" height="{vh}" alt="{e(alt)}"{' loading="lazy"' if n > 1 else ""}>
  <p>{e(bed["name"])} on a slim frame with {names}.{wall} {note}</p>
  <ul class="pv-list">{gaps}</ul>
  <p><a href="{e(plan_link(s))}" rel="nofollow">Edit this plan in the room planner</a></p>
</li>'''
    return f'''<section class="wrap section" id="plans" style="padding-top:0">
  <h2 style="margin-bottom:12px">{len(plans)} ways to lay out {a} {w}×{l} bedroom</h2>
  <p>Drawn to scale, with the door where it leaves the most room. Open any plan to move the pieces, change the door or type your exact size.</p>
  <ol class="plans plans-{len(plans)}">{cards}</ol>
</section>'''


def room_neighbors(w, l):
    i = [tuple(r) for r in ROOMS].index((w, l))
    near = [r for r in (ROOMS[i - 1] if i > 0 else None, ROOMS[i + 1] if i + 1 < len(ROOMS) else None) if r]
    if not near:
        return ""
    links = " or ".join(f'<a href="/rooms/{x}x{y}-bedroom/">{x} × {y} ft</a>' for x, y in near)
    return f'<p class="fine">Room a little different? See {links}, or type any size in the <a href="/rooms/">room calculator</a>.</p>'


def room_facts(b, w, l):
    side, foot, lvl, wall = best_wall(b, w, l)
    return f"{fmt(side)} in on each side and {fmt(foot)} in at the foot"


def room_king_answer(w, l):
    """The question people type: "Will a king bed fit in a 10x12 room?" Both walls are measured."""
    k = BY_ID["king"]
    side, foot, lvl, wall = best_wall(k, w, l)
    other = l if wall == w else w
    s2, f2, lvl2 = fit(k, other, w if other == l else l)
    where = f" with the headboard on the {wall} ft wall" if w != l else ""
    if lvl == "good":
        out = f"Yes, comfortably. A king (76 × 80 in) leaves {room_facts(k, w, l)}{where}."
        if w != l and lvl2 != "good":
            out += (f" On the {other} ft wall it leaves {fmt(s2)} in on each side and {fmt(f2)} in at the foot, which is tight." if lvl2 == "tight" else
                    f" It doesn't work on the {other} ft wall, where only {fmt(max(0, min(s2, f2)))} in is left to walk past.")
    elif lvl == "tight":
        out = f"Only just. A king (76 × 80 in) leaves {room_facts(k, w, l)}{where}, less than the 24 in beside the bed and 30 in at the foot that feel comfortable."
    else:
        out = f"Not really. A king (76 × 80 in) leaves only {fmt(max(0, min(side, foot)))} in to walk past{where}."
    return out + " That is the mattress alone; a frame takes 2 to 8 in more."


def room_page(w, l):
    a = "an" if str(w).startswith(("8", "11", "18")) else "a"
    best = best_bed(w, l)
    start = best["id"] if best else "twin"
    rows = ""
    square = w == l
    for b in [x for x in BEDS if x["group"] != "kids"]:
        side, foot, lvl, wall = best_wall(b, w, l)
        rows += (f'<tr><td><a href="/bed-sizes/{b["id"]}/">{e(b["name"])}</a></td><td class="m hide-sm">{dims(b)}</td>'
                 + ("" if square else f'<td class="m">{wall} ft</td>') +
                 f'<td class="m">{inches(side) if side >= 0 else "none"}</td><td class="m">{inches(foot) if foot >= 0 else "none"}</td>'
                 f'<td class="lvl-{lvl}">{VERDICT[lvl]}</td></tr>')
    lead = (f"The largest mattress that fits {a} {w} × {l} ft bedroom comfortably is {an(best['name'])} ({fmt(best['w'])} × {fmt(best['l'])} in){wall_note(best, w, l)}."
            if best else f"A {w} × {l} ft room is tight even for a twin bed.")
    faq = [(f"Will a king bed fit in {a} {w}x{l} room?", room_king_answer(w, l))]
    q = best_wall(BY_ID["queen"], w, l)
    q_where = "" if square else f" with the headboard on the {q[3]} ft wall"
    faq.append((f"Will a queen bed fit in {a} {w}x{l} room?",
                f"{'Yes, comfortably' if q[2] == 'good' else 'It is a tight squeeze' if q[2] == 'tight' else 'Not really'}. "
                f"A queen (60 × 80 in) leaves {room_facts(BY_ID['queen'], w, l)}{q_where}."))
    faq_block, faq_schema = faq_html(f"room-{w}x{l}", faq)
    body = f'''<section class="wrap" style="padding-top:8px">
  <h1>{w}×{l} bedroom layout: what size bed fits?</h1>
  <p class="lead">{e(lead)} That room has {w * l} sq ft of floor.</p>
  {f'<p>{e(ROOM_NOTES[(w, l)])}</p>' if (w, l) in ROOM_NOTES else ""}
</section>
{plans_section(w, l, a)}
<section class="wrap section" style="padding-top:0">
  <h2 style="margin-bottom:12px">Try another mattress in this room</h2>
  {tool("room-tool", start, *(oriented(best, w, l) if best else (w, l)))}
</section>
{ad("room-1")}
<section class="wrap section" style="padding-top:0">
  {faq_block}
  <h2 style="margin:40px 0 16px">Every mattress in {a} {w}×{l} room</h2>
  <div class="table-wrap"><table><thead><tr><th>Size</th><th class="hide-sm">Mattress</th>{"" if square else "<th>Headboard wall</th>"}<th>Each side</th><th>At the foot</th><th>Verdict</th></tr></thead><tbody>{rows}</tbody></table></div>
  <p class="fine">{"" if square else "Each bed is on the wall that leaves more space. "}Comfortable means 24 in beside the bed and 30 in at the foot.</p>
  {room_neighbors(w, l)}
</section>'''
    n = len(room_plans(w, l))
    biggest = f"{an(best['name'])} is the largest bed that fits comfortably" if best else "even a twin is tight"
    return Page(f"/rooms/{w}x{l}-bedroom/", f"{w}x{l} Bedroom Layout: {n} Plans and What Size Bed Fits | bedsizer",
                f"{n} {w}x{l} bedroom layouts drawn to scale, with every walkway measured. In {a} {w} × {l} ft room {biggest}.",
                body, schema=faq_schema, crumbs=[("Room sizes", "/rooms/"), (f"{w}×{l} room", f"/rooms/{w}x{l}-bedroom/")])

FRAMES = [("Mattress only", 0, 0), ("Slim metal or platform frame", 2, 2), ("Upholstered platform bed", 4, 4),
          ("Headboard and footboard", 4, 8)]


def frames_page():
    beds = [BY_ID[i] for i in ["twin", "twin-xl", "full", "queen", "king", "california-king"]]
    head = "".join(f"<th>{e(n)}<small> +{w} × {l} in</small></th>" if w else f'<th class="hide-sm">{e(n)}</th>' for n, w, l in FRAMES)
    rows = "".join("<tr><td><a href=\"/bed-frame-sizes/" + b["id"] + "/\">" + e(b["name"]) + "</a></td>" +
                   "".join(f'<td class="m{"" if w else " hide-sm"}"><span data-dims="{b["w"] + w}x{b["l"] + l}">{fmt(b["w"] + w)} × {fmt(b["l"] + l)} in</span></td>'
                           for _, w, l in FRAMES) + "</tr>" for b in beds)
    q = BY_ID["queen"]
    faq = [
        ("How big is a queen bed frame?", "Most queen frames take about 62 to 64 inches of width and 82 to 88 inches of length: the 60 x 80 inch mattress plus the rails, and a headboard or footboard if it has them."),
        ("Does a headboard make the bed longer?", "Yes. A headboard usually adds 2 to 4 inches against the wall, and a footboard adds about the same at the other end."),
        ("Should I measure the mattress or the frame?", "The frame. It is what touches the walls and the nightstands. Look for the overall dimensions in the product listing, not the mattress size."),
        ("Is a platform bed bigger than the mattress?", "A little: most add 1 to 2 inches on each side. Low platform beds with a wide edge can add more."),
    ]
    faq_block, faq_schema = faq_html("frames", faq)
    body = f'''<section class="wrap" style="padding-top:8px">
  <h1>Bed frame sizes</h1>
  <p class="lead">A bed takes more floor than its mattress. Here is the footprint of each size with the common kinds of frame.</p>
  <div class="answer"><b>Short answer.</b> Add about 2 inches each way for a slim frame, 4 for an upholstered platform bed, and 4 in width and 8 in length for a bed with a headboard and footboard. A queen with a headboard and footboard takes about {fmt(q["w"] + 4)} × {fmt(q["l"] + 8)} inches.</div>
  <div class="table-wrap" style="margin-top:28px"><table><thead><tr><th>Size</th>{head}</tr></thead><tbody>{rows}</tbody></table></div>
  <p class="fine">Typical footprints. Frames vary by brand: check the overall dimensions in the product listing before you buy.</p>
  <h2 style="margin-top:48px">Try a frame in your room</h2>
  {tool("frame-tool", "queen", 11, 12, frame="4x8")}
</section>
{ad("frames-1")}
<section class="wrap section" style="padding-top:0">{faq_block}</section>'''
    return Page("/bed-frame-sizes/", "Bed Frame Sizes: How Much Space a Bed Really Takes | bedsizer",
                "Bed frame dimensions for twin, full, queen, king and California king: how much a frame, headboard and footboard add to the mattress size.",
                body, schema=faq_schema, crumbs=[("Bed sizes", "/bed-sizes/"), ("Bed frame sizes", "/bed-frame-sizes/")])


FRAME_SIZES = ["twin", "twin-xl", "full", "queen", "king", "california-king"]


def min_room_with(b, fw, fl):
    B = {"w": b["w"] + fw, "l": b["l"] + fl}
    for w, l in ROOMS:
        if best_wall(B, w, l)[2] == "good":
            return w, l
    return None


def frame_size_page(bid):
    b = BY_ID[bid]
    n = b["name"]
    rows = "".join(f'<tr><td>{e(name)}</td><td class="m"><span data-dims="{b["w"] + w}x{b["l"] + l}">{fmt(b["w"] + w)} × {fmt(b["l"] + l)} in</span></td>'
                   f'<td class="m hide-sm">{ft_in(b["w"] + w)} × {ft_in(b["l"] + l)}</td>'
                   f'<td class="m">{(lambda r: room_link(r) if r else "16 × 16 ft or more")(min_room_with(b, w, l))}</td></tr>'
                   for name, w, l in FRAMES)
    full = (b["w"] + 4, b["l"] + 8)
    room = min_room_with(b, 4, 8)
    nl = "California king" if bid == "california-king" else ("twin XL" if bid == "twin-xl" else n.lower())
    answer = (f"{An(nl)} bed frame takes about {fmt(b['w'] + 2)} × {fmt(b['l'] + 2)} inches on a slim frame, "
              f"{fmt(b['w'] + 4)} × {fmt(b['l'] + 4)} inches as an upholstered platform bed, and {fmt(full[0])} × {fmt(full[1])} inches "
              f"with a headboard and footboard. The {nl} mattress itself is {fmt(b['w'])} × {fmt(b['l'])} inches.")
    faq = [
        (f"How big is {an(n.lower() if bid != 'california-king' else 'California king')} bed frame with a headboard?",
         f"Plan on about {fmt(b['w'] + 4)} inches wide and {fmt(b['l'] + 4)} to {fmt(b['l'] + 8)} inches long, depending on whether it also has a footboard."),
        (f"What room size do I need for {an(n.lower() if bid != 'california-king' else 'California king')} bed with a headboard and footboard?",
         (f"About {room[0]} × {room[1]} ft{wall_note({**b, 'w': b['w'] + 4, 'l': b['l'] + 8}, *room)} for 24 inches on each side and 30 at the foot." if room else "More than 16 × 16 ft.")),
        (f"Will {an(n.lower() if bid != 'california-king' else 'California king')} mattress fit any {n.lower() if bid != 'california-king' else 'California king'} frame?",
         f"Yes, if the frame is sold as {n.lower() if bid != 'california-king' else 'California king'}: it is built around the {fmt(b['w'])} × {fmt(b['l'])} inch mattress. Check the overall dimensions for the floor space it needs."),
    ]
    faq_block, faq_schema = faq_html("frame-" + bid, faq)
    body = f'''<section class="wrap" style="padding-top:8px">
  <h1>{e(n)} size bed frame dimensions</h1>
  <p class="lead">How much floor {an(n.lower() if bid != "california-king" else "California king")} bed really takes once it sits on a frame.</p>
  <div class="answer"><b>Short answer.</b> {e(answer)}</div>
  {f'<p>{e(FRAME_NOTES[bid])}</p>' if bid in FRAME_NOTES else ""}
  <div class="table-wrap"><table><thead><tr><th>Frame</th><th>Footprint</th><th class="hide-sm">In feet</th><th>Room for comfortable space</th></tr></thead><tbody>{rows}</tbody></table></div>
  <p class="fine">Typical footprints. Frames vary by brand: check the overall dimensions in the product listing. Room sizes use 24 in beside the bed and 30 in at the foot.</p>
  <h2 style="margin-top:48px">See it in your room</h2>
  {tool("frame-tool", bid, *(oriented({**b, "w": b["w"] + 4, "l": b["l"] + 8}, max(10, room[0]), max(10, room[1])) if room else (14, 14)), frame="4x8")}
</section>
{ad("frames-2")}
<section class="wrap section" style="padding-top:0">
  {faq_block}
  <p style="margin-top:28px"><a href="/bed-frame-sizes/">All bed frame sizes</a> · <a href="/bed-sizes/{bid}/">{e(n)} mattress size</a></p>
  <p>Other frames: {join_and(size_link(i, "/bed-frame-sizes/") for i in FRAME_SIZES if i != bid)}. The mattress on top sets how high you sit: see <a href="/bed-height/">bed height</a>.</p>
</section>'''
    title = f"{n} Size Bed Frame Dimensions: With Headboard and Footboard | bedsizer"
    if len(title) > 75:
        title = f"{n} Size Bed Frame Dimensions (in Inches and Feet) | bedsizer"
    return Page(f"/bed-frame-sizes/{bid}/", title,
                f"{n} bed frame dimensions: {fmt(b['w'] + 2)}x{fmt(b['l'] + 2)} in on a slim frame, {fmt(full[0])}x{fmt(full[1])} in with headboard and footboard, and the room size you need.",
                body, schema=faq_schema,
                crumbs=[("Bed sizes", "/bed-sizes/"), ("Bed frame sizes", "/bed-frame-sizes/"), (n, f"/bed-frame-sizes/{bid}/")])


SHEETS = [  # width x length ranges in inches (low, high); sources listed on the page
    ("twin", (40, 75), ((65, 70), (95, 95)), ((66, 68), (86, 90)), "Twin / Twin XL"),
    ("twin-xl", (40, 80), ((65, 70), (100, 100)), ((68, 68), (86, 90)), "Twin / Twin XL"),
    ("full", (55, 75), ((80, 80), (95, 105)), ((78, 88), (86, 92)), "Full / Queen"),
    ("queen", (60, 80), ((90, 100), (100, 110)), ((86, 90), (90, 100)), "Full / Queen"),
    ("king", (80, 80), ((100, 110), (105, 115)), ((90, 108), (86, 108)), "King / Cal King"),
    ("california-king", (70, 85), ((110, 120), (100, 110)), ((90, 110), (92, 108)), "King / Cal King"),
]
SHEET_SOURCES = [
    ("Wayfair: bed sheet sizes chart", "https://www.wayfair.com/sca/ideas-and-advice/rooms/bed-sheet-buying-guide-T1262"),
    ("Sleep Foundation: comforter sizes", "https://www.sleepfoundation.org/bedding/comforter"),
    ("Casper: duvet sizes", "https://casper.com/blog/duvet-sizes"),
    ("Tuft & Needle: duvet dimensions", "https://tuftandneedle.com/resources/duvet-dimensions"),
]


def rng(a):
    lo, hi = a
    return f"{lo}" if lo == hi else f"{lo}–{hi}"


def sheets_page():
    rows = ""
    for bid, fitted, flat, comf, duvet in SHEETS:
        b = BY_ID[bid]
        rows += (f'<tr><td><a href="/bed-sizes/{bid}/">{e(b["name"])}</a><small class="sub">{fmt(b["w"])} × {fmt(b["l"])} in mattress</small></td>'
                 f'<td class="m">{fitted[0]} × {fitted[1]} in</td><td class="m">{rng(flat[0])} × {rng(flat[1])} in</td>'
                 f'<td class="m">{rng(comf[0])} × {rng(comf[1])} in</td><td>{e(duvet)}</td></tr>')
    src = "".join(f'<li><a href="{u}" rel="nofollow">{e(t)}</a></li>' for t, u in SHEET_SOURCES)
    opts = "".join(f'<option value="{bid}"{" selected" if bid == "queen" else ""}>{e(BY_ID[bid]["name"])}</option>' for bid, *_ in SHEETS)
    faq = [
        ("What pocket depth do I need for a fitted sheet?", "Pick a pocket 1 to 3 inches deeper than your mattress, toppers included. Standard pockets fit mattresses up to about 14 inches; deep-pocket sheets fit about 15 to 18 inches."),
        ("Do queen sheets fit a full bed?", "The flat sheet and comforter will, with extra drape. The fitted sheet won't: it is 5 inches too long and 6 inches too wide for a full mattress."),
        ("Do king sheets fit a California king?", "No. A California king is 4 inches narrower and 4 inches longer, so the fitted sheet is a different shape. Comforters and duvets are usually sold as king / California king and fit both."),
        ("Why do flat sheets and comforters come in ranges?", "There is no single industry size for them. Each brand picks its own overhang, so a queen flat sheet can be anywhere from about 90 to 100 inches wide."),
    ]
    faq_block, faq_schema = faq_html("sheets", faq)
    body = f'''<section class="wrap" style="padding-top:8px">
  <h1>Bed sheet sizes</h1>
  <p class="lead">Fitted sheet, flat sheet, comforter and duvet sizes for every standard mattress, plus the pocket depth your mattress needs.</p>
  <div class="answer"><b>Short answer.</b> A fitted sheet matches the mattress (a queen fitted sheet is about 60 × 80 in) and needs a pocket 1 to 3 inches deeper than the mattress. Flat sheets and comforters are bigger so they hang over the sides; a queen flat sheet runs about 90–100 × 100–110 in.</div>
  <div class="table-wrap"><table class="sheets"><thead><tr><th>Bed</th><th>Fitted sheet</th><th>Flat sheet</th><th>Comforter</th><th>Duvet sold as</th></tr></thead><tbody>{rows}</tbody></table></div>
  <p class="fine">Width × length. Flat sheets and comforters vary by brand, so we show the usual range. Fitted sheets from Wayfair's chart; comforters from Sleep Foundation. Pillowcases follow the pillow: see <a href="/pillow-sizes/">pillow sizes</a>. Bedding labeled in centimeters? See <a href="/bed-sizes-in-cm/">bed sizes in cm</a> and <a href="/uk-bed-sizes/">UK sizes</a>.</p>

  <h2 style="margin-top:48px">Which fitted sheet do I need?</h2>
  <div class="finder pocket" data-pocket>
    <div class="finder-in">
      <label class="ghost-pick finder-frame"><span>Mattress</span><span class="select"><select data-p="bed">{opts}</select></span></label>
      <label><span>Mattress height, with topper</span><input class="finder-input" data-p="h" inputmode="decimal" value="12 in" aria-label="Mattress height"></label>
    </div>
    <p class="finder-best" data-p-out>Get a queen fitted sheet (about 60 × 80 in) with a <b>standard pocket, 13–15 in</b>.</p>
    <p class="fine">Pocket 1 to 3 in deeper than the mattress. Up to about 14 in: standard pocket. About 15 to 18 in: deep pocket. Taller: extra-deep.</p>
  </div>
</section>
{ad("sheets-1")}
<section class="wrap section" style="padding-top:0">
  {faq_block}
  <div class="prose"><h2>Sources</h2><ul>{src}</ul></div>
</section>'''
    return Page("/sheet-sizes/", "Bed Sheet Sizes Chart: Fitted, Flat, Comforter and Duvet | bedsizer",
                "Bed sheet sizes for twin, twin XL, full, queen, king and California king: fitted and flat sheets, comforters, duvets and the pocket depth you need.",
                body, schema=faq_schema, crumbs=[("Bed sizes", "/bed-sizes/"), ("Bed sheet sizes", "/sheet-sizes/")])


PILLOWS = [  # (id, name, depth, width in inches, what it is for); Sleep Foundation and Casper, checked December 2026
    ("standard", "Standard", 20, 26, "One on a twin, two on a full, three across a king"),
    ("super-standard", "Super standard", 20, 28, "A little wider than a standard; two fill most of a full or queen"),
    ("queen", "Queen", 20, 30, "Two on a queen; the most common size sold with queen sets"),
    ("king", "King", 20, 36, "Two on a king or California king"),
    ("euro", "Euro", 26, 26, "Square, propped behind sleeping pillows or used for reading in bed"),
    ("body", "Body", 20, 54, "One long pillow for side sleepers; best on a queen or bigger"),
    ("travel", "Travel", 12, 16, "Small pillow for trips, kids and neck support"),
]
PILLOW_BEDS = [("twin", "standard", 1), ("full", "standard", 2), ("queen", "queen", 2), ("king", "king", 2), ("king", "standard", 3), ("california-king", "king", 2)]
PILLOW_SOURCES = [("Sleep Foundation: pillow sizes", "https://www.sleepfoundation.org/pillows/pillow-sizes"),
                  ("Casper: pillow sizes", "https://casper.com/blog/pillow-sizes")]


PS_BEDS = [("twin", "standard"), ("full", "standard"), ("queen", "queen"), ("king", "king"), ("california-king", "king")]
PS_PILLOWS = [("standard", "Standard", 26), ("queen", "Queen", 30), ("king", "King", 36)]


def ps_geom(W, L):
    """Where every piece of the pillow scene goes, in a 760 × 640 frame at 6 px per inch. app.js repeats this math."""
    S, CX = 6, 380
    n = max(1, min(3, int((W + 2) // L)))
    spare = W - n * L
    step = (W - L) / (n - 1) if n > 1 and spare < 0 else L
    row = (n - 1) * step + L
    start = (W - row) / 2
    bw = W * S
    bx = CX - bw / 2
    rx = bx + start * S
    rug = min(720, bw + 210)
    zone = max(0, start * S - 8)
    g = {"rug": (CX - rug / 2, 318, rug, 300), "nsl": (bx - 144, 38, 120, 96), "nsr": (bx + bw + 24, 38, 120, 96),
         "frame": (bx - 8, 46, bw + 16, 500), "head": (bx - 14, 30, bw + 28, 26), "mat": (bx, 56, bw, 480),
         "duv": (bx - 7, 214, bw + 14, 336), "row": (rx, 190, row * S, 14), "bedline": (bx, 567, bw, 16),
         "spl": (bx + 4, 68, zone, 116), "spr": (rx + row * S + 4, 68, zone, 116)}
    for i in range(3):
        g[f"p{i}"] = (bx + (start + i * step) * S if i < n else 0, 64, L * S, 120)
    return n, spare, row, zone, g


def ps_style(box):
    x, y, w, h = box
    return f"left:{x / 7.6:.3f}%;top:{y / 6.4:.3f}%;width:{w / 7.6:.3f}%;height:{h / 6.4:.3f}%"


def pillow_scene(bed="queen", pil="queen"):
    """A bed seen from above with its pillows, to scale. Rendered for one pair; app.js lets the reader change both."""
    P = {x[0]: x for x in PS_PILLOWS}
    b, (_, pn, L) = BY_ID[bed], P[pil]
    n, spare, row, zone, g = ps_geom(b["w"], L)
    st = {k: ps_style(v) for k, v in g.items()}
    word = ["", "One", "Two", "Three"][n]
    verdict, cls = (("Room to spare", "good") if spare >= 6 else ("Fills the width", "good") if spare >= 0 else ("Snug fit", "tight"))
    sentence = (f"{spare / 2:g} in of open sheet on each side of the row." if spare > 0 else
                "The row matches the mattress edge to edge." if spare == 0 else
                f"They press together by {-spare:g} in, which still lies flat.")
    rec = dict(PS_BEDS)
    beds = "".join(f'<button type="button" data-psbed="{bid}" data-w="{BY_ID[bid]["w"]}" data-rec="{r}" style="--g:{BY_ID[bid]["w"]}" '
                   f'aria-pressed="{"true" if bid == bed else "false"}"><span>{"Cal King" if bid == "california-king" else e(BY_ID[bid]["name"])}</span><span data-len="{BY_ID[bid]["w"]}">{BY_ID[bid]["w"]} in</span></button>'
                   for bid, r in PS_BEDS)
    pils = "".join(f'<button type="button" data-pspil="{pid}" data-l="{l}" data-name="{nm}" aria-pressed="{"true" if pid == pil else "false"}">'
                   f'<span class="ps-mini" style="--w:{l * 2.5:g}px;width:var(--w)"></span><span class="ps-pn"><b>{nm}</b><span data-dims="20x{l}">20 × {l} in</span></span>'
                   f'<span class="ps-best"{"" if rec[bed] == pid else " hidden"}>Best match</span></button>'
                   for pid, nm, l in PS_PILLOWS)
    pillows = "".join(f'<div class="ps-pil" style="{st[f"p{i}"]};z-index:{5 + i}"{"" if i < n else " hidden"}></div>' for i in range(3))

    def hid(c):
        return "" if c else " hidden"
    return f'''<div class="tool ps" data-ps data-bed="{bed}" data-pil="{pil}">
  <div class="tool-controls">
    <div><div class="label">Mattress</div><div class="beds" role="group" aria-label="Mattress">{beds}</div></div>
    <div><div class="label">Pillow</div><div class="ps-pils" role="group" aria-label="Pillow">{pils}</div></div>
    <div class="ps-result" aria-live="polite">
      <span class="ps-verdict {cls}">{verdict}</span>
      <span class="ps-head">{word} {e(pn.lower())} pillow{"s" if n > 1 else ""}</span>
      <span class="ps-line">{sentence}</span>
    </div>
  </div>
  <figure class="tool-figure ps-fig">
    <div class="ps-scene" role="img" aria-label="Top view of a {e(b["name"])} bed with {n} {e(pn)} pillows, nightstands and a rug, drawn to scale">
      <div class="ps-wall"></div>
      <div class="ps-rug" style="{st["rug"]}"></div>
      <div class="ps-ns" style="{st["nsl"]}"><i class="ps-lamp"></i></div>
      <div class="ps-ns" style="{st["nsr"]}"><i class="ps-lamp"></i><i class="ps-book"></i></div>
      <div class="ps-frame" style="{st["frame"]}"></div>
      <div class="ps-head-b" style="{st["head"]}"></div>
      <div class="ps-mat" style="{st["mat"]}"></div>
      <div class="ps-duv" style="{st["duv"]}"><i></i></div>
      <div class="ps-spare" style="{st["spl"]}"{hid(spare > 0)}><b{hid(zone >= 46)}>+{spare / 2:g} in</b></div>
      <div class="ps-spare" style="{st["spr"]}"{hid(spare > 0)}><b{hid(zone >= 46)}>+{spare / 2:g} in</b></div>
      {pillows}
      <div class="ps-dim" style="{st["row"]}"></div>
      <span class="ps-chip ps-rowlab">{n} × {L} in = {n * L} in</span>
      <span class="ps-chip ps-over"{hid(spare < 0)}>Pressed together {-spare:g} in</span>
      <div class="ps-dim ps-dim-w" style="{st["bedline"]}"></div>
      <span class="ps-chip ps-bedlab">{e(b["name"])} mattress · {b["w"]} in</span>
    </div>
    <figcaption class="fine">Top view, drawn to scale. Nightstands are 20 in wide.</figcaption>
  </figure>
</div>'''


def pillows_page():
    P = {x[0]: x for x in PILLOWS}
    rows = "".join(f'<tr><td><b>{e(n)}</b></td><td class="m">{d} × {w} in</td><td class="m hide-sm">{round(d * 2.54)} × {cm(w)} cm</td><td>{e(use)}</td></tr>'
                   for _, n, d, w, use in PILLOWS)
    combos = " · ".join(f"{e(BY_ID[bid]['name'])}: {n} × {e(P[pid][1].lower())}" for bid, pid, n in PILLOW_BEDS)
    faq = [
        ("What size pillow is best for a queen bed?", "Two queen pillows (20 × 30 in) cover a 60 inch queen mattress almost edge to edge. Two standard pillows (20 × 26 in) also work and leave about 8 inches of mattress showing."),
        ("How many pillows go on a king bed?", "Two king pillows (20 × 36 in) or three standard pillows (20 × 26 in). Either way they span about 72 to 78 inches, the full width of a 76 inch king."),
        ("Do standard pillowcases fit queen pillows?", "Usually not well. A queen pillow is 4 inches longer than a standard one, so it needs a queen pillowcase (about 20 × 34 in) or a standard/queen case sold to fit both."),
        ("What size is a euro pillow?", "A euro pillow is square, 26 × 26 inches. Most people use them behind their sleeping pillows for sitting up in bed."),
        ("What size is a king pillow?", "A king pillow is 20 × 36 inches, 10 inches longer than a standard pillow. Two of them span a king or California king."),
    ]
    faq_h, schema = faq_html("pillows", faq)
    src = "".join(f'<li><a href="{u}" rel="nofollow">{e(t)}</a></li>' for t, u in PILLOW_SOURCES)
    body = f'''<section class="wrap" style="padding-top:8px">
  <h1>Pillow sizes</h1>
  <p class="lead">Standard, queen, king, euro and body pillow dimensions, and how many of each fit across your mattress, drawn to scale.</p>
  <div class="answer"><b>Short answer.</b> A standard pillow is 20 × 26 in, a queen 20 × 30 in and a king 20 × 36 in. Use one standard on a twin, two standards on a full, two queens on a queen and two kings (or three standards) on a king.</div>
  <div class="table-wrap"><table><thead><tr><th>Pillow</th><th>Size</th><th class="hide-sm">In cm</th><th>Use it for</th></tr></thead><tbody>{rows}</tbody></table></div>
  <p class="fine">Width × length of the pillow itself. Fill and brand change it by an inch or so.</p>
  <h2 style="margin:44px 0 8px">How many pillows fit your bed</h2>
  <p>Pick a mattress and a pillow. The bed is drawn to scale, so what you see is what fits.</p>
  {pillow_scene()}
  <p class="fine">The usual pairs: {combos}.</p>
</section>
{ad("pillows-1")}
<section class="wrap section" style="padding-top:0">
  <div class="prose"><p>Pick the sheets next in the <a href="/sheet-sizes/">sheet size chart</a>, or the headboard in <a href="/headboard-sizes/">headboard sizes</a>. To check the walkways around the bed in your own room, open the <a href="/room-planner/">room planner</a>.</p></div>
  {faq_h}
  <div class="prose"><h2>Sources</h2><ul>{src}</ul></div>
</section>'''
    return Page("/pillow-sizes/", "Pillow Sizes Chart: Standard, Queen, King and Euro (in and cm) | bedsizer",
                "Pillow sizes: standard 20x26 in, queen 20x30, king 20x36, euro 26x26 and body 20x54, with how many fit a twin, full, queen and king, drawn to scale.",
                body, schema=schema, crumbs=[("Bed sizes", "/bed-sizes/"), ("Pillow sizes", "/pillow-sizes/")])


HEADBOARDS = [  # bed, usual width (Casper), width range (Saatva), usual height above the mattress (Casper); checked December 2026
    ("twin", 41, (40, 42), 14), ("twin-xl", 41, (40, 42), 14), ("full", 56, (56, 58), 28),
    ("queen", 62, (62, 64), 28), ("king", 80, (78, 80), 58), ("california-king", 74, (74, 76), 58),
]
HEADBOARD_SOURCES = [("Casper: headboard sizes", "https://casper.com/blog/headboard-sizes/"),
                     ("Saatva: headboard sizes", "https://blog.saatva.com/headboard-sizes/")]


HS_BEDS = [("twin", "Twin", 38, 41), ("full", "Full", 54, 56), ("queen", "Queen", 60, 62),
           ("king", "King", 76, 80), ("california-king", "Cal King", 72, 74)]
HS_HEIGHTS = [(14, "Low"), (28, "Medium"), (58, "Tall")]
HS_DECK = 24  # 13 in frame + 11 in mattress, as in the drawings


def hs_geom(bw, hw, h):
    """Front view of a bed and headboard in a 150 × 114 inch frame (floor at y=0). app.js repeats this math."""
    cx, D = 75, HS_DECK
    bx, hx, top = cx - bw / 2, cx - hw / 2, D + h
    art = min(max(60, top + 6), 88)
    two = bw >= 50
    pw = bw / 2 - 5 if two else bw - 8
    g = {"legl": (hx + 3, 0, 2.2, D), "legr": (hx + hw - 5.2, 0, 2.2, D), "panel": (hx, D - 4, hw, h + 4),
         "frame": (bx - 1, 4, bw + 2, 9), "mat": (bx, 13, bw, 11),
         "nsl": (hx - 21, 0, 20, 25), "nsr": (hx + hw + 1, 0, 20, 25),
         "lampl": (hx - 18, 25, 14, 20), "lampr": (hx + hw + 4, 25, 14, 20), "art": (cx - 18, art, 36, 20),
         "gl": (bx - 0.5, D, 1, h + 5), "gr": (bx + bw - 0.5, D, 1, h + 5),
         "dimw": (hx, top + 1, hw, 4), "dimh": (hx + hw - 7, D, 3, h),
         "p0": (bx + (3 if two else 4), D - 2, pw, 9), "p1": (bx + 3 + pw + 4, D - 2, pw, 9)}
    chips = {"cw": (cx, top + 3), "ch": (hx + hw - 9, D + h / 2), "cm": (cx, 8.5)}
    return two, g, chips


def hs_box(b):
    x, y, w, h = b
    return f"left:{x / 1.5:.3f}%;top:{(110 - y - h) / 1.14:.3f}%;width:{w / 1.5:.3f}%;height:{h / 1.14:.3f}%"


def hs_pt(p):
    return f"left:{p[0] / 1.5:.3f}%;top:{(110 - p[1]) / 1.14:.3f}%"


def hs_verdict(over):
    if over < 0:
        return "no", "Narrower than the mattress"
    if over <= 3:
        return "good", "Lines up with the mattress"
    if over <= 6:
        return "tight", "Runs a little past the bed"
    return "no", "Too wide for this bed"


def hs_tuft(hw, h):
    return f"background-size:{900 / hw:.2f}% {900 / (h + 4):.2f}%,100% 100%"


def headboard_scene(bed="queen", hb="queen", h=28):
    """A bed and headboard from the foot, to scale, with nightstands. app.js lets the reader change all three."""
    B = {x[0]: x for x in HS_BEDS}
    _, bn, bw, _ = B[bed]
    _, hn, _, hw = B[hb]
    two, g, chips = hs_geom(bw, hw, h)
    over = (hw - bw) / 2
    vc, vt = hs_verdict(over)
    st = {k: hs_box(v) for k, v in g.items()}
    cp = {k: hs_pt(v) for k, v in chips.items()}

    def btns(attr, items, cur):
        return "".join(f'<button type="button" data-{attr}="{v}" aria-pressed="{"true" if v == cur else "false"}" style="--g:1"{x}>'
                       f'<span>{a}</span><span data-len="{n}">{n} in</span></button>' for v, a, n, x in items)
    beds = btns("hsbed", [(k, nm, w, f' data-w="{w}" data-rec="{k}"') for k, nm, w, _ in HS_BEDS], bed)
    hbs = btns("hshb", [(k, nm, w, f' data-w="{w}" data-name="{nm}"') for k, nm, _, w in HS_BEDS], hb)
    hts = btns("hsh", [(str(v), nm, v, "") for v, nm in HS_HEIGHTS], str(h))
    hidden = "" if two else " hidden"
    return f'''<div class="tool hs" data-hs data-bed="{bed}" data-hb="{hb}" data-h="{h}">
  <div class="tool-controls">
    <div><div class="label">Mattress</div><div class="beds" role="group" aria-label="Mattress">{beds}</div></div>
    <div><div class="label">Headboard</div><div class="beds" role="group" aria-label="Headboard">{hbs}</div></div>
    <div><div class="label">Height above the mattress</div><div class="beds" role="group" aria-label="Headboard height">{hts}</div></div>
    <div class="ps-result" aria-live="polite">
      <span class="ps-head">{e(hn)} headboard on a {e(bn.lower() if bn != "Cal King" else "Cal King")} bed</span>
      <ul class="bs-checks">
        <li><span class="bs-k">Past the mattress, each side</span><b class="bs-v" data-v="over">{over:g} in</b><span class="bs-tag {vc}" data-t="over">{vt}</span></li>
        <li><span class="bs-k">Top of the headboard from the floor</span><b class="bs-v" data-v="top">{HS_DECK + h} in</b></li>
        <li><span class="bs-k">Wall for the bed and two nightstands</span><b class="bs-v" data-v="wall">{hw + 42} in</b></li>
      </ul>
    </div>
  </div>
  <figure class="tool-figure ps-fig">
    <div class="hs-scene" role="img" aria-label="Front view of a {e(bn)} bed with a {hw} inch {e(hn)} headboard, {h} in above the mattress, to scale">
      <div class="hs-floor"></div>
      <div class="hs-art" style="{st["art"]}"><i></i></div>
      <div class="hs-ns" style="{st["nsl"]}"></div><div class="hs-ns" style="{st["nsr"]}"></div>
      <div class="hs-lamp" style="{st["lampl"]}"></div><div class="hs-lamp" style="{st["lampr"]}"></div>
      <div class="hs-leg" style="{st["legl"]}"></div><div class="hs-leg" style="{st["legr"]}"></div>
      <div class="hs-panel" style="{st["panel"]};{hs_tuft(hw, h)}"></div>
      <div class="hs-pil" style="{st["p0"]}"></div><div class="hs-pil" style="{st["p1"]}"{hidden}></div>
      <div class="hs-frame" style="{st["frame"]}"></div>
      <div class="hs-mat" style="{st["mat"]}"></div>
      <div class="hs-guide {vc}" style="{st["gl"]}"></div><div class="hs-guide {vc}" style="{st["gr"]}"></div>
      <div class="ps-dim" style="{st["dimw"]}"></div>
      <div class="bs-vdim hs-vdim" style="{st["dimh"]}"></div>
      <span class="ps-chip hs-chip" style="{cp["cw"]}">{hw} in headboard</span>
      <span class="ps-chip hs-chip hs-r" style="{cp["ch"]}">{h} in{" above mattress" if h >= 20 else ""}</span>
      <span class="ps-chip hs-chip" style="{cp["cm"]}">{bw} in mattress</span>
    </div>
    <figcaption class="fine">Front view, drawn to scale: a 13 in frame with an 11 in mattress, 20 in nightstands. The dashed lines mark the mattress edges.</figcaption>
  </figure>
</div>'''


def headboards_page():
    rows = ""
    for bid, w, (lo, hi), h in HEADBOARDS:
        b = BY_ID[bid]
        rows += (f'<tr><td><a href="/bed-sizes/{bid}/">{e(b["name"])}</a><small class="sub">{fmt(b["w"])} in mattress</small></td>'
                 f'<td class="m">{w} in</td><td class="m">{lo}–{hi} in</td><td class="m">{h} in</td></tr>')
    faq = [
        ("How wide is a queen headboard?", "About 62 inches, so 1 inch past each side of a 60 inch queen mattress. Most queen headboards are 62 to 64 inches wide."),
        ("How wide is a king headboard?", "About 78 to 80 inches for a 76 inch king. A California king headboard is narrower, 74 to 76 inches, because the mattress is 72 inches wide."),
        ("Will a queen headboard fit a full bed?", "It will mount on most full frames, but at 62 to 64 inches it is 8 to 10 inches wider than a 54 inch full mattress, so it overhangs about 4 to 5 inches on each side. Many headboards are sold as full/queen for that reason."),
        ("Can a king headboard go on a California king?", "Only loosely. A king headboard (78 to 80 inches) is 6 to 8 inches wider than a 72 inch California king mattress, and the bolt holes on the frame may not line up."),
        ("How tall should a headboard be?", "There is no standard. Casper lists about 14 inches above the mattress for a twin, 28 for a full or queen and 58 for a king; low headboards are 10 to 12 inches and tall ones 65 to 70 inches."),
    ]
    faq_h, schema = faq_html("headboards", faq)
    src = "".join(f'<li><a href="{u}" rel="nofollow">{e(t)}</a></li>' for t, u in HEADBOARD_SOURCES)
    body = f'''<section class="wrap" style="padding-top:8px">
  <h1>Headboard sizes</h1>
  <p class="lead">How wide a headboard is for each bed, how much past the mattress it runs, and how tall headboards usually stand.</p>
  <div class="answer"><b>Short answer.</b> A headboard is 0 to 4 inches wider than its mattress: about 41 in for a twin, 56 in for a full, 62 in for a queen, 78–80 in for a king and 74–76 in for a California king.</div>
  <div class="table-wrap"><table class="hb"><thead><tr><th>Bed</th><th>Usual width</th><th>Range sold</th><th>Height above mattress</th></tr></thead><tbody>{rows}</tbody></table></div>
  <p class="fine">Usual width and height from Casper; width range from Saatva. Height has no standard and changes a lot between models.</p>
  <h2 style="margin:44px 0 8px">Try a headboard on your bed</h2>
  <p>Pick the mattress, the headboard and its height. The drawing is to scale, so you can see how far a headboard runs past the bed, as when a queen headboard goes on a full.</p>
  {headboard_scene()}
  <p>A headboard adds about 2 in to the bed's length, or 4 × 8 in with a footboard too. To see that in your own room, open the <a href="/room-planner/">room planner</a>.</p>
</section>
{ad("headboards-1")}
<section class="wrap section" style="padding-top:0">
  <div class="prose"><p>Measure the whole bed, headboard included, in <a href="/bed-frame-sizes/">bed frame sizes</a>, and dress it with the right <a href="/pillow-sizes/">pillows</a>. How much of the headboard shows depends on the mattress: see <a href="/bed-height/">bed height</a>.</p></div>
  {faq_h}
  <div class="prose"><h2>Sources</h2><ul>{src}</ul></div>
</section>'''
    return Page("/headboard-sizes/", "Headboard Sizes: Width and Height for Twin, Full, Queen and King | bedsizer",
                "Headboard sizes by bed: twin 41 in, full 56 in, queen 62 in, king 78-80 in, California king 74-76 in, plus usual heights, drawn to scale.",
                body, schema=schema, crumbs=[("Bed sizes", "/bed-sizes/"), ("Headboard sizes", "/headboard-sizes/")])


def src_list(items):
    return "".join(f'<li><a href="{u}" rel="nofollow">{e(t)}</a></li>' for t, u in items)


def plain_lineup(beds, scale=1.6):
    """Like lineup(), for sizes that have no page of their own (RV, bunk), so nothing links."""
    return '<div class="lineup">' + "".join(
        f'<div class="lu">{svg("single-" + b["id"] + "-" + str(scale), {"kind": "single", "bed": b, "scale": scale, "selected": False})}'
        f'<strong>{e(b["name"])}</strong><span class="mono">{fmt(b["w"])} × {fmt(b["l"])} in</span></div>' for b in beds) + "</div>"


RV_SIZES = [  # Sleep Foundation, RV mattress sizes, checked December 2026: (id, name, sizes sold, drawn size)
    ("rv-bunk", "RV bunk", ["28 × 75", "30 × 75", "30 × 80", "34 × 75", "35 × 79"], (34, 75)),
    ("rv-three-quarter", "Three-quarter", ["48 × 75", "48 × 80"], (48, 75)),
    ("rv-full", "RV full", ["53 × 75", "54 × 75", "55 × 75"], (54, 75)),
    ("rv-short-queen", "RV short queen", ["60 × 74", "60 × 75"], (60, 75)),
    ("rv-queen", "RV queen", ["60 × 80"], (60, 80)),
    ("rv-short-king", "RV short king", ["72 × 75"], (72, 75)),
    ("rv-king", "RV king", ["72 × 80"], (72, 80)),
    ("rv-cal-king", "RV California king", ["72 × 84"], (72, 84)),
]
RV_SOURCES = [("Sleep Foundation: RV mattress sizes", "https://www.sleepfoundation.org/mattress-sizes/rv-mattresses")]


def rv_page():
    rows = "".join(f'<tr><td><b>{e(n)}</b></td><td class="m">{", ".join(x + " in" for x in sz)}</td><td class="m">{"same as home" if (w, l) in ((60, 80), (72, 84)) and n != "RV king" else ""}</td></tr>'
                   for _, n, sz, (w, l) in RV_SIZES)
    beds = [{"id": i, "name": n, "w": w, "l": l, "split": False} for i, n, _, (w, l) in RV_SIZES]
    faq = [
        ("What size is an RV short queen mattress?", "60 × 74 or 60 × 75 inches: as wide as a home queen but 5 to 6 inches shorter, so home queen fitted sheets are loose at the foot."),
        ("Is an RV king the same as a regular king?", "No. An RV king is 72 × 80 inches, 4 inches narrower than a standard 76 × 80 inch king. Some RVs use a 72 × 75 inch short king instead."),
        ("What is a three-quarter mattress?", "A size between a twin and a full, usually 48 × 75 inches. It shows up in older campers and some guest beds."),
        ("How do I know which RV mattress I need?", "Measure the platform, not the old mattress: width and length at the widest points, and check for rounded or cut corners. RV sizes vary by maker, so a one-inch difference matters."),
    ]
    faq_h, schema = faq_html("rv", faq)
    body = f'''<section class="wrap" style="padding-top:8px">
  <h1>RV mattress sizes</h1>
  <p class="lead">Campers and motorhomes use shorter and narrower beds than houses. Here is every common RV size, drawn to the same scale.</p>
  <div class="answer"><b>Short answer.</b> The most common RV bed is the short queen, 60 × 75 in (some are 60 × 74). An RV king is 72 × 80 in, 4 in narrower than a home king, and an RV bunk runs from 28 to 35 in wide.</div>
  <div class="table-wrap"><table><thead><tr><th>RV size</th><th>Sizes sold (width × length)</th><th>Note</th></tr></thead><tbody>{rows}</tbody></table></div>
  <p class="fine">RV sizes vary by maker. Measure the bed platform before you buy.</p>
  <h2 style="margin:40px 0 8px">RV sizes side by side</h2>
  {plain_lineup(beds, 1.6)}
  <p>Compare them with house sizes on the <a href="/bed-sizes/">bed size chart</a>, or see the <a href="/bed-sizes/rv-short-queen/">RV short queen</a> in a room.</p>
</section>
{ad("rv-1")}
<section class="wrap section" style="padding-top:0">{faq_h}<div class="prose"><h2>Sources</h2><ul>{src_list(RV_SOURCES)}</ul></div></section>'''
    return Page("/rv-mattress-sizes/", "RV Mattress Sizes: Short Queen, RV King, Bunk and Three-Quarter | bedsizer",
                "RV mattress sizes drawn to scale: short queen 60x75 in, RV king 72x80, short king 72x75, RV bunk 28-35 in wide, three-quarter 48x75.",
                body, schema=schema, crumbs=[("Bed sizes", "/bed-sizes/"), ("RV mattress sizes", "/rv-mattress-sizes/")])


MURPHY = {  # Amerisleep murphy bed guide, checked December 2026: size -> (height, width, depth, projection) ranges in inches
    "vertical": [("Twin", (82, 87), (43, 46), (12, 21), (80, 82)), ("Twin XL", (87, 89), (43, 46), (12, 21), (85, 87)),
                 ("Full", (82, 87), (57, 61), (12, 21), (80, 82)), ("Queen", (87, 89), (64, 68), (12, 21), (85, 87)),
                 ("King", (89, 92), (80, 86), (12, 21), (85, 87))],
    "horizontal": [("Twin", (45, 48), (80, 85), (16, 20), (44, 46)), ("Twin XL", (45, 48), (85, 90), (16, 20), (44, 46)),
                   ("Full", (62, 64), (80, 85), (16, 20), (58, 60)), ("Queen", (68, 70), (85, 90), (16, 20), (65, 68))],
}
MURPHY_SOURCES = [("Amerisleep: murphy bed sizes and dimensions", "https://amerisleep.com/blog/murphy-bed-sizes-and-dimensions-guide/"),
                  ("Casper: murphy bed dimensions", "https://casper.com/blog/murphy-bed-dimensions")]


MB_SIZES = {  # height, wall width, depth, open from the wall (upper end of Amerisleep's ranges, depth typical)
    "vertical": {"twin": (85, 46, 16, 82), "full": (85, 61, 16, 82), "queen": (88, 68, 16, 87), "king": (91, 86, 16, 87)},
    "horizontal": {"twin": (47, 85, 18, 46), "full": (63, 85, 18, 60), "queen": (69, 90, 18, 68)},
}
MB_ROOMS = [96, 108, 120, 132, 144]


def mb_verdict(walk):
    if walk >= 30:
        return "good", "Room to walk past"
    if walk >= 24:
        return "tight", "Tight walkway"
    return "no", "Too tight to walk past"


def mb_geom(h, d, p, room, open_):
    W = 4
    g = {"far": (W + room, 0, 150 - W - room, 96), "cab": (W, 0, d, h),
         "bframe": (W + 2, 8, p - 2, 4), "bmat": (W + 2, 12, p - 4, 10), "bpil": (W + 4, 21, 18, 5), "bleg": (W + p - 6, 0, 3, 8),
         "ghost": (W, 0, p, 1.5), "walk": (W + p, 0, max(0, room - p), 1.5),
         "dimp": (W, 29, p, 3), "dimw": (W + p, 73, max(0, room - p), 3), "dimr": (W, 88, room, 3),
         "person": (W + p + (room - p) / 2 - 8, 0, 16, 69)}
    chips = {"cp": (W + p / 2, 30.5), "cw": (W + p + max(0, room - p) / 2, 74.5), "cr": (W + room / 2, 89.5), "ch": (W + d + 2, h - 5)}
    return g, chips


def mb_box(b):
    x, y, w, h = b
    return f"left:{x / 1.5:.3f}%;top:{(102 - y - h) / 1.05:.3f}%;width:{w / 1.5:.3f}%;height:{h / 1.05:.3f}%"


def mb_pt(p):
    return f"left:{p[0] / 1.5:.3f}%;top:{(102 - p[1]) / 1.05:.3f}%"


def murphy_scene(kind="vertical", size="queen", room=120, open_=True):
    """A murphy bed from the side in a room, to scale, open or closed. app.js lets the reader change it."""
    h, ww, d, p = MB_SIZES[kind][size]
    walk = room - p
    vc, vt = mb_verdict(walk)
    g, chips = mb_geom(h, d, p, room, open_)
    st = {k: mb_box(v) for k, v in g.items()}
    cp = {k: mb_pt(v) for k, v in chips.items()}

    def btns(attr, items, cur):
        return "".join(f'<button type="button" data-{attr}="{v}" aria-pressed="{"true" if v == cur else "false"}" style="--g:1"{x}>'
                       f'<span>{a}</span><span>{b}</span></button>' for v, a, b, x in items)
    kinds = btns("mbk", [("vertical", "Vertical", "folds up by the head", ""), ("horizontal", "Horizontal", "folds up by the side", "")], kind)
    def opens(k):
        q = MB_SIZES[kind].get(k, MB_SIZES["vertical"][k])[3]
        return f'opens <span data-len="{q}">{q} in</span>'
    sizes = btns("mbs", [(k, k.title(), opens(k), "" if k in MB_SIZES[kind] else " hidden") for k in ("twin", "full", "queen", "king")], size)
    rooms = btns("mbr", [(r, f"{r // 12} ft", f'<span data-len="{r}">{r} in</span>', "") for r in MB_ROOMS], room)
    states = btns("mbo", [("open", "Open", "ready to sleep", ""), ("closed", "Closed", "folded away", "")], "open" if open_ else "closed")
    data = json.dumps(MB_SIZES)
    hid = "" if open_ else " hidden"
    return f'''<div class="tool mb" data-mb data-kind="{kind}" data-size="{size}" data-mbroom="{room}" data-open="{"open" if open_ else "closed"}">
  <div class="tool-controls">
    <div><div class="label">Type</div><div class="beds" role="group" aria-label="Murphy bed type">{kinds}</div></div>
    <div><div class="label">Size</div><div class="beds mb-sizes" role="group" aria-label="Size">{sizes}</div></div>
    <div><div class="label">Room depth, from the bed's wall</div><div class="beds" role="group" aria-label="Room depth">{rooms}</div></div>
    <div><div class="label">Show it</div><div class="beds" role="group" aria-label="Open or closed">{states}</div></div>
    <div class="ps-result" aria-live="polite">
      <span class="ps-head">{e(kind.title())} {size}: {vt.lower()}</span>
      <ul class="bs-checks">
        <li><span class="bs-k">Open, from the wall</span><b class="bs-v" data-v="p">{p} in</b></li>
        <li><span class="bs-k">Walkway at the foot</span><b class="bs-v" data-v="walk">{walk} in</b><span class="bs-tag {vc}" data-t="walk">{vt}</span></li>
        <li><span class="bs-k">Closed: cabinet</span><b class="bs-v" data-v="cab">{h} × {ww} × {d} in</b></li>
      </ul>
    </div>
  </div>
  <figure class="tool-figure ps-fig">
    <div class="mb-scene" role="img" aria-label="Side view of a {kind} {size} murphy bed in a room {room} in deep, to scale">
      <div class="mb-wall"></div><div class="mb-ceil"></div><div class="hs-floor"></div>
      <div class="mb-far" style="{st["far"]}"></div>
      <div class="mb-walk {vc}" style="{st["walk"]}"></div>
      <div class="mb-ghost" style="{st["ghost"]}"{"" if not open_ else " hidden"}></div>
      <div class="mb-bed" data-open{hid}>
        <div class="hs-leg" style="{st["bleg"]}"></div>
        <div class="hs-frame" style="{st["bframe"]}"></div>
        <div class="mb-mat" style="{st["bmat"]}"></div>
        <div class="hs-pil" style="{st["bpil"]}"></div>
      </div>
      <div class="mb-cab{" shut" if not open_ else ""}" style="{st["cab"]}"></div>
      <div class="bs-adult hu mb-person" style="{st["person"]}"{"" if walk >= 18 else " hidden"}><i class="hu-legs"></i><i class="hu-shoes"></i><i class="hu-arms"></i><i class="hu-body"></i><i class="hu-neck"></i><i class="hu-head"></i><i class="hu-hair"></i></div>
      <div class="ps-dim mb-dimp" style="{st["dimp"]}"></div>
      <div class="ps-dim mb-dimw {vc}" style="{st["dimw"]}"></div>
      <div class="ps-dim mb-dimr" style="{st["dimr"]}"></div>
      <span class="ps-chip hs-chip" style="{cp["cp"]}">{"" if open_ else "Opens to "}{p} in from the wall</span>
      <span class="ps-chip hs-chip {vc}" style="{cp["cw"]}">{walk} in walkway</span>
      <span class="ps-chip hs-chip bs-dark" style="{cp["cr"]}">Room {room // 12} ft deep</span>
      <span class="ps-chip hs-chip ht-l" style="{cp["ch"]}">{h} in tall</span>
    </div>
    <figcaption class="fine">Side view, drawn to scale under an 8 ft ceiling. Sizes are the upper end of Amerisleep's ranges, so most models are the same or a little smaller. The person is 5 ft 9 in.</figcaption>
  </figure>
  <script type="application/json" class="mb-data">{data}</script>
</div>'''


def murphy_page():
    def r2(a):
        return f"{a[0]}–{a[1]}"
    def table(kind):
        return ("<div class=\"table-wrap\"><table class=\"mb-t\"><thead><tr><th>Size</th><th>Cabinet height</th><th>Wall width</th><th>Cabinet depth</th><th>Open, from the wall</th><th>Room depth for a 24 in walkway</th></tr></thead><tbody>"
                + "".join(f'<tr><td><b>{n}</b></td><td class="m">{r2(h)} in</td><td class="m">{r2(w)} in</td><td class="m">{r2(d)} in</td><td class="m">{r2(p)} in</td><td class="m">{ft_in(p[1] + 24)}</td></tr>'
                          for n, h, w, d, p in MURPHY[kind]) + "</tbody></table></div>")
    faq = [
        ("How much space do you need for a queen murphy bed?", "A vertical queen opens about 85 to 87 inches from the wall and needs a wall about 64 to 68 inches wide. Add 24 inches to walk past the foot, so plan on a room at least 9 ft 3 in deep."),
        ("What is the difference between a vertical and a horizontal murphy bed?", "A vertical bed folds up by its head, so it is tall and narrow and opens far into the room. A horizontal bed folds up by its side, so it is wide and low. A horizontal queen opens about 65 to 68 inches from the wall, roughly 20 inches less than a vertical queen."),
        ("Will a murphy bed fit under an 8 ft ceiling?", "Usually yes. Vertical cabinets are about 82 to 92 inches tall, and an 8 ft ceiling is 96 inches. Horizontal models are 45 to 70 inches tall and suit low ceilings, windows or sloped walls."),
        ("Can I use a regular mattress in a murphy bed?", "Most murphy beds take a standard-size mattress, but each model sets a maximum thickness so the bed still folds shut. Check that limit before you buy."),
    ]
    faq_h, schema = faq_html("murphy", faq)
    body = f'''<section class="wrap" style="padding-top:8px">
  <h1>Murphy bed dimensions</h1>
  <p class="lead">How big a murphy bed is closed, how far it reaches into the room when open, and how deep the room has to be.</p>
  <div class="answer"><b>Short answer.</b> A vertical queen murphy bed is about 87–89 in tall and 64–68 in wide closed, and opens 85–87 in from the wall. A horizontal queen is 68–70 in tall, 85–90 in wide and opens 65–68 in.</div>
  <h2 style="margin:36px 0 12px">Vertical murphy beds</h2>
  {table("vertical")}
  <h2 style="margin:36px 0 12px">Horizontal murphy beds</h2>
  {table("horizontal")}
  <p class="fine">Ranges from Amerisleep's guide. "Open, from the wall" already includes the cabinet depth. The last column is our addition: the open length plus 24 in to walk past the bed.</p>
  <h2 style="margin:40px 0 8px">Will a murphy bed fit your room?</h2>
  <p>Pick the type, the size and how deep your room is from the bed's wall. The drawing shows the bed open or folded away, and how much floor is left to walk past it.</p>
  {murphy_scene()}
  <p>To place it with the rest of your furniture, use the <a href="/room-planner/">room planner</a>. The mattress is a standard one: see <a href="/bed-sizes/twin/">twin</a>, <a href="/bed-sizes/full/">full</a> and <a href="/bed-sizes/queen/">queen</a> measurements, or <a href="/compare/full-vs-queen/">full vs queen</a>.</p>
</section>
{ad("murphy-1")}
<section class="wrap section" style="padding-top:0">{faq_h}<div class="prose"><h2>Sources</h2><ul>{src_list(MURPHY_SOURCES)}</ul></div></section>'''
    return Page("/murphy-bed-dimensions/", "Murphy Bed Dimensions: Queen, Full and Twin, Open and Closed | bedsizer",
                "Murphy bed dimensions: vertical queen 87-89 in tall, 64-68 in wide, opens 85-87 in from the wall; horizontal and twin, full and king sizes too, drawn to scale.",
                body, schema=schema, crumbs=[("Bed sizes", "/bed-sizes/"), ("Murphy bed dimensions", "/murphy-bed-dimensions/")])


BUNKS = [("twin-twin", "Twin", 38, "Twin", 38), ("twin-full", "Twin", 38, "Full", 54), ("full-full", "Full", 54, "Full", 54)]
BUNK_SOURCES = [("CPSC: bunk beds business guidance (16 CFR 1513)", "https://www.cpsc.gov/Business--Manufacturing/Business-Education/Business-Guidance/Bunk-Beds"),
                ("Amerisleep: bunk bed mattress sizes", "https://amerisleep.com/blog/bunk-bed-mattress-sizes/")]

BS_TYPES = [("twin-twin", "Twin", 38, "Twin", 38), ("twin-full", "Twin", 38, "Full", 54),
            ("full-full", "Full", 54, "Full", 54), ("twin-queen", "Twin", 38, "Queen", 60)]
BS_CEILS = [84, 90, 96, 108, 120]
BS_MATS = [5, 6, 7, 8]
BS_UP, BS_LOW, BS_LMT, BS_RAIL, BS_SIT = 52, 10, 8, 64, 28


def bs_ft(i):
    return f"{i // 12} ft" + (f" {i % 12} in" if i % 12 else "")


def bs_geom(uw, lw, ceil, t):
    """End view of a bunk in a 150 × 134 inch frame (floor at y=0, 4 in of floor below). app.js repeats this math."""
    cx, fw = 78, max(uw, lw) + 4
    fx = cx - fw / 2
    head = ceil - BS_UP - t
    g = {"slab": (0, ceil, 150, 134), "postl": (fx, 0, 3, BS_RAIL + 2), "postr": (fx + fw - 3, 0, 3, BS_RAIL + 2),
         "ldeck": (fx, BS_LOW - 3, fw, 3), "lmat": (cx - lw / 2, BS_LOW, lw, BS_LMT),
         "udeck": (fx, BS_UP - 3, fw, 3), "umat": (cx - uw / 2, BS_UP, uw, t), "rail": (fx, BS_RAIL - 3, fw, 3),
         "ladder": (fx + fw + 1, 0, 8, BS_RAIL), "kid": (cx + uw / 2 - 17, BS_UP + t, 12, BS_SIT),
         "adult": (8, 0, 16, 69), "dhead": (fx - 6, BS_UP + t, 4, head),
         "dlow": (cx - lw / 2 + 3, BS_LOW + BS_LMT, 4, BS_UP - 3 - BS_LOW - BS_LMT)}
    chips = {"chead": (fx - 8, BS_UP + t + head / 2), "clow": (cx - lw / 2 + 9, (BS_LOW + BS_LMT + BS_UP - 3) / 2),
             "crail": (fx + fw + 11, BS_RAIL), "cceil": (3, ceil + 5)}
    return head, BS_RAIL - BS_UP - t, BS_UP - 3 - BS_LOW - BS_LMT, g, chips


def bs_box(b):
    x, y, w, h = b
    return f"left:{x / 1.5:.3f}%;top:{(130 - y - h) / 1.34:.3f}%;width:{w / 1.5:.3f}%;height:{h / 1.34:.3f}%"


def bs_pt(p):
    return f"left:{p[0] / 1.5:.3f}%;top:{(130 - p[1]) / 1.34:.3f}%"


def bs_verdicts(head, rail):
    hv = ("good", "Room to sit up") if head >= 33 else ("tight", "Kids can sit up, adults can't") if head >= 28 else ("no", "Too low to sit up")
    rv = ("good", "Meets the 5 in rule") if rail >= 5 else ("no", "Below the 5 in rule")
    return hv, rv


def bunk_scene(typ="twin-twin", ceil=96, t=6):
    """A bunk bed from the end, to scale, under a ceiling. Rendered for one setup; app.js lets the reader change it."""
    T = {x[0]: x for x in BS_TYPES}
    _, un, uw, ln, lw = T[typ]
    head, rail, low, g, chips = bs_geom(uw, lw, ceil, t)
    (hc, ht), (rc, rt) = bs_verdicts(head, rail)
    ok = hc != "no" and rc != "no"
    headline = f"Works with your {bs_ft(ceil)} ceiling" if ok else "Not right as set up"

    def btns(attr, items, cur):
        return "".join(f'<button type="button" data-{attr}="{v}" aria-pressed="{"true" if str(v) == str(cur) else "false"}" style="--g:1">'
                       f'<span>{a}</span><span>{b}</span></button>' for v, a, b in items)
    types = btns("bstype", [(k, f"{u} over", lo.lower()) for k, u, _, lo, _ in BS_TYPES], typ)
    ceils = btns("bsceil", [(c, bs_ft(c).replace(" in", "″").replace(" ft", "′"), f'<span data-len="{c}">{c} in</span>') for c in BS_CEILS], ceil)
    mats = btns("bsmat", [(m, nm, f'<span data-len="{m}">{m} in</span>') for m, nm in zip(BS_MATS, ["Thin", "Standard", "Thick", "Extra thick"])], t)
    st = {k: bs_box(v) for k, v in g.items()}
    cp = {k: bs_pt(v) for k, v in chips.items()}
    return f'''<div class="tool bs" data-bs data-type="{typ}" data-ceil="{ceil}" data-mat="{t}">
  <div class="tool-controls">
    <div><div class="label">Bunk</div><div class="beds bs-types" role="group" aria-label="Bunk type">{types}</div></div>
    <div><div class="label">Ceiling height</div><div class="beds" role="group" aria-label="Ceiling height">{ceils}</div></div>
    <div><div class="label">Top mattress thickness</div><div class="beds" role="group" aria-label="Top mattress thickness">{mats}</div></div>
    <div class="ps-result bs-result" aria-live="polite">
      <span class="ps-head">{headline}</span>
      <ul class="bs-checks">
        <li><span class="bs-k">Top bunk to ceiling</span><b class="bs-v" data-v="head">{head} in</b><span class="bs-tag {hc}" data-t="head">{ht}</span></li>
        <li><span class="bs-k">Guardrail above mattress</span><b class="bs-v" data-v="rail">{rail} in</b><span class="bs-tag {rc}" data-t="rail">{rt}</span></li>
        <li><span class="bs-k">Bottom bunk sitting room</span><b class="bs-v" data-v="low">{low} in</b><span class="bs-tag good">Room to sit up</span></li>
      </ul>
    </div>
  </div>
  <figure class="tool-figure ps-fig">
    <div class="bs-scene" role="img" aria-label="End view of a {un.lower()} over {ln.lower()} bunk bed under a {ceil} inch ceiling, to scale">
      <div class="bs-floor"></div>
      <div class="bs-adult hu" style="{st["adult"]}"><i class="hu-legs"></i><i class="hu-shoes"></i><i class="hu-arms"></i><i class="hu-body"></i><i class="hu-neck"></i><i class="hu-head"></i><i class="hu-hair"></i></div>
      <div class="bs-ladder" style="{st["ladder"]}"></div>
      <div class="bs-post" style="{st["postl"]}"></div><div class="bs-post" style="{st["postr"]}"></div>
      <div class="bs-deck" style="{st["ldeck"]}"></div>
      <div class="bs-mat" style="{st["lmat"]}"></div>
      <div class="bs-deck" style="{st["udeck"]}"></div>
      <div class="bs-mat" style="{st["umat"]}"></div>
      <div class="bs-kid hu hu-kid{" hit" if head < BS_SIT else ""}" style="{st["kid"]}"><i class="hu-arms"></i><i class="hu-body"></i><i class="hu-neck"></i><i class="hu-head"></i><i class="hu-hair"></i></div>
      <div class="bs-deck bs-rail" style="{st["rail"]}"></div>
      <div class="bs-slab" style="{st["slab"]}"></div>
      <div class="bs-vdim" style="{st["dhead"]}"></div>
      <div class="bs-vdim" style="{st["dlow"]}"></div>
      <span class="ps-chip bs-chip bs-r {hc}" style="{cp["chead"]}">{head} in to ceiling</span>
      <span class="ps-chip bs-chip" style="{cp["clow"]}">{low} in sitting room</span>
      <span class="ps-chip bs-chip {rc}" style="{cp["crail"]}">Rail +{rail} in</span>
      <span class="ps-chip bs-chip bs-dark" style="{cp["cceil"]}">{bs_ft(ceil)} ceiling</span>
    </div>
    <figcaption class="fine">End view, drawn to scale. Example frame: top deck 52 in, rail top 64 in, bottom deck 10 in with an 8 in mattress. The person standing is 5 ft 9 in; the child sitting up is about 28 in tall seated.</figcaption>
  </figure>
  <script type="application/json" class="bs-data">{json.dumps({k: [u, w, lo, l] for k, u, w, lo, l in BS_TYPES})}</script>
</div>'''



def bunk_page():
    faq = [
        ("What size mattress goes on a bunk bed?", "Most bunk beds take a standard twin (38 × 75 in). Twin-over-full bunks take a twin on top and a full (54 × 75 in) below; dorm-style bunks take twin XL (38 × 80 in). Use the size and the maximum thickness on the bed's label."),
        ("How thick can a top bunk mattress be?", "Only as thick as the maker allows. US rules require the guardrail to rise at least 5 inches above the top of the mattress, so a thicker mattress than the label says makes the rail too low."),
        ("How much ceiling height do you need for a bunk bed?", "Subtract the height of the top mattress surface from the ceiling. In our example frame (top deck 52 in, 6 in mattress) an 8 ft ceiling leaves 38 inches, enough to sit up. A 7 ft ceiling would leave 26 inches."),
        ("At what age can a child sleep on the top bunk?", "Safety guides advise keeping children under 6 off the upper bunk, and allowing only one person up there at a time."),
    ]
    faq_h, schema = faq_html("bunk", faq)
    body = f'''<section class="wrap" style="padding-top:8px">
  <h1>Bunk bed sizes</h1>
  <p class="lead">Which mattresses go on twin-over-twin, twin-over-full and full-over-full bunks, and how much room is left above each bed.</p>
  <div class="answer"><b>Short answer.</b> A standard bunk bed takes two twin mattresses (38 × 75 in). Twin-over-full takes a twin on top and a full (54 × 75 in) below. US rules require the top guardrails to rise at least 5 in above the mattress, so stay within the bed's listed mattress thickness.</div>
  <div class="table-wrap"><table><thead><tr><th>Bunk type</th><th>Top mattress</th><th>Bottom mattress</th></tr></thead><tbody>
    <tr><td><b>Twin over twin</b></td><td class="m">38 × 75 in</td><td class="m">38 × 75 in</td></tr>
    <tr><td><b>Twin XL over twin XL</b></td><td class="m">38 × 80 in</td><td class="m">38 × 80 in</td></tr>
    <tr><td><b>Twin over full</b></td><td class="m">38 × 75 in</td><td class="m">54 × 75 in</td></tr>
    <tr><td><b>Full over full</b></td><td class="m">54 × 75 in</td><td class="m">54 × 75 in</td></tr>
    <tr><td><b>Twin over queen</b></td><td class="m">38 × 75 in</td><td class="m">60 × 80 in</td></tr>
  </tbody></table></div>
  <h2 style="margin:40px 0 8px">Will a bunk bed fit under your ceiling?</h2>
  <p>Pick the bunk, your ceiling height and the top mattress. The drawing is to scale and checks the three numbers that matter: room to sit up on top, the guardrail rule and room to sit up below.</p>
  {bunk_scene()}
  <div class="prose"><h2>Safety rules that affect size</h2><ul>
    <li>The top bunk needs a guardrail on each side, and the tops of the rails must be at least 5 in above the mattress (CPSC, 16 CFR 1513).</li>
    <li>Bunks must be labeled with the right mattress size and thickness: use that label, not the frame's nominal size.</li>
    <li>A gap between mattress and frame is an entrapment risk. The mattress should fit snugly.</li></ul>
  <p>For the floor space it takes, a bunk uses the footprint of its bottom bed plus the frame: see <a href="/bed-frame-sizes/twin/">twin bed frame dimensions</a> and <a href="/bed-frame-sizes/full/">full</a>.</p></div>
  <p>To place the bunk in your room with a desk and a dresser, open the <a href="/room-planner/">room planner</a>. Choosing the bottom bunk? Compare <a href="/compare/twin-vs-full/">twin vs full</a>.</p>
</section>
{ad("bunk-1")}
<section class="wrap section" style="padding-top:0">{faq_h}<div class="prose"><h2>Sources</h2><ul>{src_list(BUNK_SOURCES)}</ul></div></section>'''
    return Page("/bunk-bed-sizes/", "Bunk Bed Sizes: Twin Over Twin, Twin Over Full, Full Over Full | bedsizer",
                "Bunk bed mattress sizes for twin over twin, twin over full and full over full, the 5 inch guardrail rule and how much ceiling room is left, drawn to scale.",
                body, schema=schema, crumbs=[("Bed sizes", "/bed-sizes/"), ("Bunk bed sizes", "/bunk-bed-sizes/")])


HEIGHT_SOURCES = [("Casper: bed height", "https://casper.com/blog/bed-height/")]


HT_FRAMES = [(7, "Low platform"), (14, "Standard"), (18, "Tall"), (22, "Extra tall")]
HT_MATS = [8, 10, 12, 14]
HT_PEOPLE = [60, 64, 68, 72, 76]
HT_SINK = 4  # how far the mattress edge sinks when you sit on it


def ht_calc(F, T, H):
    """Seat, knee height and thigh angle for someone H inches tall on a bed F + T inches high."""
    import math
    top = F + T
    seat = top - HT_SINK
    pop = H * 0.25 + 1  # floor to the back of the knee, seated, with shoes
    thigh = H * 0.245
    s = max(-0.8, min(0.8, (seat - pop) / thigh))
    return top, seat, pop, thigh, math.asin(s)


def ht_verdict(d):
    if d < -7:
        return "no", "Very low: knees well above your hips"
    if d < -2:
        return "tight", "Low: knees above your hips"
    if d <= 4:
        return "good", "Knees about level: a good height"
    if d <= 7:
        return "tight", "High: thighs slope down"
    return "no", "Very high: feet barely reach the floor"


def ht_geom(F, T, H):
    import math
    top, seat, pop, L, a = ht_calc(F, T, H)
    bx, bw = 8, 60
    hip = bx + bw - 4
    kx, ky = hip + L * math.cos(a), seat - L * math.sin(a)
    torso = H * 0.52 - 9
    g = {"head_b": (bx - 1, top - 4, bw + 2, 30), "frame": (bx - 1, 2, bw + 2, F - 2), "legl": (bx + 1, 0, 3, 3), "legr": (bx + bw - 4, 0, 3, 3),
         "mat": (bx, F, bw, T), "p0": (bx + 3, top - 1, 26, 7), "p1": (bx + 31, top - 1, 26, 7),
         "torso": (hip - 5, seat, 10, torso), "head": (hip - 4.5, seat + torso - 1, 9, 9), "arm": (hip + 1, seat + 2, 3.6, torso - 5),
         "thigh": (hip, seat - 3, L, 6), "shin": (kx - 2.25, 0, 4.5, ky), "foot": (kx - 2, 0, 10, 3),
         "topline": (bx, top - 0.25, 110 - bx, 0.5)}
    chips = {"cframe": (bx + bw / 2, F / 2 + 1), "cmat": (bx + bw / 2, F + T / 2), "ctop": (108, top + 3.2), "cknee": (kx + 4, min(ky - 6, top - 6))}
    return top, seat, pop, math.degrees(a), g, chips


def ht_box(b):
    x, y, w, h = b
    return f"left:{x / 1.1:.3f}%;top:{(78 - y - h) / 0.81:.3f}%;width:{w / 1.1:.3f}%;height:{h / 0.81:.3f}%"


def ht_pt(p):
    return f"left:{p[0] / 1.1:.3f}%;top:{(78 - p[1]) / 0.81:.3f}%"


def ht_feet(i):
    return f"{i // 12}′{i % 12}″"


def height_scene(F=14, T=12, H=68):
    """A bed from the foot with a person sitting on its edge, to scale: the knee test. app.js lets the reader change it."""
    top, seat, pop, ang, g, chips = ht_geom(F, T, H)
    vc, vt = ht_verdict(seat - pop)
    st = {k: ht_box(v) for k, v in g.items()}
    cp = {k: ht_pt(v) for k, v in chips.items()}

    def btns(attr, items, cur):
        return "".join(f'<button type="button" data-{attr}="{v}" aria-pressed="{"true" if v == cur else "false"}" style="--g:1">'
                       f'<span>{a}</span><span>{b}</span></button>' for v, a, b in items)
    frames = btns("htf", [(f, nm, f'<span data-len="{f}">{f} in</span>') for f, nm in HT_FRAMES], F)
    mats = btns("htt", [(t, f"{t}″", f'<span data-len="{t}">{t} in</span>') for t in HT_MATS], T)
    people = btns("hth", [(p, ht_feet(p), f'<span data-len="{p}">{p} in</span>') for p in HT_PEOPLE], H)
    return f'''<div class="tool ht" data-ht data-f="{F}" data-t="{T}" data-h="{H}">
  <div class="tool-controls">
    <div><div class="label">Frame height</div><div class="beds" role="group" aria-label="Frame height">{frames}</div></div>
    <div><div class="label">Mattress thickness</div><div class="beds" role="group" aria-label="Mattress thickness">{mats}</div></div>
    <div><div class="label">Your height</div><div class="beds" role="group" aria-label="Your height">{people}</div></div>
    <div class="ps-result" aria-live="polite">
      <span class="ps-head">{top} in from the floor</span>
      <ul class="bs-checks">
        <li><span class="bs-k">Sitting on the edge</span><b class="bs-v" data-v="knee">knee {pop:g} in</b><span class="bs-tag {vc}" data-t="sit">{vt}</span></li>
        <li><span class="bs-k">Fitted sheet pocket</span><b class="bs-v" data-v="pocket">{T + 1}–{T + 3} in</b></li>
      </ul>
    </div>
  </div>
  <figure class="tool-figure ps-fig">
    <div class="ht-scene" role="img" aria-label="End view of a bed {top} in high with a {ht_feet(H)} person sitting on its edge, to scale">
      <div class="hs-floor"></div>
      <div class="ht-hb" style="{st["head_b"]}"></div>
      <div class="hs-pil" style="{st["p0"]}"></div><div class="hs-pil" style="{st["p1"]}"></div>
      <div class="hs-leg" style="{st["legl"]}"></div><div class="hs-leg" style="{st["legr"]}"></div>
      <div class="hs-frame" style="{st["frame"]}"></div>
      <div class="ht-mat" style="{st["mat"]}"></div>
      <div class="ht-line" style="{st["topline"]}"></div>
      <div class="ht-p ht-torso" style="{st["torso"]}"></div>
      <div class="ht-p ht-head" style="{st["head"]}"><i></i></div>
      <div class="ht-p ht-shin" style="{st["shin"]}"></div>
      <div class="ht-p ht-foot" style="{st["foot"]}"></div>
      <div class="ht-p ht-thigh {vc}" style="{st["thigh"]};transform:rotate({ang:.2f}deg)"></div>
      <div class="ht-p ht-arm" style="{st["arm"]}"></div>
      <span class="ps-chip hs-chip" style="{cp["cframe"]}">Frame {F} in</span>
      <span class="ps-chip hs-chip" style="{cp["cmat"]}">Mattress {T} in</span>
      <span class="ps-chip hs-chip hs-r" style="{cp["ctop"]}">{top} in to the top</span>
      <span class="ps-chip hs-chip ht-l {vc}" style="{cp["cknee"]}">Knee {pop:g} in</span>
    </div>
    <figcaption class="fine">End view, drawn to scale. Knee height is estimated from body height (about a quarter of it, plus 1 in for shoes), and the mattress edge is taken to sink about 4 in when you sit.</figcaption>
  </figure>
</div>'''


def height_page():
    faq = [
        ("What is the standard bed height?", "About 25 inches from the floor to the top of the mattress, according to Casper: for example a 14 inch frame with an 11 inch mattress."),
        ("How do I know if my bed is the right height?", "Sit on the edge with your feet flat on the floor. Your knees should be at about a right angle. If they rise above your hips the bed is low; if your feet don't reach the floor, it is too high."),
        ("How thick is a standard mattress?", "Most mattresses are 8 to 14 inches thick. Thicker mattresses need deep-pocket sheets: see the sheet size chart."),
        ("How do I raise or lower a bed?", "Change the frame or the mattress. Casper's example: a 14 to 15 inch frame needs an 11 inch mattress to reach about 25 inches. A lower platform frame or a thinner mattress brings the bed down; bed risers or a thicker mattress bring it up."),
    ]
    faq_h, schema = faq_html("height", faq)
    body = f'''<section class="wrap" style="padding-top:8px">
  <h1>Bed height and mattress thickness</h1>
  <p class="lead">How high a bed usually is, how the frame and the mattress add up, and how to tell if yours suits you.</p>
  <div class="answer"><b>Short answer.</b> A standard bed is about 25 in from the floor to the top of the mattress. Mattresses are usually 8 to 14 in thick, so the frame makes up the rest: about 14 in for a standard bed.</div>
  <h2 style="margin:36px 0 8px">Is your bed the right height for you?</h2>
  <p>Pick the frame, the mattress and your height. The drawing does the knee test for you: sitting on the edge, your knees should be about level with your hips.</p>
  {height_scene()}
  <p class="fine">The 25 in standard and the 8–14 in mattress range are from Casper; the frame heights are typical examples.</p>
  <div class="prose"><h2>The knee test</h2><p>Sit on the edge of the mattress with your feet flat on the floor. Knees at about 90° means the height suits you. Taller people usually prefer a higher bed; a bed around 30 in or more can be hard to get into if you are shorter than average.</p>
  <p>A thicker mattress also needs deeper fitted sheets: check the pocket depth in the <a href="/sheet-sizes/">sheet size chart</a>.</p></div>
  <p>Height is one half of the fit; the other is how much floor the bed takes. Check that in the <a href="/room-planner/">room planner</a>.</p>
</section>
{ad("height-1")}
<section class="wrap section" style="padding-top:0">{faq_h}<div class="prose"><h2>Sources</h2><ul>{src_list(HEIGHT_SOURCES)}</ul></div></section>'''
    return Page("/bed-height/", "Bed Height and Mattress Thickness: What Is Standard? | bedsizer",
                "Standard bed height is about 25 in from floor to mattress top. See how frame and mattress thickness (8-14 in) add up, drawn to scale, plus the knee test.",
                body, schema=schema, crumbs=[("Bed sizes", "/bed-sizes/"), ("Bed height", "/bed-height/")])


BRAND_SIZES = ["twin", "twin-xl", "full", "queen", "king", "california-king"]


def brands_page():
    from datetime import date as _d
    checked = _d.fromisoformat(BRANDS["checked"])
    head = "".join(f"<th>{e(BY_ID[i]['name'])}<small>{fmt(BY_ID[i]['w'])} × {fmt(BY_ID[i]['l'])}</small></th>" for i in BRAND_SIZES)
    rows = ""
    diffs = []
    for br in BRANDS["brands"]:
        cells = ""
        for i in BRAND_SIZES:
            v = br["sizes"].get(i)
            if not v:
                cells += '<td class="m na">—</td>'
                continue
            std = (BY_ID[i]["w"], BY_ID[i]["l"])
            off = (v[0], v[1]) != std
            if off:
                diffs.append((br["name"], BY_ID[i]["name"], v, std))
            cells += f'<td class="m{" off" if off else ""}">{fmt(v[0])} × {fmt(v[1])}</td>'
        rows += (f'<tr><td><a href="{e(br["url"])}" rel="nofollow">{e(br["name"])}</a><small class="sub">{e(br["kind"])}</small></td>{cells}</tr>')
    notes = "".join(f"<li><b>{e(br['name'])}:</b> {e(br['note'])}</li>" for br in BRANDS["brands"] if br.get("note"))
    diff_txt = "; ".join(f"{n} lists its {sz.lower()} as {fmt(v[0])} × {fmt(v[1])} in" for n, sz, v, _ in diffs)
    full_vals = sorted({tuple(br["sizes"]["full"]) for br in BRANDS["brands"] if "full" in br["sizes"]})
    answer = (f"Brands agree on the queen (60 × 80 in), the king (76 × 80 in) and the California king (72 × 84 in). "
              f"The full is where they differ most: we found {len(full_vals)} different widths and lengths, from "
              f"{fmt(full_vals[0][0])} × {fmt(full_vals[0][1])} to {fmt(full_vals[-1][0])} × {fmt(full_vals[-1][1])} in. "
              "Check the listing before buying a full mattress for an existing frame.")
    faq = [
        ("Are all queen mattresses the same size?", "Every brand we checked that publishes a queen size gives 60 × 80 inches. Real mattresses can still be up to about an inch off, as several brands note."),
        ("Why is a Casper full 53 inches wide?", "Some brands make their full an inch narrower than the 54 inch standard. It still fits a full frame and full sheets."),
        ("Is a Tempur-Pedic full smaller?", "Tempur-Pedic lists its full as 53 × 74 inches, an inch narrower and an inch shorter than the usual 54 × 75."),
    ]
    faq_block, faq_schema = faq_html("brands", faq)
    body = f'''<section class="wrap" style="padding-top:8px">
  <h1>Mattress sizes by brand</h1>
  <p class="lead">What each brand says its mattresses measure, side by side with the US standard. Checked on each brand's own site on {checked.strftime("%B")} {checked.day}, {checked.year}.</p>
  <div class="answer"><b>Short answer.</b> {e(answer)}</div>
  <div class="table-wrap"><table class="brands"><thead><tr><th>Brand</th>{head}</tr></thead><tbody>{rows}</tbody></table></div>
  <p class="fine">Width × length in inches, as each brand publishes it. Highlighted cells differ from the standard size in the header. A dash means the brand's page does not list that size. Click a brand to see its source.</p>
  <div class="prose"><h2>What we noticed</h2>
  <p>{e(diff_txt)}.</p><ul>{notes}</ul>
  <p>IKEA has its own page, with frames and sheets: <a href="/ikea-bed-sizes/">IKEA bed sizes</a>.</p></div>
</section>
{ad("brands-1")}
<section class="wrap section" style="padding-top:0">{faq_block}</section>'''
    return Page("/mattress-sizes-by-brand/", "Mattress Sizes by Brand: Casper, Purple, Saatva and More | bedsizer",
                "Mattress dimensions as Casper, Purple, Saatva, Tempur-Pedic, Sleep Number, IKEA and others publish them, compared with the US standard sizes.",
                body, schema=[geo.brands_schema(sys.modules[__name__]), faq_schema], crumbs=[("Bed sizes", "/bed-sizes/"), ("Sizes by brand", "/mattress-sizes-by-brand/")])


PLANNER_KINDS = [("nightstands", "Nightstands", "20 × 16"), ("dresser", "Dresser", "60 × 18"), ("desk", "Desk", "48 × 24"),
                 ("wardrobe", "Wardrobe", "40 × 24"), ("bench", "Bench", "48 × 16"), ("chair", "Armchair", "30 × 30")]

PLANNER_FAQ = [
    ("How much space do you need around a bed?", "About 24 in (61 cm) on each side you get out of and 30 in (76 cm) at the foot is comfortable. Under 12 in (30 cm) most adults have to turn sideways to get by."),
    ("How much space should be between a bed and a dresser?", "Leave at least 30 in (76 cm) between the foot of the bed and a dresser so the drawers open and you can still walk past. 36 in (91 cm) feels roomy."),
    ("Does a queen bed fit in a 10 by 10 room with a dresser?", "Yes, if the dresser goes on a side wall. Facing the bed, an 18 in deep dresser leaves only about 18 in at the foot of a queen on a slim frame, which is tight. Check your own layout in the planner above."),
    ("How do I measure my bedroom for furniture?", "Measure wall to wall at floor level, then note where the door is and which way it swings, plus windows and radiators. Measure each piece of furniture at its widest point, including handles."),
]


def planner_static(W=144, L=144, bed="queen"):
    js = ("const P=require(process.argv[1]);const s=P.defaults(%d,%d,%s);"
          "process.stdout.write(JSON.stringify({svg:P.draw(s,'in','pl'),v:P.verdict(s,'in'),s:s}))") % (W, L, json.dumps(bed))
    res = subprocess.run(["node", "-e", js, str(ROOT / "static" / "planner.js")], capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def planner_page():
    st = planner_static()
    v = st["v"]
    beds = "".join(f'<button type="button" data-pbed="{b}" aria-pressed="{"true" if b == "queen" else "false"}" style="--g:{BY_ID[b]["w"]}">'
                   f'<span>{e(BY_ID[b]["name"].replace("California King", "Cal King"))}</span><span data-len="{BY_ID[b]["w"]}">{BY_ID[b]["w"]} in</span></button>'
                   for b in ("twin", "full", "queen", "king", "california-king"))
    chips = "".join(f'<button type="button" class="piece" data-pkind="{k}" aria-pressed="{"true" if k in ("nightstands", "dresser", "desk") else "false"}">'
                    f'<span class="box" aria-hidden="true"></span>{n} <span class="m">{d} in</span></button>' for k, n, d in PLANNER_KINDS)
    gaps = "".join(f'<li data-level="{g["level"]}"><span>{e(g["label"].capitalize())}</span><b>{round(g["gap"])} in</b></li>' for g in v["gaps"])
    faq, schema = faq_html("planner", PLANNER_FAQ)
    body = f'''<section class="wrap" style="padding-top:24px">
  <h1>Bedroom layout planner</h1>
  <p class="lead">Put your bed, nightstands, dresser and desk in your room, drawn to scale. Every walkway is measured, so you see the tight spots before you buy.</p>
  <div class="planner" data-planner='{{"W":144,"L":144,"bed":"queen"}}'>
    <div class="planner-controls">
      <div><div class="label" id="pl-bed">Bed</div><div class="beds" role="group" aria-labelledby="pl-bed">{beds}</div>
        <label class="ghost-pick" style="margin-top:12px"><span>Bed frame</span><span class="select"><select data-pframe>
          <option value="0x0">Mattress only</option><option value="2x2" selected>Slim frame, +2 in</option>
          <option value="4x4">Platform bed, +4 in</option><option value="4x8">Head and footboard, +4 × 8 in</option></select></span></label></div>
      <div class="pl-dims"><label><span class="label">Room width</span><input class="size-input" data-pdim="W" inputmode="decimal" value="12 ft" aria-label="Room width"></label>
        <span class="x" aria-hidden="true">×</span>
        <label><span class="label">Room length</span><input class="size-input" data-pdim="L" inputmode="decimal" value="12 ft" aria-label="Room length"></label></div>
      <div><div class="label" id="pl-furn">Furniture</div><div class="pieces" role="group" aria-labelledby="pl-furn">{chips}</div>
        <details class="custom-piece"><summary>+ Add a piece with your own size</summary>
          <div class="custom-row"><input data-cname placeholder="Name" aria-label="Piece name" maxlength="18">
          <input data-cw placeholder="Width: 36 in" inputmode="decimal" aria-label="Piece width">
          <input data-cd placeholder="Depth: 18 in" inputmode="decimal" aria-label="Piece depth">
          <button type="button" data-padd>Add</button></div></details>
        <p class="hint">Drag any piece to move it. Tap it to turn it.</p></div>
      <label class="ghost-pick"><span>Door on the</span><span class="select"><select data-pdoor>
        <option value="left" selected>Left wall</option><option value="right">Right wall</option><option value="bottom">Wall facing the bed</option></select></span></label>
      <div class="share-box"><button type="button" class="share" data-pshare><svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true"><path d="M10 14a5 5 0 0 0 7.07 0l3-3a5 5 0 0 0-7.07-7.07l-1.5 1.5M14 10a5 5 0 0 0-7.07 0l-3 3a5 5 0 0 0 7.07 7.07l1.5-1.5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg><span>Copy a link to this room</span></button></div>
      <div class="dl-row"><button type="button" class="ghost-btn" data-dl="png">Download the plan (PNG)</button><button type="button" class="ghost-btn" data-dl="print">Print or save as PDF</button></div>
    </div>
    <figure class="planner-figure">
      <div class="drawing-box"><div class="planner-drawing">{st["svg"]}</div></div>
      <div class="planner-result">
        <div class="planner-verdict" data-level="{v["level"]}"><div class="pv-head" data-pv-head>{e(v["head"])}</div><p data-pv-line>{e(v["line"])}</p></div>
        <ul class="pv-list" data-pv-list>{gaps}</ul>
      </div>
      <p class="fine">Comfortable means 24 in (61 cm) to walk past and 30 in (76 cm) at the foot of the bed. Under 12 in (30 cm) counts as too tight. Furniture sizes are typical; type your own for an exact answer.</p>
    </figure>
  </div>
  <h2 style="margin:56px 0 12px">Typical bedroom furniture sizes</h2>
  <div class="table-wrap"><table><thead><tr><th>Piece</th><th>Typical width × depth</th><th>Space to leave in front</th></tr></thead><tbody>
    <tr><td>Nightstand</td><td class="m">18–24 × 14–18 in</td><td>Fits beside the headboard</td></tr>
    <tr><td>Dresser (6 drawers)</td><td class="m">60 × 18 in</td><td>30–36 in so drawers open</td></tr>
    <tr><td>Desk</td><td class="m">48 × 24 in</td><td>30 in for the chair</td></tr>
    <tr><td>Wardrobe</td><td class="m">40 × 24 in</td><td>Door width plus 6 in</td></tr>
    <tr><td>Bench at the foot</td><td class="m">48 × 16 in</td><td>24 in to walk around</td></tr>
  </tbody></table></div>
  <div class="prose"><h2>Start from a common bedroom size</h2>
  <p>Each of these shows every bed that fits and a furniture layout you can open here: {room_links()}. Any other size: <a href="/rooms/">what size bed fits my room?</a></p></div>
  {faq}
</section>
<script src="/planner.js?v={ASSET_V['planner.js']}" defer></script>'''
    return Page("/room-planner/", "Bedroom Layout Planner: Bed and Furniture to Scale | bedsizer",
                "Place your bed, nightstands, dresser and desk in your bedroom, drawn to scale, and see the space left to walk around each one.",
                body, crumbs=[("Room planner", "/room-planner/")], schema=[geo.planner_schema(sys.modules[__name__]), schema])


# ---------------------------------------------------------------- sizes outside the US (data/international.json)

US_CMP = ["twin", "twin-xl", "full", "queen", "king", "california-king"]
INTL_GUIDES = [  # path, card title, card text, size from abroad, US size it is drawn against
    ("/super-king-size/", "Super king", "UK and Australian super kings next to a US king.", "uk-super-king", "king"),
    ("/bed-sizes-in-cm/", "Bed sizes in cm", "Every US size in centimeters, and what a metric label means.", "eu-160", "queen"),
    ("/uk-bed-sizes/", "UK bed sizes", "Single to emperor in cm, inches and feet, with the closest US size.", "uk-king", "queen"),
    ("/european-bed-sizes/", "European bed sizes", "90, 140, 160 and 180 × 200 cm, and the exceptions by country.", "eu-140", "full"),
    ("/australian-bed-sizes/", "Australian bed sizes", "King single, queen, king and super king against US beds.", "au-king-single", "twin-xl"),
    ("/ikea-bed-sizes/", "IKEA bed sizes", "What IKEA beds measure in the US, and which sheets fit.", "ikea-queen", "queen"),
]
INTL_LINES = {
    "king": '<p>A king means something else abroad: a British king is only 150 cm (59 in) wide. See <a href="/super-king-size/">super king vs US king</a> and <a href="/bed-sizes-in-cm/">bed sizes in cm</a>.</p>',
    "queen": '<p>Outside the US, the closest beds are the <a href="/uk-bed-sizes/">UK king</a>, the <a href="/australian-bed-sizes/">Australian queen</a> and the 160 × 200 cm <a href="/european-bed-sizes/">European bed</a>.</p>',
}


def abroad(i):
    """A size from another country as the drawing code wants it."""
    b = INTL_BY_ID[i]
    return {"id": b["id"], "name": b["name"], "w": b["w"], "l": b["l"], "split": False}


def intl_label(b):
    return b["label"] + " in" if "label" in b else f'{b["cm"][0]} × {b["cm"][1]} cm'


def intl_tag(b):
    """Second line of a size button: the metric size, or inches where the name is already the metric size."""
    if b["r"] == "eu":
        return f'{round(b["w"])} × {round(b["l"])} in'
    return b.get("label") or f'{b["cm"][0]} × {b["cm"][1]}'


def intl_named(b):
    """Name that also makes sense away from its own page: Super King (UK)."""
    return b["name"] if b["r"] == "ikea" else f'{b["name"]} ({REGIONS[b["r"]]["name"]})'


def intl_beds(*ids):
    return [{**INTL_BY_ID[i], "name": intl_named(INTL_BY_ID[i])} for i in ids]


def intl_data():
    """Every size, US and abroad, for intl.js: m marks the ones that get a button."""
    us = [{"id": b["id"], "r": "us", "name": b["name"], "w": b["w"], "l": b["l"]} for b in (BY_ID[i] for i in US_CMP)]
    return us + [{"id": b["id"], "r": b["r"], "name": b["name"], "w": b["w"], "l": b["l"], "us": b["us"], "m": 1 if b.get("main") else 0,
                  "t": intl_tag(b)} for b in INTL_BY_ID.values()]


_INTL_RUN = None


def intl_run():
    """Differences, sheet verdicts and drawings from static/intl.js, so tables, drawings and the live tool can't disagree."""
    global _INTL_RUN
    if _INTL_RUN is None:
        js = ("const I=require(process.argv[1]);const A=JSON.parse(require('fs').readFileSync(0,'utf8'));const by={};A.forEach(b=>by[b.id]=b);const o={};"
              "A.filter(b=>b.us).forEach(b=>{const u=by[b.us];o[b.id]={w:I.words(b,u,'in'),cm:I.words(b,u,'cm'),svg:I.draw(b,u,'in','it'),area:I.area(b,u),"
              "size:I.size(b,'in'),us:I.size(u,'in'),name:I.full(b)};});"
              "o.look=I.answer(180/2.54,200/2.54,'cm',A);process.stdout.write(JSON.stringify(o));")
        res = subprocess.run(["node", "-e", js, str(ROOT / "static" / "intl.js")], input=json.dumps(intl_data()), capture_output=True, text=True, check=True)
        _INTL_RUN = json.loads(res.stdout)
    return _INTL_RUN


def intl_compare(a):
    """The comparator: any size from abroad, made up, with a US size outlined on top."""
    b, run = INTL_BY_ID[a], intl_run()[a]
    u, w = BY_ID[b["us"]], run["w"]

    def btns(attr, items, cur):
        return "".join(f'<button type="button" data-it-{attr}="{i}" aria-pressed="{"true" if i == cur else "false"}"><span>{e(n)}</span>'
                       + (f"<span>{e(t)}</span>" if t else "") + "</button>" for i, n, t in items)
    regions = btns("r", [(r["id"], r["name"], "") for r in INTL["regions"]], b["r"])
    sizes = btns("a", [(x["id"], x["name"].replace("IKEA ", ""), intl_tag(x)) for x in REGIONS[b["r"]]["sizes"] if x.get("main")], a)
    uss = btns("u", [(i, BY_ID[i]["name"].replace("California King", "Cal King"), f'{fmt(BY_ID[i]["w"])} × {fmt(BY_ID[i]["l"])}') for i in US_CMP], b["us"])
    data = json.dumps(intl_data(), separators=(",", ":"), ensure_ascii=False)
    return f'''<div class="tool it" id="it" data-intl data-a="{a}" data-u="{b["us"]}">
  <div class="tool-controls">
    <div class="it-pick"><div class="label">Sold in</div><div class="beds it-grid it-4" role="group" aria-label="Country">{regions}</div></div>
    <div class="it-pick"><div class="label">Size there</div><div class="beds it-grid" role="group" aria-label="Size abroad" data-it-sizes>{sizes}</div></div>
    <div class="it-pick"><div class="label">Compare with a US</div><div class="beds it-grid" role="group" aria-label="US size">{uss}</div></div>
    <div class="ps-result" aria-live="polite">
      <span class="ps-head">{e(w["head"])}</span>
      <span class="ps-line">{e(w["line"])}</span>
      <ul class="bs-checks">
        <li><span class="bs-k" data-k="a">{e(run["name"])}</span><b class="bs-v" data-v="a">{run["size"]}</b></li>
        <li><span class="bs-k" data-k="u">US {e(u["name"])}</span><b class="bs-v" data-v="u">{run["us"]}</b></li>
        <li><span class="bs-k" data-k="s">US {e(u["name"])} fitted sheet</span><b class="bs-v it-s {w["sheet"]["level"]}" data-v="s">{w["sheet"]["text"]}</b></li>
      </ul>
    </div>
  </div>
  <figure class="tool-figure">
    <div class="it-drawing">{run["svg"]}</div>
    <figcaption><div class="it-key"><span><i></i>Size abroad</span><span><i class="us"></i>US size</span></div>
    <p class="fine">Drawn to scale, headboards lined up. A fitted sheet counts as a close fit when it is within 1.5 in (4 cm) of the mattress each way.</p></figcaption>
  </figure>
  <script type="application/json" class="it-data">{data}</script>
</div>'''


def intl_table(ids, first="Size", ft=False):
    rows = ""
    for i in ids:
        b, run = INTL_BY_ID[i], intl_run()[i]
        u, w = BY_ID[b["us"]], run["w"]
        metric = f'{b["cm"][0]} × {b["cm"][1]} cm' if "cm" in b else f'{b["label"]} in'
        other = run["size"] if "cm" in b else f'{cm(b["w"])} × {cm(b["l"])} cm'
        feet = f'<td class="m">{e(b["ft"])}</td>' if ft else ""
        rows += (f'<tr><td><b>{e(b["name"])}</b><small>{e(b["best"])}</small></td>{feet}<td class="m">{metric}<small>{other}</small></td>'
                 f'<td><a href="/bed-sizes/{u["id"]}/">US {e(u["name"])}</a><small>{e(w["wide"])}; {e(w["long"])}{" length" if w["long"] == "same" else ""}</small></td>'
                 f'<td class="it-s {w["sheet"]["level"]}"><b>{w["sheet"]["text"]}</b></td></tr>'.replace("<small>same;", "<small>same width;"))
    return (f'<div class="table-wrap"><table class="intl"><thead><tr><th>{first}</th>{"<th>Called</th>" if ft else ""}<th>Width × length</th><th>Closest US size</th>'
            f'<th>US fitted sheet</th></tr></thead><tbody>{rows}</tbody></table></div>')


def intl_sources(*keys):
    checked = __import__("datetime").date.fromisoformat(INTL["checked"])
    return (f'<div class="prose"><h2>Sources</h2><ul>{src_list([INTL["sources"][k] for k in keys])}</ul>'
            f'<p class="fine">Checked on {checked.strftime("%B")} {checked.day}, {checked.year}. Conversions and differences are calculated from the sizes each source lists.</p></div>')


def intl_more(path):
    return ('<h2 style="margin:40px 0 0">Other countries and units</h2><ul class="it-more">'
            + "".join(f'<li><a href="{p}">{e(t)}</a></li>' for p, t, *_ in INTL_GUIDES if p != path) + "</ul>")


def intl_page(path, title, desc, h1, lead, answer, top, below, faq, sources, beds=()):
    faq_h, schema = faq_html(path.strip("/"), faq)
    crumb = next(t for p, t, *_ in INTL_GUIDES if p == path)
    body = f'''<section class="wrap" style="padding-top:8px">
  <h1>{e(h1)}</h1>
  <p class="lead">{e(lead)}</p>
  <div class="answer"><b>Short answer.</b> {e(answer)}</div>
  {top}
</section>
{ad("intl-1")}
<section class="wrap section" style="padding-top:0">{below}{faq_h}{intl_sources(*sources)}{intl_more(path)}</section>'''
    return Page(path, title, desc, body, schema=schema, crumbs=[("Bed sizes", "/bed-sizes/"), (crumb, path)],
                head=f'<link rel="stylesheet" href="/intl.css?v={ASSET_V["intl.css"]}">', beds=beds,
                tail=f'<script src="/intl.js?v={ASSET_V["intl.js"]}" defer></script>')


def super_king_page():
    uk, au, k, ck = INTL_BY_ID["uk-super-king"], INTL_BY_ID["au-super-king"], BY_ID["king"], BY_ID["california-king"]
    less = -intl_run()["uk-super-king"]["area"]
    ru, rk = min_room(uk), min_room(k)
    names = "".join(f'<tr><td><b>{n}</b></td>' + "".join(f'<td class="m">{c}<small>{i}</small></td>' if i else f'<td>{c}</td>' for c, i in cells) + "</tr>" for n, cells in [
        ("King", [("193 × 203 cm", "76 × 80 in"), ("150 × 200 cm", "59.1 × 78.7 in"), ("183 × 203 cm", "72 × 79.9 in")]),
        ("Super king", [("Not a standard size", ""), ("180 × 200 cm", "70.9 × 78.7 in"), ("203 × 203 cm", "79.9 × 79.9 in")]),
        ("Queen", [("152 × 203 cm", "60 × 80 in"), ("120 × 190 cm when used", "47.2 × 74.8 in"), ("153 × 203 cm", "60.2 × 79.9 in")]),
    ])
    top = f'''<div class="facts">
    <div><span>UK super king</span><b>180 × 200 cm</b>70.9 × 78.7 in</div>
    <div><span>Australian super king</span><b>203 × 203 cm</b>79.9 × 79.9 in</div>
    <div><span>US king</span><b>193 × 203 cm</b>76 × 80 in</div>
    <div><span>US California king</span><b>183 × 213 cm</b>72 × 84 in</div>
  </div>
  <h2>Super king vs US king, to scale</h2>
  {intl_compare("uk-super-king")}'''
    below = f'''<h2 style="margin-bottom:12px">The same name, three different beds</h2>
  <p class="sub">King and super king depend on the country the bed was sold in, so go by the numbers.</p>
  <div class="table-wrap"><table class="intl"><thead><tr><th>Name</th><th>United States</th><th>United Kingdom</th><th>Australia</th></tr></thead><tbody>{names}</tbody></table></div>
  <h2 style="margin:48px 0 8px">Will a super king fit your room?</h2>
  <p class="sub">A UK super king leaves comfortable walkways from {ru[0]} × {ru[1]} ft ({ru[0] * 0.3048:.2f} × {ru[1] * 0.3048:.2f} m). A US king needs {rk[0]} × {rk[1]} ft{wall_note(k, *rk)}.</p>
  {tool("sk-tool", "uk-super-king", 11, 12, "king", only=["queen", "uk-super-king", "king", "au-super-king"])}
  <div class="prose"><h2>Buying bedding for a super king</h2>
  <p>In the UK, a super king fitted sheet is 180 × 200 cm (71 × 79 in) and the duvet cover is 260 × 220 cm (102 × 87 in). John Lewis lists standard fitted sheets for mattresses up to 30 cm deep and deep ones up to 36 cm.</p>
  <p>A US king fitted sheet is cut for a 76 × 80 in mattress, so on a UK super king it has about 5 in of spare width and won't stay tight. If you brought the bed to the US, order UK super king or European 180 × 200 cm sheets. Flat sheets and comforters are more forgiving, since they hang over the sides anyway: see the <a href="/sheet-sizes/">US sheet size chart</a>.</p></div>'''
    faq = [
        ("Is a super king bigger than a king?", f"In the UK, yes: a super king is 180 cm wide and a king is 150 cm, both 200 cm long. But a UK super king is smaller than a US king, which is 193 × 203 cm. It has about {less}% less surface."),
        ("What is a super king bed called in the US?", "There is no standard US super king. The closest US size to a UK super king is the king, 76 × 80 in, which is about 5 in wider. For something larger than a US king, look at a Wyoming, Texas or Alaskan king."),
        ("Is a super king the same as a California king?", "No, though they are nearly the same width. A UK super king is 70.9 × 78.7 in and a California king is 72 × 84 in, so the California king is about 5 in longer."),
        ("What size is a super king in feet?", "A UK super king is sold as 6 ft wide, and it is about 6 ft 6 in long. The exact size is 180 × 200 cm."),
        ("How big is a super king in Australia?", "203 × 203 cm, a square bed of about 80 × 80 in. It is 20 cm wider than an Australian king and 23 cm wider than a UK super king."),
        ("Will a US king mattress fit a UK super king frame?", "No. A US king mattress is 13 cm (about 5 in) wider and 3 cm longer than the 180 × 200 cm space in a UK super king frame."),
    ]
    return intl_page("/super-king-size/", "Super King Size Bed Dimensions vs US King (cm and Inches) | bedsizer",
                     "A UK super king is 180 x 200 cm (71 x 79 in), smaller than a US king. In Australia it is 203 x 203 cm. Compare them to scale and check sheets.",
                     "Super king size bed", "What a super king measures in the UK and Australia, and how it compares with the king sold in the US.",
                     f"A UK super king is 180 × 200 cm, or about 71 × 79 inches. Despite the name it is smaller than a US king (76 × 80 in): 5 inches narrower and about an inch shorter. An Australian super king is larger, 203 × 203 cm (80 × 80 in).",
                     top, below, faq, ["dreams", "which", "silentnight", "fortywinks", "amart", "dunelm", "johnlewis"],
                     beds=intl_beds("uk-super-king", "au-super-king"))


def cm_page():
    rows = "".join(f'<tr><td><a href="/bed-sizes/{b["id"]}/">{e(b["name"])}</a></td><td class="m">{cm(b["w"])} × {cm(b["l"])} cm</td>'
                   f'<td class="m">{fmt(round(b["w"] * 2.54, 1))} × {fmt(round(b["l"] * 2.54, 1))} cm</td><td class="m">{fmt(b["w"])} × {fmt(b["l"])} in</td></tr>' for b in BEDS)
    seen = {}
    for b in INTL_BY_ID.values():  # one row per metric size, with every country that sells it
        if "cm" in b:
            seen.setdefault(tuple(b["cm"]), []).append(b)
    metric = ""
    for (w, l), bs in sorted(seen.items()):
        u, run = BY_ID[bs[0]["us"]], intl_run()[bs[0]["id"]]
        who = ", ".join("Europe" if b["r"] == "eu" else f'{REGIONS[b["r"]]["name"]} {b["name"].lower()}' for b in bs)
        metric += (f'<tr><td class="m"><b>{w} × {l} cm</b></td><td class="m">{run["size"]}</td><td>{e(who)}</td><td><a href="/bed-sizes/{u["id"]}/">US {e(u["name"])}</a>'
                   f'<small>{e(run["cm"]["wide"])}; {e(run["cm"]["long"])}{" length" if run["cm"]["long"] == "same" else ""}</small></td></tr>'.replace("<small>same;", "<small>same width;"))
    data = json.dumps(intl_data(), separators=(",", ":"), ensure_ascii=False)
    top = f'''<div class="table-wrap"><table><thead><tr><th>US size</th><th>In cm, rounded</th><th>Exact</th><th>In inches</th></tr></thead><tbody>{rows}</tbody></table></div>
  <p class="fine">1 inch is exactly 2.54 cm. Width × length, mattress only.</p>
  <h2 style="margin:48px 0 8px">What size is my metric mattress?</h2>
  <p class="sub">Type the numbers on the label. We check them against US, UK, European, Australian and IKEA sizes.</p>
  <div class="finder" data-cmlook style="margin-bottom:56px">
    <div class="finder-in"><label><span class="label">Width</span><input class="finder-input" data-cw inputmode="decimal" value="180" aria-label="Width"></label>
      <span class="finder-x" aria-hidden="true">×</span>
      <label><span class="label">Length</span><input class="finder-input" data-cl inputmode="decimal" value="200" aria-label="Length"></label>
      <label class="ghost-pick finder-frame"><span>Units</span><span class="select"><select data-cu><option value="cm">cm</option><option value="in">inches</option></select></span></label></div>
    <p class="finder-best" data-cout aria-live="polite">{intl_run()["look"]}</p>
    <p class="fine">Matches sizes within 0.75 in (2 cm) each way.</p>
    <script type="application/json" class="it-data">{data}</script>
  </div>'''
    below = f'''<h2 style="margin-bottom:12px">Metric bed sizes and their closest US size</h2>
  <p class="sub">Beds sold in centimeters rarely match a US size exactly. The last column shows how far off each one is.</p>
  <div class="table-wrap"><table class="intl"><thead><tr><th>Label</th><th>In inches</th><th>Sold as</th><th>Closest US size</th></tr></thead><tbody>{metric}</tbody></table></div>
  <h2 style="margin:48px 0 0">See the difference to scale</h2>
  {intl_compare("eu-160")}'''
    faq = [
        ("What is a queen size bed in cm?", "A US queen is 152 × 203 cm (60 × 80 in). The Australian queen is practically the same, 153 × 203 cm."),
        ("What is a king size bed in cm?", "A US king is 193 × 203 cm. A UK king is 150 × 200 cm and an Australian king is 183 × 203 cm, so check where the bed is sold."),
        ("What is a full or double bed in cm?", "A US full is 137 × 191 cm. A UK double is 135 × 190 cm and a European double is usually 140 × 200 cm."),
        ("What is a twin bed in cm?", "A US twin is 97 × 191 cm and a twin XL is 97 × 203 cm. The usual single is 90 × 190 cm in the UK and 90 × 200 cm in most of Europe."),
        ("Is 160 × 200 cm a queen?", "It is the closest European size to a queen, but not the same: 160 × 200 cm is 63 × 78.7 in, about 3 in wider than a US queen and 1.3 in shorter. US queen fitted sheets are too narrow for it."),
        ("Is 180 × 200 cm a king?", "Some European shops sell it as a king, and in the UK it is a super king. It is 70.9 × 78.7 in, about 5 in narrower than a US king."),
    ]
    return intl_page("/bed-sizes-in-cm/", "Bed Sizes in cm: US Chart with UK and European Equivalents | bedsizer",
                     "Bed sizes in cm: twin 97 x 191, full 137 x 191, queen 152 x 203, king 193 x 203. Plus what metric labels like 160 x 200 cm match in US sizes.",
                     "Bed sizes in cm", "Every US mattress size in centimeters, and what a metric label means in US sizes.",
                     "A twin is 97 × 191 cm, a full 137 × 191 cm, a queen 152 × 203 cm, a king 193 × 203 cm and a California king 183 × 213 cm.",
                     top, below, faq, ["dreams", "which", "sleephero", "ikea-es", "fortywinks", "amart"])


def uk_page():
    ids = [b["id"] for b in REGIONS["uk"]["sizes"]]
    beds = [abroad(i) for i in ids]
    bedding = "".join(f'<tr><td><b>{n}</b></td><td class="m">{a} × {b} cm<small>{round(a / 2.54)} × {round(b / 2.54)} in</small></td><td class="m">{c} × {d} cm<small>{round(c / 2.54)} × {round(d / 2.54)} in</small></td></tr>'
                      for n, a, b, c, d in UK_BEDDING)
    top = f'''{intl_table(ids, "UK size", ft=True)}
  <p class="fine">British shops often name beds by width in feet. The centimeters are the exact size.</p>
  <h2 style="margin-top:48px">UK sizes against US sizes</h2>
  {intl_compare("uk-king")}'''
    below = f'''<h2 style="margin-bottom:18px">Every UK size, side by side</h2>
  {metric_lineup(beds)}
  <h2 style="margin:48px 0 12px">UK sheet and duvet sizes</h2>
  <div class="table-wrap"><table class="intl"><thead><tr><th>Bed</th><th>Fitted sheet</th><th>Duvet cover</th></tr></thead><tbody>{bedding}</tbody></table></div>
  <p class="fine">Dunelm and John Lewis list the same duvet covers. The emperor row comes from John Lewis.</p>
  <div class="prose"><h2>Moving between the UK and the US</h2>
  <p>A UK king and a US queen are close enough to share many sheets: 1 in apart in width and 1.3 in in length. The UK double and the US full are closer still. The others are a poor match, and the super king is the one that surprises people: it is <a href="/super-king-size/">smaller than a US king</a>.</p>
  <p>Frames are stricter than sheets. A mattress that is even an inch too long won't drop into a frame with a footboard, so measure the inside of the frame first.</p></div>'''
    faq = [
        ("What is a UK king size in US terms?", "It is close to a US queen. A UK king is 150 × 200 cm (59.1 × 78.7 in) and a US queen is 60 × 80 in. A US king is far wider, at 76 in."),
        ("What is a UK double in US sizes?", "A US full. The UK double is 135 × 190 cm (53.1 × 74.8 in), less than an inch smaller than a 54 × 75 in full in both directions."),
        ("Is there a queen size bed in the UK?", "Not as a standard name. When a British shop says queen it usually means a small double, 120 × 190 cm, which is much narrower than a US queen."),
        ("Are UK and European bed sizes the same?", "Only some. UK singles and doubles are 190 cm long and European ones are 200 cm. The UK king is 150 cm wide against 160 cm in Europe. The super king and the European 180 × 200 cm bed are the same size."),
        ("What is an emperor bed?", "The largest common UK size, usually 200 × 200 cm (78.7 × 78.7 in). That is about 3 in wider than a US king."),
    ]
    return intl_page("/uk-bed-sizes/", "UK Bed Sizes in cm, Inches and Feet, with US Equivalents | bedsizer",
                     "UK bed sizes from small single to emperor in cm, inches and feet, the closest US size for each, and which US sheets fit. Drawn to scale.",
                     "UK bed sizes", "British mattress sizes in centimeters, inches and feet, matched to the closest US size.",
                     "A UK single is 90 × 190 cm, a double 135 × 190, a king 150 × 200 and a super king 180 × 200. A UK king is about the size of a US queen, and a UK double is about a US full.",
                     top, below, faq, ["dreams", "which", "silentnight", "dunelm", "johnlewis"])


UK_BEDDING = [  # bed, fitted sheet w × l, duvet cover w × l in cm: Dunelm and John Lewis; emperor from John Lewis (December 2026)
    ("Single", 90, 190, 135, 200), ("Double", 135, 190, 200, 200), ("King", 150, 200, 230, 220), ("Super king", 180, 200, 260, 220), ("Emperor", 200, 200, 290, 235)]


def metric_lineup(beds, scale=1.5):
    return '<div class="lineup">' + "".join(
        f'<div class="lu">{svg("single-" + b["id"] + "-" + str(scale), {"kind": "single", "bed": b, "scale": scale, "selected": False})}'
        f'<strong>{e(b["name"])}</strong><span class="mono">{intl_run()[b["id"]]["size"] if b["id"].startswith("eu-") else intl_label(INTL_BY_ID[b["id"]])}</span></div>' for b in beds) + "</div>"


def eu_page():
    ids = [b["id"] for b in REGIONS["eu"]["sizes"]]
    top = f'''{intl_table(ids, "European size")}
  <p class="fine">Mattresses in most of Europe are named by their numbers, width first. Longer versions of 210 and 220 cm are also sold in Germany.</p>
  <h2 style="margin-top:48px">European sizes against US sizes</h2>
  {intl_compare("eu-160")}'''
    below = f'''<h2 style="margin-bottom:12px">Sizes by country</h2>
  <p class="sub">Widths are shared, but length isn't: France and Spain still sell many beds 190 cm long.</p>
  <div class="table-wrap"><table class="intl it-wrap"><thead><tr><th>Country</th><th>Single beds</th><th>Double beds</th><th>Good to know</th></tr></thead><tbody>
    <tr><td><b>Germany</b></td><td class="m">80, 90, 100 or 120 × 200 cm</td><td class="m">140, 160, 180 or 200 × 200 cm</td><td>200 cm is the standard length. 190 cm is sold for older frames.</td></tr>
    <tr><td><b>Switzerland</b></td><td class="m">80, 90 or 120 × 200 cm</td><td class="m">140, 160 or 180 × 200 cm</td><td>Widths sold by IKEA Switzerland.</td></tr>
    <tr><td><b>France</b></td><td class="m">90 × 190 cm</td><td class="m">140 × 190, 160 × 200 or 180 × 200 cm</td><td>90 × 190 cm is the standard single. Check the length: 190 and 200 are both sold.</td></tr>
    <tr><td><b>Spain</b></td><td class="m">90 or 105 × 190 cm</td><td class="m">135 or 150 × 190 cm</td><td>IKEA Spain sells these Spanish sizes and the 200 cm European ones.</td></tr>
  </tbody></table></div>
  <h2 style="margin:48px 0 18px">European sizes side by side</h2>
  {metric_lineup([abroad(i) for i in ids])}
  <div class="prose"><h2>One mattress or two?</h2>
  <p>A 180 × 200 cm bed can hold one mattress or two of 90 × 200 cm side by side. Two let each person pick a firmness, at the cost of a seam in the middle. It is the same idea as a US <a href="/bed-sizes/split-king/">split king</a>, with narrower halves: 90 cm against 97.</p>
  <h2>Using US bedding on a European bed</h2>
  <p>European mattresses fall between US sizes, so fitted sheets are the problem. A 160 × 200 is 3 in too wide for queen sheets and a 140 × 200 is almost 4 in too long for full sheets. Buy fitted sheets in centimeters. A US flat sheet or comforter works if it is wide enough for the overhang you like.</p></div>'''
    faq = [
        ("What is a European king size bed?", "Shops use the name for different widths. Dreams in the UK calls 160 × 200 cm a Euro king, while Conforama in France uses king size for 180 × 200 cm. Go by the numbers."),
        ("What is the European equivalent of a queen bed?", "160 × 200 cm (63 × 78.7 in). It is 3 in wider and 1.3 in shorter than a US queen."),
        ("Is a European double the same as a US full?", "Close in width, not in length. A European double is 140 × 200 cm (55.1 × 78.7 in), about an inch wider and nearly 4 in longer than a US full."),
        ("Are IKEA beds European sizes?", "It depends on the country. IKEA in Switzerland and Spain sells European sizes. IKEA in the UK says it now sells only UK sizes, and in the US it sells twin, full, queen and king."),
    ]
    return intl_page("/european-bed-sizes/", "European Bed Sizes in cm and Inches, with US Equivalents | bedsizer",
                     "European bed sizes: 90, 140, 160 and 180 x 200 cm in inches, the closest US size for each, and how Germany, France and Spain differ.",
                     "European bed sizes", "Mattress sizes in mainland Europe, in centimeters and inches, next to the US size each one is closest to.",
                     "Most European mattresses are 200 cm (79 in) long. Singles are 90 cm wide, and doubles are 140, 160 or 180 cm. The 160 × 200 is the nearest to a US queen and the 180 × 200 the nearest to a US king, but neither takes the same fitted sheets.",
                     top, below, faq, ["sleephero", "bett1", "ikea-ch", "conforama", "ikea-es", "which", "dreams", "ikea-gb"])


def au_page():
    ids = [b["id"] for b in REGIONS["au"]["sizes"]]
    top = f'''{intl_table(ids, "Australian size")}
  <p class="fine">Sizes as listed by Forty Winks, Amart and Bedshed, which all agree. Sealy lists its single and double 190 cm long, and Bedshed notes a tolerance of 2 cm.</p>
  <h2 style="margin-top:48px">Australian sizes against US sizes</h2>
  {intl_compare("au-king")}'''
    below = f'''<h2 style="margin-bottom:18px">Every Australian size, side by side</h2>
  {metric_lineup([abroad(i) for i in ids])}
  <div class="prose"><h2>Which sizes match the US?</h2>
  <p>The Australian queen (153 × 203 cm) is the US queen to within a quarter of an inch, so US queen fitted sheets are a close fit. The double is nearly a US full. The king is where they part: it is 183 cm wide, 4 in narrower than a US king. That is the width of a California king, but 4 in shorter.</p>
  <h2>What is a king single?</h2>
  <p>A single bed that is wider and longer than normal: 107 × 203 cm, or 42 × 80 in. It is as long as a queen, so it suits teenagers and tall adults. The US has no equivalent. The nearest is a <a href="/bed-sizes/twin-xl/">twin XL</a>, 4 in narrower, so US twin XL fitted sheets are too small.</p>
  <h2>IKEA in Australia</h2>
  <p>IKEA Australia lists its single at 92 × 189 cm, double at 135 × 189 cm and queen at 152 × 202 cm. It also sells European 140 × 200 and 180 × 200 cm mattresses, so check the numbers before you buy sheets elsewhere.</p></div>'''
    faq = [
        ("Is an Australian queen the same as a US queen?", "Practically, yes. It is 153 × 203 cm, and a US queen is 152.4 × 203.2 cm."),
        ("Is an Australian king the same as a US king?", "No. An Australian king is 183 × 203 cm (72 × 80 in). A US king is 193 × 203 cm (76 × 80 in), 4 in wider."),
        ("How big is an Australian super king?", "203 × 203 cm, about 80 × 80 in. It is 4 in wider than a US king, and wider than a UK super king, which is 180 × 200 cm."),
        ("What size is a king single in inches?", "About 42 × 80 in (107 × 203 cm)."),
        ("What is a double bed in Australia?", "138 × 188 cm, about 54 × 74 in, close to a US full. Some brands make it 190 cm long."),
    ]
    return intl_page("/australian-bed-sizes/", "Australian Bed Sizes in cm: King Single to Super King vs US | bedsizer",
                     "Australian bed sizes in cm and inches: single 92 x 188, king single 107 x 203, double, queen, king and super king, with the closest US size.",
                     "Australian bed sizes", "Mattress sizes sold in Australia in centimeters and inches, and how each one compares with a US bed.",
                     "An Australian single is 92 × 188 cm, a king single 107 × 203, a double 138 × 188, a queen 153 × 203, a king 183 × 203 and a super king 203 × 203. The queen matches a US queen; the king is 4 in narrower than a US king.",
                     top, below, faq, ["fortywinks", "amart", "bedshed", "sealy-au", "ikea-au"])


IKEA_FRAMES = [  # IKEA US product pages, December 2026: frame, size, footprint width and length in inches
    ("BRIMNES with storage and headboard", "Full", "55½", 55.5, "90⅛", 90.125, 53.125, 74.375, "ikea-full"),
    ("MALM", "Queen", "66⅛", 66.125, "83⅛", 83.125, 59.875, 79.5, "ikea-malm-queen"),
    ("MALM", "King", "82¼", 82.25, "83⅛", 83.125, 76, 79.5, "ikea-king")]


def ikea_page():
    ids = [b["id"] for b in REGIONS["ikea"]["sizes"]]
    frames = "".join(f'<tr><td><a href="{INTL["sources"][src][1]}" rel="nofollow">{n}</a></td><td>{s}</td><td class="m">{ws} × {ls} in<small>{cm(w)} × {cm(l)} cm</small></td>'
                     f'<td class="m">+{fmt(round(w - mw, 1))} × {fmt(round(l - ml, 1))} in</td></tr>' for n, s, ws, w, ls, l, mw, ml, src in IKEA_FRAMES)
    top = f'''{intl_table(ids, "IKEA size")}
  <p class="fine">Mattress sizes from IKEA's US product pages. Its shopping pages round them to 38 × 75, 54 × 75, 60 × 80 and 76 × 80 in.</p>
  <h2 style="margin-top:48px">IKEA against the US standard</h2>
  {intl_compare("ikea-queen")}'''
    below = f'''<h2 style="margin-bottom:12px">How much floor an IKEA bed takes</h2>
  <p class="sub">The frame is what has to fit your wall. These are the overall sizes IKEA lists for two popular frames.</p>
  <div class="table-wrap"><table class="intl"><thead><tr><th>Frame</th><th>Size</th><th>Overall width × length</th><th>Added to the mattress</th></tr></thead><tbody>{frames}</tbody></table></div>
  <p>See what other frames add in <a href="/bed-frame-sizes/">bed frame sizes</a>, or place the bed in your room with the <a href="/room-planner/">room planner</a>.</p>
  <div class="prose"><h2>Do regular sheets fit an IKEA mattress?</h2>
  <p>If you bought the bed at a US store, yes. The four sizes are within an inch of the US standard, and IKEA's own king fitted sheet (DVALA) is 76 × 80 in, the standard US king size. Check the pocket, though: DVALA is made for mattresses up to 10 in thick.</p>
  <h2>Can I put another brand's mattress on an IKEA frame?</h2>
  <p>Usually the numbers are close, but they aren't identical. The queen MALM is built for a mattress 59⅞ × 79½ in, and a standard queen is 60 × 80, half an inch longer. IKEA doesn't guarantee a precise fit for mattresses it didn't make. Measure the inside of the frame, and the real mattress if you already own it.</p>
  <h2>IKEA beds bought in another country</h2>
  <p>IKEA sells local sizes, so the same MALM isn't the same bed everywhere. In Switzerland it sells European sizes such as 140, 160 and 180 × 200 cm. In the UK it says it now sells only UK sizes, such as 135 × 190 and 150 × 200 cm. If you brought the bed from abroad, look for its numbers in <a href="/bed-sizes-in-cm/">bed sizes in cm</a>.</p></div>'''
    faq = [
        ("Are IKEA beds standard US sizes?", "In US stores, yes: twin, full, queen and king. Most run a little under the usual numbers, by less than an inch. The queen is 59⅞ × 79½ in, for example."),
        ("What size is an IKEA queen bed?", "The mattress is 59⅞ × 79½ in (152 × 202 cm). A queen MALM frame takes 66⅛ × 83⅛ in of floor."),
        ("What size is an IKEA king bed?", "The mattress is 76 × 79½ in (193 × 202 cm). A king MALM frame takes 82¼ × 83⅛ in of floor."),
        ("What size is an IKEA full bed?", "The mattress is 53⅛ × 74⅜ in (135 × 189 cm), a little under the standard 54 × 75 in full."),
        ("Is IKEA 160 × 200 a queen?", "No. It is a European size, 63 × 78.7 in: about 3 in wider than a US queen and an inch shorter, so US queen fitted sheets are too small."),
    ]
    return intl_page("/ikea-bed-sizes/", "IKEA Bed Sizes: Twin, Full, Queen and King Dimensions | bedsizer",
                     "IKEA bed sizes in the US: twin, full, queen and king mattress dimensions in inches and cm, MALM frame footprints and which sheets fit.",
                     "IKEA bed sizes", "What IKEA mattresses and beds measure in the US, whether regular sheets fit, and what changes in other countries.",
                     "IKEA's US beds follow the standard sizes to within an inch: twin 38¼ × 74⅜ in, full 53⅛ × 74⅜, queen 59⅞ × 79½ and king 76 × 79½. Regular US sheets are a close fit. IKEA beds bought in Europe are different sizes.",
                     top, below, faq, ["ikea-twin", "ikea-full", "ikea-queen", "ikea-malm-queen", "ikea-king", "ikea-dvala", "ikea-gb", "ikea-ch"])


def intl_pages():
    return [super_king_page(), cm_page(), uk_page(), eu_page(), au_page(), ikea_page()]


def prose_page(path, title, h1, paragraphs, desc):
    body = f'<section class="wrap" style="padding-top:24px"><div class="prose"><h1>{e(h1)}</h1>{paragraphs}</div></section>'
    return Page(path, title, desc, body, crumbs=[(h1, path)])


def info_pages():
    def src_li(s):
        if s["url"]:
            return '<li><a href="%s" rel="nofollow">%s</a></li>' % (e(s["url"]), e(s["title"]))
        return "<li>%s</li>" % e(s["title"])
    src_items = "".join(src_li(s) for s in SOURCES.values())
    contact = (f'<p>Write to <a href="mailto:{e(CONTACT_EMAIL)}">{e(CONTACT_EMAIL)}</a>. We read every message.</p>'
               "<h2>Reporting a wrong measurement</h2><p>Tell us the page, the number you think is wrong and, if you can, where you saw the right one: a brand's size chart, a product listing or your own tape measure. "
               "We check it against the published sources, correct the page if needed and update the review date on <a href=\"/how-we-measure/\">How we measure</a>.</p>"
               "<h2>Other messages</h2><p>Ideas for a size, a room or a tool we're missing are welcome too. "
               "We don't accept paid placements, sponsored measurements or link exchanges, so we won't reply to those.</p>"
               "<p>bedsizer is run by the bedsizer team. More about the site on the <a href=\"/about/\">About</a> page.</p>"
               if CONTACT_EMAIL else "<p>A contact address will be listed here shortly.</p>")
    return [
        prose_page("/how-we-measure/", "How We Measure | bedsizer", "How we measure",
                   f"<p>Last reviewed: {REVIEWED}.</p>"
                   "<p>Every size on bedsizer is the mattress itself, width × length, in inches. Frames, headboards and footboards add more, usually 2 to 6 inches each way, so the tools let you add a frame allowance on top.</p>"
                   "<h2>Where the numbers come from</h2>"
                   "<p>There is no federal standard for adult mattress sizes in the US, only crib mattresses (16 CFR part 1241). The adult sizes are a trade convention, so we take each one from the published size charts listed below and keep it only when the major makers agree. "
                   f"When they disagree, as with the full (53 or 54 inches wide depending on the brand), we use the nominal trade size (54 × 75) and list the differences on the page. The <a href=\"/mattress-sizes-by-brand/\">sizes by brand</a> table shows what {len(BRANDS['brands'])} brands list, checked on {BRANDS['checked']}.</p>"
                   "<p>Sizes from other countries are listed in centimeters, as sold there, and come from retailers and mattress makers in each one. The sources are at the end of each page: <a href=\"/uk-bed-sizes/\">UK</a>, <a href=\"/european-bed-sizes/\">Europe</a>, <a href=\"/australian-bed-sizes/\">Australia</a> and <a href=\"/ikea-bed-sizes/\">IKEA</a>.</p>"
                   "<p>Individual mattresses can still be off by about an inch, and several brands say so in their own guides. Check the listing before you buy.</p>"
                   "<h2>How the room check works</h2><p>The drawing puts the headboard against the room's width wall, centered, and allows 4 inches for a headboard. In the room pages and the calculator, each bed is tried against both walls and we show the one that leaves more space. "
                   "We call it comfortable when there are at least 24 inches (61 cm) on each side of the bed and 30 inches (76 cm) at the foot: enough to walk past and make the bed. "
                   "With less than 12 inches (30 cm) at the sides or 18 inches (46 cm) at the foot nobody can walk past, so we count it as not fitting. "
                   "Nightstands are drawn 20 inches wide and only when there's room for them.</p>"
                   "<p>The 24 and 30 inch clearances are the walkway widths most bedroom layout guides use. They are a rule of thumb, not a building code, so a 20 inch side next to a wall you never use can be fine.</p>"
                   "<h2>Drawings</h2><p>Every drawing uses one scale per picture, so a king is drawn exactly 16 inches wider than a queen. The same drawing code runs when the page is built and in your browser, and an automated check fails the build if a drawing is off scale.</p>"
                   "<h2>Checks before anything goes live</h2><p>Each change runs through automated tests before it is published: known dimensions, the fit rule, that every size has a source, that the comparison sentences match the numbers, and that every internal link works.</p>"
                   f"<h2>Sources</h2><ul>{src_items}</ul>"
                   "<p>Found a wrong number? <a href=\"/contact/\">Tell us</a> and we'll fix it and note the date here.</p>",
                   "Where bedsizer's mattress dimensions come from, how the room fit check works and how every number is tested before it goes live."),
        prose_page("/about/", "About | bedsizer", "About bedsizer",
                   "<p>bedsizer answers one question: will this bed fit my room? Pick a mattress, enter your room and see it drawn to scale, with the space left to walk around it measured in inches or centimeters.</p>"
                   "<h2>Why it exists</h2><p>Mattress size charts give you two numbers, but the question people actually ask, on Reddit threads and moving checklists, is how much floor is left once the bed, the nightstands and the dresser are in. "
                   "A 60 × 80 inch queen means little until you see it in an 11 × 12 foot room next to a door. That's what the tools here draw.</p>"
                   "<h2>What you'll find</h2><ul>"
                   f"<li><a href=\"/bed-sizes/\">{len(BEDS)} mattress sizes</a>, from crib to Alaskan king, each with its measurements and the smallest room it fits.</li>"
                   f"<li><a href=\"/compare/\">{len(DATA['comparisons']) + len(TRIOS)} comparisons</a> drawn at the same scale.</li>"
                   f"<li><a href=\"/rooms/\">{len(ROOMS)} common room sizes</a> and a calculator for any room.</li>"
                   "<li>A <a href=\"/room-planner/\">bedroom layout planner</a> for the bed plus the rest of the furniture.</li>"
                   "<li><a href=\"/bed-frame-sizes/\">Bed frame</a>, <a href=\"/sheet-sizes/\">sheet</a> and <a href=\"/mattress-sizes-by-brand/\">brand-by-brand</a> size tables.</li>"
                   "<li><a href=\"/guides/\">Guides</a> to pillows, headboards, bunk, murphy and RV beds, and bed height.</li>"
                   "<li>Sizes sold in the <a href=\"/uk-bed-sizes/\">UK</a>, <a href=\"/european-bed-sizes/\">Europe</a>, <a href=\"/australian-bed-sizes/\">Australia</a> and at <a href=\"/ikea-bed-sizes/\">IKEA</a>, in centimeters.</li></ul>"
                   "<h2>Who runs it</h2><p>bedsizer is written and maintained by the bedsizer team, a small independent team that builds free reference sites. "
                   "We are not mattress makers or retailers, and nothing on the site is written by a brand.</p>"
                   "<h2>How we work</h2><p>Every measurement comes from a published source, listed on <a href=\"/how-we-measure/\">How we measure</a>, and the brand table shows the date each brand was checked. "
                   "Automated tests check every number and drawing before a change goes live. We re-check the brand table every six months.</p>"
                   "<h2>Independent</h2><p>bedsizer doesn't sell mattresses and has no affiliate links. No brand pays to be listed or to have its numbers shown. Display ads cover the running costs.</p>"
                   f"<p>Questions or a measurement that looks wrong: <a href=\"mailto:{e(CONTACT_EMAIL)}\">{e(CONTACT_EMAIL)}</a>.</p>",
                   "bedsizer is a free, independent tool that draws mattress sizes to scale inside your room. Where the numbers come from and how the site works."),
        prose_page("/privacy/", "Privacy Policy | bedsizer", "Privacy policy",
                   f"<p>Last updated: December {YEAR}.</p><p>bedsizer doesn't ask for an account or any personal details. Your unit choice (inches or centimeters) is saved in your own browser.</p>"
                   "<p>We count visits with Cloudflare Web Analytics, which doesn't use cookies or track you across sites. It records the page, the referring site, the browser and the country, not who you are.</p>"
                   "<h2>Services the site uses</h2><ul><li>The site is hosted on GitHub Pages. Like any web server, GitHub receives your IP address when your browser asks for a page; see <a href=\"https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement\" rel=\"nofollow\">GitHub's privacy statement</a>.</li>"
                   "<li>The fonts load from Google Fonts, so your browser also contacts Google's font servers; see <a href=\"https://developers.google.com/fonts/faq/privacy\" rel=\"nofollow\">Google Fonts and privacy</a>.</li>"
                   "<li>The room planner runs entirely in your browser. Room sizes and layouts you enter are not sent to us; a plan link only carries the layout in the link itself.</li></ul>"
                   "<h2>Advertising</h2>"
                   "<p>When ads are shown, they're served by Google AdSense, which may use cookies to show ads based on your visits to this and other sites. "
                   "You can turn off personalized ads in <a href=\"https://adssettings.google.com\" rel=\"nofollow\">Google's ad settings</a>, and read how Google uses data at "
                   "<a href=\"https://policies.google.com/technologies/partner-sites\" rel=\"nofollow\">How Google uses information from sites that use its services</a>. "
                   "Third-party vendors, including Google, use cookies to serve ads based on prior visits to this or other websites. "
                   "Visitors in the European Economic Area, the UK and Switzerland are asked for consent through Google's consent message before personalized ads are shown.</p>"
                   "<h2>Your choices</h2><p>You can block or delete cookies in your browser settings; the site works without them. "
                   "bedsizer does not sell personal information. Questions about privacy: "
                   f"<a href=\"mailto:{e(CONTACT_EMAIL)}\">{e(CONTACT_EMAIL)}</a>.</p>",
                   "What bedsizer collects (very little) and how ads and analytics work on this site."),
        prose_page("/terms/", "Terms of Use | bedsizer", "Terms of use",
                   "<p>The measurements and drawings on bedsizer are for planning only. Real mattresses, frames and rooms vary, so measure your space and check the product's listed size before you buy.</p>"
                   "<p>We check every number against published sources (see <a href=\"/how-we-measure/\">How we measure</a>), but we can't guarantee that a particular mattress, frame or room matches them. bedsizer is not responsible for purchases made on the basis of the site.</p>"
                   "<p>The text, tables and drawings may be quoted or shared with a link back to the page they came from. Please don't copy whole pages or present them as your own.</p>"
                   "<p>Links to other sites are there for reference; we don't control their content. We may update these terms; the date below shows the last change.</p>"
                   f"<p>Last updated: December {YEAR}.</p>",
                   "Terms for using bedsizer's mattress measurements and drawings."),
        prose_page("/contact/", "Contact | bedsizer", "Contact", contact, "How to reach bedsizer about a measurement or the site."),
    ]


# ---------------------------------------------------------------- layout

import hashlib as _hl
ASSET_V = {f: _hl.sha1((ROOT / "static" / f).read_bytes()).hexdigest()[:8] for f in ("style.css", "draw.js", "app.js", "planner.js", "intl.js", "intl.css")}


def layout(p):
    crumbs_html = ""
    schema = list(p.schema) if isinstance(p.schema, list) else [p.schema] if p.schema else []
    if p.crumbs:
        items = [("Home", "/")] + p.crumbs
        crumbs_html = '<nav class="crumbs wrap" aria-label="Breadcrumb">' + " / ".join(
            (f'<a href="{u}">{e(n)}</a>' if i < len(items) - 1 else e(n)) for i, (n, u) in enumerate(items)) + "</nav>"
        schema.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + u} for i, (n, u) in enumerate(items)]})
    ld = "".join(f'<script type="application/ld+json">{json.dumps(s, separators=(",", ":"))}</script>' for s in schema)
    # Loaded on every page even before approval: AdSense needs it to verify the site and to show Google's consent message.
    # Ad slots (ad()) stay empty until ADS_ENABLED is True.
    ads_head = (f'<meta name="google-adsense-account" content="{ADSENSE_CLIENT}">'
                f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>'
                if ADSENSE_CLIENT else "")
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(p.title)}</title>
<meta name="description" content="{e(p.desc)}">
<link rel="canonical" href="{SITE}{p.path}">
<meta property="og:type" content="website"><meta property="og:title" content="{e(p.title)}"><meta property="og:description" content="{e(p.desc)}"><meta property="og:url" content="{SITE}{p.path}"><meta property="og:site_name" content="bedsizer"><meta property="og:image" content="{SITE}/og.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="A queen and a king mattress drawn to scale in an 11 by 12 foot bedroom">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Young+Serif&family=Hanken+Grotesk:wght@400;500;600;700&family=DM+Mono:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/style.css?v={ASSET_V['style.css']}">
{ld}{ads_head}{PINTEREST_META}{p.head}
</head>
<body>
<header class="site-head"><div class="wrap">
<a class="logo" href="/"><svg width="30" height="22" viewBox="0 0 30 22" aria-hidden="true"><rect x="1" y="8" width="28" height="10" rx="2" fill="#2A2622"/><rect x="3" y="4" width="10" height="5" rx="2" fill="#2F6B62"/><rect x="1" y="18" width="3" height="4" fill="#2A2622"/><rect x="26" y="18" width="3" height="4" fill="#2A2622"/></svg>bedsizer</a>
<nav class="nav" aria-label="Main"><a href="/bed-sizes/">Bed sizes</a><a href="/compare/">Comparisons</a><a href="/rooms/">Room sizes</a><a href="/guides/">Guides</a><a href="/room-planner/">Room planner</a></nav>
<div class="units" role="group" aria-label="Units"><button type="button" data-unit="in" aria-pressed="true">ft / in</button><button type="button" data-unit="cm" aria-pressed="false">m / cm</button></div>
</div></header>
{crumbs_html}
<main>{p.body}</main>
<footer class="site-foot"><div class="wrap">
<span><b>bedsizer</b> · Mattress sizes drawn to scale. Measurements follow US industry standards.</span>
<nav aria-label="Footer"><a href="/guides/">All guides</a><a href="/mattress-size-by-dimensions/">Size by dimensions</a><a href="/mattress-sizes-by-brand/">Sizes by brand</a><a href="/bed-frame-sizes/">Bed frame sizes</a><a href="/sheet-sizes/">Sheet sizes</a><a href="/pillow-sizes/">Pillow sizes</a><a href="/headboard-sizes/">Headboard sizes</a><a href="/bunk-bed-sizes/">Bunk beds</a><a href="/rv-mattress-sizes/">RV mattresses</a><a href="/murphy-bed-dimensions/">Murphy beds</a><a href="/bed-height/">Bed height</a><a href="/how-we-measure/">How we measure</a><a href="/about/">About</a><a href="/privacy/">Privacy</a><a href="/terms/">Terms</a><a href="/contact/">Contact</a></nav>
</div></footer>
<script type="application/json" id="bed-data">{drawing_js_beds(p.beds)}</script>
<script src="/draw.js?v={ASSET_V['draw.js']}" defer></script><script src="/app.js?v={ASSET_V['app.js']}" defer></script>{p.tail}
<script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon='{{"token": "{CF_BEACON}"}}'></script>
</body>
</html>'''


def render_svgs():
    res = subprocess.run(["node", str(ROOT / "src" / "render.js")], input=json.dumps(SPECS),
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def all_pages():
    pages = [home(), sizes_hub(), compare_hub(), rooms_hub(), guides_page()]
    pages += [size_page(b) for b in BEDS]
    pages += [compare_page(a, b) for a, b in DATA["comparisons"]]
    pages += [compare_page(*t) for t in TRIOS]
    pages += [room_page(w, l) for w, l in ROOMS]
    pages += [frames_page()] + [frame_size_page(b) for b in FRAME_SIZES] + [sheets_page(), brands_page(), planner_page(), dims_page(), pillows_page(), headboards_page(), rv_page(), murphy_page(), bunk_page(), height_page()]
    pages += intl_pages()
    pages += info_pages()
    return pages


LASTMOD = ROOT / "data" / "lastmod.json"


def fingerprint(doc):
    """Short hash of a page, ignoring asset versions: a CSS or JS edit alone is not a content change."""
    return _hl.sha1(re.sub(r"\?v=[0-9a-f]{8}", "", doc).encode()).hexdigest()[:12]


def page_dates(docs):
    """Date each page last changed, for <lastmod>. data/lastmod.json keeps a fingerprint and a date per page;
    a page gets today's date only when its HTML changes. Commit the file after building so dates stay put."""
    from datetime import date
    old = json.loads(LASTMOD.read_text(encoding="utf-8")) if LASTMOD.exists() else {}
    today = date.today().isoformat()
    new = {}
    for path, doc in docs.items():
        h = fingerprint(doc)
        prev = old.get(path)
        new[path] = prev if prev and prev["h"] == h else {"h": h, "d": today}
    if new != old:
        LASTMOD.write_text(json.dumps(new, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return {p: v["d"] for p, v in new.items()}


def build():
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    pages = all_pages()
    out_html = {p.path: layout(p) for p in pages}
    svgs = render_svgs()
    for path, doc in out_html.items():
        for k, v in svgs.items():
            doc = doc.replace("{{SVG:" + k + "}}", v)
        target = DIST / path.strip("/") / "index.html" if path != "/" else DIST / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(doc, encoding="utf-8")
    (DIST / "plans").mkdir()
    for name, svg in plan_files().items():
        (DIST / "plans" / name).write_text(svg, encoding="utf-8")
    for f in ROOT.joinpath("static").iterdir():
        shutil.copy(f, DIST / f.name)
    hashes = {p.path: fingerprint(out_html[p.path]) for p in pages}
    (DIST / "hashes.json").write_text(json.dumps(hashes, sort_keys=True))
    nf = Page("/404/", "Page not found | bedsizer", "This page doesn't exist.",
              '<section class="wrap" style="padding:60px 32px"><h1>Page not found</h1><p class="lead">Try the <a href="/">bed size tool</a> or the <a href="/bed-sizes/">size chart</a>.</p></section>')
    (DIST / "404.html").write_text(layout(nf).replace(f'<link rel="canonical" href="{SITE}/404/">', '<meta name="robots" content="noindex">'), encoding="utf-8")
    dates = page_dates({p.path: (DIST / p.path.strip("/") / "index.html" if p.path != "/" else DIST / "index.html").read_text(encoding="utf-8") for p in pages})
    urls = "".join(f"<url><loc>{SITE}{p.path}</loc><lastmod>{dates[p.path]}</lastmod></url>" for p in pages)
    (DIST / "ads.txt").write_text(ADS_TXT, encoding="utf-8")
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>', encoding="utf-8")
    (DIST / "robots.txt").write_text(geo.robots(sys.modules[__name__]), encoding="utf-8")
    (DIST / "llms.txt").write_text(geo.llms(sys.modules[__name__]), encoding="utf-8")
    print(f"built {len(pages)} pages into {DIST}")
    if not CONTACT_EMAIL:
        print("warning: CONTACT_EMAIL is empty", file=sys.stderr)
    return pages


if __name__ == "__main__":
    build()
