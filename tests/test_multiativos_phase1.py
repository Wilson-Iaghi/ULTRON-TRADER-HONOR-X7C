import json,os,tempfile,unittest
from datetime import date,timedelta,datetime,timezone
from ultron.multiativos.client import BrapiClient,MultiativosError
from ultron.multiativos.cache import JsonCache
from ultron.multiativos.scanner import evaluate_symbol,scan_universe
from ultron.multiativos.macro import macro_snapshot
from ultron.multiativos.dashboard import format_multiativos
from ultron.credentials import save_credentials,configured_status,masked_status,read_credential

def candles(n=260,volume=2_000_000):
    start=date(2026,1,1); out=[]
    for i in range(n):
        close=20+i*0.05
        out.append({"date":(start+timedelta(days=i)).isoformat(),"open":close-0.05,"high":close+0.1,"low":close-0.1,"close":close,"volume":volume})
    return out

class Resp:
    def __init__(self,data): self.data=json.dumps(data).encode()
    def __enter__(self): return self
    def __exit__(self,*a): pass
    def read(self): return self.data
class Opener:
    def open(self,req,timeout=30):
        assert "Bearer" in req.headers.get("Authorization","")
        hist=[{"date":1767225600+i*86400,"open":10,"high":11,"low":9,"close":10.5,"volume":1000000} for i in range(3)]
        return Resp({"results":[{"historicalDataPrice":hist}]})

class MultiativosTest(unittest.TestCase):
    def test_sem_chave_fail_closed(self):
        with self.assertRaises(MultiativosError): BrapiClient("").fetch_closed_candles("PETR4")
        scan=scan_universe(BrapiClient(""),universe=({"symbol":"PETR4","asset_class":"ACAO_B3"},))
        self.assertTrue(scan["ranking"][0]["veto"]); self.assertFalse(scan["execution_authority"])
    def test_cliente_descarta_dia_corrente(self):
        now=datetime(2026,1,3,15,tzinfo=timezone.utc)
        rows=BrapiClient("local-test",opener=Opener(),now=now).fetch_closed_candles("PETR4")
        self.assertEqual(len(rows),2)
    def test_scanner_liquidez_e_vencido(self):
        today=date(2026,10,20)
        row=evaluate_symbol("PETR4","ACAO_B3",candles(),today=today)
        self.assertIn("dado_vencido",row["veto_reasons"])
        row=evaluate_symbol("PETR4","ACAO_B3",candles(volume=10),today=date(2026,9,18))
        self.assertIn("liquidez_insuficiente",row["veto_reasons"])
    def test_cache_ttl(self):
        with tempfile.TemporaryDirectory() as d:
            now=[1000.0]; cache=JsonCache(os.path.join(d,"c.json"),ttl_seconds=10,clock=lambda:now[0])
            cache.put("PETR4",[1]); self.assertFalse(cache.get("PETR4")["stale"])
            now[0]+=11; self.assertTrue(cache.get("PETR4")["stale"])
    def test_macro_sem_fred_placeholder(self):
        snap=macro_snapshot("")
        self.assertIn("sem_chave_fred",snap["veto_reasons"])
    def test_credenciais_brapi_fred_mascaradas(self):
        with tempfile.TemporaryDirectory() as d:
            save_credentials(d,brapi_key="brapi-local",fred_key="fred-local")
            self.assertTrue(configured_status(d)["brapi_configured"])
            self.assertEqual(read_credential(d,"BRAPI_API_KEY"),"brapi-local")
            self.assertNotIn("brapi-local",json.dumps(masked_status(d)))
    def test_dashboard_leitura(self):
        text=format_multiativos()
        self.assertIn("SOMENTE LEITURA",text); self.assertIn("VETO",text)
if __name__=="__main__": unittest.main()

class TlsFixTest(unittest.TestCase):
    def test_user_agent_e_http_code(self):
        import urllib.error,urllib.request
        from ultron.multiativos.client import _open_json
        seen={}
        class O:
            def open(self,req,timeout=30):
                seen['ua']=req.headers.get('User-agent'); raise urllib.error.HTTPError(req.full_url,401,'x',{},None)
        with self.assertRaises(MultiativosError) as cm:
            _open_json(urllib.request.Request('https://brapi.dev/api/quote/PETR4'),O())
        self.assertEqual(str(cm.exception),'http_401'); self.assertIn('ULTRON-LAB',seen['ua'])
    def test_tls_context_certifi(self):
        from ultron.multiativos import client
        self.assertIsNotNone(client.TLS_CONTEXT)
