from bot_vagas import analise
from util import vaga

STACK = "React, TypeScript, JavaScript, Next.js, CSS, Jest. E-commerce de moda."


def test_vaga_com_sua_stack_tira_nota_alta():
    assert analise.avaliar(vaga(desc=STACK))["nota"] >= 90


def test_nivel_fora_do_perfil_e_descartado():
    a = analise.avaliar(vaga(titulo="Desenvolvedor Front-end Júnior", desc=STACK))
    assert a["nota"] == 0 and a["senioridade"] == "junior"


def test_nivel_extra_e_aceito():
    a = analise.avaliar(vaga(titulo="Desenvolvedor Front-end Sênior", desc=STACK))
    assert a["senioridade"] == "senior" and a["nota"] > 0


def test_lacuna_no_titulo_pesa_mais_que_na_descricao():
    no_titulo = analise.avaliar(vaga(titulo="Desenvolvedor Front-end Pleno Angular", desc=STACK))["nota"]
    na_desc = analise.avaliar(vaga(desc=STACK + " Desejável Angular."))["nota"]
    assert no_titulo < na_desc


def test_java_nao_casa_com_javascript():
    assert not analise._tem(" javascript ", "java")
