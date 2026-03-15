"""
local_test.py — Run before streamlit run app.py
"""
import sys, os

print("=" * 55)
print("NeuroChain v3 — Local Pre-flight Check")
print("=" * 55)

errors = []
warnings = []

# ── 1. Python ─────────────────────────────────────────────────
v = sys.version_info
print(f"\n[1/8] Python version: {v.major}.{v.minor}.{v.micro}", end=" ")
if v.major == 3 and v.minor >= 10:
    print("✅")
else:
    print("⚠️  (recommend 3.10+)")
    warnings.append("Python < 3.10")

# ── 2. Dependencies ───────────────────────────────────────────
print("\n[2/8] Checking dependencies...")
REQUIRED = ["streamlit","openai","sqlalchemy","requests",
            "apscheduler","dotenv","bcrypt","pandas","plotly","tenacity"]
missing = []
for pkg in REQUIRED:
    try:
        __import__("dotenv" if pkg == "dotenv" else pkg)
        print(f"      ✅ {pkg}")
    except ImportError:
        print(f"      ❌ {pkg} NOT INSTALLED")
        missing.append(pkg)
if missing:
    errors.append(f"Missing packages: {', '.join(missing)}. Run: pip install -r requirements.txt")

# ── 3. .env ───────────────────────────────────────────────────
print("\n[3/8] Checking .env file...")
if os.path.exists(".env"):
    print("      ✅ .env found")
else:
    print("      ⚠️  .env not found — copy .env.example to .env")
    warnings.append(".env missing")

# ── 4. Env vars ───────────────────────────────────────────────
print("\n[4/8] Checking environment variables...")
from dotenv import load_dotenv
load_dotenv()

openai_key = os.getenv("OPENAI_API_KEY", "").strip()
secret_key = os.getenv("SECRET_KEY", "").strip()
news_key   = os.getenv("NEWS_API_KEY", "").strip()
yt_key     = os.getenv("YOUTUBE_API_KEY", "").strip()
email_addr = os.getenv("EMAIL_SENDER", "").strip()
email_pw   = os.getenv("EMAIL_PASSWORD", "").strip()

print(f"      {'✅' if openai_key else '❌'} OPENAI_API_KEY  = {openai_key[:10]+'...' if openai_key else 'NOT SET'}")
print(f"      {'✅' if secret_key else '⚠️ '} SECRET_KEY     = {'set' if secret_key else 'not set (will use default)'}")
print(f"      {'✅' if news_key   else '⚠️ '} NEWS_API_KEY   = {'set' if news_key else 'not set (optional)'}")
print(f"      {'✅' if yt_key     else '⚠️ '} YOUTUBE_API_KEY = {'set' if yt_key else 'not set (optional)'}")
print(f"      {'✅' if email_addr else '⚠️ '} EMAIL_SENDER   = {email_addr if email_addr else 'not set (optional)'}")
print(f"      {'✅' if email_pw   else '⚠️ '} EMAIL_PASSWORD = {'set' if email_pw else 'not set (optional)'}")

if not openai_key:
    errors.append("OPENAI_API_KEY is not set")

# ── 5. Database ───────────────────────────────────────────────
print("\n[5/8] Testing database...")
try:
    from database import init_db, SessionLocal, User, Signal, Incident
    init_db()
    db = SessionLocal()
    u = db.query(User).count()
    s = db.query(Signal).count()
    i = db.query(Incident).count()
    db.close()
    print(f"      ✅ Connected — users={u} signals={s} incidents={i}")
except Exception as e:
    print(f"      ❌ DB error: {e}")
    errors.append(f"Database: {e}")

# ── 6. Auth ───────────────────────────────────────────────────
print("\n[6/8] Testing auth...")
try:
    from auth import ensure_admin, hash_pw, verify_pw
    ensure_admin()
    h = hash_pw("testpass123")
    assert verify_pw("testpass123", h) and not verify_pw("wrong", h)
    print("      ✅ bcrypt OK")
    from database import SessionLocal, User
    db = SessionLocal()
    admin = db.query(User).filter(User.role == "admin").first()
    db.close()
    print(f"      ✅ Admin: {admin.email if admin else 'not found'}")
except Exception as e:
    print(f"      ❌ Auth error: {e}")
    errors.append(f"Auth: {e}")

# ── 7. Risk engine ────────────────────────────────────────────
print("\n[7/8] Testing risk engine...")
try:
    import traceback
    from core.risk_engine import score_incident, detect_claim_type, explain
    score, level, bd = score_incident("newsapi", "legal_accusation", 8.0, 15)
    assert 0 < score <= 100
    assert level in ("low","medium","high","critical")
    ct = detect_claim_type("Nike sued for fraud")
    assert ct == "legal_accusation", f"got {ct}"
    print(f"      ✅ score={score} level={level} claim_type={ct}")
except Exception as e:
    tb = traceback.format_exc()
    print(f"      ❌ Risk engine error: {e}")
    print(f"         Traceback:\n{tb}")
    errors.append(f"Risk engine: {e}")

# ── 8. OpenAI ─────────────────────────────────────────────────
print("\n[8/8] Testing OpenAI...")
if not openai_key:
    print("      ⚠️  Skipped — OPENAI_API_KEY not set")
else:
    try:
        import openai
        print(f"      openai version : {openai.__version__}")
        org_id  = os.getenv("OPENAI_ORG_ID",     "").strip()
        proj_id = os.getenv("OPENAI_PROJECT_ID", "").strip()
        print(f"      org_id         : {org_id  if org_id  else 'not set'}")
        print(f"      project_id     : {proj_id if proj_id else 'not set (add if using sk-proj- key)'}")
        kwargs = {"api_key": openai_key}
        if org_id:  kwargs["organization"] = org_id
        if proj_id: kwargs["project"]      = proj_id
        client = openai.OpenAI(**kwargs)
        model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        r = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": "Reply with the single word: OK"}],
            max_tokens=5,
        )
        print(f"      ✅ {model}: {r.choices[0].message.content.strip()}")
    except Exception as e:
        import traceback
        err_str = str(e)
        if "401" in err_str or "invalid_api_key" in err_str or "Incorrect API key" in err_str:
            print("      ❌ API key INVALID (401)")
            print("         Go to: platform.openai.com/api-keys → Create new secret key")
            print("         For sk-proj- keys: also copy the Project ID and add to .env:")
            print("         OPENAI_PROJECT_ID=proj_xxxxxxxxxxxxxxxxxxxx")
            errors.append("OpenAI 401 — key invalid. Get a new one at platform.openai.com/api-keys")
        elif "proxies" in err_str:
            print("      ❌ httpx version conflict")
            print("         Fix: pip install 'httpx<0.28'")
            errors.append("OpenAI httpx conflict — run: pip install 'httpx<0.28'")
        else:
            print(f"      ❌ OpenAI error: {e}")
            print(traceback.format_exc())
            errors.append(f"OpenAI: {e}")

# ── Summary ───────────────────────────────────────────────────
print("\n" + "=" * 55)
if errors:
    print(f"❌  {len(errors)} error(s):\n")
    for i, e in enumerate(errors, 1):
        print(f"   {i}. {e}")
    print()
else:
    if warnings:
        print(f"⚠️   {len(warnings)} warning(s):")
        for w in warnings:
            print(f"   · {w}")
    print("\n✅  All checks passed!\n")
    print("   Run:  streamlit run app.py")
    print("   Open: http://localhost:8501")
print("=" * 55)