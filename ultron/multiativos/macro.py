"""Macro apenas informativo; nao influencia sinal nem cria veto operacional."""
import urllib.parse,urllib.request
from ultron.multiativos.client import MultiativosError,_open_json
def fetch_bcb(opener=None,timeout=15):
    out={}
    for code,label in ((432,"selic_meta"),(433,"ipca_mensal"),(1,"ptax")):
        url=f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{code}/dados/ultimos/1?formato=json"
        data=_open_json(urllib.request.Request(url),opener,timeout=timeout)
        try: out[label]={"date":data[-1]["data"],"value":float(data[-1]["valor"])}
        except Exception as exc: raise MultiativosError("bcb_resposta_invalida") from exc
    return out
def fetch_fred(api_key="",opener=None,timeout=15):
    if not (api_key or "").strip(): raise MultiativosError("sem_chave_fred")
    url="https://api.stlouisfed.org/fred/series/observations?series_id=DFF&file_type=json&sort_order=desc&limit=1&api_key="+urllib.parse.quote(api_key.strip())
    data=_open_json(urllib.request.Request(url),opener,timeout=timeout)
    try:
        obs=data["observations"][0]; return {"fed_funds":{"date":obs["date"],"value":float(obs["value"])}}
    except Exception as exc: raise MultiativosError("fred_resposta_invalida") from exc
def macro_snapshot(fred_key="",opener=None,timeout=15):
    out={"bcb":None,"fred":None,"informative_only":True,"influences_signal":False,"unavailable":[]}
    try: out["bcb"]=fetch_bcb(opener,timeout=timeout)
    except Exception: out["unavailable"].append("bcb_indisponivel")
    try: out["fred"]=fetch_fred(fred_key,opener,timeout=timeout)
    except MultiativosError as exc: out["unavailable"].append(str(exc))
    except Exception: out["unavailable"].append("fred_indisponivel")
    out["veto_reasons"]=[]  # compatibilidade: macro nao veta nesta fase
    return out
