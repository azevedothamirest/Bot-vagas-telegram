"""Coleta de vagas: Gupy, LinkedIn (vagas públicas), InHire, Vaguinhas, Remotar e Remotive."""
import html
import logging
import re
from dataclasses import dataclass, field

import httpx

from .config import CFG, LOCAL, PERFIL, fonte_ligada, regex_palavras

log = logging.getLogger(__name__)

import threading
PARAR = threading.Event()  # /parar liga isso: a busca em andamento encerra na próxima fonte
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36",
      "Accept-Language": "pt-BR,pt;q=0.9"}


@dataclass
class Vaga:
    id: str            # único por fonte, ex.: "gupy:123"
    titulo: str
    empresa: str
    local: str
    modelo: str        # remoto / híbrido / presencial / ?
    url: str
    fonte: str
    descricao: str = ""
    extra: dict = field(default_factory=dict)


def _limpa(txt: str) -> str:
    """Tira o HTML mas mantém as quebras de linha (ajuda a achar seções como 'Requisitos')."""
    txt = re.sub(r"(?i)<\s*(br|/p|/li|/h\d|/div|li)[^>]*>", "\n", txt or "")
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = html.unescape(txt)
    txt = re.sub(r"[ \t\xa0]+", " ", txt)
    return re.sub(r"\s*\n\s*", "\n", txt).strip()


def url_segura(u: str) -> str:
    """Link aceito pelo Telegram: http(s), com domínio, sem espaços/acentos crus. Senão, vazio."""
    from urllib.parse import quote, urlsplit
    u = (u or "").strip()
    if u.startswith("//"):
        u = "https:" + u
    if not re.match(r"https?://", u, re.I):
        return ""
    u = quote(u, safe=":/?&=#%+@,;~!$'()*[]")
    try:
        host = urlsplit(u).hostname or ""
    except ValueError:
        return ""
    return u if "." in host and len(u) <= 2000 else ""


def _data(iso: str) -> str:
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", iso or "")
    return f"{m.group(3)}/{m.group(2)}/{m.group(1)}" if m else ""


BRASIL = re.compile(r"brasil|brazil|\b(AC|AL|AP|AM|BA|CE|DF|ES|GO|MA|MT|MS|MG|PA|PB|PR|PE|PI|RJ|RN|RS|RO|RR|SC|SP|SE|TO)\b"
                    r"|s[ãa]o paulo|rio de janeiro|recife|belo horizonte|curitiba|porto alegre|florian[óo]polis|"
                    r"bras[íi]lia|salvador|fortaleza|campinas|goi[âa]nia|manaus|bel[ée]m|natal|jo[ãa]o pessoa", re.I)


def _modelo(txt: str) -> str:
    """Híbrido vem antes: vagas híbridas costumam citar 'remoto' (ex.: '2 dias remoto')."""
    t = (txt or "").lower()
    if "hibrid" in t or "híbrid" in t or "hybrid" in t:
        return "híbrido"
    nao_remoto = re.search(r"n[ãa]o (é |e |será |sera )?(100% )?remot|not remote|no remote", t)
    if ("remot" in t or "remote" in t) and not nao_remoto:
        return "remoto"
    if "presencial" in t or "on-site" in t or "onsite" in t or nao_remoto:
        return "presencial"
    return "?"


# ---------------------------------------------------------------- Gupy
def _achar_vagas(obj, achadas):
    """Procura recursivamente dicionários com cara de vaga da Gupy no JSON da página."""
    if isinstance(obj, dict):
        if ("jobUrl" in obj or "careerPageName" in obj) and ("name" in obj or "title" in obj):
            achadas.append(obj)
            return
        for v in obj.values():
            _achar_vagas(v, achadas)
    elif isinstance(obj, list):
        for v in obj:
            _achar_vagas(v, achadas)


ESTRANGEIRO = re.compile(
    r"\b(UY|AR|CL|MX|CO|PE|PY|US|USA|Uruguai|Uruguay|Argentina|Chile|M[eé]xico|Mexico|Col[oô]mbia|Colombia|"
    r"Peru|Paraguai|Paraguay|Portugal|Espanha|Spain)\b")
ESTADOS_BR = {"AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB", "PR",
              "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO"}


def _gupy_brasil(j: dict) -> bool:
    """Só vagas do Brasil: olha o campo de país, o estado e o título."""
    pais = str(j.get("country") or "").strip().lower()
    if pais and pais not in ("brasil", "brazil", "br"):
        return False
    estado = str(j.get("state") or "").strip()
    if estado and len(estado) == 2 and estado.upper() not in ESTADOS_BR:
        return False
    return not ESTRANGEIRO.search(j.get("name") or "")


def gupy(c: httpx.Client, termo: str) -> list[Vaga]:
    """Lê a página de busca do portal (portal.gupy.io/job-search/term=...)."""
    r = c.get(f"https://portal.gupy.io/job-search/term={termo}")
    r.raise_for_status()
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', r.text, re.S)
    if not m:
        raise ValueError("página da Gupy sem __NEXT_DATA__")
    import json
    achadas = []
    _achar_vagas(json.loads(m.group(1)), achadas)
    out = []
    for j in achadas:
        wt = j.get("workplaceType") or ""
        jid = j.get("id") or j.get("jobId") or j.get("jobUrl")
        out.append(Vaga(
            id=f"gupy:{jid}", titulo=j.get("name") or j.get("title", ""),
            empresa=j.get("careerPageName") or j.get("companyName", ""),
            local=", ".join(x for x in [j.get("city"), j.get("state")] if x) or "Brasil",
            modelo=_modelo(wt) if wt else ("remoto" if j.get("isRemoteWork") else "?"),
            url=j.get("jobUrl") or (f"{j['careerPageUrl'].rstrip('/')}/jobs/{j['id']}"
                                    if j.get("careerPageUrl") and j.get("id") else ""), fonte="Gupy",
            descricao=_limpa(j.get("description", ""))[:6000],
            extra={"exterior": not _gupy_brasil(j), "publicada": _data(j.get("publishedDate", "")),
                   "tipo": j.get("type") or "",
                   "prazo": _data(j.get("applicationDeadline", ""))},
        ))
    return out


# ---------------------------------------------------------------- InHire
def _inhire_api(c: httpx.Client, empresa: str, filtro=None, conhecidos=frozenset()) -> list[Vaga]:
    base = "https://api.inhire.app/job-posts/public/pages"
    r = c.get(base, headers={"X-Tenant": empresa})
    r.raise_for_status()
    dados = r.json()
    lista = dados.get("jobsPage", dados) if isinstance(dados, dict) else dados
    out = []
    for j in lista or []:
        jid = j.get("jobId") or j.get("id")
        titulo = j.get("displayName") or j.get("name", "")
        if (filtro is not None and not filtro.search(titulo)) or f"inhire:{empresa}:{jid}" in conhecidos:
            continue  # vaga fora do assunto ou já vista: nem abre
        desc = ""
        try:
            d = c.get(f"{base}/{jid}", headers={"X-Tenant": empresa})
            if d.is_success:
                desc = _limpa(d.json().get("description", ""))[:6000]
        except httpx.HTTPError:
            pass
        out.append(Vaga(
            id=f"inhire:{empresa}:{jid}", titulo=j.get("displayName") or j.get("name", ""),
            empresa=empresa, local=j.get("location", "") or "",
            modelo=_modelo(j.get("workplaceType", "") or j.get("location", "")),
            url=f"https://{empresa}.inhire.app/vagas/{jid}", fonte="InHire", descricao=desc,
        ))
    return out


def _inhire_html(c: httpx.Client, empresa: str, filtro=None, conhecidos=frozenset()) -> list[Vaga]:
    """Plano B: lê a página pública empresa.inhire.app/vagas."""
    site = f"https://{empresa}.inhire.app"
    r = c.get(f"{site}/vagas")
    r.raise_for_status()
    out, vistos = [], set()
    for href, texto in re.findall(r'href="(/vagas/[^"]+)"[^>]*>(.*?)</a>', r.text, re.S):
        if href in vistos:
            continue
        vistos.add(href)
        titulo = _limpa(texto)
        if (filtro is not None and not filtro.search(titulo)) or f"inhire:{empresa}:{href}" in conhecidos:
            continue  # vaga fora do assunto ou já vista: nem abre
        desc = ""
        try:
            d = c.get(site + href)
            m = re.search(r'"description"\s*:\s*"(.*?)"\s*,\s*"', d.text, re.S)
            desc = _limpa(m.group(1).encode().decode("unicode_escape", "ignore")) if m else _limpa(d.text)[:3000]
        except Exception:
            pass
        out.append(Vaga(id=f"inhire:{empresa}:{href}", titulo=titulo or href, empresa=empresa,
                        local="", modelo=_modelo(f"{titulo} {desc[:800]}"),
                        url=site + href, fonte="InHire", descricao=desc[:6000]))
    return out


def inhire(c: httpx.Client, empresa: str, filtro=None, conhecidos=frozenset()) -> list[Vaga]:
    """Cada empresa tem página própria: <empresa>.inhire.app/vagas."""
    try:
        return _inhire_api(c, empresa, filtro, conhecidos)
    except Exception as e:
        log.info("InHire API falhou para %s (%s); tentando a página", empresa, e)
        return _inhire_html(c, empresa, filtro, conhecidos)


# ---------------------------------------------------------------- LinkedIn (guest)
LI = {"fim": 0.0, "bloqueios": 0, "cards": 0}  # orçamento do LinkedIn na rodada atual
GEO_BRASIL = "106057199"  # geoId do Brasil no LinkedIn (mais preciso que escrever "Brasil")


def linkedin(c: httpx.Client, termo: str, local: str, remoto: bool, paginas: int = 2,
             conhecidos: set | None = None, modo: str = "", filtro=None) -> list[Vaga]:
    """modo: 'remoto' (Brasil, só remoto), 'cidade' (sua cidade +25 km, presencial/híbrido),
    'brasil' (Brasil todo, sem filtro de modelo) ou '' (busca simples por local)."""
    import time
    out = []
    for p in range(paginas):
        if PARAR.is_set() or time.time() > LI["fim"] or LI["bloqueios"] >= 2:
            break
        pagina = _linkedin_pagina(c, termo, local, remoto, p * 10, conhecidos or set(), modo, filtro)
        out += pagina
        if pagina is None or len(pagina) == 0 and p > 0:
            break
    return out


def _linkedin_pagina(c, termo, local, remoto, start, conhecidos, modo, filtro=None) -> list[Vaga]:
    import time
    params = {"keywords": termo, "f_TPR": "r604800", "sortBy": "DD", "start": start}
    if modo in ("remoto", "brasil"):
        params["geoId"] = GEO_BRASIL
    elif modo == "cidade":
        params.update({"location": f"{LOCAL.get('cidade', '')}, {LOCAL.get('estado', '')}, Brasil",
                       "distance": "25", "f_WT": "1,3"})
    else:
        params["location"] = local
    if remoto or modo == "remoto":
        params["f_WT"] = "2"
    url = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
    r = c.get(url, params=params)
    if r.status_code == 429:  # LinkedIn pediu calma: espera e tenta uma vez
        LI["bloqueios"] += 1
        if LI["bloqueios"] >= 2:
            log.warning("LinkedIn bloqueou de novo: pulando o resto do LinkedIn nesta rodada")
            return []
        time.sleep(5)
        r = c.get(url, params=params)
    if not r.is_success:
        return []
    out = []
    cards = r.text.split("<li")[1:]
    LI["cards"] = len(cards)
    for card in cards:
        if time.time() > LI["fim"] or PARAR.is_set():
            break
        jid = re.search(r"jobPosting:(\d+)", card)
        tit = re.search(r'base-search-card__title[^>]*>(.*?)<', card, re.S)
        emp = re.search(r'base-search-card__subtitle[^>]*>.*?>(.*?)<', card, re.S)
        loc = re.search(r'job-search-card__location[^>]*>(.*?)<', card, re.S)
        quando = re.search(r'datetime="([\d-]+)"', card)
        if not (jid and tit):
            continue
        vid = f"linkedin:{jid.group(1)}"
        if vid in conhecidos:  # já vista: nem abre a descrição (economiza e evita bloqueio)
            continue
        if filtro is not None and not filtro.search(_limpa(tit.group(1))):
            continue  # título fora do assunto: nem abre a vaga
        desc = ""
        try:
            time.sleep(0.4)
            d = c.get(f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{jid.group(1)}")
            m = re.search(r'show-more-less-html__markup[^>]*>(.*?)</div>', d.text, re.S)
            desc = _limpa(m.group(1))[:6000] if m else ""
            crit = re.findall(r'description__job-criteria-text[^>]*>(.*?)<', d.text, re.S)
            if crit:  # "Nível de experiência", "Tipo de emprego" etc.
                desc += "\n" + " · ".join(_limpa(x) for x in crit)
        except httpx.HTTPError:
            pass
        local_card = _limpa(loc.group(1)) if loc else local
        if remoto or modo == "remoto":
            modelo = "remoto"
        else:
            modelo = _modelo(f"{local_card} {desc[:2000]}")
        out.append(Vaga(
            id=vid, titulo=_limpa(tit.group(1)),
            empresa=_limpa(emp.group(1)) if emp else "", local=local_card,
            modelo=modelo, fonte="LinkedIn",
            url=f"https://www.linkedin.com/jobs/view/{jid.group(1)}", descricao=desc,
            extra={"publicada": _data(quando.group(1)) if quando else "",
                   "exterior": False if modo in ("remoto", "brasil", "cidade") else not BRASIL.search(local_card)},
        ))
    return out


def linkedin_vaga(c: httpx.Client, job_id: str) -> Vaga | None:
    """Abre uma vaga específica do LinkedIn (usado pelo /checar)."""
    d = c.get(f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{job_id}")
    if not d.is_success:
        return None
    tit = re.search(r'(?:top-card-layout__title|topcard__title)[^>]*>(.*?)<', d.text, re.S)
    emp = re.search(r'topcard__org-name-link[^>]*>(.*?)<', d.text, re.S) or \
        re.search(r'topcard__flavor[^>]*>(.*?)<', d.text, re.S)
    loc = re.search(r'topcard__flavor topcard__flavor--bullet[^>]*>(.*?)<', d.text, re.S)
    m = re.search(r'show-more-less-html__markup[^>]*>(.*?)</div>', d.text, re.S)
    desc = _limpa(m.group(1))[:6000] if m else ""
    crit = re.findall(r'description__job-criteria-text[^>]*>(.*?)<', d.text, re.S)
    if crit:
        desc += "\n" + " · ".join(_limpa(x) for x in crit)
    local = _limpa(loc.group(1)) if loc else ""
    return Vaga(id=f"linkedin:{job_id}", titulo=_limpa(tit.group(1)) if tit else "",
                empresa=_limpa(emp.group(1)) if emp else "", local=local,
                modelo=_modelo(f"{local} {desc[:2000]}"), fonte="LinkedIn",
                url=f"https://www.linkedin.com/jobs/view/{job_id}", descricao=desc,
                extra={"exterior": not BRASIL.search(local) if local else False})


# ---------------------------------------------------------------- Vaguinhas
def _jsonld_vaga(html_txt: str) -> dict:
    """Acha o bloco JSON-LD do tipo JobPosting na página."""
    import json
    for bloco in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html_txt, re.S):
        try:
            dados = json.loads(bloco.strip())
        except ValueError:
            continue
        itens = dados if isinstance(dados, list) else dados.get("@graph", [dados])
        for it in itens:
            if isinstance(it, dict) and "JobPosting" in str(it.get("@type")):
                return it
    return {}


def vaguinhas(c: httpx.Client, slug: re.Pattern, limite: int = 30, dias: int = 7) -> list[Vaga]:
    """Lê o sitemap (o link já tem o nome da vaga), filtra e abre só as que interessam."""
    import datetime as _dt
    r = c.get("https://vaguinhas.com.br/sitemap.xml")
    r.raise_for_status()
    corte = (_dt.date.today() - _dt.timedelta(days=dias)).isoformat()
    candidatas = []
    for bloco in re.findall(r"<url>(.*?)</url>", r.text, re.S):
        loc = re.search(r"<loc>(.*?)</loc>", bloco)
        mod = re.search(r"<lastmod>(.*?)</lastmod>", bloco)
        if not loc or "/vagas/" not in loc.group(1):
            continue
        url = html.unescape(loc.group(1).strip())
        m = re.search(r"/vagas/([^/?#]+)", url)
        if not m or m.group(1) in ("area",) or not slug.search(m.group(1).replace("-", " ")):
            continue
        if mod and mod.group(1)[:10] < corte:
            continue
        vid = re.match(r"(\d+)-", m.group(1))
        candidatas.append((mod.group(1) if mod else "", vid.group(1) if vid else m.group(1)[-40:], url))
    out = []
    for _, vid, url in sorted(candidatas, reverse=True)[:limite]:  # mais recentes primeiro
        try:
            d = c.get(url)
            if not d.is_success:
                continue
        except httpx.HTTPError:
            continue
        j = _jsonld_vaga(d.text)
        if j:
            org = j.get("hiringOrganization") or {}
            locs = j.get("jobLocation") or []
            locs = locs if isinstance(locs, list) else [locs]
            end = (locs[0].get("address") if locs and isinstance(locs[0], dict) else {}) or {}
            if isinstance(end, str):
                end = {"addressLocality": end}
            local = ", ".join(x for x in [end.get("addressLocality"), end.get("addressRegion")] if x)
            pais = str(end.get("addressCountry") or "")
            if isinstance(end.get("addressCountry"), dict):
                pais = end["addressCountry"].get("name", "")
            req = j.get("applicantLocationRequirements") or []  # vagas remotas: país exigido
            req = req if isinstance(req, list) else [req]
            if not pais and req and isinstance(req[0], dict):
                pais = str(req[0].get("name") or "")
            remoto = "TELECOMMUTE" in str(j.get("jobLocationType", "")).upper()
            desc = _limpa(j.get("description", ""))
            sal = j.get("baseSalary") or {}
            if isinstance(sal, dict) and sal.get("value"):
                val = sal["value"]
                if isinstance(val, dict):
                    faixa = "–".join(str(val[k]) for k in ("minValue", "maxValue") if val.get(k)) or str(val.get("value", ""))
                    desc += f"\nSalário: R$ {faixa}"
            out.append(Vaga(
                id=f"vaguinhas:{vid}", titulo=re.sub(r"^\s*\d{4,}\s*[-–:|]\s*", "", _limpa(j.get("title", ""))),
                empresa=_limpa(org.get("name", "") if isinstance(org, dict) else str(org)),
                local=local or ("Remoto" if remoto else ""),
                modelo="remoto" if remoto else _modelo(f"{j.get('title', '')} {desc[:1500]}"),
                url=url, fonte="Vaguinhas", descricao=desc[:6000],
                extra={"publicada": _data(j.get("datePosted", "")), "prazo": _data(j.get("validThrough", "")),
                       "exterior": bool(pais) and not re.search(r"^(br|bra|brasil|brazil)$", pais.strip(), re.I)},
                
            ))
        else:  # sem JSON-LD: usa o título da página
            t = re.search(r'<meta property="og:title" content="([^"]+)"', d.text) or \
                re.search(r"<title>(.*?)</title>", d.text, re.S)
            desc = _limpa(re.sub(r"(?is)<(script|style).*?</\1>", " ", d.text))[:6000]
            out.append(Vaga(id=f"vaguinhas:{vid}", titulo=_limpa(t.group(1)) if t else url, empresa="",
                            local="", modelo=_modelo(desc[:1500]), url=url, fonte="Vaguinhas", descricao=desc))
    return out


# ---------------------------------------------------------------- sites genéricos (Nerdin, Remotar…)
# Sites extras que têm sitemap + ficha JSON-LD (avançado: veja docs/FONTES.md). Ex.: {"MeuSite": "https://..."}
SITES = CFG.get("sites_extras") or {}
PADRAO_VAGA = re.compile(r"/(vaga|vagas|job|jobs|oportunidade|oportunidades)[/-]", re.I)


def _sitemaps(c, base):
    """Acha os sitemaps pelo robots.txt (ou /sitemap.xml) e abre índices de sitemap um nível."""
    urls = []
    try:
        r = c.get(f"{base}/robots.txt")
        if r.is_success:
            urls = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", r.text)
    except httpx.HTTPError:
        pass
    urls = urls or [f"{base}/sitemap.xml"]
    entradas = []
    for u in urls[:4]:
        try:
            r = c.get(u)
        except httpx.HTTPError:
            continue
        if not r.is_success:
            continue
        if "<sitemapindex" in r.text:  # índice: segue os sitemaps de vagas (ou os primeiros)
            filhos = re.findall(r"<loc>(.*?)</loc>", r.text)
            preferidos = [f for f in filhos if re.search(r"vaga|job|oportunidade", f, re.I)] or filhos[:3]
            for f in preferidos[:5]:
                try:
                    rf = c.get(html.unescape(f.strip()))
                    if rf.is_success:
                        entradas += re.findall(r"<url>(.*?)</url>", rf.text, re.S)
                except httpx.HTTPError:
                    pass
        else:
            entradas += re.findall(r"<url>(.*?)</url>", r.text, re.S)
    return entradas


def _vaga_jsonld(j, url, vid, fonte):
    org = j.get("hiringOrganization") or {}
    locs = j.get("jobLocation") or []
    locs = locs if isinstance(locs, list) else [locs]
    end = (locs[0].get("address") if locs and isinstance(locs[0], dict) else {}) or {}
    if isinstance(end, str):
        end = {"addressLocality": end}
    local = ", ".join(x for x in [end.get("addressLocality"), end.get("addressRegion")] if x)
    pais = end.get("addressCountry") or ""
    pais = pais.get("name", "") if isinstance(pais, dict) else str(pais)
    req = j.get("applicantLocationRequirements") or []
    req = req if isinstance(req, list) else [req]
    if not pais and req and isinstance(req[0], dict):
        pais = str(req[0].get("name") or "")
    remoto = "TELECOMMUTE" in str(j.get("jobLocationType", "")).upper()
    desc = _limpa(j.get("description", ""))
    sal = j.get("baseSalary") or {}
    if isinstance(sal, dict) and isinstance(sal.get("value"), dict):
        val = sal["value"]
        faixa = "–".join(str(val[k]) for k in ("minValue", "maxValue") if val.get(k)) or str(val.get("value", ""))
        if faixa:
            desc += f"\nSalário: R$ {faixa}"
    titulo = re.sub(r"^\s*\d{4,}\s*[-–:|]\s*", "", _limpa(j.get("title", "")))
    return Vaga(
        id=f"{fonte.lower()}:{vid}", titulo=titulo,
        empresa=_limpa(org.get("name", "") if isinstance(org, dict) else str(org)),
        local=local or ("Remoto" if remoto else ""),
        modelo="remoto" if remoto else _modelo(f"{titulo} {desc[:1500]}"),
        url=url, fonte=fonte, descricao=desc[:6000],
        extra={"publicada": _data(j.get("datePosted", "")), "prazo": _data(j.get("validThrough", "")),
               "exterior": bool(pais) and not re.search(r"^(br|bra|brasil|brazil)$", pais.strip(), re.I)},
    )


def site_generico(c: httpx.Client, fonte: str, slug: re.Pattern, limite: int = 25, dias: int = 10,
                  conhecidos=frozenset()) -> list[Vaga]:
    """Sitemap → links de vaga com o assunto no endereço → ficha JSON-LD de cada vaga."""
    import datetime as _dt
    base = SITES[fonte]
    corte = (_dt.date.today() - _dt.timedelta(days=dias)).isoformat()
    candidatas = []
    for bloco in _sitemaps(c, base):
        loc = re.search(r"<loc>(.*?)</loc>", bloco)
        mod = re.search(r"<lastmod>(.*?)</lastmod>", bloco)
        if not loc:
            continue
        url = html.unescape(loc.group(1).strip())
        caminho = url.split("://", 1)[-1].split("/", 1)[-1]
        if not PADRAO_VAGA.search("/" + caminho) or not slug.search(re.sub(r"[-_/]", " ", caminho)):
            continue
        if mod and mod.group(1)[:10] < corte:
            continue
        vid = re.sub(r"[^\w-]", "", caminho.rstrip("/").split("/")[-1])[-60:]
        if f"{fonte.lower()}:{vid}" in conhecidos:
            continue
        candidatas.append((mod.group(1) if mod else "", vid, url))
    out = []
    for _, vid, url in sorted(candidatas, reverse=True)[:limite]:
        if PARAR.is_set():
            break
        try:
            d = c.get(url)
            if not d.is_success:
                continue
        except httpx.HTTPError:
            continue
        j = _jsonld_vaga(d.text)
        if j:
            out.append(_vaga_jsonld(j, url, vid, fonte))
    return out


# ---------------------------------------------------------------- Remotar (API pública)
def _pega(d, *chaves, padrao=""):
    """Primeiro campo que existir (aceita 'company.name')."""
    for ch in chaves:
        cur = d
        for parte in ch.split("."):
            cur = cur.get(parte) if isinstance(cur, dict) else None
            if cur is None:
                break
        if cur not in (None, "", [], {}):
            return cur
    return padrao


def remotar(c: httpx.Client, termos: list[str], filtro, conhecidos=frozenset(), paginas: int = 2) -> list[Vaga]:
    out, vistos = [], set()
    for termo in termos:
        for p in range(1, paginas + 1):
            if PARAR.is_set():
                return out
            r = c.get("https://api.remotar.com.br/jobs", params={"search": termo, "page": p})
            if not r.is_success:
                break
            dados = r.json()
            itens = dados.get("data") or dados.get("jobs") or []
            for j in itens:
                jid = str(_pega(j, "id", "uuid", "slug"))
                titulo = _limpa(str(_pega(j, "title", "name", "position")))
                vid = f"remotar:{jid}"
                if not jid or vid in vistos or vid in conhecidos or not filtro.search(titulo):
                    continue
                vistos.add(vid)
                slug = _pega(j, "slug")
                url = _pega(j, "url", "link", "externalLink", "external_link") or \
                    (f"https://remotar.com.br/job/{jid}/{slug}" if slug else f"https://remotar.com.br/job/{jid}")
                pais = str(_pega(j, "country", "location.country", "countryName"))
                local = str(_pega(j, "location", "city", "region", padrao="Remoto"))
                if isinstance(_pega(j, "location"), dict):
                    local = ", ".join(str(x) for x in j["location"].values() if isinstance(x, str))
                desc = _limpa(str(_pega(j, "description", "content", "body")))
                for extra_campo in ("requirements", "benefits"):
                    if j.get(extra_campo):
                        desc += "\n" + _limpa(str(j[extra_campo]))
                out.append(Vaga(
                    id=vid, titulo=titulo,
                    empresa=_limpa(str(_pega(j, "company.name", "companyName", "company_name", "company"))),
                    local=local or "Remoto", modelo="remoto", url=str(url), fonte="Remotar",
                    descricao=desc[:6000],
                    extra={"publicada": _data(str(_pega(j, "createdAt", "created_at", "publishedAt", "published_at"))),
                           "exterior": bool(pais) and not re.search(r"bra[sz]il|^br$", pais, re.I)},
                ))
            meta = dados.get("meta") or {}
            if p >= int(meta.get("last_page") or p):
                break
    return out


# ---------------------------------------------------------------- Remotive
def remotive(c: httpx.Client, termo: str) -> list[Vaga]:
    r = c.get("https://remotive.com/api/remote-jobs", params={"search": termo, "limit": 30})
    if not r.is_success:
        return []
    ok = re.compile(r"worldwide|anywhere|global|brazil|brasil|latam|latin america|south america|americas", re.I)
    return [Vaga(
        id=f"remotive:{j['id']}", titulo=j["title"], empresa=j.get("company_name", ""),
        local=j.get("candidate_required_location", ""), modelo="remoto",
        url=j["url"], fonte="Remotive", descricao=_limpa(j.get("description", ""))[:6000],
        extra={"exterior": not BRASIL.search(j.get("candidate_required_location", "") or ""),
               "publicada": _data(j.get("publication_date", ""))},
    ) for j in r.json().get("jobs", []) if ok.search(j.get("candidate_required_location", "") or "")]


# ---------------------------------------------------------------- tudo
# O título precisa ter uma das suas palavras (config: perfil.palavras_titulo)
FILTRO_TITULO = regex_palavras(PERFIL.get("palavras_titulo"))
SLUG_PERFIL = FILTRO_TITULO  # mesmo filtro aplicado ao endereço (link) da vaga


def coletar(cfg: dict, empresas_inhire: list[str], stats: dict | None = None,
            palavras: list[str] | None = None, filtro=None, termo_remotive: str | None = None,
            incluir_exterior: bool = False, linkedin_exterior: list[str] | None = None,
            slug_vaguinhas: re.Pattern | None = None, conhecidos: set | None = None,
            paginas_linkedin: int = 2, limite_linkedin: int = 240, usar_linkedin: bool = True) -> list[Vaga]:
    """Roda as fontes em paralelo: LinkedIn numa fila só (para não ser bloqueado), o resto ao lado."""
    from concurrent.futures import ThreadPoolExecutor
    vagas: dict[str, Vaga] = {}
    stats = stats if stats is not None else {}
    palavras = palavras or cfg["palavras_chave"]
    filtro = filtro or FILTRO_TITULO
    trava = threading.Lock()

    def rodar(nome, f):
        if PARAR.is_set():
            return
        import time as _t
        fonte = nome.split()[0]
        with trava:
            st = stats.setdefault(fonte, {"ok": 0, "erro": None, "seg": 0.0})
        t0 = _t.time()
        try:
            achadas = f()
            with trava:
                for v in achadas:
                    if v.extra.get("exterior") and not incluir_exterior:
                        continue
                    if filtro.search(v.titulo):
                        if v.id not in vagas:
                            vagas[v.id] = v
                            st["ok"] += 1
        except Exception as e:  # uma fonte fora do ar não derruba as outras
            log.warning("Fonte %s falhou: %s", nome, e)
            with trava:
                if fonte == "InHire":
                    st.setdefault("falhas", []).append(nome.split(" ", 1)[1])
                else:
                    st["erro"] = f"{type(e).__name__}: {str(e)[:120]}"
        finally:
            with trava:
                st["seg"] = st.get("seg", 0.0) + (_t.time() - t0)

    def fila(tarefas):
        with httpx.Client(headers=UA, timeout=12, follow_redirects=True) as c:
            for nome, f in tarefas:
                if PARAR.is_set():
                    log.info("Busca interrompida pelo /parar")
                    return
                rodar(nome, lambda f=f: f(c))

    import time
    LI.update(fim=time.time() + limite_linkedin, bloqueios=0, cards=0)
    linkedin_t, gupy_t, outras_t, inhire_t, extras_t = [], [], [], [], []
    for t in palavras:
        if fonte_ligada("gupy"):
            gupy_t.append(("Gupy", lambda c, t=t: gupy(c, t)))
    # uma busca só com todos os termos (A OR "termo dois" OR ...) em vez de uma por termo
    combinado = " OR ".join(f'"{t}"' if " " in t else t for t in palavras)

    def linkedin_todos(c):
        out = linkedin(c, combinado, "Brasil", True, paginas_linkedin + 2, conhecidos, "remoto", filtro)
        if LI["cards"] == 0 and not out:  # LinkedIn não aceitou o OR: volta a buscar termo a termo
            log.info("LinkedIn sem resultado na busca combinada; buscando por termo")
            for t in palavras:
                out += linkedin(c, t, "Brasil", True, 1, conhecidos, "remoto", filtro)
                out += linkedin(c, t, "", False, 1, conhecidos, "cidade", filtro)
            return out
        out += linkedin(c, combinado, "", False, paginas_linkedin, conhecidos, "cidade", filtro)
        out += linkedin(c, combinado, "Brasil", False, 2, conhecidos, "brasil", filtro)
        return out
    if usar_linkedin and fonte_ligada("linkedin"):
        linkedin_t.append(("LinkedIn", linkedin_todos))
    for t in (linkedin_exterior or []) if usar_linkedin and fonte_ligada("linkedin") else []:  # vagas remotas no mundo todo
        linkedin_t.append(("LinkedIn mundo", lambda c, t=t: linkedin(c, t, "Worldwide", True, 2, conhecidos,
                                                                     "", filtro)))
    if termo_remotive:
        outras_t.append(("Remotive", lambda c: remotive(c, termo_remotive)))
    if fonte_ligada("vaguinhas"):
        outras_t.append(("Vaguinhas", lambda c: vaguinhas(c, slug_vaguinhas or SLUG_PERFIL)))
    if fonte_ligada("remotar"):
        extras_t.append([("Remotar", lambda c: remotar(c, [t.lower() for t in palavras[:4]], filtro,
                                                       conhecidos or frozenset()))])
    for site in SITES:  # sites extras (cada um numa fila própria)
        extras_t.append([(site, lambda c, site=site: site_generico(c, site, slug_vaguinhas or SLUG_PERFIL,
                                                                   conhecidos=conhecidos or frozenset()))])
    for e in empresas_inhire:
        if not fonte_ligada("inhire"):
            break
        inhire_t.append((f"InHire {e}", lambda c, e=e: inhire(c, e, filtro, conhecidos or frozenset())))

    filas = [linkedin_t, gupy_t, outras_t] + extras_t + [inhire_t[k::8] for k in range(8)]  # InHire em 8 filas
    with ThreadPoolExecutor(max_workers=len(filas)) as ex:
        list(ex.map(fila, [f for f in filas if f]))
    return list(vagas.values())


# Sua cidade e região (config: localizacao.regiao)
REGIAO = [str(c).lower() for c in (LOCAL.get("regiao") or [])] + [str(LOCAL.get("cidade", "")).lower()]
REGIAO = [c for c in REGIAO if c]


def local_aceito(v: Vaga, cidade: str = "") -> bool:
    """Só remoto (Brasil) ou híbrido/presencial na sua cidade/região."""
    local = (v.local or "").lower()
    desc = (v.descricao or "").lower()
    na_regiao = any(c in local for c in REGIAO)

    modelo = v.modelo
    if modelo == "?":  # tenta descobrir pela descrição
        modelo = _modelo(f"{v.titulo} {desc[:1500]}")

    if modelo == "remoto":
        return True
    if modelo in ("híbrido", "presencial"):
        return na_regiao or (not local.strip() and any(c in desc[:1500] for c in REGIAO))
    return na_regiao  # modelo desconhecido: só se for na sua região
