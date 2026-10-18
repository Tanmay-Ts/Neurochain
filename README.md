# NeuroChain

Reputation-risk monitoring for founders. It collects mentions of a brand from news, Google and YouTube, groups them into incidents, scores the risk and sends an email when something turns serious.

- **Mumbai Hacks 2025:** top 5 of 5,000 teams with an earlier version of this project.
- **AIBoomi Startup Weekend, Jan 2026:** [demo video](https://youtu.be/EgfDnuKq1m8).
- **v3 (this repo, Mar 2026):** public sign-up, per-user data isolation, a 7-day trial, email alerts and a daily digest.
- NeuroChain later became [Vigil](https://getvigil.in).

## How it works

```
collectors/ (NewsAPI, Google Custom Search, YouTube Data API)
  → core/pipeline.py      signals → incidents
  → core/risk_engine.py   deterministic risk score
  → core/ai_engine.py     OpenAI: claim extraction, summary, response draft
  → notifications.py      High/Critical alerts + 8:00 UTC daily digest
```

The risk score is rule-based. The LLM only explains incidents and drafts responses. Every `Signal` and `Incident` row carries a `user_id`, and every query filters on it, so users never see each other's data.

Stack: Streamlit, SQLAlchemy (SQLite locally, Postgres on Railway), APScheduler, OpenAI.

## Run locally

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # OPENAI_API_KEY is the minimum; NEWSAPI_KEY, Google CSE and YouTube keys add sources
python manage.py seed         # create tables and the admin account
python manage.py test-keys    # check the API keys
streamlit run app.py          # http://localhost:8501
```

Email alerts need a Gmail address and an app password (`GMAIL_ADDRESS`, `GMAIL_APP_PW`) in `.env`.

## Management CLI

```bash
python manage.py migrate                      # create DB tables
python manage.py status                       # DB health and row counts
python manage.py list-users                   # signed-up users
python manage.py extend-trial you@co.com 14   # extend a trial
```

Deploys to Railway as is (`railway.toml`, `Procfile`); add the Postgres plugin and the same variables as `.env`.
