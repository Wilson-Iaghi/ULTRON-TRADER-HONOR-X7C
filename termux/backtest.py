#!/usr/bin/env python3
"""Backtest honesto (SIMULAÇÃO): sem ordens reais, sem chaves.

Modelo: sinal no fechamento, entrada na abertura do próximo candle, stop do
motor, alvo RR 1,5, saída por tempo após 24 candles, stop antes do alvo no
mesmo candle (conservador), taxa 0,1%/lado + slippage 0,05%/lado, risco 1%
do saldo/trade, nocional máximo 1x o saldo, sem sobreposição no mesmo par.
Contexto 1h alinhado sem olhar o futuro. Divisão 60% treino / 40% teste.

Uso: python backtest.py BTCUSDT 15m 9000   |   python backtest.py --todos
Resultado passado não garante futuro; a estratégia pode seguir negativa.
"""
import sys, json, time, bisect, statistics, urllib.request, urllib.parse
from strategy_engine import analyze, ema

FEE = 0.001; SLIP = 0.0005; HOLD = 24; RR = 1.5
SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "PEPEUSDT"]
ANTES = dict(min_ema_sep_pct=0.0, atr_veto_factor=3.0)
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


def collect(symbol, interval, total, cfg):
    c = klines(symbol, interval, total)
    ht = htf_series(klines(symbol, "1h", 3000)); htimes = [x[0] for x in ht]
    step = 300000 if interval == "5m" else 900000
    trades, busy_until = [], -1
    for i in range(60, len(c) - HOLD - 1):
        if i <= busy_until:
            continue
        j = bisect.bisect_right(htimes, c[i]["t"] + step) - 1
        r = analyze(c[max(0, i - 249):i + 1],
                    higher_timeframe=ht[j][1] if j >= 0 else None, balance=50, **cfg)
        if r["signal"] == "AGUARDAR" or not r["stop_reference"]:
            continue
        d = 1 if r["signal"].startswith("COMPRA") else -1
        entry = c[i + 1]["open"] * (1 + SLIP * d); stop = r["stop_reference"]
        dist = abs(entry - stop)
        if dist <= 0 or (d == 1 and stop >= entry) or (d == -1 and stop <= entry):
            continue
        lev = min(entry / dist, 100.0); target = entry + d * RR * dist
        exitp, ex = None, i + HOLD
        for k in range(i + 1, i + 1 + HOLD):
            if (c[k]["low"] <= stop if d == 1 else c[k]["high"] >= stop):
                exitp, ex = stop * (1 - SLIP * d), k; break
            if (c[k]["high"] >= target if d == 1 else c[k]["low"] <= target):
                exitp, ex = target * (1 - SLIP * d), k; break
        if exitp is None:
            exitp = c[i + HOLD]["close"] * (1 - SLIP * d)
        gross = d * (exitp - entry) / dist
        r_net = (gross - 2 * FEE * lev) * (lev / (entry / dist))
        trades.append({"t": c[i]["t"], "i": i, "n": len(c), "R": r_net,
                       "exit_t": c[ex]["t"], "symbol": symbol, "iv": interval})
        busy_until = ex
    return trades


def summarize(trades, label):
    if not trades:
        return f"{label}: sem trades"
    eq = peak = 50.0; dd = 0.0
    for t in sorted(trades, key=lambda x: x["t"]):
        eq *= 1 + 0.01 * t["R"]; peak = max(peak, eq); dd = max(dd, (peak - eq) / peak)
    vals = [t["R"] for t in trades]
    return (f"{label}: n={len(vals)} acerto={sum(1 for v in vals if v > 0)/len(vals)*100:.1f}% "
            f"avgR={statistics.mean(vals):+.3f} somaR={sum(vals):+.1f} "
            f"saldo_final={eq:.2f} drawdown_max={dd*100:.1f}%")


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
        for nome, tr in [("ANTES 5m", antes), ("DEPOIS 15m+EMA0,2%+ATR1,5", depois)]:
            print(summarize(tr, nome)); print(portfolio(tr, nome))
    else:
        s = sys.argv[1] if len(sys.argv) > 1 else "BTCUSDT"
        iv = sys.argv[2] if len(sys.argv) > 2 else "15m"
        total = int(sys.argv[3]) if len(sys.argv) > 3 else 9000
        for nome, cfg in [("ANTES", ANTES), ("DEPOIS", DEPOIS)]:
            tr = collect(s, iv, total, cfg)
            print(summarize(tr, f"{s} {iv} {nome} tudo"))
            print(summarize([t for t in tr if t["i"] < t["n"] * 0.6], f"{s} {iv} {nome} treino60%"))
            print(summarize([t for t in tr if t["i"] >= t["n"] * 0.6], f"{s} {iv} {nome} teste40%"))
