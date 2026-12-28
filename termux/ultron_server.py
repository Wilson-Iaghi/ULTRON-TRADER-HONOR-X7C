#!/usr/bin/env python3
"""ULTRON TRADER — servidor local Termux (SIMULAÇÃO / paper trading).

Somente leitura de dados públicos da Binance. Sem chaves de API,
sem ordens reais, sem promessa de lucro. Apenas biblioteca padrão.
Uso: python ultron_server.py  -> http://127.0.0.1:8765

Backend:
- busca as 5 moedas em paralelo, com retry e host reserva da Binance;
- falha em uma moeda não derruba o ciclo das outras;
- saldo, PnL, posição e diário sobrevivem a reiniciar o servidor
  (estado_simulacao.json, gravado de forma atômica);
- /api para o painel e /health para conferir se está vivo.
"""
import copy
import json
import random
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from strategy_engine import analyze, ema

SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "PEPEUSDT"]
HOSTS = ["https://data-api.binance.vision", "https://api.binance.com"]
PORT = int(os.environ.get("ULTRON_PORT", "8765"))
CYCLE_SEC = 60
REQUEST_TIMEOUT = 6

STATE = {
    "running": True, "balance": 50.0, "pnl": 0.0, "trades": [], "markets": {},
    "updated": None, "error": None, "errors": {}, "position": None,
    "daily_pnl": 0.0, "daily_date": None, "consecutive_stops": 0,
    "cooldown_until": 0, "locked": False, "journal": [],
    "last_signal_key": None, "cycle_sec": None, "cycles": 0,
    "peak_balance": 50.0, "trades_today": 0, "trades_date": None,
    "weekly_pnl": 0.0, "weekly_key": None, "pair_blocks": {},
    "protections": [], "kill_switch": False, "heartbeat": None,
    "data_issues": {}, "vetoes": 0,
}
DAILY_LOSS_LIMIT = -1.50   # trava: -3% do saldo inicial de 50
RISK_PCT = 0.005           # 0,5%/trade (backtest: metade do drawdown vs 1%)
TIMEFRAME = "15m"          # 15m venceu 5m no treino e no teste
HOLD_SEC = 24 * 900        # saída por tempo: 24 candles de 15m = 6h
FEE = 0.001                # taxa simulada por lado
COOLDOWN_SEC = 1800        # 30 min após 2 stops seguidos
# Faixa A6: proteções adicionais (inspiradas no Freqtrade, sem copiar código)
MAX_TRADES_DAY = 3
WEEKLY_LOSS_LIMIT = -4.50  # 3x a trava diária
MAX_DRAWDOWN_PCT = 10.0    # pausa novas entradas se cair 10% do pico
PAIR_BLOCK_SEC = 86400     # par bloqueado 24h após 2 stops nele
LOCK = threading.Lock()
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
JOURNAL = os.path.join(BASE_DIR, "diario_simulacao.json")
STATE_FILE = os.path.join(BASE_DIR, "estado_simulacao.json")
PERSIST_KEYS = ("balance", "pnl", "trades", "position", "daily_pnl", "daily_date",
                "consecutive_stops", "cooldown_until", "locked", "journal",
                "last_signal_key", "peak_balance", "trades_today", "trades_date",
                "weekly_pnl", "weekly_key", "pair_blocks", "vetoes")
STOP_FILE = os.path.join(BASE_DIR, "STOP")  # A7: kill switch de arquivo
_TREND_CACHE = {}  # A10: cache da tendência 1h até fechar o candle da hora
_VETO_SEEN = set()  # A8: um registro por sinal vetado/candle


def log(msg):
    print(time.strftime("[%H:%M:%S]"), msg, flush=True)


def atomic_write_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def save_state():
    """Persiste saldo/posição/diário para sobreviver a reiniciar o servidor."""
    with LOCK:
        data = {k: copy.deepcopy(STATE[k]) for k in PERSIST_KEYS}
    try:
        atomic_write_json(STATE_FILE, data)
    except OSError as e:
        log(f"aviso: não consegui salvar o estado: {e}")


def load_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return False
    if not isinstance(data, dict):
        return False
    with LOCK:
        for k in PERSIST_KEYS:
            if k in data:
                STATE[k] = data[k]
        if isinstance(STATE.get("last_signal_key"), list):
            STATE["last_signal_key"] = tuple(STATE["last_signal_key"])
    log(f"estado restaurado: saldo {STATE['balance']:.2f} USDT, "
        f"posição {STATE['position']['symbol'] if STATE['position'] else 'nenhuma'}")
    return True


def fetch_klines_raw(symbol, interval, limit):
    """Busca candles com retry: host principal 2x, reserva 1x."""
    q = urllib.parse.urlencode({"symbol": symbol, "interval": interval, "limit": limit})
    attempts = [(HOSTS[0], 0), (HOSTS[0], 0.7), (HOSTS[1], 0.7)]
    last_error = None
    for host, wait in attempts:
        if wait:
            time.sleep(wait + random.uniform(0, 0.3))
        req = urllib.request.Request(
            host + "/api/v3/klines?" + q,
            headers={"Accept": "application/json", "User-Agent": "UltronPaper/1.1"})
        try:
            with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as r:
                rows = json.load(r)
            if not isinstance(rows, list) or not rows:
                raise ValueError("resposta vazia da Binance")
            return rows
        except Exception as e:  # timeout, DNS, SSL, HTTP, JSON inválido
            last_error = e
    raise last_error


def klines(symbol, interval, limit=250):
    rows = fetch_klines_raw(symbol, interval, limit)
    now_ms = int(time.time() * 1000)
    return [{"t": int(x[0]), "open": float(x[1]), "high": float(x[2]), "low": float(x[3]),
             "close": float(x[4]), "volume": float(x[5])}
            for x in rows if int(x[6]) < now_ms]  # só candles fechados


def validate_candles(candles, step_ms):
    """A10: detecta duplicado, buraco e candle fora de ordem."""
    issues = []
    seen = set()
    prev = None
    for c in candles:
        if c["t"] in seen:
            issues.append("duplicado")
        seen.add(c["t"])
        if prev is not None:
            if c["t"] <= prev:
                issues.append("fora_de_ordem")
            elif c["t"] - prev > step_ms:
                issues.append("buraco")
        prev = c["t"]
    return sorted(set(issues))


def trend_1h(symbol):
    cached = _TREND_CACHE.get(symbol)
    if cached and time.time() < cached[1]:
        return cached[0]
    c = klines(symbol, "1h", 60)
    closes = [x["close"] for x in c]
    e8, e21 = ema(closes, 8), ema(closes, 21)
    trend = None
    if e8 and e21:
        trend = "ALTA" if e8 > e21 and closes[-1] > e21 else (
            "BAIXA" if e8 < e21 and closes[-1] < e21 else "LATERAL")
    if c:  # válido até fechar o próximo candle de 1h
        _TREND_CACHE[symbol] = (trend, c[-1]["t"] / 1000 + 3600)
    return trend


def journal(entry):
    entry["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
    with LOCK:
        STATE["journal"] = (STATE["journal"] + [entry])[-100:]
    try:
        try:
            with open(JOURNAL, encoding="utf-8") as f:
                old = json.load(f)
            if not isinstance(old, list):
                old = []
        except (OSError, ValueError):
            old = []
        atomic_write_json(JOURNAL, (old + [entry])[-500:])
    except OSError as e:
        log(f"aviso: não consegui gravar o diário: {e}")


def protections(symbol=None):
    """A6/A7: lista de proteções ativas que impedem novas entradas."""
    today = time.strftime("%Y-%m-%d")
    week = time.strftime("%Y-%W")
    active = []
    with LOCK:
        if STATE["daily_date"] != today:
            STATE["daily_date"] = today
            STATE["daily_pnl"] = 0.0
            STATE["locked"] = False
        if STATE["trades_date"] != today:
            STATE["trades_date"] = today
            STATE["trades_today"] = 0
        if STATE["weekly_key"] != week:
            STATE["weekly_key"] = week
            STATE["weekly_pnl"] = 0.0
        STATE["peak_balance"] = max(STATE.get("peak_balance", 50.0), STATE["balance"])
        if STATE["daily_pnl"] <= DAILY_LOSS_LIMIT:
            STATE["locked"] = True
        if STATE["locked"]:
            active.append("trava_perda_diaria")
        if time.time() < STATE["cooldown_until"]:
            active.append("cooldown_stops")
        if STATE["trades_today"] >= MAX_TRADES_DAY:
            active.append("max_trades_dia")
        if STATE["weekly_pnl"] <= WEEKLY_LOSS_LIMIT:
            active.append("trava_perda_semanal")
        peak = STATE["peak_balance"]
        if peak > 0 and (peak - STATE["balance"]) / peak * 100 >= MAX_DRAWDOWN_PCT:
            active.append("pausa_drawdown")
        if symbol and time.time() < STATE["pair_blocks"].get(symbol, 0):
            active.append(f"par_bloqueado:{symbol}")
    if os.path.exists(STOP_FILE):
        active.append("kill_switch_STOP")
    with LOCK:
        STATE["protections"] = active
        STATE["kill_switch"] = "kill_switch_STOP" in active
    return active


def risk_gate(symbol=None):
    active = protections(symbol)
    return bool(active), "cooldown_stops" in active


def check_position(symbol, candles):
    """Fecha a posição simulada por stop/alvo/tempo e atualiza saldo/travas."""
    with LOCK:
        pos = copy.deepcopy(STATE["position"])
    if not pos or pos["symbol"] != symbol or not candles:
        return
    last = candles[-1]
    d = 1 if pos["signal"].startswith("COMPRA") else -1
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
        if not STATE["position"] or STATE["position"]["symbol"] != symbol:
            return  # outra thread já fechou
        STATE["position"] = None
        STATE["balance"] += pnl
        STATE["pnl"] += pnl
        STATE["daily_pnl"] += pnl
        STATE["weekly_pnl"] = STATE.get("weekly_pnl", 0.0) + pnl
        STATE["peak_balance"] = max(STATE.get("peak_balance", 50.0), STATE["balance"])
        STATE["trades"] = (STATE["trades"] + [
            {**pos, "exit": exitp, "pnl": round(pnl, 4), "reason": reason}])[-100:]
        if reason == "stop":
            pair_stops = [t for t in STATE["trades"]
                          if t["symbol"] == symbol and t["reason"] == "stop"]
            if len(pair_stops) >= 2:
                STATE["pair_blocks"][symbol] = time.time() + PAIR_BLOCK_SEC
            STATE["consecutive_stops"] += 1
            if STATE["consecutive_stops"] >= 2:
                STATE["cooldown_until"] = time.time() + COOLDOWN_SEC
                STATE["consecutive_stops"] = 0
        else:
            STATE["consecutive_stops"] = 0
    journal({"symbol": symbol, "close_reason": reason, "exit": exitp,
             "pnl": round(pnl, 4)})
    save_state()
    log(f"posição fechada {symbol} por {reason}: PnL {pnl:+.4f} USDT")


def fetch_and_analyze(symbol):
    """Rede + análise de uma moeda. Erro aqui não derruba as outras."""
    candles = klines(symbol, TIMEFRAME)
    if not candles:
        raise ValueError("sem candles fechados")
    issues = validate_candles(candles, 900_000)
    with LOCK:
        if issues:
            STATE["data_issues"][symbol] = issues
        else:
            STATE["data_issues"].pop(symbol, None)
    try:
        higher = trend_1h(symbol)
    except Exception:
        higher = None  # sem confirmação 1h a análise segue, com aviso nos motivos
    with LOCK:
        balance = STATE["balance"]
    res = analyze(candles, higher_timeframe=higher, balance=balance, risk_pct=RISK_PCT)
    res["price"] = candles[-1]["close"]
    res["candle_t"] = candles[-1]["t"]
    return candles, res


def apply_result(symbol, candles, res):
    """Aplica o resultado em ordem, de forma serializada (máx. 1 posição)."""
    check_position(symbol, candles)
    active = protections(symbol)
    if active and res["signal"] != "AGUARDAR":
        journal({"symbol": symbol, "veto": "protecoes", "protections": active,
                 "signal_barrado": res["signal"], "score": res["score"],
                 "price": res["price"]})
        with LOCK:
            STATE["vetoes"] += 1
    if active:
        res["signal"] = "AGUARDAR"
        res["reasons"] = res.get("reasons", []) + [
            "Proteção ativa: " + ", ".join(active) + "."]
    # A8: sinal forte barrado por veto da estratégia também fica registrado
    veto_reasons = [r for r in res.get("reasons", []) if r.startswith("Veto:")]
    veto_key = (symbol, res["candle_t"])
    if veto_reasons and res.get("score", 0) >= 4 and veto_key not in _VETO_SEEN:
        _VETO_SEEN.add(veto_key)
        journal({"symbol": symbol, "veto": veto_reasons, "score": res["score"],
                 "patterns": res.get("patterns", []), "price": res["price"]})
        with LOCK:
            STATE["vetoes"] += 1
    sig_key = (symbol, res["candle_t"])
    opened = None
    with LOCK:
        STATE["markets"][symbol] = res
        has_pos = STATE["position"] is not None
        if (res["signal"] in ("COMPRA_SIMULADA", "VENDA_SIMULADA") and not has_pos
                and STATE.get("last_signal_key") != sig_key
                and res.get("stop_reference") and res.get("target_reference")):
            dist = abs(res["price"] - res["stop_reference"])
            qty = min(res["risk_usdt"] / dist, STATE["balance"] / res["price"]) if dist > 0 else 0
            if qty > 0:
                STATE["last_signal_key"] = sig_key
                STATE["position"] = {
                    "symbol": symbol, "signal": res["signal"], "entry": res["price"],
                    "stop": res["stop_reference"], "target": res["target_reference"],
                    "qty": qty, "opened_at": time.time()}
                STATE["trades_today"] = STATE.get("trades_today", 0) + 1
                opened = copy.deepcopy(STATE["position"])
    if opened:
        journal({"symbol": symbol, "signal": res["signal"], "score": res["score"],
                 "patterns": res["patterns"], "price": res["price"],
                 "reasons": res["reasons"]})
        save_state()
        log(f"posição simulada aberta {symbol} {res['signal']} @ {res['price']}")


def run_cycle():
    started = time.time()
    results, errors = {}, {}
    with ThreadPoolExecutor(max_workers=len(SYMBOLS)) as pool:
        futures = {pool.submit(fetch_and_analyze, s): s for s in SYMBOLS}
        for future, symbol in futures.items():
            try:
                results[symbol] = future.result()
            except Exception as e:
                errors[symbol] = str(e)
    for symbol in SYMBOLS:  # aplica em ordem fixa, uma posição por vez
        if symbol in results:
            candles, res = results[symbol]
            apply_result(symbol, candles, res)
    elapsed = round(time.time() - started, 1)
    with LOCK:
        STATE["errors"] = errors
        STATE["heartbeat"] = time.strftime("%H:%M:%S")
        STATE["cycle_sec"] = elapsed
        STATE["cycles"] += 1
        if results:
            STATE["updated"] = time.strftime("%H:%M:%S")
            STATE["error"] = None
        else:
            first = next(iter(errors.values()), "sem dados")
            STATE["error"] = first
    if errors:
        log(f"ciclo com falha em {', '.join(errors)} ({elapsed}s)")
    else:
        log(f"ciclo ok: {len(results)} moedas em {elapsed}s")
    save_state()
    return elapsed


def loop():
    while True:
        if STATE["running"]:
            try:
                elapsed = run_cycle()
            except Exception as e:  # nunca deixa a thread morrer
                with LOCK:
                    STATE["error"] = str(e)
                log(f"erro inesperado no ciclo: {e}")
                elapsed = 0
            # A10: acorda logo após virar o minuto (candle fecha no boundary)
            now = time.time()
            next_minute = int(now // 60 + 1) * 60 + 2
            time.sleep(max(5, min(CYCLE_SEC, next_minute - now)))
        else:
            time.sleep(2)


PAGE = """<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#070b16">
<title>ULTRON TRADER — Simulação</title>
<style>
:root{--bg:#070b16;--panel:#10172b;--panel2:#151e36;--line:#24304f;--text:#edf1ff;--muted:#98a4c3;--green:#2ee59d;--red:#ff5c7a;--amber:#ffc857;--blue:#5ea8ff;--radius:18px}
*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;background:radial-gradient(900px 500px at 80% -10%,#1b2a55 0,transparent 60%),var(--bg);color:var(--text);padding:16px 14px 36px}
.wrap{max-width:980px;margin:0 auto}
header{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin:6px 0 4px}
.logo{width:46px;height:46px;border-radius:14px;background:linear-gradient(145deg,#5ea8ff,#8b5cf6);display:grid;place-items:center;font-size:24px;box-shadow:0 8px 24px #0008}
h1{font-size:24px;margin:0;letter-spacing:.4px}.sub{color:var(--muted);font-size:13px;margin-top:2px}
.badge{margin-left:auto;display:flex;gap:8px;flex-wrap:wrap}
.pill{border:1px solid var(--line);background:#0d1426;border-radius:999px;padding:7px 11px;font-size:12px;font-weight:700}
.pill.sim{color:var(--amber);border-color:#5a4718}.dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--green);margin-right:6px;animation:pulse 1.6s infinite}
.dot.off{background:var(--red);animation:none}@keyframes pulse{50%{opacity:.35}}
.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:10px;margin:16px 0}
@media(min-width:720px){.grid{grid-template-columns:repeat(4,1fr)}}
.card{background:linear-gradient(180deg,var(--panel2),var(--panel));border:1px solid var(--line);border-radius:var(--radius);padding:14px}
.label{color:var(--muted);font-size:11px;text-transform:uppercase;letter-spacing:.12em;font-weight:800}
.value{font-size:22px;font-weight:850;margin-top:6px;word-break:break-word}.small{color:var(--muted);font-size:12px;margin-top:4px}
.pos{color:var(--green)}.neg{color:var(--red)}
.bar{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:4px 0 14px}
button{border:0;border-radius:12px;padding:12px 16px;font-weight:850;font-size:14px;cursor:pointer;background:linear-gradient(145deg,#5ea8ff,#8b5cf6);color:white}
button:active{transform:scale(.98)}.updated{color:var(--muted);font-size:13px}
.alert{display:none;border-radius:14px;padding:12px 14px;margin:0 0 12px;font-size:14px;border:1px solid}
.alert.err{display:block;background:#2a1020;border-color:#6e243c;color:#ffd7df}
.alert.lock{display:block;background:#2a2110;border-color:#6e571f;color:#ffe9b0}
h2{font-size:17px;margin:20px 0 10px}
.markets{display:grid;grid-template-columns:1fr;gap:12px}@media(min-width:720px){.markets{grid-template-columns:1fr 1fr}}
.market{background:linear-gradient(180deg,var(--panel2),var(--panel));border:1px solid var(--line);border-radius:var(--radius);padding:16px}
.mtop{display:flex;justify-content:space-between;gap:10px;align-items:flex-start}
.sym{font-size:19px;font-weight:900}.pair{color:var(--muted);font-size:12px;font-weight:700}
.price{font-size:21px;font-weight:850;text-align:right}.price small{display:block;color:var(--muted);font-size:11px;font-weight:700}
.signal{display:inline-block;margin-top:12px;border-radius:999px;padding:7px 11px;font-size:12px;font-weight:900;letter-spacing:.04em}
.buy{background:#0d2b21;color:var(--green);border:1px solid #1d6b4d}.sell{background:#2b1020;color:var(--red);border:1px solid #6e243c}.wait{background:#1a233d;color:#b9c4e2;border:1px solid var(--line)}
.meta{display:grid;grid-template-columns:1fr 1fr;gap:8px 12px;margin-top:13px;font-size:13px}.meta span{color:var(--muted);display:block;font-size:11px;text-transform:uppercase;letter-spacing:.08em;font-weight:800}
.scorebar{height:8px;background:#0a0f1f;border:1px solid var(--line);border-radius:99px;overflow:hidden;margin-top:6px}.scorebar i{display:block;height:100%;background:linear-gradient(90deg,var(--blue),#8b5cf6);border-radius:99px}
.chips{display:flex;gap:6px;flex-wrap:wrap;margin-top:12px}.chip{font-size:11px;font-weight:800;border:1px solid var(--line);background:#0d1426;color:#c7d2f2;border-radius:999px;padding:5px 8px}
.reasons{margin:12px 0 0;padding-left:18px;color:#c2cbe4;font-size:13px;line-height:1.45}
.empty{border:1px dashed var(--line);border-radius:var(--radius);padding:22px;text-align:center;color:var(--muted)}
.list{display:grid;gap:8px}.item{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:11px 13px;font-size:13px;color:#c2cbe4}
footer{color:var(--muted);font-size:12px;line-height:1.55;margin-top:24px;border-top:1px solid var(--line);padding-top:14px}
</style>
</head>
<body><main class="wrap">
<header>
  <div class="logo">🤖</div>
  <div><h1>ULTRON TRADER</h1><div class="sub">Análise a cada 1 minuto · candles de 15m · dados públicos da Binance</div></div>
  <div class="badge"><span class="pill sim">SIMULAÇÃO</span><span class="pill" id="status"><span class="dot"></span>Carregando</span></div>
</header>

<section class="grid">
  <div class="card"><div class="label">Saldo simulado</div><div class="value" id="balance">—</div><div class="small">USDT fictício</div></div>
  <div class="card"><div class="label">PnL total</div><div class="value" id="pnl">—</div><div class="small">desde o início desta sessão</div></div>
  <div class="card"><div class="label">PnL do dia</div><div class="value" id="daily">—</div><div class="small">trava em −1,50 USDT</div></div>
  <div class="card"><div class="label">Posição</div><div class="value" id="position">—</div><div class="small" id="positionDetail">máximo de 1 por vez</div></div>
</section>

<div class="alert err" id="error"></div>
<div class="alert lock" id="locked">🔒 Trava de perda diária ativa. O robô não abre novas posições simuladas hoje.</div>

<div class="bar">
  <button id="toggle" onclick="toggle()">Pausar análise</button>
  <span class="updated" id="updated">Aguardando primeira análise…</span>
</div>

<h2>Mercados</h2>
<section class="markets" id="markets"><div class="empty">Aguardando a primeira análise…</div></section>

<h2>Últimos registros</h2>
<section class="list" id="journal"><div class="empty">Nenhum sinal ou fechamento registrado ainda.</div></section>

<footer>Paper trading: nenhuma ordem real é enviada e nenhuma chave de API é usada. Sinais são apenas simulação educacional; resultado passado não garante resultado futuro.</footer>
</main>
<script>
const ORDER=["BTCUSDT","ETHUSDT","SOLUSDT","BNBUSDT","PEPEUSDT"];
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmt=(v,d=2)=>v==null||isNaN(v)?"—":Number(v).toLocaleString("pt-BR",{minimumFractionDigits:d,maximumFractionDigits:d});
const price=v=>{if(v==null||isNaN(v))return"—";const a=Math.abs(v);return fmt(v,a>=1000?2:a>=1?4:8)};
const signed=v=>(v>0?"+":"")+fmt(v,2);
const cls=v=>v>0?"pos":v<0?"neg":"";
const signalClass=s=>s&&s.startsWith("COMPRA")?"buy":s&&s.startsWith("VENDA")?"sell":"wait";
const signalText=s=>({"COMPRA_SIMULADA":"▲ COMPRA SIMULADA","VENDA_SIMULADA":"▼ VENDA SIMULADA","AGUARDAR":"● AGUARDAR"}[s]||s||"AGUARDAR");
async function toggle(){await fetch("/toggle",{method:"POST"});load()}
async function load(){
  let d;
  try{d=await(await fetch("/api",{cache:"no-store"})).json()}
  catch(e){document.getElementById("error").textContent="Não consegui falar com o servidor local. Confira se o Termux continua aberto.";document.getElementById("error").style.display="block";return}
  const running=d.running!==false;
  document.getElementById("status").innerHTML='<span class="dot'+(running?"":" off")+'"></span>'+(running?"Rodando":"Pausado");
  document.getElementById("toggle").textContent=running?"Pausar análise":"Retomar análise";
  document.getElementById("balance").textContent=fmt(d.balance,2)+" USDT";
  const pnl=document.getElementById("pnl");pnl.textContent=signed(d.pnl||0)+" USDT";pnl.className="value "+cls(d.pnl||0);
  const daily=document.getElementById("daily");daily.textContent=signed(d.daily_pnl||0)+" USDT";daily.className="value "+cls(d.daily_pnl||0);
  const p=d.position;
  document.getElementById("position").textContent=p?p.symbol.replace("USDT",""):"Nenhuma";
  document.getElementById("positionDetail").textContent=p?signalText(p.signal)+" · entrada "+price(p.entry):"máximo de 1 por vez";
  document.getElementById("updated").textContent=(d.updated?"Atualizado às "+d.updated+" · atualiza sozinho":"Aguardando primeira análise…")+((d.protections||[]).length?" · ⛔ "+d.protections.join(", "):"")+(d.vetoes?" · vetos registrados: "+d.vetoes:"");
  const err=document.getElementById("error");
  err.textContent=d.error?"Erro de rede/dados: "+d.error+" — ele tenta de novo no próximo minuto.":"";
  err.style.display=d.error?"block":"none";
  document.getElementById("locked").style.display=d.locked?"block":"none";
  const entries=Object.entries(d.markets||{}).sort((a,b)=>ORDER.indexOf(a[0])-ORDER.indexOf(b[0]));
  document.getElementById("markets").innerHTML=entries.length?entries.map(([s,r])=>{
    const score=Math.max(0,Math.min(6,Number(r.score)||0));
    const patterns=(r.patterns||[]).length?(r.patterns||[]).map(x=>'<span class="chip">'+esc(x.replaceAll("_"," "))+"</span>").join(""):'<span class="chip">sem padrão</span>';
    const reasons=(r.reasons||[]).map(x=>"<li>"+esc(x)+"</li>").join("");
    return `<article class="market">
      <div class="mtop"><div><div class="sym">${esc(s.replace("USDT",""))}</div><div class="pair">${esc(s)} · 15m</div></div>
      <div class="price">${price(r.price)}<small>USDT</small></div></div>
      <span class="signal ${signalClass(r.signal)}">${signalText(r.signal)}</span>
      <div class="meta">
        <div><span>Tendência</span>${esc(r.trend||"—")}</div>
        <div><span>Score ${score}/6 · compra ${r.buy_score??"—"} × venda ${r.sell_score??"—"}</span><div class="scorebar"><i style="width:${score/6*100}%"></i></div></div>
        <div><span>Suporte</span>${price(r.support)}</div>
        <div><span>Resistência</span>${price(r.resistance)}</div>
        <div><span>Stop ref.</span>${price(r.stop_reference)}</div>
        <div><span>Alvo ref.</span>${price(r.target_reference)}</div>
      </div>
      <div class="chips">${patterns}</div>
      ${reasons?'<ul class="reasons">'+reasons+"</ul>":""}
    </article>`}).join(""):'<div class="empty">Aguardando a primeira análise…</div>';
  const journal=[...(d.journal||[])].slice(-6).reverse();
  document.getElementById("journal").innerHTML=journal.length?journal.map(j=>{
    const main=j.signal?signalText(j.signal):("Fechamento: "+esc(j.close_reason||""));
    const extra=j.pnl!=null?' · PnL <b class="'+cls(j.pnl)+'">'+signed(j.pnl)+" USDT</b>":"";
    return '<div class="item"><b>'+esc(j.symbol||"")+"</b> · "+main+extra+'<br><small>'+esc(j.time||"")+"</small></div>"
  }).join(""):'<div class="empty">Nenhum sinal ou fechamento registrado ainda.</div>';
}
load();setInterval(load,15000);
</script>
</body>
</html>"""

class H(BaseHTTPRequestHandler):
    def _send(self, code, body, content_type):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path == "/api":
            with LOCK:
                body = json.dumps(copy.deepcopy(STATE), ensure_ascii=False).encode()
            self._send(200, body, "application/json; charset=utf-8")
        elif path == "/health":
            with LOCK:
                data = {"ok": True, "running": STATE["running"],
                        "updated": STATE["updated"], "cycles": STATE["cycles"],
                        "cycle_sec": STATE["cycle_sec"],
                        "heartbeat": STATE["heartbeat"],
                        "kill_switch": os.path.exists(STOP_FILE),
                        "protections": STATE["protections"],
                        "data_issues": STATE["data_issues"],
                        "errors": STATE["errors"]}
            self._send(200, json.dumps(data).encode(), "application/json")
        elif path in ("/", "/index.html"):
            self._send(200, PAGE.encode(), "text/html; charset=utf-8")
        else:
            self._send(404, b"nao encontrado", "text/plain; charset=utf-8")

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        if path == "/toggle":
            with LOCK:
                STATE["running"] = not STATE["running"]
                running = STATE["running"]
            log("análise retomada" if running else "análise pausada")
            self._send(200, json.dumps({"running": running}).encode(),
                       "application/json")
        else:
            self._send(404, b"nao encontrado", "text/plain; charset=utf-8")

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    load_state()
    threading.Thread(target=loop, daemon=True).start()
    print(f"ULTRON (simulação) em http://127.0.0.1:{PORT} — Ctrl+C para parar",
          flush=True)
    try:
        ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
    except KeyboardInterrupt:
        save_state()
        print("\nULTRON parado. Estado salvo.")
