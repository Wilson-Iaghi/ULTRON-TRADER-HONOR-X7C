#!/usr/bin/env python3
"""ULTRON TRADER — servidor local Termux (SIMULAÇÃO / paper trading).

Somente leitura de dados públicos da Binance. Sem chaves de API,
sem ordens reais, sem promessa de lucro. Apenas biblioteca padrão.
Uso: python ultron_server.py  -> http://127.0.0.1:8765
"""
import json, time, urllib.request, urllib.parse, threading, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from strategy_engine import analyze, ema

SYMBOLS = ["PEPEUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT"]
STATE = {"running": True, "balance": 50.0, "pnl": 0.0, "trades": [], "markets": {}, "updated": None, "error": None,
         "position": None, "daily_pnl": 0.0, "daily_date": None, "consecutive_stops": 0, "cooldown_until": 0,
         "locked": False, "journal": []}
DAILY_LOSS_LIMIT = -1.50
RISK_PCT = 0.005          # 0,5%/trade (backtest: metade do drawdown vs 1%)
TIMEFRAME = "15m"         # 15m venceu 5m no treino e no teste
HOLD_SEC = 24 * 900       # saída por tempo: 24 candles de 15m = 6h
FEE = 0.001               # taxa simulada por lado   # trava: -3% do saldo inicial de 50
COOLDOWN_SEC = 1800        # 30 min após 2 stops seguidos
LOCK = threading.Lock()
JOURNAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diario_simulacao.json")

def klines(symbol, interval, limit=250):
    q = urllib.parse.urlencode({"symbol": symbol, "interval": interval, "limit": limit})
    req = urllib.request.Request("https://data-api.binance.vision/api/v3/klines?" + q,
                                 headers={"Accept": "application/json", "User-Agent": "UltronPaper/1.0"})
    with urllib.request.urlopen(req, timeout=12) as r:
        rows = json.load(r)
    now_ms = int(time.time() * 1000)
    return [{"t": int(x[0]), "open": float(x[1]), "high": float(x[2]), "low": float(x[3]),
             "close": float(x[4]), "volume": float(x[5])}
            for x in rows if int(x[6]) < now_ms]  # só candles fechados

def trend_1h(symbol):
    c = klines(symbol, "1h", 60)
    closes = [x["close"] for x in c]
    e8, e21 = ema(closes, 8), ema(closes, 21)
    if e8 and e21:
        return "ALTA" if e8 > e21 and closes[-1] > e21 else ("BAIXA" if e8 < e21 and closes[-1] < e21 else "LATERAL")
    return None

def journal(entry):
    entry["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
    with LOCK:
        STATE["journal"] = (STATE["journal"] + [entry])[-100:]
    try:
        old = json.load(open(JOURNAL)) if os.path.exists(JOURNAL) else []
    except Exception:
        old = []
    json.dump((old + [entry])[-500:], open(JOURNAL, "w"), ensure_ascii=False, indent=1)

def risk_gate():
    today = time.strftime("%Y-%m-%d")
    with LOCK:
        if STATE["daily_date"] != today:
            STATE["daily_date"] = today; STATE["daily_pnl"] = 0.0; STATE["locked"] = False
        if STATE["daily_pnl"] <= DAILY_LOSS_LIMIT:
            STATE["locked"] = True
        return STATE["locked"], time.time() < STATE["cooldown_until"]

def check_position(symbol, candles):
    """Fecha a posição simulada por stop/alvo/tempo e atualiza saldo/travas."""
    with LOCK:
        pos = STATE["position"]
    if not pos or pos["symbol"] != symbol or not candles:
        return
    last = candles[-1]; d = 1 if pos["signal"].startswith("COMPRA") else -1
    exitp = reason = None
    if d == 1 and last["low"] <= pos["stop"]:
        exitp, reason = pos["stop"], "stop"
    elif d == -1 and last["high"] >= pos["stop"]:
        exitp, reason = pos["stop"], "stop"
    elif d == 1 and last["high"] >= pos["target"]:
        exitp, reason = pos["target"], "alvo"
    elif d == -1 and last["low"] <= pos["target"]:
        exitp, reason = pos["target"], "alvo"
    elif time.time() - pos["opened_at"] >= HOLD_SEC:
        exitp, reason = last["close"], "tempo"
    if exitp is None:
        return
    pnl = d * (exitp - pos["entry"]) * pos["qty"] - 2 * FEE * pos["entry"] * pos["qty"]
    with LOCK:
        STATE["position"] = None
        STATE["balance"] += pnl; STATE["pnl"] += pnl; STATE["daily_pnl"] += pnl
        STATE["trades"] = (STATE["trades"] + [{**pos, "exit": exitp, "pnl": round(pnl, 4),
                                                "reason": reason}])[-100:]
        if reason == "stop":
            STATE["consecutive_stops"] += 1
            if STATE["consecutive_stops"] >= 2:
                STATE["cooldown_until"] = time.time() + COOLDOWN_SEC
                STATE["consecutive_stops"] = 0
        else:
            STATE["consecutive_stops"] = 0
    journal({"symbol": symbol, "close_reason": reason, "exit": exitp, "pnl": round(pnl, 4)})

def loop():
    while True:
        if STATE["running"]:
            try:
                for s in SYMBOLS:
                    c = klines(s, TIMEFRAME)
                    check_position(s, c)
                    res = analyze(c, higher_timeframe=trend_1h(s), balance=STATE["balance"], risk_pct=RISK_PCT)
                    res["price"] = c[-1]["close"] if c else None
                    locked, cooling = risk_gate()
                    if locked or cooling:
                        res["signal"] = "AGUARDAR"
                        res["reasons"] = res.get("reasons", []) + ["Trava de risco ativa (perda diária ou cooldown)."]
                    with LOCK:
                        STATE["markets"][s] = res
                        has_pos = STATE["position"] is not None
                    sig_key = (s, c[-1]["t"]) if c else None
                    if (res["signal"] in ("COMPRA_SIMULADA", "VENDA_SIMULADA") and not has_pos
                            and STATE.get("last_signal_key") != sig_key
                            and res.get("stop_reference") and res.get("target_reference")):
                        dist = abs(res["price"] - res["stop_reference"])
                        qty = min(res["risk_usdt"] / dist, STATE["balance"] / res["price"]) if dist > 0 else 0
                        with LOCK:
                            STATE["last_signal_key"] = sig_key
                            STATE["position"] = {"symbol": s, "signal": res["signal"],
                                                 "entry": res["price"], "stop": res["stop_reference"],
                                                 "target": res["target_reference"], "qty": qty,
                                                 "opened_at": time.time()}
                        journal({"symbol": s, "signal": res["signal"], "score": res["score"],
                                 "patterns": res["patterns"], "price": res["price"], "reasons": res["reasons"]})
                with LOCK:
                    STATE["updated"] = time.strftime("%H:%M:%S"); STATE["error"] = None
            except Exception as e:  # rede fora etc: registra e tenta de novo
                with LOCK:
                    STATE["error"] = str(e)
        time.sleep(60)

PAGE = """<!doctype html><html lang=pt-BR><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>ULTRON TRADER — Simulação</title>
<body style="font-family:sans-serif;background:#0b1020;color:#e8ecf6;padding:16px">
<h2>🤖 ULTRON TRADER</h2><p>PAPER TRADING · dados públicos Binance · nenhuma ordem real</p>
<p id=info>Carregando…</p><div id=m></div>
<button onclick="fetch('/toggle',{method:'POST'}).then(load)">Iniciar/Pausar</button>
<script>
async function load(){let d=await(await fetch('/api')).json();
info.textContent='Saldo simulado: '+d.balance.toFixed(2)+' USDT · PnL do dia: '+(d.daily_pnl||0).toFixed(2)+(d.locked?' · 🔒 TRAVA DE PERDA DIÁRIA':'')+' · Posição: '+(d.position?d.position.symbol+' '+d.position.signal:'nenhuma')+' · Atualizado: '+(d.updated||'-')+(d.error?' · Erro: '+d.error:'');
m.innerHTML=Object.entries(d.markets).map(([s,r])=>`<div style="background:#151c33;border-radius:12px;padding:12px;margin:10px 0">
<b>${s}</b> — ${r.price??'-'}<br>Sinal: <b>${r.signal}</b> · Tendência: ${r.trend} · Score: ${r.score}<br>
Padrões: ${(r.patterns||[]).join(', ')||'nenhum'}<br><small>${(r.reasons||[]).join(' ')}</small></div>`).join('')||'Aguardando primeira análise…'}
load();setInterval(load,30000)</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api":
            with LOCK: body = json.dumps(STATE).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json")
        else:
            body = PAGE.encode()
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_POST(self):
        if self.path == "/toggle":
            with LOCK: STATE["running"] = not STATE["running"]
        self.send_response(200); self.end_headers(); self.wfile.write(b"ok")
    def log_message(self, *a): pass

if __name__ == "__main__":
    threading.Thread(target=loop, daemon=True).start()
    print("ULTRON (simulação) em http://127.0.0.1:8765 — Ctrl+C para parar")
    ThreadingHTTPServer(("127.0.0.1", 8765), H).serve_forever()
