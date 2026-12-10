import sys
from pathlib import Path


def raiz_projeto():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


def raiz_assets():
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return raiz_projeto()


def caminho_persistente(nome):
    return raiz_projeto() / nome
