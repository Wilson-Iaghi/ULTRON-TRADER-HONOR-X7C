# ULTRON CONNECT — ponte via GitHub

Canal de comunicação entre ChatGPT, Muse, o usuário e o Termux no
HONOR X7c. O GitHub é a caixa de correio: ninguém acessa o `127.0.0.1`
do celular de fora, e nenhum endpoint executa comando arbitrário.

## Papéis

- **ChatGPT**: propõe arquitetura, código e tarefas. Escreve em
  `bridge/inbox/` (direto no repo, se tiver acesso, ou via usuário).
- **Muse**: lê a inbox, implementa, testa na própria máquina, sobe o
  código com aprovação do usuário e responde em `bridge/outbox/`.
- **Usuário (Wilson/Neemiuza)**: aprova envios, cola um comando no
  Termux quando há atualização e manda print do resultado.
- **Termux**: baixa os arquivos publicados com `curl`, roda os testes
  e só sobe o robô se os testes passarem.

## Protocolo

1. Tarefa nova = arquivo `bridge/inbox/AAAA-MM-DD-titulo.md` com:
   objetivo, contexto, critérios de aceite e o que NÃO fazer.
2. Muse responde em `bridge/outbox/` com o mesmo nome: o que foi
   feito, commit, testes e o comando do celular, se houver.
3. `bridge/STATUS.md` guarda o estado atual do projeto em poucas
   linhas, atualizado a cada entrega.
4. Tarefa concluída sai da inbox (apagada no commit da entrega).

## Regras duras

- ULTRON é só simulação/paper trading: sem chave de API, sem ordens
  reais, sem dinheiro real, sem promessa de lucro.
- Nada de segredo, token ou dado pessoal no repositório.
- Número ruim se fala que é ruim: resultado de backtest entra no
  outbox do jeito que saiu.
- Código só vai para o celular depois de testado fora dele.
