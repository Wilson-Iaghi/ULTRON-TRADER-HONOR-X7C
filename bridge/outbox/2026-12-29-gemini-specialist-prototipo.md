# Relatório: protótipo Gemini Specialist (laboratório)

Data: 2026-12-29. Seguindo ULTRON_PROTOCOL.md. Paper trading apenas.

Estado do Risk Manager confirmado localmente antes de iniciar:
módulo isolado presente, testes OK; sem integração nem modificação
nesta tarefa. Revisão final do ChatGPT não presumida.

## Protótipo (termux/gemini_specialist.py, somente local)

Schema estrito: decision CONFIRMAR/REJEITAR/AGUARDAR, confidence
0..1, rationale <=500, listas <=5 itens <=200, data_quality
OK/INSUFFICIENT/INVALID, nenhum campo extra (modelo não escolhe
quantity/stop/risco). CONFIRMAR com data_quality != OK é
contraditório e inválido. Falha/timeout/inválido = AGUARDAR.
model_id/timestamp/latency_ms preenchidos pelo wrapper.
final_decision: veto ou falha de Sentinel/Risk = BLOQUEADO_VETO
(fail-closed), mesmo com CONFIRMAR do Gemini.

## Testes mockados: 4 OK; suíte completa 52 OK

Três estados válidos; timeout/None/texto/vazio viram AGUARDAR;
campo extra, confidence fora de [0,1], lista excessiva e
contradição rejeitados; CONFIRMAR com veto Sentinel ou Risk
bloqueado; falha de controle bloqueado. Sem rede nos testes.

## Chamadas reais ao Gemini (separadas dos mocks)

1. Snapshot PEPE 15m: decision REJEITAR, confidence 0,95, rationale
   expectancy negativa + custo elevado. Captura truncada no helper;
   validação de schema inconclusiva nessa chamada.
2. Repetição curta: REJEITAR, mas confidence=95 (fora de [0,1]).
   Schema rejeitou corretamente => AGUARDAR/abstenção. Evidência de
   que a validação estrita é necessária: o modelo erra formato.
Modelo: gemini-3.5-flash-lite, chamadas reais, sem credenciais.

## Experimento A/B: NÃO EXECUTADO / inconclusivo

Sem dataset histórico separado com snapshots para comparar baseline
vs filtro Gemini sem leakage e sem custo de quota repetitivo.
Não afirmar melhora. Próxima etapa sugerida: coletar snapshots do
diário paper-forward e avaliar offline com abstenção contada.

## Handoff (seção 7)

1. Tarefa: protótipo Gemini Specialist consultivo.
2. Status: parcial (protótipo+testes+chamadas reais; A/B inconclusivo).
3. Arquivos: termux/gemini_specialist.py, test_gemini_specialist.py
   (locais), este relatório.
4. Branch/commit: relatório em master; código sem commit.
5. Comandos: unittest test_gemini_specialist; discover suíte;
   chamadas reais via conector Gemini com cofre.
6. Matriz: estados PASS; falhas->AGUARDAR PASS; schema PASS;
   veto final PASS; A/B NÃO EXECUTADO; celular NÃO EXECUTADO.
7. Findings: modelo devolve confidence fora da escala; schema
   estrito converte em abstenção. Opinião não é previsão garantida.
8. Auditoria Gemini: especialista e auditor separados; nesta etapa
   o parecer é do Specialist; auditoria do desenho pendente de
   revisão do ChatGPT.
9. Não alterado: motor ativo, Risk Manager, Bridge, CONNECT,
   SQLite, backups, APK, produção.
10. Próximo passo: revisão ChatGPT; coletar snapshots paper-forward
    para A/B offline antes de qualquer integração.
11. Seção 3 atualizada: Specialist prototipado e testado fora do
    celular (52 testes suíte OK), chamadas reais REJEITAR com
    abstenção por schema em uma delas; integração pendente.
