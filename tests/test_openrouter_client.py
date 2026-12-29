import unittest
from unittest.mock import patch
from ultron.openrouter_client import _extract_json, analyze

GOOD = {
    "decision": "CONFIRMAR", "confidence": 0.7, "rationale": "tendência",
    "supporting_factors": ["EMA positiva"], "risks": ["volatilidade"],
    "invalidation_conditions": ["perda de suporte"], "data_quality": "OK"
}

class Response:
    def __init__(self, body): self.body = body
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self): return self.body

class TestOpenRouter(unittest.TestCase):
    def test_parse_json(self):
        self.assertEqual(_extract_json('{"decision":"AGUARDAR"}')["decision"], "AGUARDAR")
        self.assertIsNone(_extract_json("texto sem JSON"))
        self.assertIsNone(_extract_json(None))

    @patch("ultron.openrouter_client.urllib.request.urlopen")
    def test_resposta_valida(self, urlopen):
        import json
        body = {"model": "mock/model", "choices": [
            {"finish_reason": "stop", "message": {"content": json.dumps(GOOD)}}]}
        urlopen.return_value = Response(json.dumps(body).encode())
        result = analyze({"price": 1}, api_key="test-key")
        self.assertEqual(result["decision"], "CONFIRMAR")
        self.assertTrue(result["paper_only"])
        self.assertEqual(result["provider"], "openrouter")

    @patch("ultron.openrouter_client.urllib.request.urlopen")
    def test_falha_abstencao(self, urlopen):
        urlopen.side_effect = TimeoutError()
        result = analyze({"price": 1}, api_key="test-key")
        self.assertEqual(result["decision"], "AGUARDAR")
        self.assertTrue(result["paper_only"])

    @patch("ultron.openrouter_client.urllib.request.urlopen")
    def test_content_nulo_abstencao(self, urlopen):
        import json
        body = {"choices": [{"finish_reason": "length",
                            "message": {"content": None}}]}
        urlopen.return_value = Response(json.dumps(body).encode())
        result = analyze({"price": 1}, api_key="test-key")
        self.assertEqual(result["decision"], "AGUARDAR")

if __name__ == "__main__":
    unittest.main()
