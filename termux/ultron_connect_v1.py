#!/usr/bin/env python3
"""ULTRON CONNECT V1 — cliente Termux de LEITURA da inbox no GitHub.

Somente leitura: lista e exibe tarefas Markdown de bridge/inbox/ e gera
rascunhos locais de resposta. Não executa conteúdo recebido, não escreve
no GitHub, não usa token (repositório público) e não toca no robô trader.

Uso:
  python ultron_connect_v1.py list
  python ultron_connect_v1.py read <arquivo.md>
  python ultron_connect_v1.py draft <arquivo.md> [--force]
"""
import json
import os
import sys
import urllib.error
import urllib.request
from urllib.parse import urlparse

OWNER = "Wilson-Iaghi"
REPO = "ULTRON-TRADER-HONOR-X7C"
BRANCH = "master"
INBOX_PATH = "bridge/inbox"
API_URL = (f"https://api.github.com/repos/{OWNER}/{REPO}"
           f"/contents/{INBOX_PATH}?ref={BRANCH}")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INDEX_FILE = os.path.join(BASE_DIR, ".ultron_connect_index.json")
DRAFTS_DIR = os.path.join(BASE_DIR, "outbox_drafts")
ALLOWED_HOSTS = ("raw.githubusercontent.com", "github.com")


class ConnectError(Exception):
    """Erro claro para o usuário, sem traceback."""


def _get_json(url, opener=None):
    req = urllib.request.Request(url, headers={
        "User-Agent": "UltronConnect/1.0",
        "Accept": "application/vnd.github+json"})
    try:
        with (opener or urllib.request.urlopen)(req, timeout=15) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        if e.code in (403, 429):
            raise ConnectError(
                "Limite de requisições do GitHub atingido. "
                "Espere alguns minutos e tente de novo.") from e
        raise ConnectError(f"GitHub respondeu HTTP {e.code}.") from e
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise ConnectError(f"Falha de rede ao falar com o GitHub: {e}") from e
    except (json.JSONDecodeError, ValueError) as e:
        raise ConnectError("Resposta do GitHub não é JSON válido.") from e


def list_tasks(opener=None):
    """Lista arquivos .md da inbox: [{name, download_url, html_url, size}]."""
    data = _get_json(API_URL, opener)
    if not isinstance(data, list):
        raise ConnectError("Conteúdo inválido: a inbox não veio como lista.")
    tasks = []
    for item in data:
        if not isinstance(item, dict):
            continue
        name = item.get("name", "")
        if item.get("type") == "file" and name.endswith(".md"):
            tasks.append({"name": name,
                          "download_url": item.get("download_url"),
                          "html_url": item.get("html_url"),
                          "size": item.get("size")})
    return sorted(tasks, key=lambda t: t["name"])


def _safe_name(name):
    base = os.path.basename(name or "")
    if not base.endswith(".md") or base != name or ".." in name:
        raise ConnectError(f"Nome de arquivo inválido: {name!r} "
                           "(use só o nome, terminando em .md).")
    return base


def read_task(name, opener=None):
    """Baixa e devolve o texto de uma tarefa. Nunca executa o conteúdo."""
    name = _safe_name(name)
    task = next((t for t in list_tasks(opener) if t["name"] == name), None)
    if task is None:
        raise ConnectError(f"Tarefa não encontrada na inbox: {name}")
    url = task.get("download_url") or ""
    host = urlparse(url).hostname
    if host not in ALLOWED_HOSTS:
        raise ConnectError("URL de download fora do GitHub; recusado.")
    req = urllib.request.Request(url, headers={"User-Agent": "UltronConnect/1.0"})
    try:
        with (opener or urllib.request.urlopen)(req, timeout=15) as resp:
            raw = resp.read()
    except urllib.error.HTTPError as e:
        if e.code in (403, 429):
            raise ConnectError("Limite de requisições do GitHub atingido.") from e
        raise ConnectError(f"GitHub respondeu HTTP {e.code}.") from e
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise ConnectError(f"Falha de rede ao baixar a tarefa: {e}") from e
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as e:
        raise ConnectError("Conteúdo inválido: a tarefa não é texto UTF-8.") from e
    _mark_seen(name)
    return text


def _load_index():
    try:
        with open(INDEX_FILE, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _mark_seen(name):
    index = _load_index()
    seen = index.setdefault("seen", [])
    if name not in seen:
        seen.append(name)
    try:
        with open(INDEX_FILE, "w", encoding="utf-8") as f:
            json.dump(index, f, ensure_ascii=False, indent=2)
    except OSError:
        pass  # índice é conveniência, não pode quebrar a leitura


def make_draft(name, force=False, opener=None):
    """Gera rascunho local de resposta. Não publica nada."""
    name = _safe_name(name)
    os.makedirs(DRAFTS_DIR, exist_ok=True)
    path = os.path.join(DRAFTS_DIR, name)
    if os.path.exists(path) and not force:
        raise ConnectError(
            f"Rascunho já existe: {path}\n"
            "Use --force para sobrescrever, ou apague o arquivo antes.")
    content = read_task(name, opener)
    draft = (f"# Resposta: {name}\n\n"
             f"<!-- Rascunho local gerado pelo ULTRON CONNECT V1. "
             f"Nada foi publicado. -->\n\n"
             f"## Tarefa recebida\n\n{content}\n\n"
             f"## Resposta\n\n(preencher)\n")
    with open(path, "w", encoding="utf-8") as f:
        f.write(draft)
    return path


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] not in ("list", "read", "draft"):
        print(__doc__)
        return 2
    try:
        if argv[0] == "list":
            tasks = list_tasks()
            if not tasks:
                print("Inbox vazia: nenhuma tarefa Markdown em bridge/inbox/.")
            seen = set(_load_index().get("seen", []))
            for t in tasks:
                mark = " (já consultada)" if t["name"] in seen else ""
                print(f"- {t['name']}{mark}\n  {t['html_url']}")
        elif argv[0] == "read":
            if len(argv) < 2:
                raise ConnectError("Uso: read <arquivo.md>")
            print(read_task(argv[1]))
        else:
            if len(argv) < 2:
                raise ConnectError("Uso: draft <arquivo.md> [--force]")
            path = make_draft(argv[1], force="--force" in argv)
            print(f"Rascunho local criado: {path}\nNada foi publicado.")
    except ConnectError as e:
        print(f"Erro: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
