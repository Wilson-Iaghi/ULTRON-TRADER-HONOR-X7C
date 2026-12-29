"""Sentinel determinístico: veto obrigatório, fail-closed, paper only.

Valida o snapshot de decisão antes de qualquer entrada simulada.
Dado ausente, inválido, não finito ou inconsistente bloqueia.
Não gera sinal, não dimensiona posição e não executa ordem alguma.
"""
import math

PAPER_ONLY = True
DEFAULT_DAILY_LOSS_LIMIT = 1.50  # USDT simulados, capital inicial 50


def _finite(value):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value))


def _blocked(motivo):
    return {"liberado": False, "motivo": motivo, "paper_only": PAPER_ONLY}


def check(sig, equity, day_start_equity=None,
          daily_loss_limit=DEFAULT_DAILY_LOSS_LIMIT):
    """Retorna controle do Sentinel para o veto_gate.

    sig: dict de indicadores do engine (price, atr, score, buy).
    equity: patrimônio simulado atual. day_start_equity: patrimônio no
    início do dia; perda diária além do limite bloqueia novas entradas.
    """
    try:
        if not isinstance(sig, dict):
            return _blocked("snapshot_invalido")
        price, atr = sig.get("price"), sig.get("atr")
        score, buy = sig.get("score"), sig.get("buy")
        if not _finite(price) or price <= 0:
            return _blocked("preco_invalido")
        if not _finite(atr) or atr <= 0:
            return _blocked("atr_invalido")
        if atr >= price:
            return _blocked("volatilidade_extrema")
        if isinstance(score, bool) or not isinstance(score, int) \
                or not 0 <= score <= 6:
            return _blocked("score_invalido")
        if not isinstance(buy, bool):
            return _blocked("sinal_invalido")
        if buy and score != 6:
            return _blocked("sinal_inconsistente")
        if not _finite(equity) or equity <= 0:
            return _blocked("patrimonio_invalido")
        if day_start_equity is not None:
            if not _finite(day_start_equity) or day_start_equity <= 0:
                return _blocked("patrimonio_dia_invalido")
            if not _finite(daily_loss_limit) or daily_loss_limit <= 0:
                return _blocked("limite_diario_invalido")
            if equity <= day_start_equity - daily_loss_limit:
                return _blocked("trava_perda_diaria")
        return {"liberado": True, "motivo": "ok", "paper_only": PAPER_ONLY}
    except Exception as exc:  # fail-closed: erro interno bloqueia
        return _blocked(f"erro:{type(exc).__name__}")
