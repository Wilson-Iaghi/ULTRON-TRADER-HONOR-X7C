"""Fase 1: nenhuma entrada simulada sem Sentinel + Risk (fail-closed)."""
import math
import threading
import unittest

from ultron.engine import PAPER_ONLY, UltronEngine
from ultron.risk_manager import size_position
from ultron.sentinel import check as sentinel_check
from ultron.veto_gate import decide

ROW = [1_700_000_000_000, "0.00001", "0.000011", "0.000009", "0.00001"]
SIG = {"price": 0.00001, "atr": 0.0000005, "score": 6, "buy": True}


def row(cid):
    r = list(ROW)
    r[0] = cid
    return r


class TestEngineSafety(unittest.TestCase):
    def test_paper_only_no_nucleo(self):
        self.assertIs(PAPER_ONLY, True)
        self.assertIs(UltronEngine.paper_only, True)

    def test_entrada_aprovada_dimensionada_pelo_risk(self):
        e = UltronEngine()
        status = e._paper_pepe(row(1), dict(SIG))
        self.assertEqual(status, "Compra PEPE simulada")
        self.assertIsNotNone(e.position)
        esperado = size_position(50.0, SIG["price"], SIG["atr"])
        self.assertEqual(e.position["qty"], esperado["quantity"])
        self.assertEqual(e.position["stop"], esperado["stop_price"])
        self.assertLessEqual(esperado["estimated_loss_at_stop"], 0.25 + 1e-9)
        self.assertAlmostEqual(e.cash, 50.0 - esperado["entry_cost"])
        self.assertTrue(e.last_decision["entrada_simulada"])

    def test_sentinel_veta_apesar_do_sinal(self):
        e = UltronEngine(sentinel_fn=lambda *a, **k: {"liberado": False})
        status = e._paper_pepe(row(1), dict(SIG))
        self.assertIn("Bloqueado pelo Sentinel", status)
        self.assertIsNone(e.position)
        self.assertEqual(e.cash, 50.0)

    def test_sentinel_erro_ausencia_e_invalido_bloqueiam(self):
        def boom(*a, **k):
            raise RuntimeError("indisponível")
        for fn in (boom, lambda *a, **k: None, lambda *a, **k: "ok",
                   lambda *a, **k: {"liberado": "sim"}):
            e = UltronEngine(sentinel_fn=fn)
            status = e._paper_pepe(row(1), dict(SIG))
            self.assertIn("Bloqueado pelo Sentinel", status)
            self.assertIsNone(e.position)
            self.assertEqual(e.cash, 50.0)

    def test_risk_erro_e_parametros_invalidos_bloqueiam(self):
        def boom(*a, **k):
            raise ValueError("parâmetro não confiável")
        e = UltronEngine(risk_fn=boom)
        self.assertIn("Bloqueado pelo Risk", e._paper_pepe(row(1), dict(SIG)))
        self.assertIsNone(e.position)
        for sig in (dict(SIG, price=math.nan), dict(SIG, price=math.inf),
                    dict(SIG, atr=0), dict(SIG, atr=-1),
                    dict(SIG, price="0.00001")):
            e = UltronEngine()
            status = e._paper_pepe(row(1), sig)
            self.assertIn("Bloqueado", status)
            self.assertIsNone(e.position)
            self.assertEqual(e.cash, 50.0)

    def test_trava_coleta_100pct_so_bloqueia_ao_zerar(self):
        e = UltronEngine()
        e.cash = 48.4  # perda menor que 100% da referência
        self.assertTrue(sentinel_check(SIG, e.cash, 50.0)["liberado"])
        bloqueado = sentinel_check(SIG, 0.0, 50.0)
        self.assertFalse(bloqueado["liberado"])
        self.assertEqual(bloqueado["motivo"], "trava_perda_diaria")

    def test_sem_sinal_sem_entrada(self):
        e = UltronEngine()
        status = e._paper_pepe(row(1), dict(SIG, buy=False, score=3))
        self.assertEqual(status, "Sem operação")
        self.assertIsNone(e.position)

    def test_concorrencia_uma_posicao(self):
        e = UltronEngine()
        def safe_row(cid):
            r = row(cid)
            r[2], r[3] = "0.0000105", "0.0000095"  # sem tocar stop/alvo
            return r
        threads = [threading.Thread(target=e._paper_pepe,
                                     args=(safe_row(100 + i), dict(SIG)))
                   for i in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertIsNotNone(e.position)
        esperado = size_position(50.0, SIG["price"], SIG["atr"])
        self.assertAlmostEqual(e.cash, 50.0 - esperado["entry_cost"])


class TestRiskHardening(unittest.TestCase):
    def test_target_rr_e_passo_validados(self):
        for kw in ({"target_rr": math.nan}, {"target_rr": 0},
                   {"quantity_step": 0}, {"max_loss": -1},
                   {"max_loss": math.inf}):
            with self.assertRaises(ValueError):
                size_position(50, 100, 2, **kw)

    def test_max_loss_respeitado(self):
        r = size_position(50, 100, 2, max_loss=0.10)
        self.assertLessEqual(r["estimated_loss_at_stop"], 0.10 + 1e-9)

    def test_quantidade_nunca_arredonda_para_cima(self):
        r = size_position(50, 100, 2, quantity_step=0.01)
        self.assertAlmostEqual(r["quantity"] / 0.01,
                               round(r["quantity"] / 0.01), places=9)
        self.assertLessEqual(r["estimated_loss_at_stop"], 0.25 + 1e-9)


class TestSentinelEVeto(unittest.TestCase):
    def test_sentinel_invalido(self):
        for sig in (None, {}, dict(SIG, score=7), dict(SIG, score=5),
                    dict(SIG, buy="sim"), dict(SIG, atr=SIG["price"])):
            self.assertFalse(sentinel_check(sig, 50.0)["liberado"])
        self.assertTrue(sentinel_check(dict(SIG), 50.0, 50.0)["liberado"])

    def test_veto_callable_erro_bloqueia(self):
        def boom():
            raise TimeoutError()
        d = decide({"master": True, "gemini": True}, boom, {"liberado": True})
        self.assertFalse(d["entrada_simulada"])
        self.assertEqual(d["responsavel"], "sentinel")

    def test_votos_invalidos_nao_liberam(self):
        ok = {"liberado": True, "paper_only": True}
        self.assertFalse(decide(None, ok, ok)["entrada_simulada"])
        self.assertFalse(decide({"master": "sim"}, ok, ok)["entrada_simulada"])
        self.assertFalse(decide({"master": True}, ok,
                                {"liberado": True, "paper_only": False})
                         ["entrada_simulada"])


if __name__ == "__main__":
    unittest.main()
