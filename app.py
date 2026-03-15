"""
NeuroChain v3
Public signup → founder onboarding → per-brand dashboard
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta

import auth
import scheduler
from database import SessionLocal, init_db, Signal, Incident, User
from core.pipeline import process_signal
from config import TRIAL_DAYS

# ─────────────────────────────────────────────────────────────
#  PAGE CONFIG
# ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="NeuroChain — Reputation Intelligence",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

html, body, [class*="css"] {
    font-family: 'Syne', sans-serif !important;
    background: #080c14 !important;
    color: #e2e8f0 !important;
}
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding: 1.5rem 2rem !important; max-width: 1400px; }

[data-testid="stSidebar"] {
    background: #0f1623 !important;
    border-right: 1px solid #1e2d45 !important;
}
[data-testid="stSidebar"] * { color: #e2e8f0 !important; }

/* Metric cards */
[data-testid="metric-container"] {
    background: #0f1623; border: 1px solid #1e2d45;
    border-radius: 12px; padding: 1.2rem !important;
}
[data-testid="metric-container"] label {
    color: #64748b !important; font-size: 0.72rem !important;
    text-transform: uppercase; letter-spacing: 0.06em;
}
[data-testid="metric-container"] [data-testid="stMetricValue"] {
    font-size: 2.2rem !important; font-weight: 800 !important;
}

/* Buttons */
.stButton > button {
    background: #3b82f6 !important; color: white !important;
    border: none !important; border-radius: 8px !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 600 !important; transition: opacity 0.15s;
}
.stButton > button:hover { opacity: 0.85 !important; }

/* Secondary button */
.stButton > button[kind="secondary"] {
    background: #1e2d45 !important;
}

/* Inputs */
.stTextInput > div > div > input,
.stTextArea > div > div > textarea {
    background: #0f1623 !important; border: 1px solid #1e2d45 !important;
    color: #e2e8f0 !important; border-radius: 8px !important;
}
.stSelectbox > div > div {
    background: #0f1623 !important; border: 1px solid #1e2d45 !important;
    color: #e2e8f0 !important;
}

/* Expander */
.streamlit-expanderHeader {
    background: #0f1623 !important; border: 1px solid #1e2d45 !important;
    border-radius: 8px !important; font-weight: 600 !important;
}
.streamlit-expanderContent {
    border: 1px solid #1e2d45 !important; border-top: none !important;
    background: #080c14 !important;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] { background: transparent; gap: 8px; }
.stTabs [data-baseweb="tab"] {
    background: #0f1623; border: 1px solid #1e2d45;
    border-radius: 8px; color: #94a3b8;
    font-family: 'Syne', sans-serif; font-weight: 600;
}
.stTabs [aria-selected="true"] {
    background: #3b82f6 !important; color: white !important; border-color: #3b82f6 !important;
}
.stTabs [data-baseweb="tab-panel"] { background: transparent; padding-top: 1.5rem; }

hr { border-color: #1e2d45 !important; margin: 1.5rem 0 !important; }

/* Risk badges */
.badge { display:inline-block; padding:3px 12px; border-radius:20px;
         font-size:0.7rem; font-weight:700; text-transform:uppercase; letter-spacing:0.08em; }
.low      { background:#064e3b22; color:#10b981; border:1px solid #10b981; }
.medium   { background:#451a0322; color:#f59e0b; border:1px solid #f59e0b; }
.high     { background:#450a0a22; color:#ef4444; border:1px solid #ef4444; }
.critical { background:#2e106522; color:#a78bfa; border:1px solid #a78bfa; }

/* Trial banner */
.trial-banner {
    background: linear-gradient(135deg, #1e3a5f 0%, #1e1b4b 100%);
    border: 1px solid #3b82f6; border-radius: 10px;
    padding: 14px 20px; margin-bottom: 20px;
    display: flex; justify-content: space-between; align-items: center;
}

/* Timeline */
.tl { border-left: 2px solid #1e2d45; padding-left: 16px; margin-left: 8px; }
.tl-item { padding: 8px 0; }
.tl-time { font-family:'JetBrains Mono',monospace; font-size:0.7rem; color:#475569; }
.tl-type { font-size:0.68rem; font-weight:700; text-transform:uppercase; color:#3b82f6; }
.tl-text { font-size:0.84rem; color:#cbd5e1; margin-top:2px; }

/* Auth pages */
.auth-card {
    background: #0f1623; border: 1px solid #1e2d45;
    border-radius: 16px; padding: 2.5rem;
    max-width: 440px; margin: 2rem auto;
}
.auth-logo { text-align:center; margin-bottom: 2rem; }
.auth-logo h1 { font-size:2rem; font-weight:800; margin:0; }
.auth-logo p { color:#64748b; font-size:0.82rem; margin:4px 0 0;
               font-family:'JetBrains Mono',monospace; }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
#  INIT
# ─────────────────────────────────────────────────────────────
init_db()
auth.ensure_admin()
if not st.session_state.get("_sched"):
    scheduler.start()
    st.session_state["_sched"] = True

RISK_COLORS = {"low":"#10b981","medium":"#f59e0b","high":"#ef4444","critical":"#a78bfa"}
STATUS_DOT  = {"open":"🔴","monitoring":"🟡","responded":"🟢","closed":"⚫"}

def badge(level: str) -> str:
    return f'<span class="badge {level}">{level}</span>'


# ─────────────────────────────────────────────────────────────
#  PUBLIC — LANDING / SIGN UP / LOGIN
# ─────────────────────────────────────────────────────────────

def page_landing():
    """What founders see when they land from your LinkedIn DM."""
    # Hero
    st.markdown("""
    <div style="text-align:center; padding: 3rem 1rem 2rem;">
        <div style="font-size:3rem; margin-bottom:1rem;">🧠</div>
        <h1 style="font-size:2.8rem; font-weight:800; margin:0; letter-spacing:-0.03em;">
            NeuroChain
        </h1>
        <p style="color:#64748b; font-size:1.1rem; margin:0.5rem 0 0;
                  font-family:'JetBrains Mono',monospace;">
            reputation risk intelligence
        </p>
        <p style="color:#94a3b8; font-size:1rem; margin:1.5rem auto 0; max-width:520px; line-height:1.7;">
            Most ORM tools tell you <em>what</em> people are saying.<br>
            NeuroChain tells you <strong style="color:#e2e8f0;">what to do about it</strong> —
            before the narrative escapes.
        </p>
    </div>
    """, unsafe_allow_html=True)

    # Value props
    c1, c2, c3 = st.columns(3)
    for col, icon, title, desc in [
        (c1, "⚡", "Real-time detection",
         "Monitors news, Google & YouTube for your brand 24/7"),
        (c2, "📊", "Risk scored 0–100",
         "Every incident gets a transparent, explainable risk score"),
        (c3, "✍️", "AI response drafts",
         "Get a PR response suggestion the moment a threat is detected"),
    ]:
        col.markdown(f"""
        <div style="background:#0f1623; border:1px solid #1e2d45; border-radius:12px;
                    padding:1.5rem; text-align:center; height:100%;">
            <div style="font-size:1.8rem;">{icon}</div>
            <div style="font-weight:700; margin:0.5rem 0 0.3rem;">{title}</div>
            <div style="color:#64748b; font-size:0.85rem; line-height:1.5;">{desc}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # CTA
    col_l, col_c, col_r = st.columns([1, 1.2, 1])
    with col_c:
        st.markdown(f"""
        <div style="text-align:center; background:linear-gradient(135deg,#1e3a5f,#1e1b4b);
             border:1px solid #3b82f6; border-radius:12px; padding:1.5rem 2rem;">
            <div style="font-size:1.1rem; font-weight:700; margin-bottom:0.3rem;">
                Start your free {TRIAL_DAYS}-day trial
            </div>
            <div style="color:#94a3b8; font-size:0.82rem; margin-bottom:1rem;">
                No credit card required.
            </div>
        </div>
        """, unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🚀 Start Free Trial", use_container_width=True, type="primary"):
            st.session_state["auth_mode"] = "signup"
            st.rerun()
        if st.button("Sign In →", use_container_width=True):
            st.session_state["auth_mode"] = "login"
            st.rerun()

    # Social proof
    st.markdown("""
    <div style="text-align:center; margin-top:3rem; color:#475569; font-size:0.8rem;">
        Trusted by founders monitoring their brand reputation
    </div>
    """, unsafe_allow_html=True)


def page_signup():
    col1, col2, col3 = st.columns([1, 1.4, 1])
    with col2:
        st.markdown("""
        <div class="auth-card">
        <div class="auth-logo">
            <h1>🧠 NeuroChain</h1>
            <p>Start your 7-day free trial</p>
        </div>
        </div>
        """, unsafe_allow_html=True)

        with st.form("signup_form"):
            full_name    = st.text_input("Your Name",     placeholder="Tanmay Surte")
            company_name = st.text_input("Company Name",
                                         placeholder="What brand should we monitor? e.g. Nike",
                                         help="This is the brand NeuroChain will monitor for you.")
            email        = st.text_input("Work Email",    placeholder="you@company.com")
            password     = st.text_input("Password",      type="password",
                                         placeholder="Min. 8 characters")
            st.markdown("""
            <div style="background:#0f1623; border:1px solid #1e2d45; border-radius:8px;
                        padding:10px 14px; font-size:0.78rem; color:#64748b; margin:8px 0;">
                ✉️ We'll send you email alerts when reputation risks are detected.
                You can turn these off anytime in Settings.
            </div>
            """, unsafe_allow_html=True)
            submitted = st.form_submit_button("Create Account & Start Trial →",
                                              type="primary", use_container_width=True)

        if submitted:
            ok, msg = auth.signup(email, password, full_name, company_name)
            if ok:
                # Auto-login
                user = auth.login(email, password)
                st.session_state["user"] = user
                st.session_state["auth"] = True
                st.session_state["auth_mode"] = None
                # Send welcome email
                try:
                    from notifications import send_welcome
                    send_welcome(user)
                except Exception:
                    pass
                # Trigger first collection immediately
                scheduler.trigger_now()
                st.success(f"Welcome to NeuroChain, {full_name}! "
                           f"We're collecting signals for {company_name} now.")
                st.balloons()
                st.rerun()
            else:
                st.error(msg)

        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Already have an account? Sign in", use_container_width=True):
            st.session_state["auth_mode"] = "login"
            st.rerun()


def page_login():
    col1, col2, col3 = st.columns([1, 1.4, 1])
    with col2:
        st.markdown("""
        <div class="auth-logo" style="text-align:center; padding:2rem 0 1.5rem;">
            <div style="font-size:2.5rem;">🧠</div>
            <h2 style="font-weight:800; margin:0;">Sign In</h2>
            <p style="color:#64748b; font-size:0.82rem; margin:4px 0 0;
                      font-family:'JetBrains Mono',monospace;">NeuroChain</p>
        </div>
        """, unsafe_allow_html=True)

        with st.form("login_form"):
            email    = st.text_input("Email",    placeholder="you@company.com")
            password = st.text_input("Password", type="password", placeholder="••••••••")
            submitted = st.form_submit_button("Sign In →", type="primary",
                                              use_container_width=True)

        if submitted:
            user = auth.login(email, password)
            if user:
                st.session_state["user"] = user
                st.session_state["auth"] = True
                st.session_state["auth_mode"] = None
                st.rerun()
            else:
                st.error("Invalid email or password.")

        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("No account? Start free trial", use_container_width=True):
            st.session_state["auth_mode"] = "signup"
            st.rerun()


# ─────────────────────────────────────────────────────────────
#  TRIAL EXPIRED WALL
# ─────────────────────────────────────────────────────────────

def page_trial_expired(user: dict):
    st.markdown("<br><br>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown(f"""
        <div style="text-align:center; background:#0f1623; border:1px solid #ef4444;
                    border-radius:16px; padding:2.5rem;">
            <div style="font-size:2.5rem;">⏱</div>
            <h2 style="font-weight:800; color:#ef4444; margin:0.5rem 0;">Trial Ended</h2>
            <p style="color:#94a3b8; margin:0.5rem 0 1.5rem;">
                Your {TRIAL_DAYS}-day free trial for <strong>{user['company_name']}</strong> has ended.
            </p>
            <p style="color:#64748b; font-size:0.85rem;">
                Contact us to continue monitoring your brand.
            </p>
        </div>
        """, unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Contact Us to Upgrade", use_container_width=True, type="primary"):
            st.markdown("[mailto:hello@neurochain.ai](mailto:hello@neurochain.ai)")
        if st.button("Sign Out", use_container_width=True):
            st.session_state.clear()
            st.rerun()


# ─────────────────────────────────────────────────────────────
#  DASHBOARD
# ─────────────────────────────────────────────────────────────

def page_dashboard(db, user: dict):
    days_left = auth.trial_days_left(user)

    # Trial banner
    st.markdown(f"""
    <div class="trial-banner">
        <div>
            <strong style="color:#93c5fd;">⏱ Free Trial</strong>
            <span style="color:#64748b; font-size:0.82rem; margin-left:8px;">
                {days_left} day{'s' if days_left != 1 else ''} remaining
            </span>
        </div>
        <div style="color:#64748b; font-size:0.8rem;">
            Monitoring: <strong style="color:#e2e8f0;">{user['company_name']}</strong>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f"""
    <div style="margin-bottom:1.5rem;">
        <div style="font-size:1.5rem; font-weight:800; letter-spacing:-0.02em;">
            Dashboard
        </div>
        <div style="font-size:0.78rem; color:#475569; font-family:'JetBrains Mono',monospace;">
            {datetime.utcnow().strftime('%d %b %Y %H:%M UTC')}
        </div>
    </div>
    """, unsafe_allow_html=True)

    uid = user["id"]
    since_24h = datetime.utcnow() - timedelta(hours=24)

    open_inc    = db.query(Incident).filter(Incident.user_id == uid,
                            Incident.status.in_(["open","monitoring"])).count()
    critical    = db.query(Incident).filter(Incident.user_id == uid,
                            Incident.risk_level == "critical",
                            Incident.status != "closed").count()
    signals_24h = db.query(Signal).filter(Signal.user_id == uid,
                            Signal.collected_at >= since_24h).count()
    total_inc   = db.query(Incident).filter(Incident.user_id == uid).count()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Open Incidents",  open_inc)
    c2.metric("Critical",        critical)
    c3.metric("Signals (24h)",   signals_24h)
    c4.metric("Total Incidents", total_inc)
    st.markdown("<br>", unsafe_allow_html=True)

    left, right = st.columns([2.2, 1])

    with left:
        st.markdown("#### 🚨 Active Incidents")
        incidents = (db.query(Incident)
                     .filter(Incident.user_id == uid,
                             Incident.status.in_(["open","monitoring"]))
                     .order_by(Incident.risk_score.desc())
                     .limit(6).all())

        if not incidents:
            st.success("✅ No active incidents for **" + user['company_name'] + "** — all clear.")
            st.caption("NeuroChain is monitoring in the background. "
                       "You'll be notified the moment a threat is detected.")
        else:
            for inc in incidents:
                with st.container(border=True):
                    a, b, c = st.columns([3.5, 1, 1])
                    a.markdown(f"**{inc.title}**")
                    b.markdown(badge(inc.risk_level), unsafe_allow_html=True)
                    c.markdown(f"{STATUS_DOT.get(inc.status,'')} `{inc.status}`")
                    st.caption(
                        f"Score: **{inc.risk_score}/100** · "
                        f"Signals: **{inc.signal_count}** · "
                        f"Velocity: **{inc.spread_velocity:.1f}/hr** · "
                        f"Detected: {inc.detected_at.strftime('%d %b %H:%M')}"
                    )
                    if inc.core_claim:
                        st.caption(f"_{inc.core_claim[:180]}_")

    with right:
        st.markdown("#### Risk Distribution")
        all_active = (db.query(Incident)
                      .filter(Incident.user_id == uid, Incident.status != "closed")
                      .all())
        if all_active:
            lvls = [i.risk_level or "unknown" for i in all_active]
            counts = {l: lvls.count(l) for l in ("critical","high","medium","low") if lvls.count(l)}
            fig = go.Figure(go.Pie(
                labels=list(counts.keys()), values=list(counts.values()),
                hole=0.55,
                marker_colors=[RISK_COLORS.get(l,"#888") for l in counts.keys()],
                textinfo="label+value",
                textfont=dict(family="Syne", size=12),
            ))
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                              font_color="#e2e8f0", showlegend=False,
                              margin=dict(t=10,b=10,l=10,r=10), height=200)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.caption("No incidents yet.")

    # Signal volume
    st.markdown("#### Signal Volume — Last 7 Days")
    sigs = (db.query(Signal)
            .filter(Signal.user_id == uid,
                    Signal.collected_at >= datetime.utcnow() - timedelta(days=7))
            .all())
    if sigs:
        df = pd.DataFrame([{"date": s.collected_at.date(), "source": s.source} for s in sigs])
        daily = df.groupby(["date","source"]).size().reset_index(name="count")
        fig2 = px.area(daily, x="date", y="count", color="source",
                       color_discrete_map={"newsapi":"#3b82f6","google":"#10b981",
                                           "youtube":"#ef4444","manual":"#f59e0b"})
        fig2.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                           font_color="#e2e8f0", margin=dict(t=10,b=0),
                           height=200, xaxis_title="", yaxis_title="signals", legend_title="")
        st.plotly_chart(fig2, use_container_width=True)
    else:
        st.caption("Pipeline running… signals will appear here shortly.")


# ─────────────────────────────────────────────────────────────
#  INCIDENTS
# ─────────────────────────────────────────────────────────────

def page_incidents(db, user: dict):
    st.markdown("#### 🗂 All Incidents")
    uid = user["id"]

    f1, f2, f3 = st.columns(3)
    status_f = f1.selectbox("Status",     ["All","open","monitoring","responded","closed"])
    risk_f   = f2.selectbox("Risk Level", ["All","critical","high","medium","low"])
    sort_f   = f3.selectbox("Sort By",    ["Newest","Risk Score","Signal Count"])

    q = db.query(Incident).filter(Incident.user_id == uid)
    if status_f != "All": q = q.filter(Incident.status == status_f)
    if risk_f   != "All": q = q.filter(Incident.risk_level == risk_f)
    sort_map = {"Newest": Incident.detected_at.desc(),
                "Risk Score": Incident.risk_score.desc(),
                "Signal Count": Incident.signal_count.desc()}
    incidents = q.order_by(sort_map[sort_f]).all()

    st.caption(f"{len(incidents)} incidents for **{user['company_name']}**")
    st.markdown("<br>", unsafe_allow_html=True)

    if not incidents:
        st.info("No incidents match your filters.")
        return

    for inc in incidents:
        label = (f"{STATUS_DOT.get(inc.status,'')}  **{inc.title}**  —  "
                 f"Score: `{inc.risk_score}/100`  |  "
                 f"{inc.detected_at.strftime('%d %b %Y %H:%M')}")
        with st.expander(label):
            col_info, col_act = st.columns([3, 1])

            with col_info:
                st.markdown(badge(inc.risk_level), unsafe_allow_html=True)
                st.markdown(f"**Claim Type:** `{inc.claim_type}`")
                if inc.core_claim:
                    st.markdown(f"**Core Claim:** {inc.core_claim}")
                if inc.ai_summary:
                    st.markdown("---")
                    st.markdown("**📋 AI Summary**")
                    st.info(inc.ai_summary)
                if inc.ai_response_draft:
                    st.markdown("**📝 Response Draft**")
                    st.caption("⚠️ Human approval required before publishing.")
                    edited = st.text_area("", inc.ai_response_draft, height=140,
                                         key=f"draft_{inc.id}")
                    if edited != inc.ai_response_draft:
                        if st.button("Save Edit", key=f"se_{inc.id}"):
                            inc.ai_response_draft = edited
                            db.commit()
                            st.success("Saved.")

                from core.risk_engine import score_incident, explain
                _, _, bd = score_incident("newsapi", inc.claim_type,
                                          inc.spread_velocity, inc.signal_count)
                st.markdown("---")
                st.markdown("**🔍 Risk Score Breakdown**")
                st.markdown(explain(bd, "newsapi", inc.claim_type))

            with col_act:
                st.markdown("**Update Status**")
                opts = ["open","monitoring","responded","closed"]
                ns = st.selectbox("Status", opts, index=opts.index(inc.status),
                                  key=f"st_{inc.id}", label_visibility="collapsed")
                if st.button("Save", key=f"sv_{inc.id}", type="primary"):
                    old = inc.status
                    inc.status = ns
                    if ns == "responded": inc.responded_at = datetime.utcnow()
                    if ns == "closed":    inc.closed_at    = datetime.utcnow()
                    from core.pipeline import _log
                    _log(db, inc.id, "status_changed",
                         f"{old} → {ns}",
                         actor=user["full_name"] or user["email"])
                    db.commit()
                    st.success("Updated.")
                    st.rerun()
                st.markdown("---")
                st.caption(f"Signals: **{inc.signal_count}**")
                st.caption(f"Velocity: **{inc.spread_velocity:.1f}/hr**")

            # Timeline
            st.markdown("---")
            st.markdown("**⏱ Timeline**")
            if inc.events:
                st.markdown('<div class="tl">', unsafe_allow_html=True)
                for ev in inc.events:
                    st.markdown(
                        f'<div class="tl-item">'
                        f'<div class="tl-time">{ev.occurred_at.strftime("%d %b %H:%M")}</div>'
                        f'<div class="tl-type">{ev.event_type}</div>'
                        f'<div class="tl-text">{ev.description}</div>'
                        f'</div>',
                        unsafe_allow_html=True
                    )
                st.markdown('</div>', unsafe_allow_html=True)
            else:
                st.caption("No events yet.")


# ─────────────────────────────────────────────────────────────
#  MANUAL INPUT
# ─────────────────────────────────────────────────────────────

def page_manual(db, user: dict):
    st.markdown("#### ✏️ Manual Signal Input")
    st.caption(f"Add a mention for **{user['company_name']}** that the collectors missed.")
    st.markdown("<br>", unsafe_allow_html=True)

    col1, col2 = st.columns([2, 1])
    with col1:
        with st.form("manual_form", clear_on_submit=True):
            source   = st.text_input("Source", value="manual",
                                     help="e.g. Twitter, Reddit, Internal Report")
            url      = st.text_input("URL (optional)")
            raw_text = st.text_area("Content", height=220,
                                    placeholder="Paste the article, tweet, or mention…")
            submitted = st.form_submit_button("Analyse →", type="primary",
                                              use_container_width=True)
    with col2:
        st.markdown("##### Pipeline steps")
        st.markdown("""
        1. AI extracts core claim
        2. Claim type classified
        3. Risk score calculated
        4. Incident created/updated
        5. Timeline event logged
        6. Email sent if high/critical
        """)

    if submitted and raw_text.strip():
        sig = Signal(user_id=user["id"], brand=user["company_name"],
                     source=source, source_url=url,
                     raw_text=raw_text, published_at=datetime.utcnow())
        db.add(sig)
        db.flush()
        with st.spinner("Running pipeline…"):
            inc = process_signal(sig, db)
        if inc:
            st.markdown("---")
            st.markdown(f"### ⚠️ {inc.title}")
            st.markdown(badge(inc.risk_level), unsafe_allow_html=True)
            c1, c2, c3 = st.columns(3)
            c1.metric("Risk Score",    f"{inc.risk_score}/100")
            c2.metric("Claim Type",    inc.claim_type.replace("_"," ").title())
            c3.metric("Total Signals", inc.signal_count)
            if inc.ai_summary:
                st.info(inc.ai_summary)
            if user.get("email_alerts") and inc.risk_level in ("high", "critical"):
                st.success("📧 Email alert sent to " + user["email"])
        else:
            st.success("✅ No reputation threat detected.")
    elif submitted:
        st.warning("Please enter some content.")


# ─────────────────────────────────────────────────────────────
#  SETTINGS
# ─────────────────────────────────────────────────────────────

def page_settings(db, user: dict):
    st.markdown("#### ⚙️ Settings")
    tab1, tab2, tab3 = st.tabs(["Profile & Notifications", "Password", "Pipeline"])

    with tab1:
        st.markdown("##### Notification Preferences")
        st.markdown(f"Alerts are sent to **{user['email']}**")

        email_alerts = st.toggle(
            "🔔 Email alert when risk escalates to High/Critical",
            value=user.get("email_alerts", True),
            key="toggle_alerts",
        )
        daily_digest = st.toggle(
            "📊 Daily summary digest (sent at 8:00 AM UTC)",
            value=user.get("daily_digest", True),
            key="toggle_digest",
        )

        if st.button("Save Preferences", type="primary"):
            auth.update_notifications(user["id"], email_alerts, daily_digest)
            # Update session
            st.session_state["user"]["email_alerts"] = email_alerts
            st.session_state["user"]["daily_digest"] = daily_digest
            st.success("Preferences saved.")

        st.markdown("---")
        st.markdown("##### Account Info")
        st.markdown(f"**Name:** {user.get('full_name','—')}")
        st.markdown(f"**Email:** {user['email']}")
        st.markdown(f"**Company monitored:** {user['company_name']}")
        days_left = auth.trial_days_left(user)
        st.markdown(f"**Trial:** {days_left} day(s) remaining")

    with tab2:
        st.markdown("##### Change Password")
        with st.form("pw_form"):
            cur  = st.text_input("Current Password", type="password")
            new1 = st.text_input("New Password",     type="password")
            new2 = st.text_input("Confirm New",      type="password")
            if st.form_submit_button("Update Password"):
                if new1 != new2:
                    st.error("Passwords don't match.")
                else:
                    ok, msg = auth.change_password(user["id"], cur, new1)
                    st.success(msg) if ok else st.error(msg)

    with tab3:
        st.markdown("##### Manual Pipeline Run")
        st.caption("Trigger a collection run for your brand right now.")
        if st.button("🔄 Run Now", type="primary"):
            scheduler.trigger_now()
            st.info("Pipeline triggered. Check back in ~30 seconds.")

        st.markdown("---")
        st.markdown("##### Signal Stats")
        total_sigs = db.query(Signal).filter(Signal.user_id == user["id"]).count()
        pending    = db.query(Signal).filter(Signal.user_id == user["id"],
                                             Signal.processed == False).count()
        total_inc  = db.query(Incident).filter(Incident.user_id == user["id"]).count()
        c1, c2, c3 = st.columns(3)
        c1.metric("Total Signals",   total_sigs)
        c2.metric("Pending",         pending)
        c3.metric("Total Incidents", total_inc)


# ─────────────────────────────────────────────────────────────
#  SIDEBAR (authenticated users only)
# ─────────────────────────────────────────────────────────────

def sidebar(user: dict) -> str:
    days_left = auth.trial_days_left(user)
    with st.sidebar:
        st.markdown(f"""
        <div style="padding: 1rem 0 0.5rem;">
            <div style="font-size:1.3rem; font-weight:800;">🧠 NeuroChain</div>
            <div style="font-size:0.7rem; color:#475569; font-family:'JetBrains Mono',monospace;">
                reputation risk intelligence
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown(f"""
        <div style="background:#1e2d45; border-radius:8px; padding:10px 12px;
                    margin:0.5rem 0 1rem; font-size:0.82rem;">
            <div style="color:#94a3b8; font-size:0.7rem;">Monitoring</div>
            <div style="font-weight:700; color:#e2e8f0;">{user['company_name']}</div>
            <div style="color:{'#10b981' if days_left > 2 else '#ef4444'};
                        font-size:0.7rem; margin-top:4px;">
                ⏱ {days_left}d trial remaining
            </div>
        </div>
        """, unsafe_allow_html=True)

        page = st.radio("nav", ["Dashboard","Incidents","Manual Input","Settings"],
                        label_visibility="collapsed")

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown(f"""
        <div style="font-size:0.72rem; color:#475569;">
            {user.get('full_name','') or user['email']}
        </div>
        """, unsafe_allow_html=True)
        if st.button("Sign Out", use_container_width=True):
            st.session_state.clear()
            st.rerun()
    return page


# ─────────────────────────────────────────────────────────────
#  MAIN ROUTER
# ─────────────────────────────────────────────────────────────

def main():
    # Not logged in
    if not st.session_state.get("auth"):
        mode = st.session_state.get("auth_mode", "landing")
        if mode == "signup":
            page_signup()
        elif mode == "login":
            page_login()
        else:
            page_landing()
        return

    user = st.session_state["user"]

    # Refresh user from DB (keep session in sync)
    fresh = auth.get_user(user["id"])
    if fresh:
        st.session_state["user"] = fresh
        user = fresh

    # Trial expired wall (skip for admin)
    if user.get("role") != "admin" and not auth.is_trial_active(user):
        page_trial_expired(user)
        return

    page = sidebar(user)
    db   = SessionLocal()
    try:
        if page == "Dashboard":    page_dashboard(db, user)
        elif page == "Incidents":  page_incidents(db, user)
        elif page == "Manual Input": page_manual(db, user)
        elif page == "Settings":   page_settings(db, user)
    finally:
        db.close()


if __name__ == "__main__":
    main()