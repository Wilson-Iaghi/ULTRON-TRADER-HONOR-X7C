"""Loop do motor fora da tela (serviço em primeiro plano).

Testável sem Android: motor, relógio e espera são injetáveis. O loop
respeita o desejo persistido (ligado/pausado e entradas), usa trava
entre processos para nunca rodar dois ciclos ao mesmo tempo e grava
snapshot + horário do último ciclo a cada volta, inclusive em falha.
Paper trading apenas: o motor não envia ordens reais.
"""
import time
from datetime import datetime, timezone

from ultron.market_network import MarketNetworkError, backoff_seconds
from ultron.runtime_state import (cycle_lock, load_runtime,
                                  update_service_runtime)


def _now():
    return datetime.now(timezone.utc).isoformat()


def run_one_cycle(base_dir, engine, ai_fn=None):
    """Um ciclo de varredura. Devolve (ok, espera_sugerida_segundos)."""
    state = load_runtime(base_dir)
    if not state["desired_running"]:
        return False, 0
    with cycle_lock(base_dir) as acquired:
        if not acquired:
            return False, 5
        # Relê dentro da trava: pausa pedida durante a espera vale já.
        state = load_runtime(base_dir)
        if not state["desired_running"]:
            return False, 0
        generation = state["generation"]
        engine.entries_enabled = bool(state["entries_enabled"])
        try:
            snapshot = engine.scan_once()
            if ai_fn is not None:
                snapshot = dict(snapshot)
                snapshot["ai_status"] = ai_fn(snapshot)
            engine.flush()
        except Exception as exc:
            try:
                engine.flush()
            except Exception:
                pass
            if isinstance(exc, MarketNetworkError):
                wait = backoff_seconds(1, exc.retry_after)
                error = exc.sanitized()
            else:
                wait = backoff_seconds(1)
                error = type(exc).__name__
            update_service_runtime(
                base_dir, expected_generation=generation,
                last_cycle_at=_now(), last_cycle_ok=False,
                last_error=error)
            return False, wait
        # Só campos do serviço e só se ninguém pausou/mexeu durante o
        # ciclo: pausa nunca é desfeita por snapshot velho.
        update_service_runtime(
            base_dir, expected_generation=generation,
            last_cycle_at=_now(), last_cycle_ok=True,
            last_error=None, snapshot=snapshot)
        return True, 30


def run_service_loop(base_dir, engine, ai_fn=None, sleep_fn=time.sleep,
                     max_cycles=None, on_cycle=None):
    """Loop contínuo até o desejo persistido virar pausado."""
    failures = 0
    cycles = 0
    while True:
        state = load_runtime(base_dir)
        if not state["desired_running"]:
            break
        ok, wait = run_one_cycle(base_dir, engine, ai_fn=ai_fn)
        cycles += 1
        if on_cycle is not None:
            on_cycle(ok, wait)
        if max_cycles is not None and cycles >= max_cycles:
            break
        if ok:
            failures = 0
            wait = 30
        else:
            failures += 1
            wait = max(wait, backoff_seconds(failures)) if wait else 5
        waited = 0.0
        while waited < wait:
            if not load_runtime(base_dir)["desired_running"]:
                return cycles
            step = min(1.0, wait - waited)
            sleep_fn(step)
            waited += step
    return cycles
