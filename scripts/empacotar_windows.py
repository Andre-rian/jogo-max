"""Cria a beta final portátil em destino NOVO, preservando releases anteriores.

python scripts/empacotar_windows.py --destino <pasta-nova>
Requer PyInstaller instalado. Staging e work ficam em pasta temporária identificada
para auditoria; assets originais, saves e configurações pessoais nunca são copiados.
"""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile
from artefatos import pasta as pasta_artefatos
from recursos_distribuicao import selecionar, VERSAO_POLITICA

RAIZ = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artefatos", type=Path)
    parser.add_argument("--destino", type=Path)
    args = parser.parse_args()
    destino = (args.destino or pasta_artefatos("releases", args.artefatos) / "ProfaneEcho_Beta_Final_v1.0.1_Windows").resolve()
    # A versão pode conter pontos (v1.0); acrescentar a extensão sem truncar o nome.
    pacote = destino.parent / (destino.name + ".zip")
    if destino.exists() or pacote.exists() or destino.is_relative_to(RAIZ):
        parser.error("Use um destino inexistente fora do repositório; nenhum pacote será substituído.")
    temporarios = pasta_artefatos("temporarios", args.artefatos)
    temporarios.mkdir(parents=True, exist_ok=True)
    trabalho = Path(tempfile.mkdtemp(prefix="pe_expansao_", dir=temporarios))
    stage = trabalho / "dados"
    renomeados = {}

    def copiar(origem, destino_arquivo):
        path = Path(destino_arquivo)
        if path.is_relative_to(stage / "assets/sons") and len(path.name) > 100:
            nome = "ambiencia_" + hashlib.sha256(path.name.encode()).hexdigest()[:12] + path.suffix
            novo = path.with_name(nome)
            renomeados[str(path.relative_to(stage))] = str(novo.relative_to(stage))
            path = novo
        path.parent.mkdir(parents=True, exist_ok=True)
        return shutil.copy2(origem, path)

    # Normalizar durante a cópia: criar o nome longo antes de renomear já falha
    # em instalações Windows com MAX_PATH habilitado.
    incluidos, excluidos = selecionar(RAIZ)
    for origem in incluidos:
        copiar(origem, stage / origem.relative_to(RAIZ))
    # "fontes/" contém referências/documentos de desenvolvimento, não tipografia.
    # SysFont usa fontes do Windows e o fallback pygame/freesansbold.ttf do hook.
    shutil.copy2(RAIZ / "itens.json", stage / "itens.json")
    comando = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--onedir", "--windowed",
               "--name", "ProfaneEcho", "--distpath", str(destino),
               "--workpath", str(trabalho / "work"), "--specpath", str(trabalho),
               "--add-data", f"{stage / 'assets'};assets",
               "--add-data", f"{stage / 'itens.json'};.", str(RAIZ / "main.py")]
    log = trabalho / "build.log"
    with log.open("w", encoding="utf-8") as arquivo:
        subprocess.run(comando, cwd=RAIZ, stdout=arquivo, stderr=subprocess.STDOUT, check=True)
    creditos = (RAIZ / "docs/CREDITOS.md").read_text(encoding="utf-8")
    creditos = creditos.replace("../assets/sprites/", "ProfaneEcho/_internal/assets/sprites/")
    creditos = creditos.replace("audio/AUDITORIA_LICENCAS.csv", "creditos/AUDITORIA_LICENCAS.csv")
    creditos = creditos.replace("../assets/sons/_entrada/CREDITOS_E_LICENCAS.md", "creditos/CREDITOS_SONS.md")
    creditos = creditos.replace("../assets/sons/_config/", "ProfaneEcho/_internal/assets/sons/_config/")
    creditos = creditos.replace("(AUTORIZACAO_ONE_MORE_TRY.md)", "(creditos/AUTORIZACAO_ONE_MORE_TRY.md)")
    creditos = creditos.replace("(audio/DISTRIBUICAO_FINAL_20261211.json)", "(creditos/DISTRIBUICAO_FINAL_20261211.json)")
    (destino / "CREDITOS.md").write_text(creditos, encoding="utf-8")
    (destino / "creditos").mkdir()
    shutil.copy2(RAIZ / "LICENSE", destino / "LICENSE")
    shutil.copy2(Path(sys.base_prefix) / "LICENSE.txt", destino / "creditos/PYTHON_LICENSE.txt")
    shutil.copytree(RAIZ / "docs/distribuicao/pygame-ce-2.5.7", destino / "creditos/pygame-ce-2.5.7")
    shutil.copy2(RAIZ / "docs/audio/AUDITORIA_LICENCAS.csv", destino / "creditos/AUDITORIA_LICENCAS.csv")
    shutil.copy2(RAIZ / "assets/sons/_entrada/CREDITOS_E_LICENCAS.md", destino / "creditos/CREDITOS_SONS.md")
    shutil.copy2(RAIZ / "docs/AUTORIZACAO_ONE_MORE_TRY.md", destino / "creditos/AUTORIZACAO_ONE_MORE_TRY.md")
    shutil.copy2(RAIZ / "docs/audio/DISTRIBUICAO_FINAL_20261211.json", destino / "creditos/DISTRIBUICAO_FINAL_20261211.json")
    (destino / "LEIA-ME.txt").write_text(
        "Profane Echo — The Last Dance / Beta Final v1.0.1\n"
        "Preparada em 11/12/2026; avaliação escolar em 12/12/2026.\n\n"
        "Explore celas e corredores de um calabouço, obtenha a Espada Longa,\n"
        "enfrente inimigos, evolua no Ecofoco e derrote o chefe da beta.\n\n"
        "INSTALAÇÃO E EXECUÇÃO\n"
        "Extraia o ZIP inteiro em uma pasta gravável, como Documentos.\n"
        "Execute ProfaneEcho/ProfaneEcho.exe. Não requer Python instalado.\n"
        "Mantenha a pasta _internal junto do executável.\n"
        "Se o Windows bloquear a execução, registre a mensagem e encaminhe\n"
        "ao responsável pelo computador; não desative as proteções.\n\n"
        "CONTROLES\n"
        "A/D mover; W/S escadas; Espaço pular; S+Espaço descer plataformas;\n"
        "E interagir; K atacar (segure para golpe carregado); F poção;\n"
        "I inventário; ESC pausar/voltar; setas/Enter e mouse nos menus.\n"
        "Opções > Visuais: Efeitos visuais Ligados/Desligados.\n\n"
        "ROTEIRO PARA AVALIAÇÃO\n"
        "Jogar > slot vazio (Novo Jogo) > Bloco das Celas Esquecidas >\n"
        "Antigo Arsenal dos Guardas > Corredores Profundos >\n"
        "Arena do Chefe > Fim da Beta.\n"
        "Interaja com os baús para obter a espada e os frascos de poção.\n"
        "Explore o depósito do Arsenal e a galeria inferior com alcova\n"
        "dos Corredores pelas escadas no piso; ambos permitem retornar.\n"
        "No Ecofoco, teste descansar e evoluir atributos com Ecos suficientes.\n"
        "Pausa > Salvar grava a partida quando o estado do jogo permite.\n\n"
        "RELÍQUIAS DO RECOMEÇO (OPCIONAIS)\n"
        "Três colecionáveis únicos estão escondidos nas Celas, no Arsenal\n"
        "e nos Corredores. Consulte a aba Chaves do inventário.\n"
        "São uma homenagem a One More Try e PeLezin, de outro grupo do\n"
        "IFRN Campus Caicó; não concedem bônus de combate.\n\n"
        "DADOS E CRÉDITOS\n"
        "Saves, preferências e log são criados ao lado do executável.\n"
        "O pacote é entregue sem dados pessoais. Para transferir uma partida,\n"
        "feche o jogo e faça uma cópia de saves.db e configuracoes_usuario.json.\n"
        "Tecnologias: Python, pygame-ce/SDL, NumPy, SQLite, Tiled e PyInstaller.\n"
        "Consulte CREDITOS.md, LICENSE e creditos/ para atribuições e licenças.\n"
        "A beta estável e a RC1 auditada permanecem guardadas separadamente.\n",
        encoding="utf-8")
    manifesto = {"estado": "beta final para entrega escolar", "data": "2026-12-11",
                 "versao": "Profane Echo - The Last Dance / Beta Final v1.0.1", "python": sys.version,
                 "dependencias": {n: importlib.metadata.version(n) for n in ("pygame-ce", "numpy", "pyinstaller")},
                 "renomeados_no_staging": renomeados,
                 "politica_assets": VERSAO_POLITICA,
                 "assets_excluidos": excluidos,
                 "reliquias_one_more_try": [11, 12, 13],
                 "mapas_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                  for p in (RAIZ / "assets/maps").glob("*.tmx")}}
    (destino / "MANIFESTO.json").write_text(json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8")
    with zipfile.ZipFile(pacote, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as arquivo:
        for path in sorted(destino.rglob("*")):
            if path.is_file():
                arquivo.write(path, path.relative_to(destino.parent))
    print(json.dumps({"pasta": str(destino), "zip": str(pacote), "log": str(log),
                      "bytes": pacote.stat().st_size,
                      "sha256": hashlib.sha256(pacote.read_bytes()).hexdigest()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
