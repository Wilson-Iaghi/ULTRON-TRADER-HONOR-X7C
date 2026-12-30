#!/usr/bin/env python3
"""LEGADO — NÃO valida o motor vivo A/B (outra estratégia: long/short,
15m, risco 1%). Para o motor vivo use ../backtest_ab.py (Etapa 3).
Backtest honesto (SIMULAÇÃO): sem ordens reais, sem chaves.

Modelo: sinal no fechamento, entrada na abertura do próximo candle, stop do
motor, alvo RR 1,5, saída por tempo após 24 candles, stop antes do alvo no
mesmo candle (conservador), taxa 0,1%/lado + slippage 0,05%/lado, risco 1%
do saldo/trade, nocional máximo 1x o saldo, sem sobreposição no mesmo par.
Contexto 1h alinhado sem olhar o futuro. Divisão 60% treino / 40% teste.

Uso: python backtest.py BTCUSDT 15m 9000   |   python backtest.py --todos
Resultado passado não garante futuro; a estratégia pode seguir negativa.
"""
import sys, json, time, bisect, math, statistics, urllib.request, urllib.parse
from collections import defaultdict
from strategy_engine import analyze, ema

FEE = 0.001; SLIP = 0.0005; HOLD = 24; RR = 1.5
SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "PEPEUSDT"]
ANTES = dict(min_ema_sep_pct=0.0, atr_veto_factor=3.0, min_stop_cost_multiple=0.0, warmup=30)
DEPOIS = dict(min_ema_sep_pct=0.2, atr_veto_factor=1.5)


def klines(symbol, interval, total=9000):
    out, end = [], None
    while len(out) < total:
        p = {"symbol": symbol, "interval": interval, "limit": 1000}
        if end:
            p["endTime"] = end
        q = urllib.parse.urlencode(p)
        req = urllib.request.Request("https://data-api.binance.vision/api/v3/klines?" + q,
                                     headers={"User-Agent": "UltronPaper/1.0"})
        rows = json.load(urllib.request.urlopen(req, timeout=20))
        if not rows:
            break
        out = rows + out; end = rows[0][0] - 1
        if len(rows) < 1000:
            break
        time.sleep(0.15)
    now = int(time.time() * 1000)
    return [{"t": int(r[0]), "open": float(r[1]), "high": float(r[2]),
             "low": float(r[3]), "close": float(r[4])}
            for r in out[-total:] if int(r[6]) < now]


def htf_series(candles_1h):
    closes = [x["close"] for x in candles_1h]; out = []
    for i, x in enumerate(candles_1h):
        if i < 30:
            out.append((x["t"] + 3600000, "LATERAL")); continue
        e8, e21 = ema(closes[:i + 1], 8), ema(closes[:i + 1], 21)
        tr = "ALTA" if e8 > e21 and closes[i] > e21 else (
            "BAIXA" if e8 < e21 and closes[i] < e21 else "LATERAL")
        out.append((x["t"] + 3600000, tr))
    return out


_DATA_CACHE = {}


def collect(symbol, interval, total, cfg, cost_mult=1.0):
    key = (symbol, interval, total)
    if key not in _DATA_CACHE:  # stress/ANTES/DEPOIS reusam os mesmos dados
        _DATA_CACHE[key] = (klines(symbol, interval, total),
                            htf_series(klines(symbol, "1h", 3000)))
    c, ht = _DATA_CACHE[key]
    htimes = [x[0] for x in ht]
    step = 300000 if interval == "5m" else 900000
    trades, busy_until = [], -1
    for i in range(100, len(c) - HOLD - 1):  # warmup fixo (A9)
        if i <= busy_until:
            continue
        j = bisect.bisect_right(htimes, c[i]["t"] + step) - 1
        r = analyze(c[max(0, i - 249):i + 1],
                    higher_timeframe=ht[j][1] if j >= 0 else None, balance=50, **cfg)
        if r["signal"] == "AGUARDAR" or not r["stop_reference"]:
            continue
        d = 1 if r["signal"].startswith("COMPRA") else -1
        entry = c[i + 1]["open"] * (1 + SLIP * cost_mult * d); stop = r["stop_reference"]
        dist = abs(entry - stop)
        if dist <= 0 or (d == 1 and stop >= entry) or (d == -1 and stop <= entry):
            continue
        lev = min(entry / dist, 100.0); target = entry + d * RR * dist
        exitp, ex = None, i + HOLD
        mae = mfe = 0.0
        for k in range(i + 1, i + 1 + HOLD):
            fav = d * ((c[k]["high"] if d == 1 else c[k]["low"]) - entry) / dist
            adv = d * ((c[k]["low"] if d == 1 else c[k]["high"]) - entry) / dist
            mfe = max(mfe, fav); mae = min(mae, adv)
            # A4 conservador: stop antes do alvo; gap sai pior que o stop
            if (c[k]["low"] <= stop if d == 1 else c[k]["high"] >= stop):
                raw = min(stop, c[k]["open"]) if d == 1 else max(stop, c[k]["open"])
                exitp, ex = raw * (1 - SLIP * cost_mult * d), k; break
            if (c[k]["high"] >= target if d == 1 else c[k]["low"] <= target):
                exitp, ex = target * (1 - SLIP * cost_mult * d), k; break
        if exitp is None:
            exitp = c[i + HOLD]["close"] * (1 - SLIP * cost_mult * d)
        gross = d * (exitp - entry) / dist
        cost_r = 2 * FEE * cost_mult * lev * (lev / (entry / dist))
        r_net = gross * (lev / (entry / dist)) - cost_r
        trades.append({"t": c[i]["t"], "i": i, "n": len(c), "R": r_net,
                       "gross_R": gross * (lev / (entry / dist)), "cost_R": cost_r,
                       "mae_R": mae, "mfe_R": mfe, "trend": r.get("trend"),
                       "exit_t": c[ex]["t"], "symbol": symbol, "iv": interval})
        busy_until = ex
    return trades


def _sharpe_sortino(vals):
    if len(vals) < 2 or statistics.pstdev(vals) == 0:
        return 0.0, 0.0
    mu = statistics.mean(vals)
    sharpe = mu / statistics.pstdev(vals) * math.sqrt(len(vals))
    downside = [min(0.0, v) for v in vals]
    dd = math.sqrt(statistics.mean([x * x for x in downside])) if downside else 0
    sortino = mu / dd * math.sqrt(len(vals)) if dd else 0.0
    return sharpe, sortino


def summarize(trades, label):
    """A2: métricas completas, não só acerto e saldo."""
    if not trades:
        return f"{label}: sem trades"
    ordered = sorted(trades, key=lambda x: x["t"])
    eq = peak = 50.0; dd = 0.0; dd_dur = cur_dur = 0
    for t in ordered:
        eq *= 1 + 0.01 * t["R"]
        if eq >= peak:
            peak = eq; cur_dur = 0
        else:
            cur_dur += 1; dd_dur = max(dd_dur, cur_dur)
        dd = max(dd, (peak - eq) / peak)
    vals = [t["R"] for t in trades]
    wins = [v for v in vals if v > 0]; losses = [v for v in vals if v <= 0]
    pf = (sum(wins) / abs(sum(losses))) if losses and sum(losses) else float("inf")
    sharpe, sortino = _sharpe_sortino(vals)
    cost = sum(t.get("cost_R", 0) for t in trades)
    mae = statistics.mean([t.get("mae_R", 0) for t in trades])
    mfe = statistics.mean([t.get("mfe_R", 0) for t in trades])
    return (f"{label}: n={len(vals)} acerto={len(wins)/len(vals)*100:.1f}% "
            f"expectancy={statistics.mean(vals):+.3f}R somaR={sum(vals):+.1f} "
            f"PF={pf:.2f} sharpe~{sharpe:.2f} sortino~{sortino:.2f} "
            f"saldo_final={eq:.2f} DDmax={dd*100:.1f}% DDdur={dd_dur}trades "
            f"custo_total={cost:.1f}R MAEmed={mae:.2f}R MFEmed={mfe:.2f}R")


def breakdowns(trades, label):
    """A2: quebras por par, mês e regime/tendência."""
    if not trades:
        return []
    lines = []
    for key, name in (("symbol", "par"), ("trend", "regime")):
        groups = defaultdict(list)
        for t in trades:
            groups[t.get(key) or "?"].append(t)
        for k in sorted(groups):
            lines.append("  " + summarize(groups[k], f"{label} [{name}={k}]"))
    months = defaultdict(list)
    for t in trades:
        months[time.strftime("%Y-%m", time.gmtime(t["t"] / 1000))].append(t)
    for k in sorted(months):
        lines.append("  " + summarize(months[k], f"{label} [mês={k}]"))
    return lines


def breakeven_cost_mult(trades):
    """A3: multiplicador de custo em que o resultado zera (aprox. linear)."""
    gross = sum(t.get("gross_R", t["R"]) for t in trades)
    cost = sum(t.get("cost_R", 0) for t in trades)
    return (gross / cost) if cost > 0 else None


def portfolio(trades, label):
    chosen, busy = [], -1
    for t in sorted(trades, key=lambda x: x["t"]):
        if t["t"] <= busy:
            continue
        chosen.append(t); busy = t["exit_t"]
    return summarize(chosen, label + " [carteira 1 posição]")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--todos":
        antes, depois = [], []
        for s in SYMBOLS:
            antes += collect(s, "5m", 9000, ANTES)
            depois += collect(s, "15m", 9000, DEPOIS)
            print(s, "ok", flush=True)
        for nome, tr in [("ANTES 5m", antes), ("DEPOIS 15m+EMA0,2%+ATR1,5+custo", depois)]:
            print(summarize(tr, nome)); print(portfolio(tr, nome))
            for line in breakdowns(tr, nome):
                print(line)
            be = breakeven_cost_mult(tr)
            print(f"  breakeven de custo: {be:.2f}x" if be is not None else
                  "  breakeven de custo: n/d")
    else:
        s = sys.argv[1] if len(sys.argv) > 1 else "BTCUSDT"
        iv = sys.argv[2] if len(sys.argv) > 2 else "15m"
        total = int(sys.argv[3]) if len(sys.argv) > 3 else 9000
        for nome, cfg in [("ANTES", ANTES), ("DEPOIS", DEPOIS)]:
            tr = collect(s, iv, total, cfg)
            print(summarize(tr, f"{s} {iv} {nome} tudo"))
            print(summarize([t for t in tr if t["i"] < t["n"] * 0.6], f"{s} {iv} {nome} treino60%"))
            print(summarize([t for t in tr if t["i"] >= t["n"] * 0.6], f"{s} {iv} {nome} teste40%"))
            for line in breakdowns(tr, f"{s} {iv} {nome}"):
                print(line)
            be = breakeven_cost_mult(tr)
            print(f"  breakeven de custo: {be:.2f}x" if be is not None else
                  "  breakeven de custo: n/d")
        # A3: stress de custos na config atual
        for mult in (1.0, 2.0, 3.0):
            tr = collect(s, iv, total, DEPOIS, cost_mult=mult)
            print(summarize(tr, f"{s} {iv} DEPOIS custo {mult:.0f}x"))
