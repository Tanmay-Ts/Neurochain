from datetime import datetime
import requests
from config import GOOGLE_CSE_KEY, GOOGLE_CSE_ID
from database import Signal, SessionLocal

_SUFFIXES = ["controversy", "scandal", "lawsuit", "problem"]


def run(user_id: int, brand: str) -> int:
    if not GOOGLE_CSE_KEY or not GOOGLE_CSE_ID:
        return 0
    db = SessionLocal()
    count = 0
    for suf in _SUFFIXES:
        try:
            r = requests.get("https://www.googleapis.com/customsearch/v1", params={
                "key": GOOGLE_CSE_KEY, "cx": GOOGLE_CSE_ID,
                "q": f"{brand} {suf}", "num": 5, "dateRestrict": "d1",
            }, timeout=10)
            r.raise_for_status()
            for item in r.json().get("items", []):
                text = f"{item.get('title','')} {item.get('snippet','')}".strip()
                if not text:
                    continue
                db.add(Signal(user_id=user_id, brand=brand, source="google",
                              source_url=item.get("link", ""), raw_text=text[:4000],
                              published_at=datetime.utcnow()))
                count += 1
            db.commit()
        except Exception as e:
            print(f"[google] {brand} {suf}: {e}")
    db.close()
    return count
