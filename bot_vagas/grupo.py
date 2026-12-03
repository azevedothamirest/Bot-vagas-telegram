"""Regras compartilhadas: vagas afirmativas, vagas do exterior e o modo grupo (opcional)."""
import re

from .config import GRUPO, regex_palavras
from .fontes import Vaga

# ---------------------------------------------------------------- vagas afirmativas exclusivas
PUBLICOS = {
    "mulheres": r"mulher(es)?|women|female|feminin\w*",
    "pessoas_negras": r"pessoas? negras?|negr[oa]s|pret[oa]s|pardas?|black",
    "indigenas": r"ind[íi]genas?",
    "lgbt": r"lgbt\w*\+?|lgbtqia\w*\+?|trans|n[ãa]o[- ]bin[áa]ri\w*",
    "pcd": r"pcds?|pessoas? com defici[êe]ncia|disabilit\w*",
    "50mais": r"pessoas? 50\+|50\+",
}


def _publicos_barrados(aceitos) -> str:
    aceitos = {str(a).lower() for a in aceitos or []}
    return "|".join(p for nome, p in PUBLICOS.items() if nome not in aceitos)


def eh_afirmativa_barrada(v: Vaga, aceitos) -> bool:
    """Vaga afirmativa EXCLUSIVA para um público que não está na sua lista de aceitos."""
    barrados = _publicos_barrados(aceitos)
    if not barrados:
        return False
    no_titulo = re.compile(rf"\b({barrados})\b", re.I)
    exclusiva = re.compile(
        rf"(exclusiv\w*|destinad\w*|somente|apenas|only|exclusive(ly)?)\W+(\w+\W+){{0,4}}?({barrados})\b", re.I)
    afirmativa_generica = re.compile(rf"vaga\s+(\w+\s+)?afirmativa\W+(\w+\W+){{0,4}}?({barrados})\b", re.I)
    desc = v.descricao or ""
    return bool(no_titulo.search(v.titulo) or exclusiva.search(desc) or afirmativa_generica.search(desc))


# ---------------------------------------------------------------- vagas do exterior: só REMOTO de verdade
PRECISA_MUDAR = re.compile(
    r"relocat|realoca[çc]|mudan[çc]a para|visa sponsorship|sponsorship|visto\b|work (permit|authori[sz]ation)|"
    r"authori[sz]ed to work|eligible to work in|right to work in|(us|u\.s\.) citizen|green card|"
    r"must (be|live|reside)\w* (located |based |residing )?in|must reside|currently (located|residing) in|"
    r"on[- ]?site|in[- ]office|in the office|office[- ]based|hybrid|h[íi]brid|presencial|"
    r"(us|u\.s\.|usa|united states|canada|uk|united kingdom|eu|europe|emea|apac|india)[- ]?(only|based|residents?)\b|"
    r"(residents?|located) (of|in) (the )?(us|u\.s\.|usa|united states|canada|uk|europe|eu|germany|india)\b",
    re.I)
ABERTA_BRASIL = re.compile(r"\b(anywhere|worldwide|world[- ]wide|global(ly)?|latam|latin america|"
                           r"south america|americas|brazil|brasil)\b", re.I)


def exterior_ok(v: Vaga) -> bool:
    """Vaga de fora só se for remota e sem exigir mudança, visto ou morar em outro país."""
    txt = f"{v.titulo}\n{v.local}\n{v.descricao}"
    if v.modelo != "remoto" and not re.search(r"\bremote\b|remot[oa]", f"{v.titulo} {v.local}", re.I):
        return False
    if PRECISA_MUDAR.search(txt):
        return bool(ABERTA_BRASIL.search(f"{v.titulo} {v.local}"))
    return True


# ---------------------------------------------------------------- modo grupo
AREA = regex_palavras(GRUPO.get("palavras_area"))
NIVEL = regex_palavras(GRUPO.get("palavras_nivel"))
PALAVRAS = GRUPO.get("termos_busca") or []
PALAVRAS_EXTERIOR = GRUPO.get("termos_exterior") or []
FILTRO = NIVEL  # pré-filtro da coleta: o título precisa ter o nível

TECNOLOGIAS = ["javascript", "typescript", "react", "angular", "vue", "node", "python", "java", "c#", ".net",
               "php", "laravel", "ruby", "go", "kotlin", "swift", "flutter", "react native", "sql", "html",
               "css", "git", "docker", "aws", "django", "spring", "next.js"]


def eh_vaga(v: Vaga) -> bool:
    return (bool(AREA.search(v.titulo) and NIVEL.search(v.titulo))
            and not eh_afirmativa_barrada(v, GRUPO.get("afirmativas")))


def nivel(v: Vaga) -> str:
    return "Estágio" if re.search(r"est[aá]gi|intern|aprendiz", v.titulo, re.I) else \
        "Trainee" if re.search(r"trainee", v.titulo, re.I) else "Júnior"


def stack(v: Vaga) -> list[str]:
    txt = f" {v.titulo} {v.descricao} ".lower()
    return [t for t in TECNOLOGIAS if re.search(rf"(?<![\w]){re.escape(t)}(?![\w])", txt)][:10]
