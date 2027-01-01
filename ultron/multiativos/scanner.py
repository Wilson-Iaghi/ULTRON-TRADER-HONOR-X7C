"""Scanner leitura consultivo, fail-closed, sem autoridade de execucao."""
import math,threading,time
from datetime import date,timedelta
from ultron.indicators.market_state import evaluate_market_state
from ultron.multiativos.calendar import today_b3,business_days_between
from ultron.multiativos.client import MultiativosError
from ultron.multiativos.universe import UNIVERSE,MIN_AVG_FINANCIAL_VOLUME_BRL,MAX_CANDLE_AGE_DAYS
CONFIG={"supertrend":True,"rsi":True,"ema200":True,"adx":False,"atr":True}
LIQUIDITY_WINDOW=20
TRANSIENT={"timeout","sem_dns","falha_rede_ou_resposta","http_429","http_500","http_502","http_503","http_504"}
_SCAN_LOCK=threading.Lock()

def _finite(value):
    return isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(float(value))

def validate_candles(candles,today):
    reasons=[]; parsed=[]
    if not isinstance(candles,list) or not candles: return ["historico_ausente"],[]
    seen=set(); previous=None
    for candle in candles:
        if not isinstance(candle,dict): reasons.append("candle_invalido"); continue
        try: day=date.fromisoformat(str(candle.get("date")))
        except Exception: reasons.append("data_candle_invalida"); continue
        if day in seen: reasons.append("candle_duplicado")
        if previous is not None and day<previous: reasons.append("candles_fora_de_ordem")
        if previous is not None and (day-previous).days>10: reasons.append("gap_historico")
        seen.add(day); previous=day; parsed.append(day)
        vals=[candle.get(k) for k in ("open","high","low","close","volume")]
        if not all(_finite(v) for v in vals): reasons.append("candle_invalido"); continue
        o,h,l,c,v=[float(x) for x in vals]
        if min(o,h,l,c)<=0 or v<0 or h<max(o,c,l) or l>min(o,c,h): reasons.append("candle_inconsistente")
    if parsed:
        last=parsed[-1]
        if last>today: reasons.append("candle_futuro")
        elif last==today: reasons.append("candle_nao_fechado")
        elif business_days_between(last,today)>5 or (today-last).days>MAX_CANDLE_AGE_DAYS: reasons.append("dado_vencido")
    return sorted(set(reasons)),parsed

def evaluate_symbol(symbol,asset_class,candles,today=None,clock=None):
    today=today or today_b3(clock); candles=list(candles or [])
    veto,parsed=validate_candles(candles,today)
    if len(candles)<210: veto.append("historico_insuficiente")
    avg_fin=None; volume_ratio=None
    if len(candles)>=LIQUIDITY_WINDOW and not veto:
        recent=candles[-LIQUIDITY_WINDOW:]
        # BRL/dia: media de volume_i * close_i, nao avg(volume)*ultimo close.
        avg_fin=sum(float(c["volume"])*float(c["close"]) for c in recent)/LIQUIDITY_WINDOW
        avg_vol=sum(float(c["volume"]) for c in recent)/LIQUIDITY_WINDOW
        if avg_vol>0: volume_ratio=float(candles[-1]["volume"])/avg_vol
        if avg_fin<MIN_AVG_FINANCIAL_VOLUME_BRL: veto.append("liquidez_insuficiente")
    state=evaluate_market_state(candles,CONFIG) if not veto else {"permissive":False,"price":float(candles[-1]["close"]) if candles and _finite(candles[-1].get("close")) else None,"indicators":{},"veto_reasons":[]}
    veto.extend(state.get("veto_reasons") or []); veto=sorted(set(veto))
    permissive=not veto and bool(state.get("permissive")); score=0
    if permissive:
        rsi=(state["indicators"].get("rsi") or {}).get("value") or 50
        score=60+(15 if 50<=rsi<=70 else 5)+(15 if volume_ratio and volume_ratio>=1 else 5)+10
    return {"symbol":symbol,"asset_class":asset_class,"paper_only":True,"read_only":True,"execution_authority":False,"price":state.get("price"),"last_candle":parsed[-1].isoformat() if parsed else None,"avg_financial_volume_brl":avg_fin,"liquidity_window_days":LIQUIDITY_WINDOW,"volume_ratio":volume_ratio,"score":score,"permissive":permissive,"veto":not permissive,"veto_reasons":veto,"indicators":state.get("indicators",{})}

def _fetch_with_retries(client,symbol,deadline,monotonic,sleep,max_retries):
    attempt=0
    while True:
        remaining=deadline-monotonic()
        if remaining<=0: raise MultiativosError("timeout_global")
        try:
            try: return client.fetch_closed_candles(symbol,timeout=min(30,remaining))
            except TypeError: return client.fetch_closed_candles(symbol)
        except MultiativosError as exc:
            if str(exc) not in TRANSIENT or attempt>=max_retries: raise
            delay=min(0.25*(2**attempt),max(0,deadline-monotonic()))
            if delay<=0: raise MultiativosError("timeout_global") from exc
            sleep(delay); attempt+=1

def scan_universe(client,cache=None,universe=UNIVERSE,today=None,clock=None,timeout_seconds=45,max_retries=2,progress=None,cancel_event=None,monotonic=None,sleep=None):
    if not _SCAN_LOCK.acquire(blocking=False):
        return {"paper_only":True,"read_only":True,"execution_authority":False,"status":"atualizacao_em_andamento","ranking":[]}
    monotonic=monotonic or time.monotonic; sleep=sleep or time.sleep
    deadline=monotonic()+max(0,float(timeout_seconds)); rows=[]
    try:
        for index,item in enumerate(universe,1):
            symbol=item["symbol"]
            if progress: progress(index,len(universe),symbol,"consultando")
            if cancel_event is not None and cancel_event.is_set():
                rows.append(_error_row(item,"cancelado")); continue
            if monotonic()>=deadline:
                rows.append(_error_row(item,"timeout_global")); continue
            cached=cache.get(symbol) if cache else None
            try:
                if cached and not cached["stale"]: candles=cached["value"]
                else:
                    candles=_fetch_with_retries(client,symbol,deadline,monotonic,sleep,max_retries)
                    if cache: cache.put(symbol,candles)
                rows.append(evaluate_symbol(symbol,item["asset_class"],candles,today=today,clock=clock))
            except MultiativosError as exc:
                if cached and cached.get("value"):
                    row=evaluate_symbol(symbol,item["asset_class"],cached["value"],today=today,clock=clock)
                    row["veto"]=True; row["permissive"]=False; row["score"]=0
                    row["veto_reasons"]=sorted(set(row["veto_reasons"]+["cache_vencido",str(exc)])); rows.append(row)
                else: rows.append(_error_row(item,str(exc)))
            except Exception: rows.append(_error_row(item,"erro_scanner"))
            if progress: progress(index,len(universe),symbol,"concluido")
    finally: _SCAN_LOCK.release()
    rows.sort(key=lambda r:(not r["permissive"],-r["score"],r["symbol"]))
    return {"paper_only":True,"read_only":True,"execution_authority":False,"status":"concluido","ranking":rows}

def _error_row(item,reason):
    return {"symbol":item["symbol"],"asset_class":item["asset_class"],"paper_only":True,"read_only":True,"execution_authority":False,"price":None,"score":0,"permissive":False,"veto":True,"veto_reasons":[reason],"indicators":{}}
