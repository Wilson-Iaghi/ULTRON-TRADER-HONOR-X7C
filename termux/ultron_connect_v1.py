#!/usr/bin/env python3
"""ULTRON CONNECT V1 — cliente Termux de LEITURA da inbox no GitHub.

Somente leitura: lista e exibe tarefas Markdown de bridge/inbox/ e gera
rascunhos locais de resposta. Não executa conteúdo recebido, não escreve
no GitHub, não usa token (repositório público) e não toca no robô trader.

Uso:
  python ultron_connect_v1.py list
  python ultron_connect_v1.py read <arquivo.md>
  python ultron_connect_v1.py draft <arquivo.md> [--force] [--para muse|chatgpt]
  python ultron_connect_v1.py sync
  python ultron_connect_v1.py status <arquivo.md> <nova|lida|em_analise|respondida|arquivada>
  python ultron_connect_v1.py history
  python ultron_connect_v1.py watch [--intervalo SEGUNDOS] [--vezes N]
"""
import hashlib
import json
import os
import time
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


def _validate_download_url(url):
    """Só HTTPS, host GitHub exato, sem userinfo e sem porta estranha."""
    try:
        parts = urlparse(url)
        port = parts.port
    except ValueError:
        raise ConnectError("URL de download malformada; recusado.")
    if (parts.scheme != "https" or parts.hostname not in ALLOWED_HOSTS
            or parts.username or parts.password
            or port not in (None, 443)):
        raise ConnectError("URL de download fora do GitHub; recusado.")


def read_task(name, opener=None):
    """Baixa e devolve o texto de uma tarefa. Nunca executa o conteúdo."""
    name = _safe_name(name)
    task = next((t for t in list_tasks(opener) if t["name"] == name), None)
    if task is None:
        raise ConnectError(f"Tarefa não encontrada na inbox: {name}")
    url = task.get("download_url") or ""
    _validate_download_url(url)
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
    register_message(name)
    msg = _load_index().get("messages", {}).get(name, {})
    if msg.get("state") == "nova":
        set_state(name, "lida")
    return text


def _load_index():
    try:
        with open(INDEX_FILE, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


STATES = ("nova", "lida", "em_analise", "respondida", "arquivada")


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def _message_id(name):
    return hashlib.sha256(name.encode("utf-8")).hexdigest()[:12]


def _save_index(index):
    try:
        with open(INDEX_FILE, "w", encoding="utf-8") as f:
            json.dump(index, f, ensure_ascii=False, indent=2)
    except OSError as e:
        raise ConnectError(f"Falha ao salvar o índice local: {e}")


def register_message(name, origin="chatgpt", destination="muse"):
    """Registra a mensagem no histórico local, sem duplicar."""
    index = _load_index()
    messages = index.setdefault("messages", {})
    if name not in messages:
        messages[name] = {
            "id": _message_id(name), "name": name, "origin": origin,
            "destination": destination, "received_at": _now(),
            "state": "nova",
            "events": [{"at": _now(), "event": "recebida"}]}
        _save_index(index)
    return messages[name]


def set_state(name, state):
    name = _safe_name(name)
    if state not in STATES:
        raise ConnectError(f"Estado inválido: {state}. Use: {', '.join(STATES)}")
    index = _load_index()
    messages = index.setdefault("messages", {})
    if name not in messages:
        register_message(name)
        index = _load_index(); messages = index["messages"]
    messages[name]["state"] = state
    messages[name].setdefault("events", []).append(
        {"at": _now(), "event": f"estado:{state}"})
    _save_index(index)
    return messages[name]


def sync(opener=None):
    """Verifica a inbox e registra mensagens novas. Devolve as novas."""
    tasks = list_tasks(opener)
    known = set(_load_index().get("messages", {}))
    new = [t for t in tasks if t["name"] not in known]
    for t in tasks:
        register_message(t["name"])
    return new


def notify(title, text):
    """Aviso local via Termux:API, se disponível; senão só terminal."""
    import shutil, subprocess
    if shutil.which("termux-notification"):
        try:
            subprocess.run(["termux-notification", "--title", title,
                            "--content", text], timeout=10, check=False)
            return True
        except Exception:
            pass
    print(f"\a{title}: {text}")
    return False


def watch(interval=900, times=None, opener=None, sleep=time.sleep,
          notifier=notify):
    """Verifica a inbox em ciclos e avisa tarefas novas. Não executa nada.

    Intervalo mínimo de 300s para respeitar o limite da API pública.
    times=None roda até Ctrl+C; times=N roda N ciclos (testes).
    """
    interval = max(300, int(interval))
    cycles = 0
    found = []
    while times is None or cycles < times:
        cycles += 1
        try:
            new = sync(opener)
        except ConnectError as e:
            print(f"[{_now()}] aviso: {e}")
            new = []
        for t in new:
            found.append(t["name"])
            notifier("ULTRON CONNECT: tarefa nova",
                     f"{t['name']} — aguardando sua decisão, nada foi executado.")
        if times is None or cycles < times:
            sleep(interval)
    return found


def history():
    messages = _load_index().get("messages", {})
    return [messages[k] for k in sorted(messages)]


def _mark_seen(name):
    index = _load_index()
    seen = index.setdefault("seen", [])
    if name not in seen:
        seen.append(name)
    try:
        with open(INDEX_FILE, "w", encoding="utf-8") as f:
            json.dump(index, f, ensure_ascii=False, indent=2)
    except OSError as e:
        raise ConnectError(f"Falha ao salvar o índice local: {e}")  # índice é conveniência, não pode quebrar a leitura


def make_draft(name, force=False, opener=None, destination="muse"):
    """Gera rascunho local de resposta. Não publica nada."""
    name = _safe_name(name)
    os.makedirs(DRAFTS_DIR, exist_ok=True)
    path = os.path.join(DRAFTS_DIR, name)
    if os.path.exists(path) and not force:
        raise ConnectError(
            f"Rascunho já existe: {path}\n"
            "Use --force para sobrescrever, ou apague o arquivo antes.")
    if destination not in ("muse", "chatgpt"):
        raise ConnectError("Destino inválido: use muse ou chatgpt.")
    content = read_task(name, opener)
    msg = register_message(name)
    draft = (f"# Resposta: {name}\n\n"
             f"<!-- Rascunho local ULTRON CONNECT. Nada foi publicado. -->\n"
             f"- id: {msg['id']}\n- origem: {msg['origin']}\n"
             f"- destino: {destination}\n- recebida_em: {msg['received_at']}\n"
             f"- estado: {msg['state']}\n- rascunho_em: {_now()}\n"
             f"- testes: (registrar comando e resultado)\n\n"
             f"## Tarefa recebida\n\n{content}\n\n"
             f"## Resposta\n\n(preencher)\n")
    with open(path, "w", encoding="utf-8") as f:
        f.write(draft)
    index = _load_index()
    m = index.get("messages", {}).get(name)
    if m is not None:
        m.setdefault("events", []).append(
            {"at": _now(), "event": f"rascunho:{destination}"})
        _save_index(index)
    return path


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] not in ("list", "read", "draft", "sync", "status", "history", "watch"):
        print(__doc__)
        return 2
    try:
        if argv[0] == "list":
            tasks = list_tasks()
            if not tasks:
                print("Inbox vazia: nenhuma tarefa Markdown em bridge/inbox/.")
            messages = _load_index().get("messages", {})
            for t in tasks:
                state = messages.get(t["name"], {}).get("state", "nova")
                print(f"- [{state}] {t['name']}\n  {t['html_url']}")
        elif argv[0] == "read":
            if len(argv) < 2:
                raise ConnectError("Uso: read <arquivo.md>")
            print(read_task(argv[1]))
        elif argv[0] == "sync":
            new = sync()
            if not new:
                print("Sincronizado: nenhuma mensagem nova.")
            for t in new:
                print(f"Nova: {t['name']}")
        elif argv[0] == "status":
            if len(argv) < 3:
                raise ConnectError("Uso: status <arquivo.md> <estado>")
            msg = set_state(argv[1], argv[2])
            print(f"{msg['name']}: {msg['state']}")
        elif argv[0] == "watch":
            interval, times = 900, None
            if "--intervalo" in argv:
                interval = int(argv[argv.index("--intervalo") + 1])
            if "--vezes" in argv:
                times = int(argv[argv.index("--vezes") + 1])
            print("Vigiando a inbox. Ctrl+C para parar. Nada será executado.")
            try:
                watch(interval=interval, times=times)
            except KeyboardInterrupt:
                print("Watch encerrado.")
        elif argv[0] == "history":
            msgs = history()
            if not msgs:
                print("Histórico local vazio. Rode sync primeiro.")
            for m in msgs:
                print(f"- [{m['state']}] {m['name']} id={m['id']} "
                      f"{m['origin']}->{m['destination']} {m['received_at']}")
        else:
            if len(argv) < 2:
                raise ConnectError("Uso: draft <arquivo.md> [--force] [--para muse|chatgpt]")
            dest = "muse"
            if "--para" in argv:
                i = argv.index("--para")
                if i + 1 >= len(argv):
                    raise ConnectError("Uso: --para muse|chatgpt")
                dest = argv[i + 1]
            path = make_draft(argv[1], force="--force" in argv, destination=dest)
            print(f"Rascunho local criado: {path}\nNada foi publicado.")
    except ConnectError as e:
        print(f"Erro: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
