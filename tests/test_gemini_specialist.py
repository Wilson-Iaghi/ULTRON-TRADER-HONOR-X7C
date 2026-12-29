import unittest
from ultron.gemini_specialist import opinion, final_decision, validate

def good(decision="CONFIRMAR", quality="OK"):
    return {"decision": decision, "confidence": 0.7, "rationale": "ok",
            "supporting_factors": ["tendência"], "risks": ["custo"],
            "invalidation_conditions": ["perder suporte"],
            "data_quality": quality}

class TestSpecialist(unittest.TestCase):
    def test_tres_estados(self):
        for d in ("CONFIRMAR", "REJEITAR", "AGUARDAR"):
            self.assertEqual(opinion(lambda s, d=d: good(d), {})["decision"], d)
    def test_falhas_viram_aguardar(self):
        for prov in (lambda s: (_ for _ in ()).throw(TimeoutError()),
                     lambda s: None, lambda s: "texto", lambda s: {}):
            self.assertEqual(opinion(prov, {})["decision"], "AGUARDAR")
    def test_schema_estrito(self):
        bad = good(); bad["quantity"] = 10
        self.assertIsNone(validate(bad))
        bad = good(); bad["confidence"] = 1.5
        self.assertIsNone(validate(bad))
        bad = good(); bad["risks"] = ["x"] * 6
        self.assertIsNone(validate(bad))
        self.assertIsNone(validate(good("CONFIRMAR", "INVALID")))
    def test_veto_final(self):
        op = opinion(lambda s: good(), {})
        self.assertEqual(final_decision(op, False, True), "BLOQUEADO_VETO")
        self.assertEqual(final_decision(op, True, False), "BLOQUEADO_VETO")
        self.assertEqual(final_decision(op, None, True), "BLOQUEADO_VETO")
        self.assertEqual(final_decision(op, True, True), "ENTRADA_SIMULADA")

if __name__ == "__main__":
    unittest.main()
