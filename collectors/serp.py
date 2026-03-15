"""
SerpAPI collector — replaces NewsAPI + Google CSE.
Uses your existing SERPAPI_KEY to search Google News for brand mentions.
Free plan: 100 searches/month. Paid: unlimited.
"""
from datetime import datetime
import requests
from config import SERPAPI_KEY
from database import Signal, SessionLocal

_SUFFIXES = [
    "controversy", "lawsuit", "scandal",
    "problem", "fraud", "recall", "misleading"
]


def run(user_id: int, brand: str) -> int:
    if not SERPAPI_KEY:
        print(f"[serp] SERPAPI_KEY not set — skipping")
        return 0

    db = SessionLocal()
    count = 0

    for suffix in _SUFFIXES:
        try:
            # Google News search via SerpAPI
            r = requests.get(
                "https://serpapi.com/search",
                params={
                    "engine":  "google",
                    "q":       f'"{brand}" {suffix}',
                    "tbm":     "nws",        # news tab
                    "num":     5,
                    "tbs":     "qdr:d",      # past 24 hours
                    "api_key": SERPAPI_KEY,
                },
                timeout=15,
            )
            r.raise_for_status()
            data = r.json()

            news_results = data.get("news_results", [])

            # Also grab organic results if news_results empty
            if not news_results:
                news_results = data.get("organic_results", [])

            for item in news_results:
                title   = item.get("title", "")
                snippet = item.get("snippet", "") or item.get("description", "")
                link    = item.get("link",  "") or item.get("url", "")
                text    = f"{title} {snippet}".strip()

                if not text or len(text) < 20:
                    continue

                db.add(Signal(
                    user_id      = user_id,
                    brand        = brand,
                    source       = "google",
                    source_url   = link,
                    raw_text     = text[:4000],
                    published_at = datetime.utcnow(),
                ))
                count += 1

            if news_results:
                db.commit()

        except requests.exceptions.HTTPError as e:
            if e.response is not None and e.response.status_code == 429:
                print(f"[serp] Rate limit hit — stopping early")
                break
            print(f"[serp] HTTP error for '{brand} {suffix}': {e}")
        except Exception as e:
            print(f"[serp] Error for '{brand} {suffix}': {e}")

    db.close()
    print(f"[serp] {brand}: collected {count} signals")
    return count