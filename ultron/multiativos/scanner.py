"""Scanner leitura: ranking consultivo, sem autoridade de execução."""
from datetime import date
from ultron.indicators.market_state import evaluate_market_state
from ultron.multiativos.client import MultiativosError
from ultron.multiativos.universe import UNIVERSE,MIN_AVG_FINANCIAL_VOLUME_BRL,MAX_CANDLE_AGE_DAYS

CONFIG={"supertrend":True,"rsi":True,"ema200":True,"adx":False,"atr":True}

def evaluate_symbol(symbol,asset_class,candles,today=None):
    today=today or date.today(); veto=[]
    candles=list(candles or [])
    if len(candles)<210: veto.append("historico_insuficiente")
    last_date=None
    if candles:
        try: last_date=date.fromisoformat(str(candles[-1].get("date")))
        except Exception: veto.append("data_candle_invalida")
    if last_date and (today-last_date).days>MAX_CANDLE_AGE_DAYS: veto.append("dado_vencido")
    if last_date and last_date>=today: veto.append("candle_nao_fechado")
    state=evaluate_market_state(candles,CONFIG)
    veto.extend(state.get("veto_reasons") or [])
    avg_fin=0.0; volume_ratio=None
    if len(candles)>=20:
        recent=candles[-20:]; avg_vol=sum(float(c.get("volume") or 0) for c in recent)/20
        avg_fin=avg_vol*float(candles[-1]["close"])
        if avg_vol>0: volume_ratio=float(candles[-1].get("volume") or 0)/avg_vol
    if avg_fin<MIN_AVG_FINANCIAL_VOLUME_BRL: veto.append("liquidez_insuficiente")
    veto=sorted(set(veto)); permissive=not veto and bool(state.get("permissive"))
    score=0
    if permissive:
        score=60
        rsi=(state["indicators"].get("rsi") or {}).get("value") or 50
        score+=15 if 50<=rsi<=70 else 5
        score+=15 if volume_ratio and volume_ratio>=1 else 5
        score+=10
    return {"symbol":symbol,"asset_class":asset_class,"paper_only":True,"read_only":True,"execution_authority":False,"price":state.get("price"),"last_candle":last_date.isoformat() if last_date else None,"avg_financial_volume_brl":avg_fin,"volume_ratio":volume_ratio,"score":score,"permissive":permissive,"veto":not permissive,"veto_reasons":veto,"indicators":state.get("indicators",{})}

def scan_universe(client,cache=None,universe=UNIVERSE,today=None):
    rows=[]
    for item in universe:
        symbol=item["symbol"]; cached=cache.get(symbol) if cache else None
        try:
            if cached and not cached["stale"]: candles=cached["value"]
            else:
                candles=client.fetch_closed_candles(symbol)
                if cache: cache.put(symbol,candles)
            rows.append(evaluate_symbol(symbol,item["asset_class"],candles,today=today))
        except MultiativosError as exc:
            rows.append({"symbol":symbol,"asset_class":item["asset_class"],"paper_only":True,"read_only":True,"execution_authority":False,"price":None,"score":0,"permissive":False,"veto":True,"veto_reasons":[str(exc)],"indicators":{}})
        except Exception:
            rows.append({"symbol":symbol,"asset_class":item["asset_class"],"paper_only":True,"read_only":True,"execution_authority":False,"price":None,"score":0,"permissive":False,"veto":True,"veto_reasons":["erro_scanner"],"indicators":{}})
    rows.sort(key=lambda r:(not r["permissive"],-r["score"],r["symbol"]))
    return {"paper_only":True,"read_only":True,"execution_authority":False,"ranking":rows}
