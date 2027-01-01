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
        self.assertIn("sem_chave_fred",snap["unavailable"])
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

class AuditoriaFase1Test(unittest.TestCase):
    def test_liquidez_media_volume_financeiro_por_candle(self):
        rows=candles(260)
        for row in rows[-20:]: row.update(volume=1_000_000,open=10,high=10,low=10,close=10)
        rows[-1]["close"]=100; rows[-1]["high"]=101  # metodo antigo: 1mi*100=100mi; correto=(19*10mi+100mi)/20=14,5mi
        row=evaluate_symbol("PETR4","ACAO_B3",rows,today=date(2026,9,18))
        self.assertEqual(row["avg_financial_volume_brl"],14_500_000)
        for row2 in rows[-20:]: row2.update(open=1,high=1,low=1,close=1)
        rows[-1]["close"]=100; rows[-1]["high"]=101
        row=evaluate_symbol("PETR4","ACAO_B3",rows,today=date(2026,9,18))
        self.assertEqual(row["avg_financial_volume_brl"],5_950_000)
        self.assertIn("liquidez_insuficiente",row["veto_reasons"])
    def test_candles_invalidos_fail_closed(self):
        base=candles(260); today=date(2026,9,18)
        cases=[]
        x=[dict(r) for r in base]; x[-1]["close"]=-1; cases.append(x)
        x=[dict(r) for r in base]; x[-1]["volume"]=float("inf"); cases.append(x)
        x=[dict(r) for r in base]; x[-1]["date"]=x[-2]["date"]; cases.append(x)
        x=[dict(r) for r in base]; x[-1],x[-2]=x[-2],x[-1]; cases.append(x)
        x=[dict(r) for r in base]; x[-1]["date"]="2026-09-19"; cases.append(x)
        x=[dict(r) for r in base]; x[-1]["date"]=today.isoformat(); cases.append(x)
        for rows in cases:
            row=evaluate_symbol("PETR4","ACAO_B3",rows,today=today)
            self.assertTrue(row["veto"]); self.assertFalse(row["permissive"])
    def test_cache_concorrente_integridade(self):
        import threading
        with tempfile.TemporaryDirectory() as d:
            path=os.path.join(d,"c.json"); cache=JsonCache(path)
            threads=[threading.Thread(target=cache.put,args=(f"S{i}",[i])) for i in range(20)]
            [t.start() for t in threads]; [t.join() for t in threads]
            data=json.load(open(path,encoding="utf-8")); self.assertEqual(len(data),20)
    def test_retry_transitorio_e_sem_retry_validacao(self):
        class Flaky:
            def __init__(self): self.calls=0
            def fetch_closed_candles(self,symbol,timeout=30):
                self.calls+=1
                if self.calls<3: raise MultiativosError("timeout")
                return candles(260)
        client=Flaky(); scan=scan_universe(client,universe=({"symbol":"PETR4","asset_class":"ACAO_B3"},),today=date(2026,9,18),sleep=lambda _:None)
        self.assertEqual(client.calls,3); self.assertNotIn("timeout",scan["ranking"][0]["veto_reasons"])
        class Bad:
            def __init__(self): self.calls=0
            def fetch_closed_candles(self,symbol,timeout=30): self.calls+=1; raise MultiativosError("candle_invalido")
        bad=Bad(); scan_universe(bad,universe=({"symbol":"PETR4","asset_class":"ACAO_B3"},),sleep=lambda _:None)
        self.assertEqual(bad.calls,1)
    def test_timeout_global_e_cancelamento(self):
        class Slow:
            def fetch_closed_candles(self,symbol,timeout=30): raise MultiativosError("timeout")
        now=[0.0]
        scan=scan_universe(Slow(),universe=({"symbol":"PETR4","asset_class":"ACAO_B3"},{"symbol":"VALE3","asset_class":"ACAO_B3"}),timeout_seconds=1,monotonic=lambda:now[0],sleep=lambda s:now.__setitem__(0,now[0]+s+1))
        self.assertTrue(all(r["veto"] for r in scan["ranking"]))
        import threading; ev=threading.Event(); ev.set()
        scan=scan_universe(Slow(),universe=({"symbol":"PETR4","asset_class":"ACAO_B3"},),cancel_event=ev)
        self.assertIn("cancelado",scan["ranking"][0]["veto_reasons"])
    def test_macro_informativo_sem_veto(self):
        snap=macro_snapshot("")
        self.assertTrue(snap["informative_only"]); self.assertFalse(snap["influences_signal"]); self.assertEqual(snap["veto_reasons"],[])
        text=format_multiativos({"ranking":[]},snap)
        self.assertIn("não influencia o sinal",text); self.assertNotIn("VETO macro",text)
    def test_calendario_b3_relogio_injetavel(self):
        from ultron.multiativos.calendar import today_b3
        # 2027-01-01 02:30 UTC ainda e 2026-12-31 em Sao Paulo.
        self.assertEqual(today_b3(lambda:datetime(2027,1,1,2,30,tzinfo=timezone.utc)),date(2026,12,31))
