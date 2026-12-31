"""Orquestração consultiva multi-IA; nunca autoriza operações.

Compatibilidade: coordinate(snapshot, gemini_provider, openrouter_provider)
continua válida. Integrações adicionais são injetadas por callable em
additional_providers, sem inventar conectividade nem credenciais.
"""
from concurrent.futures import ThreadPoolExecutor, wait
from threading import BoundedSemaphore
from time import monotonic
import hashlib
import json

from ultron.gemini_specialist import (
    FIELDS, classify_failure, opinion as specialist_opinion,
)

_PROVIDER_NAMES = ("muse", "chatgpt", "gemini", "openrouter", "groq")
_POOL = ThreadPoolExecutor(max_workers=5, thread_name_prefix="ultron-ai")
_INFLIGHT = BoundedSemaphore(5)


def _snapshot_id(snapshot):
    try:
        raw = json.dumps(snapshot, sort_keys=True, ensure_ascii=False,
                         separators=(",", ":"), default=str).encode("utf-8")
    except Exception:
        raw = repr(type(snapshot)).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:20]


def _abstain(name, model, status, reason, snapshot_id):
    return {
        "decision": "AGUARDAR", "confidence": 0.0,
        "rationale": reason, "supporting_factors": [],
        "risks": [status.lower()], "invalidation_conditions": [],
        "data_quality": "INSUFFICIENT", "model_id": model or "nao_configurado",
        "provider": name, "status": status, "latency_ms": 0,
        "snapshot_id": snapshot_id, "paper_only": True,
        "execution_authority": False,
    }


def _provider_payload(provider, snapshot):
    raw = provider(snapshot)
    if not isinstance(raw, dict):
        return raw
    if not FIELDS.issubset(raw):
        return raw
    return {field: raw[field] for field in FIELDS}


def _call(name, provider, snapshot, model, snapshot_id):
    started = monotonic()
    result = specialist_opinion(
        lambda data: _provider_payload(provider, data), snapshot, model)
    result.update({
        "provider": name,
        "snapshot_id": snapshot_id,
        "execution_authority": False,
        "paper_only": True,
        "latency_ms": int((monotonic() - started) * 1000),
    })
    if result.get("failure_class"):
        result["status"] = "FALHA_" + result["failure_class"]
    elif result.get("decision") == "AGUARDAR":
        result["status"] = "ABSTENCAO"
    elif result.get("data_quality") == "OK":
        result["status"] = "RESPOSTA_VALIDADA"
    else:
        result["status"] = "ABSTENCAO_DADOS_INSUFICIENTES"
    return result


def coordinate(snapshot, gemini_provider=None, openrouter_provider=None,
               gemini_model="gemini", openrouter_model="openrouter",
               timeout=40, additional_providers=None, required_providers=None):
    """Consulta provedores em paralelo e agrega apenas pareceres válidos.

    additional_providers: dict nome -> (callable, model_id), para Muse,
    ChatGPT e Groq. Ausentes ficam explicitamente NÃO_CONFIGURADO.
    required_providers: nomes que precisam responder CONFIRMAR para consenso.
    Sem esse argumento, preserva o contrato legado Gemini+OpenRouter.
    """
    sid = _snapshot_id(snapshot)
    supplied = {
        "gemini": (gemini_provider, gemini_model),
        "openrouter": (openrouter_provider, openrouter_model),
    }
    for name, item in (additional_providers or {}).items():
        if name not in _PROVIDER_NAMES or name in supplied:
            continue
        if isinstance(item, tuple) and len(item) == 2:
            supplied[name] = item
        else:
            supplied[name] = (item, name)

    if required_providers is None:
        required = ("gemini", "openrouter")
    else:
        required = tuple(required_providers)
    if any(name not in _PROVIDER_NAMES for name in required):
        raise ValueError("required_providers contém provedor desconhecido")

    results = {}
    futures = {}
    for name in _PROVIDER_NAMES:
        provider, model = supplied.get(name, (None, None))
        if provider is None:
            results[name] = _abstain(
                name, model, "NAO_CONFIGURADO",
                "provedor não conectado/configurado", sid)
            continue
        if not callable(provider):
            results[name] = _abstain(
                name, model, "CONFIGURACAO_INVALIDA",
                "adaptador do provedor inválido", sid)
            continue
        if not _INFLIGHT.acquire(blocking=False):
            results[name] = _abstain(
                name, model, "LIMITE_DE_CHAMADAS",
                "limite de chamadas simultâneas atingido", sid)
            continue
        try:
            future = _POOL.submit(_call, name, provider, snapshot, model, sid)
        except Exception:
            _INFLIGHT.release()
            results[name] = _abstain(
                name, model, "ERRO_SUBMISSAO",
                "não foi possível iniciar consulta", sid)
            continue
        future.add_done_callback(lambda _f: _INFLIGHT.release())
        futures[name] = future

    done, pending = wait(futures.values(), timeout=max(0.01, float(timeout)))
    reverse = {future: name for name, future in futures.items()}
    for future in done:
        name = reverse[future]
        try:
            results[name] = future.result()
        except Exception as exc:
            results[name] = _abstain(
                name, supplied[name][1], "ERRO_" + classify_failure(exc),
                "falha do provedor", sid)
    for future in pending:
        name = reverse[future]
        # Não afirmar que a thread foi interrompida. O slot só é liberado
        # quando a chamada realmente terminar (done_callback).
        future.cancel()
        results[name] = _abstain(
            name, supplied[name][1], "TIMEOUT",
            "prazo de resposta excedido; resultado descartado", sid)

    valid = {name: results[name] for name in required
             if results[name]["status"] == "RESPOSTA_VALIDADA"
             and results[name]["data_quality"] == "OK"}
    decisions = [results[name]["decision"] for name in required]
    if len(valid) == len(required) and decisions and all(
            value == "CONFIRMAR" for value in decisions):
        consensus = "CONSENSO_CONFIRMAR"
    elif len(valid) == len(required) and decisions and all(
            value == "REJEITAR" for value in decisions):
        consensus = "CONSENSO_REJEITAR"
    elif any(value == "AGUARDAR" for value in decisions) or len(valid) != len(required):
        consensus = "ABSTENCAO"
    else:
        consensus = "DIVERGENCIA"

    return {
        "consensus": consensus,
        **results,
        "required_providers": list(required),
        "configured_count": len(supplied),
        "responded_count": len(valid),
        "snapshot_id": sid,
        "paper_only": True,
        "execution_authority": False,
        "note": "Parecer consultivo; Sentinel e Risk mantêm veto soberano.",
    }
