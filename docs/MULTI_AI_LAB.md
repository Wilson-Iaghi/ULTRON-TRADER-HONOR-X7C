# Integração multi-IA — laboratório

## Estado técnico
- Gemini e OpenRouter têm adaptadores HTTP reais e são consultados em paralelo.
- A resposta passa por contrato JSON estrito; erro, timeout ou conteúdo inválido gera AGUARDAR.
- O painel mostra a opinião e o estado de cada provedor; resposta válida não significa decisão favorável.
- O coordenador é consultivo (execution_authority=False). Sentinel e Risk mantêm veto soberano; opiniões não autorizam entradas.

## Configuração no Android
1. Abra a seção CENTRAL MULTI-IA.
2. Cole a chave Gemini e/ou OpenRouter nos campos protegidos (senha oculta).
3. Toque em SALVAR CHAVES NO CELULAR.
4. Os campos são limpos após salvar. Campos vazios preservam uma chave anteriormente salva.
5. As chaves são gravadas em private_config/providers.env no diretório privado de dados do aplicativo, com permissões restritivas quando suportadas pelo Android.

O armazenamento é isolado pelo sandbox do Android, mas o arquivo não é criptografado por uma chave do Android Keystore nesta versão. Proteja o aparelho e não compartilhe backups desprotegidos. Não coloque chaves no GitHub, em capturas de tela, logs ou no chat. Para remover uma chave, não salve um campo vazio esperando apagá-la; a remoção ainda não está implementada.

No Termux, os adaptadores continuam aceitando GEMINI_API_KEY / OPENROUTER_API_KEY por variável de ambiente ou arquivos locais gemini.env / openrouter.env.

## Limites
- Testes unitários simulados não provam conectividade real. Uma chamada real exige chaves válidas, internet e quota.
- Muse não possui API pública documentada neste código; a comunicação permanece assíncrona via GitHub/Bridge.
- As opiniões das IAs não são probabilidades estatísticas nem recomendações de investimento.
- PAPER TRADING ONLY.
