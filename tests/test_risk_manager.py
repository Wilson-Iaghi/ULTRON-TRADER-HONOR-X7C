import math, unittest
from ultron.risk_manager import size_position

class TestRisk(unittest.TestCase):
    def test_referencia(self):
        r = size_position(50, 100, 2)
        self.assertLessEqual(r["estimated_loss_at_stop"], 0.25 + 1e-9)
        self.assertLessEqual(r["entry_cost"], 50)
        self.assertGreater(r["quantity"], 0)
        self.assertTrue(r["affordability_ok"] and r["within_risk_limit"])
        self.assertTrue(r["paper_only"])
        # referência independente
        entry = 100 * 1.0005; stop = entry - 3.0; exit_ = stop * 0.9995
        loss_unit = (entry - exit_) + 0.001 * entry + 0.001 * exit_
        referencia = min(0.25 / loss_unit, 50 / (entry * 1.001))
        # Piso no passo de quantidade: nunca acima da referência.
        self.assertLessEqual(r["quantity"], referencia)
        self.assertGreater(r["quantity"], referencia - 1e-8)
    def test_zero_e_altos_custos(self):
        self.assertGreater(size_position(50, 100, 2, fee=0, slippage=0)["quantity"], 0)
        r = size_position(50, 100, 2, fee=0.01, slippage=0.01)
        self.assertLessEqual(r["estimated_loss_at_stop"], 0.25 + 1e-9)
    def test_affordability_teto(self):
        r = size_position(50, 100, 0.01)  # stop apertado: risco permitiria muito
        self.assertLessEqual(r["entry_cost"], 50 + 1e-9)
    def test_invalidos(self):
        for args in [(0,100,2), (50,0,2), (50,100,0), (50,100,-1),
                     (math.nan,100,2), (50,math.inf,2), ("50",100,2)]:
            with self.assertRaises(ValueError):
                size_position(*args)
        with self.assertRaises(ValueError):
            size_position(50, 100, 2, risk_fraction=0.5)
        with self.assertRaises(ValueError):
            size_position(50, 10, 100)  # stop não positivo

if __name__ == "__main__":
    unittest.main()
