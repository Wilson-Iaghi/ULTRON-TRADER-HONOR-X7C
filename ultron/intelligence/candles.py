"""Candle Intelligence: desequilibrio/doji (isolado, paper).

Experimento estatistico inspirado no conceito MHI, sem reproduzir
a estrategia original, sem binarias e sem martingale.
"""

execution_authority = False


def candle_imbalance(candles, lookback=3, doji_body_ratio=0.1):
    """Cor minoritaria das ultimas N velas fechadas + veto doji.

    candles fechados [ts, open, high, low, close, ...]. Retorna
    vies consultivo; doji/corpo pequeno na ultima vela = VETO.
    """
    candles = list(candles or [])
    base = {"module": "candle_intelligence", "paper_only": True,
            "execution_authority": False, "bias": "NEUTRO",
            "veto": True, "reason": "historico_insuficiente"}
    if len(candles) < lookback:
        return base
    recent = candles[-lookback:]
    ups = sum(1 for c in recent if float(c[4]) > float(c[1]))
    downs = sum(1 for c in recent if float(c[4]) < float(c[1]))
    last = candles[-1]
    rng = float(last[2]) - float(last[3])
    body = abs(float(last[4]) - float(last[1]))
    if rng <= 0 or body / rng <= doji_body_ratio:
        return {**base, "reason": "doji_ou_corpo_pequeno",
                "ups": ups, "downs": downs}
    if ups == downs:
        return {**base, "reason": "equilibrio", "ups": ups, "downs": downs}
    bias = "BAIXA" if ups > downs else "ALTA"  # minoritaria
    return {**base, "bias": bias, "veto": False,
            "reason": "desequilibrio_minoritario",
            "ups": ups, "downs": downs}
