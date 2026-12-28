import unittest
from strategy_engine import ema, detect_patterns, analyze, atr, volatility_veto
def c(o,h,l,cl): return {"open":o,"high":h,"low":l,"close":cl}
class T(unittest.TestCase):
    def test_ema(self): self.assertIsNone(ema([1,2],8)); self.assertAlmostEqual(ema([10]*30,8),10)
    def test_pin_bar_alta(self):
        cs=[c(10,10.1,9.9,10),c(10,10.1,9.9,10),c(10,10.05,9.0,10.02)]
        self.assertIn("PIN_BAR_ALTA",detect_patterns(cs))
    def test_engolfo(self):
        cs=[c(10,10.1,9.9,10),c(10,10.1,9.4,9.5),c(9.4,10.2,9.3,10.1)]
        self.assertIn("ENGOLFO_ALTA",detect_patterns(cs))
    def test_analyze_poucos(self): self.assertEqual(analyze([c(1,1,1,1)]*5)["signal"],"AGUARDAR")
    def test_analyze_paper(self):
        cs=[c(100+i*0.1,100.2+i*0.1,99.9+i*0.1,100.1+i*0.1) for i in range(130)]
        r=analyze(cs,"ALTA",balance=50); self.assertEqual(r["execution"],"PAPER_ONLY"); self.assertLessEqual(r["risk_usdt"],0.5)
    def test_atr_veto(self):
        calm=[c(100,100.2,99.8,100) for _ in range(70)]
        wild=calm+[c(100,110,90,105) for _ in range(15)]
        self.assertFalse(volatility_veto(calm)); self.assertTrue(volatility_veto(wild)); self.assertIsNotNone(atr(wild))
if __name__=="__main__": unittest.main()

class TestFiltrosBacktest(unittest.TestCase):
    def _tendencia_com_pin(self):
        # alta forte (EMA separada) + pin bar de alta no fim, perto do suporte
        cs=[c(100+i*0.3,100.4+i*0.3,99.8+i*0.3,100.3+i*0.3) for i in range(130)]
        p=cs[-1]["close"]
        cs.append(c(p,p+0.05,p-2.0,p+0.02))
        return cs
    def test_campos_novos(self):
        r=analyze(self._tendencia_com_pin(),"ALTA",balance=50)
        self.assertIn("ema_sep_pct",r); self.assertIn("atr_ratio",r)
        if r["signal"]!="AGUARDAR":
            self.assertIsNotNone(r["target_reference"])
            self.assertGreater(r["target_reference"],r["entry_reference"])
    def test_veto_ema_junta(self):
        cs=self._tendencia_com_pin()
        r=analyze(cs,"ALTA",balance=50,min_ema_sep_pct=99.0)
        self.assertEqual(r["signal"],"AGUARDAR")
    def test_config_antiga_reproduzivel(self):
        cs=self._tendencia_com_pin()
        r=analyze(cs,"ALTA",balance=50,min_ema_sep_pct=0.0,atr_veto_factor=3.0)
        self.assertIn(r["signal"],("COMPRA_SIMULADA","AGUARDAR"))


class TestFaixaA(unittest.TestCase):
    def _serie(self, n):
        return [c(100+i*0.3,100.4+i*0.3,99.8+i*0.3,100.3+i*0.3) for i in range(n)]
    def test_warmup(self):
        r=analyze(self._serie(50),"ALTA",balance=50)
        self.assertEqual(r["signal"],"AGUARDAR")
        self.assertTrue(any("warmup" in x for x in r["reasons"]))
    def test_veto_custo_stop(self):
        cs=self._serie(130); p=cs[-1]["close"]
        cs.append(c(p,p+0.05,p-2.0,p+0.02))
        r=analyze(cs,"ALTA",balance=50,min_stop_cost_multiple=999.0)
        self.assertEqual(r["signal"],"AGUARDAR")
        self.assertTrue(any("stop curto" in x for x in r["reasons"]) or
                        r["score"]<4)
    def test_warmup_dobrado_mesmo_sinal(self):
        a=analyze(self._serie(130),"ALTA",balance=50)
        b=analyze(self._serie(260),"ALTA",balance=50)
        self.assertEqual(a["signal"],b["signal"])
