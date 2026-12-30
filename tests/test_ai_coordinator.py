import time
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

    def test_consultas_sao_paralelas(self):
        def slow(s):
            time.sleep(0.18)
            return good("CONFIRMAR")
        start = time.monotonic()
        r = coordinate({}, slow, slow, timeout=1)
        self.assertEqual(r["consensus"], "CONSENSO_CONFIRMAR")
        self.assertLess(time.monotonic() - start, 0.32)

    def test_divergencia_abstencao(self):
        r = coordinate({}, lambda s: good("CONFIRMAR"),
                       lambda s: good("AGUARDAR"))
        self.assertEqual(r["consensus"], "DIVERGENCIA_OU_ABSTENCAO")

    def test_falha_nao_aprova(self):
        r = coordinate({}, lambda s: good("CONFIRMAR"),
                       lambda s: (_ for _ in ()).throw(TimeoutError()))
        self.assertEqual(r["consensus"], "DIVERGENCIA_OU_ABSTENCAO")
        self.assertEqual(r["openrouter"]["decision"], "AGUARDAR")

    def test_timeout_abstencao(self):
        def delayed(s):
            time.sleep(0.2)
            return good("CONFIRMAR")
        r = coordinate({}, delayed, lambda s: good("CONFIRMAR"), timeout=0.03)
        self.assertEqual(r["gemini"]["decision"], "AGUARDAR")
        self.assertEqual(r["gemini"]["status"], "TIMEOUT")
        self.assertNotEqual(r["consensus"], "CONSENSO_CONFIRMAR")

if __name__ == "__main__":
    unittest.main()
