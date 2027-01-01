"""Macro BCB sem chave e FRED fail-closed sem chave local."""
import json,urllib.parse,urllib.request
from ultron.multiativos.client import MultiativosError,_open_json

def fetch_bcb(opener=None):
    out={}
    for code,label in ((432,"selic_meta"),(433,"ipca_mensal"),(1,"ptax")):
        url=f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{code}/dados/ultimos/1?formato=json"
        data=_open_json(urllib.request.Request(url),opener)
        out[label]={"date":data[-1]["data"],"value":float(data[-1]["valor"])}
    return out

def fetch_fred(api_key="",opener=None):
    if not (api_key or "").strip(): raise MultiativosError("sem_chave_fred")
    url="https://api.stlouisfed.org/fred/series/observations?series_id=DFF&file_type=json&sort_order=desc&limit=1&api_key="+urllib.parse.quote(api_key.strip())
    data=_open_json(urllib.request.Request(url),opener)
    obs=data["observations"][0]; return {"fed_funds":{"date":obs["date"],"value":float(obs["value"])}}

def macro_snapshot(fred_key="",opener=None):
    out={"bcb":None,"fred":None,"veto_reasons":[]}
    try: out["bcb"]=fetch_bcb(opener)
    except Exception: out["veto_reasons"].append("bcb_indisponivel")
    try: out["fred"]=fetch_fred(fred_key,opener)
    except MultiativosError as exc: out["veto_reasons"].append(str(exc))
    except Exception: out["veto_reasons"].append("fred_indisponivel")
    return out
