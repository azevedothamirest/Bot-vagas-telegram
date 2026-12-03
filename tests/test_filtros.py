import pytest

from bot_vagas import db, fontes, grupo
from util import vaga


@pytest.mark.parametrize("local, modelo, desc, aceita", [
    ("São Paulo, SP", "presencial", "teste de performance", False),
    ("Curitiba, PR", "híbrido", "", True),
    ("São José dos Pinhais, PR", "presencial", "", True),
    ("Londrina, PR", "híbrido", "", False),
    ("Brasil", "remoto", "", True),
    ("Belo Horizonte, MG", "?", "atuação presencial", False),
])
def test_local_aceito(local, modelo, desc, aceita):
    assert fontes.local_aceito(vaga(local=local, modelo=modelo, desc=desc)) is aceita


def test_hibrido_tem_prioridade_sobre_remoto():
    assert fontes._modelo("Modelo híbrido: 2 dias remoto") == "híbrido"
    assert fontes._modelo("Esta vaga não é remota") == "presencial"


@pytest.mark.parametrize("url, esperado", [
    ("https://acme.gupy.io/jobs/1", "https://acme.gupy.io/jobs/1"),
    ("//acme.gupy.io/jobs/2", "https://acme.gupy.io/jobs/2"),
    ("vagas/123", ""),
    ("https://localhost/x", ""),
])
def test_url_segura(url, esperado):
    assert fontes.url_segura(url) == esperado


@pytest.mark.parametrize("a, b, mesma", [
    (("lojaexemplo", "Desenvolvedor Front-end Pleno"), ("Loja Exemplo Tecnologia Ltda", "Dev Front-end Pl (Remoto)"), True),
    (("Acme Group", "Front-end Developer Pleno"), ("Acme", "Desenvolvedora Frontend Pleno"), True),
    (("Banco Exemplo S.A.", "Engenheiro de Software Sênior"), ("Banco Exemplo", "Software Engineer Sr"), True),
    (("Acme", "Desenvolvedor Front-end Pleno"), ("Acme", "Desenvolvedor Front-end Sênior"), False),
    (("Acme", "Desenvolvedor Front-end Pleno"), ("Globex", "Desenvolvedor Front-end Pleno"), False),
])
def test_mesma_vaga_em_sites_diferentes(a, b, mesma):
    assert db.mesma_vaga(*a, *b) is mesma


@pytest.mark.parametrize("titulo, desc, aceitos, barra", [
    ("Dev Júnior - Mulheres", "", [], True),
    ("Dev Júnior - Mulheres", "", ["mulheres"], False),
    ("Dev Júnior", "Vaga exclusiva para pessoas com deficiência.", [], True),
    ("Dev Júnior", "Incentivamos a candidatura de mulheres e pessoas negras.", [], False),
    ("Estágio em Transformação Digital", "", [], False),
])
def test_afirmativas(titulo, desc, aceitos, barra):
    assert grupo.eh_afirmativa_barrada(vaga(titulo=titulo, desc=desc), aceitos) is barra


@pytest.mark.parametrize("local, modelo, desc, ok", [
    ("Remote", "remoto", "Remote anywhere in the world.", True),
    ("United States (Remote)", "remoto", "Must be authorized to work in the US.", False),
    ("Berlin, Germany", "presencial", "Relocation package provided.", False),
    ("Remote - LATAM", "remoto", "Must reside in Latin America.", True),
])
def test_exterior_so_remoto_sem_mudanca(local, modelo, desc, ok):
    assert grupo.exterior_ok(vaga(local=local, modelo=modelo, desc=desc)) is ok
