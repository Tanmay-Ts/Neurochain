"""
Email notifications via Gmail SMTP.

Setup (one-time):
1. Go to myaccount.google.com → Security → 2-Step Verification → App passwords
2. Generate an App Password for "Mail"
3. Set GMAIL_ADDRESS and GMAIL_APP_PW in your .env
"""
import smtplib
from datetime import datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from config import GMAIL_ADDRESS, GMAIL_APP_PW
from database import SessionLocal, User, Incident


# ─────────────────────────────────────────────────────────────
#  Core send
# ─────────────────────────────────────────────────────────────

def _send(to: str, subject: str, html: str) -> bool:
    if not GMAIL_ADDRESS or not GMAIL_APP_PW:
        print(f"[email] skipped (GMAIL_ADDRESS/GMAIL_APP_PW not set) → {to}: {subject}")
        return False
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"]    = f"NeuroChain <{GMAIL_ADDRESS}>"
        msg["To"]      = to
        msg.attach(MIMEText(html, "html"))
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
            s.login(GMAIL_ADDRESS, GMAIL_APP_PW)
            s.sendmail(GMAIL_ADDRESS, to, msg.as_string())
        print(f"[email] sent → {to}: {subject}")
        return True
    except Exception as e:
        print(f"[email] ERROR → {to}: {e}")
        return False


# ─────────────────────────────────────────────────────────────
#  Templates
# ─────────────────────────────────────────────────────────────

_RISK_COLOR = {
    "low": "#10b981", "medium": "#f59e0b",
    "high": "#ef4444", "critical": "#7c3aed",
}

def _base(content: str) -> str:
    return f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
          background: #f8fafc; margin: 0; padding: 0; color: #1e293b; }}
  .wrap {{ max-width: 600px; margin: 40px auto; background: white;
           border-radius: 12px; overflow: hidden;
           box-shadow: 0 4px 24px rgba(0,0,0,0.08); }}
  .header {{ background: #080c14; padding: 28px 32px; }}
  .header h1 {{ color: white; margin: 0; font-size: 22px; font-weight: 700; }}
  .header p {{ color: #64748b; margin: 4px 0 0; font-size: 13px; }}
  .body {{ padding: 32px; }}
  .badge {{ display: inline-block; padding: 3px 12px; border-radius: 20px;
            font-size: 12px; font-weight: 700; text-transform: uppercase;
            letter-spacing: 0.06em; margin-bottom: 16px; }}
  .card {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px;
           padding: 16px 20px; margin: 12px 0; }}
  .card h3 {{ margin: 0 0 6px; font-size: 15px; color: #0f172a; }}
  .card p {{ margin: 0; font-size: 13px; color: #475569; line-height: 1.5; }}
  .btn {{ display: inline-block; background: #3b82f6; color: white !important;
          text-decoration: none; padding: 12px 24px; border-radius: 8px;
          font-weight: 600; font-size: 14px; margin-top: 20px; }}
  .footer {{ background: #f1f5f9; padding: 20px 32px;
             font-size: 12px; color: #94a3b8; text-align: center; }}
  .divider {{ border: none; border-top: 1px solid #e2e8f0; margin: 20px 0; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="header">
    <h1>🧠 NeuroChain</h1>
    <p>Reputation Risk Intelligence</p>
  </div>
  <div class="body">{content}</div>
  <div class="footer">
    You're receiving this because you enabled alerts on NeuroChain.<br>
    Manage preferences in your account settings.
  </div>
</div>
</body>
</html>"""


def _escalation_html(user_name: str, company: str,
                     incident_title: str, risk_level: str,
                     core_claim: str, score: float) -> str:
    color = _RISK_COLOR.get(risk_level, "#6b7280")
    content = f"""
<p>Hi {user_name or 'there'},</p>
<p>A reputation threat for <strong>{company}</strong> has escalated and requires your attention.</p>

<span class="badge" style="background:{color}22; color:{color}; border: 1px solid {color}">
  {risk_level.upper()} RISK — {score}/100
</span>

<div class="card">
  <h3>{incident_title}</h3>
  <p>{core_claim}</p>
</div>

<p style="font-size:13px; color:#475569;">
  Log in to NeuroChain to view the full incident timeline, AI summary,
  and suggested response draft.
</p>

<hr class="divider">
<p style="font-size:12px; color:#94a3b8;">
  NeuroChain detected this threat automatically.
  A human must approve any response before it is published.
</p>
"""
    return _base(content)


def _digest_html(user_name: str, company: str,
                 open_count: int, critical_count: int,
                 signals_24h: int, top_incidents: list) -> str:
    incident_rows = ""
    for inc in top_incidents:
        color = _RISK_COLOR.get(inc["risk_level"], "#6b7280")
        incident_rows += f"""
<div class="card">
  <h3>{inc['title']}</h3>
  <p>
    <span style="color:{color}; font-weight:700;">{inc['risk_level'].upper()}</span>
    &nbsp;·&nbsp; Score: {inc['risk_score']}/100
    &nbsp;·&nbsp; {inc['signal_count']} signals
  </p>
</div>"""

    no_incidents = "<p style='color:#64748b; font-size:13px;'>No active incidents. All clear ✅</p>"

    content = f"""
<p>Hi {user_name or 'there'}, here's your daily NeuroChain summary for <strong>{company}</strong>.</p>

<div style="display:flex; gap:16px; margin: 20px 0;">
  <div class="card" style="flex:1; text-align:center;">
    <div style="font-size:28px; font-weight:800; color:#ef4444;">{open_count}</div>
    <div style="font-size:12px; color:#64748b; margin-top:4px;">Open Incidents</div>
  </div>
  <div class="card" style="flex:1; text-align:center;">
    <div style="font-size:28px; font-weight:800; color:#7c3aed;">{critical_count}</div>
    <div style="font-size:12px; color:#64748b; margin-top:4px;">Critical</div>
  </div>
  <div class="card" style="flex:1; text-align:center;">
    <div style="font-size:28px; font-weight:800; color:#3b82f6;">{signals_24h}</div>
    <div style="font-size:12px; color:#64748b; margin-top:4px;">Signals (24h)</div>
  </div>
</div>

<p style="font-weight:600; margin-bottom:8px;">Top Active Incidents</p>
{incident_rows if top_incidents else no_incidents}
"""
    return _base(content)


def _welcome_html(user_name: str, company: str, trial_days: int) -> str:
    content = f"""
<p>Hi {user_name or 'there'},</p>
<p>Welcome to <strong>NeuroChain</strong>. Your free trial is active.</p>

<div class="card">
  <h3>You're monitoring: {company}</h3>
  <p>NeuroChain will automatically collect signals from news, Google, and YouTube —
     then score, group, and surface threats before they escalate.</p>
</div>

<p><strong>Your trial includes:</strong></p>
<ul style="color:#475569; font-size:14px; line-height:1.8;">
  <li>Real-time incident detection for <strong>{company}</strong></li>
  <li>AI-powered risk scoring (0–100)</li>
  <li>AI response drafts for high/critical incidents</li>
  <li>Email alerts when risk escalates</li>
  <li>Daily digest summary</li>
</ul>

<p style="background:#fef3c7; border:1px solid #f59e0b; border-radius:8px;
   padding: 12px 16px; font-size:13px; color:#92400e;">
  ⏱ Your free trial runs for <strong>{trial_days} days</strong>.
  No credit card required.
</p>
"""
    return _base(content)


# ─────────────────────────────────────────────────────────────
#  Public API
# ─────────────────────────────────────────────────────────────

def send_welcome(user: dict):
    from config import TRIAL_DAYS
    html = _welcome_html(user["full_name"], user["company_name"], TRIAL_DAYS)
    _send(user["email"], f"Welcome to NeuroChain — monitoring {user['company_name']}", html)


def send_escalation_alert(user: dict, incident) -> bool:
    """Send high/critical escalation alert to a founder."""
    if not user.get("email_alerts"):
        return False
    html = _escalation_html(
        user["full_name"], user["company_name"],
        incident.title, incident.risk_level,
        incident.core_claim or "", incident.risk_score,
    )
    return _send(
        user["email"],
        f"⚠️ [{incident.risk_level.upper()}] Reputation alert: {incident.title}",
        html,
    )


def send_daily_digest(user: dict):
    """Send daily summary digest to a founder."""
    if not user.get("daily_digest"):
        return
    db = SessionLocal()
    try:
        since = datetime.utcnow() - timedelta(hours=24)
        from database import Signal
        open_inc = (db.query(Incident)
                    .filter(Incident.user_id == user["id"],
                            Incident.status.in_(["open","monitoring"]))
                    .all())
        critical = sum(1 for i in open_inc if i.risk_level == "critical")
        signals_24h = (db.query(Signal)
                       .filter(Signal.user_id == user["id"],
                               Signal.collected_at >= since)
                       .count())
        top = sorted(open_inc, key=lambda i: i.risk_score, reverse=True)[:3]
        top_dicts = [{"title": i.title, "risk_level": i.risk_level,
                      "risk_score": i.risk_score, "signal_count": i.signal_count}
                     for i in top]
        html = _digest_html(user["full_name"], user["company_name"],
                            len(open_inc), critical, signals_24h, top_dicts)
        _send(user["email"],
              f"📊 NeuroChain daily digest — {user['company_name']} "
              f"({len(open_inc)} open incidents)", html)
    finally:
        db.close()


def run_daily_digests():
    """Called by scheduler at 8am UTC. Sends digest to all opted-in users."""
    db = SessionLocal()
    try:
        users = db.query(User).filter(
            User.is_active == True,
            User.daily_digest == True,
        ).all()
        from auth import _to_dict
        for u in users:
            try:
                send_daily_digest(_to_dict(u))
            except Exception as e:
                print(f"[digest] error for {u.email}: {e}")
    finally:
        db.close()
