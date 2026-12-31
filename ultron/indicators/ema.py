"""EMA (média móvel exponencial), com EMA200 como filtro de regime."""
from ultron.indicators.common import unavailable, validate_period, validate_values


def ema_series(values, period):
    """Série EMA semeada pela SMA dos primeiros ``period`` valores.

    Retorna lista do mesmo tamanho, com ``None`` antes da semente.
    Exigir a semente completa evita EMA200 'inventada' com pouco
    histórico; o chamador trata ausência como veto fail-closed.
    """
    period = validate_period(period)
    values = validate_values(values, positive=True)
    out = [None] * len(values)
    if len(values) < period:
        return out
    current = sum(values[:period]) / period
    out[period - 1] = current
    alpha = 2.0 / (period + 1)
    for i in range(period, len(values)):
        current = alpha * values[i] + (1.0 - alpha) * current
        out[i] = current
    return out


def ema_value(values, period):
    series = ema_series(values, period)
    return series[-1] if series else None


def evaluate_ema200(closes, enabled=True, period=200):
    name = "ema200"
    try:
        closes = validate_values(closes, positive=True)
        value = ema_value(closes, period)
    except Exception:
        return unavailable(name, enabled, "dados_invalidos")
    if value is None or not closes:
        return unavailable(name, enabled, "historico_insuficiente_ema200")
    price = closes[-1]
    above = price > value
    veto = bool(enabled and not above)
    return {
        "name": name,
        "enabled": bool(enabled),
        "available": True,
        "value": value,
        "state": "ACIMA" if above else "ABAIXO",
        "veto": veto,
        "reason": ("preco_acima_ema200" if above
                   else "preco_abaixo_ema200") if enabled else "desligado",
        "price": price,
        "distance_pct": (price / value - 1.0) * 100.0,
        "period": period,
    }
