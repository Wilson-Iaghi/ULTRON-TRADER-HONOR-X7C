"""Trava entre processos (flock) reentrante por thread.

Tela e serviço Android são processos diferentes gravando os mesmos
arquivos de estado. flock serializa a seção ler-modificar-gravar;
a reentrância por thread evita deadlock quando um módulo chama outro
que também pede a mesma trava. Sem flock disponível, falha fechado:
melhor não gravar do que gravar sem trava.
"""
import os
import threading
from contextlib import contextmanager

try:
    import fcntl
except ImportError:  # pragma: no cover - Android/Linux têm fcntl
    fcntl = None

_local = threading.local()


class StaleStateError(RuntimeError):
    """Disco mudou desde a leitura: escritor velho não sobrescreve."""


@contextmanager
def interprocess_lock(lock_path):
    if fcntl is None:
        raise RuntimeError("flock indisponível: gravação bloqueada")
    held = getattr(_local, "held", None)
    if held is None:
        held = _local.held = {}
    key = os.path.abspath(lock_path)
    if held.get(key):
        held[key][1] += 1
        try:
            yield
        finally:
            held[key][1] -= 1
        return
    directory = os.path.dirname(key)
    if directory:
        os.makedirs(directory, exist_ok=True)
    fd = os.open(key, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        held[key] = [fd, 1]
        try:
            yield
        finally:
            del held[key]
            fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)
