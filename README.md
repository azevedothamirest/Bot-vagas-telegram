<div align="center">

# 🤖 Bot de Vagas no Telegram

**Seu caçador de vagas pessoal: procura em vários sites, compara com o seu perfil<br>e manda no Telegram só as vagas que valem a pena.**

[![Testes](https://github.com/azevedothamirest/bot-vagas-telegram/actions/workflows/testes.yml/badge.svg)](https://github.com/azevedothamirest/bot-vagas-telegram/actions/workflows/testes.yml)
![Python](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)
![Telegram](https://img.shields.io/badge/Telegram-bot-26A5E4?logo=telegram&logoColor=white)
![Custo](https://img.shields.io/badge/IA%20paga-n%C3%A3o%20precisa-2ea44f)
[![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-yellow)](LICENSE)

[Como funciona](#-como-funciona) ·
[Começar](#-comece-em-4-passos) ·
[Configurar](docs/CONFIGURACAO.md) ·
[Comandos](docs/COMANDOS.md) ·
[Dúvidas](docs/PERGUNTAS.md)

</div>

---

## 💡 Por que usar

Procurar vaga cansa: abrir cinco sites, ler descrições enormes, descobrir no fim que pedem inglês fluente, que é PJ ou presencial em outra cidade — e ainda ver a mesma vaga três vezes.

Este bot faz isso por você **duas vezes por dia**, de graça, e entrega só o que combina com **o seu** perfil, já resumido.

## ✨ O que ele faz

<table>
<tr>
<td width="50%" valign="top">

### 🔎 Busca
- **5 sites** ao mesmo tempo: Gupy, LinkedIn (vagas públicas), InHire, Vaguinhas e Remotar
- Em horários fixos, em segundo plano
- Avisa se algum site falhar

</td>
<td width="50%" valign="top">

### 📊 Avalia
- **Nota de 0 a 100** pelas suas habilidades (com peso), sua área e o que você não sabe
- Boas → na hora · medianas → resumo diário · ruins → descartadas

</td>
</tr>
<tr>
<td valign="top">

### 🚦 Filtra
- Remoto no Brasil **ou** sua cidade e região
- Inglês exigido acima do seu nível
- Tipo de contrato (ex.: só CLT)
- Nível (ex.: sênior; pleno só com nota alta)
- Vagas afirmativas exclusivas de outros públicos

</td>
<td valign="top">

### 🧹 Organiza
- **Nunca repete**: reconhece a mesma vaga em sites diferentes ou republicada
- O que você ignorou ou já se candidatou não volta
- Bloqueio de empresas e `/limpar` para faxinar o chat

</td>
</tr>
</table>

E em cada vaga: **requisitos resumidos, inglês, contratação, salário** (sem confundir com VR!), **benefícios**, data, prazo e o que falta no seu perfil — mais um botão que gera um **texto pronto para pedir a uma IA** o currículo ajustado e a pretensão salarial.

## 📱 Como chega uma vaga

```text
🟢 86% compatível

💼 Desenvolvedor Front-end Pleno
🏢 Loja Exemplo · via Gupy
📍 Remoto · Brasil
🧰 Stack: react, typescript, next.js, css

🗓️ Publicada: 02/12/2026
📄 Contratação: CLT
🌎 Inglês: básico

📋 Requisitos (resumo)
• Experiência com React e TypeScript
• Consumo de APIs REST
• Testes com Jest

🎁 Benefícios: VR, VA, plano de saúde, Wellhub, auxílio home office

✅ Onde você se encaixa
• Nível pleno bate com o que você procura
• Habilidades que você tem: react, typescript, next.js, css, jest
• Área e-commerce que você conhece

⚠️ O que falta
• Vue.js

[📋 Texto p/ IA]   [🔗 Ver vaga]
[💰 Pesquisar salário]
[✅ Me candidatei] [❌ Ignorar]
```

## ⚙️ Como funciona

```mermaid
flowchart LR
    A["⏰ Horário marcado<br/>ou /buscar"] --> B["🔎 Busca em paralelo<br/>Gupy · LinkedIn · InHire<br/>Vaguinhas · Remotar"]
    B --> C{"🚦 Filtros<br/>local · inglês · contrato<br/>nível · afirmativas"}
    C -->|não passa| X["🗑️ Descarta"]
    C -->|passa| D{"🔁 Já vista?<br/>mesma vaga em<br/>outro site?"}
    D -->|sim| X
    D -->|não| E["📊 Nota 0–100"]
    E -->|≥ 75| F["📲 Chega na hora"]
    E -->|70–74| G["🗓️ Resumo diário"]
    E -->|< 70| X
```

Tudo é decidido pelo **`config.yaml`** — o único arquivo que você precisa editar.

## 🚀 Comece em 4 passos

| | Passo | Onde |
|---|---|---|
| 1️⃣ | Crie o bot e pegue o **token**; pegue seu **número de chat** | [@BotFather](https://t.me/BotFather) e [@userinfobot](https://t.me/userinfobot) |
| 2️⃣ | Copie este repositório para a sua conta | **Use this template** ou **Fork**, no topo da página |
| 3️⃣ | Edite o **`config.yaml`** com o seu perfil | [guia de configuração](docs/CONFIGURACAO.md) |
| 4️⃣ | Publique com as variáveis `TELEGRAM_TOKEN` e `TELEGRAM_CHAT_ID` | [Railway](https://railway.com) ou seu computador |

👉 **Passo a passo completo, sem precisar programar: [docs/INSTALACAO.md](docs/INSTALACAO.md)**

<details>
<summary><b>Exemplo de <code>config.yaml</code> (resumido)</b></summary>

```yaml
perfil:
  cargo: "Desenvolvedor Back-end"
  palavras_titulo: [back-end, backend, java, desenvolvedor]
  termos_busca: [Desenvolvedor Back-end, Desenvolvedor Java]
  nivel: pleno
  niveis_extras: {senior: 90}
  habilidades: {java: 8, spring: 8, sql: 5, docker: 3}
  lacunas: {kotlin: Kotlin, go: Go}
  ingles: intermediario
  contratos: [CLT, PJ]

localizacao:
  cidade: São Paulo
  estado: São Paulo
  regiao: [são paulo, osasco, guarulhos]

horarios_busca: ["08:10", "17:00"]
```
</details>

## 📚 Documentação

| | Documento | Para quê |
|---|---|---|
| 🛠️ | [Instalação](docs/INSTALACAO.md) | Criar o bot, copiar o projeto e publicar |
| ⚙️ | [Configuração](docs/CONFIGURACAO.md) | Cada opção do `config.yaml`, como a nota é calculada e perfis de exemplo |
| ⌨️ | [Comandos](docs/COMANDOS.md) | Comandos, botões e mensagens automáticas |
| 🌐 | [Fontes](docs/FONTES.md) | Como cada site é lido e como adicionar um novo |
| ❓ | [Perguntas](docs/PERGUNTAS.md) | Problemas comuns e soluções |
| 🧠 | [Prompt para IA](docs/PROMPT_IA.md) | Construir ou adaptar o bot com ajuda de uma IA |

## 🗂️ Estrutura do projeto

```text
bot-vagas-telegram/
├── config.yaml          ← o único arquivo que você precisa editar
├── bot_vagas/           ← código do bot
│   ├── bot.py           ·  Telegram: comandos, botões, agendamentos
│   ├── fontes.py        ·  busca em cada site
│   ├── analise.py       ·  nota de compatibilidade
│   ├── extrair.py       ·  requisitos, inglês, contrato, salário, benefícios
│   ├── grupo.py         ·  vagas afirmativas, exterior e modo grupo
│   ├── db.py            ·  histórico (SQLite) e vagas repetidas
│   └── config.py        ·  leitura do config.yaml
├── tests/               ← testes automáticos dos filtros
├── docs/                ← documentação
├── Dockerfile           ← usado pelo Railway
└── CLAUDE.md            ← guia técnico para quem vai mexer no código
```

## 💸 Quanto custa

| | |
|---|---|
| Código, buscas e filtros | **Grátis** |
| IA | **Não precisa** — a nota é por palavras-chave |
| Ficar online 24h | Railway: teste grátis, depois ~**US$ 5/mês** (plano Hobby) |
| Rodar no seu computador | **Grátis** (busca enquanto ele estiver ligado) |

## 🤝 Contribuir

Achou um site que parou de funcionar ou quer sugerir um novo? Abra uma [issue](../../issues/new/choose). Para mandar código, veja o [CONTRIBUTING.md](CONTRIBUTING.md).

## ⚖️ Uso responsável

O bot lê páginas públicas de vagas, com pausas entre acessos e limite de tempo, para uso pessoal. Os sites podem mudar a qualquer momento (o `/diag` ajuda a descobrir o que quebrou). Respeite os termos de uso de cada site e **confira sempre a vaga no link original** antes de se candidatar.

## 📄 Licença

[MIT](LICENSE) — use, copie e adapte à vontade.

<div align="center">
<br>
Feito com ☕ por quem já cansou de procurar vaga · boa sorte na sua busca! 🍀
</div>
