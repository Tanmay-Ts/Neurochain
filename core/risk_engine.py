from __future__ import annotations
from datetime import datetime, timedelta
from typing import List, Tuple, Dict
from config import SOURCE_WEIGHTS, SEVERITY_WEIGHTS, RISK_BANDS

_KEYWORDS: Dict[str, List[str]] = {
    "legal_accusation":  ["sued","lawsuit","litigation","fraud","criminal",
                          "indicted","charged","violation","penalty","fine","court","arrested"],
    "financial_claim":   ["bankruptcy","insolvency","layoffs","revenue drop",
                          "write-off","accounting fraud","debt","profit warning","stock crash"],
    "safety_concern":    ["injury","death","recall","dangerous","toxic",
                          "hazard","explosion","contamination","unsafe","fire"],
    "misinformation":    ["false","misleading","fake","hoax","debunked",
                          "fabricated","disinformation","untrue"],
    "negative_opinion":  ["disappointed","terrible","worst","outraged",
                          "boycott","unacceptable","disgusting","angry"],
}

def detect_claim_type(text: str) -> str:
    t = text.lower()
    for ct, kws in _KEYWORDS.items():
        if any(k in t for k in kws):
            return ct
    return "neutral"

def spread_velocity(timestamps: List[datetime]) -> float:
    cutoff = datetime.utcnow() - timedelta(hours=1)
    return float(sum(1 for t in timestamps if t >= cutoff))

def score_incident(source: str, claim_type: str,
                   velocity: float, signal_count: int) -> Tuple[float, str, Dict]:
    s_pts   = SOURCE_WEIGHTS.get(source, 2) * 4
    sev_pts = SEVERITY_WEIGHTS.get(claim_type, 1) * 4
    v_pts   = round(min(velocity * 2, 20), 1)
    vol_pts = round(min(signal_count * 0.5, 10), 1)
    raw     = s_pts + sev_pts + v_pts + vol_pts
    score   = round(min((raw / 110) * 100, 100), 1)
    level   = ("low" if score <= RISK_BANDS["low"]
               else "medium" if score <= RISK_BANDS["medium"]
               else "high" if score <= RISK_BANDS["high"]
               else "critical")
    return score, level, {
        "source_pts": s_pts, "severity_pts": sev_pts,
        "velocity_pts": v_pts, "volume_pts": vol_pts,
        "score": score, "level": level,
    }

def explain(bd: Dict, source: str, claim_type: str) -> str:
    return (
        f"**{bd['level'].upper()} — {bd['score']}/100**\n\n"
        f"- Source `{source}`: **{bd['source_pts']}** pts\n"
        f"- Claim `{claim_type}`: **{bd['severity_pts']}** pts\n"
        f"- Spread velocity: **{bd['velocity_pts']}** pts\n"
        f"- Signal volume: **{bd['volume_pts']}** pts\n"
    )
