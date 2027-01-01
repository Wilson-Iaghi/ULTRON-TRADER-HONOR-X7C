"""Tempo B3 timezone-aware; feriados oficiais nao presumidos."""
from datetime import datetime, timezone, timedelta
try:
    from zoneinfo import ZoneInfo
    B3_TZ=ZoneInfo("America/Sao_Paulo")
except Exception:
    B3_TZ=timezone(timedelta(hours=-3),name="America/Sao_Paulo")

def now_b3(clock=None):
    """clock: callable retornando datetime aware ou None."""
    now=clock() if clock else datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("relogio_sem_fuso")
    return now.astimezone(B3_TZ)

def today_b3(clock=None):
    return now_b3(clock).date()

def business_days_between(start,end):
    """Dias uteis (seg-sex) apos start ate end; feriados B3 nao inferidos."""
    if end<=start: return 0
    days=0; cur=start
    while cur<end:
        cur+=timedelta(days=1)
        if cur.weekday()<5: days+=1
    return days
