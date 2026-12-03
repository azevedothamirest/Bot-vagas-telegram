# 🛠️ Instalação

Tempo total: uns **20 minutos**. Você não precisa saber programar.

## 1. Crie o seu bot no Telegram

1. No Telegram, procure **@BotFather** (com o selo azul) e toque em **Iniciar**.
2. Mande `/newbot`.
3. Escolha um **nome** (ex.: `Minhas Vagas`) e um **usuário** que termine em `bot` (ex.: `minhas_vagas_bot`).
4. O BotFather responde com um **token** parecido com `7812345678:AAH...xyz`. **Guarde — é a senha do seu bot. Não compartilhe.**
5. Abra o seu bot (link `t.me/seu_bot`) e toque em **Iniciar** — sem isso ele não consegue te mandar mensagem.

## 2. Descubra o seu número de chat

1. Procure **@userinfobot** e toque em **Iniciar**.
2. Ele responde com seu **Id** (um número como `123456789`). Anote.

> O bot só responde a esse número: ninguém mais consegue usar o seu bot.

## 3. Copie o projeto para a sua conta do GitHub

1. Crie uma conta em [github.com](https://github.com) se ainda não tiver.
2. Nesta página do repositório, clique em **Use this template → Create a new repository** (ou **Fork**).
3. Dê um nome (ex.: `meu-bot-vagas`). Pode ser **privado**.

## 4. Configure o seu perfil

1. No **seu** repositório, abra o arquivo `config.yaml` e clique no lápis ✏️ para editar.
2. Troque o exemplo pelos seus dados: cargo, palavras do título, termos de busca, habilidades, cidade, inglês, contratos…
   Cada opção está explicada em **[CONFIGURACAO.md](CONFIGURACAO.md)**.
3. Clique em **Commit changes** para salvar.

> Comece simples: `cargo`, `palavras_titulo`, `termos_busca`, `nivel`, `habilidades` e `localizacao`. O resto pode ficar como está e ser ajustado depois.

## 5. Publique no Railway (24h no ar)

1. Entre em [railway.com](https://railway.com) com a sua conta do GitHub.
2. **New Project → Deploy from GitHub repo** e escolha o seu repositório.
   - Se ele não aparecer: em [github.com/settings/installations](https://github.com/settings/installations) → **Railway → Configure** → libere o repositório. Volte e atualize a página.
3. O primeiro deploy pode falhar — normal, faltam as variáveis.
4. Clique no serviço → aba **Variables** → **New Variable** e crie:

   | Nome | Valor |
   |---|---|
   | `TELEGRAM_TOKEN` | o token do BotFather |
   | `TELEGRAM_CHAT_ID` | o seu Id do @userinfobot |

5. Crie um **volume** para guardar o histórico (vagas vistas, candidaturas):
   **+ Add → Volume** → ligue ao serviço → *Mount path*: `/data`
6. Clique em **Deploy**. Quando ficar verde (**Active**), mande `/start` para o seu bot.
7. Mande `/buscar` para a primeira busca. 🎉

**Custo:** o Railway dá um teste grátis (30 dias ou US$ 5). Depois, plano **Hobby** (~US$ 5/mês), que cobre este bot com folga.

**Atualizar:** toda vez que você salvar uma mudança no GitHub (ex.: no `config.yaml`), o Railway reinstala o bot sozinho em ~2 minutos.

## Alternativa: rodar no seu computador (grátis)

Precisa do [Python 3.11+](https://www.python.org/downloads/).

```bash
git clone https://github.com/SEU-USUARIO/meu-bot-vagas.git
cd meu-bot-vagas
pip install -r requirements.txt

# Linux/Mac
export TELEGRAM_TOKEN="seu-token"
export TELEGRAM_CHAT_ID="seu-id"
python -m bot_vagas

# Windows (PowerShell)
$env:TELEGRAM_TOKEN="seu-token"
$env:TELEGRAM_CHAT_ID="seu-id"
python -m bot_vagas
```

O bot só busca enquanto o computador e o terminal estiverem ligados. O histórico fica no arquivo `jobbot.db` (mude o local com a variável `JOBBOT_DB`).

Ou com Docker:

```bash
docker build -t bot-vagas .
docker run -e TELEGRAM_TOKEN=... -e TELEGRAM_CHAT_ID=... -v $(pwd)/dados:/data bot-vagas
```
