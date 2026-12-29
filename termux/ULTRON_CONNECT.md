# ULTRON CONNECT V1 — cliente Termux (somente leitura)

Lê as tarefas de `bridge/inbox/` no GitHub e gera rascunhos locais de
resposta. Não executa conteúdo recebido, não publica nada, não usa token.

## Instalar no HONOR X7c (Termux)

```bash
mkdir -p ~/ultron && cd ~/ultron && curl -fsSL -o ultron_connect_v1.py https://raw.githubusercontent.com/Wilson-Iaghi/ULTRON-TRADER-HONOR-X7C/master/termux/ultron_connect_v1.py && curl -fsSL -o test_ultron_connect_v1.py https://raw.githubusercontent.com/Wilson-Iaghi/ULTRON-TRADER-HONOR-X7C/master/termux/test_ultron_connect_v1.py && python -m unittest test_ultron_connect_v1 -v
```

## Usar

```bash
python ultron_connect_v1.py list
python ultron_connect_v1.py read 2026-12-29-cliente-termux-v1.md
python ultron_connect_v1.py draft 2026-12-29-cliente-termux-v1.md
```

Rascunhos ficam em `outbox_drafts/` no celular. Nada é enviado ao
GitHub automaticamente; publicar continua sendo decisão do usuário.

## V1.5 — status, histórico e sincronização

```bash
python ultron_connect_v1.py sync
python ultron_connect_v1.py history
python ultron_connect_v1.py status ARQUIVO.md em_analise
python ultron_connect_v1.py draft ARQUIVO.md --para chatgpt
```

Estados locais: `nova`, `lida`, `em_analise`, `respondida`, `arquivada`.
O histórico fica em `.ultron_connect_index.json` no celular, com id,
origem, destino, data de recebimento e eventos, sem duplicar mensagens.
Rascunhos levam metadados e continuam locais: publicar é manual e
autorizado pelo usuário.

## V2 — aviso de tarefa nova

```bash
python ultron_connect_v1.py watch
python ultron_connect_v1.py watch --intervalo 1800
```

Verifica a inbox a cada 15 minutos por padrão (mínimo 5 minutos, para
respeitar o limite da API pública) e avisa no celular quando aparece
tarefa nova, via Termux:API se instalado, senão no terminal. Não
executa nada: a tarefa fica registrada como `[nova]` esperando a
decisão do usuário. Ctrl+C encerra.

## Validação no HONOR X7c (V1.5/V2)

Numa sessão livre do Termux (sem parar o robô), um comando por vez:

```bash
cd ~/ultron && curl -fsSL -o ultron_connect_v1.py https://raw.githubusercontent.com/Wilson-Iaghi/ULTRON-TRADER-HONOR-X7C/master/termux/ultron_connect_v1.py && curl -fsSL -o test_ultron_connect_v1.py https://raw.githubusercontent.com/Wilson-Iaghi/ULTRON-TRADER-HONOR-X7C/master/termux/test_ultron_connect_v1.py && python -m unittest test_ultron_connect_v1 -v 2>&1 | tee validacao-connect.txt && python ultron_connect_v1.py sync && python ultron_connect_v1.py history
```

Sucesso: todos os testes OK, sync sem duplicar, history com estados.
Para o aviso: `python ultron_connect_v1.py watch --vezes 1` roda um
ciclo. Notificação no celular exige o app Termux:API instalado e o
pacote `termux-api`; sem isso o aviso aparece só no terminal — não é
garantido. Ctrl+C encerra o watch.
