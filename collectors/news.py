from datetime import datetime, timedelta
import requests
from config import NEWSAPI_KEY
from database import Signal, SessionLocal


def run(user_id: int, brand: str) -> int:
    if not NEWSAPI_KEY:
        return 0
    db = SessionLocal()
    count = 0
    try:
        r = requests.get("https://newsapi.org/v2/everything", params={
            "q": f'"{brand}"',
            "from": (datetime.utcnow() - timedelta(hours=24)).strftime("%Y-%m-%d"),
            "sortBy": "publishedAt", "language": "en",
            "pageSize": 20, "apiKey": NEWSAPI_KEY,
        }, timeout=10)
        r.raise_for_status()
        for a in r.json().get("articles", []):
            text = f"{a.get('title','')} {a.get('description','')} {a.get('content','')}".strip()
            if not text:
                continue
            db.add(Signal(user_id=user_id, brand=brand, source="newsapi",
                          source_url=a.get("url", ""), raw_text=text[:4000],
                          published_at=_dt(a.get("publishedAt"))))
            count += 1
        db.commit()
    except Exception as e:
        print(f"[news] {brand}: {e}")
    finally:
        db.close()
    return count


def _dt(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return datetime.utcnow()
