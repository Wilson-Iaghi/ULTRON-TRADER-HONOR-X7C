"""Cache JSON local thread/process-safe, escrita atomica e TTL."""
import contextlib,json,os,tempfile,threading,time
try:
    import fcntl
except Exception:
    fcntl=None
_LOCKS={}; _LOCKS_GUARD=threading.Lock()
def _thread_lock(path):
    key=os.path.abspath(path)
    with _LOCKS_GUARD:
        return _LOCKS.setdefault(key,threading.RLock())
class JsonCache:
    def __init__(self,path,ttl_seconds=6*3600,clock=None):
        self.path=path; self.ttl=ttl_seconds; self.clock=clock or time.time
        self._lock=_thread_lock(path)
    @contextlib.contextmanager
    def _locked(self):
        with self._lock:
            directory=os.path.dirname(os.path.abspath(self.path)); os.makedirs(directory,exist_ok=True)
            fh=open(self.path+".lock","a+",encoding="utf-8")
            try:
                if fcntl: fcntl.flock(fh.fileno(),fcntl.LOCK_EX)
                yield
            finally:
                try:
                    if fcntl: fcntl.flock(fh.fileno(),fcntl.LOCK_UN)
                finally: fh.close()
    def _read_unlocked(self):
        try:
            with open(self.path,encoding="utf-8") as fh: data=json.load(fh)
            return data if isinstance(data,dict) else {}
        except Exception: return {}
    def get(self,key):
        with self._locked():
            item=self._read_unlocked().get(key)
            try:
                age=self.clock()-float(item["fetched_at"]); value=item["value"]
            except Exception: return None
            return {"value":value,"age_seconds":age,"stale":age>self.ttl or age<0}
    def put(self,key,value):
        with self._locked():
            data=self._read_unlocked(); data[key]={"fetched_at":self.clock(),"value":value}
            directory=os.path.dirname(os.path.abspath(self.path)); os.makedirs(directory,exist_ok=True)
            fd,tmp=tempfile.mkstemp(prefix=".multiativos-",dir=directory,text=True)
            try:
                with os.fdopen(fd,"w",encoding="utf-8") as fh:
                    json.dump(data,fh,ensure_ascii=False); fh.flush(); os.fsync(fh.fileno())
                os.replace(tmp,self.path)
            finally:
                if os.path.exists(tmp): os.unlink(tmp)
