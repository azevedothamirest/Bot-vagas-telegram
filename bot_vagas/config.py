"""Lê o config.yaml uma vez e deixa tudo pronto para os outros arquivos."""
import os
import re
from pathlib import Path

import yaml

# config.yaml fica na raiz do repositório (ou onde a variável BOT_CONFIG apontar)
ARQUIVO = Path(os.environ.get("BOT_CONFIG") or Path(__file__).resolve().parent.parent / "config.yaml")
CFG = yaml.safe_load(ARQUIVO.read_text(encoding="utf-8"))
PERFIL = CFG.get("perfil", {})
LOCAL = CFG.get("localizacao", {})
GRUPO = CFG.get("grupo", {}) or {}
FONTES = CFG.get("fontes", {}) or {}


def regex_palavras(palavras) -> re.Pattern:
    """Lista de palavras → regex que acha qualquer uma delas (palavra inteira no início)."""
    partes = [re.escape(str(p).strip()).replace(r"\ ", r"[\s-]?") for p in palavras or [] if str(p).strip()]
    return re.compile(r"(?<![\w])(" + "|".join(partes or ["$^"]) + r")", re.I)


def fonte_ligada(nome: str) -> bool:
    return bool(FONTES.get(nome, True))
