import json, os, time, urllib.parse, urllib.request
from datetime import datetime, timezone

BASE = "https://api.binance.com"

def get_json(path, params=None):
    query = urllib.parse.urlencode(params or {})
    req = urllib.request.Request(
        BASE + path + ("?" + query if query else ""),
        headers={"User-Agent": "ULTRON-TRADER-Android/1.0"}
    )
    with urllib.request.urlopen(req, timeout=15) as response:
        return json.loads(response.read().decode("utf-8"))

def ema(values, period):
    alpha = 2.0 / (period + 1)
    out = []
    current = values[0]
    for value in values:
        current = alpha * value + (1-alpha) * current
        out.append(current)
    return out

def rsi(values, period=14):
    if len(values) < period + 1:
        return 50.0
    gains, losses = [], []
    for i in range(1, len(values)):
        diff = values[i] - values[i-1]
        gains.append(max(diff, 0))
        losses.append(max(-diff, 0))
    avg_gain = sum(gains[-period:]) / period
    avg_loss = sum(losses[-period:]) / period
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    return 100 - 100 / (1 + avg_gain / avg_loss)

def indicators(klines):
    # Ignore current unfinished candle.
    rows = klines[:-1]
    closes = [float(x[4]) for x in rows]
    highs = [float(x[2]) for x in rows]
    lows = [float(x[3]) for x in rows]
    volumes = [float(x[5]) for x in rows]
    if len(closes) < 60:
        raise ValueError("Histórico insuficiente")
    e9, e21 = ema(closes, 9), ema(closes, 21)
    macd_line = [a-b for a,b in zip(ema(closes,12), ema(closes,26))]
    macd_signal = ema(macd_line, 9)
    delta = [highs[i]-lows[i] for i in range(len(closes))]
    atr = sum(delta[-14:]) / 14
    avg20 = sum(volumes[-20:]) / 20
    r = rsi(closes)
    # ADX approximation based on directional movement and true range.
    plus, minus = 0.0, 0.0
    for i in range(-14, 0):
        up = highs[i] - highs[i-1]
        down = lows[i-1] - lows[i]
        plus += max(up, 0) if up > down else 0
        minus += max(down, 0) if down > up else 0
    tr_sum = sum(delta[-14:])
    pdi = 100 * plus / tr_sum if tr_sum else 0
    mdi = 100 * minus / tr_sum if tr_sum else 0
    adx_approx = 100 * abs(pdi-mdi)/(pdi+mdi) if pdi+mdi else 0
    mid = sum(closes[-20:]) / 20
    checks = [
        e9[-1] > e21[-1],
        50 < r < 70,
        macd_line[-1] > macd_signal[-1],
        adx_approx > 20,
        closes[-1] > mid,
        volumes[-1] > avg20
    ]
    return {
        "price": closes[-1], "atr": atr, "score": sum(checks),
        "buy": all(checks), "rsi": r, "ema9": e9[-1], "ema21": e21[-1]
    }

class UltronEngine:
    def __init__(self):
        self.initial = 50.0
        self.cash = 50.0
        self.position = None
        self.last_pepe_candle = None
        self.symbols_limit = 20
        self.min_volume = 5_000_000
        self.fee = 0.001
        self.slippage = 0.0005
        self.risk = 0.005
        self.day_start = 50.0
        self.day = datetime.now(timezone.utc).date().isoformat()

    def get_symbols(self):
        info = get_json("/api/v3/exchangeInfo")
        tickers = get_json("/api/v3/ticker/24hr")
        allowed = {}
        excluded = {"USDC","FDUSD","TUSD","USDP","DAI","USDE"}
        for item in info["symbols"]:
            base = item["baseAsset"]
            if (item["status"] == "TRADING" and item["quoteAsset"] == "USDT"
                and item.get("isSpotTradingAllowed", True)
                and base not in excluded
                and not base.endswith(("UP","DOWN","BULL","BEAR"))):
                allowed[item["symbol"]] = base
        ranked = []
        for t in tickers:
            sym = t["symbol"]
            if sym in allowed:
                qv = float(t["quoteVolume"])
                if qv >= self.min_volume:
                    ranked.append((qv, sym, float(t["priceChangePercent"])))
        ranked.sort(reverse=True)
        chosen = [x[1:] for x in ranked[:self.symbols_limit]]
        # Always include PEPE in analysis, even if it is outside the volume ranking.
        if not any(x[0] == "PEPEUSDT" for x in chosen):
            chosen.append(("PEPEUSDT", 0.0))
        return chosen

    def _paper_pepe(self, row, sig):
        price = sig["price"]
        candle_id = row[0]
        if self.last_pepe_candle == candle_id:
            return
        self.last_pepe_candle = candle_id
        if self.position:
            p = self.position
            exit_price = None
            reason = None
            if float(row[3]) <= p["stop"]:
                exit_price, reason = p["stop"], "STOP"
            elif float(row[2]) >= p["target"]:
                exit_price, reason = p["target"], "TARGET"
            if exit_price is not None:
                fill = exit_price * (1-self.slippage)
                proceeds = p["qty"] * fill
                self.cash += proceeds * (1-self.fee)
                self.position = None
                return "Posição fechada: " + reason
        if not self.position and sig["buy"]:
            equity = self.cash
            stop_distance = sig["atr"] * 1.5
            if stop_distance <= 0:
                return "Stop inválido"
            qty = min((equity*self.risk)/stop_distance,
                      self.cash/(price*(1+self.fee)))
            fill = price*(1+self.slippage)
            total = qty*fill*(1+self.fee)
            if qty > 0 and total <= self.cash:
                self.cash -= total
                stop = fill-stop_distance
                self.position = {"entry": fill, "qty": qty, "stop": stop,
                                 "target": fill+2*stop_distance}
                return "Compra PEPE simulada"
        return "Sem operação"

    def scan_once(self):
        symbols = self.get_symbols()
        results = []
        pepe = None
        for symbol, change in symbols:
            klines = get_json("/api/v3/klines", {
                "symbol": symbol, "interval": "5m", "limit": 100
            })
            sig = indicators(klines)
            tag = "COMPRA" if sig["buy"] else f'{sig["score"]}/6'
            results.append((symbol, sig["price"], change, tag))
            if symbol == "PEPEUSDT":
                pepe = (klines[-2], sig)
            time.sleep(0.12)
        trade_status = "Scanner atualizado"
        if pepe:
            trade_status = self._paper_pepe(pepe[0], pepe[1])
        pprice = pepe[1]["price"] if pepe else 0
        equity = self.cash + (self.position["qty"]*pprice if self.position else 0)
        lines = ["PAR             PREÇO              24H       SINAL"]
        for sym, price, change, tag in results:
            lines.append(f"{sym:12} {price:.8g}  {change:+.2f}%  {tag}")
        if self.position:
            lines.append("")
            lines.append(f"PEPE entrada: {self.position['entry']:.8g}")
            lines.append(f"Stop: {self.position['stop']:.8g}")
            lines.append(f"Alvo: {self.position['target']:.8g}")
        return {
            "cash": self.cash, "equity": equity,
            "pepe_price": f"{pprice:.8g} USDT",
            "pepe_signal": pepe[1]["score"].__str__()+"/6" if pepe else "Sem dados",
            "scanner": "\\n".join(lines),
            "status": trade_status + " • " + datetime.now().strftime("%H:%M:%S")
        }
