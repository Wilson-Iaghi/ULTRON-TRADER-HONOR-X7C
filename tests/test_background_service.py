import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ultron.runtime_state import (cycle_lock, load_runtime, save_runtime,
                                  update_runtime)
from ultron.service_runner import run_one_cycle, run_service_loop


class FakeEngine:
    def __init__(self):
        self.entries_enabled = True
        self.scans = 0
        self.flushes = 0

    def scan_once(self):
        self.scans += 1
        return {"scanner": "PAR PRECO", "status": "ok",
                "updated_at": "12:00:00", "cash": 50.0}

    def flush(self):
        self.flushes += 1


class BackgroundServiceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_desejo_ligado_sobrevive_reabertura(self):
        update_runtime(self.base, desired_running=True,
                       entries_enabled=False, generation=3)
        state = load_runtime(self.base)  # simula processo novo
        self.assertTrue(state["desired_running"])
        self.assertFalse(state["entries_enabled"])
        self.assertEqual(state["generation"], 3)
        self.assertTrue(state["paper_only"])

    def test_estado_corrompido_nao_inventa_ligado(self):
        with open(os.path.join(self.base, "runtime_state.json"), "w") as fh:
            fh.write("{quebrado")
        self.assertFalse(load_runtime(self.base)["desired_running"])

    def test_ciclo_grava_snapshot_e_horario(self):
        update_runtime(self.base, desired_running=True)
        engine = FakeEngine()
        ok, wait = run_one_cycle(self.base, engine)
        self.assertTrue(ok)
        self.assertEqual(wait, 30)
        state = load_runtime(self.base)
        self.assertTrue(state["last_cycle_ok"])
        self.assertIsNotNone(state["last_cycle_at"])
        self.assertEqual(state["snapshot"]["status"], "ok")
        self.assertEqual(engine.flushes, 1)

    def test_pausado_nao_roda_ciclo(self):
        engine = FakeEngine()
        ok, _ = run_one_cycle(self.base, engine)
        self.assertFalse(ok)
        self.assertEqual(engine.scans, 0)

    def test_trava_impede_ciclo_duplicado(self):
        update_runtime(self.base, desired_running=True)
        engine = FakeEngine()
        with cycle_lock(self.base) as acquired:
            self.assertTrue(acquired)
            ok, _ = run_one_cycle(self.base, engine)
            self.assertFalse(ok)
        self.assertEqual(engine.scans, 0)
        ok, _ = run_one_cycle(self.base, engine)
        self.assertTrue(ok)
        self.assertEqual(engine.scans, 1)

    def test_loop_para_quando_pausa_persistida(self):
        update_runtime(self.base, desired_running=True)
        engine = FakeEngine()

        def pausa_apos_primeiro(ok, wait):
            update_runtime(self.base, desired_running=False)

        cycles = run_service_loop(
            self.base, engine, sleep_fn=lambda s: None,
            on_cycle=pausa_apos_primeiro)
        self.assertEqual(cycles, 1)
        self.assertEqual(engine.scans, 1)

    def test_falha_registra_e_preserva_snapshot_anterior(self):
        update_runtime(self.base, desired_running=True,
                       snapshot={"status": "anterior"})
        engine = FakeEngine()
        engine.scan_once = lambda: (_ for _ in ()).throw(RuntimeError("x"))
        ok, wait = run_one_cycle(self.base, engine)
        self.assertFalse(ok)
        self.assertGreater(wait, 0)
        state = load_runtime(self.base)
        self.assertFalse(state["last_cycle_ok"])
        self.assertEqual(state["snapshot"]["status"], "anterior")

    def test_buildozer_declara_servico_foreground_sticky(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "buildozer.spec"),
                  encoding="utf-8") as fh:
            spec = fh.read()
        self.assertIn("services = ultron:service_main.py:foreground:sticky",
                      spec)
        self.assertIn("FOREGROUND_SERVICE", spec)
        self.assertIn("POST_NOTIFICATIONS", spec)
        self.assertTrue(os.path.isfile(os.path.join(root, "service_main.py")))


if __name__ == "__main__":
    unittest.main()
