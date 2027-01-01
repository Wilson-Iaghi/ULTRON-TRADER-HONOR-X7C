"""Cliente Groq isolado e consultivo; saída não confiável, paper-only."""
import json, os, ssl, time, urllib.request
import certifi
TLS_CONTEXT=ssl.create_default_context(cafile=certifi.where())
DEFAULT_MODEL = "openai/gpt-oss-20b"
API_URL = "https://api.groq.com/openai/v1/chat/completions"

def load_api_key():
    key = os.environ.get("GROQ_API_KEY", "").strip()
    if key: return key
    path = os.path.join(os.environ.get("ULTRON_CONFIG_DIR", os.path.expanduser("~/.config/ultron")), "groq.env")
    try:
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                name, sep, value = line.strip().partition("=")
                if sep and name == "GROQ_API_KEY": return value.strip()
    except OSError: pass
    raise RuntimeError("GROQ_API_KEY não configurada")

def _extract_json(content):
    if not isinstance(content, str): return None
    text = content.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[-1]
        if text.endswith("```"): text = text[:-3].strip()
    try: return json.loads(text)
    except (TypeError, ValueError): return None

def analyze(snapshot, model_id=None, timeout=35, api_key=None):
    """Retorna parecer validado; qualquer erro vira AGUARDAR."""
    from ultron.gemini_specialist import validate
    start = time.monotonic()
    model = model_id or os.environ.get("GROQ_MODEL", DEFAULT_MODEL)
    fallback = {"decision":"AGUARDAR","confidence":0.0,"rationale":"Groq indisponível ou resposta inválida","supporting_factors":[],"risks":["falha_ou_resposta_invalida"],"invalidation_conditions":[],"data_quality":"INSUFFICIENT","model_id":model,"paper_only":True,"provider":"groq"}
    try:
        key = api_key or load_api_key()
        safe_snapshot = json.dumps(snapshot, ensure_ascii=False, allow_nan=False)
        prompt = ("Você é analista consultivo do ULTRON TRADER. Não execute ordens, não defina quantidade, entrada, stop, alvo ou risco. "
                  "Responda APENAS JSON com exatamente: decision (CONFIRMAR, REJEITAR ou AGUARDAR), confidence 0..1, rationale até 500 caracteres, "
                  "supporting_factors até 5 strings, risks até 5 strings, invalidation_conditions até 5 strings, data_quality (OK, INSUFFICIENT ou INVALID). "
                  "Na dúvida AGUARDAR. Snapshot: " + safe_snapshot)
        payload = {"model":model,"messages":[{"role":"user","content":prompt}],"max_tokens":1200,"temperature":0.1,"response_format":{"type":"json_object"}}
        request = urllib.request.Request(API_URL, data=json.dumps(payload).encode(), headers={"Authorization":"Bearer "+key,"Content-Type":"application/json","User-Agent":"ULTRON-TRADER/1.0"}, method="POST")
        with urllib.request.urlopen(request, timeout=timeout, context=TLS_CONTEXT) as response:
            body = json.loads(response.read().decode("utf-8"))
        choices = body.get("choices") or []
        if not choices or choices[0].get("finish_reason") != "stop": raise ValueError("resposta_incompleta")
        raw = _extract_json((choices[0].get("message") or {}).get("content"))
        result = validate(raw) if raw is not None else None
        if result is None: raise ValueError("schema_invalido")
        output = dict(result); output.update({"model_id":body.get("model",model),"latency_ms":round((time.monotonic()-start)*1000),"paper_only":True,"provider":"groq"})
        return output
    except Exception as exc:
        fallback.update({"error_type":type(exc).__name__,"error_stage":str(exc)[:80],"latency_ms":round((time.monotonic()-start)*1000)})
        return fallback
