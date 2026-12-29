"""Gemini Specialist: opinião consultiva estruturada, paper only.

Saída do modelo é dado não confiável: schema estrito, qualquer
falha/invalidez vira AGUARDAR. Nunca executa ordem, nunca escolhe
quantidade/stop/risco, nunca sobrepõe veto Sentinel/Risk.
"""
import time

DECISIONS = {"CONFIRMAR", "REJEITAR", "AGUARDAR"}
QUALITY = {"OK", "INSUFFICIENT", "INVALID"}
FIELDS = {"decision", "confidence", "rationale", "supporting_factors",
          "risks", "invalidation_conditions", "data_quality"}


def validate(raw):
    if not isinstance(raw, dict) or set(raw) != FIELDS:
        return None
    if raw["decision"] not in DECISIONS or raw["data_quality"] not in QUALITY:
        return None
    c = raw["confidence"]
    if isinstance(c, bool) or not isinstance(c, (int, float)) or not 0 <= c <= 1:
        return None
    if not isinstance(raw["rationale"], str) or len(raw["rationale"]) > 500:
        return None
    for k in ("supporting_factors", "risks", "invalidation_conditions"):
        v = raw[k]
        if not isinstance(v, list) or len(v) > 5 or \
           any(not isinstance(x, str) or len(x) > 200 for x in v):
            return None
    if raw["data_quality"] != "OK" and raw["decision"] == "CONFIRMAR":
        return None  # contraditório
    return raw


def opinion(provider, snapshot, model_id="mock"):
    """provider(snapshot)->dict; falha/inválido = AGUARDAR."""
    start = time.time()
    base = {"decision": "AGUARDAR", "confidence": 0.0,
            "rationale": "abstenção", "supporting_factors": [],
            "risks": [], "invalidation_conditions": [],
            "data_quality": "INSUFFICIENT"}
    try:
        result = validate(provider(snapshot))
    except Exception:
        result = None
    out = result or base
    out = dict(out)
    out["model_id"] = model_id
    out["timestamp"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    out["latency_ms"] = round((time.time() - start) * 1000)
    out["paper_only"] = True
    return out


def final_decision(op, sentinel_ok, risk_ok):
    """Veto Sentinel/Risk é final; falha = fail-closed."""
    if sentinel_ok is not True or risk_ok is not True:
        return "BLOQUEADO_VETO"
    return {"CONFIRMAR": "ENTRADA_SIMULADA", "REJEITAR": "SEM_ENTRADA",
            "AGUARDAR": "AGUARDAR"}[op["decision"]]
