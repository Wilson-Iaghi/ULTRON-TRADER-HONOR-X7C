import io
import json
import os
import tempfile
import unittest
import urllib.error

import ultron_connect_v1 as conn

TASKS = [
    {"name": "2026-12-29-tarefa.md", "type": "file", "size": 10,
     "download_url": "https://raw.githubusercontent.com/x/y/master/bridge/inbox/2026-12-29-tarefa.md",
     "html_url": "https://github.com/x/y/blob/master/bridge/inbox/2026-12-29-tarefa.md"},
    {"name": "notas.txt", "type": "file", "size": 3,
     "download_url": "https://raw.githubusercontent.com/x/y/notas.txt",
     "html_url": "https://github.com/x/y/notas.txt"},
]


def fake_opener(payload, raw=b"# Tarefa\n\nconteudo\n"):
    def opener(req, timeout=None):
        url = req.full_url
        body = raw if "raw.githubusercontent" in url else json.dumps(payload).encode()
        return io.BytesIO(body)
    return opener


class TestConnect(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self._index, self._drafts = conn.INDEX_FILE, conn.DRAFTS_DIR
        conn.INDEX_FILE = os.path.join(self.tmp.name, "index.json")
        conn.DRAFTS_DIR = os.path.join(self.tmp.name, "outbox_drafts")

    def tearDown(self):
        conn.INDEX_FILE, conn.DRAFTS_DIR = self._index, self._drafts
        self.tmp.cleanup()

    def test_listagem_so_markdown(self):
        tasks = conn.list_tasks(fake_opener(TASKS))
        self.assertEqual([t["name"] for t in tasks], ["2026-12-29-tarefa.md"])

    def test_inbox_vazia(self):
        self.assertEqual(conn.list_tasks(fake_opener([])), [])

    def test_leitura_e_indice(self):
        text = conn.read_task("2026-12-29-tarefa.md", fake_opener(TASKS))
        self.assertIn("conteudo", text)
        self.assertIn("2026-12-29-tarefa.md", conn._load_index()["seen"])

    def test_falha_de_rede(self):
        def boom(req, timeout=None):
            raise urllib.error.URLError("sem rede")
        with self.assertRaises(conn.ConnectError):
            conn.list_tasks(boom)

    def test_limite_requisicoes(self):
        def limited(req, timeout=None):
            raise urllib.error.HTTPError(req.full_url, 403, "rate", None, None)
        with self.assertRaisesRegex(conn.ConnectError, "Limite"):
            conn.list_tasks(limited)

    def test_rascunho_local_sem_sobrescrever(self):
        path = conn.make_draft("2026-12-29-tarefa.md", opener=fake_opener(TASKS))
        self.assertTrue(os.path.exists(path))
        with self.assertRaises(conn.ConnectError):
            conn.make_draft("2026-12-29-tarefa.md", opener=fake_opener(TASKS))
        conn.make_draft("2026-12-29-tarefa.md", force=True, opener=fake_opener(TASKS))

    def test_host_nao_autorizado_recusado(self):
        evil = [dict(TASKS[0],
                     download_url="https://exemplo-malicioso.com/tarefa.md")]
        with self.assertRaisesRegex(conn.ConnectError, "fora do GitHub"):
            conn.read_task("2026-12-29-tarefa.md", fake_opener(evil))

    def test_nome_invalido_e_conteudo_invalido(self):
        with self.assertRaises(conn.ConnectError):
            conn.read_task("../segredo.md", fake_opener(TASKS))
        with self.assertRaises(conn.ConnectError):
            conn.read_task("2026-12-29-tarefa.md",
                           fake_opener(TASKS, raw=b"\xff\xfe\x00"))


if __name__ == "__main__":
    unittest.main()


class TestV15(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self._index, self._drafts = conn.INDEX_FILE, conn.DRAFTS_DIR
        conn.INDEX_FILE = os.path.join(self.tmp.name, "index.json")
        conn.DRAFTS_DIR = os.path.join(self.tmp.name, "outbox_drafts")

    def tearDown(self):
        conn.INDEX_FILE, conn.DRAFTS_DIR = self._index, self._drafts
        self.tmp.cleanup()

    def test_sync_dedup_e_estados(self):
        new = conn.sync(fake_opener(TASKS))
        self.assertEqual(len(new), 1)
        self.assertEqual(conn.sync(fake_opener(TASKS)), [])  # sem duplicar
        msg = conn.history()[0]
        self.assertEqual(msg["state"], "nova")
        self.assertTrue(msg["id"])
        self.assertEqual(msg["origin"], "chatgpt")
        conn.read_task("2026-12-29-tarefa.md", fake_opener(TASKS))
        self.assertEqual(conn.history()[0]["state"], "lida")
        conn.set_state("2026-12-29-tarefa.md", "em_analise")
        self.assertEqual(conn.history()[0]["state"], "em_analise")
        with self.assertRaises(conn.ConnectError):
            conn.set_state("2026-12-29-tarefa.md", "voando")

    def test_rascunho_com_metadados_e_destino(self):
        path = conn.make_draft("2026-12-29-tarefa.md",
                               opener=fake_opener(TASKS), destination="chatgpt")
        text = open(path, encoding="utf-8").read()
        self.assertIn("destino: chatgpt", text)
        self.assertIn("id:", text)
        with self.assertRaises(conn.ConnectError):
            conn.make_draft("2026-12-29-tarefa.md", force=True,
                            opener=fake_opener(TASKS), destination="ninguem")


class TestV2Watch(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self._index = conn.INDEX_FILE
        conn.INDEX_FILE = os.path.join(self.tmp.name, "index.json")

    def tearDown(self):
        conn.INDEX_FILE = self._index
        self.tmp.cleanup()

    def test_watch_avisa_uma_vez_sem_executar(self):
        avisos = []
        found = conn.watch(interval=1, times=2, opener=fake_opener(TASKS),
                           sleep=lambda s: None,
                           notifier=lambda t, x: avisos.append((t, x)))
        self.assertEqual(found, ["2026-12-29-tarefa.md"])
        self.assertEqual(len(avisos), 1)
        self.assertIn("nada foi executado", avisos[0][1])

    def test_watch_erro_de_rede_nao_quebra(self):
        def boom(url, timeout=0):
            raise conn.urllib.error.URLError("sem rede")
        found = conn.watch(times=1, opener=boom, sleep=lambda s: None,
                           notifier=lambda t, x: None)
        self.assertEqual(found, [])


class TestAuditoria(unittest.TestCase):
    def test_url_validacao_estrita(self):
        conn._validate_download_url(
            "https://raw.githubusercontent.com/Wilson-Iaghi/x/master/a.md")
        for bad in ("http://raw.githubusercontent.com/a.md",
                    "https://raw.githubusercontent.com.evil.com/a.md",
                    "https://user:pass@raw.githubusercontent.com/a.md",
                    "https://raw.githubusercontent.com:8443/a.md",
                    "nao-e-url", ""):
            with self.assertRaises(conn.ConnectError):
                conn._validate_download_url(bad)

    def test_falha_de_escrita_avisa(self):
        old = conn.INDEX_FILE
        conn.INDEX_FILE = "/proc/nao-pode-escrever/index.json"
        try:
            with self.assertRaises(conn.ConnectError):
                conn._save_index({})
        finally:
            conn.INDEX_FILE = old
