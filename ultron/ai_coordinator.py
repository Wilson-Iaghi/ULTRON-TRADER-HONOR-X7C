"""Orquestração paralela consultiva Gemini + OpenRouter + Groq; nunca libera operação."""
from concurrent.futures import ThreadPoolExecutor, wait
from ultron.gemini_specialist import (FIELDS, classify_failure,
                                     opinion as specialist_opinion)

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
    if result.get("failure_class"):
        result["status"] = "FALHA_" + result["failure_class"]
    elif result.get("decision") == "AGUARDAR":
        result["status"] = "ABSTENCAO"
    elif result.get("data_quality") == "OK":
        result["status"] = "RESPOSTA_VALIDADA"
    else:
        result["status"] = "ABSTENCAO_DADOS_INSUFICIENTES"
    return result

def coordinate(snapshot, gemini_provider, openrouter_provider,
               gemini_model="gemini", openrouter_model="openrouter",
               timeout=40, groq_provider=None,
               groq_model="openai/gpt-oss-20b"):
    """Consulta provedores em paralelo; falha/divergência = abstenção."""
    providers = [
        ("gemini", gemini_provider, gemini_model),
        ("openrouter", openrouter_provider, openrouter_model),
    ]
    if groq_provider is not None:
        providers.append(("groq", groq_provider, groq_model))
    providers = tuple(providers)
    pool = ThreadPoolExecutor(max_workers=len(providers),
                              thread_name_prefix="ultron-ai")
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
    decisions = [results[n]["decision"] for n, _, _ in providers]
    confirms, rejects = decisions.count("CONFIRMAR"), decisions.count("REJEITAR")
    if confirms >= 2 and rejects == 0:
        consensus = "CONSENSO_CONFIRMAR"
    elif rejects >= 2 and confirms == 0:
        consensus = "CONSENSO_REJEITAR"
    elif confirms == 0 or rejects == 0:
        consensus = "ABSTENCAO"
    else:
        consensus = "DIVERGENCIA_OU_ABSTENCAO"
    output = {
        "consensus": consensus, "gemini": results["gemini"],
        "openrouter": results["openrouter"],
        "paper_only": True, "execution_authority": False,
        "note": "Parecer consultivo; Sentinel e Risk mantêm veto soberano.",
    }
    if "groq" in results:
        output["groq"] = results["groq"]
    return output
