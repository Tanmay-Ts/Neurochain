import os
from dotenv import load_dotenv
load_dotenv()

# ── AI ────────────────────────────────────────────────────────
OPENAI_API_KEY    = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL      = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
OPENAI_ORG_ID     = os.getenv("OPENAI_ORG_ID", "").strip()      # optional
OPENAI_PROJECT_ID = os.getenv("OPENAI_PROJECT_ID", "").strip()  # optional for sk-proj- keys

# ── Data Sources (mapped to YOUR .env variable names) ─────────
NEWSAPI_KEY     = os.getenv("NEWS_API_KEY", "").strip()
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY", "").strip()
GOOGLE_CSE_KEY  = os.getenv("GOOGLE_CSE_KEY", "").strip()
GOOGLE_CSE_ID   = os.getenv("GOOGLE_CSE_ID", "").strip()
SERPAPI_KEY     = os.getenv("SERPAPI_KEY", "").strip()

# ── Database ──────────────────────────────────────────────────
DATABASE_URL = os.getenv("DATABASE_URL", "").strip() or "sqlite:///./neurochain.db"
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

# ── Email (mapped to YOUR .env variable names) ────────────────
GMAIL_ADDRESS = os.getenv("EMAIL_SENDER", "").strip()
GMAIL_APP_PW  = os.getenv("EMAIL_PASSWORD", "").strip()

# ── Trial ─────────────────────────────────────────────────────
TRIAL_DAYS = 7

# ── Scheduler ─────────────────────────────────────────────────
COLLECT_INTERVAL_MINUTES = int(os.getenv("COLLECT_INTERVAL", "15"))

# ── Risk Weights ──────────────────────────────────────────────
SOURCE_WEIGHTS = {
    "newsapi": 10, "youtube": 7, "google": 6, "manual": 9, "unknown": 2,
}
SEVERITY_WEIGHTS = {
    "legal_accusation": 10, "safety_concern": 9, "financial_claim": 8,
    "misinformation": 7,    "negative_opinion": 4, "neutral": 1,
}
RISK_BANDS = {"low": 25, "medium": 55, "high": 80}