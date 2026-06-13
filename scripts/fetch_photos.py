"""Download player portrait photos from Wikipedia (Wikimedia Commons lead images)
into app/modules/prediction/data/photos/<slug>.jpg for the roster in players.json.

Uses only the Python stdlib. Images come from Wikipedia page "pageimages" (the
infobox portrait), typically CC BY-SA / public-domain on Wikimedia Commons — keep
attribution in mind for anything beyond a coursework demo.

Run:  venv/Scripts/python.exe scripts/fetch_photos.py
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

DATA_DIR = os.path.join(
    os.path.dirname(__file__), "..", "app", "modules", "prediction", "data"
)
PHOTOS_DIR = os.path.join(DATA_DIR, "photos")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
THUMB_SIZE = 500


def _get(url: str, parse_json: bool, retries: int = 4):
    """GET with simple backoff on HTTP 429 (rate limit)."""
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r) if parse_json else r.read()
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < retries - 1:
                wait = 5 * (attempt + 1)
                print(f"    429 rate-limited, waiting {wait}s ...")
                time.sleep(wait)
                continue
            raise


def _api(params: dict) -> dict:
    url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(params)
    return _get(url, parse_json=True)


def thumb_url(title: str) -> str | None:
    data = _api({
        "action": "query", "format": "json", "redirects": 1,
        "prop": "pageimages", "piprop": "thumbnail", "pithumbsize": THUMB_SIZE,
        "titles": title,
    })
    pages = data.get("query", {}).get("pages", {})
    for page in pages.values():
        thumb = page.get("thumbnail", {}).get("source")
        if thumb:
            return thumb
    return None


def download(url: str, dest: str) -> None:
    data = _get(url, parse_json=False)
    with open(dest, "wb") as f:
        f.write(data)


def main() -> None:
    with open(os.path.join(DATA_DIR, "players.json"), encoding="utf-8") as f:
        players = json.load(f)
    os.makedirs(PHOTOS_DIR, exist_ok=True)

    ok, failed = 0, []
    for p in players:
        name, slug = p["name"], p["slug"]
        dest = os.path.join(PHOTOS_DIR, f"{slug}.jpg")
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            ok += 1
            continue  # already downloaded
        try:
            # try "<Name>", then "<Name> (tennis)"
            url = thumb_url(name) or thumb_url(f"{name} (tennis)")
            if not url:
                failed.append((name, "no image"))
                print(f"  [skip] {name}: no image found")
                continue
            download(url, dest)
            size = os.path.getsize(dest)
            ok += 1
            print(f"  [ok]   {name:24} <- {url.split('/')[-1]} ({size//1024} KB)")
        except Exception as e:  # noqa: BLE001
            failed.append((name, str(e)))
            print(f"  [err]  {name}: {e}")
        time.sleep(1.2)  # be polite to the API

    print(f"\nDownloaded {ok}/{len(players)} portraits into {PHOTOS_DIR}")
    if failed:
        print("Not fetched:", [n for n, _ in failed])


if __name__ == "__main__":
    main()
