"""Trend Intelligence: classificacao de tendencia (isolado, paper)."""
from ultron.indicators.ema import ema_series

execution_authority = False


def classify_trend(closes, fast=50, slow=200, slope_window=10):
    """Tendencia por EMA rapida/lenta + inclinacao da lenta.

    Retorna dict consultivo; dado insuficiente = INDEFINIDA (veto
    de uso, nunca libera entrada). Somente closes de candle fechado
    devem ser passados pelo chamador.
    """
    closes = [float(c) for c in (closes or [])]
    base = {"module": "trend_intelligence", "paper_only": True,
            "execution_authority": False, "trend": "INDEFINIDA",
            "reason": "historico_insuficiente"}
    if len(closes) < slow + slope_window:
        return base
    ema_fast = ema_series(closes, fast)
    ema_slow = ema_series(closes, slow)
    if not ema_fast or not ema_slow or len(ema_slow) <= slope_window:
        return base
    slope = (ema_slow[-1] - ema_slow[-1 - slope_window]) / ema_slow[-1]
    price = closes[-1]
    if price > ema_fast[-1] > ema_slow[-1] and slope > 0:
        trend = "ALTA"
    elif price < ema_fast[-1] < ema_slow[-1] and slope < 0:
        trend = "BAIXA"
    else:
        trend = "LATERAL"
    return {**base, "trend": trend, "reason": "ema_slope",
            "ema_fast": ema_fast[-1], "ema_slow": ema_slow[-1],
            "slope_slow": slope, "price": price}
