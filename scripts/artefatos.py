"""Caminhos de ferramentas de distribuição; independente do runtime do jogo."""
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def raiz_artefatos(valor=None):
    # O padrão acompanha a pasta Documents que contém o checkout atual.
    return Path(valor or os.environ.get('PROFANE_ECHO_ARTEFATOS') or
                REPO.parent.parent / 'ProfaneEcho').expanduser().resolve()


def pasta(categoria, raiz=None):
    if categoria not in ('releases', 'backups', 'revisoes', 'temporarios'):
        raise ValueError(categoria)
    return raiz_artefatos(raiz) / categoria


def caminho_io(path):
    """Acesso a árvores arquivadas que excedem MAX_PATH no Windows."""
    path = Path(path).resolve()
    if os.name == 'nt' and not str(path).startswith('\\\\?\\'):
        texto = str(path)
        return Path('\\\\?\\UNC\\' + texto[2:] if texto.startswith('\\\\') else '\\\\?\\' + texto)
    return path
