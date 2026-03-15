"""YouTube Data API v3 collector — searches for brand controversy videos."""
from datetime import datetime, timedelta
import requests
from config import YOUTUBE_API_KEY
from database import Signal, SessionLocal

_SUFFIXES = ["controversy", "scandal", "lawsuit", "fraud", "problem"]


def run(user_id: int, brand: str) -> int:
    if not YOUTUBE_API_KEY:
        print(f"[youtube] YOUTUBE_API_KEY not set")
        return 0

    db = SessionLocal()
    count = 0

    for suffix in _SUFFIXES:
        try:
            r = requests.get(
                "https://www.googleapis.com/youtube/v3/search",
                params={
                    "part":          "snippet",
                    "q":             f"{brand} {suffix}",
                    "type":          "video",
                    "order":         "date",
                    "maxResults":    3,
                    "publishedAfter": (datetime.utcnow() - timedelta(days=30))
                                      .strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "key":           YOUTUBE_API_KEY,
                },
                timeout=10,
            )
            data = r.json()

            if "error" in data:
                msg = data["error"].get("message", "")
                if "quota" in msg.lower():
                    print(f"[youtube] quota exceeded — stopping")
                    break
                print(f"[youtube] API error: {msg}")
                continue

            for item in data.get("items", []):
                s      = item.get("snippet", {})
                vid_id = item.get("id", {}).get("videoId", "")
                title  = s.get("title", "")
                desc   = s.get("description", "")
                text   = f"{title} {desc}".strip()

                if not text or len(text) < 15:
                    continue

                db.add(Signal(
                    user_id      = user_id,
                    brand        = brand,
                    source       = "youtube",
                    source_url   = f"https://youtube.com/watch?v={vid_id}",
                    raw_text     = text[:4000],
                    published_at = datetime.utcnow(),
                ))
                count += 1

            if count:
                db.commit()

        except Exception as e:
            print(f"[youtube] {brand} {suffix}: {e}")

    db.close()
    print(f"[youtube] {brand}: collected {count} signals")
    return count