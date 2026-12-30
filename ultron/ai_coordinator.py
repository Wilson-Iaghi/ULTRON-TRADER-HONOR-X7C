"""Orquestração paralela consultiva Gemini + OpenRouter; nunca libera operação."""
from concurrent.futures import ThreadPoolExecutor, wait
from ultron.gemini_specialist import FIELDS, opinion as specialist_opinion

def _provider_payload(provider, snapshot):
    raw = provider(snapshot)
    if not isinstance(raw, dict):
        return raw
    if not FIELDS.issubset(raw):
        return raw
    return {field: raw[field] for field in FIELDS}

def classify_failure(exc):
    """Classifica falha do provedor sem expor segredo nem corpo."""
    text = (type(exc).__name__ + " " + str(exc)).lower()
    for code in ("401", "403", "429"):
        if code in text:
            return "HTTP_" + code
    if any(c in text for c in ("500", "502", "503", "504")):
        return "HTTP_5XX"
    if "timeout" in text or "timed out" in text:
        return "TIMEOUT"
    if "não configurada" in text or "nao configurada" in text:
        return "SEM_CHAVE"
    if "json" in text:
        return "JSON_INVALIDO"
    if "vazi" in text or "empty" in text:
        return "RESPOSTA_VAZIA"
    return "FALHA_" + type(exc).__name__.upper()


def _call(name, provider, snapshot, model):
    result = specialist_opinion(
        lambda data: _provider_payload(provider, data), snapshot, model)
    result["provider"] = name
    result["status"] = ("RESPOSTA_VALIDADA" if result.get("data_quality") == "OK"
                        else "ABSTENCAO_OU_FALHA")
    return result

def coordinate(snapshot, gemini_provider, openrouter_provider,
               gemini_model="gemini", openrouter_model="openrouter",
               timeout=40):
    """Consulta ambos em paralelo com prazo global; falha/divergência = abstenção."""
    providers = (
        ("gemini", gemini_provider, gemini_model),
        ("openrouter", openrouter_provider, openrouter_model),
    )
    pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="ultron-ai")
    futures = {name: pool.submit(_call, name, provider, snapshot, model)
               for name, provider, model in providers}
    done, pending = wait(futures.values(), timeout=timeout)
    reverse = {future: name for name, future in futures.items()}
    results = {}
    for future in done:
        name = reverse[future]
        try:
            results[name] = future.result()
        except Exception as exc:
            results[name] = {
                "decision": "AGUARDAR", "confidence": 0.0,
                "rationale": "falha do provedor", "supporting_factors": [],
                "risks": [classify_failure(exc)],
                "invalidation_conditions": [],
                "data_quality": "INSUFFICIENT", "model_id": dict(
                    (n, m) for n, _, m in providers)[name],
                "provider": name,
                "status": "ERRO_" + classify_failure(exc),
                "latency_ms": 0,
                "paper_only": True,
            }
    for future in pending:
        name = reverse[future]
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
