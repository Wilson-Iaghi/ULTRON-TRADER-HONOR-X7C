"""RSI de Wilder sobre fechamentos de candles fechados."""
from ultron.indicators.common import unavailable, validate_period, validate_values


def rsi_series(values, period=14):
    period = validate_period(period)
    values = validate_values(values, positive=True)
    out = [None] * len(values)
    if len(values) < period + 1:
        return out
    gains = []
    losses = []
    for i in range(1, period + 1):
        diff = values[i] - values[i - 1]
        gains.append(max(diff, 0.0))
        losses.append(max(-diff, 0.0))
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period

    def _rsi(gain, loss):
        if loss == 0:
            return 100.0 if gain > 0 else 50.0
        return 100.0 - 100.0 / (1.0 + gain / loss)

    out[period] = _rsi(avg_gain, avg_loss)
    for i in range(period + 1, len(values)):
        diff = values[i] - values[i - 1]
        avg_gain = (avg_gain * (period - 1) + max(diff, 0.0)) / period
        avg_loss = (avg_loss * (period - 1) + max(-diff, 0.0)) / period
        out[i] = _rsi(avg_gain, avg_loss)
    return out


def rsi_value(values, period=14):
    series = rsi_series(values, period)
    return series[-1] if series else None


def evaluate_rsi(closes, enabled=True, period=14, minimum=50.0, maximum=70.0):
    name = "rsi"
    try:
        value = rsi_value(closes, period)
    except Exception:
        return unavailable(name, enabled, "dados_invalidos")
    if value is None:
        return unavailable(name, enabled, "historico_insuficiente_rsi")
    if value <= minimum:
        state, reason, veto = "FRACO", "rsi_sem_momentum", True
    elif value >= maximum:
        state, reason, veto = "SOBRECOMPRADO", "rsi_sobrecomprado", True
    else:
        state, reason, veto = "SAUDAVEL", "rsi_momentum_saudavel", False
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
        "maximum": maximum,
    }
