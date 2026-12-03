# ⌨️ Comandos e botões

Só a pessoa do `TELEGRAM_CHAT_ID` consegue usar o bot.

## Comandos

| Comando | O que faz |
|---|---|
| `/buscar` | Busca vagas agora, em segundo plano (os outros comandos continuam funcionando). No fim mostra quantas vagas e quantos segundos cada site levou |
| `/buscar grupo` | Busca vagas para o grupo (se o modo grupo estiver ligado) |
| `/buscar gringas` | Posta já no grupo as vagas do exterior guardadas |
| `/vagas` | Vagas boas ainda abertas + suas candidaturas |
| `/empresas` | Empresas da InHire acompanhadas |
| `/empresas add <nome ou link>` | Passa a acompanhar uma empresa (aceita `tqi`, `tqi.inhire.app/vagas` ou o link de uma vaga) |
| `/empresas rm <nome>` | Para de acompanhar |
| `/empresas bloqueadas` | Lista empresas que você bloqueou |
| `/empresas desbloquear <nome>` | Desfaz um bloqueio |
| `/limpar` | Apaga do chat as vagas que você ignorou (o Telegram só deixa apagar mensagens com menos de 48h) |
| `/parar` | Interrompe uma busca em andamento |
| `/ajuda` | Comandos, regras e horários atuais |

Comandos de manutenção (fora do menu):

| Comando | O que faz |
|---|---|
| `/diag` | Testa se cada site está respondendo e se o bot consegue ler as vagas |
| `/checar <link do LinkedIn>` | Explica por que uma vaga não chegou: o bot já tinha visto? qual a nota? qual filtro barrou? |
| `/grupo` / `/saigrupo` | Dentro de um grupo: ativa / desativa as postagens |

## Botões de cada vaga

| Botão | O que faz |
|---|---|
| 📋 **Texto p/ IA** | Gera um texto pronto para colar no Claude (ou outra IA) e pedir: avaliação, pesquisa de salário, currículo ajustado à vaga e mensagem para o recrutador |
| 🔗 **Ver vaga** | Abre a vaga no site original |
| 💰 **Pesquisar salário** | Links de pesquisa salarial da empresa (Glassdoor, Google, LinkedIn) + sua faixa de referência |
| ✅ **Me candidatei** | Registra a candidatura (aparece em `/vagas`) |
| ❌ **Ignorar** | A vaga nunca mais aparece — nem republicada, nem vinda de outro site. Depois aparece a opção **🚫 Não mostrar mais vagas desta empresa** |

## Mensagens automáticas

- **Busca automática** nos `horarios_busca`: primeiro as vagas do nível principal, depois as dos níveis extras (bloco separado). Se não houver nada novo, chega um aviso curto dizendo que a busca rodou.
- **Resumo diário** no `horario_resumo_diario`: as 8 melhores vagas medianas completas e o resto numa lista.
- **Erros**: se uma busca automática falhar, você recebe o motivo no Telegram. Quedas rápidas de internet são repetidas sozinhas.
