# 🧠 Prompt para construir (ou adaptar) o bot com uma IA

Quer construir do zero, entender o código ou adaptar para outro uso? Cole o prompt abaixo no **Claude Code** (ou no Claude), trocando o que está entre `[colchetes]`.

> Se você só quer **usar** o bot, não precisa disto — siga a [instalação](INSTALACAO.md) e edite o `config.yaml`.

```
Quero criar um bot pessoal no Telegram que procura vagas de emprego para mim, compara cada vaga com o meu perfil
e me avisa só das que valem a pena. Tem que ser gratuito (sem API de IA paga: nota por palavras-chave),
em Python, num repositório meu no GitHub, rodando 24h no Railway.

Use como referência o projeto https://github.com/azevedothamirest/bot-vagas-telegram
(estrutura, fontes, filtros e lições aprendidas estão na pasta docs/).

## Meu perfil
- Cargo: [ex.: Desenvolvedor Back-end] · Nível: [ex.: pleno; sênior só com nota alta]
- Local: remoto no Brasil, ou híbrido/presencial em [minha cidade] e região
- Contratos aceitos: [ex.: CLT] · Inglês: [ex.: intermediário]
- Habilidades (com peso): [ex.: Java 8, Spring 8, SQL 4]
- O que não sei e aparece nas vagas: [ex.: Kotlin, Go]

## O que precisa ter
- Fontes em paralelo: Gupy (página de busca + __NEXT_DATA__), LinkedIn (busca pública jobs-guest, todos os termos
  numa busca com OR, limite de tempo e parada em 429), InHire (por empresa), sites com sitemap + JSON-LD
- Nota de 0–100; vagas boas na hora, medianas num resumo diário, ruins descartadas
- Filtros: local, inglês exigido acima do meu, contrato, nível, vagas afirmativas exclusivas
- Salário só de frases sobre salário/bolsa (nunca VR/auxílio)
- Não repetir vaga entre sites (empresa normalizada + palavras do cargo com sinônimos)
- Botões: texto para IA, pesquisar salário, ver vaga, me candidatei, ignorar/bloquear empresa
- Buscas em horários fixos, em segundo plano, com trava, retry em queda de rede e aviso de erro no Telegram
- Comando /diag para descobrir o que quebrou quando um site mudar

Teste cada parte com dados de exemplo antes de publicar e me explique em português, passo a passo,
como criar o bot no BotFather e publicar no Railway.
```
