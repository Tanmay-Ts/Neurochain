# 🧠 NeuroChain v3

**AI-powered reputation risk intelligence for founders.**

A founder gets your LinkedIn DM → visits your URL → enters their company name → immediately gets a personal dashboard monitoring their brand across news, Google, and YouTube — with email alerts when threats are detected.

---

## What's New in v3 (vs hackathon)

| Feature | Hackathon | v3 |
|---|---|---|
| Signup | Admin-only | Public self-serve |
| Brand scoping | Shared (everyone sees same data) | Per-founder isolated |
| Free trial | None | 7-day auto-expiry |
| Email alerts | None | Gmail SMTP (high/critical escalation) |
| Daily digest | None | 8AM UTC daily summary |
| Trial expiry wall | None | Upgrade prompt on day 8 |
| Welcome email | None | Sent on signup |

---

## Founder Journey (Your LinkedIn → Their Dashboard)

```
1. You DM founder on LinkedIn
       ↓
2. Founder opens your Railway URL
       ↓
3. Lands on NeuroChain homepage (hero + 3 value props + CTA)
       ↓
4. Clicks "Start Free Trial"
       ↓
5. Enters: Name · Company Name · Email · Password
       ↓
6. Auto-logged in → Dashboard for their company
       ↓
7. Pipeline runs immediately in background
       ↓
8. Welcome email sent to their inbox
       ↓
9. Signals collected → incidents detected → risk scored
       ↓
10. Email alert sent when High/Critical risk found
    Daily digest every morning at 8AM UTC
       ↓
11. Day 8 → Trial expired wall → contact to upgrade
```

---

## Email Alerts (Gmail SMTP)

Two triggers:

**1. Escalation Alert** — sent immediately when an incident reaches High or Critical risk.
Subject: `⚠️ [HIGH] Reputation alert: Nike — Legal Accusation`

**2. Daily Digest** — sent every day at 8:00 AM UTC.
Subject: `📊 NeuroChain daily digest — Nike (3 open incidents)`

Both can be toggled by the founder in Settings.

---

## Setup (Local)

```bash
# 1. Clone / unzip
cd neurochain_v3

# 2. Virtual environment
python -m venv venv && source venv/bin/activate

# 3. Install
pip install -r requirements.txt

# 4. Configure
cp .env.example .env
# Edit .env — OPENAI_API_KEY is required minimum

# 5. Gmail SMTP setup (for email alerts)
# a) Enable 2-Step Verification on your Gmail
# b) myaccount.google.com → Security → App passwords
# c) Generate App Password → copy 16 chars (no spaces)
# d) Add to .env: GMAIL_ADDRESS=you@gmail.com  GMAIL_APP_PW=xxxxxxxxxxxxxx

# 6. Init DB
python manage.py seed

# 7. Validate
python manage.py test-keys

# 8. Run
streamlit run app.py
```

Open **http://localhost:8501** — you'll see the public landing page.

---

## Deploy to Railway

```bash
# Push to GitHub first
git init && git add . && git commit -m "neurochain v3"
git remote add origin https://github.com/YOUR/repo.git
git push -u origin main
```

1. [railway.app](https://railway.app) → **New Project** → Deploy from GitHub
2. **Add Plugin → PostgreSQL** — sets `DATABASE_URL` automatically
3. **Variables** tab → add:

```
OPENAI_API_KEY       = sk-...
SECRET_KEY           = <random 32 chars>
GMAIL_ADDRESS        = you@gmail.com
GMAIL_APP_PW         = your16charapppassword
NEWSAPI_KEY          = ...
OPENAI_MODEL         = gpt-4o-mini
COLLECT_INTERVAL     = 15
```

4. Deploy → `yourapp.up.railway.app` in ~90 seconds
5. Share **that URL** in your LinkedIn DMs

---

## Management CLI

```bash
python manage.py migrate                      # create DB tables
python manage.py seed                         # create admin account
python manage.py status                       # DB health + row counts
python manage.py list-users                   # see all signed-up founders
python manage.py extend-trial you@co.com 14   # extend someone's trial
python manage.py test-keys                    # validate all API keys
```

---

## Per-Founder Data Isolation

Every `Signal` and `Incident` row has a `user_id` foreign key.
Queries are always filtered by `user_id` — **founders never see each other's data**.

```python
# All queries scoped to the logged-in user
db.query(Incident).filter(Incident.user_id == user["id"])
db.query(Signal).filter(Signal.user_id == user["id"])
```

---

## Project Structure

```
neurochain_v3/
├── app.py               ← Full Streamlit app (landing, signup, login, dashboard)
├── auth.py              ← Signup, login, trial check, notification prefs
├── config.py            ← All env vars + risk weights
├── database.py          ← SQLAlchemy models (User, Signal, Incident, TimelineEvent)
├── notifications.py     ← Gmail SMTP: escalation alerts + daily digest
├── scheduler.py         ← APScheduler: per-user pipeline + 8AM digest
├── manage.py            ← CLI tools
├── requirements.txt
├── railway.toml
├── Procfile
├── .env.example
├── .gitignore
├── .streamlit/config.toml
├── core/
│   ├── risk_engine.py   ← Deterministic risk scoring
│   ├── ai_engine.py     ← OpenAI: claim extraction, summary, response draft
│   └── pipeline.py      ← Agentic signal → incident loop
└── collectors/
    ├── news.py          ← NewsAPI (scoped per user)
    ├── google.py        ← Google Custom Search (scoped per user)
    └── youtube.py       ← YouTube Data API v3 (scoped per user)
```

---

## Free API Keys You Need

| Service | Free Tier | Where |
|---|---|---|
| OpenAI | Pay-per-use (cheap on gpt-4o-mini) | platform.openai.com |
| NewsAPI | 100 req/day | newsapi.org |
| Google CSE | 100 queries/day | developers.google.com/custom-search |
| YouTube | 10,000 units/day | console.cloud.google.com |

---

## One-Line Pitch

**NeuroChain monitors your brand reputation 24/7, scores threats before they escalate, and tells your PR team exactly what to do — automatically.**
