from __future__ import annotations
from datetime import datetime
from sqlalchemy.orm import Session
from database import Signal, Incident, TimelineEvent
from core.risk_engine import detect_claim_type, score_incident, spread_velocity
from core.ai_engine import extract_claim, summarise_incident, draft_response


def process_signal(signal: Signal, db: Session) -> Incident | None:
    """Full agentic pipeline for one signal. Returns Incident or None."""
    try:
        claim = extract_claim(signal.raw_text, signal.brand)
    except Exception:
        claim = {"core_claim": signal.raw_text[:150], "claim_type": "neutral",
                 "is_reputation_threat": False, "confidence": 0.0}

    if not claim.get("is_reputation_threat"):
        signal.processed = True
        db.commit()
        return None

    claim_type = claim.get("claim_type", "neutral")
    core_claim = claim.get("core_claim", "")

    # Find open incident for this user+brand+claim_type or create new
    incident = (
        db.query(Incident)
        .filter(
            Incident.user_id == signal.user_id,
            Incident.brand == signal.brand,
            Incident.status.in_(["open", "monitoring"]),
            Incident.claim_type == claim_type,
        )
        .order_by(Incident.detected_at.desc())
        .first()
    )

    if incident:
        signal.incident_id = incident.id
        times = [s.collected_at for s in incident.signals] + [datetime.utcnow()]
        vel = spread_velocity(times)
        new_score, new_level, _ = score_incident(signal.source, claim_type, vel, len(times))
        old_level = incident.risk_level
        incident.risk_score = new_score
        incident.risk_level = new_level
        incident.spread_velocity = vel
        incident.signal_count = len(times)
        _log(db, incident.id, "signal_detected",
             f"New signal from {signal.source}: {core_claim[:120]}")
        if old_level != new_level:
            _log(db, incident.id, "risk_escalated",
                 f"Risk changed {old_level} → {new_level}")
    else:
        score, level, _ = score_incident(signal.source, claim_type, 1.0, 1)
        incident = Incident(
            user_id=signal.user_id,
            brand=signal.brand,
            title=f"{signal.brand} — {claim_type.replace('_',' ').title()}",
            core_claim=core_claim,
            claim_type=claim_type,
            risk_score=score,
            risk_level=level,
            spread_velocity=1.0,
            signal_count=1,
        )
        db.add(incident)
        db.flush()
        signal.incident_id = incident.id
        _log(db, incident.id, "incident_created",
             f"Auto-created from {signal.source}. Claim: {core_claim[:120]}")

    # AI enrich for high/critical, first time only
    if incident.risk_level in ("high", "critical") and not incident.ai_summary:
        texts = "\n---\n".join(s.raw_text[:400] for s in incident.signals[-5:])
        try:
            incident.ai_summary = summarise_incident(incident.title, texts, signal.brand)
            incident.ai_response_draft = draft_response(
                incident.title, incident.core_claim, signal.brand, incident.risk_level)
            _log(db, incident.id, "ai_enriched", "AI summary and response draft generated.")
        except Exception:
            pass

    signal.processed = True
    db.commit()
    return incident


def _log(db: Session, incident_id: int, event_type: str,
         description: str, actor: str = "system"):
    db.add(TimelineEvent(incident_id=incident_id, event_type=event_type,
                         description=description, actor=actor))
