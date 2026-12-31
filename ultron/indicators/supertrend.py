"""SuperTrend clássico (ATR), calculado só com candles fechados."""
from ultron.indicators.atr import atr_series
from ultron.indicators.common import (
    finite_number, parse_closed_candles, unavailable, validate_period)


def supertrend_series(candles, period=10, multiplier=3.0):
    period = validate_period(period)
    if not finite_number(multiplier) or multiplier <= 0:
        raise ValueError("multiplicador_invalido")
    rows = parse_closed_candles(candles)
    atrs = atr_series(rows, period)
    out = [None] * len(rows)
    final_upper = None
    final_lower = None
    direction = None
    for i, row in enumerate(rows):
        atr = atrs[i]
        if atr is None:
            continue
        midpoint = (row["high"] + row["low"]) / 2.0
        basic_upper = midpoint + multiplier * atr
        basic_lower = midpoint - multiplier * atr
        previous_close = rows[i - 1]["close"] if i else row["close"]
        if final_upper is None:
            final_upper, final_lower = basic_upper, basic_lower
            direction = "ALTA" if row["close"] >= midpoint else "BAIXA"
        else:
            final_upper = (basic_upper
                           if basic_upper < final_upper
                           or previous_close > final_upper
                           else final_upper)
            final_lower = (basic_lower
                           if basic_lower > final_lower
                           or previous_close < final_lower
                           else final_lower)
            if direction == "ALTA" and row["close"] < final_lower:
                direction = "BAIXA"
            elif direction == "BAIXA" and row["close"] > final_upper:
                direction = "ALTA"
        line = final_lower if direction == "ALTA" else final_upper
        out[i] = {
            "value": line,
            "direction": direction,
            "upper_band": final_upper,
            "lower_band": final_lower,
            "atr": atr,
        }
    return out


def supertrend_value(candles, period=10, multiplier=3.0):
    series = supertrend_series(candles, period, multiplier)
    return series[-1] if series else None


def evaluate_supertrend(candles, enabled=True, period=10, multiplier=3.0):
    name = "supertrend"
    try:
        result = supertrend_value(candles, period, multiplier)
    except Exception:
        return unavailable(name, enabled, "dados_invalidos")
    if not result:
        return unavailable(name, enabled, "historico_insuficiente_supertrend")
    bullish = result["direction"] == "ALTA"
    return {
        "name": name,
        "enabled": bool(enabled),
        "available": True,
        "value": result["value"],
        "state": result["direction"],
        "veto": bool(enabled and not bullish),
        "reason": ("supertrend_alta" if bullish
                   else "supertrend_baixa") if enabled else "desligado",
        "period": period,
        "multiplier": multiplier,
        "upper_band": result["upper_band"],
        "lower_band": result["lower_band"],
    }
