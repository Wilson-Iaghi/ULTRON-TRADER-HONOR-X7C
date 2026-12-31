"""ATR de Wilder (true range), volatilidade para risco/stop."""
from ultron.indicators.common import (
    parse_closed_candles, unavailable, validate_period)


def true_ranges(candles):
    rows = parse_closed_candles(candles)
    out = []
    previous_close = None
    for row in rows:
        if previous_close is None:
            out.append(row["high"] - row["low"])
        else:
            out.append(max(
                row["high"] - row["low"],
                abs(row["high"] - previous_close),
                abs(row["low"] - previous_close),
            ))
        previous_close = row["close"]
    return out


def atr_series(candles, period=14):
    period = validate_period(period)
    ranges = true_ranges(candles)
    out = [None] * len(ranges)
    if len(ranges) < period:
        return out
    current = sum(ranges[:period]) / period
    out[period - 1] = current
    for i in range(period, len(ranges)):
        current = (current * (period - 1) + ranges[i]) / period
        out[i] = current
    return out


def atr_value(candles, period=14):
    series = atr_series(candles, period)
    return series[-1] if series else None


def evaluate_atr(candles, enabled=True, period=14):
    name = "atr"
    try:
        rows = parse_closed_candles(candles)
        value = atr_value(rows, period)
    except Exception:
        return unavailable(name, enabled, "dados_invalidos")
    if value is None or not rows:
        return unavailable(name, enabled, "historico_insuficiente_atr")
    price = rows[-1]["close"]
    atr_pct = value / price * 100.0 if price else None
    invalid = value <= 0 or value >= price
    return {
        "name": name,
        "enabled": bool(enabled),
        "available": True,
        "value": value,
        "state": "EXTREMO" if invalid else "NORMAL",
        "veto": bool(enabled and invalid),
        "reason": ("atr_invalido_ou_extremo" if invalid
                   else "volatilidade_mensuravel") if enabled else "desligado",
        "period": period,
        "atr_pct": atr_pct,
        "price": price,
    }
