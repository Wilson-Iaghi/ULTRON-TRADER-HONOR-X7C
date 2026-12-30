"""Estado de execução compartilhado entre tela e serviço Android.

A tela e o serviço rodam em processos diferentes. Este arquivo é a
ponte entre eles: desejo do usuário (ligado/pausado, entradas), último
ciclo concluído e último snapshot para a tela restaurar sem resetar.
Nunca guarda chave de API. Gravação atômica com fsync.
"""
import json
import os
import tempfile
import time
from contextlib import contextmanager
from datetime import datetime, timezone

from ultron.file_lock import interprocess_lock

RUNTIME_FILE = "runtime_state.json"
LOCK_FILE = ".runtime-cycle.lock"
STATE_LOCK_FILE = ".runtime-state.lock"
SCHEMA = 1
# Campos do usuário (tela) x campos do serviço: quem grava um grupo
# nunca sobrescreve o outro. Pausa é do usuário; snapshot/ciclo são
# do serviço. Generation sobe a cada mudança do usuário.
USER_FIELDS = ("desired_running", "entries_enabled")
SERVICE_FIELDS = ("last_cycle_at", "last_cycle_ok", "last_error", "snapshot")


def _now():
    return datetime.now(timezone.utc).isoformat()


def _fsync_dir(directory):
    try:
        fd = os.open(directory, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def default_state():
    return {
        "schema": SCHEMA,
        "paper_only": True,
        "desired_running": False,
        "entries_enabled": True,
        "generation": 0,
        "updated_at": None,
        "last_cycle_at": None,
        "last_cycle_ok": None,
        "last_error": None,
        "snapshot": None,
    }


def load_runtime(base_dir):
    path = os.path.join(base_dir, RUNTIME_FILE)
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return default_state()
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        return default_state()
    state = default_state()
    for key in state:
        if key in data:
            state[key] = data[key]
    state["desired_running"] = bool(state["desired_running"])
    state["entries_enabled"] = bool(state["entries_enabled"])
    try:
        state["generation"] = int(state["generation"])
    except (TypeError, ValueError):
        state["generation"] = 0
    return state


def save_runtime(base_dir, state):
    os.makedirs(base_dir, exist_ok=True)
    with interprocess_lock(os.path.join(base_dir, STATE_LOCK_FILE)):
        return _save_runtime_locked(base_dir, state)


def _save_runtime_locked(base_dir, state):
    payload = default_state()
    for key in payload:
        if key in state:
            payload[key] = state[key]
    payload["schema"] = SCHEMA
    payload["paper_only"] = True
    payload["updated_at"] = _now()
    path = os.path.join(base_dir, RUNTIME_FILE)
    fd, tmp = tempfile.mkstemp(prefix=".runtime-", dir=base_dir, text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
        _fsync_dir(base_dir)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return payload


def update_runtime(base_dir, **changes):
    """Atualização do usuário (tela), sob trava entre processos.

    Ler-modificar-gravar é atômico frente ao serviço: pausa pedida
    durante um ciclo nunca é desfeita por gravação velha. Mudança em
    campo do usuário sobe a generation (monotônica, nunca volta).
    """
    os.makedirs(base_dir, exist_ok=True)
    with interprocess_lock(os.path.join(base_dir, STATE_LOCK_FILE)):
        state = load_runtime(base_dir)
        provided = changes.pop("generation", None)
        state.update(changes)
        if any(k in changes for k in USER_FIELDS):
            state["generation"] = max(state["generation"] + 1,
                                      int(provided or 0))
        elif provided is not None:
            state["generation"] = max(state["generation"], int(provided))
        return _save_runtime_locked(base_dir, state)


def update_service_runtime(base_dir, expected_generation=None, **changes):
    """Gravação do serviço: só campos próprios, sob trava.

    Se a generation mudou desde o início do ciclo (usuário pausou ou
    mexeu nas entradas), o resultado do ciclo é descartado em vez de
    ressuscitar estado velho. Devolve o estado gravado ou None.
    """
    os.makedirs(base_dir, exist_ok=True)
    with interprocess_lock(os.path.join(base_dir, STATE_LOCK_FILE)):
        state = load_runtime(base_dir)
        if expected_generation is not None and \
                state["generation"] != expected_generation:
            return None
        for key in SERVICE_FIELDS:
            if key in changes:
                state[key] = changes[key]
        return _save_runtime_locked(base_dir, state)


@contextmanager
def cycle_lock(base_dir, stale_after=600):
    """Trava entre processos: um ciclo por vez, sem duplicar entradas.

    Devolve True se adquiriu. Trava órfã de processo morto é removida
    depois de ``stale_after`` segundos.
    """
    os.makedirs(base_dir, exist_ok=True)
    path = os.path.join(base_dir, LOCK_FILE)
    acquired = False
    for _ in range(2):
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            try:
                age = time.time() - os.path.getmtime(path)
            except OSError:
                age = 0
            if age > stale_after:
                try:
                    os.unlink(path)
                    continue
                except OSError:
                    pass
            break
        else:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(str(os.getpid()))
                fh.flush()
                os.fsync(fh.fileno())
            acquired = True
            break
    try:
        yield acquired
    finally:
        if acquired:
            try:
                os.unlink(path)
            except OSError:
                pass
