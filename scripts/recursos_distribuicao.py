"""Seleção de recursos de execução; os pacotes-fonte ficam no computador local.

Isto controla o conteúdo técnico do ZIP, não concede licenças a arquivos.
As pendências de autorização são registradas no relatório de entrega.
"""
from pathlib import Path

VERSAO_POLITICA = 1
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
    incluidos, excluidos = [], {}
    for path in sorted((raiz / "assets").rglob("*")):
        if not path.is_file():
            continue
        relativo = path.relative_to(raiz)
        motivo = motivo_exclusao(relativo)
        if motivo:
            excluidos[relativo.as_posix()] = motivo
        else:
            incluidos.append(path)
    return incluidos, excluidos
