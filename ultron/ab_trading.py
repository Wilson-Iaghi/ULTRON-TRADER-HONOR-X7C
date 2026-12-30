"""Carteiras A/B multi-asset, só paper trading.

A: 50 USDT, risco até 0,5%/operação, teto agregado aberto 10%.
B: 50 USDT, risco até 2%/operação, teto agregado aberto 20%.
Até 10 posições simultâneas por carteira, uma por símbolo, valor
máximo de 20% da equity por posição nova, tamanho
proporcional ao score (risco = teto * score/6), trava diária
temporária de coleta em 100% do saldo/equity de referência do dia
por carteira (decisão de Wilson em 2026-12-30): perda menor não
bloqueia por essa trava; perda igual/maior bloqueia novas entradas.
Persistência JSON atômica
com checksum e backup; migração do ledger legado para a carteira A
sem descartar histórico. Sem chave, sem ordem real.
"""
import copy
import hashlib
import json
import math
import os
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

from ultron.file_lock import StaleStateError, interprocess_lock

PAPER_ONLY = True
SCHEMA = 1
WALLETS = {
    "A": {"initial": 50.0, "risk": 0.005, "agg_cap": 0.10},
    "B": {"initial": 50.0, "risk": 0.02, "agg_cap": 0.20},
}
MAX_POSITIONS = 10
DAILY_LOSS_LIMIT = 1.0  # fração da referência do dia (100%)
DAILY_LOSS_MODE = "coleta_temporaria_100pct"
# Teto de valor (notional) por posição nova: 20% da equity da carteira.
MAX_POSITION_NOTIONAL_FRACTION = 0.20
LOCAL_TZ = timezone(timedelta(hours=-3))  # America/Fortaleza, sem DST
MAX_AUDIT_EVENTS = 1000  # rotação do log; trades nunca são apagados


def _agora():
    return datetime.now(timezone.utc).isoformat()


def local_time_text(iso):
    """Horário de entrada em America/Fortaleza (UTC-3), rotulado."""
    if not iso:
        return "horário indisponível"
    try:
        dt = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except ValueError:
        return str(iso)[:16].replace("T", " ")
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(LOCAL_TZ).strftime("%d/%m %H:%M") + " (local)"


def cap_position_sizing(sizing, equity):
    """Limita o valor da posição a 20% da equity, escalando a quantidade.

    Preserva stop/alvo e proporcionalidade: quantidade, custo, perda
    estimada no stop e orçamento de risco caem pelo mesmo fator.
    Posições já abertas não passam por aqui (teto só p/ novas entradas).
    """
    out = dict(sizing)
    cap = equity * MAX_POSITION_NOTIONAL_FRACTION
    cost = float(out.get("entry_cost") or 0.0)
    out["notional_cap"] = cap
    out["notional_capped"] = False
    if cost > cap > 0:
        factor = cap / cost
        for key in ("quantity", "entry_cost", "estimated_loss_at_stop",
                    "risk_budget"):
            if isinstance(out.get(key), (int, float)):
                out[key] = float(out[key]) * factor
        out["notional_capped"] = True
    return out


def _checksum(payload):
    bruto = json.dumps(payload, sort_keys=True, ensure_ascii=False,
                       separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(bruto).hexdigest()


def _wallet_state(name, day):
    cfg = WALLETS[name]
    return {"name": name, "initial": cfg["initial"], "cash": cfg["initial"],
            "positions": {}, "trades": [], "audit": [], "day": day,
            "day_start": cfg["initial"], "seq": 0, "last_candles": {},
            "daily_loss_limit_fraction": DAILY_LOSS_LIMIT,
            "daily_loss_mode": DAILY_LOSS_MODE,
            "daily_loss_reference": cfg["initial"]}


class ABCorrompido(RuntimeError):
    pass


def _ensure_daily_loss_mode(state):
    """Registra modo de coleta sem inventar saldo nem apagar histórico."""
    state["daily_loss_limit_fraction"] = DAILY_LOSS_LIMIT
    state["daily_loss_mode"] = DAILY_LOSS_MODE
    for name, w in (state.get("wallets") or {}).items():
        mudou = (w.get("daily_loss_limit_fraction") != DAILY_LOSS_LIMIT
                 or w.get("daily_loss_mode") != DAILY_LOSS_MODE)
        w["daily_loss_limit_fraction"] = DAILY_LOSS_LIMIT
        w["daily_loss_mode"] = DAILY_LOSS_MODE
        referencia = w.get("day_start")
        if not isinstance(referencia, (int, float)) \
                or isinstance(referencia, bool) \
                or not math.isfinite(referencia) or referencia < 0:
            referencia = max(float(w.get("cash") or 0.0), 0.0)
            w["day_start"] = referencia
        w["daily_loss_reference"] = float(referencia)
        audit = w.setdefault("audit", [])
        if not any(e.get("event_id") ==
                             "trava-diaria-coleta-100pct" for e in audit):
            audit.append({
                "event_id": "trava-diaria-coleta-100pct",
                "tipo": "configuracao_risco", "ts": _agora(),
                "detalhe": "trava diária temporária de coleta: 100% da "
                           "referência do dia; demais controles ativos"})
    return state


class ABPortfolios:
    def __init__(self, path=None, day=None, legacy=None):
        self.path = path
        self._lock = threading.RLock()
        self._disk_checksum = None
        self._last_read_checksum = None
        self._dirty = False
        self._batch_depth = 0
        self._allow_overwrite = False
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
        return _ensure_daily_loss_mode(state)

    def _read(self, path):
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
        if doc.get("checksum") != _checksum(doc["payload"]):
            raise ABCorrompido("checksum não confere")
        self._last_read_checksum = doc.get("checksum")
        payload = doc["payload"]
        if payload.get("schema") != SCHEMA or not payload.get("paper_only"):
            raise ABCorrompido("estado inválido")
        return _ensure_daily_loss_mode(payload)

    def _load(self, legacy):
        if not self.path or not os.path.exists(self.path):
            state = self._initial(legacy)
            if self.path:
                self.state = state
                self._save_locked()
            return state
        try:
            state = self._read(self.path)
            self._disk_checksum = self._last_read_checksum
            return state
        except (ABCorrompido, ValueError, OSError, KeyError) as exc:
            backup = self.path + ".bak"
            if os.path.exists(backup):
                state = self._read(backup)
                self._allow_overwrite = True  # principal corrompido
                state["wallets"]["A"]["audit"].append(
                    {"event_id": "recovery-ab", "tipo": "recuperacao",
                     "ts": _agora(), "detalhe": str(exc)[:120]})
                return state
            raise ABCorrompido(f"estado A/B corrompido, preservado: {exc}")

    def _disk_checksum_now(self):
        if not self.path or not os.path.exists(self.path):
            return None
        try:
            with open(self.path, encoding="utf-8") as fh:
                return json.load(fh).get("checksum")
        except (OSError, ValueError, AttributeError):
            return "corrompido"

    def _reload_from_disk(self):
        state = self._read(self.path)
        self.state = state
        self._disk_checksum = self._last_read_checksum
        self._dirty = False
        self._allow_overwrite = False

    def _save_locked(self):
        if not self.path:
            self._dirty = False
            return
        with interprocess_lock(self.path + ".lock"):
            disk = self._disk_checksum_now()
            if disk != self._disk_checksum and not self._allow_overwrite:
                raise StaleStateError(
                    "estado A/B mudou no disco (outro processo escreveu); "
                    "gravação velha recusada para não apagar posição")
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
            self._disk_checksum = doc["checksum"]
            self._dirty = False
            self._allow_overwrite = False

    def _mutate(self, fn):
        with self._lock:
            anterior = copy.deepcopy(self.state)
            result = fn(self.state)
            for w in self.state["wallets"].values():
                if len(w.get("audit") or []) > MAX_AUDIT_EVENTS:
                    del w["audit"][:-MAX_AUDIT_EVENTS]
            self._dirty = True
            if self._batch_depth:
                return result  # batch: uma gravação no fim do ciclo
            try:
                self._save_locked()
            except StaleStateError:
                self._reload_from_disk()
                raise
            except Exception:
                self.state = anterior
                self._dirty = False
                raise
            return result

    @contextmanager
    def batch(self):
        """Agrupa mutações do ciclo numa gravação só (patch 5)."""
        with self._lock:
            self._batch_depth += 1
            try:
                yield self
            finally:
                self._batch_depth -= 1
                if self._batch_depth == 0 and self._dirty:
                    try:
                        self._save_locked()
                    except StaleStateError:
                        self._reload_from_disk()
                        raise

    def flush(self):
        """Grava só se mudou; flush velho nunca apaga o que o outro
        processo gravou — nesse caso recarrega do disco e descarta o
        estado local defasado. Devolve True se gravou."""
        with self._lock:
            if not self.path:
                return False
            disk = self._disk_checksum_now()
            if disk != self._disk_checksum and not self._allow_overwrite:
                if disk is not None and disk != "corrompido":
                    self._reload_from_disk()
                    return False
                raise StaleStateError("estado A/B sumiu/corrompeu no disco")
            if _checksum(self.state) == disk:
                self._dirty = False
                return False
            self._dirty = True
            self._save_locked()
            return True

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

    def open_risk_initial(self, name):
        """Perda estimada no stop calculada na abertura de cada posição."""
        w = self.state["wallets"][name]
        return sum(p.get("estimated_loss_at_stop", 0.0)
                   for p in w["positions"].values())

    def open_risk(self, name, prices=None):
        """Risco atual até o stop, do preço de marcação até o stop.

        Sem preço atual, usa a perda estimada inicial da posição.
        """
        w = self.state["wallets"][name]
        total = 0.0
        for sym, pos in w["positions"].items():
            price = (prices or {}).get(sym)
            if price:
                total += pos["qty"] * max(price - pos["stop"], 0.0)
            else:
                total += pos.get("estimated_loss_at_stop", 0.0)
        return total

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
                "open_risk": self.open_risk(name, prices),
                "open_risk_initial": self.open_risk_initial(name),
                "open_risk_pct": self.open_risk(name, prices) / equity * 100
                if equity else 0.0,
                "daily_loss_limit_fraction": DAILY_LOSS_LIMIT,
                "daily_loss_mode": DAILY_LOSS_MODE,
                "daily_loss_reference": w.get(
                    "daily_loss_reference", w["day_start"]),
                "daily_loss_limit_value": w.get(
                    "daily_loss_reference", w["day_start"]) * DAILY_LOSS_LIMIT,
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
                    # Referência nunca negativa: equity zerada/negativa
                    # mantém trava fechada até nova referência válida.
                    w["day_start"] = max(self.equity(name, prices), 0.0)
                    w["daily_loss_reference"] = w["day_start"]
                    w["daily_loss_limit_fraction"] = DAILY_LOSS_LIMIT
                    w["daily_loss_mode"] = DAILY_LOSS_MODE
        self._mutate(fn)

    def entry_block_reason(self, name, symbol, equity):
        w = self.state["wallets"][name]
        if symbol in w["positions"]:
            return "duplicado"
        if len(w["positions"]) >= MAX_POSITIONS:
            return "max_posicoes"
        referencia = w.get("daily_loss_reference", w.get("day_start"))
        if isinstance(equity, bool) or not isinstance(equity, (int, float)) \
                or not math.isfinite(equity) \
                or isinstance(referencia, bool) \
                or not isinstance(referencia, (int, float)) \
                or not math.isfinite(referencia) or referencia <= 0:
            return "perda_diaria"
        if equity <= referencia * (1 - DAILY_LOSS_LIMIT):
            return "perda_diaria"
        return None

    def open_position(self, name, symbol, sizing, score, candle_id=None,
                      reason="", ts=None, prices=None):
        """Última porta de risco: revalida tudo, sob lock, fail-closed.

        Nenhuma convenção do chamador é confiável: finitude, sizing
        positivo e consistente, stop<entry<target, teto de valor 20%,
        risco por operação da carteira, teto agregado A/B e caixa são
        conferidos aqui dentro da trava. Rejeição não toca o caixa.
        """
        with self._lock:
            return self._open_position_locked(
                name, symbol, sizing, score, candle_id, reason, ts, prices)

    def _open_position_locked(self, name, symbol, sizing, score,
                              candle_id, reason, ts, prices):
        if name not in WALLETS or not isinstance(symbol, str) or not symbol:
            return None, "carteira_ou_simbolo_invalido"
        cfg = WALLETS[name]
        equity = self.equity(name, prices)
        cash = self.state["wallets"][name]["cash"]

        def reject(code):
            self._record_block(name, symbol, code)
            return None, code

        def num(key):
            v = sizing.get(key) if isinstance(sizing, dict) else None
            if isinstance(v, bool) or not isinstance(v, (int, float)) \
                    or not math.isfinite(v):
                return None
            return float(v)

        if not isinstance(sizing, dict) or sizing.get("paper_only") is not True:
            return reject("sem_paper_only")
        if isinstance(score, bool) or not isinstance(score, int) \
                or not 0 <= score <= 6:
            return reject("score_invalido")
        if math.isfinite(equity) and equity <= 0:
            return reject("perda_diaria")
        if not math.isfinite(equity) \
                or not math.isfinite(cash) or cash < 0:
            return reject("patrimonio_invalido")
        qty, entry = num("quantity"), num("entry_fill")
        stop, target = num("stop_price"), num("target_price")
        cost, budget = num("entry_cost"), num("risk_budget")
        loss = num("estimated_loss_at_stop")
        fee = num("fee") if "fee" in sizing else 0.0
        slip = num("slippage") if "slippage" in sizing else 0.0
        if None in (qty, entry, stop, target, cost, budget, loss, fee, slip) \
                or min(qty, entry, stop, target, cost, budget, loss) <= 0 \
                or not (0 <= fee < 0.1) or not (0 <= slip < 0.1):
            return reject("sizing_invalido")
        if not stop < entry < target:
            return reject("stop_entrada_alvo_invalido")
        # Consistência: custo e perda não podem ser subdeclarados.
        if cost < 0.95 * qty * entry or \
                cost > 1.05 * qty * entry * (1 + fee) + 1e-9:
            return reject("custo_inconsistente")
        if loss < 0.95 * qty * (entry - stop) or loss > budget + 1e-9:
            return reject("perda_inconsistente")
        # Teto de valor 20%: escala para baixo (comportamento atual) e
        # confere o resultado; nunca escala para cima. Risco é
        # conferido já escalado, como a posição realmente abriria.
        sizing = cap_position_sizing(dict(sizing), equity)
        if sizing["entry_cost"] > equity * MAX_POSITION_NOTIONAL_FRACTION + 1e-9:
            return reject("teto_valor_20pct")
        block = self.entry_block_reason(name, symbol, equity)
        if block:
            return reject(block)
        # Risco por operação: orçamento e perda dentro do teto da carteira.
        if sizing["risk_budget"] > equity * cfg["risk"] + 1e-9 or \
                sizing["estimated_loss_at_stop"] > equity * cfg["risk"] + 1e-9:
            return reject("risco_por_operacao")
        if self.open_risk(name, prices) + sizing["estimated_loss_at_stop"] \
                > equity * cfg["agg_cap"] + 1e-9:
            return reject("teto_agregado")
        if sizing["entry_cost"] > cash + 1e-9:
            return reject("sem_caixa")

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
                "notional_cap": sizing.get("notional_cap"),
                "notional_capped": bool(sizing.get("notional_capped")),
                "opened_at": ts or _agora(), "candle_id": candle_id,
                "entry_candle_id": candle_id,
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
        audit = self.state["wallets"][name]["audit"]
        if audit and audit[-1].get("tipo") == "bloqueio" and \
                audit[-1].get("symbol") == symbol and \
                audit[-1].get("detalhe") == reason:
            return False  # dedupe: mesmo bloqueio repetido não grava
        def fn(s):
            w = s["wallets"][name]
            w["audit"].append({
                "event_id": f"block-{name}-{len(w['audit']) + 1}",
                "tipo": "bloqueio", "ts": _agora(), "symbol": symbol,
                "responsavel": reason, "detalhe": reason})
        self._mutate(fn)
        return True

    def record_block(self, name, symbol, reason):
        return self._record_block(name, symbol, reason)

    def close_position(self, name, symbol, exit_price, reason,
                       fee=0.001, slippage=0.0005, ts=None, candle_id=None):
        if isinstance(exit_price, bool) or \
                not isinstance(exit_price, (int, float)) or \
                not math.isfinite(exit_price) or exit_price <= 0:
            return None
        pos_atual = self.state["wallets"][name]["positions"].get(symbol)
        if pos_atual is not None and candle_id is not None:
            entrada = pos_atual.get("entry_candle_id",
                                    pos_atual.get("candle_id"))
            if entrada is not None and candle_id <= entrada:
                return None  # saída só por candle posterior à entrada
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
            "posições {npos}/10 valor máx {notional:.0f}%/posição "
            "risco atual até stop {risk:.2f} USDT ({rp:.1f}%; inicial "
            "{risk0:.2f}) drawdown dia {dd:+.1f}% operações {ops}".format(
                n=name, r=WALLETS[name]["risk"] * 100,
                cap=WALLETS[name]["agg_cap"] * 100, eq=s["equity"],
                cash=s["cash"], pnl=s["pnl_day"],
                npos=len(s["positions"]), risk=s["open_risk"],
                notional=MAX_POSITION_NOTIONAL_FRACTION * 100,
                risk0=s.get("open_risk_initial", s["open_risk"]),
                rp=s["open_risk_pct"], dd=s["drawdown_day_pct"],
                ops=s["ops"]))
        for sym, pos in sorted(s["positions"].items()):
            price = prices.get(sym)
            pnl = (pos["qty"] * price - pos["entry_cost"]
                   if price else None)
            lines.append(
                "  ABERTA {sym} {when} entrada {entry:.8g} qtd {qty:.8g} "
                "valor {cost:.2f} stop {stop:.8g} alvo {target:.8g} "
                "risco inicial {rb:.2f} USDT ({rp:.2f}%) risco atual "
                "até stop {rcur} score {score}/6 "
                "{reason} atual {cur} PnL {pnl}".format(
                    sym=sym,
                    when=local_time_text(pos.get("opened_at")),
                    entry=pos["entry"], qty=pos["qty"],
                    cost=pos["entry_cost"], stop=pos["stop"],
                    target=pos["target"], rb=pos["risk_budget"],
                    rp=pos.get("risk_pct", 0), score=pos.get("score"),
                    reason=pos.get("reason") or "",
                    rcur=(f"{pos['qty'] * max(price - pos['stop'], 0.0):.2f} USDT"
                          if price else "indisponível"),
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
