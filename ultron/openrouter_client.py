"""Cliente OpenRouter isolado. Saída do modelo é dado não confiável; paper-only."""
import json
import os
import time
import urllib.error
import ssl
import urllib.request
import certifi
TLS_CONTEXT=ssl.create_default_context(cafile=certifi.where())

DEFAULT_MODEL = "nvidia/nemotron-3.5-super-vl:free"
API_URL = "https://openrouter.ai/api/v1/chat/completions"


def load_api_key():
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if key:
        return key
    path = os.path.join(os.environ.get("ULTRON_CONFIG_DIR", os.path.expanduser("~/.config/ultron")), "openrouter.env")
    try:
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                name, sep, value = line.strip().partition("=")
                if sep and name == "OPENROUTER_API_KEY":
                    return value.strip()
    except OSError:
        pass
    raise RuntimeError("OPENROUTER_API_KEY não configurada")


def _validate_opinion(raw):
    from ultron.gemini_specialist import validate
    return validate(raw)


def _extract_json(content):
    if not isinstance(content, str):
        return None
    text = content.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[-1]
        if text.endswith("```"):
            text = text[:-3].strip()
    try:
        return json.loads(text)
    except (TypeError, ValueError):
        return None


def analyze(snapshot, model_id=None, timeout=35, api_key=None):
    """Retorna opinião validada; qualquer erro gera AGUARDAR (fail-closed)."""
    start = time.monotonic()
    model = model_id or os.environ.get("OPENROUTER_MODEL", DEFAULT_MODEL)
    fallback = {
        "decision": "AGUARDAR", "confidence": 0.0,
        "rationale": "OpenRouter indisponível ou resposta inválida",
        "supporting_factors": [], "risks": ["falha_ou_resposta_invalida"],
        "invalidation_conditions": [], "data_quality": "INSUFFICIENT",
        "model_id": model, "paper_only": True
    }
    try:
        key = api_key or load_api_key()
        safe_snapshot = json.dumps(snapshot, ensure_ascii=False, allow_nan=False)
        prompt = (
            "Você é um analista consultivo do ULTRON TRADER. Não execute ordens. "
            "Não defina quantidade, preço de entrada, stop, alvo ou risco. "
            "Analise somente os dados fornecidos e responda APENAS um objeto JSON "
            "com exatamente estes campos: decision (CONFIRMAR, REJEITAR ou AGUARDAR), "
            "confidence (número 0..1), rationale (string até 500 caracteres), "
            "supporting_factors (lista até 5 strings), risks (lista até 5 strings), "
            "invalidation_conditions (lista até 5 strings), data_quality "
            "(OK, INSUFFICIENT ou INVALID). Se houver dúvida, use AGUARDAR. "
            "Nunca inclua campos extras. Snapshot: " + safe_snapshot
        )
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 1200,
            "temperature": 0.1,
            "reasoning": {"effort": "minimal"}
        }
        request = urllib.request.Request(
            API_URL, data=json.dumps(payload).encode("utf-8"),
            headers={"Authorization": "Bearer " + key,
                     "Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(request, timeout=timeout, context=TLS_CONTEXT) as response:
            body = json.loads(response.read().decode("utf-8"))
        choices = body.get("choices") or []
        if not choices:
            raise ValueError("sem_choices")
        choice = choices[0]
        if choice.get("finish_reason") != "stop":
            raise ValueError("finish_reason:" + str(choice.get("finish_reason")))
        message = choice.get("message") or {}
        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            raise ValueError("content_vazio")
        raw = _extract_json(content)
        if raw is None:
            raise ValueError("json_invalido")
        result = _validate_opinion(raw)
        if result is None:
            raise ValueError("schema_invalido")
        output = dict(result)
        output.update({"model_id": body.get("model", model),
                       "latency_ms": round((time.monotonic()-start)*1000),
                       "paper_only": True, "provider": "openrouter"})
        return output
    except Exception as exc:
        fallback["error_type"] = type(exc).__name__
        fallback["error_stage"] = str(exc)[:80]
        fallback["latency_ms"] = round((time.monotonic()-start)*1000)
        fallback["provider"] = "openrouter"
        return fallback
