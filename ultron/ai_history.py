"""Histórico/auditoria local de pareceres Multi-IA, sem segredos."""
import json, os, time

def audit_record(result, consensus=""):
    result = result if isinstance(result, dict) else {}
    return {
        "quando": result.get("timestamp") or time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "provider": str(result.get("provider") or "")[:40],
        "modelo": str(result.get("model_id") or "")[:120],
        "decisao": str(result.get("decision") or "AGUARDAR")[:20],
        "motivo": str(result.get("rationale") or "")[:500],
        "status": str(result.get("status") or "")[:40],
        "consenso": str(consensus or "")[:60],
        "paper_only": True, "execution_authority": False,
    }

def append_history(path, coordination):
    """Grava uma linha JSON por provedor; falha de disco não libera nada."""
    if not isinstance(coordination, dict): return []
    records = []
    for name in ("gemini", "openrouter", "groq"):
        if isinstance(coordination.get(name), dict):
            records.append(audit_record(coordination[name], coordination.get("consensus", "")))
    if not records: return []
    directory = os.path.dirname(path)
    if directory: os.makedirs(directory, mode=0o700, exist_ok=True)
    with open(path, "a", encoding="utf-8") as handle:
        for record in records: handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    try: os.chmod(path, 0o600)
    except OSError: pass
    return records

def load_history(path, limit=30):
    try:
        with open(path, encoding="utf-8") as handle: lines = handle.readlines()[-max(1, int(limit)):]
    except OSError: return []
    out = []
    for line in lines:
        try:
            item = json.loads(line)
            if isinstance(item, dict): out.append(item)
        except ValueError: pass
    return out
