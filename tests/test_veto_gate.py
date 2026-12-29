import unittest
from ultron.veto_gate import decide

OK = {"liberado": True, "paper_only": True}
VETO = {"liberado": False}
ALL = {"master": True, "gemini": True, "trend": True}

class TestVeto(unittest.TestCase):
    def test_sentinel_veta_todos(self):
        self.assertFalse(decide(ALL, VETO, OK)["entrada_simulada"])
    def test_risk_veta_todos(self):
        self.assertFalse(decide(ALL, OK, VETO)["entrada_simulada"])
    def test_gemini_nao_sobrepoe(self):
        self.assertFalse(decide({"gemini": True}, VETO, OK)["entrada_simulada"])
        self.assertFalse(decide({"gemini_auditor": True}, OK, VETO)["entrada_simulada"])
    def test_indisponivel_bloqueia(self):
        for bad in (None, {}, "erro", {"liberado": "sim"}):
            self.assertFalse(decide(ALL, bad, OK)["entrada_simulada"])
            self.assertFalse(decide(ALL, OK, bad)["entrada_simulada"])
    def test_liberado_so_paper(self):
        d = decide(ALL, OK, OK)
        self.assertTrue(d["entrada_simulada"])
        self.assertEqual(d["motivo"], "liberado_paper_trading")
    def test_sem_voto_sem_entrada(self):
        self.assertFalse(decide({"master": False}, OK, OK)["entrada_simulada"])

if __name__ == "__main__":
    unittest.main()
