"""
Run this to test each API individually.
python test_apis.py
"""
import os
from dotenv import load_dotenv
load_dotenv()

# ── YouTube ───────────────────────────────────────────────────
print("\n=== YouTube API Test ===")
yt_key = os.getenv("YOUTUBE_API_KEY", "")
if not yt_key:
    print("❌ YOUTUBE_API_KEY not set")
else:
    try:
        import requests
        r = requests.get(
            "https://www.googleapis.com/youtube/v3/search",
            params={
                "part": "snippet",
                "q": "Nike controversy",
                "type": "video",
                "maxResults": 3,
                "key": yt_key,
            },
            timeout=10,
        )
        data = r.json()
        if "error" in data:
            print(f"❌ YouTube error: {data['error']['message']}")
        else:
            items = data.get("items", [])
            print(f"✅ YouTube working — found {len(items)} results")
            for item in items:
                print(f"   · {item['snippet']['title'][:60]}")
    except Exception as e:
        print(f"❌ YouTube exception: {e}")

# ── SerpAPI ───────────────────────────────────────────────────
print("\n=== SerpAPI Test ===")
serp_key = os.getenv("SERPAPI_KEY", "")
if not serp_key:
    print("❌ SERPAPI_KEY not set")
else:
    try:
        import requests
        r = requests.get(
            "https://serpapi.com/search",
            params={
                "engine":  "google",
                "q":       '"Nike" controversy',
                "tbm":     "nws",
                "num":     3,
                "api_key": serp_key,
            },
            timeout=15,
        )
        data = r.json()
        if "error" in data:
            print(f"❌ SerpAPI error: {data['error']}")
        else:
            results = data.get("news_results", data.get("organic_results", []))
            print(f"✅ SerpAPI working — found {len(results)} results")
            for item in results[:3]:
                print(f"   · {item.get('title','')[:60]}")
            # Check remaining credits
            info = data.get("search_information", {})
            print(f"   Credits info: {info}")
    except Exception as e:
        print(f"❌ SerpAPI exception: {e}")

# ── NewsAPI ───────────────────────────────────────────────────
print("\n=== NewsAPI Test ===")
news_key = os.getenv("NEWS_API_KEY", "")
if not news_key:
    print("❌ NEWS_API_KEY not set")
else:
    try:
        import requests
        r = requests.get(
            "https://newsapi.org/v2/everything",
            params={
                "q": "Nike",
                "pageSize": 3,
                "apiKey": news_key,
            },
            timeout=10,
        )
        data = r.json()
        if data.get("status") == "ok":
            articles = data.get("articles", [])
            print(f"✅ NewsAPI working — found {len(articles)} articles")
            for a in articles:
                print(f"   · {a.get('title','')[:60]}")
        else:
            print(f"❌ NewsAPI: {data.get('message','unknown error')}")
            if "upgrade" in str(data.get("message","")).lower():
                print("   → Free plan blocks server requests. Only works in browser.")
    except Exception as e:
        print(f"❌ NewsAPI exception: {e}")

print("\n=== Done ===")