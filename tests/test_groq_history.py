import json, os, tempfile, unittest
from unittest.mock import patch
from ultron.ai_coordinator import coordinate
from ultron.ai_history import append_history, load_history
from ultron.credentials import configured_status, save_credentials
from ultron.groq_client import DEFAULT_MODEL, analyze

GOOD={"decision":"CONFIRMAR","confidence":0.7,"rationale":"tendência","supporting_factors":[],"risks":[],"invalidation_conditions":[],"data_quality":"OK"}
class Response:
    def __init__(self, body): self.body=body
    def __enter__(self): return self
    def __exit__(self,*args): return False
    def read(self): return self.body
class TestGroqHistory(unittest.TestCase):
    @patch("ultron.groq_client.urllib.request.urlopen")
    def test_groq_valido(self,urlopen):
        body={"model":DEFAULT_MODEL,"choices":[{"finish_reason":"stop","message":{"content":json.dumps(GOOD)}}]}
        urlopen.return_value=Response(json.dumps(body).encode())
        r=analyze({"price":1},api_key="test")
        self.assertEqual((r["provider"],r["decision"],r["model_id"]),("groq","CONFIRMAR",DEFAULT_MODEL))
    @patch("ultron.groq_client.urllib.request.urlopen",side_effect=TimeoutError())
    def test_groq_falha_aguardar(self,_):
        self.assertEqual(analyze({},api_key="test")["decision"],"AGUARDAR")
    def test_coordenador_tres_e_historico(self):
        r=coordinate({},lambda s:GOOD,lambda s:GOOD,groq_provider=lambda s:GOOD)
        self.assertEqual(r["consensus"],"CONSENSO_CONFIRMAR")
        self.assertFalse(r["execution_authority"])
        with tempfile.TemporaryDirectory() as folder:
            path=os.path.join(folder,"ai.jsonl"); records=append_history(path,r)
            self.assertEqual(len(records),3); self.assertEqual(len(load_history(path)),3)
            self.assertEqual({x["provider"] for x in records},{"gemini","openrouter","groq"})
    def test_credencial_groq(self):
        with tempfile.TemporaryDirectory() as folder:
            state=save_credentials(folder,"","","groq-test")
            self.assertTrue(state["groq_configured"]); self.assertTrue(configured_status(folder)["groq_configured"])
            self.assertNotIn("groq-test",str(state))
if __name__=="__main__": unittest.main()
