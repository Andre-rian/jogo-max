"""Seleção de recursos de execução; os pacotes-fonte ficam no computador local.

Áudios precisam constar no manifesto de licenças com os mesmos bytes auditados.
"""
from pathlib import Path
import json
import hashlib

VERSAO_POLITICA = 2
ENTRADA_EM_USO = frozenset({
    "assets/sprites/_entrada/CREDITOS_E_LICENCAS.md",
    "assets/sprites/_entrada/itens/beast_weapons_tools/LICENSE.txt",
    "assets/sprites/_entrada/prompts/greatdocbrown_gamepad_ui/gdb-keyboard-2.png",
    # A licença de lygame permite uso em jogos; o pack original não é distribuído.
    "assets/sprites/_entrada/itens/lygame_dark_fantasy/UI/Panel1.png",
    "assets/sprites/_entrada/itens/lygame_dark_fantasy/UI/Frame1Empty.png",
    "assets/sprites/_entrada/itens/lygame_dark_fantasy/UI/Frame1.png",
})


def motivo_exclusao(relativo):
    nome = Path(relativo).as_posix()
    if nome.startswith("assets/sons/_entrada/"):
        return "fontes de audio"
    if nome.startswith("assets/sprites/_entrada/") and nome not in ENTRADA_EM_USO:
        return "fontes de arte sem uso direto"
    if Path(nome).suffix.lower() in {".zip", ".7z", ".rar", ".aseprite", ".psd", ".tmp", ".bak"}:
        return "arquivo de desenvolvimento"
    if "__pycache__" in Path(nome).parts:
        return "cache"
    return None


def selecionar(raiz):
    sons = raiz / "assets/sons"
    licencas = json.loads((sons / "_config/distribuicao.json").read_text(encoding="utf-8"))
    incluidos, excluidos = [], {}
    for path in sorted((raiz / "assets").rglob("*")):
        if not path.is_file():
            continue
        relativo = path.relative_to(raiz)
        motivo = motivo_exclusao(relativo)
        if not motivo and path.is_relative_to(sons) and path.suffix.lower() in {".wav", ".ogg", ".mp3", ".flac", ".aiff", ".aif"}:
            nome = path.relative_to(sons).as_posix()
            if nome not in licencas:
                raise ValueError(f"Audio sem registro de distribuicao: {nome}")
            if licencas[nome]["licenca"] not in {"CC0", "CC0-1.0", "CC-BY-3.0", "CC BY 4.0"}:
                raise ValueError(f"Licenca de audio nao aprovada: {nome}")
            if hashlib.sha256(path.read_bytes()).hexdigest() != licencas[nome]["sha256"]:
                raise ValueError(f"Audio alterado apos auditoria: {nome}")
        if motivo:
            excluidos[relativo.as_posix()] = motivo
        else:
            incluidos.append(path)
    return incluidos, excluidos
