import time
import requests
import yaml
from pathlib import Path

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; FlippaScout/1.0; research)"}
MAX_RETRIES = 3


def _get_with_retry(url, params):
    for attempt in range(MAX_RETRIES):
        r = requests.get(url, params=params, headers=HEADERS, timeout=30)
        if r.status_code == 429:
            wait = 2 ** (attempt + 2)  # 4, 8, 16 seconds
            print(f"  Rate limited, waiting {wait}s...")
            time.sleep(wait)
            continue
        r.raise_for_status()
        return r.json()
    print("  Skipping after max retries.")
    return None

def fetch_search_pages():
    base = Path(__file__).resolve().parents[1]
    cfg = yaml.safe_load((base / "sources.yml").read_text())["flippa"]

    url = cfg["base_url"]
    page_size = cfg.get("page_size", 30)
    max_pages = cfg.get("max_pages", 3)
    sort = cfg.get("sort", "most_recent")
    delay = cfg.get("rate_limit_delay", 2.0)

    all_listings = []

    for prop_type in cfg["property_types"]:
        for page in range(1, max_pages + 1):
            params = {
                "filter[status]": "open",
                "filter[property_type]": prop_type,
                "sort_alias": sort,
                "page[number]": page,
                "page[size]": page_size,
            }

            time.sleep(delay)
            body = _get_with_retry(url, params)
            if body is None:
                break

            data = body.get("data", [])
            if not data:
                break

            all_listings.extend(data)

    return all_listings
