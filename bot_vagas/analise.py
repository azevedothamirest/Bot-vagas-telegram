"""Nota de compatibilidade por palavras-chave (sem IA, sem custo).

Tudo vem do config.yaml: habilidades (com peso), lacunas, área de negócio e níveis aceitos.
"""
import re

from .config import PERFIL
from .fontes import Vaga

HABILIDADES = {str(k).lower(): int(v) for k, v in (PERFIL.get("habilidades") or {}).items()}
LACUNAS = {str(k).lower(): str(v) for k, v in (PERFIL.get("lacunas") or {}).items()}
DOMINIO = [str(d).lower() for d in (PERFIL.get("dominio") or {}).get("palavras", [])]
DOMINIO_NOME = (PERFIL.get("dominio") or {}).get("nome", "")
NIVEL_PRINCIPAL = str(PERFIL.get("nivel", "senior")).lower()
NIVEIS_EXTRAS = {str(k).lower(): int(v) for k, v in (PERFIL.get("niveis_extras") or {}).items()}

JUNIOR = re.compile(r"\b(j[uú]nior|jr\.?|est[aá]gi\w*|trainee|intern|aprendiz)\b", re.I)
SENIOR = re.compile(r"\b(s[eê]nior|sr\.?|iii|especialista|lead|l[ií]der|staff)\b", re.I)
PLENO = re.compile(r"\b(pleno|pl\.?|mid|ii)\b", re.I)


def _tem(txt, termo):
    """Palavra inteira (evita 'java' casar com 'javascript')."""
    return re.search(rf"(?<![\w]){re.escape(termo.strip())}(?![\w])", txt) is not None


def nivel_da_vaga(titulo: str, desc: str) -> str:
    if JUNIOR.search(titulo):
        return "junior"
    if SENIOR.search(titulo):
        return "senior"
    if PLENO.search(titulo):
        return "pleno"
    if SENIOR.search(desc[:800]):
        return "senior"
    return "não informada"


def avaliar(v: Vaga) -> dict:
    titulo = v.titulo.lower()
    desc = f" {v.descricao.lower()} "
    tudo = f"{titulo} {desc}"
    sen = nivel_da_vaga(titulo, desc)

    # nível fora do que você aceita → descarta
    if sen != "não informada" and sen != NIVEL_PRINCIPAL and sen not in NIVEIS_EXTRAS:
        return {"nota": 0, "senioridade": sen}

    nota = 30 + (25 if sen != "não informada" else 10)

    achadas = [t for t in HABILIDADES if _tem(tudo, t)]
    nota += min(35, sum(HABILIDADES[t] for t in achadas))

    dom = [d for d in DOMINIO if _tem(tudo, d)]
    if dom:
        nota += 10

    faltam = sorted({nome for t, nome in LACUNAS.items() if _tem(tudo, t)})
    no_titulo = {nome for t, nome in LACUNAS.items() if _tem(titulo, t)}  # lacuna no título = foco da vaga
    nota -= min(30, 15 * len(no_titulo) + 4 * len(set(faltam) - no_titulo))

    if not v.descricao:
        nota = min(nota, 65)  # sem descrição não dá para confiar muito

    from .extrair import remuneracao
    sal = remuneracao(v.descricao)

    fortes = []
    if sen != "não informada":
        fortes.append(f"Nível {sen} bate com o que você procura")
    if achadas:
        fortes.append("Habilidades que você tem: " + ", ".join(achadas[:8]))
    if dom:
        fortes.append(f"Área {DOMINIO_NOME or 'de negócio'} que você conhece")

    return {
        "nota": max(0, min(100, nota)),
        "senioridade": sen,
        "faixa_anunciada": sal or None,
        "stack": achadas[:10],
        "pontos_fortes": fortes,
        "lacunas": faltam[:5],
    }


def prompt_claude(v: dict, a: dict) -> str:
    """Texto pronto para colar no Claude (ou outra IA) e pedir CV ajustado + pretensão."""
    sal = PERFIL.get("salario") or {}
    ref = ""
    if sal.get("clt"):
        ref = f" (minha referência: CLT R$ {sal['clt'][0]}–{sal['clt'][1]}"
        ref += f" / PJ R$ {sal['pj'][0]}–{sal['pj'][1]})" if sal.get("pj") else ")"
    return f"""Quero me candidatar a esta vaga. Use meu currículo (anexo ou no projeto) e:
1. Avalie minha compatibilidade (0–100), pontos fortes e lacunas.
2. Pesquise quanto a empresa paga para esse nível e sugira minha pretensão salarial{ref}.
3. Reescreva meu currículo ajustado para a vaga, sem inventar nada.
4. Escreva uma mensagem curta de apresentação para o recrutador.

Vaga: {v['titulo']} — {v['empresa']} ({v['fonte']})
Local: {v['modelo']} · {v['local']}
Link: {v['url']}

Descrição:
{v.get('descricao', '')[:3500]}"""
