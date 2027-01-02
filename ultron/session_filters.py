"""Filtros de horario/evento como VETO (conceito limpo X-Bot).

Somente bloqueiam entrada simulada; nunca liberam, nunca mudam
risco e nunca sobrepoem Sentinel/Risk. Padrao cripto 24/7 sem
janelas bloqueadas = comportamento atual preservado. Configuracao
ou relogio invalidos = fail-closed (veto).
"""
from datetime import datetime, time, timezone


def _parse_hhmm(value):
    if not isinstance(value, str):
        return None
    parts = value.strip().split(":")
    if len(parts) != 2:
        return None
    try:
        hour, minute = int(parts[0]), int(parts[1])
    except ValueError:
        return None
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        return None
    return time(hour, minute)


class SessionFilter:
    """blocked_windows: [("22:00","23:30")] no fuso do relogio dado.
    events: [{"name": str, "start": epoch, "end": epoch}] blackout.
    """

    def __init__(self, blocked_windows=None, events=None):
        self._windows = []
        self._valid = True
        for window in blocked_windows or []:
            try:
                start, end = _parse_hhmm(window[0]), _parse_hhmm(window[1])
            except Exception:
                start = end = None
            if start is None or end is None or start == end:
                self._valid = False
            else:
                self._windows.append((start, end))
        self._events = []
        for event in events or []:
            try:
                start, end = float(event["start"]), float(event["end"])
                name = str(event.get("name") or "evento")[:60]
                if end < start:
                    raise ValueError
            except Exception:
                self._valid = False
                continue
            self._events.append((name, start, end))

    def evaluate(self, now=None):
        """{"allowed": bool, "reason": str} — veto somente."""
        if not self._valid:
            return {"allowed": False, "reason": "filtro_sessao_invalido"}
        if now is None:
            now_dt = datetime.now(timezone.utc)
            epoch = now_dt.timestamp()
        elif isinstance(now, datetime):
            now_dt = now
            epoch = now.timestamp()
        elif isinstance(now, (int, float)) and not isinstance(now, bool):
            epoch = float(now)
            now_dt = datetime.fromtimestamp(epoch, timezone.utc)
        else:
            return {"allowed": False, "reason": "relogio_invalido"}
        for name, start, end in self._events:
            if start <= epoch <= end:
                return {"allowed": False,
                        "reason": "veto_evento:" + name}
        current = now_dt.timetz().replace(tzinfo=None)
        for start, end in self._windows:
            if start < end:
                inside = start <= current < end
            else:  # janela que cruza a meia-noite
                inside = current >= start or current < end
            if inside:
                return {"allowed": False,
                        "reason": "veto_horario:%s-%s" % (
                            start.strftime("%H:%M"), end.strftime("%H:%M"))}
        return {"allowed": True, "reason": "ok"}

    def describe(self):
        if not self._valid:
            return "Filtro de sessão INVÁLIDO (fail-closed: entradas vetadas)"
        parts = []
        for start, end in self._windows:
            parts.append("bloqueio %s-%s" % (start.strftime("%H:%M"),
                                             end.strftime("%H:%M")))
        for name, _s, _e in self._events:
            parts.append("blackout evento: " + name)
        return "; ".join(parts) if parts else \
            "Sem bloqueio de horário/evento (cripto 24/7); filtro só veta"
