# ⚙️ Configuração (`config.yaml`)

Tudo que é pessoal fica no `config.yaml`. Depois de editar, salve (commit) — no Railway o bot reinicia sozinho.

> ⚠️ O arquivo é YAML: a **indentação (espaços no começo da linha) importa**. Use 2 espaços, nunca TAB.

## `perfil`

| Opção | O que é | Exemplo |
|---|---|---|
| `nome` | Seu nome, para a saudação | `"Ana"` |
| `cargo` | Seu cargo, usado nas mensagens e na pesquisa de salário | `"Desenvolvedora Back-end"` |
| `palavras_titulo` | O **título** da vaga precisa ter pelo menos uma. É o filtro de assunto. Pega o começo da palavra: `desenvolv` pega "desenvolvedor" e "desenvolvimento" | `[back-end, backend, java, desenvolv]` |
| `termos_busca` | O que o bot pesquisa em cada site. 3 a 6 termos certeiros funcionam melhor | `[Desenvolvedor Back-end, Java, Spring]` |
| `nivel` | Seu nível principal: `junior`, `pleno` ou `senior` | `pleno` |
| `niveis_extras` | Outros níveis aceitos **só com nota alta**, em bloco separado. `{}` para nenhum | `{senior: 90}` |
| `habilidades` | O que você sabe, com peso de 1 a 8 (soma até 35 pontos) | `{java: 8, spring: 8, sql: 4}` |
| `lacunas` | O que você **não** sabe e aparece nas vagas → tira pontos e aparece em "O que falta". Se estiver no **título** (é o foco da vaga), tira muito mais | `{kotlin: Kotlin, go: Go}` |
| `dominio` | Área de negócio em que você tem experiência (+10 pontos) | `{nome: saúde, palavras: [hospital, saúde, clínica]}` |
| `ingles` | Seu nível: `basico`, `intermediario`, `avancado`, `fluente`. Vagas que **exigem** mais que isso são descartadas (as que só dizem "desejável" passam). Vaga escrita inteira em inglês conta como avançado | `intermediario` |
| `contratos` | Contratos aceitos: `CLT`, `PJ`, `cooperado`, `estágio`, `temporário`. Vaga que não informa sempre passa; "CLT ou PJ" passa se um deles for aceito | `[CLT, PJ]` |
| `afirmativas` | Vagas **exclusivas** para um público só chegam se ele estiver na lista: `mulheres`, `pessoas_negras`, `indigenas`, `lgbt`, `pcd`, `50mais`. Vagas que só *incentivam* a diversidade sempre passam | `[mulheres, pcd]` |
| `salario` | Sua faixa de referência (botão 💰) | `{clt: [6000, 9000]}` |

### Como a nota é calculada

```
30 (base)
+ 25 se o nível da vaga é aceito (10 se a vaga não informa)
+ soma dos pesos das suas habilidades citadas (máx. 35)
+ 10 se a vaga é da sua área (dominio)
− 15 por lacuna no título, − 4 por lacuna na descrição (máx. −30)
(sem descrição: no máximo 65)
```

## `localizacao`

| Opção | O que é |
|---|---|
| `cidade` / `estado` | Onde você aceita híbrido/presencial (o LinkedIn busca num raio de 25 km) |
| `regiao` | Cidades vizinhas aceitas (em minúsculas, com e sem acento se quiser) |
| `fuso_horario` | Horas em relação a UTC. Brasília = `-3`, Manaus = `-4` |
| `aceitar_exterior` | `true` para aceitar vagas **remotas** de empresas de fora (sem mudança de país nem visto) |

Remoto no Brasil todo sempre é aceito.

## `notas`

| Opção | Padrão | O que acontece |
|---|---|---|
| `imediato` | 75 | Nota igual ou maior → chega na hora |
| `resumo_diario` | 70 | Entre isso e `imediato` → vai no resumo diário. Abaixo → descartada |

Chegando vaga demais? Suba os números. De menos? Desça, ou adicione habilidades.

## Horários

| Opção | O que é |
|---|---|
| `horarios_busca` | Quando buscar (no seu fuso). Ex.: `["08:10", "17:00"]` |
| `horario_resumo_diario` | Quando mandar o resumo das vagas medianas |
| `pausar` | `true` para pausar as buscas automáticas (os comandos continuam funcionando) |

> Dica: evite horários "redondos" (8:00, 9:00) — muitos sistemas rodam nesses minutos.

## `fontes`

Liga (`true`) ou desliga (`false`) cada site. Veja detalhes em [FONTES.md](FONTES.md).

`inhire_empresas`: a InHire não tem busca geral — cada empresa tem uma página `nome.inhire.app`. Liste o `nome` das empresas que você quer acompanhar (ou use `/empresas add link` no bot). Empresas que não existem são puladas automaticamente por uma semana depois de 3 falhas.

## `grupo` (opcional)

Faz o bot postar vagas também num **grupo** do Telegram — por exemplo, para amigos procurando estágio. Tem regras próprias:

| Opção | O que é |
|---|---|
| `ativo` | `true` para ligar |
| `titulo` | Nome que aparece nas mensagens |
| `palavras_area` + `palavras_nivel` | O título precisa ter uma de **cada** lista |
| `termos_busca` | Pesquisa nos sites |
| `termos_exterior` | Busca remota no mundo todo (LinkedIn). Essas vagas chegam todas juntas em `horario_exterior` |
| `afirmativas` | Igual à do perfil |
| `horarios_busca` | Horários do grupo |

Para ativar: adicione o bot ao grupo e, **dentro do grupo**, mande `/grupo`. Para parar: `/saigrupo`.

## Exemplos de perfis

<details>
<summary>Dev back-end pleno, remoto, CLT ou PJ</summary>

```yaml
perfil:
  nome: "Rafa"
  cargo: "Desenvolvedor Back-end"
  palavras_titulo: [back-end, backend, java, desenvolvedor, developer, engenheiro de software]
  termos_busca: [Desenvolvedor Back-end, Desenvolvedor Java, Backend Developer]
  nivel: pleno
  niveis_extras: {senior: 90}
  habilidades: {java: 8, spring: 8, sql: 5, docker: 3, aws: 3, kafka: 3, microsserviços: 4}
  lacunas: {kotlin: Kotlin, go: Go, kubernetes: Kubernetes}
  dominio: {nome: varejo, palavras: [varejo, e-commerce, marketplace]}
  ingles: intermediario
  contratos: [CLT, PJ]
  afirmativas: []
  salario: {clt: [8000, 12000], pj: [12000, 16000]}
```
</details>

<details>
<summary>Designer UX júnior, presencial/híbrido em São Paulo</summary>

```yaml
perfil:
  nome: "Bia"
  cargo: "UX Designer"
  palavras_titulo: [ux, ui, product designer, designer]
  termos_busca: [UX Designer, UI Designer, Product Designer]
  nivel: junior
  niveis_extras: {}
  habilidades: {figma: 8, prototipação: 5, pesquisa com usuários: 5, design system: 4}
  lacunas: {html: HTML/CSS, motion: Motion design}
  ingles: basico
  contratos: [CLT, estágio]
  afirmativas: [mulheres]

localizacao:
  cidade: São Paulo
  estado: São Paulo
  regiao: [são paulo, sao paulo, osasco, santo andré, são bernardo, guarulhos]
```
</details>
