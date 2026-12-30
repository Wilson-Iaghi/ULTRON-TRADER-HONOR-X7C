"""Rede pública Binance: classificação, fallback oficial e backoff.

Somente dados públicos Spot. Nenhuma chave, assinatura ou ordem.
Fallback entre hosts oficiais só para falha de transporte/DNS/TLS/5xx.
HTTP 403/418/429 nunca gira de host: seria contornar limite/bloqueio
por IP; nesses casos respeita Retry-After e agenda nova tentativa.
"""
import errno
import json
import random
import socket
import ssl
import urllib.error
import urllib.parse
import urllib.request

import certifi

PAPER_ONLY = True
# data-api é o host oficial só de market data; os demais são os
# endpoints públicos oficiais documentados pela Binance.
PUBLIC_BASES = (
    "https://data-api.binance.vision",
    "https://api.binance.com",
    "https://api-gcp.binance.com",
    "https://api1.binance.com",
    "https://api2.binance.com",
    "https://api3.binance.com",
    "https://api4.binance.com",
)
TLS_CONTEXT = ssl.create_default_context(cafile=certifi.where())
MAX_ATTEMPTS = 4
TIMEOUT_SECONDS = 8


class MarketNetworkError(RuntimeError):
    def __init__(self, category, detail="", host="", status=None,
                 retry_after=None, attempts=0):
        self.category = category
        self.detail = str(detail)[:160]
        self.host = host
        self.status = status
        self.retry_after = retry_after
        self.attempts = attempts
        super().__init__(self.sanitized())

    def sanitized(self):
        parts = [self.category]
        if self.status:
            parts.append(f"HTTP {self.status}")
        if self.host:
            parts.append(self.host)
        if self.detail:
            parts.append(self.detail)
        return " | ".join(parts)

    def user_message(self):
        return {
            "sem_internet": "Sem internet ou DNS indisponível no aparelho.",
            "timeout": "A Binance demorou demais para responder (timeout).",
            "conexao_recusada": "A conexão com a Binance foi recusada.",
            "conexao_interrompida": (
                "A conexão com a Binance foi interrompida pela rede "
                "do aparelho (ex.: troca 4G/Wi-Fi ou economia de bateria)."),
            "tls": "Falha de segurança TLS ao conectar na Binance.",
            "rate_limit": (
                "Limite de requisições da Binance atingido; aguardando "
                "o tempo indicado antes de tentar de novo."),
            "ip_bloqueado": (
                "A Binance bloqueou temporariamente este IP; aguardando "
                "o tempo indicado, sem tentar contornar."),
            "binance_indisponivel": (
                "A Binance está indisponível ou respondeu erro interno."),
            "http": "A Binance recusou a consulta pública de mercado.",
            "resposta_invalida": (
                "A Binance respondeu em formato inesperado; dado descartado."),
        }.get(self.category, "Falha de rede ao consultar a Binance.")


def classify_error(exc):
    """Classe sanitizada: sem URL com parâmetros, sem segredo."""
    if isinstance(exc, urllib.error.HTTPError):
        if exc.code == 429:
            return "rate_limit"
        if exc.code in (403, 418):
            return "ip_bloqueado"
        if exc.code >= 500:
            return "binance_indisponivel"
        return "http"
    reason = getattr(exc, "reason", exc)
    if isinstance(reason, ssl.SSLError) or isinstance(exc, ssl.SSLError):
        return "tls"
    if isinstance(reason, socket.gaierror):
        return "sem_internet"
    if isinstance(reason, (TimeoutError, socket.timeout)) or isinstance(
            exc, (TimeoutError, socket.timeout)):
        return "timeout"
    err = getattr(reason, "errno", None) or getattr(exc, "errno", None)
    if err == errno.ECONNREFUSED:
        return "conexao_recusada"
    if err in (errno.ECONNABORTED, errno.ECONNRESET, errno.EPIPE,
               errno.ENETUNREACH, errno.EHOSTUNREACH, errno.ETIMEDOUT):
        # Errno 103/104/110/101/113: transporte caiu; não prova que a
        # Binance caiu, aponta rede local/operadora/sistema.
        return "conexao_interrompida" if err != errno.ETIMEDOUT else "timeout"
    text = str(reason).lower()
    if "timed out" in text or "timeout" in text:
        return "timeout"
    if "name or service not known" in text or "nodename" in text:
        return "sem_internet"
    if "connection refused" in text:
        return "conexao_recusada"
    if "connection abort" in text or "connection reset" in text:
        return "conexao_interrompida"
    if "certificate" in text or "ssl" in text:
        return "tls"
    return "conexao_interrompida"


def _retry_after(exc):
    headers = getattr(exc, "headers", None) or getattr(exc, "hdrs", None)
    if not headers:
        return None
    try:
        value = headers.get("Retry-After")
        return max(0, int(float(value))) if value is not None else None
    except (TypeError, ValueError):
        return None


def backoff_seconds(consecutive_failures, retry_after=None, jitter=None):
    """30, 60, 120, 240, teto 300s, com jitter; Retry-After manda."""
    failures = max(1, int(consecutive_failures or 1))
    base = min(300, 30 * (2 ** (failures - 1)))
    if jitter is None:
        jitter = random.uniform(0, min(10, base * 0.1))
    wait = base + max(0.0, float(jitter))
    if retry_after is not None:
        wait = max(wait, float(retry_after))
    return wait


def get_json(path, params=None, opener=None, sleep=None, bases=None,
             timeout=TIMEOUT_SECONDS, max_attempts=MAX_ATTEMPTS):
    """GET público com fallback limitado entre hosts oficiais.

    Uma tentativa por host, no máximo ``max_attempts``. Erro de
    transporte tenta o próximo host; 403/418/429 para na hora.
    """
    opener = opener or urllib.request.urlopen
    query = urllib.parse.urlencode(params or {})
    suffix = path + ("?" + query if query else "")
    last = None
    hosts = list(bases or PUBLIC_BASES)[:max(1, max_attempts)]
    for index, base in enumerate(hosts):
        host = urllib.parse.urlparse(base).netloc
        req = urllib.request.Request(
            base + suffix,
            headers={"User-Agent": "ULTRON-TRADER-Android/1.4 paper-only",
                     "Accept": "application/json"})
        try:
            with opener(req, timeout=timeout, context=TLS_CONTEXT) as resp:
                raw = resp.read()
            return json.loads(raw.decode("utf-8"))
        except urllib.error.HTTPError as exc:
            category = classify_error(exc)
            last = MarketNetworkError(
                category, host=host, status=exc.code,
                retry_after=_retry_after(exc), attempts=index + 1)
            if category in ("rate_limit", "ip_bloqueado", "http"):
                raise last
        except (ValueError, UnicodeDecodeError) as exc:
            raise MarketNetworkError(
                "resposta_invalida", type(exc).__name__, host=host,
                attempts=index + 1)
        except Exception as exc:  # transporte/DNS/TLS/timeout
            last = MarketNetworkError(
                classify_error(exc), f"{type(exc).__name__}: {exc}",
                host=host, attempts=index + 1)
        if index + 1 < len(hosts) and sleep:
            sleep(0.4 * (index + 1))
    raise last or MarketNetworkError("conexao_interrompida")
