"""Inspeção somente de leitura da RC1 e extração em diretório novo para validação."""
import argparse
import hashlib
import json
import marshal
import os
from pathlib import Path
import re
import sys
import types
from unittest.mock import patch
import xml.etree.ElementTree as ET
import zipfile
from artefatos import pasta as pasta_artefatos
from recursos_distribuicao import selecionar, VERSAO_POLITICA

from PyInstaller.archive.readers import CArchiveReader

RAIZ = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def assinatura(code):
    """Comparação sem paths/linhas de debug; conserva bytecode, constantes e escopo."""
    if isinstance(code, types.CodeType):
        return (code.co_code, code.co_exceptiontable, code.co_names, code.co_varnames,
                code.co_freevars, code.co_cellvars, code.co_flags, code.co_argcount,
                code.co_posonlyargcount, code.co_kwonlyargcount,
                tuple(assinatura(c) for c in code.co_consts))
    if isinstance(code, (tuple, frozenset)):
        return type(code)(assinatura(c) for c in code)
    return code


def auditar_fontes(bundle):
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    sys.path.insert(0, str(RAIZ))
    import pygame
    import pygame.sysfont
    from ui import estilo
    pygame.font.init()
    fallback = bundle / "pygame" / pygame.font.get_default_font()
    assert fallback.is_file(), fallback
    texto = "Vigília — configurações, força, evolução: 0123456789"
    encontrados = {}
    for tipo, candidatos in (("titulo", estilo._FONTES_TITULO), ("texto", estilo._FONTES_TEXTO)):
        nome = estilo._primeira_fonte(candidatos)
        encontrados[tipo] = {"candidatos": candidatos, "selecionada_no_windows": nome,
                             "path_no_windows": pygame.font.match_font(nome) if nome else None}
    chamadas = []

    def construtor(path, size, bold, italic):
        chamadas.append(path)
        f = pygame.font.Font(path or str(fallback), size)
        f.set_bold(bold)
        f.set_italic(italic)
        return f

    # Simular ausência de TODAS as candidatas; carregar o fallback do próprio ZIP.
    with patch.object(estilo, "_fontes_ok", set()), patch.object(estilo, "_fonte_cache", {}), \
            patch.object(pygame.sysfont, "font_constructor", construtor):
        for f in (estilo.Fonte_titulo(30, True), estilo.Fonte_texto(22)):
            imagem = f.render(texto, True, (255, 255, 255))
            assert imagem.get_width() > 0 and imagem.get_height() > 0
            assert all(m is not None for m in f.metrics(texto)), "Glifo ausente no fallback"
    assert chamadas == [None, None], chamadas
    return dict(runtime="ui.estilo.fonte -> pygame.font.SysFont; fontes do sistema por nome",
                fontes_sistema=encontrados, fallback=str(fallback.relative_to(bundle)),
                fallback_sha256=sha(fallback), ausencia_das_candidatas="renderizacao e glifos aprovados",
                ttf_empacotados=[str(p.relative_to(bundle)) for p in bundle.rglob("*.ttf")],
                orbitron_no_zip=any(bundle.rglob("*Orbitron*.ttf")),
                pasta_fontes_raiz="Referências de desenvolvimento; não é o caminho de fontes tipográficas.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artefatos", type=Path)
    parser.add_argument("--zip", type=Path)
    parser.add_argument("--extrair", type=Path)
    parser.add_argument("--saida", type=Path)
    parser.add_argument("--usar-extraido", action="store_true", help="Verifica bytes contra o ZIP antes de reutilizar a extração")
    args = parser.parse_args()
    pacote = (args.zip or pasta_artefatos("releases", args.artefatos) / "ProfaneEcho_Expansao_RC1_Auditada_Windows.zip").resolve()
    extrair = (args.extrair or pasta_artefatos("temporarios", args.artefatos) / "_rc1_auditada_atual").resolve()
    saida = (args.saida or pasta_artefatos("revisoes", args.artefatos) / "auditoria_rc1.json").resolve()
    assert args.usar_extraido or not extrair.exists(), "A extração exige um diretório novo."
    with zipfile.ZipFile(pacote) as z:
        assert z.testzip() is None
        nomes = z.namelist()
        assert len(set(n.casefold() for n in nomes)) == len(nomes), "Entradas duplicadas no Windows"
        assert all((extrair / n).resolve().is_relative_to(extrair) for n in nomes)
        proibidos = {"saves.db", "configuracoes_usuario.json", "jogo.log", ".env", "thumbs.db", ".ds_store"}
        pastas_proibidas = {".git", ".venv", "__pycache__", ".pytest_cache"}
        suspeitos = [n for n in nomes if Path(n).name.lower() in proibidos
                     or Path(n).suffix.lower() in {".db", ".log", ".tmp", ".bak", ".mp4"}
                     or set(n.lower().split("/")) & pastas_proibidas]
        assert not suspeitos, suspeitos
        if args.usar_extraido:
            assert all((extrair/n).is_file() and (extrair/n).read_bytes() == z.read(n)
                       for n in nomes if not n.endswith("/")), "Extração difere do ZIP"
        else:
            z.extractall(extrair)
    raiz_zip = nomes[0].split("/")[0]
    release = extrair / raiz_zip
    jogo = release / "ProfaneEcho"
    bundle = jogo / "_internal"
    obrigatorios = [jogo / "ProfaneEcho.exe", bundle / "python314.dll", bundle / "base_library.zip",
                   bundle / "itens.json", release / "MANIFESTO.json", release / "LEIA-ME.txt",
                   release / "CREDITOS.md"]
    assert all(p.is_file() for p in obrigatorios), [str(p) for p in obrigatorios if not p.is_file()]
    assert (bundle / "pygame").is_dir()
    licencas_obrigatorias = [release / "LICENSE", release / "creditos/PYTHON_LICENSE.txt",
                            release / "creditos/pygame-ce-2.5.7/LGPL.txt",
                            release / "creditos/pygame-ce-2.5.7/ORIGEM.json",
                            release / "creditos/AUDITORIA_LICENCAS.csv", release / "creditos/CREDITOS_SONS.md",
                            bundle / "assets/sprites/_entrada/CREDITOS_E_LICENCAS.md"]
    assert all(p.is_file() for p in licencas_obrigatorias), [str(p) for p in licencas_obrigatorias if not p.is_file()]
    for href in re.findall(r"\]\(([^)]+)\)", (release / "CREDITOS.md").read_text(encoding="utf-8")):
        if not href.startswith(("https://", "http://")):
            assert (release / href).is_file(), href
    assert not (bundle / "fontes").exists(), "Referências de desenvolvimento fora da distribuição"
    assert sha(bundle / "itens.json") == sha(RAIZ / "itens.json")
    fontes = auditar_fontes(bundle)
    # Verificar todas as dependências TMX -> TSX -> imagem de forma independente.
    referencias = set()
    for mapa in (bundle / "assets/maps").glob("*.tmx"):
        for ts in ET.parse(mapa).getroot().findall("tileset"):
            arquivo = (mapa.parent / ts.get("source")).resolve() if ts.get("source") else mapa
            assert arquivo.is_file(), arquivo
            referencias.add(str(arquivo.relative_to(bundle)))
            raiz_ts = ET.parse(arquivo).getroot() if ts.get("source") else ts
            for img in raiz_ts.findall(".//image"):
                imagem = (arquivo.parent / img.get("source")).resolve()
                assert imagem.is_file(), imagem
                referencias.add(str(imagem.relative_to(bundle)))
    manifesto = json.loads((release / "MANIFESTO.json").read_text(encoding="utf-8"))
    assets = {}
    if "politica_assets" in manifesto:
        assert manifesto["politica_assets"] == VERSAO_POLITICA
        selecionados, excluidos = selecionar(RAIZ)
        assert manifesto["assets_excluidos"] == excluidos
        assert all(not (bundle / nome).exists() for nome in excluidos)
    else:
        selecionados = [p for p in (RAIZ / "assets").rglob("*") if p.is_file()
                        and not p.is_relative_to(RAIZ / "assets/sons/_entrada")]
    destinos_esperados = set()
    for p in selecionados:
        nome = str(p.relative_to(RAIZ))
        destino = bundle / manifesto["renomeados_no_staging"].get(nome, nome)
        destinos_esperados.add(destino)
        assets[nome] = destino.is_file() and sha(destino) == sha(p)
    assert all(assets.values()), [k for k, v in assets.items() if not v]
    assert {p for p in (bundle / "assets").rglob("*") if p.is_file()} == destinos_esperados
    arquivo = CArchiveReader(str(jogo / "ProfaneEcho.exe"))
    chave_pyz = next(k for k, v in arquivo.toc.items() if v[-1] == "z")
    pyz = arquivo.open_embedded_archive(chave_pyz)
    modulos = {}
    for nome in pyz.toc:
        candidatos = [RAIZ / (nome.replace(".", "/") + ".py"), RAIZ / nome.replace(".", "/") / "__init__.py"]
        fonte = next((p for p in candidatos if p.is_file()), None)
        if fonte is not None:
            esperado = compile(fonte.read_bytes(), str(fonte), "exec", optimize=0)
            modulos[nome] = assinatura(pyz.extract(nome)) == assinatura(esperado)
    modulos["main"] = assinatura(marshal.loads(arquivo.extract("main"))) == assinatura(
        compile((RAIZ / "main.py").read_bytes(), "main.py", "exec", optimize=0))
    assert all(modulos.values()), [n for n, ok in modulos.items() if not ok]
    resultado = dict(zip=str(pacote), bytes=pacote.stat().st_size, sha256=sha(pacote),
                     arquivos_zip=len(nomes), crc="ok", dados_pessoais="ausentes", extracao=str(jogo),
                     assets_verificados=len(assets), referencias_tmx_tsx=len(referencias),
                     itens_json_igual_ao_fonte=True,
                     licencas_creditos=[str(p.relative_to(release)) for p in licencas_obrigatorias],
                     arquivos_pessoais_temporarios_detectados=suspeitos,
                     fontes=fontes,
                     modulos_iguais_ao_fonte=modulos, manifesto=manifesto,
                     observacao="Inspeção do ZIP/bytecode/recursos; não é execução do jogo.")
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Pacote íntegro: {len(nomes)} arquivos, {len(assets)} assets, {len(modulos)} módulos conferidos.")


if __name__ == "__main__":
    main()
