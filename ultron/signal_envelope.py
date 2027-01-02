"""SignalEnvelope padronizado e idempotente (conceito limpo X-Bot).

Reimplementacao propria, paper only: envelope de sinal sem senha,
sem credencial, sem autoridade de execucao. Mesmo sinal (origem,
simbolo, timeframe, candle, direcao) gera a mesma chave e nao
duplica no registro. Sentinel/Risk continuam soberanos.
"""
import hashlib
import json
import math
import os
import threading

_DIRECTIONS = ("long", "aguardar")
_FORBIDDEN = ("password", "senha", "api_key", "secret", "token", "key")


class SignalEnvelopeError(ValueError):
    pass


def _clean_text(value, field, max_len=80):
    if not isinstance(value, str) or not value.strip():
        raise SignalEnvelopeError(field + "_invalido")
    value = value.strip()
    if len(value) > max_len or any(ord(c) < 32 for c in value):
        raise SignalEnvelopeError(field + "_invalido")
    return value


class SignalEnvelope:
    __slots__ = ("symbol", "direction", "timeframe", "source", "score",
                 "candle_id", "created_at", "expires_at", "paper_only")

    def __init__(self, symbol, direction="long", timeframe="15m",
                 source="ultron-scanner", score=None, candle_id=None,
                 created_at=None, expires_at=None, paper_only=True):
        if paper_only is not True:
            raise SignalEnvelopeError("sem_paper_only")
        self.symbol = _clean_text(symbol, "symbol", 30).upper()
        if direction not in _DIRECTIONS:
            raise SignalEnvelopeError("direction_invalida")
        self.direction = direction
        self.timeframe = _clean_text(timeframe, "timeframe", 12)
        self.source = _clean_text(source, "source", 60)
        if score is not None:
            if isinstance(score, bool) or not isinstance(score, (int, float)) \
                    or not math.isfinite(score):
                raise SignalEnvelopeError("score_invalido")
            score = float(score)
        self.score = score
        self.candle_id = candle_id
        self.created_at = created_at
        self.expires_at = expires_at
        self.paper_only = True

    @property
    def idempotency_key(self):
        raw = "|".join(str(x) for x in (
            self.source, self.symbol, self.timeframe,
            self.candle_id, self.direction))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]

    def is_expired(self, now):
        return self.expires_at is not None and now is not None \
            and now > self.expires_at

    def to_dict(self):
        return {
            "symbol": self.symbol, "direction": self.direction,
            "timeframe": self.timeframe, "source": self.source,
            "score": self.score, "candle_id": self.candle_id,
            "created_at": self.created_at, "expires_at": self.expires_at,
            "paper_only": True, "idempotency_key": self.idempotency_key,
            "execution_authority": False,
        }

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            raise SignalEnvelopeError("envelope_invalido")
        for key in data:
            if any(bad in str(key).lower() for bad in _FORBIDDEN):
                raise SignalEnvelopeError("campo_proibido")
        return cls(
            data.get("symbol"), data.get("direction", "long"),
            data.get("timeframe", "15m"), data.get("source", "ultron-scanner"),
            score=data.get("score"), candle_id=data.get("candle_id"),
            created_at=data.get("created_at"),
            expires_at=data.get("expires_at"),
            paper_only=data.get("paper_only"))


class SignalRegistry:
    """Registro idempotente em memoria, com persistencia JSON opcional."""

    def __init__(self, path=None, max_items=500):
        self.path = path
        self.max_items = max_items
        self._lock = threading.Lock()
        self._items = {}
        if path and os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as fh:
                    for item in json.load(fh):
                        env = SignalEnvelope.from_dict(item)
                        self._items[env.idempotency_key] = env
            except Exception:
                self._items = {}  # fail-closed: registro ilegivel nao libera nada

    def register(self, envelope):
        """(envelope, criado). Repetido devolve o existente, sem duplicar."""
        if not isinstance(envelope, SignalEnvelope):
            raise SignalEnvelopeError("envelope_invalido")
        with self._lock:
            existing = self._items.get(envelope.idempotency_key)
            if existing is not None:
                return existing, False
            self._items[envelope.idempotency_key] = envelope
            while len(self._items) > self.max_items:
                self._items.pop(next(iter(self._items)))
            self._save_locked()
            return envelope, True

    def __len__(self):
        return len(self._items)

    def snapshot(self):
        with self._lock:
            return [e.to_dict() for e in self._items.values()]

    def _save_locked(self):
        if not self.path:
            return
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump([e.to_dict() for e in self._items.values()], fh)
        os.replace(tmp, self.path)
