"""Caixa de Oportunidades persistente, só paper trading.

Registra cada moeda analisada com plano simulado (entrada, stop, alvo,
quantidade/valor com teto de 20%, risco, taxas e slippage estimados),
justificativa e estado. Sobrevive a fechar/reabrir; escrita atômica
com checksum e backup, sem apagar registros anteriores.
"""
import copy
import hashlib
import json
import os
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

from ultron.file_lock import StaleStateError, interprocess_lock

from ultron.ab_trading import local_time_text

PAPER_ONLY = True
STATES = ("OBSERVANDO", "OPORTUNIDADE", "ENTRADA SIMULADA ABERTA",
          "BLOQUEADA", "EXPIRADA", "ENCERRADA")
EXPIRY_MINUTES = 30
MAX_ITEMS = 200  # rotação: expiradas/encerradas antigas saem primeiro


def _agora():
    return datetime.now(timezone.utc).isoformat()


def _checksum(payload):
    bruto = json.dumps(payload, sort_keys=True, ensure_ascii=False,
                       separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(bruto).hexdigest()


class OpportunityBook:
    def __init__(self, path=None):
        self.path = path
        self._lock = threading.RLock()
        self.items = {}
        self._disk_checksum = None
        self._last_read_checksum = None
        self._dirty = False
        self._batch_depth = 0
        self._allow_overwrite = False
        if path and os.path.exists(path):
            try:
                self.items = self._read(path)
                self._disk_checksum = self._last_read_checksum
            except Exception:
                backup = path + ".bak"
                if os.path.exists(backup):
                    self.items = self._read(backup)
                    self._allow_overwrite = True

    def _read(self, path):
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
        if doc.get("checksum") != _checksum(doc["payload"]):
            raise ValueError("checksum não confere")
        self._last_read_checksum = doc.get("checksum")
        return doc["payload"].get("items") or {}

    def _payload(self):
        return {"items": self.items, "paper_only": True}

    def _disk_checksum_now(self):
        if not self.path or not os.path.exists(self.path):
            return None
        try:
            with open(self.path, encoding="utf-8") as fh:
                return json.load(fh).get("checksum")
        except (OSError, ValueError, AttributeError):
            return "corrompido"

    def _prune(self):
        if len(self.items) <= MAX_ITEMS:
            return
        ordem = {"EXPIRADA": 0, "ENCERRADA": 1, "OBSERVANDO": 2,
                 "BLOQUEADA": 3, "OPORTUNIDADE": 4,
                 "ENTRADA SIMULADA ABERTA": 5}
        candidatos = sorted(
            self.items.values(),
            key=lambda i: (ordem.get(i.get("state"), 9),
                           i.get("updated_at") or ""))
        for item in candidatos[:len(self.items) - MAX_ITEMS]:
            if item.get("state") != "ENTRADA SIMULADA ABERTA":
                self.items.pop(item.get("symbol"), None)

    def _save(self):
        if not self.path:
            self._dirty = False
            return
        if self._batch_depth:
            self._dirty = True
            return  # batch: grava uma vez no fim do ciclo
        with interprocess_lock(self.path + ".lock"):
            disk = self._disk_checksum_now()
            if disk != self._disk_checksum and not self._allow_overwrite:
                raise StaleStateError(
                    "oportunidades mudaram no disco; gravação velha recusada")
            self._prune()
            doc = {"checksum": _checksum(self._payload()),
                   "payload": self._payload()}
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
            self._disk_checksum = doc["checksum"]
            self._dirty = False
            self._allow_overwrite = False

    @contextmanager
    def batch(self):
        with self._lock:
            self._batch_depth += 1
            try:
                yield self
            finally:
                self._batch_depth -= 1
                if self._batch_depth == 0 and self._dirty:
                    self._dirty = False
                    self._save()

    def upsert(self, symbol, signal, plan=None, state=None, reason="",
               ts=None):
        with self._lock:
            item = self.items.get(symbol, {})
            item.update({
                "symbol": symbol,
                "price": signal.get("price"),
                "score": signal.get("score"),
                "change_24h": signal.get("change_24h"),
                "volume_24h": signal.get("volume_24h"),
                "spread_pct": signal.get("spread_pct"),
                "rsi": signal.get("rsi"),
                "plan": plan or item.get("plan"),
                "reason": reason or item.get("reason", ""),
                "updated_at": ts or _agora(),
                "paper_only": True,
            })
            if state:
                item["state"] = state
            elif item.get("state") not in (
                    "ENTRADA SIMULADA ABERTA", "ENCERRADA"):
                item["state"] = ("OPORTUNIDADE" if signal.get("buy")
                                 else "OBSERVANDO")
            self.items[symbol] = item
            self._save()
            return copy.deepcopy(item)

    def set_state(self, symbol, state, reason=""):
        with self._lock:
            if symbol not in self.items:
                return None
            self.items[symbol]["state"] = state
            if reason:
                self.items[symbol]["reason"] = reason
            self.items[symbol]["updated_at"] = _agora()
            self._save()
            return copy.deepcopy(self.items[symbol])

    def expire_stale(self, now=None):
        now = now or datetime.now(timezone.utc)
        changed = False
        with self._lock:
            for item in self.items.values():
                if item.get("state") in ("OBSERVANDO", "OPORTUNIDADE",
                                         "BLOQUEADA"):
                    try:
                        updated = datetime.fromisoformat(
                            item["updated_at"].replace("Z", "+00:00"))
                    except (KeyError, ValueError):
                        continue
                    if now - updated > timedelta(minutes=EXPIRY_MINUTES):
                        item["state"] = "EXPIRADA"
                        changed = True
            if changed:
                self._save()
        return changed

    def snapshot(self):
        self.expire_stale()
        order = {name: i for i, name in enumerate(
            ("ENTRADA SIMULADA ABERTA", "OPORTUNIDADE", "BLOQUEADA",
             "OBSERVANDO", "ENCERRADA", "EXPIRADA"))}
        return sorted((copy.deepcopy(i) for i in self.items.values()),
                      key=lambda i: (order.get(i.get("state"), 9),
                                     -(i.get("score") or 0),
                                     i.get("symbol") or ""))

    def flush(self):
        """Grava só se mudou; flush velho recarrega em vez de apagar."""
        with self._lock:
            if not self.path:
                return False
            disk = self._disk_checksum_now()
            if disk != self._disk_checksum and not self._allow_overwrite:
                if disk is not None and disk != "corrompido":
                    self.items = self._read(self.path)
                    self._disk_checksum = self._last_read_checksum
                    self._dirty = False
                    return False
                raise StaleStateError("oportunidades sumiram do disco")
            if _checksum(self._payload()) == disk and not self._dirty:
                return False
            self._dirty = False
            self._save()
            return True


def format_opportunities(items, limit=15):
    if not items:
        return ("Nenhuma oportunidade registrada ainda. Toque em INICIAR "
                "para o scanner global analisar os pares elegíveis.")
    lines = []
    for item in items[:limit]:
        plan = item.get("plan") or {}
        rr = ""
        if plan.get("entry") and plan.get("stop") and plan.get("target"):
            risk = plan["entry"] - plan["stop"]
            if risk > 0:
                rr = f" R/R {(plan['target'] - plan['entry']) / risk:.1f}"
        lines.append(
            "{state} {sym} preço {price:.8g} score {score}/6 "
            "24h {change:+.2f}% atualizado {when}".format(
                state=item.get("state"), sym=item.get("symbol"),
                price=item.get("price") or 0, score=item.get("score"),
                change=item.get("change_24h") or 0,
                when=local_time_text(item.get("updated_at"))))
        if plan:
            lines.append(
                "  plano entrada {entry:.8g} stop {stop:.8g} alvo "
                "{target:.8g}{rr} qtd {qty:.8g} valor {cost:.2f} USDT "
                "risco {risk:.2f} taxas/slippage est. {fees:.4f}".format(
                    entry=plan.get("entry") or 0, stop=plan.get("stop") or 0,
                    target=plan.get("target") or 0, rr=rr,
                    qty=plan.get("qty") or 0, cost=plan.get("cost") or 0,
                    risk=plan.get("risk") or 0,
                    fees=plan.get("fees_slippage") or 0))
        if item.get("reason"):
            lines.append("  justificativa: " + str(item["reason"])[:220])
    if len(items) > limit:
        lines.append(f"… e mais {len(items) - limit} registradas.")
    return "\n".join(lines)
