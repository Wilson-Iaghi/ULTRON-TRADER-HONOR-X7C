"""Orquestração paralela consultiva Gemini + OpenRouter; nunca libera operação."""
from concurrent.futures import ThreadPoolExecutor, wait
from ultron.gemini_specialist import FIELDS, opinion as specialist_opinion

def _call(name, provider, snapshot, model):
    import time
    from ultron.gemini_specialist import validate

    started = time.monotonic()
    try:
        raw = provider(snapshot)
        result = validate(raw)
        if result is None:
            diagnostic = (
                raw.get("error_stage") or raw.get("error_type")
                if isinstance(raw, dict) else "resposta_fora_do_schema"
            )
            result = {
                "decision": "AGUARDAR", "confidence": 0.0,
                "rationale": "Resposta inválida ou insuficiente",
                "supporting_factors": [], "risks": ["resposta_invalida"],
                "invalidation_conditions": [], "data_quality": "INSUFFICIENT",
            }
        else:
            diagnostic = None
    except Exception as exc:
        diagnostic = type(exc).__name__
        result = {
            "decision": "AGUARDAR", "confidence": 0.0,
            "rationale": "Falha ao consultar provedor",
            "supporting_factors": [], "risks": ["falha_provedor"],
            "invalidation_conditions": [], "data_quality": "INSUFFICIENT",
        }
    result = dict(result)
    result.update({
        "provider": name, "model_id": model,
        "latency_ms": round((time.monotonic() - started) * 1000),
        "paper_only": True,
        "status": "RESPOSTA_VALIDADA" if result.get("data_quality") == "OK"
                  else "ABSTENCAO_OU_FALHA",
    })
    if diagnostic:
        result["diagnostic"] = str(diagnostic)[:100]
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
                "risks": [type(exc).__name__], "invalidation_conditions": [],
                "data_quality": "INSUFFICIENT", "model_id": dict(
                    (n, m) for n, _, m in providers)[name],
                "provider": name, "status": "ERROR", "latency_ms": 0,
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
