"""Cliente brapi somente leitura. Chave so local, nunca logada."""
import json,math,socket,ssl,urllib.error,urllib.parse,urllib.request
try:
 import certifi
 TLS_CONTEXT=ssl.create_default_context(cafile=certifi.where())
except Exception:
 TLS_CONTEXT=ssl.create_default_context()
from datetime import datetime,timezone
from ultron.multiativos.calendar import B3_TZ,today_b3

class MultiativosError(Exception): pass
class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args): raise MultiativosError("redirect_recusado")

def _open_json(request,opener=None,timeout=30):
    if timeout<=0: raise MultiativosError("timeout")
    if not request.headers.get("User-agent"):
        request.add_header("User-Agent","ULTRON-LAB-Android/1.4.8 paper-only")
        request.add_header("Accept","application/json")
    try:
        opener=opener or urllib.request.build_opener(_NoRedirect(),urllib.request.HTTPSHandler(context=TLS_CONTEXT))
        with opener.open(request,timeout=timeout) as response:
            raw=response.read()
        return json.loads(raw.decode("utf-8"))
    except MultiativosError: raise
    except urllib.error.HTTPError as exc: raise MultiativosError(f"http_{exc.code}") from exc
    except (ValueError,UnicodeDecodeError,json.JSONDecodeError) as exc: raise MultiativosError("resposta_invalida") from exc
    except Exception as exc:
        reason=getattr(exc,"reason",exc)
        if isinstance(reason,ssl.SSLError) or "certificate" in str(reason).lower(): raise MultiativosError("falha_tls") from exc
        if isinstance(reason,socket.gaierror): raise MultiativosError("sem_dns") from exc
        if isinstance(reason,(TimeoutError,socket.timeout)) or "timed out" in str(reason).lower(): raise MultiativosError("timeout") from exc
        raise MultiativosError("falha_rede_ou_resposta") from exc

def _number(value):
    if isinstance(value,bool) or value is None: raise ValueError
    out=float(value)
    if not math.isfinite(out): raise ValueError
    return out

class BrapiClient:
    def __init__(self,api_key="",opener=None,now=None):
        self._api_key=(api_key or "").strip(); self._opener=opener; self._now=now
    def fetch_closed_candles(self,symbol,timeout=30):
        if not self._api_key: raise MultiativosError("sem_chave_brapi")
        symbol=str(symbol).upper().strip()
        if not symbol.isalnum(): raise MultiativosError("simbolo_invalido")
        url="https://brapi.dev/api/quote/"+urllib.parse.quote(symbol)+"?range=1y&interval=1d"
        req=urllib.request.Request(url,headers={"Authorization":"Bearer "+self._api_key,"Accept":"application/json"})
        data=_open_json(req,self._opener,timeout=timeout)
        try:
            result=data["results"][0]; history=result["historicalDataPrice"]
            returned=str(result.get("symbol") or symbol).upper()
        except Exception as exc: raise MultiativosError("resposta_sem_historico") from exc
        if returned!=symbol: raise MultiativosError("simbolo_divergente")
        if not isinstance(history,list) or not history: raise MultiativosError("resposta_sem_historico")
        today=today_b3(lambda:self._now) if self._now else today_b3()
        candles=[]; seen=set(); previous=None
        for row in history:
            try:
                if not isinstance(row,dict): raise ValueError
                stamp=_number(row["date"]); day=datetime.fromtimestamp(stamp,timezone.utc).date()  # timestamp diario brapi: data-calendario UTC, comparada ao hoje B3
                candle={"date":day.isoformat(),"open":_number(row["open"]),"high":_number(row["high"]),"low":_number(row["low"]),"close":_number(row["close"]),"volume":_number(row["volume"])}
                if row.get("adjustedClose") is not None: candle["adjusted_close"]=_number(row["adjustedClose"])
            except Exception as exc: raise MultiativosError("candle_invalido") from exc
            if day in seen: raise MultiativosError("candle_duplicado")
            if previous is not None and day<previous: raise MultiativosError("candles_fora_de_ordem")
            seen.add(day); previous=day
            if day>today: raise MultiativosError("candle_futuro")
            if day<today: candles.append(candle)
        if not candles: raise MultiativosError("sem_candle_fechado")
        return candles
