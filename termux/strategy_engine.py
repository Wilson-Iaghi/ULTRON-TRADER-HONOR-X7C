"""Motor educacional de estratégias de candles para paper trading.

Recebe candles OHLC já fechados: dicts com open, high, low, close.
Não envia ordens. Não busca dados por conta própria.
"""
from statistics import mean

WARMUP_CANDLES = 100  # warmup fixo: EMA recursiva estabiliza (faixa A9)
COST_ROUND_TRIP_PCT = 0.30  # taxa 0,1%/lado + slippage 0,05%/lado
MIN_STOP_COST_MULTIPLE = 3.0  # stop mínimo = 3x o custo round-trip (A5)

def _body(c):
    return abs(c["close"] - c["open"])

def _range(c):
    return max(c["high"] - c["low"], 1e-12)

def _bull(c):
    return c["close"] > c["open"]

def _bear(c):
    return c["close"] < c["open"]

def ema(values, period):
    if len(values) < period:
        return None
    alpha = 2 / (period + 1)
    value = mean(values[:period])
    for item in values[period:]:
        value = item * alpha + value * (1 - alpha)
    return value

def detect_patterns(candles):
    """Detecta padrões na última vela fechada e nas anteriores."""
    if len(candles) < 3:
        return []
    a, b, c = candles[-3], candles[-2], candles[-1]
    body = _body(c)
    span = _range(c)
    upper = c["high"] - max(c["open"], c["close"])
    lower = min(c["open"], c["close"]) - c["low"]
    patterns = []

    # Pin bar: sombra dominante e corpo relativamente pequeno.
    if body / span <= 0.35 and lower >= max(body * 2, span * 0.50) and upper <= span * 0.25:
        patterns.append("PIN_BAR_ALTA")
    if body / span <= 0.35 and upper >= max(body * 2, span * 0.50) and lower <= span * 0.25:
        patterns.append("PIN_BAR_BAIXA")

    # Engolfo: o corpo da vela atual cobre o corpo anterior.
    if _bear(b) and _bull(c) and c["open"] <= b["close"] and c["close"] >= b["open"]:
        patterns.append("ENGOLFO_ALTA")
    if _bull(b) and _bear(c) and c["open"] >= b["close"] and c["close"] <= b["open"]:
        patterns.append("ENGOLFO_BAIXA")

    # Inside bar: máxima e mínima dentro da vela-mãe.
    if c["high"] < b["high"] and c["low"] > b["low"]:
        patterns.append("INSIDE_BAR")

    # Falso rompimento simplificado da inside bar: candle anterior rompe a mãe
    # intraperíodo, mas fecha de volta dentro da faixa da vela-mãe.
    mother = a
    if b["high"] < mother["high"] and b["low"] > mother["low"]:
        if c["high"] > mother["high"] and c["close"] < mother["high"] and c["close"] > mother["low"]:
            patterns.append("FALSO_ROMPIMENTO_BAIXA")
        if c["low"] < mother["low"] and c["close"] > mother["low"] and c["close"] < mother["high"]:
            patterns.append("FALSO_ROMPIMENTO_ALTA")
    return patterns

def analyze(candles, higher_timeframe=None, balance=50.0, risk_pct=0.01,
            min_ema_sep_pct=0.2, atr_veto_factor=1.5, rr=1.5,
            cost_round_trip_pct=COST_ROUND_TRIP_PCT,
            min_stop_cost_multiple=MIN_STOP_COST_MULTIPLE,
            warmup=WARMUP_CANDLES):
    """min_ema_sep_pct/atr_veto_factor: filtros validados em backtest (ver relatório).
    Para reproduzir a configuração antiga: min_ema_sep_pct=0, atr_veto_factor=3.0,
    min_stop_cost_multiple=0, warmup=30."""
    if len(candles) < warmup:
        return {"signal":"AGUARDAR", "score":0, "buy_score":0, "sell_score":0,
                "trend":"LATERAL",
                "reasons":[f"Veto: warmup incompleto ({len(candles)}/{warmup} candles)."],
                "patterns":[], "risk_usdt":0.0, "execution":"PAPER_ONLY"}

    closes = [float(x["close"]) for x in candles]
    e8, e21 = ema(closes, 8), ema(closes, 21)
    trend = "ALTA" if e8 and e21 and e8 > e21 and closes[-1] > e21 else (
            "BAIXA" if e8 and e21 and e8 < e21 and closes[-1] < e21 else "LATERAL")
    patterns = detect_patterns(candles)
    last = candles[-1]
    recent = candles[-21:-1]
    support = min(x["low"] for x in recent)
    resistance = max(x["high"] for x in recent)
    price = closes[-1]
    tolerance = max((resistance-support)*0.08, price*0.001)
    near_support = abs(price-support) <= tolerance
    near_resistance = abs(price-resistance) <= tolerance

    bull_patterns = {"PIN_BAR_ALTA","ENGOLFO_ALTA","FALSO_ROMPIMENTO_ALTA"}
    bear_patterns = {"PIN_BAR_BAIXA","ENGOLFO_BAIXA","FALSO_ROMPIMENTO_BAIXA"}
    bull = bool(bull_patterns.intersection(patterns))
    bear = bool(bear_patterns.intersection(patterns))
    reasons = []
    score_buy = 0
    score_sell = 0

    if trend == "ALTA":
        score_buy += 2; reasons.append("Tendência de alta pelas EMAs 8/21.")
    elif trend == "BAIXA":
        score_sell += 2; reasons.append("Tendência de baixa pelas EMAs 8/21.")
    else:
        reasons.append("Sem tendência clara: tratar como mercado lateral.")

    if bull:
        score_buy += 2; reasons.append("Padrão de candle comprador identificado.")
    if bear:
        score_sell += 2; reasons.append("Padrão de candle vendedor identificado.")
    if near_support:
        score_buy += 1; reasons.append("Preço próximo do suporte recente.")
    if near_resistance:
        score_sell += 1; reasons.append("Preço próximo da resistência recente.")

    if higher_timeframe in ("ALTA","BAIXA"):
        if higher_timeframe == "ALTA":
            score_buy += 1
        else:
            score_sell += 1
        reasons.append("Confluência com a direção do período maior.")
    else:
        reasons.append("Período maior não informado; confirmação multi-timeframe pendente.")

    signal = "AGUARDAR"
    stop = None
    if score_buy >= 4 and score_buy > score_sell and trend != "BAIXA":
        signal = "COMPRA_SIMULADA"
        stop = min(last["low"], support)
    elif score_sell >= 4 and score_sell > score_buy and trend != "ALTA":
        signal = "VENDA_SIMULADA"
        stop = max(last["high"], resistance)

    ema_sep_pct = abs(e8-e21)/price*100 if e8 and e21 and price else 0.0
    _atr = atr(candles, 14)
    _base = atr(candles[:-14], 14) if len(candles) > 30 else None
    atr_ratio = _atr/_base if _atr and _base else 1.0
    if signal != "AGUARDAR" and ema_sep_pct < min_ema_sep_pct:
        signal = "AGUARDAR"; stop = None
        reasons.append(f"Veto: EMAs muito juntas ({ema_sep_pct:.2f}% < {min_ema_sep_pct:.2f}%), tendência fraca.")
    if signal != "AGUARDAR" and atr_ratio > atr_veto_factor:
        signal = "AGUARDAR"; stop = None
        reasons.append(f"Veto: volatilidade anormal (ATR {atr_ratio:.1f}x o normal).")
    stop_dist_pct = abs(price-stop)/price*100 if stop is not None and price else None
    cost_r = (cost_round_trip_pct/stop_dist_pct) if stop_dist_pct else None
    if signal != "AGUARDAR" and stop_dist_pct is not None and \
            stop_dist_pct < min_stop_cost_multiple * cost_round_trip_pct:
        reasons.append(
            f"Veto: stop curto demais ({stop_dist_pct:.2f}% < "
            f"{min_stop_cost_multiple:.0f}x custo de {cost_round_trip_pct:.2f}%; "
            f"custo ≈ {cost_r:.2f}R).")
        signal = "AGUARDAR"; stop = None
    risk_usdt = max(0.0, float(balance)) * min(max(float(risk_pct), 0), 0.01)
    distance = abs(price-stop) if stop is not None else 0
    quantity = risk_usdt / distance if distance > 0 else 0
    return {
        "signal":signal, "score":max(score_buy,score_sell),
        "buy_score":score_buy, "sell_score":score_sell,
        "trend":trend, "patterns":patterns, "support":support,
        "resistance":resistance, "entry_reference":price,
        "stop_reference":stop,
        "target_reference": (price + (rr*abs(price-stop) if signal=="COMPRA_SIMULADA" else -rr*abs(price-stop))) if stop is not None else None,
        "ema_sep_pct":round(ema_sep_pct,3), "atr_ratio":round(atr_ratio,2),
        "stop_dist_pct":round(stop_dist_pct,3) if stop_dist_pct is not None else None,
        "cost_r":round(cost_r,3) if cost_r is not None else None,
        "risk_usdt":risk_usdt,
        "estimated_quantity":quantity, "reasons":reasons,
        "execution":"PAPER_ONLY"
    }

def atr(candles, period=14):
    if len(candles) < period + 1:
        return None
    trs = []
    for prev, cur in zip(candles[-period-1:-1], candles[-period:]):
        trs.append(max(cur["high"]-cur["low"], abs(cur["high"]-prev["close"]), abs(cur["low"]-prev["close"])))
    return mean(trs)

def volatility_veto(candles, factor=3.0):
    """True se ATR recente está extremo vs. histórico (evitar operar no caos)."""
    if len(candles) < 60:
        return False
    recent = atr(candles, 14)
    baseline = atr(candles[:-14], 14)
    return bool(recent and baseline and recent > baseline * factor)
