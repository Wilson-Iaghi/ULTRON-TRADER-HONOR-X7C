import unittest
from ultron.ai_coordinator import coordinate


def good(decision="CONFIRMAR"):
    return {
        "decision": decision, "confidence": 0.8, "rationale": "teste",
        "supporting_factors": ["estrutura"], "risks": [],
        "invalidation_conditions": [], "data_quality": "OK",
    }


class TestFiveProviderCoordinator(unittest.TestCase):
    def test_missing_providers_are_explicit_and_fail_closed(self):
        result = coordinate(
            {}, lambda s: good(), lambda s: good(),
            required_providers=("muse", "chatgpt", "gemini",
                                "openrouter", "groq"),
        )
        self.assertEqual(result["consensus"], "ABSTENCAO")
        self.assertEqual(result["muse"]["status"], "NAO_CONFIGURADO")
        self.assertEqual(result["chatgpt"]["decision"], "AGUARDAR")
        self.assertEqual(result["groq"]["decision"], "AGUARDAR")
        self.assertFalse(result["execution_authority"])
        self.assertTrue(result["paper_only"])

    def test_five_configured_providers_consensus(self):
        extra = {
            "muse": (lambda s: good(), "muse-bridge"),
            "chatgpt": (lambda s: good(), "chatgpt-bridge"),
            "groq": (lambda s: good(), "llama-groq"),
        }
        result = coordinate(
            {"symbol": "BTCUSDT", "candle_id": 123},
            lambda s: good(), lambda s: good(),
            additional_providers=extra,
            required_providers=("muse", "chatgpt", "gemini",
                                "openrouter", "groq"),
            timeout=2,
        )
        self.assertEqual(result["consensus"], "CONSENSO_CONFIRMAR")
        self.assertEqual(result["responded_count"], 5)
        self.assertEqual(len(result["snapshot_id"]), 20)
        self.assertTrue(all(result[name]["snapshot_id"] == result["snapshot_id"]
                            for name in ("muse", "chatgpt", "gemini",
                                         "openrouter", "groq")))

    def test_invalid_provider_name_rejected(self):
        with self.assertRaises(ValueError):
            coordinate({}, lambda s: good(), lambda s: good(),
                       required_providers=("gemini", "unknown"))


if __name__ == "__main__":
    unittest.main()
