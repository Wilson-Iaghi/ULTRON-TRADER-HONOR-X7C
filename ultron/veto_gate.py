"""Protótipo isolado: Sentinel/Risk como veto obrigatório.

Contrato: veto, ausência, erro ou resposta inválida de Sentinel ou
Risk bloqueia qualquer entrada simulada. Nenhum voto positivo
(Master, agentes, Gemini) sobrepõe. Só paper trading.
"""
import threading
import time

PAPER_ONLY = True
_lock = threading.Lock()


def _valid(control):
    return (isinstance(control, dict) and control.get("liberado") is True
            and control.get("paper_only") is True)


def _resolve(control):
    """Aceita dict ou callable; erro/ausência/inválido = bloqueio."""
    try:
        return control() if callable(control) else control
    except Exception as exc:
        return {"liberado": False, "motivo": f"erro:{type(exc).__name__}"}


def decide(votes, sentinel, risk, context=None):
    """votes: dict agente->bool recomenda entrada. Retorna decisão.

    context vincula a decisão ao snapshot (símbolo/candle/preço):
    decisão registrada não vale para outro candle (anti-replay).
    """
    safe_votes = {}
    if isinstance(votes, dict):
        safe_votes = {str(k): v is True for k, v in votes.items()}
    safe_context = {}
    if isinstance(context, dict):
        for key in ("symbol", "candle_id", "price", "atr"):
            value = context.get(key)
            if isinstance(value, (str, int, float)) \
                    and not isinstance(value, bool):
                safe_context[key] = value
    record = {"at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
              "votes": safe_votes, "context": safe_context,
              "entrada_simulada": False,
              "paper_only": PAPER_ONLY}
    # Serializa a decisão: controles avaliados uma única vez, sem corrida
    # entre avaliação do veto e liberação da entrada.
    with _lock:
        return _decide_locked(record, safe_votes, sentinel, risk)


def _decide_locked(record, votes, sentinel, risk):
    for name, control in (("sentinel", sentinel), ("risk", risk)):
        control = _resolve(control)
        if not _valid(control):
            record["motivo"] = f"veto:{name}"
            record["responsavel"] = name
            if isinstance(control, dict) and control.get("motivo"):
                record["detalhe"] = str(control["motivo"])[:200]
            return record
    if not any(votes.values()):
        record["motivo"] = "sem_voto_positivo"
        return record
    record["entrada_simulada"] = True
    record["motivo"] = "liberado_paper_trading"
    return record
