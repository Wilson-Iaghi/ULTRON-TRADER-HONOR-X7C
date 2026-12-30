# TAREFA PARA MUSE — AUDITORIA E ADOÇÃO DO IAGHI-SKILLS

**Data:** 30/12/2026  
**Solicitante:** Wilson  
**Prioridade:** Alta  
**Repositório de skills:** https://github.com/Wilson-Iaghi/IAGHI-SKILLS  
**Branch do ULTRON autorizada:** `feature/android-modular-integration-lab`

## 1. Resultado da inspeção inicial

O repositório privado `Wilson-Iaghi/IAGHI-SKILLS` foi localizado e consultado. Está criado, privado, com branch padrão `main`. A raiz já contém documentação de governança e as pastas `skills/` e `docs/`.

Arquivos de governança encontrados:
- `README.md`
- `EQUIPE.md`
- `FERRAMENTAS.md`
- `SEGURANCA.md`
- `MODELO-RELATORIO.md`
- `docs/IMPLEMENTACAO-EQUIPE.md`
- `docs/PARECERES.md`
- `docs/PLANO-INTEGRACAO-GRADUAL.md`
- `docs/ROTEIRO-AUDITORIA-ULTRON.md`

As cinco skills oficiais anunciadas no README estão presentes:
- `skills/ultron-backtest/SKILL.md`
- `skills/ultron-quant-testing/SKILL.md`
- `skills/ultron-market-data/SKILL.md`
- `skills/ultron-android-services/SKILL.md`
- `skills/ultron-security-audit/SKILL.md`

Também há skills de apoio para trading, validação quantitativa, Android, dados, segurança, risco de carteira, testes, observabilidade, coordenação multi-IA, relatórios, revisão GitHub e inventário/doctor.

## 2. Avaliação inicial

**Pontos positivos**
1. Separação clara entre biblioteca de conhecimento (IAGHI-SKILLS) e código do ULTRON.
2. Cinco skills oficiais existem e têm critérios objetivos de aprovação.
3. Governança define Wilson como autoridade final para estratégia, risco, merge e APK.
4. Muse está definido no README como coordenador técnico e implementador.
5. Paper Trading, dados públicos, veto fail-closed, Monte Carlo desativado e proibição de segredos estão documentados.
6. Modelo de relatório exige evidência e distingue testes automatizados, desktop e físicos.
7. Roteiro de auditoria da Etapa 2 já está preparado.

## 3. Inconsistências e lacunas que precisam de atenção

### 3.1 Divergência de responsável
O `README.md` informa que Muse coordena tecnicamente. Porém, `EQUIPE.md` contém uma linha dizendo que **Claude coordena tecnicamente e implementa**, o que contradiz o README e o restante do fluxo. `docs/IMPLEMENTACAO-EQUIPE.md` menciona “Muse da outra conta”. Solicito identificar a redação correta e propor uma correção consistente. Não editar o repositório IAGHI-SKILLS sem autorização e revisão de Wilson.

### 3.2 Inventário e skills de apoio
Confirmar que cada entrada do índice do README possui `SKILL.md` correspondente, que o inventário reflete os arquivos reais e que não há links quebrados ou nomes divergentes.

### 3.3 Metadados e licenças
O repositório não apresentou arquivo de licença na raiz e a API não informou licença. Não assumir licença aberta. Verificar se o conteúdo próprio deve permanecer com direitos reservados e documentar as licenças de terceiros separadamente. Conferir `FERRAMENTAS.md` contra as versões/licenças efetivamente usadas e evitar copiar código de bibliotecas GPL/AGPL/Commons Clause.

### 3.4 Governança de alterações
Confirmar que alterações de skills ocorram em branch e PR, com revisão, e que a biblioteca seja consumida como referência/documentação, sem execução automática de código externo.

### 3.5 Auditoria ULTRON ainda pendente
O próprio `docs/ROTEIRO-AUDITORIA-ULTRON.md` afirma que a Etapa 2 ainda não foi executada. Portanto, não declarar o ULTRON auditado ou validado. Preparar execução da auditoria completa seguindo o roteiro.

## 4. Instruções ao Muse

1. Tratar IAGHI-SKILLS como biblioteca oficial de conhecimento técnico.
2. Antes de qualquer tarefa, ler `README.md`, `EQUIPE.md`, `SEGURANCA.md` e a skill oficial correspondente.
3. Para backtest, ler `ultron-backtest` e `ultron-quant-testing`.
4. Para Binance/scanner, ler `ultron-market-data`.
5. Para Kivy/Android/persistência, ler `ultron-android-services`.
6. Para revisão de código/dependências, ler `ultron-security-audit`.
7. Citar no relatório as skills utilizadas e a revisão/commit do IAGHI-SKILLS consultado.
8. Apresentar plano da Etapa 2: auditoria completa do ULTRON, achados por severidade, evidências e correções propostas.
9. Distribuir trabalho entre agentes sem delegar autoridade para alterar risco, estratégia ou ignorar veto.
10. Entregar relatório na Bridge Outbox, usando o padrão `MODELO-RELATORIO.md`.

## 5. Limites obrigatórios

- O IAGHI-SKILLS deve ser tratado como somente leitura nesta tarefa; não fazer commits, PRs ou mudanças nele sem autorização específica.
- Código ULTRON somente em `feature/android-modular-integration-lab`.
- Não alterar `master`, não fazer merge e não instalar APK sem autorização.
- PAPER TRADING ONLY; apenas dados públicos da Binance.
- Nenhuma chave de negociação no APK, GitHub, logs ou chat.
- Nenhuma ordem real.
- Sentinel e Risk Manager soberanos e fail-closed.
- Não alterar parâmetros de risco nem estratégia sem aprovação de Wilson.
- Monte Carlo preservado, mas desativado.

## 6. Entrega esperada

Publicar em `bridge/outbox/2026-12-30-auditoria-iaghi-skills-e-plano-etapa2.md`:

- confirmação de leitura das cinco skills oficiais;
- inventário de skills conferido;
- inconsistências e correções propostas;
- distribuição de responsabilidades;
- plano de auditoria Etapa 2 do ULTRON;
- dependências e critérios de aceite;
- branch e commit do ULTRON, se houver implementação autorizada;
- testes e evidências reais, com PASS/FAIL/BLOCKED;
- confirmação explícita de que nenhum parâmetro de risco foi alterado.

**Importante:** esta tarefa é inicialmente de leitura, auditoria e planejamento. Não considerar a Etapa 2 concluída até executar os testes e registrar evidências.
