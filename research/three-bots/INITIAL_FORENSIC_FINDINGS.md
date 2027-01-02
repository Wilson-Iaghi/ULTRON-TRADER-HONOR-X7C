# ULTRON — Achados preliminares da inspeção dos arquivos e relatório Muse

Data: 2027-01-02
Escopo: inspeção estática; nenhum binário/instalador/robô foi executado.
Branch de pesquisa: `research/three-bots-prototypes`

## 1. Robô Trader MHI v1.0 — resultado da inspeção do RAR

O arquivo RAR5 foi aberto por biblioteca de leitura de arquivos e seu índice foi examinado. Foram identificadas 7.709 entradas, predominantemente a distribuição do projeto `iqoptionapi-master`.

Achados:
- `README.md` descreve a biblioteca como projeto comunitário, não oficial, para comunicação com a IQ Option.
- `setup.py` identifica pacote `iqoptionapi`, versão `6.8.9.1`, com dependências requests e websocket-client.
- O README documenta `IQ_Option`, login, consulta de candles e uso de WebSocket.
- Os testes encontrados incluem chamadas de login, candles, compra e venda de opções e troca para saldo PRACTICE. Não foram executados.
- `ACTIVE_CODE.txt` é uma lista de símbolos/IDs de ativos, não um código de estratégia MHI.
- A listagem examinada não revelou um script próprio de estratégia MHI claramente separado da biblioteca. Os arquivos Python encontrados são majoritariamente código da biblioteca, documentação e testes.

**Conclusão:** o arquivo fornecido parece conter principalmente uma biblioteca de integração IQ Option, e não evidência suficiente do robô MHI ou da estratégia MHI. Não é possível inferir regras de entrada/saída, martingale, temporização ou rentabilidade a partir desse pacote. Solicitar ao fornecedor o arquivo principal do robô e documentação legítima, se existir.

Risco: a biblioteca possui interface capaz de autenticar e chamar métodos de negociação. Não importar no ULTRON. Qualquer estudo futuro deve restringir-se a parsing offline e dados públicos/simulados, sem credenciais e sem chamadas de buy/sell.

## 2. X-Bot 4.3.5 — resultado da inspeção do RAR

O índice contém 18 entradas:
- instalador Windows `X-Bot-Installer.exe`;
- indicadores MetaTrader compilados `.ex4`: Baú LTA e LTB, Baú X-Bot Deriv, DonForex PerfectZones_fix, X-Combiner AntiLoss 1.5 e 1.6;
- biblioteca `Dinamic.ex4`;
- script `X-Bot OTC Global Script.ex4`;
- `Para Desenvolvedores.zip`;
- arquivo `MQL4/Files/dfx_perfectzones.key`.

Não executar instalador nem binários. Não abrir, copiar, publicar ou versionar o arquivo `.key`; tratar como potencial material de licença/segredo.

Não foi localizado fonte `.mq4` na listagem. Os nomes dos indicadores sugerem temas, mas não provam algoritmos nem resultados. Sem fonte legítima, a lógica interna não pode ser confirmada. Não tentar contornar proteção/licenciamento ou reconstruir código proprietário.

## 3. Relatório do Muse — X-Bot / ULTRON LAB 1.5.0

Foi localizado `bridge/outbox/2027-01-02-ultron-lab-150-conceitos-xbot-limpos-relatorio.md` na branch de laboratório.

O relatório informa que Muse já reimplementou conceitos organizacionais de forma independente:
- aba Sessão A/B;
- SignalEnvelope e registro idempotente;
- filtros consultivos de horário/evento com veto fail-closed;
- alertas pendentes de nível/horário;
- 185 testes automatizados PASS.

O relatório também informa APK 1.5.0 BLOCKED para compilação e validação física pendente. Portanto, classificar como **implementado em código/testes automatizados, ainda não validado fisicamente**, não como concluído em produção.

## 4. Crypto Sniper Bot

A análise anterior disponível é documental e baseada em declarações do site do fornecedor. Não foram fornecidos binários, código-fonte, documentação de API ou evidência independente suficiente para auditoria técnica. Recursos anunciados (launch radar, token security, wallet tracking, arbitrage) continuam sendo hipóteses de investigação, não capacidades verificadas.

## 5. Recomendações para os protótipos isolados

1. Não duplicar os conceitos do X-Bot que o Muse já implementou no LAB 1.5.0; primeiro auditar e validar essa implementação.
2. Para MHI, não criar um “clone MHI” sem encontrar a estratégia original. Estudar somente componentes genéricos de sincronização de candles, dados e replay determinístico.
3. Para Crypto Sniper, desenhar protótipos somente de leitura para radar de pools, segurança heurística, carteiras públicas e arbitragem simulada, após validar fontes e licenças.
4. Cada protótipo deve operar offline com fixtures, produzir somente sinais consultivos e manter `execution_authority=False`.
5. Não incorporar a biblioteca IQ Option nem qualquer código de execução de corretora.

## 6. Restrições preservadas

Paper Trading apenas; sem ordens reais; sem credenciais/chaves de negociação; Sentinel e Risk Manager soberanos; limites de risco inalterados (incluindo a trava diária temporária A/B de 100%); Monte Carlo desativado e preservado; sem novas carteiras/estratégias/sizing; sem tocar em master; protótipos isolados.

## 7. Próxima evidência necessária

- MHI: arquivo fonte específico do robô/estratégia e documentação de seu funcionamento.
- X-Bot: fonte MQL4 legitimamente disponibilizada pelo fornecedor, caso exista; não basta o pacote compilado.
- Crypto Sniper: documentação técnica verificável, termos/licenças, APIs e evidência independente das alegações.

**Status geral:** inspeção preliminar concluída para os índices e documentação legível dos arquivos recebidos. Engenharia reversa da estratégia MHI e dos indicadores X-Bot não comprovada. Nenhum protótipo executável foi integrado ao ULTRON.
