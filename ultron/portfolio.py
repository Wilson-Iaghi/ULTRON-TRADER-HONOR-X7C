"""Paper Portfolio + Ledger + audit log (Fase 2), só paper trading.

Persistência local em JSON atômico com checksum e backup:
- gravação em arquivo temporário + fsync + os.replace (atômica);
- antes de substituir, a versão íntegra anterior vira ``.bak``;
- checksum SHA-256 do conteúdo: arquivo corrompido/adulterado é
  detectado na leitura e NUNCA apaga histórico nem inventa saldo:
  levanta PortfolioCorrompido e preserva os arquivos para inspeção.
  Recuperação automática só a partir do ``.bak`` íntegro, registrada
  como evento de auditoria;
- registros encerrados são imutáveis: correção só por evento de
  auditoria, nunca reescrevendo a operação;
- idempotência por ``trade_id``/``event_id``: repetir abertura,
  fechamento ou evento não duplica operação nem PnL.

Sem chave, sem rede, sem ordem real: PAPER_ONLY no núcleo.
"""
import copy
import csv
import hashlib
import io
import json
import math
import os
import threading
from contextlib import contextmanager
from datetime import datetime, timezone

from ultron.file_lock import StaleStateError, interprocess_lock

PAPER_ONLY = True
SCHEMA_VERSION = 1
MAX_AUDIT_EVENTS = 1000  # rotação do log; trades nunca são apagados


class PortfolioCorrompido(RuntimeError):
    """Estado persistido inválido: fail-closed, nada é inventado."""


def _agora():
    return datetime.now(timezone.utc).isoformat()


def _num(name, value, positivo=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} deve ser número")
    if not math.isfinite(value):
        raise ValueError(f"{name} deve ser finito")
    if positivo and value <= 0:
        raise ValueError(f"{name} deve ser positivo")
    return float(value)


def _checksum(payload):
    bruto = json.dumps(payload, sort_keys=True, ensure_ascii=False,
                       separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(bruto).hexdigest()


def _estado_inicial(initial_cash, day):
    return {
        "schema": SCHEMA_VERSION,
        "paper_only": True,
        "initial_cash": float(initial_cash),
        "cash": float(initial_cash),
        "position": None,
        "day": day,
        "day_start": float(initial_cash),
        "last_decision": None,
        "last_candle_id": None,
        "seq": 0,
        "trades": [],
        "audit": [],
    }


class PaperPortfolio:
    """Ledger simulado persistente. ``path=None`` = só memória (teste)."""

    paper_only = PAPER_ONLY

    def __init__(self, path=None, initial_cash=50.0, day=None):
        self.path = path
        self._lock = threading.RLock()
        self._initial_cash = _num("initial_cash", initial_cash, positivo=True)
        self._day = day or datetime.now(timezone.utc).date().isoformat()
        self.recovered_from_backup = False
        self._disk_checksum = None
        self._last_read_checksum = None
        self._dirty = False
        self._batch_depth = 0
        self._allow_overwrite = False
        self.state = self._load()

    # ---------- carga / gravação ----------
    def _read_file(self, path):
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
        if not isinstance(doc, dict) or "payload" not in doc:
            raise PortfolioCorrompido(f"{path}: formato desconhecido")
        if doc.get("checksum") != _checksum(doc["payload"]):
            raise PortfolioCorrompido(f"{path}: checksum não confere")
        self._last_read_checksum = doc.get("checksum")
        payload = doc["payload"]
        self._validate(payload, path)
        return payload

    def _validate(self, s, origem):
        try:
            ok = (
                s["schema"] == SCHEMA_VERSION and s["paper_only"] is True
                and math.isfinite(s["cash"]) and math.isfinite(s["day_start"])
                and math.isfinite(s["initial_cash"])
                and isinstance(s["trades"], list)
                and isinstance(s["audit"], list)
                and isinstance(s["seq"], int)
                and (s["position"] is None or isinstance(s["position"], dict))
            )
        except (KeyError, TypeError):
            ok = False
        if not ok:
            raise PortfolioCorrompido(f"{origem}: estado inválido")

    def _load(self):
        if not self.path or not os.path.exists(self.path):
            return _estado_inicial(self._initial_cash, self._day)
        try:
            state = self._read_file(self.path)
            self._disk_checksum = self._last_read_checksum
            return state
        except (PortfolioCorrompido, ValueError, OSError) as exc:
            backup = self.path + ".bak"
            if os.path.exists(backup):
                try:
                    state = self._read_file(backup)
                except (PortfolioCorrompido, ValueError, OSError):
                    raise PortfolioCorrompido(
                        f"estado e backup corrompidos, preservados: {exc}")
                self.recovered_from_backup = True
                self._allow_overwrite = True
                state["audit"].append({
                    "event_id": f"recovery-{len(state['audit']) + 1}",
                    "tipo": "recuperacao_backup", "ts": _agora(),
                    "detalhe": f"principal corrompido ({exc}); "
                               "backup íntegro restaurado"})
                return state
            raise PortfolioCorrompido(
                f"estado corrompido sem backup íntegro, preservado: {exc}")

    def _disk_checksum_now(self):
        if not self.path or not os.path.exists(self.path):
            return None
        try:
            with open(self.path, encoding="utf-8") as fh:
                return json.load(fh).get("checksum")
        except (OSError, ValueError, AttributeError):
            return "corrompido"

    def _reload_from_disk(self):
        self.state = self._read_file(self.path)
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
                    "portfolio mudou no disco (outro processo escreveu); "
                    "gravação velha recusada")
            doc = {"checksum": _checksum(self.state), "payload": self.state}
            texto = json.dumps(doc, ensure_ascii=False, indent=1)
            tmp = self.path + ".tmp"
            if os.path.exists(self.path):
                try:
                    self._read_file(self.path)
                except (PortfolioCorrompido, ValueError, OSError):
                    pass
                else:
                    with open(self.path, "rb") as src, \
                            open(self.path + ".bak", "wb") as dst:
                        dst.write(src.read())
            with open(tmp, "w", encoding="utf-8") as fh:
                fh.write(texto)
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

    def flush(self):
        """Grava só se mudou; flush velho recarrega em vez de apagar."""
        with self._lock:
            if not self.path:
                return False
            disk = self._disk_checksum_now()
            if disk != self._disk_checksum and not self._allow_overwrite:
                if disk is not None and disk != "corrompido":
                    self._reload_from_disk()
                    return False
                raise StaleStateError("portfolio sumiu/corrompeu no disco")
            if _checksum(self.state) == disk:
                self._dirty = False
                return False
            self._dirty = True
            self._save_locked()
            return True

    @contextmanager
    def batch(self):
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

    def _mutate(self, fn):
        """Aplica mudança e persiste; falha de gravação desfaz tudo."""
        with self._lock:
            anterior = copy.deepcopy(self.state)
            resultado = fn(self.state)
            if len(self.state.get("audit") or []) > MAX_AUDIT_EVENTS:
                del self.state["audit"][:-MAX_AUDIT_EVENTS]
            self._dirty = True
            if self._batch_depth:
                return resultado
            try:
                self._save_locked()
            except StaleStateError:
                self._reload_from_disk()
                raise
            except Exception:
                self.state = anterior
                self._dirty = False
                raise
            return resultado

    # ---------- consultas ----------
    @property
    def cash(self):
        return self.state["cash"]

    @property
    def position(self):
        return copy.deepcopy(self.state["position"])

    @property
    def day(self):
        return self.state["day"]

    @property
    def day_start(self):
        return self.state["day_start"]

    @property
    def last_decision(self):
        return copy.deepcopy(self.state["last_decision"])

    @property
    def last_candle_id(self):
        return self.state["last_candle_id"]

    def realized_pnl(self):
        return sum(t["pnl_liquido"] for t in self.state["trades"]
                   if t["status"] == "fechada")

    def equity(self, mark_price=None):
        total = self.state["cash"]
        pos = self.state["position"]
        if pos and mark_price is not None:
            total += pos["qty"] * _num("mark_price", mark_price, positivo=True)
        return total

    def unrealized_pnl(self, mark_price):
        pos = self.state["position"]
        if not pos:
            return 0.0
        return pos["qty"] * _num("mark_price", mark_price, positivo=True) \
            - pos["entry_cost"]

    def history(self):
        return copy.deepcopy(self.state["trades"])

    def audit_log(self):
        return copy.deepcopy(self.state["audit"])

    # ---------- mutações ----------
    def roll_day(self, day, equity_now):
        """Virada de dia explícita: novo day_start = patrimônio atual."""
        if day == self.state["day"]:
            return False
        equity_now = _num("equity_now", equity_now)

        def fn(s):
            s["audit"].append({
                "event_id": f"day-{day}", "tipo": "virada_dia", "ts": _agora(),
                "detalhe": f"{s['day']}->{day} day_start={equity_now:.8g}"})
            s["day"] = day
            s["day_start"] = equity_now
            return True
        return self._mutate(fn)

    def set_last_candle(self, candle_id):
        if self.state.get("last_candle_id") == candle_id:
            return  # dedupe: sem mudança, sem gravação
        def fn(s):
            s["last_candle_id"] = candle_id
        self._mutate(fn)

    def record_decision(self, decision):
        def fn(s):
            s["last_decision"] = copy.deepcopy(decision)
            ultimo = s["audit"][-1] if s["audit"] else {}
            if not decision.get("entrada_simulada") and not (
                    ultimo.get("tipo") == "bloqueio"
                    and ultimo.get("responsavel") == decision.get("responsavel")
                    and ultimo.get("detalhe") == decision.get("detalhe")):
                s["audit"].append({
                    "event_id": f"block-{len(s['audit']) + 1}",
                    "tipo": "bloqueio", "ts": _agora(),
                    "responsavel": decision.get("responsavel"),
                    "detalhe": decision.get("detalhe")})
        self._mutate(fn)

    def open_position(self, symbol, sizing, candle_id=None, ts=None):
        """Abre posição simulada já aprovada por Sentinel+Risk.

        Idempotente: se já há posição aberta com o mesmo trade_id
        derivado do candle, devolve a existente sem debitar de novo.
        """
        entry_cost = _num("entry_cost", sizing["entry_cost"], positivo=True)
        # Última linha de defesa: posição com stop <= 0, alvo abaixo
        # da entrada ou perda acima do orçamento nunca é aberta,
        # mesmo se o sizing vier adulterado de outra camada.
        _num("quantity", sizing["quantity"], positivo=True)
        entry_fill = _num("entry_fill", sizing["entry_fill"], positivo=True)
        stop_price = _num("stop_price", sizing["stop_price"], positivo=True)
        target_price = _num("target_price", sizing["target_price"],
                            positivo=True)
        if not stop_price < entry_fill < target_price:
            raise ValueError("stop/entrada/alvo inconsistentes")
        if sizing.get("paper_only") is not True:
            raise ValueError("sizing sem paper_only")
        perda = _num("estimated_loss_at_stop",
                     sizing.get("estimated_loss_at_stop", 0.0))
        orcamento = _num("risk_budget", sizing.get("risk_budget", 0.0))
        if perda > orcamento + 1e-9:
            raise ValueError("perda estimada acima do orçamento")

        def fn(s):
            trade_id = f"paper-{candle_id}" if candle_id is not None \
                else f"paper-seq-{s['seq'] + 1}"
            if s["position"] is not None:
                if s["position"]["trade_id"] == trade_id:
                    return copy.deepcopy(s["position"])
                raise ValueError("já existe posição aberta")
            if entry_cost > s["cash"] + 1e-9:
                raise ValueError("caixa insuficiente")
            s["seq"] += 1
            pos = {
                "trade_id": trade_id, "symbol": symbol, "status": "aberta",
                "entry": float(sizing["entry_fill"]),
                "qty": float(sizing["quantity"]),
                "stop": float(sizing["stop_price"]),
                "target": float(sizing["target_price"]),
                "entry_cost": entry_cost,
                "fee": float(sizing.get("fee", 0.0)),
                "slippage": float(sizing.get("slippage", 0.0)),
                "risk_budget": float(sizing.get("risk_budget", 0.0)),
                "estimated_loss_at_stop":
                    float(sizing.get("estimated_loss_at_stop", 0.0)),
                "opened_at": ts or _agora(), "candle_id": candle_id,
                "entry_candle_id": candle_id,
                "paper_only": True,
            }
            s["cash"] -= entry_cost
            s["position"] = pos
            s["audit"].append({
                "event_id": f"open-{trade_id}", "tipo": "abertura",
                "ts": pos["opened_at"], "trade_id": trade_id,
                "detalhe": f"{symbol} qty={pos['qty']:.8g} "
                           f"custo={entry_cost:.8g}"})
            return copy.deepcopy(pos)
        return self._mutate(fn)

    def close_position(self, exit_price, reason, fee=0.001,
                       slippage=0.0005, ts=None, candle_id=None):
        """Fecha a posição aberta; repetir o fecho não duplica PnL."""
        exit_price = _num("exit_price", exit_price, positivo=True)
        pos_atual = self.state["position"]
        if pos_atual is not None and candle_id is not None:
            entrada = pos_atual.get("entry_candle_id",
                                    pos_atual.get("candle_id"))
            if entrada is not None and candle_id <= entrada:
                return None  # saída só por candle posterior à entrada
        fee = _num("fee", fee)
        slippage = _num("slippage", slippage)

        def fn(s):
            pos = s["position"]
            if pos is None:
                # Idempotência: devolve o último fecho, sem novo crédito.
                fechadas = [t for t in s["trades"] if t["status"] == "fechada"]
                return copy.deepcopy(fechadas[-1]) if fechadas else None
            fill = exit_price * (1 - slippage)
            bruto = pos["qty"] * fill
            taxa_saida = bruto * fee
            liquido_recebido = bruto - taxa_saida
            pnl = liquido_recebido - pos["entry_cost"]
            trade = dict(pos)
            trade.update({
                "status": "fechada", "exit_price": exit_price,
                "exit_fill": fill, "reason": reason,
                "closed_at": ts or _agora(),
                "proceeds": liquido_recebido, "exit_fee": taxa_saida,
                "pnl_liquido": pnl,
            })
            s["cash"] += liquido_recebido
            s["position"] = None
            s["trades"].append(trade)
            s["audit"].append({
                "event_id": f"close-{pos['trade_id']}", "tipo": "fechamento",
                "ts": trade["closed_at"], "trade_id": pos["trade_id"],
                "detalhe": f"{reason} pnl={pnl:.8g}"})
            return copy.deepcopy(trade)
        return self._mutate(fn)

    def add_audit_event(self, event_id, tipo, detalhe):
        """Correção/observação só por evento; registro encerrado intacto."""
        def fn(s):
            if any(e["event_id"] == event_id for e in s["audit"]):
                return False
            s["audit"].append({"event_id": event_id, "tipo": tipo,
                               "ts": _agora(), "detalhe": detalhe})
            return True
        return self._mutate(fn)

    # ---------- exportação ----------
    def export_json(self):
        return json.dumps(
            {"paper_only": True, "initial_cash": self.state["initial_cash"],
             "cash": self.state["cash"], "position": self.state["position"],
             "realized_pnl": self.realized_pnl(),
             "trades": self.state["trades"], "audit": self.state["audit"]},
            ensure_ascii=False, indent=1)

    def export_csv(self):
        out = io.StringIO()
        campos = ["trade_id", "symbol", "status", "opened_at", "closed_at",
                  "entry", "qty", "stop", "target", "entry_cost",
                  "exit_price", "reason", "proceeds", "exit_fee",
                  "pnl_liquido"]
        writer = csv.DictWriter(out, fieldnames=campos, extrasaction="ignore")
        writer.writeheader()
        for trade in self.state["trades"]:
            writer.writerow(trade)
        if self.state["position"]:
            writer.writerow(self.state["position"])
        return out.getvalue()
