"""Valida recursos da candidata fora do repo usando Python e o código-fonte atual.

Não substitui o smoke test do executável. Simula _MEIPASS para verificar caminhos,
percorre a campanha com os recursos empacotados e usa somente SQLite temporário.
"""
import argparse
import json
import logging
import os
from pathlib import Path
import sys

RAIZ = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pasta", type=Path, help="Pasta ProfaneEcho contendo exe e _internal")
    parser.add_argument("--saida", type=Path, required=True)
    args = parser.parse_args()
    pasta, saida = args.pasta.resolve(), args.saida.resolve()
    bundle = pasta / "_internal"
    assert (pasta / "ProfaneEcho.exe").is_file()
    assert (bundle / "assets/maps/corredores_profundos.tmx").is_file()
    assert (bundle / "itens.json").is_file()
    assert (bundle / "pygame/freesansbold.ttf").is_file()  # fallback real de SysFont
    sys.path.insert(0, str(RAIZ))
    sys.frozen = True
    sys._MEIPASS = str(bundle)
    sys.executable = str(pasta / "ProfaneEcho.exe")
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    import pygame
    # O próprio main estabelece o cwd; não corrigir externamente um bundle quebrado.
    import main as entrada
    from core.runtime import caminho_persistente
    from core.audio import audio
    from scripts.validar_one_more_try import PartidaOneMoreTry, RELIQUIAS
    from ui.sprites_itens import obter_sprite_item
    from core import preferencias
    from tempfile import TemporaryDirectory

    assert Path.cwd() == bundle
    assert caminho_persistente("saves.db") == pasta / "saves.db"
    pygame.init()
    tela = pygame.display.set_mode((1280, 720))
    avisos = []

    class Coletor(logging.Handler):
        def emit(self, record):
            if record.levelno >= logging.WARNING:
                avisos.append(record.getMessage())

    coletor = Coletor()
    logging.getLogger().addHandler(coletor)
    audio.inicializar()
    for item_id in RELIQUIAS:
        sprite = obter_sprite_item(item_id)
        assert sprite is not None and sprite.get_size() == (48, 48), item_id
    partida = PartidaOneMoreTry(tela)
    resultado = partida.executar()
    with TemporaryDirectory(prefix="pe_config_pacote_") as tmp:
        path = Path(tmp) / "config.json"
        prefs = preferencias.normalizar({"video": {"efeitos_visuais": False}})
        assert preferencias.salvar(prefs, path)
        assert preferencias.carregar(path) == prefs
    # Partida completa acima desenha pouco sem capturas; inspecionar os quatro mapas.
    from world.niveis import SALAS_BETA
    for sala in SALAS_BETA:
        partida.scene.fim_beta = None
        partida.scene._carregar_sala(sala)
        partida.scene.desenhar()
    faltantes = [m for m in avisos if any(p in m.lower() for p in
                 ("não foi possível carregar", "nao foi possivel carregar", "placeholder", "não encontrado", "nao encontrado"))]
    assert not faltantes, faltantes
    resultado.update(metodo_pacote="Python/codigo-fonte + recursos empacotados, _MEIPASS simulado; nao executa o .exe",
                     cwd=str(Path.cwd()), persistencia=str(caminho_persistente("saves.db")), avisos=avisos)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    logging.getLogger().removeHandler(coletor)
    audio.stop_all_sfx()
    pygame.quit()
    print("Recursos da distribuicao e campanha completa: OK. Executavel requer smoke test separado.")


if __name__ == "__main__":
    main()
