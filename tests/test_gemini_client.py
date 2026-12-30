import json
import unittest
from unittest.mock import patch
from ultron.gemini_client import analyze

GOOD = {
    "decision": "AGUARDAR", "confidence": 0.2, "rationale": "sem confirmação",
    "supporting_factors": [], "risks": ["volatilidade"],
    "invalidation_conditions": [], "data_quality": "OK"
}
class Response:
    def __init__(self, body): self.body = body
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self): return self.body

class TestGeminiClient(unittest.TestCase):
    @patch("ultron.gemini_client.urllib.request.urlopen")
    def test_resposta_json_valida(self, urlopen):
        body = {"candidates": [{"content": {"parts": [
            {"text": json.dumps(GOOD)}]}}]}
        urlopen.return_value = Response(json.dumps(body).encode())
        result = analyze({"symbol": "PEPEUSDT"}, api_key="fake-test-key")
        self.assertEqual(result["decision"], "AGUARDAR")
        self.assertEqual(result["provider"], "gemini")
        request = urlopen.call_args.args[0]
        self.assertNotIn("fake-test-key", request.full_url)
        self.assertEqual(request.get_header("X-goog-api-key"), "fake-test-key")

    @patch("ultron.gemini_client.urllib.request.urlopen")
    def test_falha_abstencao(self, urlopen):
        urlopen.side_effect = TimeoutError()
        result = analyze({}, api_key="fake-test-key")
        self.assertEqual(result["decision"], "AGUARDAR")
        self.assertTrue(result["paper_only"])

if __name__ == "__main__":
    unittest.main()
