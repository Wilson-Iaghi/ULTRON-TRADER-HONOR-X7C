"""Alertas pendentes por nivel/horario (conceito limpo X-Bot).

Alerta apenas avisa (dispara uma vez); nao abre posicao, nao muda
risco e nao tem autoridade de execucao. Paper only.
"""
import math
import threading
import uuid


class PendingAlert:
    __slots__ = ("id", "symbol", "kind", "level", "direction",
                 "trigger_at", "expires_at", "state", "note")

    def __init__(self, symbol, kind="level", level=None, direction="above",
                 trigger_at=None, expires_at=None, note=""):
        if not isinstance(symbol, str) or not symbol.strip():
            raise ValueError("symbol_invalido")
        if kind not in ("level", "time"):
            raise ValueError("kind_invalido")
        if kind == "level":
            if isinstance(level, bool) or not isinstance(level, (int, float)) \
                    or not math.isfinite(level) or level <= 0:
                raise ValueError("level_invalido")
            if direction not in ("above", "below"):
                raise ValueError("direction_invalida")
        if kind == "time" and trigger_at is None:
            raise ValueError("trigger_at_obrigatorio")
        self.id = uuid.uuid4().hex[:12]
        self.symbol = symbol.strip().upper()
        self.kind = kind
        self.level = float(level) if level is not None else None
        self.direction = direction
        self.trigger_at = trigger_at
        self.expires_at = expires_at
        self.state = "pendente"  # pendente|disparado|expirado|cancelado
        self.note = str(note)[:120]

    def evaluate(self, price=None, now=None):
        """Atualiza estado; True somente no disparo (uma vez)."""
        if self.state != "pendente":
            return False
        if self.expires_at is not None and now is not None \
                and now > self.expires_at:
            self.state = "expirado"
            return False
        if self.kind == "time":
            if now is not None and now >= self.trigger_at:
                self.state = "disparado"
                return True
            return False
        if price is None or isinstance(price, bool) \
                or not isinstance(price, (int, float)) \
                or not math.isfinite(price):
            return False  # sem preco valido, nao dispara
        hit = price >= self.level if self.direction == "above" \
            else price <= self.level
        if hit:
            self.state = "disparado"
            return True
        return False

    def cancel(self):
        if self.state == "pendente":
            self.state = "cancelado"
            return True
        return False

    def to_dict(self):
        return {"id": self.id, "symbol": self.symbol, "kind": self.kind,
                "level": self.level, "direction": self.direction,
                "trigger_at": self.trigger_at,
                "expires_at": self.expires_at, "state": self.state,
                "note": self.note, "execution_authority": False}


class PendingAlerts:
    def __init__(self, max_items=100):
        self.max_items = max_items
        self._lock = threading.Lock()
        self._alerts = []

    def add(self, alert):
        with self._lock:
            pending = [a for a in self._alerts if a.state == "pendente"]
            if len(pending) >= self.max_items:
                raise ValueError("limite_alertas")
            self._alerts.append(alert)
            return alert

    def evaluate_all(self, prices=None, now=None):
        """Lista de alertas disparados agora (somente aviso)."""
        fired = []
        with self._lock:
            for alert in self._alerts:
                price = (prices or {}).get(alert.symbol)
                if alert.evaluate(price=price, now=now):
                    fired.append(alert)
        return fired

    def snapshot(self):
        with self._lock:
            return [a.to_dict() for a in self._alerts]

    def pending_count(self):
        with self._lock:
            return sum(1 for a in self._alerts if a.state == "pendente")
