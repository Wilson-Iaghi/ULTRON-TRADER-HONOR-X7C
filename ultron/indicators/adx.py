"""ADX/+DI/-DI de Wilder sobre candles fechados."""
from ultron.indicators.common import (
    parse_closed_candles, unavailable, validate_period)


def adx_series(candles, period=14):
    """Retorna lista de dicts/None com adx, plus_di e minus_di."""
    period = validate_period(period)
    rows = parse_closed_candles(candles)
    out = [None] * len(rows)
    if len(rows) < period + 1:
        return out

    trs, plus_dm, minus_dm = [], [], []
    for i in range(1, len(rows)):
        high, low = rows[i]["high"], rows[i]["low"]
        prev = rows[i - 1]
        trs.append(max(high - low, abs(high - prev["close"]),
                       abs(low - prev["close"])))
        up = high - prev["high"]
        down = prev["low"] - low
        plus_dm.append(up if up > down and up > 0 else 0.0)
        minus_dm.append(down if down > up and down > 0 else 0.0)

    def _smooth(values):
        result = [None] * len(values)
        if len(values) < period:
            return result
        current = sum(values[:period])
        result[period - 1] = current
        for i in range(period, len(values)):
            current = current - current / period + values[i]
            result[i] = current
        return result

    smooth_tr = _smooth(trs)
    smooth_plus = _smooth(plus_dm)
    smooth_minus = _smooth(minus_dm)
    dx_values = []
    di_values = []
    for tr, plus, minus in zip(smooth_tr, smooth_plus, smooth_minus):
        if tr is None or tr <= 0:
            dx_values.append(None)
            di_values.append((None, None))
            continue
        plus_di = 100.0 * plus / tr
        minus_di = 100.0 * minus / tr
        denominator = plus_di + minus_di
        dx = 100.0 * abs(plus_di - minus_di) / denominator if denominator else 0.0
        dx_values.append(dx)
        di_values.append((plus_di, minus_di))

    first_dx = period - 1
    if len(dx_values) < first_dx + period:
        return out
    seed = dx_values[first_dx:first_dx + period]
    if any(v is None for v in seed):
        return out
    adx = sum(seed) / period
    index = first_dx + period  # índice em rows (dx começa no candle 1)
    plus_di, minus_di = di_values[index - 1]
    out[index] = {"adx": adx, "plus_di": plus_di, "minus_di": minus_di}
    for dx_index in range(first_dx + period, len(dx_values)):
        if dx_values[dx_index] is None:
            continue
        adx = (adx * (period - 1) + dx_values[dx_index]) / period
        plus_di, minus_di = di_values[dx_index]
        out[dx_index + 1] = {
            "adx": adx, "plus_di": plus_di, "minus_di": minus_di}
    return out


def adx_value(candles, period=14):
    series = adx_series(candles, period)
    return series[-1] if series else None


def evaluate_adx(candles, enabled=True, period=14, minimum=20.0):
    name = "adx"
    try:
        result = adx_value(candles, period)
    except Exception:
        return unavailable(name, enabled, "dados_invalidos")
    if not result:
        return unavailable(name, enabled, "historico_insuficiente_adx")
    value = result["adx"]
    bullish = result["plus_di"] > result["minus_di"]
    strong = value >= minimum
    if strong and bullish:
        state, reason, veto = "TENDENCIA_ALTA", "adx_tendencia_alta", False
    elif strong:
        state, reason, veto = "TENDENCIA_BAIXA", "adx_tendencia_baixa", True
    else:
        state, reason, veto = "SEM_TENDENCIA", "adx_sem_tendencia", True
    return {
        "name": name,
        "enabled": bool(enabled),
        "available": True,
        "value": value,
        "state": state,
        "veto": bool(enabled and veto),
        "reason": reason if enabled else "desligado",
        "period": period,
        "minimum": minimum,
        "plus_di": result["plus_di"],
        "minus_di": result["minus_di"],
    }
