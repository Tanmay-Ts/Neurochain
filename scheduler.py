"""
Agentic scheduler.
Every 15 min  → collect + process signals for every active user.
Every day 8am → send daily digest emails.
"""
import threading
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from config import COLLECT_INTERVAL_MINUTES
from database import SessionLocal, Signal, User

_sched: BackgroundScheduler | None = None


def _run_all_users():
    print(f"[scheduler] pipeline start {datetime.utcnow().isoformat()}")
    from collectors import news, google, youtube
    from core.pipeline import process_signal
    from notifications import send_escalation_alert
    from auth import _to_dict

    db = SessionLocal()
    try:
        # Only collect for active trial users
        users = db.query(User).filter(User.is_active == True).all()
        for user in users:
            brand = user.company_name
            try:
                n  = news.run(user.id, brand)
                g  = google.run(user.id, brand)
                yt = youtube.run(user.id, brand)
                print(f"[scheduler] {brand} (uid={user.id}): news={n} google={g} yt={yt}")
            except Exception as e:
                print(f"[scheduler] collect error {brand}: {e}")

        # Process unprocessed signals
        unproc = (db.query(Signal)
                  .filter(Signal.processed == False)
                  .order_by(Signal.collected_at)
                  .limit(200)
                  .all())

        for sig in unproc:
            try:
                incident = process_signal(sig, db)
                if incident and incident.risk_level in ("high", "critical"):
                    if not incident.alert_sent:
                        # Find user and send alert
                        user = db.query(User).filter(User.id == sig.user_id).first()
                        if user and user.email_alerts:
                            sent = send_escalation_alert(_to_dict(user), incident)
                            if sent:
                                incident.alert_sent = True
                                db.commit()
            except Exception as e:
                print(f"[scheduler] signal {sig.id}: {e}")

    finally:
        db.close()
    print(f"[scheduler] pipeline done {datetime.utcnow().isoformat()}")


def start():
    global _sched
    if _sched and _sched.running:
        return
    _sched = BackgroundScheduler(timezone="UTC")

    # Collection pipeline
    _sched.add_job(_run_all_users, "interval",
                   minutes=COLLECT_INTERVAL_MINUTES,
                   id="pipeline", replace_existing=True)

    # Daily digest at 8:00 AM UTC
    from notifications import run_daily_digests
    _sched.add_job(run_daily_digests, "cron",
                   hour=8, minute=0, id="digest", replace_existing=True)

    _sched.start()
    print(f"[scheduler] started — collect every {COLLECT_INTERVAL_MINUTES}min, digest at 08:00 UTC")


def trigger_now():
    t = threading.Thread(target=_run_all_users, daemon=True)
    t.start()
