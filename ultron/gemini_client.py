"""Adaptador real Google Gemini. Chave somente por ambiente/arquivo local."""
import json
import os
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
import certifi

API_BASE = "https://generativelanguage.googleapis.com/v1beta/models/"
DEFAULT_MODEL = "gemini-2.5-flash"

def load_api_key():
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if key:
        return key
    path = os.path.join(os.environ.get("ULTRON_CONFIG_DIR", os.path.expanduser("~/.config/ultron")), "gemini.env")
    try:
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                name, sep, value = line.strip().partition("=")
                if sep and name == "GEMINI_API_KEY":
                    return value.strip()
    except OSError:
        pass
    raise RuntimeError("GEMINI_API_KEY não configurada")

def analyze(snapshot, model_id=None, timeout=30, api_key=None):
    start = time.monotonic()
    model = model_id or os.environ.get("GEMINI_MODEL", DEFAULT_MODEL)
    fallback = {
        "decision": "AGUARDAR", "confidence": 0.0,
        "rationale": "Gemini indisponível ou resposta inválida",
        "supporting_factors": [], "risks": ["falha_ou_resposta_invalida"],
        "invalidation_conditions": [], "data_quality": "INSUFFICIENT",
    }
    try:
        key = api_key or load_api_key()
        prompt = (
            "Atue como analista consultivo do ULTRON TRADER. Não execute ordens, "
            "não defina quantidade, entrada, stop, alvo ou risco. Analise apenas "
            "o snapshot e retorne JSON com exatamente: decision (CONFIRMAR, "
            "REJEITAR ou AGUARDAR), confidence (0..1), rationale (até 500 chars), "
            "supporting_factors (até 5 strings), risks (até 5 strings), "
            "invalidation_conditions (até 5 strings), data_quality (OK, "
            "INSUFFICIENT ou INVALID). Em dúvida, AGUARDAR. Snapshot: " +
            json.dumps(snapshot, ensure_ascii=False, allow_nan=False)
        )
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.1, "responseMimeType": "application/json",
                "maxOutputTokens": 700,
            },
        }
        req = urllib.request.Request(
            API_BASE + model + ":generateContent?key=" + urllib.parse.quote(key),
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST")
        context = ssl.create_default_context(cafile=certifi.where())
        with urllib.request.urlopen(req, timeout=timeout, context=context) as response:
            body = json.loads(response.read().decode("utf-8"))
        candidates = body.get("candidates") or []
        if not candidates:
            raise ValueError("sem_candidates")
        parts = (candidates[0].get("content") or {}).get("parts") or []
        content = "".join(p.get("text", "") for p in parts if isinstance(p, dict))
        if not content.strip():
            raise ValueError("content_vazio")
        raw = json.loads(content)
        from ultron.gemini_specialist import validate
        result = validate(raw)
        if result is None:
            raise ValueError("schema_invalido")
        out = dict(result)
        out.update({
            "model_id": model, "provider": "gemini",
            "latency_ms": round((time.monotonic()-start)*1000),
            "paper_only": True,
        })
        return out
    except urllib.error.HTTPError as exc:
        fallback["error_stage"] = "http_" + str(exc.code)
    except Exception as exc:
        fallback["error_stage"] = type(exc).__name__ + ":" + str(exc)[:60]
    fallback.update({
        "model_id": model, "provider": "gemini", "paper_only": True,
        "latency_ms": round((time.monotonic()-start)*1000),
    })
    return fallback
