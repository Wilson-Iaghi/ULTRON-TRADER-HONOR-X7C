"""Cache JSON local com TTL e marcação de dado vencido."""
import json,os,tempfile,time

class JsonCache:
    def __init__(self,path,ttl_seconds=6*3600,clock=None):
        self.path=path; self.ttl=ttl_seconds; self.clock=clock or time.time
    def get(self,key):
        try:
            with open(self.path,encoding="utf-8") as fh: data=json.load(fh)
            item=data[key]; age=self.clock()-float(item["fetched_at"])
            return {"value":item["value"],"age_seconds":age,"stale":age>self.ttl}
        except Exception: return None
    def put(self,key,value):
        data={}
        try:
            with open(self.path,encoding="utf-8") as fh: data=json.load(fh)
        except Exception: data={}
        data[key]={"fetched_at":self.clock(),"value":value}
        directory=os.path.dirname(os.path.abspath(self.path)); os.makedirs(directory,exist_ok=True)
        fd,tmp=tempfile.mkstemp(prefix=".multiativos-",dir=directory,text=True)
        try:
            with os.fdopen(fd,"w",encoding="utf-8") as fh: json.dump(data,fh,ensure_ascii=False)
            os.replace(tmp,self.path)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)
