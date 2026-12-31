"""Serviço Android em primeiro plano do ULTRON (paper trading).

Roda em processo separado da tela, com notificação persistente
(declarado ``foreground:sticky`` no buildozer.spec), para o Android
não matar o motor ao minimizar/fechar a tela. Lê o desejo persistido
em runtime_state.json; se o usuário pausou, encerra. Wake lock
parcial só enquanto o loop estiver ativo, liberado ao sair.
"""
import os
import sys


def _base_dir():
    if len(sys.argv) > 1 and sys.argv[1]:
        return sys.argv[1]
    return os.environ.get("ANDROID_PRIVATE") or os.path.expanduser("~")


# Timeout obrigatório: wake lock esquecido não drena a bateria a
# noite toda; o loop renova a cada ciclo concluído.
WAKE_LOCK_TIMEOUT_MS = 15 * 60 * 1000


def _acquire_wake_lock(timeout_ms=WAKE_LOCK_TIMEOUT_MS):
    try:
        from jnius import autoclass
        PythonService = autoclass("org.kivy.android.PythonService")
        Context = autoclass("android.content.Context")
        service = PythonService.mService
        power = service.getSystemService(Context.POWER_SERVICE)
        # PARTIAL_WAKE_LOCK = 1
        lock = power.newWakeLock(1, "ULTRON:paper-scanner")
        lock.setReferenceCounted(False)
        lock.acquire(timeout_ms)
        return lock
    except Exception:
        return None


def _release_wake_lock(lock):
    try:
        if lock is not None and lock.isHeld():
            lock.release()
    except Exception:
        pass


def main():
    base = _base_dir()
    os.environ.setdefault(
        "ULTRON_CONFIG_DIR", os.path.join(base, "private_config"))
    from ultron.ai_coordinator import coordinate
    from ultron.engine import UltronEngine
    from ultron.gemini_client import analyze as gemini_analyze
    from ultron.openrouter_client import analyze as openrouter_analyze
    from ultron.groq_client import analyze as groq_analyze
    from ultron.ai_history import append_history
    from ultron.service_runner import run_service_loop

    engine = UltronEngine(
        portfolio_path=os.path.join(base, "paper_portfolio.json"),
        ab_path=os.path.join(base, "ab_portfolios.json"),
        opportunities_path=os.path.join(base, "opportunities.json"),
    )

    def ai_status(snapshot):
        ai = coordinate(
            {"symbol": "PEPEUSDT", "price": snapshot.get("pepe_price"),
             "signal": snapshot.get("pepe_signal"),
             "scanner": snapshot.get("scanner", "")[:5000],
             "indicators": snapshot.get("market_state"),
             "paper_only": True},
            gemini_analyze, openrouter_analyze, timeout=35,
            groq_provider=groq_analyze)
        try:
            append_history(os.path.join(
                os.environ["ULTRON_CONFIG_DIR"], "ai_history.jsonl"), ai)
        except Exception:
            pass
        return (
            "Gemini: " + ai["gemini"].get("status", "ABSTENCAO")
            + " / " + ai["gemini"].get("decision", "AGUARDAR")
            + " (" + str(ai["gemini"].get("latency_ms", 0)) + " ms)\n"
            "OpenRouter: " + ai["openrouter"].get("status", "ABSTENCAO")
            + " / " + ai["openrouter"].get("decision", "AGUARDAR")
            + " (" + str(ai["openrouter"].get("latency_ms", 0)) + " ms)\n"
            "Groq: " + ai.get("groq", {}).get("status", "ABSTENCAO")
            + " / " + ai.get("groq", {}).get("decision", "AGUARDAR")
            + " (" + str(ai.get("groq", {}).get("latency_ms", 0)) + " ms)\n"
            "Consenso: " + ai["consensus"])

    lock = _acquire_wake_lock()

    def renew_wake_lock(_ok, _wait):
        nonlocal lock
        _release_wake_lock(lock)
        lock = _acquire_wake_lock()

    try:
        run_service_loop(base, engine, ai_fn=ai_status,
                         on_cycle=renew_wake_lock)
    finally:
        try:
            engine.flush()
        except Exception:
            pass
        _release_wake_lock(lock)


if __name__ == "__main__":
    main()
