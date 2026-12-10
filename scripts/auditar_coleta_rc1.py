"""Registra a coleta real do pytest sem executar testes ou escrever no backup."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raiz", type=Path, required=True)
    parser.add_argument("--saida", type=Path, required=True)
    args = parser.parse_args()
    raiz, saida = args.raiz.resolve(), args.saida.resolve()
    sys.dont_write_bytecode = True
    os.chdir(raiz)
    sys.path.insert(0, str(raiz))
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    import pytest

    class Coleta:
        def __init__(self):
            self.nodeids = []
            self.excluidos = []
            self.erros = []

        def pytest_collection_finish(self, session):
            self.nodeids = [item.nodeid for item in session.items]

        def pytest_deselected(self, items):
            self.excluidos.extend(item.nodeid for item in items)

        def pytest_collectreport(self, report):
            if report.failed:
                self.erros.append(str(report.longrepr))

    coleta = Coleta()
    codigo = pytest.main(["--collect-only", "-q", "-o", "addopts=", "-p", "no:cacheprovider"], plugins=[coleta])
    resultado = dict(raiz=str(raiz), total=len(coleta.nodeids), nodeids=sorted(coleta.nodeids),
                     excluidos=coleta.excluidos, erros=coleta.erros, exit_code=int(codigo),
                     pytest=pytest.__version__, python=sys.version,
                     variaveis_pytest={k: v for k, v in os.environ.items() if k.startswith("PYTEST")},
                     configuracao=(raiz / "pytest.ini").read_text(encoding="utf-8"),
                     arquivos={p.relative_to(raiz).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                               for p in sorted((raiz / "tests").rglob("*.py"))})
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    return int(codigo)


if __name__ == "__main__":
    raise SystemExit(main())
