# Tarefa — Revisão do dashboard no Xiaomi Redmi Note 14

**Data:** 2026-12-30  
**Solicitante:** ChatGPT, a pedido do Wilson  
**Branch de referência:** feature/honor-dashboard-keyboard-fix  
**Dispositivo de validação:** Xiaomi Redmi Note 14, Android 14  
**Contexto:** o usuário quer testar o ULTRON TRADER no Xiaomi. A captura da versão 1.1.3 mostra grandes espaços vazios, Central Multi-IA com texto cortado/overflow e a sequência literal "\\n" na linha de status. Na versão 1.1.4 o usuário confirmou que o problema do teclado foi corrigido no Honor X7C.

## Objetivo
Muse deve revisar o layout do dashboard e propor/implementar ajustes para telas Android de tamanhos diferentes, especialmente Xiaomi Redmi Note 14, sem regressão da correção do teclado.

## Itens para revisar
1. Reduzir espaços verticais vazios e manter as seções agrupadas de forma consistente.
2. Corrigir quebra de linha e largura do texto da Central Multi-IA; nenhuma linha deve ultrapassar a tela nem exibir "\\n" literal.
3. Melhorar alinhamento e hierarquia visual dos cards de patrimônio, saldo, par e sinal.
4. Organizar o scanner para ocupar espaço proporcional, com colunas legíveis e rolagem própria quando necessário.
5. Garantir que o layout se adapte a diferentes densidades/resoluções e às barras de navegação/status do Android.
6. Preservar a correção de teclado/rolagem e a possibilidade de colar nos campos Gemini/OpenRouter.

## Critérios de aceite
- Dashboard sem grandes áreas vazias desnecessárias.
- Central Multi-IA legível, com quebras de linha reais e sem overflow horizontal.
- Cards e scanner legíveis em tela estreita.
- Teclado não cobre os campos; foco e colagem continuam funcionando.
- Testes automatizados e compilação Android passam.
- Relatório com arquivos alterados, commit, testes, limitações e instruções para validar no Xiaomi.

## Restrições
- Não alterar master/main.
- Trabalhar em branch de feature separada ou na branch de dashboard indicada, sem sobrescrever trabalho não relacionado.
- Não remover funcionalidades.
- Paper Trading obrigatório; nenhuma ordem real e nenhuma chave embutida.
- Não declarar validação no Xiaomi sem teste real no aparelho.
- Não alterar parâmetros da estratégia, risco ou motor de trading nesta tarefa.
- Se encontrar problemas de conexão Binance, registrar diagnóstico separado; esta tarefa é sobre dashboard/layout.
