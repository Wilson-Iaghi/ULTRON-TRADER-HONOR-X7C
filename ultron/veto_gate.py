"""Protótipo isolado: Sentinel/Risk como veto obrigatório.

Contrato: veto, ausência, erro ou resposta inválida de Sentinel ou
Risk bloqueia qualquer entrada simulada. Nenhum voto positivo
(Master, agentes, Gemini) sobrepõe. Só paper trading.
"""
import time


def _valid(control):
    return isinstance(control, dict) and control.get("liberado") is True


def decide(votes, sentinel, risk):
    """votes: dict agente->bool recomenda entrada. Retorna decisão."""
    record = {"at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
              "votes": dict(votes), "entrada_simulada": False}
    for name, control in (("sentinel", sentinel), ("risk", risk)):
        if not _valid(control):
            record["motivo"] = f"veto:{name}"
            record["responsavel"] = name
            return record
    if not any(votes.values()):
        record["motivo"] = "sem_voto_positivo"
        return record
    record["entrada_simulada"] = True
    record["motivo"] = "liberado_paper_trading"
    return record
