from bot_vagas.fontes import Vaga


def vaga(titulo="Desenvolvedor Front-end Pleno", empresa="Acme", local="Remoto", modelo="remoto", desc="", **extra):
    return Vaga("teste:1", titulo, empresa, local, modelo, "https://exemplo.com/1", "Teste", desc, extra)
