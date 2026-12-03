import pytest

from bot_vagas import extrair
from util import vaga


@pytest.mark.parametrize("texto, esperado", [
    ("Salário: R$ 8.000", "R$ 8.000"),
    ("Faixa salarial: R$ 10 mil a R$ 14 mil", "R$ 10 mil a R$ 14 mil"),
    ("Bolsa-auxílio de R$ 1.800", "R$ 1.800"),
    ("Vale Alimentação/Refeição de R$1.060,00/mês", ""),
    ("Auxílio home office de R$ 200 e salário compatível", ""),
])
def test_remuneracao_nunca_confunde_com_beneficio(texto, esperado):
    assert extrair.remuneracao(texto) == esperado


@pytest.mark.parametrize("texto, nivel, barra", [
    ("Inglês fluente.", "intermediario", True),
    ("Inglês avançado será um diferencial.", "basico", False),
    ("Inglês intermediário.", "basico", True),
    ("Inglês intermediário.", "intermediario", False),
    ("Advanced English is required.", "fluente", False),
    ("Requisitos: React.", "basico", False),
])
def test_ingles_acima_do_seu_nivel(texto, nivel, barra):
    assert extrair.ingles_acima(texto, nivel) is barra


@pytest.mark.parametrize("texto, aceitos, recusa", [
    ("Contratação PJ.", ["CLT"], True),
    ("Modelo de contratação: CLT ou PJ.", ["CLT"], False),
    ("Sem informação de contrato.", ["CLT"], False),
    ("Atuação como cooperado.", ["CLT"], True),
    ("Contratação PJ.", ["CLT", "PJ"], False),
])
def test_contrato(texto, aceitos, recusa):
    assert extrair.contrato_recusado(vaga(desc=texto), aceitos) is recusa


def test_requisitos_pulam_introducao_e_subtitulos():
    desc = ("Requisitos\nBuscamos uma pessoa para atuar como referência técnica no front-end, "
            "apoiando a evolução do design system e da experiência das nossas lojas virtuais.\n"
            "O que você precisa ter:\nExperiência com React\nConsumo de APIs REST\nBenefícios\nVR")
    assert extrair.requisitos(desc) == ["Experiência com React", "Consumo de APIs REST"]


def test_beneficios():
    desc = "Benefícios\nVale Alimentação/Refeição\nConvênio Médico\nGympass\nPLR"
    assert {"VR", "VA", "plano de saúde", "Wellhub/academia", "PLR"} <= set(extrair.beneficios(desc))
