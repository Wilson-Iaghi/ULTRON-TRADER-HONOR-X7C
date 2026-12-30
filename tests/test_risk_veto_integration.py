"""Integração RM+Veto: estouro eliminado, stop negativo impossível."""
import unittest

from ultron.engine import UltronEngine
from ultron.portfolio import PaperPortfolio
from ultron.risk_manager import size_position

ROW = [1_700_000_000_000, "100", "101", "99", "100"]


def row(cid):
    r = list(ROW)
    r[0] = cid
    return r


class TestReferencia(unittest.TestCase):
    def test_caso_referencia_sem_estouro(self):
        # equity 50, preço 100, ATR 2, risco 0,5% -> orçamento 0,25.
        # Antes: perda ~0,2705 (+8,2%). Agora: <= 0,25 com taxas.
        r = size_position(50, 100, 2, risk_fraction=0.005,
                          fee=0.001, slippage=0.0005)
        self.assertLessEqual(r["estimated_loss_at_stop"], 0.25 + 1e-9)
        self.assertGreater(r["stop_price"], 0)

    def test_motor_caso_referencia(self):
        e = UltronEngine()
        sig = {"price": 100.0, "atr": 2.0, "score": 6, "buy": True}
        self.assertEqual(e._paper_pepe(row(1), sig),
                         "Compra PEPE simulada")
        self.assertLessEqual(e.position["estimated_loss_at_stop"],
                             0.25 + 1e-9)
        self.assertGreater(e.position["stop"], 0)
        # Decisão vinculada ao snapshot (anti-replay).
        ctx = e.last_decision["context"]
        self.assertEqual(ctx["symbol"], "PEPEUSDT")
        self.assertEqual(ctx["candle_id"], 1)
        self.assertEqual(ctx["price"], 100.0)

    def test_stop_negativo_impossivel_no_motor(self):
        e = UltronEngine()
        sig = {"price": 100.0, "atr": 80.0, "score": 6, "buy": True}
        status = e._paper_pepe(row(1), sig)
        self.assertIn("Bloqueado", status)
        self.assertIsNone(e.position)
        self.assertEqual(e.cash, 50.0)
        with self.assertRaises(ValueError):
            size_position(50, 100, 80)

    def test_sizing_adulterado_bloqueado(self):
        base = size_position(50, 100, 2)
        for alteracao in ({"stop_price": -5.0},
                          {"stop_price": 0.0},
                          {"estimated_loss_at_stop": 99.0},
                          {"risk_budget": 99.0},
                          {"quantity": "muita"}):
            falso = dict(base, **alteracao)
            e = UltronEngine(risk_fn=lambda *a, **k: dict(falso))
            sig = {"price": 100.0, "atr": 2.0, "score": 6, "buy": True}
            status = e._paper_pepe(row(1), sig)
            self.assertIn("Bloqueado pelo Risk", status, alteracao)
            self.assertIsNone(e.position)
            self.assertEqual(e.cash, 50.0)

    def test_portfolio_rejeita_stop_invalido(self):
        p = PaperPortfolio()
        base = size_position(50, 100, 2)
        for alteracao in ({"stop_price": -1.0}, {"stop_price": 0.0},
                          {"target_price": 50.0},
                          {"paper_only": False}):
            with self.assertRaises((ValueError, KeyError)):
                p.open_position("PEPEUSDT", dict(base, **alteracao),
                                candle_id=1)
            self.assertIsNone(p.position)
            self.assertEqual(p.cash, 50.0)


if __name__ == "__main__":
    unittest.main()
