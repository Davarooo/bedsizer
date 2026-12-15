"""Tell Bing (IndexNow) which pages changed in this deploy.

Compares dist/hashes.json with the hashes that were live before this deploy and sends
only new or changed URLs. Run after the deploy has finished.
"""
import json
import sys
import urllib.request
from pathlib import Path

SITE = "https://bedsizer.com"
KEY = "bb222ee1b262f8fb0b04949131c6c776"
DIST = Path(__file__).resolve().parent.parent / "dist"


def main():
    new = json.loads((DIST / "hashes.json").read_text())
    prev = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    old = json.loads(prev.read_text() or "{}") if prev and prev.exists() else {}
    changed = [SITE + p for p, h in new.items() if old.get(p) != h]
    if not changed:
        print("nothing changed")
        return
    body = json.dumps({"host": "bedsizer.com", "key": KEY, "keyLocation": f"{SITE}/{KEY}.txt",
                       "urlList": changed[:10000]}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body,
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    with urllib.request.urlopen(req, timeout=30) as r:
        print("IndexNow", r.status, "for", len(changed), "urls")


if __name__ == "__main__":
    sys.exit(main())
