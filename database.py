from datetime import datetime
from sqlalchemy import (
    create_engine, Column, Integer, String, Float,
    DateTime, Text, ForeignKey, Boolean
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from config import DATABASE_URL

Base = declarative_base()
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

def init_db():
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ─────────────────────────────────────────────────────────────
#  USER  (one row per founder who signs up)
# ─────────────────────────────────────────────────────────────
class User(Base):
    __tablename__ = "users"

    id            = Column(Integer, primary_key=True)
    # auth
    email         = Column(String(128), unique=True, nullable=False, index=True)
    password_hash = Column(String(256), nullable=False)
    # profile
    full_name     = Column(String(128))
    company_name  = Column(String(128), nullable=False)   # brand they monitor
    role          = Column(String(16), default="founder") # founder | admin
    # trial
    trial_start   = Column(DateTime, default=datetime.utcnow)
    trial_active  = Column(Boolean, default=True)
    # notifications
    email_alerts  = Column(Boolean, default=True)   # high/critical escalation
    daily_digest  = Column(Boolean, default=True)   # 8am daily summary
    # meta
    is_active     = Column(Boolean, default=True)
    created_at    = Column(DateTime, default=datetime.utcnow)
    last_login    = Column(DateTime, nullable=True)

    signals   = relationship("Signal",   backref="owner", foreign_keys="Signal.user_id")
    incidents = relationship("Incident", backref="owner", foreign_keys="Incident.user_id")


# ─────────────────────────────────────────────────────────────
#  SIGNAL  (raw collected mention — scoped to one user/brand)
# ─────────────────────────────────────────────────────────────
class Signal(Base):
    __tablename__ = "signals"

    id           = Column(Integer, primary_key=True)
    user_id      = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    brand        = Column(String(128), index=True)
    source       = Column(String(32))      # newsapi | google | youtube | manual
    source_url   = Column(Text)
    raw_text     = Column(Text)
    published_at = Column(DateTime)
    collected_at = Column(DateTime, default=datetime.utcnow)
    processed    = Column(Boolean, default=False)
    incident_id  = Column(Integer, ForeignKey("incidents.id"), nullable=True)


# ─────────────────────────────────────────────────────────────
#  INCIDENT  (grouped threat — scoped to one user/brand)
# ─────────────────────────────────────────────────────────────
class Incident(Base):
    __tablename__ = "incidents"

    id                = Column(Integer, primary_key=True)
    user_id           = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    brand             = Column(String(128))
    title             = Column(String(256))
    core_claim        = Column(Text)
    claim_type        = Column(String(32))
    risk_score        = Column(Float, default=0.0)
    risk_level        = Column(String(16), default="low")
    status            = Column(String(16), default="open")
    spread_velocity   = Column(Float, default=0.0)
    signal_count      = Column(Integer, default=0)
    ai_summary        = Column(Text)
    ai_response_draft = Column(Text)
    alert_sent        = Column(Boolean, default=False)   # email sent flag
    detected_at       = Column(DateTime, default=datetime.utcnow)
    responded_at      = Column(DateTime, nullable=True)
    closed_at         = Column(DateTime, nullable=True)

    signals = relationship("Signal", backref="incident",
                           foreign_keys=[Signal.incident_id])
    events  = relationship("TimelineEvent", backref="incident",
                           order_by="TimelineEvent.occurred_at")


# ─────────────────────────────────────────────────────────────
#  TIMELINE EVENT
# ─────────────────────────────────────────────────────────────
class TimelineEvent(Base):
    __tablename__ = "timeline_events"

    id          = Column(Integer, primary_key=True)
    incident_id = Column(Integer, ForeignKey("incidents.id"), nullable=False)
    occurred_at = Column(DateTime, default=datetime.utcnow)
    event_type  = Column(String(64))
    description = Column(Text)
    actor       = Column(String(64), default="system")
