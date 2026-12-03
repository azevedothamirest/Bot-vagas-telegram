"""Extrai das descrições: requisitos, nível de inglês, contratação, benefícios e outros detalhes.

Tudo por regras simples (sem IA). Se a vaga não informar, o campo fica vazio.
"""
import re

SECAO_REQ = re.compile(
    r"^\W*(requisitos|requirements|qualifica[çc][õo]es|o que (voc[eê] precisa|esperamos|buscamos|procuramos)|"
    r"what (you('ll)? need|we('re)? looking for|you bring)|must[- ]have|pr[ée]-?requisitos|"
    r"conhecimentos|qualifications|skills|perfil|who you are)\b", re.I)
SECAO_BEN = re.compile(r"^\W*(benef[íi]cios|benefits|perks|o que oferecemos|what we offer|vantagens)\b", re.I)
SECAO_FIM = re.compile(
    r"^\W*(benef[íi]cios|benefits|perks|responsabilidades|responsibilities|atividades|sobre (n[óo]s|a empresa)|"
    r"about (us|the company)|diferenciais|nice to have|desej[áa]vel|etapas|processo seletivo|"
    r"local de trabalho|informa[çc][õo]es adicionais|o que oferecemos|what we offer)\b", re.I)

BENEFICIOS = [
    (r"refei[çc][ãa]o|\bvr\b|meal voucher", "VR"),
    (r"vale[- ]?alimenta[çc][ãa]o|\bva\b", "VA"),
    (r"flash|caju|swile|alelo|ifood benef[íi]cios|cart[ãa]o (multi)?benef[íi]cio", "cartão benefícios"),
    (r"plano de sa[úu]de(?! pet)|assist[êe]ncia m[ée]dica|conv[êe]nio m[ée]dico|health (insurance|plan)",
     "plano de saúde"),
    (r"aux[íi]lio creche|creche", "auxílio creche"),
    (r"sa[úu]de pet|plano pet|guapeco|pet", "plano pet"),
    (r"odontol[óo]gic|dental", "odontológico"),
    (r"gympass|wellhub|totalpass|academia|gym", "Wellhub/academia"),
    (r"seguro de vida|life insurance", "seguro de vida"),
    (r"aux[íi]lio home ?office|home ?office (allowance|stipend)|ajuda de custo", "auxílio home office"),
    (r"\bplr\b|participa[çc][ãa]o nos lucros|profit sharing", "PLR"),
    (r"b[ôo]nus|bonus", "bônus"),
    (r"day ?off|folga no anivers[áa]rio|birthday off", "day off"),
    (r"aux[íi]lio (educa[çc][ãa]o|creche)|educa[çc][ãa]o|cursos|udemy|alura|education", "educação/cursos"),
    (r"vale[- ]?transporte|\bvt\b|transport", "VT"),
    (r"stock options?|a[çc][õo]es da empresa|equity", "ações/equity"),
    (r"hor[áa]rio flex[íi]vel|flexible hours", "horário flexível"),
    (r"terapia|psic[óo]log|sa[úu]de mental|mental health|bem[- ]estar|wellz|zenklub", "saúde mental/bem-estar"),
    (r"recesso remunerado|f[ée]rias remuneradas|paid time off|\bpto\b", "recesso/férias pagas"),
]

INGLES = re.compile(r"(ingl[eê]s|english)", re.I)
NIVEIS = [
    (r"fluente|fluent|fluency|nativ|c2", "fluente"),
    (r"avan[çc]ad|advanced|c1|proficien", "avançado"),
    (r"intermedi[áa]ri|intermediate|conversa[çc]|b1|b2", "intermediário"),
    (r"b[áa]sic|basic|t[ée]cnico|leitura|reading|a2", "básico/técnico"),
]

DINHEIRO = re.compile(r"(R\$|US\$|USD|\$|€|EUR)\s?\d[\d.,]*(\s?(mil|k))?"
                      r"(\s?(a|-|até|–|to)\s?(R\$|US\$|USD|\$|€)?\s?\d[\d.,]*(\s?(mil|k))?)?", re.I)

PALAVRAS_EN = re.compile(r"\b(the|and|you|with|our|will|experience|team|we are|looking for)\b", re.I)


def _linhas(desc: str) -> list[str]:
    return [l.strip(" •-*·–\t") for l in re.split(r"[\n\r]+|(?<=[.;])\s+(?=[A-ZÁÉÍÓÚ•])", desc or "") if l.strip()]


INTRO = re.compile(r"^\W*(buscamos|procuramos|estamos (buscando|procurando|contratando)|"
                   r"we('re| are) (looking|hiring)|voc[êe] (vai|ir[áa])|sobre (a vaga|n[óo]s))\b", re.I)


def _secao(linhas, inicio, maximo=5):
    for i, l in enumerate(linhas):
        if inicio.match(l):
            out = []
            for x in linhas[i + 1:]:
                if SECAO_FIM.match(x) and not inicio.match(x):
                    break
                if x.rstrip().endswith(":") or len(x) > 170 or INTRO.match(x):
                    continue  # subtítulo ("O que você precisa ter:") ou parágrafo de introdução
                if len(x) >= 2:  # "VR", "PLR" também valem
                    out.append(x.rstrip(";."))
                if len(out) >= maximo:
                    break
            if out:
                return out
    return []


def em_ingles(desc: str) -> bool:
    return len(PALAVRAS_EN.findall(desc[:1500])) >= 12


def ingles(desc: str) -> str:
    for m in INGLES.finditer(desc):
        trecho = desc[max(0, m.start() - 60): m.end() + 80].lower()
        for padrao, nome in NIVEIS:
            if re.search(padrao, trecho):
                obrig = "desejável" if re.search(r"desej|diferencial|nice to have|plus|bônus", trecho) else ""
                return f"{nome}{' (desejável)' if obrig else ''}"
        return "pede inglês (nível não informado)"
    if em_ingles(desc):
        return "vaga escrita em inglês → provavelmente avançado/fluente"
    return ""


GUPY_TIPOS = {"vacancy_type_effective": "CLT", "vacancy_legal_entity": "PJ", "vacancy_type_legal_entity": "PJ",
              "vacancy_type_internship": "estágio (TCE)", "vacancy_type_temporary": "temporário/freela",
              "vacancy_type_associate": "cooperado", "vacancy_type_autonomous": "PJ",
              "vacancy_type_freelancer": "temporário/freela"}


def _norm_txt(t):
    import unicodedata
    return unicodedata.normalize("NFKD", str(t).lower()).encode("ascii", "ignore").decode()


def contrato_recusado(v, aceitos=None) -> bool:
    """Contrato fora dos que você aceita (config: perfil.contratos). Vaga que não informa sempre passa;
    vaga com mais de uma opção (ex.: 'CLT ou PJ') passa se uma delas for aceita."""
    from .config import PERFIL
    aceitos = {_norm_txt(a) for a in (aceitos if aceitos is not None else PERFIL.get("contratos") or [])}
    if not aceitos:
        return False
    tipo = GUPY_TIPOS.get(str(v.extra.get("tipo", "")))
    achados = [tipo] if tipo else [x.strip() for x in contratacao(v.descricao or "", v.titulo).split(",")]
    if achados == ["não informado"]:
        return False
    for a in achados:
        if any(acc in _norm_txt(a) for acc in aceitos):
            return False
    return True


ORDEM_INGLES = {"basico": 1, "intermediario": 2, "avancado": 3, "fluente": 4}


def ingles_acima(desc: str, seu_nivel=None) -> bool:
    """A vaga EXIGE (não só 'desejável') inglês acima do seu nível? Vaga toda em inglês conta como avançado."""
    from .config import PERFIL
    seu = ORDEM_INGLES.get(_norm_txt(seu_nivel or PERFIL.get("ingles", "intermediario")), 2)
    nivel = ingles(desc or "")
    if not nivel or "desejável" in nivel or "não informado" in nivel:
        return False
    if nivel.startswith("vaga escrita em inglês"):
        return seu < 3
    pedido = next((v for k, v in ORDEM_INGLES.items() if _norm_txt(nivel).startswith(k)), 0)
    return pedido > seu


def contratacao(desc: str, titulo: str = "") -> str:
    t = f"{titulo} {desc}"
    achados = []
    if re.search(r"\bCLT\b|carteira assinada", t, re.I):
        achados.append("CLT")
    if re.search(r"\bPJ\b|pessoa jur[íi]dica|contractor|\bcnpj\b", t, re.I):
        achados.append("PJ")
    if re.search(r"cooperad|cooperativa", t, re.I):
        achados.append("cooperado")
    if re.search(r"est[áa]gi|bolsa[- ]aux[íi]lio|\bTCE\b|internship", t, re.I):
        achados.append("estágio (TCE)")
    if re.search(r"\btrainee\b", t, re.I):
        achados.append("trainee")
    if re.search(r"tempor[áa]ri|\bfreela|freelanc", t, re.I):
        achados.append("temporário/freela")
    return ", ".join(dict.fromkeys(achados)) or "não informado"


def beneficios(desc: str) -> list[str]:
    linhas = _linhas(desc)
    sec = _secao(linhas, SECAO_BEN, 12)
    base = " ".join(sec) if sec else desc
    achados = [nome for padrao, nome in BENEFICIOS if re.search(padrao, base, re.I)]
    return list(dict.fromkeys(achados))


def requisitos(desc: str) -> list[str]:
    linhas = _linhas(desc)
    sec = _secao(linhas, SECAO_REQ, 5)
    if sec:
        return sec
    # sem seção clara: frases que falam de experiência/conhecimento
    return [l.rstrip(";.") for l in linhas
            if re.search(r"experi[êe]ncia|conhecimento|cursando|forma[çc][ãa]o|graduad|experience|knowledge|"
                         r"degree|familiar", l, re.I) and len(l) < 220][:4]


BENEFICIO_PERTO = re.compile(
    r"vale|refei[çc]|aliment|aux[íi]lio|home ?office|seguro|cobertura|\bvr\b|\bva\b|plano|creche|"
    r"gympass|wellhub|benef[íi]cio|flash|caju|ifood|transporte|pet|desconto|reembolso|stipend|allowance", re.I)
SALARIO_PERTO = re.compile(r"sal[áa]ri|bolsa|remunera[çc]|faixa salarial|pretens|salary|compensation|"
                           r"\bpay\b|ctc|base pay", re.I)


def remuneracao(desc: str) -> str:
    """Só valor que a vaga chama de salário/bolsa — nunca VR, auxílio, seguro etc."""
    for m in DINHEIRO.finditer(desc):
        antes = desc[max(0, m.start() - 70): m.start()]
        linha = antes.split("\n")[-1]  # olha só a mesma linha/frase
        bolsa = re.search(r"bolsa", linha, re.I)  # "bolsa-auxílio" é a remuneração do estágio
        if SALARIO_PERTO.search(linha) and (bolsa or not BENEFICIO_PERTO.search(linha)):
            return m.group(0).strip()
    return ""


def interessante(v, desc: str) -> list[str]:
    """Detalhes extras úteis para quem está começando."""
    t = f"{v.titulo} {desc}".lower()
    out = []
    if re.search(r"(exclusiv\w*|afirmativ\w*|destinad\w*|somente|apenas)\W+(\w+\W+){0,4}?(mulher|women|feminin)"
                 r"|\bmulheres\b.{0,20}(tech|tecnologia)|women in tech", t):
        out.append("👩 Vaga afirmativa para mulheres")
    elif re.search(r"afirmativ|exclusiv\w* (para|pra) (pessoas negras|lgbt)", t):
        out.append("🤝 Vaga afirmativa (confira o público)")
    if re.search(r"n[ãa]o (é|e) necess[áa]ri\w* experi[êe]ncia|sem experi[êe]ncia|no experience required|"
                 r"primeiro emprego", t):
        out.append("🌱 Não exige experiência")
    if re.search(r"cursando|estudante|enrolled|student", t):
        out.append("🎓 Para quem ainda está estudando")
    if re.search(r"efetiva[çc][ãa]o|possibilidade de contrata[çc][ãa]o|full[- ]time conversion", t):
        out.append("📈 Possibilidade de efetivação")
    if re.search(r"mentoria|mentor|buddy|programa de forma[çc][ãa]o|onboarding estruturado|bootcamp", t):
        out.append("🧑‍🏫 Tem mentoria/programa de formação")
    if re.search(r"(4|6) ?h(oras)?(/| por )dia|30 ?h(oras)? semanais|carga hor[áa]ria", t):
        m = re.search(r"(\d{1,2}) ?h(oras)?(/| por )dia|(\d{2}) ?h(oras)? semanais", t)
        if m:
            out.append(f"⏰ Carga horária: {m.group(0)}")
    if v.extra.get("prazo"):
        out.append(f"⏳ Inscrições até {v.extra['prazo']}")
    return out


def resumo(v) -> dict:
    desc = v.descricao or ""
    tipo = GUPY_TIPOS.get(str(v.extra.get("tipo", "")))
    return {
        "requisitos": requisitos(desc),
        "ingles": ingles(desc),
        "contrato": tipo or contratacao(desc, v.titulo),
        "beneficios": beneficios(desc),
        "remuneracao": remuneracao(desc),
        "interessante": interessante(v, desc),
        "publicada": v.extra.get("publicada", ""),
    }


def bloco_html(r: dict, esc) -> list[str]:
    """Linhas prontas para a mensagem do Telegram."""
    out = []
    if r.get("publicada"):
        out.append(f"🗓️ Publicada: {esc(r['publicada'])}")
    out.append(f"📄 Contratação: {esc(r['contrato'])}")
    if r.get("remuneracao"):
        out.append(f"💰 Remuneração: {esc(r['remuneracao'])}")
    out.append(f"🌎 Inglês: {esc(r['ingles'] or 'não mencionado')}")
    if r.get("requisitos"):
        out += ["", "📋 <b>Requisitos (resumo)</b>"] + [f"• {esc(x[:150])}" for x in r["requisitos"]]
    out += ["", "🎁 <b>Benefícios:</b> " + (esc(", ".join(r["beneficios"])) if r.get("beneficios")
                                           else "não informados")]
    if r.get("interessante"):
        out += ["", "✨ <b>Vale notar</b>"] + [esc(x) for x in r["interessante"]]
    return out
