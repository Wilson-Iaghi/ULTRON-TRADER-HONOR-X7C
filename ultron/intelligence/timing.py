"""Market Timing: so candle fechado e fresco (isolado, paper)."""

execution_authority = False


def closed_candle_status(candles, now_ms, interval_ms=900000,
                         max_age_intervals=2):
    """Valida ultimo candle fechado/fresco; aberto ou velho = VETO."""
    candles = list(candles or [])
    base = {"module": "market_timing", "paper_only": True,
            "execution_authority": False, "veto": True,
            "reason": "sem_candles"}
    if not candles:
        return base
    last_open = int(candles[-1][0])
    close_ms = last_open + int(interval_ms)
    if close_ms > int(now_ms):
        return {**base, "reason": "candle_aberto", "close_ms": close_ms}
    if int(now_ms) - close_ms > max_age_intervals * int(interval_ms):
        return {**base, "reason": "dado_obsoleto", "close_ms": close_ms}
    return {**base, "veto": False, "reason": "candle_fechado_fresco",
            "close_ms": close_ms}
