import json
import sqlite3
import os

DB = os.environ.get("JOBBOT_DB", "jobbot.db")


def con():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.executescript("""
    CREATE TABLE IF NOT EXISTS vagas(
        id TEXT PRIMARY KEY, dados TEXT, analise TEXT, nota INTEGER,
        status TEXT DEFAULT 'nova', criada TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS inhire(empresa TEXT PRIMARY KEY);
    DELETE FROM inhire WHERE empresa='inhire';
    CREATE TABLE IF NOT EXISTS ajustes(chave TEXT PRIMARY KEY, valor TEXT);
    CREATE TABLE IF NOT EXISTS bloqueadas(empresa TEXT PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS lixo(chat_id INTEGER, message_id INTEGER, PRIMARY KEY(chat_id, message_id));
    """)
    return c


def existe(vid):
    with con() as c:
        return c.execute("SELECT 1 FROM vagas WHERE id=?", (vid,)).fetchone() is not None


def salvar(vaga, analise, nota, status):
    with con() as c:
        c.execute("INSERT OR REPLACE INTO vagas(id,dados,analise,nota,status) VALUES(?,?,?,?,?)",
                  (vaga.id, json.dumps(vaga.__dict__, ensure_ascii=False),
                   json.dumps(analise, ensure_ascii=False), nota, status))


def pegar(vid):
    with con() as c:
        return c.execute("SELECT * FROM vagas WHERE id=?", (vid,)).fetchone()


def status(vid, st):
    with con() as c:
        c.execute("UPDATE vagas SET status=? WHERE id=?", (st, vid))


def por_status(*sts):
    with con() as c:
        q = ",".join("?" * len(sts))
        return c.execute(f"SELECT * FROM vagas WHERE status IN ({q}) ORDER BY nota DESC", sts).fetchall()


def empresas_inhire(padrao):
    with con() as c:
        for e in padrao:
            c.execute("INSERT OR IGNORE INTO inhire VALUES(?)", (e,))
        return [r[0] for r in c.execute("SELECT empresa FROM inhire")]


def rm_inhire(e):
    with con() as c:
        c.execute("DELETE FROM inhire WHERE empresa=?", (e,))


def add_inhire(e):
    with con() as c:
        c.execute("INSERT OR IGNORE INTO inhire VALUES(?)", (e,))


def ajuste(chave, valor=None):
    with con() as c:
        if valor is not None:
            c.execute("INSERT OR REPLACE INTO ajustes VALUES(?,?)", (chave, str(valor)))
        r = c.execute("SELECT valor FROM ajustes WHERE chave=?", (chave,)).fetchone()
        return r[0] if r else None


def _norm(txt):
    import re
    import unicodedata
    t = unicodedata.normalize("NFKD", (txt or "").lower()).encode("ascii", "ignore").decode()
    t = re.sub(r"\(.*?\)|\[.*?\]", " ", t)                   # tira "(remoto)", "[vaga 123]"
    t = re.sub(r"\b(vaga|remoto|remote|hibrido|presencial|home office|clt|pj|i{1,3})\b", " ", t)
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


SUFIXOS_EMPRESA = {"tecnologia", "tecnologias", "tech", "technology", "technologies", "ltda", "sa", "s", "a",
                   "me", "eireli", "group", "grupo", "brasil", "brazil", "do", "da", "de", "inc", "llc",
                   "solutions", "solucoes", "consultoria", "consulting", "digital", "software", "sistemas",
                   "servicos", "informatica", "it", "ti", "holding", "co", "company", "labs", "io", "app", "br",
                   "inhire", "gupy", "careers", "carreiras", "vagas", "jobs"}
SINONIMOS = {"sr": "senior", "pl": "pleno", "jr": "junior", "mid": "pleno", "qualidade": "qa",
             "quality": "qa", "assurance": "", "analyst": "analista", "engineer": "engenheiro",
             "engenheira": "engenheiro", "tester": "testes", "teste": "testes", "test": "testes",
             "developer": "desenvolvedor", "dev": "desenvolvedor", "desenvolvedora": "desenvolvedor",
             "frontend": "front", "backend": "back", "end": ""}
PALAVRAS_VAZIAS = {"de", "da", "do", "das", "dos", "em", "para", "pra", "a", "o", "e", "and", "of", "the", "com",
                   "pessoa", "profissional", "vaga", "oportunidade", "hibrido", "presencial", "remoto",
                   "remote", "home", "office", "brasil", "brazil", "clt", "pj", "100", "i", "ii", "iii"}


def chave_empresa(emp):
    """'TQI Tecnologia Ltda', 'tqi' e 'TQI' viram a mesma chave: 'tqi'."""
    toks = [t for t in _norm(emp).split() if t not in SUFIXOS_EMPRESA]
    return "".join(toks)


def tokens_cargo(tit):
    toks = set()
    for t in _norm(tit).split():
        t = SINONIMOS.get(t, t)
        if t and t not in PALAVRAS_VAZIAS:
            toks.add(t)
    return toks


def mesma_vaga(emp1, tit1, emp2, tit2):
    """Mesma vaga em fontes diferentes, mesmo escrita de outro jeito."""
    e1, e2 = chave_empresa(emp1), chave_empresa(emp2)
    t1, t2 = tokens_cargo(tit1), tokens_cargo(tit2)
    if not t1 or not t2:
        return False
    if e1 and e2:
        mesma_empresa = e1 == e2 or (min(len(e1), len(e2)) >= 3 and (e1.startswith(e2) or e2.startswith(e1)))
        if not mesma_empresa:
            return False
    elif t1 != t2:  # empresa desconhecida em um dos lados: só se o cargo for idêntico
        return False
    if t1 == t2:
        return True
    menor, maior = (t1, t2) if len(t1) <= len(t2) else (t2, t1)
    if len(menor) >= 2 and menor <= maior and len(maior) - len(menor) <= 1:
        return True  # "QA Sênior" x "Analista de QA Sênior"
    return len(t1 & t2) / len(t1 | t2) >= 0.8


def ja_vista(vaga, prefixo=""):
    """Mesma vaga com outro código (republicada ou em outra fonte): mesma empresa + mesmo cargo."""
    import json
    with con() as c:
        for (dados,) in c.execute("SELECT dados FROM vagas WHERE id LIKE ?", (prefixo + "%",)):
            d = json.loads(dados)
            if mesma_vaga(vaga.empresa, vaga.titulo, d.get("empresa"), d.get("titulo")):
                return True
    return False


def repetida(vaga, vistas):
    """Já apareceu nesta mesma busca (vinda de outra fonte)?"""
    return any(mesma_vaga(vaga.empresa, vaga.titulo, e, t) for e, t in vistas)


def bloquear(empresa):
    with con() as c:
        c.execute("INSERT OR IGNORE INTO bloqueadas VALUES(?)", (_norm(empresa),))


def desbloquear(empresa):
    with con() as c:
        c.execute("DELETE FROM bloqueadas WHERE empresa=?", (_norm(empresa),))


def bloqueada(empresa):
    with con() as c:
        return c.execute("SELECT 1 FROM bloqueadas WHERE empresa=?", (_norm(empresa),)).fetchone() is not None


def bloqueadas():
    with con() as c:
        return [r[0] for r in c.execute("SELECT empresa FROM bloqueadas ORDER BY empresa")]


def marcar_lixo(chat_id, *message_ids):
    """Mensagens que o /limpar deve apagar (vaga ignorada + confirmações)."""
    with con() as c:
        for m in message_ids:
            c.execute("INSERT OR IGNORE INTO lixo VALUES(?,?)", (chat_id, m))


def pegar_lixo():
    with con() as c:
        return c.execute("SELECT chat_id, message_id FROM lixo").fetchall()


def tirar_lixo(chat_id, message_id):
    with con() as c:
        c.execute("DELETE FROM lixo WHERE chat_id=? AND message_id=?", (chat_id, message_id))


def ids(prefixo=""):
    """Códigos já vistos (sem o prefixo), para as fontes não abrirem de novo."""
    with con() as c:
        return {r[0][len(prefixo):] for r in c.execute("SELECT id FROM vagas WHERE id LIKE ?", (prefixo + "%",))}


def inhire_ativas(todas):
    """Pula empresas da InHire que falharam 3x seguidas (tenta de novo 1x por semana)."""
    import datetime as _dt
    import json as _j
    reg = _j.loads(ajuste("inhire_falhas") or "{}")
    hoje = _dt.date.today()
    out = []
    for e in todas:
        r = reg.get(e)
        if r and r["n"] >= 3 and (hoje - _dt.date.fromisoformat(r["dia"])).days < 7:
            continue
        out.append(e)
    return out


def inhire_resultado(tentadas, falhas):
    import datetime as _dt
    import json as _j
    reg = _j.loads(ajuste("inhire_falhas") or "{}")
    hoje = _dt.date.today().isoformat()
    for e in tentadas:
        if e in falhas:
            r = reg.get(e, {"n": 0, "dia": hoje})
            reg[e] = {"n": r["n"] + 1, "dia": hoje}
        else:
            reg.pop(e, None)
    ajuste("inhire_falhas", _j.dumps(reg))
