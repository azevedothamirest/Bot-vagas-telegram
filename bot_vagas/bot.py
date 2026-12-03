"""Bot do Telegram: busca vagas e avalia a compatibilidade com o seu perfil (tudo em config.yaml)."""
import asyncio
import datetime as dt
import html
import json
import re
import logging
import os

from telegram import (BotCommand, BotCommandScopeAllGroupChats, BotCommandScopeChat,
                      InlineKeyboardButton as Btn, InlineKeyboardMarkup, Update)
from telegram.constants import ParseMode
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes

from . import grupo as amigos
from . import analise
from . import extrair
from . import fontes
from . import db
from .fontes import Vaga, coletar, local_aceito, url_segura

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("jobbot")

from .config import CFG, GRUPO, LOCAL, PERFIL
TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = int(os.environ["TELEGRAM_CHAT_ID"])  # só você usa o bot
e = html.escape
TZ = dt.timezone(dt.timedelta(hours=float(LOCAL.get("fuso_horario", -3))))
NIVEL = analise.NIVEL_PRINCIPAL
EXTRAS = analise.NIVEIS_EXTRAS
HORA_RESUMO = CFG.get("horario_resumo_diario", "19:00")


def rowid(vid):
    with db.con() as c:
        return c.execute("SELECT rowid FROM vagas WHERE id=?", (vid,)).fetchone()[0]


def por_rowid(rid):
    with db.con() as c:
        return c.execute("SELECT rowid,* FROM vagas WHERE rowid=?", (rid,)).fetchone()


def emoji(nota):
    return "🟢" if nota >= CFG["notas"]["imediato"] else "🟡" if nota >= CFG["notas"]["resumo_diario"] else "🔴"


def mensagem(v: dict, a: dict) -> str:
    sal = a.get("salario_sugerido") or {}
    linhas = [
        f"{emoji(a['nota'])} <b>{a['nota']}% compatível</b>", "",
        f"💼 <b>{e(v['titulo'])}</b>",
        f"🏢 {e(v['empresa'])} · via {v['fonte']}",
        f"📍 {e(v['modelo'].capitalize())} · {e(v['local'])}",
    ]
    if a.get("faixa_anunciada"):
        linhas.append(f"💰 Anunciado: {e(str(a['faixa_anunciada']))}")
    if a.get("stack"):
        linhas.append("🧰 Stack: " + e(", ".join(a["stack"])))
    linhas += [""] + extrair.bloco_html(extrair.resumo(Vaga(**v)), e)
    if a.get("empresa_resumo"):
        linhas += ["", "🏢 <b>Sobre a empresa</b>", e(a["empresa_resumo"])]
    linhas += ["", "✅ <b>Onde você se encaixa</b>"] + [f"• {e(x)}" for x in a.get("pontos_fortes", [])]
    if a.get("lacunas"):
        linhas += ["", "⚠️ <b>O que falta</b>"] + [f"• {e(x)}" for x in a["lacunas"]]
    if sal:
        linhas += ["", "💵 <b>Pretensão sugerida</b>",
                   f"CLT: {e(str(sal.get('clt', '?')))} · PJ: {e(str(sal.get('pj', '?')))}",
                   f"<i>{e(str(sal.get('base', '')))}</i>"]
    if a.get("dica"):
        linhas += ["", f"💡 {e(a['dica'])}"]
    return "\n".join(linhas)[:4000]


def salario_msg(v: dict, a: dict) -> dict:
    """Links de pesquisa de salário + sua referência + texto pronto para o Claude."""
    from urllib.parse import quote_plus as qp
    emp = v.get("empresa", "")
    sen = a.get("senioridade", "")
    nivel = {"senior": "Sênior", "pleno": "Pleno", "junior": "Júnior"}.get(sen, "")
    base_cargo = PERFIL.get("cargo", "")
    cargo = f"{base_cargo} {nivel}".strip()
    links = [
        ("Glassdoor (empresa)", f"https://www.glassdoor.com.br/Sal%C3%A1rios/index.htm?keyword={qp(f"{emp} {base_cargo}")}"),
        ("Google: salário na empresa", f"https://www.google.com/search?q={qp(f'salário {cargo} {emp}')}"),
        ("Google: Glassdoor/Lovemondays", f"https://www.google.com/search?q={qp(f'{emp} salário {base_cargo} site:glassdoor.com.br')}"),
        ("Média de mercado (Glassdoor)", f"https://www.glassdoor.com.br/Sal%C3%A1rios/{qp(cargo.lower().replace(' ', '-'))}-sal%C3%A1rio-SRCH_KO0,{len(cargo)}.htm"),
        ("LinkedIn Salários", f"https://www.linkedin.com/salary/search?keywords={qp(cargo)}&location=Brasil"),
    ]
    sal = PERFIL.get("salario") or {}
    partes = [f"{k.upper()} R$ {v[0]:,}–{v[1]:,}" for k, v in sal.items() if isinstance(v, list) and len(v) == 2]
    ref = ("Sua faixa: " + " · ".join(partes)).replace(",", ".") if partes else "Sem faixa de referência no config"
    anunciado = f"💰 Anunciado na vaga: {e(str(a['faixa_anunciada']))}\n" if a.get("faixa_anunciada") else \
        "💰 A vaga não informa salário.\n"
    prompt = (f"Pesquise quanto a empresa {emp} paga para {cargo or 'esse cargo'} ({v['titulo']}), "
              f"modelo {v['modelo']}, contrato {a.get('contrato', 'não informado')}. "
              f"Use Glassdoor, LinkedIn, notícias e a média de mercado. "
              f"Me diga a faixa encontrada e sugira minha pretensão. "
              f"Referência: {ref}. Vaga: {v['url']}")
    txt = (f"💵 <b>Pesquisa salarial – {e(emp)}</b>\n{e(v['titulo'])}\n\n{anunciado}{e(ref)}\n\n"
           + "\n".join(f"🔎 <a href=\"{u}\">{n}</a>" for n, u in links)
           + "\n\n📋 <b>Ou cole numa IA (ex.: Claude) para pesquisar e sugerir a pretensão:</b>\n"
           + f"<pre>{e(prompt)}</pre>")
    return {"text": txt[:4096], "parse_mode": ParseMode.HTML, "disable_web_page_preview": True}


def botoes(rid, url):
    link = url_segura(url)
    linha1 = [Btn("📋 Texto p/ IA", callback_data=f"cl:{rid}")]
    if link:
        linha1.append(Btn("🔗 Ver vaga", url=link))
    return InlineKeyboardMarkup([
        linha1,
        [Btn("💰 Pesquisar salário", callback_data=f"sal:{rid}")],
        [Btn("✅ Me candidatei", callback_data=f"cand:{rid}"), Btn("❌ Ignorar", callback_data=f"ign:{rid}")],
    ])


async def enviar_vaga(bot, rid):
    r = por_rowid(rid)
    v, a = json.loads(r["dados"]), json.loads(r["analise"])
    await bot.send_message(CHAT_ID, mensagem(v, a), parse_mode=ParseMode.HTML,
                           reply_markup=botoes(rid, v["url"]), disable_web_page_preview=True)


# ---------------------------------------------------------------- busca
async def _buscar(ctx: ContextTypes.DEFAULT_TYPE, auto: bool = True):
    empresas = db.inhire_ativas(db.empresas_inhire(CFG.get("inhire_empresas") or []))
    stats = {}
    vagas = await asyncio.to_thread(coletar, CFG, empresas, stats, PERFIL.get("termos_busca"), None, None,
                                    incluir_exterior=bool(LOCAL.get("aceitar_exterior")),
                                    conhecidos={i for i in db.ids() if not i.startswith("amigos:")},
                                    paginas_linkedin=3)
    db.inhire_resultado(empresas, set((stats.get("InHire") or {}).get("falhas", [])))
    novas, vistas = [], []
    for v in vagas:
        if (db.existe(v.id) or db.repetida(v, vistas) or db.bloqueada(v.empresa)
                or not vaga_valida(v) or db.ja_vista(v)):
            continue
        vistas.append((v.empresa, v.titulo))
        novas.append(v)
    log.info("%d vagas coletadas, %d novas", len(vagas), len(novas))
    para_enviar, extras, guardadas = [], {}, 0
    for v in novas:
        try:
            a = await asyncio.to_thread(analise.avaliar, v)
        except Exception as ex:
            log.warning("Falha ao avaliar %s: %s", v.id, ex)
            continue
        nota = int(a.get("nota", 0))
        sen = a.get("senioridade")
        if sen in EXTRAS and sen != NIVEL:  # níveis extras: só com nota alta, em bloco separado
            if nota >= EXTRAS[sen]:
                db.salvar(v, a, nota, "enviada")
                extras.setdefault(sen, []).append((nota, rowid(v.id)))
            else:
                db.salvar(v, a, nota, "descartada")
            continue
        if nota >= CFG["notas"]["imediato"]:
            db.salvar(v, a, nota, "enviada")
            para_enviar.append((nota, rowid(v.id)))
        elif nota >= CFG["notas"]["resumo_diario"]:
            db.salvar(v, a, nota, "resumo")
            guardadas += 1
        else:
            db.salvar(v, a, nota, "descartada")

    agora = dt.datetime.now(TZ).strftime("%H:%M")
    origem = "🤖 <b>Busca automática</b>" if auto else "🔎 <b>Resultado da sua busca</b>"
    blocos = [(para_enviar, f"🟢 <b>{NIVEL.capitalize()}</b> — {len(para_enviar)} vaga(s) com {CFG['notas']['imediato']}%+")]
    blocos += [(lista, f"🔵 <b>{n.capitalize()}</b> — {len(lista)} vaga(s) com {EXTRAS[n]}%+") for n, lista in extras.items()]
    for lista, titulo in blocos:
        if not lista:
            continue
        await ctx.bot.send_message(CHAT_ID, f"{origem} ({agora})\n{titulo}, da maior para a menor nota:",
                                   parse_mode=ParseMode.HTML)
        for _, rid in sorted(lista, reverse=True):
            try:
                await enviar_vaga(ctx.bot, rid)
            except Exception as ex:
                log.warning("Falha ao enviar vaga %s: %s", rid, ex)
    total_extras = sum(len(x) for x in extras.values())
    if not para_enviar and not total_extras and auto:  # avisa que rodou, mesmo sem vaga boa
        agora = dt.datetime.now(TZ).strftime("%H:%M")
        await ctx.bot.send_message(
            CHAT_ID, f"🤖 <b>Busca automática</b> ({agora}): nenhuma vaga nova com "
            f"{CFG['notas']['imediato']}%+ agora.\n{len(vagas)} encontradas · {len(novas)} novas analisadas · "
            f"{guardadas} guardada(s) para o resumo das {HORA_RESUMO}.", parse_mode=ParseMode.HTML)
    return len(novas), len(para_enviar) + total_extras, stats, len(vagas)


def linha_valida(r) -> bool:
    """Vaga guardada no banco ainda vale? (regras atuais de nota, nível, local, inglês, contrato…)"""
    a = json.loads(r["analise"] or "{}")
    sen = a.get("senioridade")
    corte = EXTRAS[sen] if sen in EXTRAS and sen != NIVEL else CFG["notas"]["resumo_diario"]
    return r["nota"] >= corte and vaga_valida(Vaga(**json.loads(r["dados"])))


def vaga_valida(v: Vaga) -> bool:
    """Suas regras (config.yaml): local, exterior, inglês, contrato e vagas afirmativas."""
    if v.extra.get("exterior"):
        if not LOCAL.get("aceitar_exterior") or not amigos.exterior_ok(v):
            return False
    if extrair.ingles_acima(v.descricao):
        return False
    if extrair.contrato_recusado(v):
        return False
    if amigos.eh_afirmativa_barrada(v, PERFIL.get("afirmativas")):
        return False
    return v.extra.get("exterior") or local_aceito(v)


MAX_RESUMO = 8  # vagas completas no resumo; o resto vai numa lista curta


async def resumo_diario(ctx: ContextTypes.DEFAULT_TYPE):
    rows = db.por_status("resumo")  # já vem da maior para a menor nota
    validas = []
    for r in rows:  # confere de novo (vagas guardadas antes das regras novas)
        if linha_valida(r):
            validas.append(r)
        else:
            db.status(r["id"], "descartada")
    if not validas:
        return
    top, resto = validas[:MAX_RESUMO], validas[MAX_RESUMO:]
    await ctx.bot.send_message(CHAT_ID, f"🟡 <b>Resumo diário ({HORA_RESUMO})</b>\n{len(validas)} vaga(s) entre "
                               f"{CFG['notas']['resumo_diario']}% e {CFG['notas']['imediato'] - 1}%"
                               f" — as {len(top)} melhores completas" + (", o resto em lista no fim." if resto else "."),
                               parse_mode=ParseMode.HTML)
    for r in top:
        db.status(r["id"], "enviada")
        await enviar_vaga(ctx.bot, rowid(r["id"]))
    if resto:
        linhas = []
        for r in resto:
            d = json.loads(r["dados"])
            linhas.append(f"{emoji(r['nota'])} {r['nota']}% · <a href=\"{e(d['url'])}\">{e(d['titulo'][:60])}</a>"
                          f" – {e(d['empresa'][:30])}")
            db.status(r["id"], "enviada")
        await ctx.bot.send_message(CHAT_ID, "📃 <b>Outras vagas do resumo</b>\n" + "\n".join(linhas)[:3900],
                                   parse_mode=ParseMode.HTML, disable_web_page_preview=True)


# ---------------------------------------------------------------- amigos (dev estágio/júnior)
def msg_amigos(v: Vaga) -> str:
    st = amigos.stack(v)
    bandeira = "🌍 " if v.extra.get("exterior") else ""
    linhas = [
        f"{bandeira}🎓 <b>{amigos.nivel(v)}</b> · via {v.fonte}", "",
        f"💻 <b>{e(v.titulo)}</b>",
        f"🏢 {e(v.empresa)}",
        f"📍 {e(v.modelo.capitalize())} · {e(v.local)}",
    ]
    if st:
        linhas.append("🧰 " + e(", ".join(st)))
    linhas += [""] + extrair.bloco_html(extrair.resumo(v), e)
    return "\n".join(linhas)[:4000]


async def postar_amigos(bot, grupo, vagas, titulo):
    agora = dt.datetime.now(TZ).strftime("%H:%M")
    await bot.send_message(int(grupo), f"{titulo} ({agora}): {len(vagas)}", parse_mode=ParseMode.HTML)
    falhas = 0
    for v in vagas:
        link = url_segura(v.url)
        texto = msg_amigos(v) + ("" if link else "\n\n🔗 Link indisponível — procure pelo cargo e empresa.")
        botao = InlineKeyboardMarkup([[Btn("🔗 Ver vaga e se candidatar", url=link)]]) if link else None
        try:
            await bot.send_message(int(grupo), texto, parse_mode=ParseMode.HTML,
                                   disable_web_page_preview=True, reply_markup=botao)
            db.status(v.id, "amigos")  # só marca como enviada depois de postar
        except Exception as ex:  # uma vaga com problema não trava as outras
            falhas += 1
            log.warning("Falha ao postar %s (%s): %s", v.id, v.url, ex)
        await asyncio.sleep(1.5)  # evita limite de mensagens do Telegram em grupos
    if falhas:
        await bot.send_message(CHAT_ID, f"⚠️ {falhas} vaga(s) não puderam ser postadas no grupo (veja os logs).")


async def gringas_amigos(ctx: ContextTypes.DEFAULT_TYPE):
    """Envia de uma vez, no horário próprio, as vagas do exterior guardadas."""
    grupo = db.ajuste("grupo_amigos")
    rows = db.por_status("amigos_exterior")
    if not grupo or not rows:
        return 0
    vagas, vistas = [], []
    for r in rows:  # confere de novo (guardadas antes das regras) e tira repetidas
        v = Vaga(**json.loads(r["dados"]))
        if db.repetida(v, vistas) or not amigos.exterior_ok(v):
            db.status(r["id"], "amigos_descartada")
            continue
        vistas.append((v.empresa, v.titulo))
        vagas.append(v)
    rows = [r for r in rows if r["id"] in {v.id for v in vagas}]
    if not vagas:
        return 0
    await postar_amigos(ctx.bot, grupo, vagas, "🌍 <b>Vagas no exterior / remotas internacionais</b>")
    for r in rows:
        db.status(r["id"], "amigos")
    return len(vagas)


async def _buscar_amigos(ctx: ContextTypes.DEFAULT_TYPE, auto: bool = True):
    grupo = db.ajuste("grupo_amigos")
    if not grupo:
        return 0, {}
    stats = {}
    vagas = await asyncio.to_thread(coletar, CFG, [], stats, amigos.PALAVRAS, amigos.FILTRO,
                                    (amigos.PALAVRAS_EXTERIOR or ["junior developer"])[0],
                                    True, amigos.PALAVRAS_EXTERIOR, amigos.NIVEL,
                                    conhecidos=db.ids("amigos:"))
    brasil, exterior, vistas = [], 0, []
    for v in vagas:
        v.id = f"amigos:{v.id}"
        if not amigos.eh_vaga(v) or db.repetida(v, vistas) or db.existe(v.id) or db.ja_vista(v, "amigos:"):
            continue
        vistas.append((v.empresa, v.titulo))
        if v.extra.get("exterior"):
            if amigos.exterior_ok(v):
                db.salvar(v, {}, 0, "amigos_exterior")  # vai no lote do horário das gringas
                exterior += 1
            else:
                db.salvar(v, {}, 0, "amigos_descartada")  # presencial/híbrido ou exige mudança/visto
        elif local_aceito(v):
            db.salvar(v, {}, 0, "amigos_pendente")
            brasil.append(v)
    # vagas que falharam numa rodada anterior tentam de novo
    ja = {v.id for v in brasil}
    brasil += [Vaga(**json.loads(r["dados"])) for r in db.por_status("amigos_pendente") if r["id"] not in ja]
    if brasil:
        await postar_amigos(ctx.bot, grupo, brasil, f"🇧🇷 <b>Novas {e(GRUPO.get('titulo', 'vagas'))}</b>")
    stats["Exterior (guardadas p/ o lote)"] = {"ok": exterior, "erro": None}
    if auto:  # relatório só para você, no privado
        agora = dt.datetime.now(TZ).strftime("%H:%M")
        await ctx.bot.send_message(CHAT_ID, f"👥 Busca do grupo ({agora}): {len(brasil)} vaga(s) do Brasil postada(s)"
                                   f", {exterior} do exterior guardada(s) para as {GRUPO.get('horario_exterior', '12:00')}.")
    return len(brasil), stats


async def cmd_grupo(update: Update, ctx):
    """Use dentro do grupo: passa a postar as vagas lá."""
    if update.effective_user.id != CHAT_ID:
        return
    if not GRUPO.get("ativo"):
        return await update.message.reply_text("O modo grupo está desligado. Ative em config.yaml (grupo: ativo: true).")
    if update.effective_chat.type == "private":
        return await update.message.reply_text("Mande /grupo dentro do grupo onde as vagas devem ser postadas.")
    db.ajuste("grupo_amigos", update.effective_chat.id)
    await update.message.reply_text(
        f"✅ Pronto! Todo dia às {' e às '.join(GRUPO.get('horarios_busca', []))} vou postar aqui "
        f"{GRUPO.get('titulo', 'vagas')}: remoto no Brasil ou híbrido/presencial em {LOCAL.get('cidade', '')}. "
        "Buscando as primeiras agora…")
    res = await buscar_amigos(ctx, auto=False)
    novas = res[0] if res else 0
    if not novas:
        await update.message.reply_text("Nenhuma vaga nova agora — aviso quando aparecer.")


async def cmd_gringas(update: Update, ctx):
    if update.effective_user.id != CHAT_ID:
        return
    n = await gringas_amigos(ctx)
    await update.message.reply_text(f"🌍 Mandei {n} vaga(s) do exterior no grupo." if n
                                    else "Nenhuma vaga do exterior guardada agora.")


async def cmd_saigrupo(update: Update, ctx):
    if update.effective_user.id != CHAT_ID:
        return
    db.ajuste("grupo_amigos", "")
    await update.message.reply_text("⏸️ Parei de postar vagas no grupo.")


async def cmd_buscaramigos(update: Update, ctx):
    if update.effective_user.id != CHAT_ID:
        return
    if not db.ajuste("grupo_amigos"):
        return await update.message.reply_text("Nenhum grupo configurado. Mande /grupo dentro do grupo.")
    if TRAVA_GRUPO.locked():
        return await update.message.reply_text("⏳ Já tem uma busca do grupo rodando — aviso quando terminar.")
    await update.message.reply_text("🔎 Buscando vagas para o grupo em segundo plano…")

    async def tarefa():
        try:
            res = await buscar_amigos(ctx, auto=False)
            if res is None:
                return
            novas, stats = res
            fontes = "\n".join(f"• {f}: {x['ok']} · {x.get('seg', 0):.0f}s" + (f" ⚠️ {x['erro']}" if x["erro"] else "")
                                for f, x in stats.items())
            await ctx.bot.send_message(CHAT_ID, f"✅ Postei {novas} vaga(s) nova(s) no grupo.\n\nPor fonte:\n{fontes}"[:4000])
        except Exception as ex:
            log.exception("busca do grupo falhou")
            await ctx.bot.send_message(CHAT_ID, f"⚠️ A busca do grupo deu erro: {type(ex).__name__}: {str(ex)[:300]}")
    ctx.application.create_task(tarefa())


# ---------------------------------------------------------------- buscas sem travar o bot
TRAVA_BUSCA, TRAVA_GRUPO = asyncio.Lock(), asyncio.Lock()


async def buscar(ctx, auto: bool = True):
    """Uma busca por vez; se já tem uma rodando, não começa outra."""
    if TRAVA_BUSCA.locked():
        return None
    async with TRAVA_BUSCA:
        fontes.PARAR.clear()
        return await _buscar(ctx, auto)


async def buscar_amigos(ctx, auto: bool = True):
    if TRAVA_GRUPO.locked():
        return None
    async with TRAVA_GRUPO:
        fontes.PARAR.clear()
        return await _buscar_amigos(ctx, auto)


async def cmd_parar(update: Update, ctx):
    """Interrompe as buscas em andamento (elas param na próxima fonte, em segundos)."""
    if update.effective_chat.id != CHAT_ID:
        return
    if not (TRAVA_BUSCA.locked() or TRAVA_GRUPO.locked()):
        return await update.message.reply_text("Nenhuma busca rodando agora.")
    fontes.PARAR.set()
    await update.message.reply_text("🛑 Parando as buscas em andamento… (as vagas já analisadas ficam salvas)")


# ---------------------------------------------------------------- botões
async def clique(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    acao, rid = q.data.split(":")
    r = por_rowid(int(rid))
    v, a = json.loads(r["dados"]), json.loads(r["analise"])

    if acao == "ign":
        db.status(r["id"], "ignorada")
        await q.edit_message_reply_markup(None)
        conf = await q.message.reply_text(
            "❌ Vaga ignorada — ela não volta mais, nem republicada ou vinda de outro site.",
            reply_markup=InlineKeyboardMarkup([[Btn(f"🚫 Não mostrar mais vagas da {v['empresa'][:30]}",
                                                    callback_data=f"blq:{rid}")]]))
        db.marcar_lixo(q.message.chat_id, q.message.message_id, conf.message_id)
        return

    if acao == "blq":
        db.bloquear(v["empresa"])
        await q.edit_message_reply_markup(None)
        conf = await q.message.reply_text(f"🚫 {v['empresa']} bloqueada. Para desfazer: /desbloquear {v['empresa']}")
        db.marcar_lixo(q.message.chat_id, conf.message_id)
        return

    if acao == "cand":
        db.status(r["id"], "candidatada")
        await q.edit_message_reply_markup(None)
        await q.message.reply_text(f"✅ Candidatura registrada (#{rid}).")
        return

    if acao == "sal":
        await q.message.reply_text(**salario_msg(v, a))
        return

    if acao == "cl":
        txt = analise.prompt_claude(v, a)
        await q.message.reply_text(
            "📋 Copie o texto abaixo e cole no Claude (ou outra IA) para gerar o CV ajustado, "
            "a pretensão salarial e a mensagem de apresentação:")
        await q.message.reply_text(f"<pre>{e(txt)}</pre>"[:4096], parse_mode=ParseMode.HTML)


# ---------------------------------------------------------------- comandos
def so_dona(f):
    async def w(update: Update, ctx):
        if update.effective_chat.id != CHAT_ID:
            return
        return await f(update, ctx)
    return w


@so_dona
async def start(update: Update, ctx):
    await update.message.reply_text(ajuda_dona(), parse_mode=ParseMode.HTML)


def ajuda_grupo() -> str:
    return f"""👋 <b>Bot de {e(GRUPO.get('titulo', 'vagas'))}</b>

Eu procuro vagas e posto aqui sozinho. Ninguém precisa fazer nada, é só acompanhar 😉

📍 <b>Que vagas chegam</b>
🇧🇷 <b>Brasil</b>: remotas, ou híbridas/presenciais em {e(LOCAL.get('cidade', ''))} e região — às {' e '.join(GRUPO.get('horarios_busca', []))}
🌍 <b>Exterior</b>: só vagas 100% remotas (sem mudar de país nem visto), todas juntas às {GRUPO.get('horario_exterior', '12:00')}

📋 <b>Em cada vaga</b>: cargo, empresa, local, tecnologias, requisitos, inglês, contratação, bolsa/salário e benefícios (quando informados) e o botão <b>Ver vaga e se candidatar</b>.

⚠️ Leio as vagas automaticamente: confira os detalhes no link antes de se candidatar.

/ajuda – mostra esta mensagem
<i>Quem configurou o bot usa /grupo (ativa) e /saigrupo (desativa).</i>

Boa sorte! 🚀"""


def ajuda_dona() -> str:
    extras = " · ".join(f"{n} só {c}%+ (bloco separado)" for n, c in EXTRAS.items())
    grupo_txt = ("\n   /buscar grupo – busca vagas para o grupo\n   /buscar gringas – posta já as vagas do exterior no grupo"
                 if GRUPO.get("ativo") else "")
    return f"""👋 <b>Oi, {e(PERFIL.get('nome', ''))}! Comandos:</b>

/buscar – busca suas vagas agora{grupo_txt}
/vagas – vagas boas abertas + suas candidaturas
/empresas – empresas da InHire acompanhadas
   /empresas add nome-ou-link · /empresas rm nome
   /empresas bloqueadas · /empresas desbloquear nome
/limpar – apaga do chat as vagas ignoradas
/parar – interrompe uma busca em andamento
/ajuda – esta mensagem

🔘 <b>Botões em cada vaga</b>: 📋 Texto p/ IA · 💰 Pesquisar salário · 🔗 Ver vaga · ✅ Me candidatei · ❌ Ignorar (e opção de bloquear a empresa)

📏 <b>Regras</b> (config.yaml): {e(NIVEL)} {CFG['notas']['imediato']}%+ na hora e {CFG['notas']['resumo_diario']}–{CFG['notas']['imediato'] - 1}% no resumo{' · ' + e(extras) if extras else ''} · contratos: {e(', '.join(PERFIL.get('contratos') or ['qualquer']))} · inglês até {e(str(PERFIL.get('ingles', '')))} · remoto ou {e(LOCAL.get('cidade', ''))} · vaga candidatada/ignorada nunca volta

⏰ <b>Horários</b>: busca às {' e '.join(CFG.get('horarios_busca', []))} · resumo às {HORA_RESUMO}{' · ⏸️ PAUSADO' if CFG.get('pausar') else ''}"""


# ---------------------------------------------------------------- comandos agrupados (menu enxuto)
async def cmd_buscar_menu(update: Update, ctx):
    """/buscar · /buscar grupo · /buscar gringas"""
    sub = (ctx.args[0].lower() if ctx.args else "")
    ctx.args = ctx.args[1:]
    if sub in ("grupo", "amigos"):
        return await cmd_buscaramigos(update, ctx)
    if sub in ("gringas", "exterior"):
        return await cmd_gringas(update, ctx)
    return await cmd_buscar(update, ctx)


async def cmd_vagas_menu(update: Update, ctx):
    """/vagas mostra as vagas abertas e, logo abaixo, suas candidaturas."""
    await cmd_vagas(update, ctx)
    await cmd_candidaturas(update, ctx)


async def cmd_empresas_menu(update: Update, ctx):
    """/empresas · /empresas add X · /empresas rm X · /empresas bloqueadas · /empresas desbloquear X"""
    sub = (ctx.args[0].lower() if ctx.args else "")
    ctx.args = ctx.args[1:]
    if sub in ("add", "adicionar", "+"):
        return await cmd_addempresa(update, ctx)
    if sub in ("rm", "remover", "tirar", "-"):
        return await cmd_rmempresa(update, ctx)
    if sub in ("bloqueadas", "desbloquear"):
        return await cmd_desbloquear(update, ctx)
    return await cmd_empresas(update, ctx)


async def cmd_ajuda(update: Update, ctx):
    privado_dona = update.effective_chat.type == "private" and update.effective_chat.id == CHAT_ID
    await update.message.reply_text(ajuda_dona() if privado_dona else ajuda_grupo(), parse_mode=ParseMode.HTML)


async def definir_menu(app):
    """Menu de comandos do Telegram: /ajuda nos grupos, tudo no seu chat."""
    await app.bot.set_my_commands([BotCommand("ajuda", "Como o bot funciona")],
                                  scope=BotCommandScopeAllGroupChats())
    await app.bot.set_my_commands([
        BotCommand("buscar", "Buscar vagas agora"),
        BotCommand("vagas", "Vagas abertas e candidaturas"),
        BotCommand("empresas", "Empresas (InHire) e bloqueadas"),
        BotCommand("limpar", "Apagar vagas ignoradas"),
        BotCommand("parar", "Interromper busca"),
        BotCommand("ajuda", "Comandos e regras"),
    ], scope=BotCommandScopeChat(CHAT_ID))


@so_dona
async def cmd_buscar(update: Update, ctx):
    if TRAVA_BUSCA.locked():
        return await update.message.reply_text("⏳ Já tem uma busca rodando — aviso quando terminar.")
    await update.message.reply_text("🔎 Buscando vagas em segundo plano… pode levar alguns minutos. "
                                    "Enquanto isso, os outros comandos funcionam normalmente.")

    async def tarefa():
        try:
            res = await buscar(ctx, auto=False)
            if res is None:
                return
            novas, enviadas, stats, total = res
            fontes = "\n".join(f"• {f}: {s['ok']} vagas · {s.get('seg', 0):.0f}s"
                                + (f" ⚠️ erro: {s['erro']}" if s["erro"] else "")
                                + (f"\n   ⚠️ não encontradas na InHire: {', '.join(s['falhas'])}"
                                   if s.get("falhas") else "")
                                for f, s in stats.items())
            await ctx.bot.send_message(
                CHAT_ID, f"✅ Busca pronta: {total} vagas encontradas, {novas} novas analisadas, {enviadas} enviadas."
                f"\n\nPor fonte:\n{fontes}"[:4000])
        except Exception as ex:
            log.exception("busca manual falhou")
            await ctx.bot.send_message(CHAT_ID, f"⚠️ A busca deu erro: {type(ex).__name__}: {str(ex)[:300]}")
    ctx.application.create_task(tarefa())


@so_dona
async def cmd_vagas(update: Update, ctx):
    rows = [r for r in db.por_status("enviada", "resumo")
            if linha_valida(r)][:15]
    if not rows:
        return await update.message.reply_text("Nenhuma vaga aberta no momento.")
    txt = "\n".join(f"{emoji(r['nota'])} {r['nota']}% · {e(json.loads(r['dados'])['titulo'])} – "
                    f"{e(json.loads(r['dados'])['empresa'])}" for r in rows)
    await update.message.reply_text(txt, parse_mode=ParseMode.HTML)


@so_dona
async def cmd_candidaturas(update: Update, ctx):
    rows = db.por_status("candidatada", "entrevista", "proposta", "recusada")
    if not rows:
        return await update.message.reply_text("Nenhuma candidatura ainda.")
    txt = "\n".join(f"#{rowid(r['id'])} · {r['status']} · {e(json.loads(r['dados'])['titulo'])} – "
                    f"{e(json.loads(r['dados'])['empresa'])}" for r in rows)
    await update.message.reply_text(txt, parse_mode=ParseMode.HTML)


@so_dona
async def cmd_status(update: Update, ctx):
    try:
        rid, st = ctx.args[0].lstrip("#"), ctx.args[1].lower()
        db.status(por_rowid(int(rid))["id"], st)
        await update.message.reply_text(f"Atualizado: #{rid} → {st}")
    except Exception:
        await update.message.reply_text("Uso: /status <id> <entrevista|recusada|proposta>")


def nome_inhire(txt: str) -> str:
    """Aceita 'tqi', 'tqi.inhire.app/vagas/...' ou 'carreira.inhire.com.br/carreiras/tqi'."""
    import re as _re
    t = txt.strip().lower()
    m = _re.search(r"inhire\.com\.br/carreiras/([\w-]+)", t) or _re.search(r"(?:https?://)?([\w-]+)\.inhire\.app", t)
    if m:
        return m.group(1)
    return t if _re.fullmatch(r"[\w-]+", t) else ""


@so_dona
async def cmd_addempresa(update: Update, ctx):
    if not ctx.args:
        return await update.message.reply_text("Uso: /addempresa nome (o que vem antes de .inhire.app)")
    nome = nome_inhire(ctx.args[0])
    if not nome:
        return await update.message.reply_text("Não entendi o link. Exemplo: /addempresa tqi")
    db.add_inhire(nome)
    await update.message.reply_text(f"✅ {nome}.inhire.app adicionada.")


def _diag_urls():
    from urllib.parse import quote
    termo = (PERFIL.get("termos_busca") or ["vaga"])[0]
    return [
        f"https://portal.gupy.io/job-search/term={quote(termo)}",
        f"https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords={quote(termo)}&geoId=106057199&start=0",
        "https://vaguinhas.com.br/sitemap.xml",
        f"https://api.remotar.com.br/jobs?search={quote(termo.lower())}",
    ]


@so_dona
async def cmd_diag(update: Update, ctx):
    """Testa se cada site está respondendo e se o bot consegue ler as vagas."""
    import httpx
    from .fontes import UA, _achar_vagas
    await update.message.reply_text("🩺 Testando os sites…")
    linhas = []
    async with httpx.AsyncClient(headers=UA, timeout=20, follow_redirects=True) as c:
        for u in _diag_urls():
            try:
                r = await c.get(u)
                t = r.text
                if "__NEXT_DATA__" in t:
                    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', t, re.S)
                    achadas = []
                    _achar_vagas(json.loads(m.group(1)), achadas)
                    corpo = f"{len(achadas)} vagas lidas" + (f" · ex: {achadas[0].get('name')}" if achadas else "")
                elif "jobPosting:" in t:
                    corpo = f"{t.count('jobPosting:')} vagas na página"
                elif "<urlset" in t or "<sitemapindex" in t:
                    corpo = f"{t.count('<loc>')} links no sitemap"
                elif t.lstrip().startswith("{"):
                    d = r.json()
                    corpo = f"API ok · total={((d.get('meta') or {}).get('total'))}"
                    itens = d.get("data") or []
                    if itens:
                        corpo += f" · campos: {list(itens[0].keys())[:12]}"
                else:
                    corpo = " ".join(t[:140].split())
                linhas.append(f"{r.status_code} · {u.split('/')[2]}\n   {corpo}")
            except Exception as ex:
                linhas.append(f"ERRO · {u.split('/')[2]}\n   {type(ex).__name__}: {str(ex)[:100]}")
    await update.message.reply_text("\n\n".join(linhas)[:4000], disable_web_page_preview=True)


@so_dona
async def cmd_limpar(update: Update, ctx):
    """Apaga do chat as vagas ignoradas e as mensagens de confirmação."""
    itens = db.pegar_lixo()
    if not itens:
        return await update.message.reply_text("🧹 Nada para limpar.")
    apagadas = antigas = 0
    for chat_id, mid in itens:
        try:
            await ctx.bot.delete_message(chat_id, mid)
            apagadas += 1
        except Exception:
            antigas += 1  # já apagada ou antiga demais para o Telegram deixar apagar
        db.tirar_lixo(chat_id, mid)
    try:
        await update.message.delete()  # apaga o próprio /limpar
    except Exception:
        pass
    aviso = f"🧹 Limpei {apagadas} mensagem(ns) de vagas ignoradas."
    if antigas:
        aviso += f"\n{antigas} não deu para apagar (já apagadas ou com mais de 48h)."
    msg = await ctx.bot.send_message(CHAT_ID, aviso)
    await asyncio.sleep(8)
    try:
        await msg.delete()
    except Exception:
        pass


@so_dona
async def cmd_checar(update: Update, ctx):
    """Explica o que o bot acha de uma vaga do LinkedIn: já viu? nota? qual filtro barra?"""
    import httpx
    from .fontes import FILTRO_TITULO, UA, linkedin_vaga
    m = re.search(r"(\d{8,})", " ".join(ctx.args))
    if not m:
        return await update.message.reply_text("Uso: /checar https://www.linkedin.com/jobs/view/123456789")
    jid = m.group(1)
    await update.message.reply_text("🔍 Analisando a vaga…")
    with httpx.Client(headers=UA, timeout=20, follow_redirects=True) as c:
        v = await asyncio.to_thread(linkedin_vaga, c, jid)
    if not v or not v.titulo:
        return await update.message.reply_text("Não consegui abrir essa vaga no LinkedIn (pode ter sido fechada).")
    linhas = [f"💼 <b>{e(v.titulo)}</b>", f"🏢 {e(v.empresa)}", f"📍 {e(v.local)} · modelo lido: {e(v.modelo)}", ""]
    r = db.pegar(v.id)
    if r:
        linhas.append(f"🗂️ Já estava no bot: status <b>{e(r['status'])}</b>, nota {r['nota']}%")
    else:
        linhas.append("🗂️ O bot ainda <b>não tinha encontrado</b> essa vaga nas buscas.")
    a = analise.avaliar(v)
    linhas.append(f"📊 Nota hoje: <b>{a['nota']}%</b> · senioridade: {e(a.get('senioridade', ''))}")
    motivos = []
    if not FILTRO_TITULO.search(v.titulo):
        motivos.append("o título não tem nenhuma das suas palavras_titulo")
    if v.extra.get("exterior") and not LOCAL.get("aceitar_exterior"):
        motivos.append("local parece fora do Brasil")
    if amigos.eh_afirmativa_barrada(v, PERFIL.get("afirmativas")):
        motivos.append("vaga afirmativa exclusiva para outro público")
    if extrair.contrato_recusado(v):
        motivos.append(f"contrato fora dos aceitos ({extrair.contratacao(v.descricao, v.titulo)})")
    if extrair.ingles_acima(v.descricao):
        motivos.append(f"exige inglês acima do seu ({extrair.ingles(v.descricao)})")
    if not v.extra.get("exterior") and not local_aceito(v):
        motivos.append(f"modelo '{v.modelo}' fora da sua cidade/região")
    if db.bloqueada(v.empresa):
        motivos.append("empresa bloqueada por você")
    sen = a.get("senioridade")
    corte = EXTRAS[sen] if sen in EXTRAS and sen != NIVEL else CFG["notas"]["resumo_diario"]
    if a["nota"] < corte:
        motivos.append(f"nota abaixo do corte ({corte}%)")
    if a["nota"] == 0 and sen not in (NIVEL, "não informada") and sen not in EXTRAS:
        motivos.append(f"nível {sen} fora do que você procura")
    linhas += ["", "🚦 <b>Barrada por:</b> " + "; ".join(motivos) if motivos else "", ""]
    if not motivos:
        linhas.append("✅ Passa em todos os filtros — se não chegou, a busca não a encontrou.")
    if a.get("lacunas"):
        linhas.append("⚠️ Lacunas: " + e(", ".join(a["lacunas"])))
    await update.message.reply_text("\n".join(x for x in linhas if x is not None)[:4000], parse_mode=ParseMode.HTML)


@so_dona
async def cmd_desbloquear(update: Update, ctx):
    if not ctx.args:
        lista = db.bloqueadas()
        return await update.message.reply_text(
            ("🚫 Empresas bloqueadas:\n" + "\n".join(lista) + "\n\nUse /desbloquear nome") if lista
            else "Nenhuma empresa bloqueada.")
    nome = " ".join(ctx.args)
    db.desbloquear(nome)
    await update.message.reply_text(f"✅ {nome} desbloqueada.")


@so_dona
async def cmd_rmempresa(update: Update, ctx):
    if not ctx.args:
        return await update.message.reply_text("Uso: /rmempresa nome")
    db.rm_inhire(ctx.args[0].lower())
    await update.message.reply_text(f"🗑️ {ctx.args[0]} removida.")


@so_dona
async def cmd_empresas(update: Update, ctx):
    lista = db.empresas_inhire(CFG.get("inhire_empresas") or [])
    await update.message.reply_text("\n".join(lista) or "Nenhuma empresa InHire ainda. Use /addempresa nome")


from telegram.error import NetworkError, RetryAfter, TimedOut
from telegram.ext import ExtBot
from telegram.request import HTTPXRequest


class BotComRetry(ExtBot):
    """Se a conexão com o Telegram falhar por um instante, tenta de novo em vez de perder a mensagem."""
    async def send_message(self, *args, **kwargs):
        for tentativa in range(4):
            try:
                return await super().send_message(*args, **kwargs)
            except RetryAfter as ex:
                await asyncio.sleep(float(getattr(ex, "retry_after", 5)) + 1)
            except (TimedOut, NetworkError) as ex:
                if tentativa == 3:
                    raise
                log.warning("Telegram instável (%s); tentando de novo", ex)
                await asyncio.sleep(5 * (tentativa + 1))
        return await super().send_message(*args, **kwargs)


def seguro(f, nome):
    """Se uma tarefa automática der erro, avisa você no Telegram em vez de falhar calada."""
    async def w(ctx):
        try:
            try:
                await f(ctx)
            except (NetworkError, TimedOut) as ex:  # internet do servidor oscilou: espera e tenta uma vez
                log.warning("Tarefa %s: rede instável (%s); nova tentativa em 2 min", nome, ex)
                await asyncio.sleep(120)
                await f(ctx)
        except Exception as ex:
            log.exception("Tarefa %s falhou", nome)
            try:
                await ctx.bot.send_message(CHAT_ID, f"⚠️ A tarefa automática “{nome}” deu erro: "
                                           f"{type(ex).__name__}: {str(ex)[:300]}")
            except Exception:
                pass
    return w


def main():
    req = HTTPXRequest(connect_timeout=20, read_timeout=30, write_timeout=30, pool_timeout=20)
    bot_ = BotComRetry(token=TOKEN, request=req)
    app = Application.builder().bot(bot_).post_init(definir_menu).concurrent_updates(True).build()
    for nome, f in [("start", start), ("buscar", cmd_buscar_menu), ("vagas", cmd_vagas_menu),
                    ("candidaturas", cmd_candidaturas), ("status", cmd_status),
                    ("addempresa", cmd_addempresa), ("rmempresa", cmd_rmempresa), ("empresas", cmd_empresas_menu), ("diag", cmd_diag), ("grupo", cmd_grupo), ("saigrupo", cmd_saigrupo),
                    ("buscaramigos", cmd_buscaramigos), ("gringas", cmd_gringas),
                    ("ajuda", cmd_ajuda), ("help", cmd_ajuda),
                    ("desbloquear", cmd_desbloquear), ("bloqueadas", cmd_desbloquear),
                    ("limpar", cmd_limpar), ("checar", cmd_checar),
                    ("parar", cmd_parar)]:
        app.add_handler(CommandHandler(nome, f))
    app.add_handler(CallbackQueryHandler(clique))

    jq = app.job_queue
    def hora(txt):
        hh, mm = map(int, str(txt).split(":"))
        return dt.time(hh, mm, tzinfo=TZ)

    if not CFG.get("pausar"):
        for h in CFG.get("horarios_busca", []):
            jq.run_daily(seguro(buscar, "busca"), time=hora(h))
        jq.run_daily(seguro(resumo_diario, "resumo diário"), time=hora(HORA_RESUMO))
    if GRUPO.get("ativo"):
        for h in GRUPO.get("horarios_busca", []):
            jq.run_daily(seguro(buscar_amigos, "busca do grupo"), time=hora(h))
        jq.run_daily(seguro(gringas_amigos, "vagas do exterior"), time=hora(GRUPO.get("horario_exterior", "12:00")))
    # ao reiniciar, descarta comandos antigos acumulados (evita rodar uma fila de buscas velhas)
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
