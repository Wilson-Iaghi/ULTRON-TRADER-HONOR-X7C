"""Price Zones: suporte/resistencia por swings (isolado, paper)."""

execution_authority = False


def _swings(candles, window=3):
    highs, lows = [], []
    for i in range(window, len(candles) - window):
        h = float(candles[i][2]); l = float(candles[i][3])
        if all(h >= float(candles[j][2]) for j in range(i-window, i+window+1)):
            highs.append(h)
        if all(l <= float(candles[j][3]) for j in range(i-window, i+window+1)):
            lows.append(l)
    return highs, lows


def price_zones(candles, window=3, tolerance_pct=0.5):
    """Zonas S/R agrupadas de swings de candles fechados.

    candles: sequencia [ts, open, high, low, close, ...] fechados.
    Consultivo; rompimento nao libera entrada (Sentinel/Risk).
    """
    candles = list(candles or [])
    base = {"module": "price_zones", "paper_only": True,
            "execution_authority": False, "resistance": [],
            "support": [], "reason": "historico_insuficiente"}
    if len(candles) < 2 * window + 1:
        return base
    highs, lows = _swings(candles, window)

    def cluster(values):
        zones = []
        for v in sorted(values):
            if zones and abs(v - zones[-1]["level"]) / zones[-1]["level"] * 100 <= tolerance_pct:
                z = zones[-1]; z["touches"] += 1
                z["level"] = (z["level"] * (z["touches"] - 1) + v) / z["touches"]
            else:
                zones.append({"level": v, "touches": 1})
        return zones

    return {**base, "reason": "swings", "resistance": cluster(highs),
            "support": cluster(lows), "last_close": float(candles[-1][4])}
