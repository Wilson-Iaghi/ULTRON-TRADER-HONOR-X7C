"""Carteiras A/B multi-asset, só paper trading.

A: 50 USDT, risco até 0,5%/operação, teto agregado aberto 10%.
B: 50 USDT, risco até 2%/operação, teto agregado aberto 20%.
Até 10 posições simultâneas por carteira, uma por símbolo, tamanho
proporcional ao score (risco = teto * score/6), perda diária máxima
15% por carteira bloqueia novas entradas. Persistência JSON atômica
com checksum e backup; migração do ledger legado para a carteira A
sem descartar histórico. Sem chave, sem ordem real.
"""
import copy
import hashlib
import json
import math
import os
import threading
from datetime import datetime, timezone

PAPER_ONLY = True
SCHEMA = 1
WALLETS = {
    "A": {"initial": 50.0, "risk": 0.005, "agg_cap": 0.10},
    "B": {"initial": 50.0, "risk": 0.02, "agg_cap": 0.20},
}
MAX_POSITIONS = 10
DAILY_LOSS_LIMIT = 0.15


def _agora():
    return datetime.now(timezone.utc).isoformat()


def _checksum(payload):
    bruto = json.dumps(payload, sort_keys=True, ensure_ascii=False,
                       separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(bruto).hexdigest()


def _wallet_state(name, day):
    cfg = WALLETS[name]
    return {"name": name, "initial": cfg["initial"], "cash": cfg["initial"],
            "positions": {}, "trades": [], "audit": [], "day": day,
            "day_start": cfg["initial"], "seq": 0, "last_candles": {}}


class ABCorrompido(RuntimeError):
    pass


class ABPortfolios:
    def __init__(self, path=None, day=None, legacy=None):
        self.path = path
        self._lock = threading.RLock()
        self._day = day or datetime.now(timezone.utc).date().isoformat()
        self.state = self._load(legacy)

    # ---------- persistência ----------
    def _initial(self, legacy):
        state = {"schema": SCHEMA, "paper_only": True,
                 "wallets": {n: _wallet_state(n, self._day) for n in WALLETS}}
        if legacy:
            a = state["wallets"]["A"]
            a["cash"] = float(legacy.get("cash", a["cash"]))
            a["day_start"] = float(legacy.get("day_start", a["day_start"]))
            a["day"] = legacy.get("day") or self._day
            a["trades"] = copy.deepcopy(legacy.get("trades") or [])
            a["audit"] = copy.deepcopy(legacy.get("audit") or [])
            pos = legacy.get("position")
            if pos:
                a["positions"][pos["symbol"]] = copy.deepcopy(pos)
            a["audit"].append({"event_id": "migracao-legado",
                               "tipo": "migracao", "ts": _agora(),
                               "detalhe": "ledger PEPE legado migrado "
                                          "para carteira A"})
        return state

    def _read(self, path):
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
        if doc.get("checksum") != _checksum(doc["payload"]):
            raise ABCorrompido("checksum não confere")
        payload = doc["payload"]
        if payload.get("schema") != SCHEMA or not payload.get("paper_only"):
            raise ABCorrompido("estado inválido")
        return payload

    def _load(self, legacy):
        if not self.path or not os.path.exists(self.path):
            state = self._initial(legacy)
            if self.path:
                self.state = state
                self._save_locked()
            return state
        try:
            return self._read(self.path)
        except (ABCorrompido, ValueError, OSError, KeyError) as exc:
            backup = self.path + ".bak"
            if os.path.exists(backup):
                state = self._read(backup)
                state["wallets"]["A"]["audit"].append(
                    {"event_id": "recovery-ab", "tipo": "recuperacao",
                     "ts": _agora(), "detalhe": str(exc)[:120]})
                return state
            raise ABCorrompido(f"estado A/B corrompido, preservado: {exc}")

    def _save_locked(self):
        if not self.path:
            return
        doc = {"checksum": _checksum(self.state), "payload": self.state}
        if os.path.exists(self.path):
            try:
                self._read(self.path)
            except Exception:
                pass
            else:
                with open(self.path, "rb") as src, \
                        open(self.path + ".bak", "wb") as dst:
                    dst.write(src.read())
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(doc, ensure_ascii=False, indent=1))
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, self.path)
        try:
            fd = os.open(os.path.dirname(os.path.abspath(self.path)),
                         os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        except OSError:
            pass

    def _mutate(self, fn):
        with self._lock:
            anterior = copy.deepcopy(self.state)
            result = fn(self.state)
            try:
                self._save_locked()
            except Exception:
                self.state = anterior
                raise
            return result

    def flush(self):
        with self._lock:
            self._save_locked()

    # ---------- consultas ----------
    def wallet(self, name):
        return copy.deepcopy(self.state["wallets"][name])

    def equity(self, name, prices=None):
        w = self.state["wallets"][name]
        total = w["cash"]
        for sym, pos in w["positions"].items():
            price = (prices or {}).get(sym)
            total += pos["qty"] * price if price else pos["entry_cost"]
        return total

    def open_risk(self, name):
        w = self.state["wallets"][name]
        return sum(p.get("estimated_loss_at_stop", 0.0)
                   for p in w["positions"].values())

    def summary(self, prices=None):
        out = {}
        for name in WALLETS:
            w = self.state["wallets"][name]
            equity = self.equity(name, prices)
            out[name] = {
                "equity": equity, "cash": w["cash"],
                "pnl_day": equity - w["day_start"],
                "drawdown_day_pct": (equity / w["day_start"] - 1) * 100
                if w["day_start"] else 0.0,
                "positions": copy.deepcopy(w["positions"]),
                "trades": copy.deepcopy(w["trades"]),
                "open_risk": self.open_risk(name),
                "open_risk_pct": self.open_risk(name) / equity * 100
                if equity else 0.0,
                "ops": len(w["trades"]),
                "blocks": [e for e in w["audit"]
                           if e.get("tipo") == "bloqueio"],
            }
        return out

    # ---------- regras ----------
    def roll_day(self, day, prices=None):
        def fn(s):
            for name, w in s["wallets"].items():
                if w["day"] != day:
                    w["day"] = day
                    w["day_start"] = self.equity(name, prices)
        self._mutate(fn)

    def entry_block_reason(self, name, symbol, equity):
        w = self.state["wallets"][name]
        if symbol in w["positions"]:
            return "duplicado"
        if len(w["positions"]) >= MAX_POSITIONS:
            return "max_posicoes"
        if equity <= w["day_start"] * (1 - DAILY_LOSS_LIMIT):
            return "perda_diaria"
        return None

    def open_position(self, name, symbol, sizing, score, candle_id=None,
                      reason="", ts=None):
        cfg = WALLETS[name]
        equity = self.equity(name)
        block = self.entry_block_reason(name, symbol, equity)
        if block:
            self._record_block(name, symbol, block)
            return None, block
        # Teto agregado: risco aberto + novo <= cap * equity.
        if self.open_risk(name) + sizing["estimated_loss_at_stop"] \
                > equity * cfg["agg_cap"] + 1e-9:
            self._record_block(name, symbol, "teto_agregado")
            return None, "teto_agregado"
        if sizing["entry_cost"] > self.state["wallets"][name]["cash"] + 1e-9:
            self._record_block(name, symbol, "sem_caixa")
            return None, "sem_caixa"
        if sizing.get("paper_only") is not True:
            self._record_block(name, symbol, "sem_paper_only")
            return None, "sem_paper_only"

        def fn(s):
            w = s["wallets"][name]
            if candle_id is not None and \
                    w["last_candles"].get(symbol) == candle_id and \
                    symbol in w["positions"]:
                return copy.deepcopy(w["positions"][symbol]), "idempotente"
            w["seq"] += 1
            pos = {
                "trade_id": f"{name}-{symbol}-{candle_id or w['seq']}",
                "wallet": name, "symbol": symbol, "status": "aberta",
                "entry": float(sizing["entry_fill"]),
                "qty": float(sizing["quantity"]),
                "stop": float(sizing["stop_price"]),
                "target": float(sizing["target_price"]),
                "entry_cost": float(sizing["entry_cost"]),
                "fee": float(sizing.get("fee", 0.0)),
                "slippage": float(sizing.get("slippage", 0.0)),
                "risk_budget": float(sizing["risk_budget"]),
                "risk_pct": float(sizing["risk_budget"]) / equity * 100
                if equity else 0.0,
                "estimated_loss_at_stop":
                    float(sizing["estimated_loss_at_stop"]),
                "score": score, "reason": reason,
                "opened_at": ts or _agora(), "candle_id": candle_id,
                "paper_only": True,
            }
            w["cash"] -= pos["entry_cost"]
            w["positions"][symbol] = pos
            if candle_id is not None:
                w["last_candles"][symbol] = candle_id
            w["audit"].append({"event_id": "open-" + pos["trade_id"],
                               "tipo": "abertura", "ts": pos["opened_at"],
                               "trade_id": pos["trade_id"],
                               "detalhe": f"{symbol} score={score}/6"})
            return copy.deepcopy(pos), "aberta"
        return self._mutate(fn)

    def _record_block(self, name, symbol, reason):
        def fn(s):
            w = s["wallets"][name]
            w["audit"].append({
                "event_id": f"block-{name}-{len(w['audit']) + 1}",
                "tipo": "bloqueio", "ts": _agora(), "symbol": symbol,
                "responsavel": reason, "detalhe": reason})
        self._mutate(fn)

    def record_block(self, name, symbol, reason):
        self._record_block(name, symbol, reason)

    def close_position(self, name, symbol, exit_price, reason,
                       fee=0.001, slippage=0.0005, ts=None):
        def fn(s):
            w = s["wallets"][name]
            pos = w["positions"].pop(symbol, None)
            if pos is None:
                return None
            fill = exit_price * (1 - slippage)
            bruto = pos["qty"] * fill
            taxa = bruto * fee
            recebido = bruto - taxa
            trade = dict(pos)
            trade.update({"status": "fechada", "exit_price": exit_price,
                          "exit_fill": fill, "reason": reason,
                          "closed_at": ts or _agora(),
                          "proceeds": recebido, "exit_fee": taxa,
                          "pnl_liquido": recebido - pos["entry_cost"]})
            w["cash"] += recebido
            w["trades"].append(trade)
            w["audit"].append({"event_id": "close-" + pos["trade_id"],
                               "tipo": "fechamento",
                               "ts": trade["closed_at"],
                               "trade_id": pos["trade_id"],
                               "detalhe": f"{reason} "
                                          f"pnl={trade['pnl_liquido']:.8g}"})
            return copy.deepcopy(trade)
        return self._mutate(fn)


def scaled_risk_fraction(wallet, score):
    """Risco proporcional ao score, nunca acima do teto da carteira."""
    base = WALLETS[wallet]["risk"]
    frac = max(0.0, min(1.0, (score or 0) / 6.0))
    return base * frac


def format_ab(summary, prices=None, ranking=None, universe=""):
    prices = prices or {}
    lines = []
    if universe:
        lines.append("Universo analisado: " + universe)
    for name in ("A", "B"):
        s = summary[name]
        lines.append(
            "Carteira {n} (risco até {r:.1f}%/trade, teto {cap:.0f}%): "
            "equity {eq:.2f} caixa {cash:.2f} PnL dia {pnl:+.2f} "
            "posições {npos}/10 risco aberto {risk:.2f} USDT "
            "({rp:.1f}%) drawdown dia {dd:+.1f}% operações {ops}".format(
                n=name, r=WALLETS[name]["risk"] * 100,
                cap=WALLETS[name]["agg_cap"] * 100, eq=s["equity"],
                cash=s["cash"], pnl=s["pnl_day"],
                npos=len(s["positions"]), risk=s["open_risk"],
                rp=s["open_risk_pct"], dd=s["drawdown_day_pct"],
                ops=s["ops"]))
        for sym, pos in sorted(s["positions"].items()):
            price = prices.get(sym)
            pnl = (pos["qty"] * price - pos["entry_cost"]
                   if price else None)
            lines.append(
                "  ABERTA {sym} {when} entrada {entry:.8g} qtd {qty:.8g} "
                "valor {cost:.2f} stop {stop:.8g} alvo {target:.8g} "
                "risco {rb:.2f} USDT ({rp:.2f}%) score {score}/6 "
                "{reason} atual {cur} PnL {pnl}".format(
                    sym=sym,
                    when=(pos.get("opened_at") or "")[:16].replace("T", " "),
                    entry=pos["entry"], qty=pos["qty"],
                    cost=pos["entry_cost"], stop=pos["stop"],
                    target=pos["target"], rb=pos["risk_budget"],
                    rp=pos.get("risk_pct", 0), score=pos.get("score"),
                    reason=pos.get("reason") or "",
                    cur=f"{price:.8g}" if price else "indisponível",
                    pnl=f"{pnl:+.4f}" if pnl is not None else "indisponível"))
        for trade in reversed(s["trades"][-5:]):
            lines.append(
                "  FECHADA {sym} entrada {entry:.8g} saída {exit:.8g} "
                "{reason} taxas {fees:.4f} PnL {pnl:+.4f} USDT".format(
                    sym=trade["symbol"], entry=trade["entry"],
                    exit=trade["exit_price"], reason=trade["reason"],
                    fees=trade.get("exit_fee", 0),
                    pnl=trade["pnl_liquido"]))
        if s["blocks"]:
            last = s["blocks"][-1]
            lines.append("  Último bloqueio: {} {} (total {})".format(
                last.get("symbol") or "", last.get("detalhe") or "",
                len(s["blocks"])))
    if ranking:
        lines.append("Ranking: " + ranking)
    return "\n".join(lines)
