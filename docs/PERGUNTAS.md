# ❓ Perguntas e problemas comuns

**O bot não responde ao `/start`.**
- Confira se o serviço no Railway está **Active** (verde).
- Confira as variáveis `TELEGRAM_TOKEN` e `TELEGRAM_CHAT_ID` (sem espaços).
- Você tocou em **Iniciar** no seu bot? O Telegram não deixa o bot escrever primeiro.

**Deploy falhou no Railway.** Abra *Deployments → View logs*. O erro mais comum é indentação errada no `config.yaml` (use 2 espaços, nunca TAB) — cole o arquivo num validador como [yamllint.com](https://www.yamllint.com).

**Não chega nenhuma vaga.**
- Mande `/buscar` e veja quantas vagas vieram de cada site.
- Muitas encontradas e nenhuma enviada? Os filtros estão apertados: confira `palavras_titulo`, `nivel`, `contratos`, `ingles` e as `notas`.
- Para uma vaga específica do LinkedIn: `/checar <link>` diz exatamente o que a barrou.

**Chega vaga demais / vaga ruim.** Suba `notas.imediato` e `notas.resumo_diario`, adicione `lacunas` e use ❌ **Ignorar** + bloquear empresa.

**Chegou uma vaga presencial em outra cidade.** Vagas sem modelo de trabalho claro são lidas pela descrição; algumas escapam. Ignore e, se for frequente, abra uma *issue* com o link.

**"Button_url_invalid" ou link quebrado.** O bot já valida links; se não tiver conserto, a vaga chega sem o botão e com um aviso.

**A busca demora.** Normalmente leva menos de 1 minuto. O LinkedIn tem limite de 4 minutos. O resultado do `/buscar` mostra os segundos de cada fonte; desligue a mais lenta em `fontes:` se quiser.

**Quero pausar (arranjei emprego! 🎉).** `pausar: true` no `config.yaml`. Seu histórico continua salvo.

**Perdi o histórico depois de um deploy.** Faltou o **volume** em `/data` no Railway (passo 5 da instalação).

**Meus dados ficam onde?** Só no seu Railway (ou no seu computador): um banco SQLite com as vagas vistas e suas marcações. Nada é enviado para outro lugar.
