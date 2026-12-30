"""Orquestração paralela consultiva Gemini + OpenRouter; nunca libera operação."""
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from ultron.gemini_specialist import FIELDS, opinion as specialist_opinion

def _provider_payload(provider, snapshot):
    raw = provider(snapshot)
    if not isinstance(raw, dict):
        return raw
    if not FIELDS.issubset(raw):
        return raw
    return {field: raw[field] for field in FIELDS}

def _call(name, provider, snapshot, model):
    result = specialist_opinion(
        lambda data: _provider_payload(provider, data), snapshot, model)
    result["provider"] = name
    result["status"] = ("ONLINE" if result.get("data_quality") == "OK"
                        and result.get("decision") != "AGUARDAR" else "ABSTENCAO")
    return result

def coordinate(snapshot, gemini_provider, openrouter_provider,
               gemini_model="gemini", openrouter_model="openrouter",
               timeout=40):
    """Consulta provedores em paralelo; timeout/falha/divergência = abstenção."""
    providers = (
        ("gemini", gemini_provider, gemini_model),
        ("openrouter", openrouter_provider, openrouter_model),
    )
    results = {}
    pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="ultron-ai")
    futures = {name: pool.submit(_call, name, provider, snapshot, model)
               for name, provider, model in providers}
    try:
        for name, future in futures.items():
            try:
                results[name] = future.result(timeout=timeout)
            except FutureTimeout:
                future.cancel()
                results[name] = {
                    "decision": "AGUARDAR", "confidence": 0.0,
                    "rationale": "timeout do provedor", "supporting_factors": [],
                    "risks": ["timeout"], "invalidation_conditions": [],
                    "data_quality": "INSUFFICIENT", "model_id": dict(
                        (n, m) for n, _, m in providers)[name],
                    "provider": name, "status": "TIMEOUT",
                    "latency_ms": int(timeout * 1000), "paper_only": True,
                }
            except Exception as exc:
                results[name] = {
                    "decision": "AGUARDAR", "confidence": 0.0,
                    "rationale": "falha do provedor", "supporting_factors": [],
                    "risks": [type(exc).__name__], "invalidation_conditions": [],
                    "data_quality": "INSUFFICIENT", "model_id": dict(
                        (n, m) for n, _, m in providers)[name],
                    "provider": name, "status": "ERROR",
                    "latency_ms": 0, "paper_only": True,
                }
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    gemini, openrouter = results["gemini"], results["openrouter"]
    gd, od = gemini["decision"], openrouter["decision"]
    if gd == "CONFIRMAR" and od == "CONFIRMAR":
        consensus = "CONSENSO_CONFIRMAR"
    elif gd == "REJEITAR" and od == "REJEITAR":
        consensus = "CONSENSO_REJEITAR"
    else:
        consensus = "DIVERGENCIA_OU_ABSTENCAO"
    return {
        "consensus": consensus, "gemini": gemini, "openrouter": openrouter,
        "paper_only": True, "execution_authority": False,
        "note": "Parecer consultivo; Sentinel e Risk mantêm veto soberano.",
    }
