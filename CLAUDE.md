# CLAUDE.md

Guia para quem vai **mexer no código** (pessoas ou assistentes de IA). Como usar o bot está no README e em `docs/` — não repita isso aqui.

## O projeto

Bot pessoal de Telegram que busca vagas em vários sites, filtra e dá nota por palavras-chave conforme o `config.yaml`, e envia as boas para um único chat. Sem IA paga. Python 3.12, python-telegram-bot 21 (JobQueue), httpx, SQLite.

## Mapa do código (`bot_vagas/`)

| Arquivo | Responsabilidade |
|---|---|
| `config.py` | Lê o `config.yaml` (ou `BOT_CONFIG`). Expõe `CFG`, `PERFIL`, `LOCAL`, `GRUPO`, `regex_palavras`, `fonte_ligada` |
| `fontes.py` | Coleta: uma função por site (`gupy`, `linkedin`, `inhire`, `vaguinhas`, `remotar`, `site_generico`, `remotive`) devolvendo `list[Vaga]`; `coletar()` roda tudo em paralelo; `local_aceito`, `url_segura`, `_modelo` |
| `analise.py` | Nota 0–100 (`avaliar`) e texto para IA (`prompt_claude`) |
| `extrair.py` | Lê da descrição: requisitos, inglês (`ingles_acima`), contrato (`contrato_recusado`), salário (`remuneracao`), benefícios, "vale notar" |
| `grupo.py` | Vagas afirmativas (`eh_afirmativa_barrada`), vagas do exterior (`exterior_ok`) e regras do modo grupo |
| `db.py` | SQLite: vagas e status, empresas InHire/bloqueadas, ajustes, mensagens para `/limpar`, detecção de vaga repetida (`mesma_vaga`) |
| `bot.py` | Telegram: comandos, botões, mensagens, agendamentos, travas de busca, retry de rede |

Fluxo: `coletar()` → filtros (`vaga_valida` em `bot.py`) → repetidas (`db.repetida`/`ja_vista`) → `analise.avaliar` → envio na hora / resumo / descarte.

## Comandos de desenvolvimento

```bash
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest              # testes (rápidos, sem rede)
python -m pyflakes bot_vagas tests
python -m bot_vagas           # roda o bot (precisa de TELEGRAM_TOKEN e TELEGRAM_CHAT_ID)
```

## Convenções

- **Nada de regra pessoal no código.** Qualquer preferência de usuário vira opção no `config.yaml`, documentada em `docs/CONFIGURACAO.md`.
- **Nada pessoal no repositório**: token, chat id, nome, telefone, currículo. O `config.yaml` é um exemplo fictício e os testes dependem dele — se mudar o exemplo, ajuste os testes.
- **Todo filtro/regra novo ganha teste** em `tests/` com casos que passam e que não passam (estilo `pytest.mark.parametrize`).
- Textos de usuário e comentários em **português**. Mensagens do Telegram em HTML: sempre `html.escape` em texto vindo de sites.
- Imports internos relativos (`from .fontes import Vaga`).
- Toda fonte nova: devolve `Vaga(...)`, preenche `extra["exterior"]` e `extra["publicada"]` quando souber, respeita `PARAR` e `conhecidos`, e é registrada em `coletar()` com um `fonte_ligada("nome")`.

## Armadilhas conhecidas (aprendidas em produção)

- **Gupy**: os endpoints de API públicos dão 404; ler `__NEXT_DATA__` da página `portal.gupy.io/job-search/term=…`.
- **LinkedIn**: bloqueia fácil. Uma busca com todos os termos (`A OR "B"`), filtrar título **antes** de abrir a vaga, pausa entre acessos, orçamento de tempo (`LI["fim"]`) e desistir após 2× HTTP 429. Use `geoId` do Brasil, não "Brasil" escrito.
- **InHire**: cada empresa é um subdomínio; muitas da lista não existem. Filtrar título antes de abrir; `db.inhire_ativas` pausa empresas que falham.
- **Modelo de trabalho**: detectar "híbrido" antes de "remoto" (vagas híbridas citam "2 dias remoto"); "não é remota" = presencial.
- **Siglas de estado** casam com outras coisas ("PA" de Philadelphia, "pe" de "performance"): use palavra inteira e listas de cidades.
- **Salário**: só valores em frase de salário/bolsa; nunca perto de VR, VA, auxílio, seguro.
- **Botões com URL**: passar por `url_segura` (senão `Button_url_invalid` derruba o envio). Um envio com erro não pode interromper os outros.
- **Concorrência**: `concurrent_updates(True)`, buscas manuais em `create_task`, `TRAVA_BUSCA`/`TRAVA_GRUPO` evitam busca dupla, `drop_pending_updates=True` no restart.
- **Rede instável**: `BotComRetry` reenvia mensagens; `seguro()` repete a tarefa agendada uma vez e avisa o erro no Telegram.
- O Telegram só deixa apagar mensagens com menos de 48h (`/limpar`).

## Ao mudar algo visível para o usuário

Atualize o doc correspondente em `docs/`, o texto de `/ajuda` (`ajuda_dona`/`ajuda_grupo` em `bot.py`) e o `CHANGELOG.md`.
