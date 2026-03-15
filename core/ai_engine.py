"""All OpenAI calls. Supports org_id + project_id for newer API keys."""
from __future__ import annotations
import json, os
import openai
from tenacity import retry, wait_exponential, stop_after_attempt
from config import OPENAI_API_KEY, OPENAI_MODEL

# Build client — picks up org + project IDs if set in .env
_client_kwargs = {"api_key": OPENAI_API_KEY}
if os.getenv("OPENAI_ORG_ID", "").strip():
    _client_kwargs["organization"] = os.getenv("OPENAI_ORG_ID").strip()
if os.getenv("OPENAI_PROJECT_ID", "").strip():
    _client_kwargs["project"] = os.getenv("OPENAI_PROJECT_ID").strip()

_client = openai.OpenAI(**_client_kwargs)

_TONE = {
    "low":      "calm and informational",
    "medium":   "measured and empathetic",
    "high":     "clear, firm, reassuring",
    "critical": "urgent, transparent, action-oriented",
}

def _call(messages: list, max_tokens: int = 512) -> str:
    r = _client.chat.completions.create(
        model=OPENAI_MODEL, messages=messages,
        max_tokens=max_tokens, temperature=0.3,
    )
    return r.choices[0].message.content.strip()

@retry(wait=wait_exponential(min=2, max=30), stop=stop_after_attempt(3))
def extract_claim(text: str, brand: str) -> dict:
    raw = _call([{"role": "user", "content":
        f"Analyse this text about {brand} for reputation risk.\n\nTEXT:\n{text[:2000]}\n\n"
        f"Return ONLY valid JSON, no markdown:\n"
        f'{{"core_claim":"<1 sentence>","claim_type":"<legal_accusation|financial_claim|'
        f'safety_concern|misinformation|negative_opinion|neutral>",'
        f'"is_reputation_threat":<true|false>,"confidence":<0.0-1.0>}}'
    }], max_tokens=200)
    try:
        return json.loads(raw)
    except Exception:
        return {"core_claim": text[:150], "claim_type": "neutral",
                "is_reputation_threat": False, "confidence": 0.0}

@retry(wait=wait_exponential(min=2, max=30), stop=stop_after_attempt(3))
def summarise_incident(title: str, signals_text: str, brand: str) -> str:
    return _call([{"role": "user", "content":
        f"You are a senior PR analyst at {brand}.\nINCIDENT: {title}\nSIGNALS:\n{signals_text[:3000]}\n"
        f"Write exactly 3 sentences: 1) what is claimed 2) how serious 3) who is amplifying it."
    }], max_tokens=250)

@retry(wait=wait_exponential(min=2, max=30), stop=stop_after_attempt(3))
def draft_response(title: str, core_claim: str, brand: str, risk_level: str) -> str:
    return _call([{"role": "user", "content":
        f"You are PR director of {brand}. Draft a public statement.\n"
        f"INCIDENT: {title}\nCLAIM: {core_claim}\nRISK: {risk_level} — tone: {_TONE.get(risk_level,'measured')}\n"
        f"Write 2-3 short paragraphs. Be human not corporate. End with one concrete next step."
    }], max_tokens=350)