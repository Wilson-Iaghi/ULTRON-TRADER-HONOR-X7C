import os, threading, time
from datetime import datetime, timezone

from ultron.opportunities import OpportunityBook, format_opportunities
from ultron.portfolio import PaperPortfolio
from ultron.ab_trading import (ABPortfolios, DAILY_LOSS_LIMIT,
                               DAILY_LOSS_MODE,
                               MAX_POSITION_NOTIONAL_FRACTION,
                               WALLETS, cap_position_sizing,
                               scaled_risk_fraction)
from ultron.risk_manager import size_position
from ultron.sentinel import check as sentinel_check
from ultron.veto_gate import decide as veto_decide
from ultron.candle_quality import CandleError, validate_klines
from ultron.market_network import MarketNetworkError, get_json
from ultron.indicators import evaluate_market_state, format_dashboard
from ultron.indicators.adx import adx_value
from ultron.indicators.atr import atr_value
from ultron.indicators.rsi import rsi_value
from ultron.signal_envelope import SignalEnvelope, SignalRegistry
from ultron.session_filters import SessionFilter
from ultron.pending_alerts import PendingAlerts
from ultron.session_dashboard import format_session

# Trava no núcleo, não só na interface: este motor nunca envia ordem real.
PAPER_ONLY = True

# Rede pública Binance fica em ultron/market_network.py: hosts
# oficiais, fallback só p/ transporte, 429/418 sem girar de host.
BASE = "https://data-api.binance.vision"
STALE_AFTER_SECONDS = 90
def ema(values, period):
    alpha = 2.0 / (period + 1)
    out = []
    current = values[0]
    for value in values:
        current = alpha * value + (1-alpha) * current
        out.append(current)
    return out

def rsi(values, period=14):
    # RSI Wilder do módulo Fase 1; legado sem histórico = 50,
    # MarketState trata ausência como veto fail-closed.
    value = rsi_value(values, period)
    return 50.0 if value is None else value

def indicators(klines, drop_last=True, indicator_config=None):
    # Ignore current unfinished candle (backtest passa só fechados).
    rows = klines[:-1] if drop_last else list(klines)
    import math as _math
    for x in rows:
        vals = [float(x[i]) for i in (1, 2, 3, 4, 5)]
        if not all(_math.isfinite(v) for v in vals) or min(vals[:4]) <= 0 \
                or vals[2] > min(vals[0], vals[3]) \
                or vals[1] < max(vals[0], vals[3]):
            raise ValueError("candle OHLC inválido")
    closes = [float(x[4]) for x in rows]
    highs = [float(x[2]) for x in rows]
    lows = [float(x[3]) for x in rows]
    volumes = [float(x[5]) for x in rows]
    if len(closes) < 60:
        raise ValueError("Histórico insuficiente")
    market_state = evaluate_market_state(rows, config=indicator_config)
    e9, e21 = ema(closes, 9), ema(closes, 21)
    macd_line = [a-b for a,b in zip(ema(closes,12), ema(closes,26))]
    macd_signal = ema(macd_line, 9)
    atr = atr_value(rows, 14)
    if atr is None:
        raise ValueError("ATR indisponível")
    avg20 = sum(volumes[-20:]) / 20
    r = rsi(closes)
    adx_result = adx_value(rows, 14)
    adx_approx = adx_result["adx"] if adx_result else 0.0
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
        # Indicadores = filtro/veto adicional; nunca liberam entrada.
        "buy": all(checks) and market_state["permissive"],
        "rsi": r, "ema9": e9[-1], "ema21": e21[-1], "adx": adx_approx,
        "ema200": market_state["indicators"]["ema200"]["value"],
        "supertrend": market_state["indicators"]["supertrend"],
        "market_state": market_state,
        "indicators_text": format_dashboard(market_state),
        "indicator_veto_reasons": market_state["veto_reasons"],
    }

class UltronEngine:
    paper_only = PAPER_ONLY

    def __init__(self, sentinel_fn=None, risk_fn=None, portfolio=None,
                 portfolio_path=None, ab_path=None, ab=None,
                 opportunities_path=None, batch_size=30,
                 indicator_config=None, session_filter=None,
                 clock_fn=None):
        # Injetáveis para teste; padrão é a camada de segurança real.
        self._sentinel_fn = sentinel_fn or sentinel_check
        self._risk_fn = risk_fn or size_position
        self._lock = threading.RLock()
        # Fase 2: estado persistente restaurado na inicialização.
        # Sem caminho = memória (comportamento anterior nos testes).
        self.portfolio = portfolio or PaperPortfolio(path=portfolio_path)
        self.initial = self.portfolio.state["initial_cash"]
        self.last_pepe_candle = self.portfolio.last_candle_id
        self.symbols_limit = None  # scanner global, sem limite fixo 20
        self.batch_size = batch_size
        self._batch_offset = 0
        self._discovery = None
        self._signal_cache = {}
        self.entries_enabled = True  # modo híbrido: usuário pode pausar
        self.min_volume = 5_000_000
        self.max_spread_pct = 0.5
        self.fee = 0.001
        self.slippage = 0.0005
        self.risk = 0.005
        hoje = datetime.now(timezone.utc).date().isoformat()
        if self.portfolio.day != hoje:
            self.portfolio.roll_day(hoje, self.portfolio.equity())
        # Carteiras A/B multi-asset; legado PEPE migra para A.
        legacy = None
        if ab is None and ab_path and not os.path.exists(ab_path):
            legacy = self.portfolio.state
        self.ab = ab or ABPortfolios(path=ab_path, legacy=legacy)
        self.ab.roll_day(hoje)
        self.opportunities = OpportunityBook(path=opportunities_path)
        self._prices = {}
        self._exchange_info = None
        self._exchange_info_at = 0.0
        self.indicator_config = indicator_config
        self.last_market_state = evaluate_market_state(
            [], config=indicator_config)
        self.last_market_success_at = None  # epoch da última coleta válida
        self.last_network_error = None
        # Conceitos limpos X-Bot (paper): envelope idempotente, filtro
        # horario/evento somente veto e alertas que so avisam.
        # Padrao sem bloqueio = comportamento anterior preservado.
        self.session_filter = session_filter or SessionFilter()
        self._clock_fn = clock_fn or time.time
        self.signal_registry = SignalRegistry()
        self.pending_alerts = PendingAlerts()
        self._alerts_fired = []

    def session_text(self):
        decision = self.session_filter.evaluate(self._clock_fn())
        return format_session(
            self.ab.summary(self._prices),
            filter_text=self.session_filter.describe(),
            filter_decision=decision,
            signals=len(self.signal_registry),
            alerts_pending=self.pending_alerts.pending_count(),
            alerts_fired=[a.to_dict() for a in self._alerts_fired[-5:]])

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
        """Cards consolidados das carteiras A/B, sem valor inventado.

        Caixa, patrimônio e PnL somam A+B com preços de marcação do
        scanner; posição sem preço usa o custo de entrada (conservador)
        e o detalhe por carteira vai em ``ab``.
        """
        prices = dict(self._prices)
        if mark_price is not None:
            prices.setdefault("PEPEUSDT", mark_price)
        summary = self.ab.summary(prices)
        cash = sum(summary[n]["cash"] for n in summary)
        equity = sum(summary[n]["equity"] for n in summary)
        day_start = sum(self.ab.wallet(n)["day_start"] for n in summary)
        positions = {n: summary[n]["positions"] for n in summary}
        total_pos = sum(len(v) for v in positions.values())
        symbols = sorted({sym for v in positions.values() for sym in v})
        exposure = sum(
            p["qty"] * prices[sym] if sym in prices else p["entry_cost"]
            for v in positions.values() for sym, p in v.items())
        shown = ", ".join(s.replace("USDT", "") for s in symbols[:2])
        if len(symbols) > 2:
            shown += f" +{len(symbols) - 2} outras"
        return {
            "paper_only": PAPER_ONLY,
            "cash": cash,
            "equity": equity,
            "pnl_day": equity - day_start,
            "realized_pnl": sum(
                t.get("pnl_liquido", 0.0)
                for n in summary for t in summary[n]["trades"]),
            "unrealized_pnl": equity - cash - sum(
                p["entry_cost"] for v in positions.values()
                for p in v.values()),
            "day_start": day_start,
            "position": ({"symbol": ", ".join(symbols),
                          "count": total_pos} if total_pos else None),
            "position_text": (
                f"A {len(positions['A'])}/10  •  B {len(positions['B'])}/10"
                + (f"\n{shown}" if shown else "")),
            "exposure": exposure,
            "exposure_pct": exposure / equity * 100 if equity else 0.0,
            "cash_pct": cash / equity * 100 if equity else 0.0,
            "network": self.network_status(),
            "indicators": self.last_market_state,
            "market_state": self.last_market_state,
            "indicators_text": format_dashboard(self.last_market_state),
            "ab": summary,
            "updated_at": updated_at,
            "risk": {
                "initial_cash": sum(WALLETS[n]["initial"] for n in WALLETS),
                "wallets": {n: dict(WALLETS[n]) for n in WALLETS},
                "max_positions": 10,
                "notional_fraction": MAX_POSITION_NOTIONAL_FRACTION,
                "daily_loss_fraction": DAILY_LOSS_LIMIT,
                "daily_loss_mode": DAILY_LOSS_MODE,
                "scan_seconds": self.scan_seconds,
                "fee": self.fee,
                "slippage": self.slippage,
            },
        }

    def data_age_seconds(self, now=None):
        if self.last_market_success_at is None:
            return None
        return max(0.0, (now or time.time()) - self.last_market_success_at)

    def data_is_fresh(self, now=None):
        age = self.data_age_seconds(now)
        return age is not None and age <= STALE_AFTER_SECONDS

    def network_status(self, now=None):
        age = self.data_age_seconds(now)
        return {
            "last_success_at": self.last_market_success_at,
            "age_seconds": age,
            "fresh": self.data_is_fresh(now),
            "stale_after_seconds": STALE_AFTER_SECONDS,
            "last_error": (self.last_network_error.sanitized()
                           if self.last_network_error else None),
            "error_category": (self.last_network_error.category
                               if self.last_network_error else None),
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
        self.ab.flush()
        self.opportunities.flush()

    def ab_summary(self):
        return self.ab.summary(self._prices)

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

    def discover_symbols(self, info=None, tickers=None):
        """Descobre pares Spot USDT elegíveis, com motivos de descarte.

        Sem limite fixo de quantidade: elegíveis são ordenados por
        volume e analisados em lotes rotativos por ciclo.
        """
        if info is None:
            # exchangeInfo muda pouco: cache 30 min reduz peso de rede.
            if (self._exchange_info is not None
                    and time.time() - self._exchange_info_at < 1800):
                info = self._exchange_info
            else:
                try:
                    info = get_json("/api/v3/exchangeInfo", sleep=time.sleep)
                except MarketNetworkError:
                    if self._exchange_info is None:
                        raise
                    info = self._exchange_info
                else:
                    self._exchange_info = info
                    self._exchange_info_at = time.time()
        tickers = tickers if tickers is not None else get_json(
            "/api/v3/ticker/24hr", sleep=time.sleep)
        ticker_map = {t["symbol"]: t for t in tickers}
        excluded = {"USDC", "FDUSD", "TUSD", "USDP", "DAI", "USDE",
                    "BUSD", "USTC"}
        discovered, eligible, discarded = 0, [], {}
        def drop(reason):
            discarded[reason] = discarded.get(reason, 0) + 1
        for item in info["symbols"]:
            base = item["baseAsset"]
            if item["quoteAsset"] != "USDT":
                continue
            discovered += 1
            if item["status"] != "TRADING" or not item.get(
                    "isSpotTradingAllowed", True):
                drop("nao_negociavel"); continue
            if base in excluded:
                drop("stablecoin"); continue
            if base.endswith(("UP", "DOWN", "BULL", "BEAR")):
                drop("alavancado"); continue
            t = ticker_map.get(item["symbol"])
            if not t:
                drop("sem_ticker"); continue
            volume = float(t["quoteVolume"])
            if volume < self.min_volume:
                drop("volume_baixo"); continue
            bid, ask = float(t.get("bidPrice") or 0), float(
                t.get("askPrice") or 0)
            spread = ((ask - bid) / bid * 100) if bid > 0 and ask >= bid else None
            if spread is not None and spread > self.max_spread_pct:
                drop("spread_alto"); continue
            eligible.append({
                "symbol": item["symbol"], "volume": volume,
                "change": float(t["priceChangePercent"]),
                "price": float(t["lastPrice"]), "spread_pct": spread,
            })
        eligible.sort(key=lambda x: x["volume"], reverse=True)
        self._discovery = {"discovered": discovered, "eligible": eligible,
                           "discarded": discarded}
        return self._discovery

    def get_symbols(self):
        discovery = self.discover_symbols()
        return [(e["symbol"], e["change"]) for e in discovery["eligible"]]

    def _next_batch(self, eligible):
        if not eligible:
            return []
        size = min(self.batch_size, len(eligible))
        batch = [eligible[(self._batch_offset + i) % len(eligible)]
                 for i in range(size)]
        self._batch_offset = (self._batch_offset + size) % len(eligible)
        # Posições abertas sempre entram no lote p/ gestão de saída.
        open_syms = {sym for n in ("A", "B")
                     for sym in self.ab.wallet(n)["positions"]}
        known = {e["symbol"] for e in batch}
        for e in eligible:
            if e["symbol"] in open_syms and e["symbol"] not in known:
                batch.append(e)
        return batch

    def _plan_for(self, sig):
        try:
            sizing = cap_position_sizing(self._risk_fn(
                50.0, sig.get("price"), sig.get("atr"),
                risk_fraction=0.005, fee=self.fee,
                slippage=self.slippage), 50.0)
        except Exception:
            return None
        return {"entry": sizing["entry_fill"], "stop": sizing["stop_price"],
                "target": sizing["target_price"], "qty": sizing["quantity"],
                "cost": sizing["entry_cost"],
                "risk": sizing["estimated_loss_at_stop"],
                "fees_slippage": sizing["entry_cost"] * (
                    self.fee + self.slippage)}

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
            entrada = p.get("entry_candle_id", p.get("candle_id"))
            # Saída somente por candle posterior ao da entrada: o
            # candle do sinal nunca fecha a posição que ele abriu.
            if entrada is None or candle_id > entrada:
                exit_price = None
                reason = None
                if float(row[3]) <= p["stop"]:
                    # Gap abaixo do stop executa pior (na abertura).
                    exit_price = min(p["stop"], float(row[1]))
                    reason = "STOP"
                elif float(row[2]) >= p["target"]:
                    exit_price, reason = p["target"], "TARGET"
                if exit_price is not None:
                    self.portfolio.close_position(
                        exit_price, reason, fee=self.fee,
                        slippage=self.slippage, candle_id=candle_id)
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

    def _paper_multi(self, results, pepe):
        events = []
        # Saídas primeiro, por símbolo, nas duas carteiras.
        for name in ("A", "B"):
            for symbol in list(self.ab.wallet(name)["positions"]):
                row_sig = self._signals.get(symbol)
                if not row_sig:
                    continue
                row, sig, _change = row_sig
                pos = self.ab.wallet(name)["positions"][symbol]
                entrada = pos.get("entry_candle_id", pos.get("candle_id"))
                if entrada is not None and row[0] <= entrada:
                    continue  # mesmo candle da entrada nunca fecha
                if float(row[3]) <= pos["stop"]:
                    self.ab.close_position(
                        name, symbol, min(pos["stop"], float(row[1])),
                        "STOP", fee=self.fee, slippage=self.slippage,
                        candle_id=row[0])
                    events.append(f"{name} fechou {symbol} STOP")
                    if not any(symbol in self.ab.wallet(n)["positions"]
                               for n in ("A", "B")):
                        self.opportunities.set_state(
                            symbol, "ENCERRADA", "saída por STOP")
                elif float(row[2]) >= pos["target"]:
                    self.ab.close_position(name, symbol, pos["target"],
                                           "TARGET", fee=self.fee,
                                           slippage=self.slippage,
                                           candle_id=row[0])
                    events.append(f"{name} fechou {symbol} TARGET")
                    if not any(symbol in self.ab.wallet(n)["positions"]
                               for n in ("A", "B")):
                        self.opportunities.set_state(
                            symbol, "ENCERRADA", "saída por TARGET")
        # Entradas: ranking por score e variação, mesmo sinal A/B.
        candidates = [
            (sym, row, sig, change)
            for sym, (row, sig, change) in self._signals.items()
            if sig.get("buy") is True
        ]
        candidates.sort(key=lambda x: (x[2]["score"], x[3]), reverse=True)
        # Envelope padronizado idempotente por candle: reprocessar o
        # mesmo sinal nao duplica registro nem entrada.
        for symbol, row, sig, _change in candidates:
            try:
                self.signal_registry.register(SignalEnvelope(
                    symbol, direction="long", timeframe="15m",
                    source="ultron-scanner", score=sig.get("score"),
                    candle_id=row[0], created_at=self._clock_fn()))
            except Exception:
                pass  # envelope falhar nao libera nada
        # Alertas pendentes: so avisam, sem autoridade de execucao.
        fired = self.pending_alerts.evaluate_all(
            prices=self._prices, now=self._clock_fn())
        if fired:
            self._alerts_fired.extend(fired)
            events.extend("ALERTA %s %s" % (a.symbol, a.kind)
                          for a in fired)
        # Filtro horario/evento: somente veto adicional fail-closed.
        decision = self.session_filter.evaluate(self._clock_fn())
        if not decision["allowed"]:
            for symbol, _row, _sig, _change in candidates:
                self.opportunities.set_state(
                    symbol, "BLOQUEADA",
                    "veto de sessao: " + decision["reason"])
            return " • ".join(events + [
                "Veto de sessão: " + decision["reason"]])
        if not self.entries_enabled:
            for symbol, _row, _sig, _change in candidates:
                self.opportunities.set_state(
                    symbol, "BLOQUEADA",
                    "modo híbrido pausado pelo usuário; análise continua")
            return " • ".join(events + ["Entradas pausadas pelo usuário"])
        for symbol, row, sig, change in candidates:
            opened = any(symbol in self.ab.wallet(n)["positions"]
                         for n in ("A", "B"))
            for name in ("A", "B"):
                outcome = self._try_entry_ab(name, symbol, row, sig)
                if outcome:
                    events.append(outcome)
            if any(symbol in self.ab.wallet(n)["positions"]
                   for n in ("A", "B")):
                self.opportunities.set_state(
                    symbol, "ENTRADA SIMULADA ABERTA",
                    "filtros aprovados; posição paper aberta em A/B")
            elif not opened:
                self.opportunities.set_state(
                    symbol, "BLOQUEADA",
                    "veto/bloqueio registrado na caixa A/B")
        return " • ".join(events) if events else "Scanner atualizado"

    def _try_entry_ab(self, name, symbol, row, sig):
        wallet = self.ab.wallet(name)
        if symbol in wallet["positions"]:
            return None
        if wallet["last_candles"].get(symbol) == row[0]:
            return None
        equity = self.ab.equity(name, self._prices)
        block = self.ab.entry_block_reason(name, symbol, equity)
        if block:
            self.ab.record_block(name, symbol, block)
            return f"{name} bloqueado {symbol}: {block}"
        risk_fraction = scaled_risk_fraction(name, sig.get("score"))
        sizing = {}
        cash = wallet["cash"]

        def risk_control():
            try:
                sizing.update(self._risk_fn(
                    equity, sig.get("price"), sig.get("atr"),
                    risk_fraction=risk_fraction, fee=self.fee,
                    slippage=self.slippage))
                sizing.update(cap_position_sizing(sizing, equity))
            except Exception as exc:
                return {"liberado": False,
                        "motivo": f"erro:{type(exc).__name__}"[:120],
                        "paper_only": PAPER_ONLY}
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
                  and sizing["estimated_loss_at_stop"]
                  <= sizing["risk_budget"] + 1e-9
                  and sizing["risk_budget"]
                  <= equity * WALLETS[name]["risk"] + 1e-9
                  and sizing["entry_cost"] <= cash + 1e-9
                  and sizing["entry_cost"]
                  <= equity * MAX_POSITION_NOTIONAL_FRACTION + 1e-9)
            return {"liberado": ok,
                    "motivo": "ok" if ok else "fora_dos_limites",
                    "paper_only": PAPER_ONLY}

        decision = veto_decide(
            {"engine_signal": True},
            lambda: self._sentinel_fn(
                sig, equity, day_start_equity=wallet["day_start"]),
            risk_control,
            context={"symbol": symbol, "candle_id": row[0],
                     "wallet": name, "price": sig.get("price")})
        if not decision["entrada_simulada"]:
            who = decision.get("responsavel", "veto")
            self.ab.record_block(name, symbol, "veto_" + str(who))
            return f"{name} veto {symbol}: {who}"
        pos, outcome = self.ab.open_position(
            name, symbol, sizing, score=sig.get("score"),
            candle_id=row[0],
            reason=f"sinal {sig.get('score')}/6", prices=self._prices)
        if pos:
            return f"{name} compra simulada {symbol}"
        return f"{name} bloqueado {symbol}: {outcome}"

    def scan_once(self):
        started = time.time()
        try:
            discovery = self.discover_symbols()
        except MarketNetworkError as exc:
            self.last_network_error = exc
            raise
        eligible = discovery["eligible"]
        batch = self._next_batch(eligible)
        self._signals = {}
        results = []
        pepe = None
        failures = []
        rejected = 0
        # Batch por ciclo: oportunidades gravam uma vez no fim, não
        # uma vez por símbolo (patch 5).
        with self.opportunities.batch():
            return self._scan_batch(batch, eligible, discovery, started,
                                    results, pepe, failures, rejected)

    def _scan_batch(self, batch, eligible, discovery, started,
                    results, pepe, failures, rejected):
        for entry in batch:
            symbol, change = entry["symbol"], entry["change"]
            try:
                klines = get_json("/api/v3/klines", {
                    "symbol": symbol, "interval": "5m", "limit": 300
                }, sleep=time.sleep)
                # Frescor pelo close_time do candle, não pelo relógio
                # da coleta; antigo/futuro/gap/duplicado/OHLC ruim
                # rejeita o símbolo neste ciclo (fail-closed).
                closed = validate_klines(klines, now_ms=time.time() * 1000)
                sig = indicators(klines,
                                 indicator_config=self.indicator_config)
            except CandleError:
                rejected += 1
                continue
            except MarketNetworkError as exc:
                failures.append(exc)
                if exc.category in ("rate_limit", "ip_bloqueado"):
                    self.last_network_error = exc
                    raise
                continue  # símbolo sem dado fresco: sem entrada/saída dele
            except (ValueError, KeyError, IndexError, TypeError):
                continue
            sig.update({"change_24h": change,
                        "volume_24h": entry["volume"],
                        "spread_pct": entry["spread_pct"]})
            tag = "COMPRA" if sig["buy"] else f'{sig["score"]}/6'
            results.append((symbol, sig["price"], change, tag))
            if symbol == "PEPEUSDT":
                self.last_market_state = sig["market_state"]
            self._signals[symbol] = (closed, sig, change)
            self._signal_cache[symbol] = sig
            if symbol == "PEPEUSDT":
                pepe = (closed, sig)
            self.opportunities.upsert(
                symbol, sig, plan=self._plan_for(sig),
                reason=(f"score {sig['score']}/6, RSI {sig['rsi']:.0f}, "
                        f"volume 24h US$ {entry['volume']/1e6:.1f}M, "
                        f"spread {entry['spread_pct'] if entry['spread_pct'] is not None else -1:.3f}%"))
            time.sleep(0.12)
        if batch and not results:
            exc = failures[0] if failures else MarketNetworkError(
                "resposta_invalida", "nenhum candle válido no lote")
            self.last_network_error = exc
            raise exc
        # Preços de todos os elegíveis p/ marcar posições fora do lote.
        self._prices = {e["symbol"]: e["price"] for e in eligible}
        self._prices.update({sym: price for sym, price, _c, _t in results})
        # Coleta válida agora: só então entradas podem ser avaliadas.
        # Se a coleta demorou além do limite, dado já nasce vencido e
        # nenhuma entrada abre neste ciclo (saídas com candle fresco
        # do próprio símbolo continuam permitidas em _paper_multi
        # apenas quando entries_enabled é desligado aqui).
        self.last_market_success_at = started
        self.last_network_error = failures[0] if failures else None
        entries_were_enabled = self.entries_enabled
        if not self.data_is_fresh():
            self.entries_enabled = False
        try:
            with self.ab.batch():
                trade_status = self._paper_multi(results, pepe) or "Scanner atualizado"
        finally:
            self.entries_enabled = entries_were_enabled
        if failures:
            trade_status += (
                f" • {len(failures)} símbolo(s) sem dado fresco "
                "neste ciclo, sem entrada neles")
        if rejected:
            trade_status += (
                f" • {rejected} símbolo(s) rejeitado(s) por qualidade/"
                "frescor de candle, sem entrada/saída neles")
        pprice = pepe[1]["price"] if pepe else self._prices.get("PEPEUSDT", 0)
        updated_at = datetime.now().strftime("%H:%M:%S")
        dash = self.dashboard_snapshot(
            mark_price=pprice or None, updated_at=updated_at)
        discarded = ", ".join(
            f"{k}={v}" for k, v in sorted(discovery["discarded"].items()))
        universe = (
            f"{discovery['discovered']} pares USDT descobertos, "
            f"{len(eligible)} elegíveis (volume 24h >= "
            f"US$ {self.min_volume/1e6:.0f}M, spread <= "
            f"{self.max_spread_pct}%), {len(results)} analisados neste "
            f"ciclo em lote rotativo, {len(self._signal_cache)} com "
            f"sinal em cache; descartados: {discarded or 'nenhum'}")
        lines = ["PAR             PREÇO              24H       SINAL"]
        for sym, price, change, tag in sorted(
                results, key=lambda x: x[3] != "COMPRA"):
            lines.append(f"{sym:12} {price:.8g}  {change:+.2f}%  {tag}")
        return {
            "cash": dash["cash"], "equity": dash["equity"],
            "pnl_day": dash["pnl_day"],
            "realized_pnl": dash["realized_pnl"],
            "unrealized_pnl": dash["unrealized_pnl"],
            "position": dash["position"],
            "position_text": dash["position_text"],
            "ab": dash["ab"],
            "updated_at": updated_at,
            "risk": dash["risk"],
            "pepe_price": f"{pprice:.8g} USDT" if pprice else "Sem dados",
            "pepe_signal": (str(pepe[1]["score"]) + "/6" if pepe
                            else "fora do lote"),
            "scanner": "\n".join(lines),
            "opportunities": format_opportunities(
                self.opportunities.snapshot()),
            "prices": dict(self._prices),
            "universe": universe,
            "network": self.network_status(),
            "indicators": dash["indicators"],
            "market_state": dash["market_state"],
            "indicators_text": dash["indicators_text"],
            "exposure": dash["exposure"],
            "exposure_pct": dash["exposure_pct"],
            "cash_pct": dash["cash_pct"],
            "status": trade_status + " • " + updated_at
        }
