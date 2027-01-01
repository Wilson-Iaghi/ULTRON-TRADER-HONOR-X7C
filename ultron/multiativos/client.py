"""Cliente brapi somente leitura. Chave só local, nunca logada."""
import json,socket,ssl,urllib.error,urllib.parse,urllib.request
try:
 import certifi
 TLS_CONTEXT=ssl.create_default_context(cafile=certifi.where())
except Exception:
 TLS_CONTEXT=ssl.create_default_context()
from datetime import datetime,timezone,timedelta

class MultiativosError(Exception):
    pass

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args): raise MultiativosError("redirect_recusado")

def _open_json(request,opener=None):
    if not request.headers.get("User-agent"):
        request.add_header("User-Agent","ULTRON-LAB-Android/1.4.6 paper-only")
        request.add_header("Accept","application/json")
    try:
        opener=opener or urllib.request.build_opener(_NoRedirect(),urllib.request.HTTPSHandler(context=TLS_CONTEXT))
        with opener.open(request,timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except MultiativosError: raise
    except urllib.error.HTTPError as exc:
        raise MultiativosError(f"http_{exc.code}") from exc
    except Exception as exc:
        reason=getattr(exc,"reason",exc)
        if isinstance(reason,ssl.SSLError) or "certificate" in str(reason).lower():
            raise MultiativosError("falha_tls") from exc
        if isinstance(reason,socket.gaierror):
            raise MultiativosError("sem_dns") from exc
        if isinstance(reason,(TimeoutError,socket.timeout)):
            raise MultiativosError("timeout") from exc
        raise MultiativosError("falha_rede_ou_resposta") from exc

class BrapiClient:
    def __init__(self,api_key="",opener=None,now=None):
        self._api_key=(api_key or "").strip(); self._opener=opener; self._now=now
    def fetch_closed_candles(self,symbol):
        if not self._api_key: raise MultiativosError("sem_chave_brapi")
        symbol=str(symbol).upper().strip()
        if not symbol.isalnum(): raise MultiativosError("simbolo_invalido")
        url="https://brapi.dev/api/quote/"+urllib.parse.quote(symbol)+"?range=1y&interval=1d"
        req=urllib.request.Request(url,headers={"Authorization":"Bearer "+self._api_key,"Accept":"application/json"})
        data=_open_json(req,self._opener)
        try: history=data["results"][0]["historicalDataPrice"]
        except Exception as exc: raise MultiativosError("resposta_sem_historico") from exc
        now=self._now or datetime.now(timezone.utc)
        # Brasil sem horário de verão: dia corrente aproximado UTC-3.
        today_br=(now-timedelta(hours=3)).date()
        candles=[]
        for row in history:
            try:
                day=datetime.fromtimestamp(float(row["date"]),timezone.utc).date()
                candle={"date":day.isoformat(),"open":float(row["open"]),"high":float(row["high"]),"low":float(row["low"]),"close":float(row["close"]),"volume":float(row.get("volume") or 0)}
            except Exception: continue
            if day<today_br: candles.append(candle)  # só candle fechado
        if not candles: raise MultiativosError("sem_candle_fechado")
        return candles
