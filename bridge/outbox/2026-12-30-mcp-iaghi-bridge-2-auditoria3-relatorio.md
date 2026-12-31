# MCP IAGHI BRIDGE 2.0 — Terceira auditoria, rate limit atômico

Novo SHA: f07971aa62f68fe3b3e86048a07277bd577ef496
Branch: feature/mcp-iaghi-bridge-2. PR #2 rascunho. Sem main/master, sem merge, sem tokens nesta etapa, paper trading preservado.

Verificação e atualização de self.rate dentro da mesma seção protegida por store.lock, junto do anti-replay. Teste concorrente: 90 requisições simultâneas, 60 aceitas, 30 excedentes rejeitadas, nenhuma excedente aceita. Total: 40 testes automatizados aprovados.

Encaminhado para validação física no Honor X7C e Xiaomi Redmi Note 14 conforme docs/INSTALACAO-TERMUX.md.
