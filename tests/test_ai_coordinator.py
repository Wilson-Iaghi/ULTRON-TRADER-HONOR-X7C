import unittest
from ultron.ai_coordinator import coordinate

def good(decision):
    return {"decision": decision, "confidence": 0.8, "rationale": "teste",
            "supporting_factors": [], "risks": [], "invalidation_conditions": [],
            "data_quality": "OK"}

class TestCoordinator(unittest.TestCase):
    def test_consenso_confirmar_nao_tem_autoridade(self):
        r = coordinate({}, lambda s: good("CONFIRMAR"),
                       lambda s: good("CONFIRMAR"))
        self.assertEqual(r["consensus"], "CONSENSO_CONFIRMAR")
        self.assertFalse(r["execution_authority"])
        self.assertTrue(r["paper_only"])

    def test_divergencia_abstencao(self):
        r = coordinate({}, lambda s: good("CONFIRMAR"),
                       lambda s: good("AGUARDAR"))
        self.assertEqual(r["consensus"], "DIVERGENCIA_OU_ABSTENCAO")

    def test_falha_nao_aprova(self):
        r = coordinate({}, lambda s: good("CONFIRMAR"),
                       lambda s: (_ for _ in ()).throw(TimeoutError()))
        self.assertEqual(r["consensus"], "DIVERGENCIA_OU_ABSTENCAO")
        self.assertEqual(r["openrouter"]["decision"], "AGUARDAR")

if __name__ == "__main__":
    unittest.main()
