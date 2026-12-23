"""Files and markup that help search engines and AI assistants read the site: llms.txt, robots.txt and JSON-LD.

Everything is generated from the same data as the pages, so the numbers cannot drift apart.
Every function takes the build module (B).
"""

# Search and assistant crawlers, named one by one. "*" already allows them; this makes the permission explicit.
BOTS = ["Googlebot", "Google-Extended", "Bingbot", "OAI-SearchBot", "ChatGPT-User", "PerplexityBot", "Perplexity-User",
        "ClaudeBot", "Claude-SearchBot", "Claude-User"]


def robots(B):
    agents = "\n".join(f"User-agent: {b}" for b in BOTS)
    return f"User-agent: *\nAllow: /\n\n# Search and AI assistants\n{agents}\nAllow: /\n\nSitemap: {B.SITE}/sitemap.xml\n"


def _publisher(B):
    return {"@type": "Organization", "@id": B.SITE + "/#organization", "name": B.NAME, "url": B.SITE + "/"}


def _app(B, name, path, desc, features):
    return {"@type": "WebApplication", "@id": B.SITE + path + "#app", "name": name, "url": B.SITE + path, "description": desc,
            "applicationCategory": "UtilitiesApplication", "operatingSystem": "Any", "browserRequirements": "Requires JavaScript",
            "isAccessibleForFree": True, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
            "featureList": features, "publisher": _publisher(B)}


def home_schema(B):
    org = {**_publisher(B), "logo": B.SITE + "/favicon.svg", "email": B.CONTACT_EMAIL, "publishingPrinciples": B.SITE + "/how-we-measure/"}
    site = {"@type": "WebSite", "@id": B.SITE + "/#website", "name": B.NAME, "url": B.SITE + "/", "inLanguage": "en-US",
            "publisher": {"@id": org["@id"]}}
    app = _app(B, "Will it fit?", "/", "Draws any US mattress to scale inside a room of your size and measures the floor left on each side and at the foot.",
               ["Room size in feet, inches or metric", "Frame and headboard allowance", "Compare two mattresses", "Download the plan as PNG or PDF"])
    return {"@context": "https://schema.org", "@graph": [org, site, app]}


def planner_schema(B):
    return {"@context": "https://schema.org", **_app(
        B, "Bedroom layout planner", "/room-planner/", "Place a bed and furniture in a room drawn to scale and see the width of every walkway.",
        ["Bed, nightstands, dresser, desk, wardrobe, bench and chair", "Door swing check", "Shareable link", "Download the plan as PNG or PDF"])}


def brands_schema(B):
    path = B.SITE + "/mattress-sizes-by-brand/"
    return {"@context": "https://schema.org", "@type": "Dataset", "@id": path + "#dataset", "name": "US mattress dimensions by brand",
            "description": f"Width and length in inches that {len(B.BRANDS['brands'])} mattress brands publish for twin, twin XL, full, queen, "
                           "king and California king, with the source page for each brand.",
            "url": path, "dateModified": B.BRANDS["checked"], "isAccessibleForFree": True, "spatialCoverage": "United States",
            "creator": _publisher(B), "variableMeasured": [{"@type": "PropertyValue", "name": n, "unitText": "inch"} for n in ("Mattress width", "Mattress length")],
            "citation": [b["url"] for b in B.BRANDS["brands"]]}


def llms(B):
    """https://llmstxt.org: a short Markdown map of the site with the key figures."""
    S = B.SITE
    d = lambda b: f"{B.fmt(b['w'])} x {B.fmt(b['l'])} in ({B.cm(b['w'])} x {B.cm(b['l'])} cm)"  # noqa: E731
    L = lambda n, p, t: f"- [{n}]({S}{p}): {t}"  # noqa: E731

    def ms(b):
        r = B.min_room(b)
        return B.room_text(b).replace("×", "x") if r else "none up to 16 x 16 ft"

    main = "\n".join(f"- {b['name']}: {d(b)}. Smallest common room with comfortable walkways: {ms(b)}." for b in B.STANDARD)
    more = "\n".join(f"- {b['name']}: {d(b)}." for b in B.BEDS if b['group']!='standard')
    return f"""# bedsizer

> US mattress sizes drawn to scale, and a free tool that shows whether a bed fits a bedroom and how much floor is left around it.

All sizes are width x length of the mattress only. A frame usually adds 2 to 6 inches each way. There is no federal standard for adult mattress sizes in the US; they are a trade convention, and brands can vary by about an inch. Only crib mattresses are set by federal rule (16 CFR part 1241). Brand figures last checked: {B.long_date(B.BRANDS["checked"])}.

"Comfortable" means at least 24 in of walkway on each side of the bed and 30 in at the foot, with 4 in allowed for a headboard. Less than 12 in at a side or 18 in at the foot counts as not fitting. This is a rule of thumb, not a building code. Room figures below are for the mattress alone, so a wide frame can push the bed up to the next room size.

## Standard US sizes

{main}

The full is the size brands disagree on most: Purple and Saatva list 54 x 75 in, Casper lists 53 x 75 in and Tempur-Pedic lists 53 x 74 in.

## Other US sizes

{more}

## Tools

{L('Will it fit?','/','pick a mattress, enter the room size and see the bed to scale with the space left on each side.')}
{L('Room planner','/room-planner/','bed plus nightstands, dresser, desk and wardrobe, with every walkway measured.')}
{L('Which bed fits my room?','/rooms/','calculator for any room, and 16 common room sizes already worked out.')}
{L('Size by dimensions','/mattress-size-by-dimensions/','enter the numbers on a label to find the size name.')}

## Reference

{L('Bed sizes chart','/bed-sizes/',f'all {len(B.BEDS)} US mattress sizes in inches and centimeters.')}
{L('Mattress sizes by brand','/mattress-sizes-by-brand/',f"what {len(B.BRANDS['brands'])} brands publish, with a link to each source.")}
{L('How we measure','/how-we-measure/','sources, the fit rule and the checks behind the numbers.')}

## Comparisons

""" + "\n".join(L(' vs '.join(B.BY_ID[i]['name'] for i in t), f"/compare/{'-vs-'.join(t)}/", s) for t,s in [
(('queen','king'),'the king is 16 in wider and the same length.'),
(('full','queen'),'the queen is 6 in wider and 5 in longer.'),
(('twin','twin-xl'),'same width; the twin XL is 5 in longer.'),
(('king','california-king'),'the California king is 4 in narrower and 4 in longer.'),
(('full','queen','king'),'all three drawn at the same scale.')])+f"""
{L('All comparisons','/compare/',f"{len(B.DATA['comparisons'])+len(B.TRIOS)} in total.")}

## Guides

{L('Bed frame sizes','/bed-frame-sizes/','how much floor a frame adds to each mattress.')}
{L('Sheet sizes','/sheet-sizes/','fitted sheet, flat sheet and comforter sizes, with a pocket depth calculator.')}
{L('Headboard sizes','/headboard-sizes/','headboard widths for each bed.')}
{L('Bunk bed sizes','/bunk-bed-sizes/','ceiling height and the federal guardrail rule.')}
{L('Super king size','/super-king-size/','UK and Australian super kings against a US king.')}
{L('Bed sizes in cm','/bed-sizes-in-cm/','US sizes in centimeters and what metric labels mean.')}

## Optional

{L('Pillow sizes','/pillow-sizes/','which pillows suit each bed.')}
{L('Murphy bed dimensions','/murphy-bed-dimensions/','open and closed sizes.')}
{L('RV mattress sizes','/rv-mattress-sizes/','camper sizes, including the short queen.')}
{L('Bed height','/bed-height/','how high a bed should sit.')}
{L('UK','/uk-bed-sizes/','UK bed sizes.')}
{L('Europe','/european-bed-sizes/','European bed sizes.')}
{L('Australia','/australian-bed-sizes/','Australian bed sizes.')}
{L('IKEA','/ikea-bed-sizes/','IKEA bed sizes sold in the US.')}
"""
