# 🌐 Fontes de vagas

Todas as fontes rodam **em paralelo**; se uma falhar, as outras continuam. Liga/desliga em `fontes:` no `config.yaml`.

| Fonte | Como o bot lê | Observações |
|---|---|---|
| **Gupy** | Página de busca `portal.gupy.io/job-search/term=…` (dados embutidos `__NEXT_DATA__`) | Rápida. Traz ~12 vagas por termo. Lê o tipo de contrato informado pela Gupy |
| **LinkedIn** | Busca pública de vagas (sem login): remoto no Brasil, sua cidade +25 km e Brasil todo, últimos 7 dias | Todos os termos numa busca só (`A OR "B"`), abre só vagas com título relevante, pausa entre acessos, **limite de 4 min** e para se o LinkedIn bloquear |
| **InHire** | Página de cada empresa (`nome.inhire.app`) | Só as empresas de `inhire_empresas`. Abre só vagas com título relevante. Empresas inexistentes são puladas por 1 semana |
| **Vaguinhas** | Sitemap do site + ficha JSON-LD de cada vaga | O assunto é filtrado pelo próprio link da vaga, antes de abrir |
| **Remotar** | API pública `api.remotar.com.br/jobs` | Só vagas remotas. *Em teste*: os nomes de campo ainda não foram confirmados — confira com `/diag` |
| **Remotive** | API pública | Usada só no modo grupo, para vagas internacionais |

## Quando um site muda

Sites mudam sem aviso. Sintomas: uma fonte com `0 vagas` ou `⚠️ erro` no resultado do `/buscar`.

1. Mande `/diag` para ver o que o site está devolvendo.
2. Se precisar ajustar o código, a leitura de cada site fica numa função em `bot_vagas/fontes.py` (`gupy`, `linkedin`, `inhire`, `vaguinhas`, `remotar`).

## Adicionar um site novo

**Sites com sitemap + JSON-LD** (muitos sites de vagas têm, porque o Google usa): sem programar, adicione no `config.yaml`:

```yaml
sites_extras:
  MeuSite: "https://www.meusite.com.br"
```

O bot lê o `robots.txt` → sitemap → links com `/vaga/`, `/vagas/` ou `/job/` cujo endereço tenha suas `palavras_titulo` → ficha `JobPosting` de cada vaga.

**Outros sites**: escreva uma função em `bot_vagas/fontes.py` que devolva uma lista de `Vaga(...)` e registre-a em `coletar()`. Os filtros, a nota e as mensagens funcionam automaticamente para qualquer fonte.
