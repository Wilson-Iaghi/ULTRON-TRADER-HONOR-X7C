"""Sentinel determinístico: veto obrigatório, fail-closed, paper only.

Valida o snapshot de decisão antes de qualquer entrada simulada.
Dado ausente, inválido, não finito ou inconsistente bloqueia.
Não gera sinal, não dimensiona posição e não executa ordem alguma.
"""
import math

PAPER_ONLY = True
# Decisão de Wilson (2026-12-30): coleta temporária em paper trading,
# trava diária em 100% da equity de referência do dia. Não é ausência
# de trava: perda igual/maior que a referência bloqueia novas entradas.
DEFAULT_DAILY_LOSS_FRACTION = 1.0
DAILY_LOSS_MODE = "coleta_temporaria_100pct"


def _finite(value):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value))


def _blocked(motivo):
    return {"liberado": False, "motivo": motivo, "paper_only": PAPER_ONLY}


def check(sig, equity, day_start_equity=None,
          daily_loss_limit=None,
          daily_loss_fraction=DEFAULT_DAILY_LOSS_FRACTION):
    """Retorna controle do Sentinel para o veto_gate.

    sig: dict de indicadores do engine (price, atr, score, buy).
    equity: patrimônio simulado atual. day_start_equity: patrimônio no
    início do dia. Sem limite absoluto explícito, usa a fração da
    referência (padrão temporário: 100%); perda igual/maior bloqueia.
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
        if day_start_equity is not None:
            if not _finite(day_start_equity) or day_start_equity <= 0:
                return _blocked("patrimonio_dia_invalido")
            if daily_loss_limit is None:
                if not _finite(daily_loss_fraction) \
                        or not 0 < daily_loss_fraction <= 1:
                    return _blocked("limite_diario_invalido")
                daily_loss_limit = day_start_equity * daily_loss_fraction
            if not _finite(daily_loss_limit) or daily_loss_limit <= 0:
                return _blocked("limite_diario_invalido")
            if _finite(equity) and equity <= \
                    day_start_equity - daily_loss_limit:
                return _blocked("trava_perda_diaria")
        if not _finite(equity) or equity <= 0:
            return _blocked("patrimonio_invalido")
        return {"liberado": True, "motivo": "ok", "paper_only": PAPER_ONLY}
    except Exception as exc:  # fail-closed: erro interno bloqueia
        return _blocked(f"erro:{type(exc).__name__}")
