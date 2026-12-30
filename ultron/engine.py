import json, os, ssl, threading, time, urllib.parse, urllib.request
from datetime import datetime, timezone

import certifi

from ultron.portfolio import PaperPortfolio
from ultron.risk_manager import size_position
from ultron.sentinel import DEFAULT_DAILY_LOSS_LIMIT
from ultron.sentinel import check as sentinel_check
from ultron.veto_gate import decide as veto_decide

# Trava no núcleo, não só na interface: este motor nunca envia ordem real.
PAPER_ONLY = True

BASE = "https://api.binance.com"
# O Android pode não expor um bundle de CAs ao Python. Use o bundle
# atualizado do certifi, mantendo a validação TLS habilitada.
TLS_CONTEXT = ssl.create_default_context(cafile=certifi.where())

def get_json(path, params=None):
    query = urllib.parse.urlencode(params or {})
    req = urllib.request.Request(
        BASE + path + ("?" + query if query else ""),
        headers={"User-Agent": "ULTRON-TRADER-Android/1.0"}
    )
    with urllib.request.urlopen(req, timeout=15, context=TLS_CONTEXT) as response:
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
    paper_only = PAPER_ONLY

    def __init__(self, sentinel_fn=None, risk_fn=None, portfolio=None,
                 portfolio_path=None):
        # Injetáveis para teste; padrão é a camada de segurança real.
        self._sentinel_fn = sentinel_fn or sentinel_check
        self._risk_fn = risk_fn or size_position
        self._lock = threading.RLock()
        # Fase 2: estado persistente restaurado na inicialização.
        # Sem caminho = memória (comportamento anterior nos testes).
        self.portfolio = portfolio or PaperPortfolio(path=portfolio_path)
        self.initial = self.portfolio.state["initial_cash"]
        self.last_pepe_candle = self.portfolio.last_candle_id
        self.symbols_limit = 20
        self.min_volume = 5_000_000
        self.fee = 0.001
        self.slippage = 0.0005
        self.risk = 0.005
        hoje = datetime.now(timezone.utc).date().isoformat()
        if self.portfolio.day != hoje:
            self.portfolio.roll_day(hoje, self.portfolio.equity())

    # Estado vive no Paper Portfolio; propriedades mantêm a API antiga.
    @property
    def cash(self):
        return self.portfolio.cash

    @cash.setter
    def cash(self, value):
        def fn(s):
            s["cash"] = float(value)
        self.portfolio._mutate(fn)

    @property
    def position(self):
        return self.portfolio.position

    @property
    def day_start(self):
        return self.portfolio.day_start

    @property
    def day(self):
        return self.portfolio.day

    @property
    def last_decision(self):
        return self.portfolio.last_decision

    # Intervalo real do loop de varredura usado pela interface.
    scan_seconds = 30

    def dashboard_snapshot(self, mark_price=None, updated_at=None):
        """Dados reais para os cards do dashboard, sem inventar valor.

        Com posição aberta e sem preço de marcação, patrimônio e PnL
        do dia voltam ``None`` (indisponível) em vez de reutilizar um
        valor velho como se fosse atual.
        """
        pos = self.position
        if pos and mark_price is None:
            equity = None
            pnl_day = None
            unrealized = None
        else:
            equity = self.portfolio.equity(mark_price)
            pnl_day = equity - self.day_start
            unrealized = (self.portfolio.unrealized_pnl(mark_price)
                          if pos else 0.0)
        position_summary = None
        if pos:
            position_summary = {
                "symbol": pos.get("symbol"),
                "qty": pos.get("qty"),
                "entry": pos.get("entry"),
                "stop": pos.get("stop"),
                "target": pos.get("target"),
                "opened_at": pos.get("opened_at"),
            }
        return {
            "paper_only": PAPER_ONLY,
            "cash": self.cash,
            "equity": equity,
            "pnl_day": pnl_day,
            "realized_pnl": self.portfolio.realized_pnl(),
            "unrealized_pnl": unrealized,
            "day_start": self.day_start,
            "position": position_summary,
            "updated_at": updated_at,
            "risk": {
                "initial_cash": self.initial,
                "risk_fraction": self.risk,
                "scan_seconds": self.scan_seconds,
                "daily_loss_limit": DEFAULT_DAILY_LOSS_LIMIT,
                "fee": self.fee,
                "slippage": self.slippage,
            },
        }

    def history_snapshot(self):
        return {
            "trades": self.portfolio.history(),
            "position": self.position,
            "audit": self.portfolio.audit_log(),
            "last_decision": self.last_decision,
            "last_candle_id": self.last_pepe_candle,
        }

    def flush(self):
        self.portfolio.flush()

    def export_diary(self, directory):
        """Grava o diário da simulação em JSON e CSV no diretório dado.

        Devolve os caminhos gravados. Falha de escrita levanta OSError
        para a interface mostrar o erro real, sem prometer exportação.
        """
        os.makedirs(directory, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        json_path = os.path.join(
            directory, f"ultron-diario-simulacao-{stamp}.json")
        csv_path = os.path.join(
            directory, f"ultron-diario-simulacao-{stamp}.csv")
        with open(json_path, "w", encoding="utf-8") as fh:
            fh.write(self.portfolio.export_json())
        with open(csv_path, "w", encoding="utf-8", newline="") as fh:
            fh.write(self.portfolio.export_csv())
        return {"json": json_path, "csv": csv_path}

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
        # Serializa decisão/abertura/fechamento: sem corrida entre threads.
        with self._lock:
            return self._paper_pepe_locked(row, sig)

    def _paper_pepe_locked(self, row, sig):
        price = sig["price"]
        candle_id = row[0]
        if self.last_pepe_candle == candle_id:
            return
        self.last_pepe_candle = candle_id
        self.portfolio.set_last_candle(candle_id)
        if self.position:
            p = self.position
            exit_price = None
            reason = None
            if float(row[3]) <= p["stop"]:
                exit_price, reason = p["stop"], "STOP"
            elif float(row[2]) >= p["target"]:
                exit_price, reason = p["target"], "TARGET"
            if exit_price is not None:
                self.portfolio.close_position(
                    exit_price, reason, fee=self.fee,
                    slippage=self.slippage)
                return "Posição fechada: " + reason
        if not self.position and sig.get("buy") is True:
            return self._try_entry(sig)
        return "Sem operação"

    def _try_entry(self, sig):
        """Entrada simulada só com aprovação de Sentinel E Risk.

        Fail-closed: erro, ausência ou resposta inválida de qualquer
        controle bloqueia, sem tocar caixa nem posição. Nenhum voto
        (sinal do engine, agentes, Gemini) sobrepõe o veto.
        """
        sizing = {}

        def risk_control():
            try:
                sizing.update(self._risk_fn(
                    self.cash, sig.get("price"), sig.get("atr"),
                    risk_fraction=self.risk, fee=self.fee,
                    slippage=self.slippage))
            except Exception as exc:
                return {"liberado": False,
                        "motivo": f"erro:{type(exc).__name__}:{exc}"[:200],
                        "paper_only": PAPER_ONLY}
            # Não confiar só nas flags: revalidar números do sizing.
            # Stop <= 0, perda acima do orçamento ou orçamento acima
            # do limite configurado bloqueiam, venha de onde vier.
            import math as _math
            def _pos(key):
                v = sizing.get(key)
                return (isinstance(v, (int, float))
                        and not isinstance(v, bool)
                        and _math.isfinite(v) and v > 0)
            ok = (sizing.get("paper_only") is True
                  and sizing.get("within_risk_limit") is True
                  and sizing.get("affordability_ok") is True
                  and all(_pos(k) for k in (
                      "quantity", "entry_fill", "stop_price",
                      "target_price", "entry_cost", "risk_budget"))
                  and sizing["stop_price"] < sizing["entry_fill"]
                  < sizing["target_price"]
                  and _pos("estimated_loss_at_stop")
                  and sizing["estimated_loss_at_stop"]
                  <= sizing["risk_budget"] + 1e-9
                  and sizing["risk_budget"] <= self.cash * self.risk + 1e-9
                  and sizing["entry_cost"] <= self.cash + 1e-9)
            return {"liberado": ok,
                    "motivo": "ok" if ok else "fora_dos_limites",
                    "paper_only": PAPER_ONLY}

        decision = veto_decide(
            {"engine_signal": True},
            lambda: self._sentinel_fn(sig, self.cash,
                                      day_start_equity=self.day_start),
            risk_control,
            context={"symbol": "PEPEUSDT",
                     "candle_id": self.last_pepe_candle,
                     "price": sig.get("price"), "atr": sig.get("atr")})
        self.portfolio.record_decision(decision)
        if not decision["entrada_simulada"]:
            who = decision.get("responsavel", "veto")
            label = "Sentinel" if who == "sentinel" else "Risk"
            return f"Bloqueado pelo {label} (paper trading)"
        self.portfolio.open_position(
            "PEPEUSDT", sizing, candle_id=self.last_pepe_candle)
        return "Compra PEPE simulada"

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
            trade_status = self._paper_pepe(pepe[0], pepe[1]) \
                or "Scanner atualizado"
        pprice = pepe[1]["price"] if pepe else 0
        updated_at = datetime.now().strftime("%H:%M:%S")
        dash = self.dashboard_snapshot(
            mark_price=pprice if pepe else None, updated_at=updated_at)
        equity = dash["equity"]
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
            "pnl_day": dash["pnl_day"],
            "realized_pnl": dash["realized_pnl"],
            "unrealized_pnl": dash["unrealized_pnl"],
            "position": dash["position"],
            "updated_at": updated_at,
            "risk": dash["risk"],
            "pepe_price": f"{pprice:.8g} USDT" if pepe else "Sem dados",
            "pepe_signal": pepe[1]["score"].__str__()+"/6" if pepe else "Sem dados",
            "scanner": "\n".join(lines),
            "status": trade_status + " • " + updated_at
        }
