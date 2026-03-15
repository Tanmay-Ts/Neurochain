"""
manage.py — NeuroChain v3 CLI
  python manage.py migrate
  python manage.py seed
  python manage.py status
  python manage.py test-keys
  python manage.py list-users
  python manage.py extend-trial <email> <days>
"""
import sys


def migrate():
    from database import init_db
    init_db()
    print("✅ Tables created.")

def seed():
    migrate()
    from auth import ensure_admin
    ensure_admin()
    print("✅ Admin seeded: admin@neurochain.ai / neurochain-admin-2024")

def status():
    from database import SessionLocal, User, Signal, Incident
    from config import DATABASE_URL
    db = SessionLocal()
    try:
        print(f"✅ DB: {DATABASE_URL[:50]}")
        print(f"   Users:     {db.query(User).count()}")
        print(f"   Signals:   {db.query(Signal).count()}")
        print(f"   Incidents: {db.query(Incident).count()}")
        print(f"   Pending:   {db.query(Signal).filter(Signal.processed==False).count()}")
    finally:
        db.close()

def list_users():
    from database import SessionLocal, User
    from auth import trial_days_left, _to_dict
    db = SessionLocal()
    try:
        users = db.query(User).order_by(User.created_at.desc()).all()
        print(f"{'Email':<30} {'Company':<20} {'Trial':<8} {'Role':<10}")
        print("-" * 72)
        for u in users:
            d = _to_dict(u)
            days = trial_days_left(d) if u.role != "admin" else "∞"
            print(f"{u.email:<30} {u.company_name:<20} {str(days)+'d':<8} {u.role:<10}")
    finally:
        db.close()

def extend_trial(email: str, days: int):
    from database import SessionLocal, User
    from datetime import datetime, timedelta
    db = SessionLocal()
    try:
        u = db.query(User).filter(User.email == email).first()
        if not u:
            print(f"❌ User not found: {email}")
            return
        u.trial_start = datetime.utcnow() - timedelta(days=0)
        from config import TRIAL_DAYS
        # set trial_start so that (trial_start + days) = now + extra days
        u.trial_start = datetime.utcnow() - timedelta(days=TRIAL_DAYS - days)
        db.commit()
        print(f"✅ Trial extended to {days} days for {email}")
    finally:
        db.close()

def test_keys():
    print("=" * 52)
    results = {}
    from config import OPENAI_API_KEY, OPENAI_MODEL
    if not OPENAI_API_KEY:
        print("❌ OPENAI_API_KEY not set")
        results["openai"] = False
    else:
        try:
            import openai as _oai
            _oai.api_key = OPENAI_API_KEY
            r = _oai.OpenAI(api_key=OPENAI_API_KEY).chat.completions.create(
                model=OPENAI_MODEL,
                messages=[{"role":"user","content":"Reply OK only."}],
                max_tokens=5)
            print(f"✅ OpenAI: {r.choices[0].message.content.strip()}")
            results["openai"] = True
        except Exception as e:
            print(f"❌ OpenAI: {e}")
            results["openai"] = False

    from config import GMAIL_ADDRESS, GMAIL_APP_PW
    if not GMAIL_ADDRESS or not GMAIL_APP_PW:
        print("⚠️  GMAIL_ADDRESS / GMAIL_APP_PW not set")
        results["gmail"] = None
    else:
        try:
            import smtplib
            with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
                s.login(GMAIL_ADDRESS, GMAIL_APP_PW)
            print(f"✅ Gmail SMTP: {GMAIL_ADDRESS}")
            results["gmail"] = True
        except Exception as e:
            print(f"❌ Gmail SMTP: {e}")
            results["gmail"] = False

    try:
        from database import init_db, SessionLocal, User
        init_db()
        db = SessionLocal(); db.query(User).count(); db.close()
        print("✅ Database: OK")
        results["db"] = True
    except Exception as e:
        print(f"❌ Database: {e}")
        results["db"] = False

    print("=" * 52)
    if any(v is False for v in results.values()):
        print("❌ Some checks failed.")
        sys.exit(1)
    else:
        print("✅ All checks passed.")

if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print(__doc__)
    elif args[0] == "migrate":        migrate()
    elif args[0] == "seed":           seed()
    elif args[0] == "status":         status()
    elif args[0] == "list-users":     list_users()
    elif args[0] == "test-keys":      test_keys()
    elif args[0] == "extend-trial" and len(args) == 3:
        extend_trial(args[1], int(args[2]))
    else:
        print(__doc__)