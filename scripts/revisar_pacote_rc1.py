"""Reempacota a RC1 sem reconstruir/alterar seu executável, em ZIP novo."""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys
import zipfile
from artefatos import pasta as pasta_artefatos

RAIZ = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artefatos", type=Path)
    parser.add_argument("origem", type=Path, nargs="?")
    parser.add_argument("destino", type=Path, nargs="?")
    args = parser.parse_args()
    origem = (args.origem or pasta_artefatos("releases", args.artefatos) / "ProfaneEcho_Expansao_RC1_Windows.zip").resolve()
    destino = (args.destino or pasta_artefatos("releases", args.artefatos) / "ProfaneEcho_Expansao_RC1_Auditada_Windows.zip").resolve()
    destino.parent.mkdir(parents=True, exist_ok=True)
    assert origem != destino and not destino.exists()
    raiz = destino.stem
    removidos = []
    with zipfile.ZipFile(origem) as entrada, zipfile.ZipFile(destino, "x", zipfile.ZIP_DEFLATED, compresslevel=6) as saida:
        raiz_antiga = entrada.namelist()[0].split("/")[0]
        exe = entrada.read(raiz_antiga + "/ProfaneEcho/ProfaneEcho.exe")
        for item in entrada.infolist():
            relativo = item.filename.split("/", 1)[1]
            if relativo.startswith("ProfaneEcho/_internal/fontes/"):
                removidos.append(relativo)
                continue
            dados = entrada.read(item)
            if relativo == "MANIFESTO.json":
                manifesto = json.loads(dados)
                manifesto.pop("staging", None)
                manifesto["revisao_distribuicao"] = "RC1 auditada; mesmo executável/recursos de runtime; referências de desenvolvimento removidas"
                manifesto["zip_origem_sha256"] = hashlib.sha256(origem.read_bytes()).hexdigest()
                manifesto["executavel_sha256"] = hashlib.sha256(exe).hexdigest()
                dados = json.dumps(manifesto, ensure_ascii=False, indent=2).encode("utf-8")
            if relativo == "LEIA-ME.txt":
                dados += ("\nPersistência portátil: saves.db, configuracoes_usuario.json e jogo.log\n"
                          "ficam na pasta ProfaneEcho, ao lado do executável, fora de _internal.\n"
                          "Extraia para uma pasta gravável, por exemplo em Documentos. Não é\n"
                          "necessário repositório, Python instalado ou .venv. Para continuar uma\n"
                          "partida anterior, copie saves.db e, se desejar, configuracoes_usuario.json\n"
                          "com o jogo fechado. Guarde uma cópia do save antes de transferi-lo.\n"
                          "A interface usa fontes do Windows e o fallback incluído do Pygame.\n"
                          "Candidata auditada; teste visual humano e aprovação ainda pendentes.\n").encode("utf-8")
            saida.writestr(raiz + "/" + relativo, dados)
        saida.write(Path(sys.base_prefix) / "LICENSE.txt", raiz + "/creditos/PYTHON_LICENSE.txt")
        saida.write(RAIZ / "LICENSE", raiz + "/LICENSE")
        licencas_pygame = RAIZ / "docs/distribuicao/pygame-ce-2.5.7"
        assert (licencas_pygame / "LGPL.txt").is_file()
        for path in sorted(licencas_pygame.rglob("*")):
            if path.is_file():
                saida.write(path, raiz + "/creditos/pygame-ce-2.5.7/" + path.relative_to(licencas_pygame).as_posix())
        metadata = importlib.metadata.distribution("pygame-ce").read_text("METADATA")
        saida.writestr(raiz + "/creditos/PYGAME_CE_METADATA.txt", metadata)
        saida.writestr(raiz + "/creditos/REVISAO_DISTRIBUICAO.json",
                      json.dumps({"referencias_desenvolvimento_removidas": removidos,
                                  "binario_preservado": True}, ensure_ascii=False, indent=2))
    with zipfile.ZipFile(destino) as z:
        assert z.testzip() is None
        assert z.read(raiz + "/ProfaneEcho/ProfaneEcho.exe") == exe
    print(json.dumps({"zip": str(destino), "bytes": destino.stat().st_size,
                      "sha256": hashlib.sha256(destino.read_bytes()).hexdigest(),
                      "arquivos_desenvolvimento_removidos": len(removidos)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
