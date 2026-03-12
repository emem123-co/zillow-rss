#!/usr/bin/env python3
"""
Zillow RSS Feed Generator
=========================
Monitors Zillow for new listings and price/status changes across specified
zip codes and writes a standard RSS 2.0 feed file.

Run on a schedule (cron / launchd) to keep the feed up to date.

Output files (written next to this script):
  feed.xml       – RSS 2.0 feed consumed by your reader
  state.json     – persisted listing data for change detection
  zillow_rss.log – rolling log
"""

import json
import logging
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from bs4 import BeautifulSoup

# ── Configuration ─────────────────────────────────────────────────────────────

ZIP_CODES   = ["45230", "45255", "45244"]
BASE_URL    = "https://www.zillow.com"
MAX_ITEMS   = 200       # maximum items kept in the feed
DELAY_SECS  = 4         # seconds between requests (be polite to Zillow's servers)

BASE_DIR    = Path(__file__).parent
STATE_FILE  = BASE_DIR / "state.json"
FEED_FILE   = BASE_DIR / "feed.xml"
LOG_FILE    = BASE_DIR / "zillow_rss.log"

# ── Logging ───────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger(__name__)

# ── HTTP Session ──────────────────────────────────────────────────────────────

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept":                    "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language":           "en-US,en;q=0.9",
    "Accept-Encoding":           "gzip, deflate, br",
    "DNT":                       "1",
    "Connection":                "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest":            "document",
    "Sec-Fetch-Mode":            "navigate",
    "Sec-Fetch-Site":            "none",
    "Sec-Ch-Ua":                 '"Chromium";v="122", "Not(A:Brand";v="24", "Google Chrome";v="122"',
    "Sec-Ch-Ua-Mobile":          "?0",
    "Sec-Ch-Ua-Platform":        '"macOS"',
})

# ── State persistence ─────────────────────────────────────────────────────────

def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except (json.JSONDecodeError, OSError) as exc:
            log.warning("Could not load state file, starting fresh: %s", exc)
    return {"listings": {}, "feed_items": []}


def save_state(state: dict) -> None:
    STATE_FILE.write_text(json.dumps(state, indent=2))
    log.debug("State saved (%d listings)", len(state["listings"]))

# ── Zillow data fetching ──────────────────────────────────────────────────────

def fetch_listings(zip_code: str) -> list[dict]:
    """
    Fetch active for-sale listings for *zip_code* by parsing Zillow's
    embedded __NEXT_DATA__ JSON.  Returns a list of raw listing dicts
    (may be empty if the request fails or the page structure changes).
    """
    url = f"{BASE_URL}/homes/for_sale/{zip_code}_rb/"
    log.info("[%s] Fetching %s", zip_code, url)
    time.sleep(DELAY_SECS)

    try:
        resp = SESSION.get(url, timeout=30)
        resp.raise_for_status()
    except requests.RequestException as exc:
        log.error("[%s] Request failed: %s", zip_code, exc)
        return []

    soup = BeautifulSoup(resp.text, "html.parser")
    script_tag = soup.find("script", id="__NEXT_DATA__")

    if not script_tag or not script_tag.string:
        log.warning(
            "[%s] __NEXT_DATA__ not found — Zillow may have blocked the request "
            "or changed their page structure. Try increasing DELAY_SECS.",
            zip_code,
        )
        return []

    try:
        data = json.loads(script_tag.string)
    except json.JSONDecodeError as exc:
        log.error("[%s] JSON parse error: %s", zip_code, exc)
        return []

    return _extract_listings(data, zip_code)


def _safe_path(d: dict, *keys, default=None):
    """Walk a nested dict safely, returning *default* if any key is missing."""
    for k in keys:
        if not isinstance(d, dict):
            return default
        d = d.get(k, {})
    return d if d != {} else default


def _extract_listings(data: dict, zip_code: str) -> list[dict]:
    """Pull listing records out of the __NEXT_DATA__ blob."""
    # Primary path used by Zillow's Next.js search page
    search_state = (
        _safe_path(data, "props", "pageProps", "searchPageState") or
        _safe_path(data, "props", "pageProps", "initialReduxState", "search") or
        {}
    )

    raw: list[dict] = []
    for cat_key in ("cat1", "cat2"):
        cat = search_state.get(cat_key, {})
        results = cat.get("searchResults", {})
        for result_key in ("listResults", "mapResults"):
            for item in results.get(result_key, []):
                if item.get("zpid"):
                    item["_zip"] = zip_code
                    raw.append(item)

    # Deduplicate by zpid (mapResults and listResults overlap)
    seen: set[str] = set()
    unique: list[dict] = []
    for listing in raw:
        zpid = str(listing.get("zpid", ""))
        if zpid and zpid not in seen:
            seen.add(zpid)
            unique.append(listing)

    log.info("[%s] Found %d listings", zip_code, len(unique))
    return unique


def normalize(raw: dict) -> dict:
    """Extract the fields we track for change detection."""
    return {
        "zpid":       str(raw.get("zpid", "")),
        "address":    raw.get("address", ""),
        "price":      raw.get("price", ""),
        "beds":       raw.get("beds", ""),
        "baths":      raw.get("baths", ""),
        "area":       raw.get("area", ""),
        "statusType": raw.get("statusType", ""),
        "statusText": raw.get("statusText", ""),
        "detailUrl":  raw.get("detailUrl", ""),
        "imgSrc":     raw.get("imgSrc", ""),
        "zip":        raw.get("_zip", ""),
    }

# ── Change detection ──────────────────────────────────────────────────────────

def detect_changes(
    current_listings: list[dict],
    saved_listings: dict,        # zpid → normalized dict
) -> tuple[list[dict], dict]:
    """
    Compare *current_listings* against *saved_listings*.

    Returns:
        new_feed_items  – list of RSS item dicts for new/changed listings
        updated_saved   – updated copy of saved_listings
    """
    new_items: list[dict] = []
    updated = dict(saved_listings)
    now_str = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S %z")

    for raw in current_listings:
        curr = normalize(raw)
        zpid = curr["zpid"]
        if not zpid:
            continue

        # Resolve full URL
        detail = curr["detailUrl"]
        url = detail if detail.startswith("http") else f"{BASE_URL}{detail}"

        def _summary() -> str:
            parts = []
            if curr["beds"]:  parts.append(f"{curr['beds']} bd")
            if curr["baths"]: parts.append(f"{curr['baths']} ba")
            if curr["area"]:  parts.append(f"{curr['area']} sqft")
            return " · ".join(parts)

        def _html_desc(tag: str) -> str:
            img = f'<img src="{curr["imgSrc"]}" style="max-width:400px"/><br/>' if curr["imgSrc"] else ""
            summary = _summary()
            return (
                f"{img}"
                f"<p><strong>{tag}</strong></p>"
                f"<p><strong>{curr['address']}</strong></p>"
                f"<p>Price: {curr['price']}</p>"
                f"<p>{summary}</p>"
                f"<p>Status: {curr['statusText']}</p>"
                f"<p>ZIP: {curr['zip']}</p>"
                f'<p><a href="{url}">View on Zillow →</a></p>'
            )

        if zpid not in saved_listings:
            new_items.append({
                "title":       f"New Listing: {curr['address']} — {curr['price']}",
                "link":        url,
                "description": _html_desc("🏠 New Listing"),
                "guid":        f"zillow-{zpid}-new",
                "pub_date":    now_str,
            })
        else:
            prev = saved_listings[zpid]
            changes: list[str] = []

            if prev["price"] and curr["price"] and prev["price"] != curr["price"]:
                changes.append(f"Price: {prev['price']} → {curr['price']}")

            if prev["statusType"] != curr["statusType"] and curr["statusType"]:
                changes.append(f"Status: {prev['statusText'] or prev['statusType']} → {curr['statusText'] or curr['statusType']}")

            if changes:
                change_label = " | ".join(changes)
                new_items.append({
                    "title":       f"Update: {curr['address']} — {change_label}",
                    "link":        url,
                    "description": _html_desc(f"📋 {change_label}"),
                    "guid":        f"zillow-{zpid}-{int(time.time())}",
                    "pub_date":    now_str,
                })

        updated[zpid] = curr

    return new_items, updated

# ── RSS generation ────────────────────────────────────────────────────────────

def _xml_escape(s: str) -> str:
    return (
        s.replace("&", "&amp;")
         .replace("<", "&lt;")
         .replace(">", "&gt;")
         .replace('"', "&quot;")
    )


def build_rss(feed_items: list[dict]) -> str:
    now_rfc = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S %z")
    zip_str  = ", ".join(ZIP_CODES)

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">',
        "  <channel>",
        f"    <title>Zillow Listings – Cincinnati OH ({zip_str})</title>",
        f"    <link>{BASE_URL}</link>",
        f"    <description>New listings and price/status changes for ZIP codes {zip_str}</description>",
        f"    <lastBuildDate>{now_rfc}</lastBuildDate>",
        "    <ttl>60</ttl>",
        f'    <atom:link href="file://{FEED_FILE}" rel="self" type="application/rss+xml"/>',
    ]

    for fi in feed_items[:MAX_ITEMS]:
        lines += [
            "    <item>",
            f"      <title>{_xml_escape(fi['title'])}</title>",
            f"      <link>{_xml_escape(fi['link'])}</link>",
            f"      <description><![CDATA[{fi['description']}]]></description>",
            f"      <guid isPermaLink=\"false\">{_xml_escape(fi['guid'])}</guid>",
            f"      <pubDate>{fi['pub_date']}</pubDate>",
            "    </item>",
        ]

    lines += ["  </channel>", "</rss>", ""]
    return "\n".join(lines)

# ── Entry point ───────────────────────────────────────────────────────────────

def main() -> None:
    log.info("=" * 60)
    log.info("Zillow RSS update starting")
    log.info("ZIP codes: %s", ", ".join(ZIP_CODES))

    state          = load_state()
    saved_listings = state.get("listings", {})
    existing_feed  = state.get("feed_items", [])

    all_new_items: list[dict] = []

    for zip_code in ZIP_CODES:
        raw_listings = fetch_listings(zip_code)
        if not raw_listings:
            log.warning("[%s] No listings returned — skipping (existing data preserved)", zip_code)
            continue
        new_items, saved_listings = detect_changes(raw_listings, saved_listings)
        log.info("[%s] %d new feed item(s)", zip_code, len(new_items))
        all_new_items.extend(new_items)

    # Newest items first; cap at MAX_ITEMS
    combined = (all_new_items + existing_feed)[:MAX_ITEMS]

    FEED_FILE.write_text(build_rss(combined))
    log.info("Feed written → %s  (%d items total)", FEED_FILE, len(combined))

    save_state({"listings": saved_listings, "feed_items": combined})
    log.info("Done")
    log.info("=" * 60)


if __name__ == "__main__":
    main()
