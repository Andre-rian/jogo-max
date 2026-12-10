"""Capturas locais e benchmark reproduzível, sem acessar saves/preferências pessoais.

--raiz permite capturar a cópia anterior com exatamente os mesmos enquadramentos.
O benchmark inclui update, desenho e flip, com SDL dummy por padrão, sem limite
de FPS. Reposição de HP é uma fixture de medição, não uma prova de balanceamento.
"""
import argparse
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import statistics
import sys
from time import perf_counter
from unittest.mock import patch
import xml.etree.ElementTree as ET

PONTOS = (
    ("01_celas", "bloco_celas_esquecidas", 80, 10),
    ("02_arsenal_acesso", "antigo_arsenal_guardas", 55, 18),
    ("03_corredores_acesso", "corredores_profundos", 58, 18),
    ("04_arena", "arena_chefe", 10, 18),
)
NOVOS = (
    ("05_deposito", "antigo_arsenal_guardas", 57, 30),
    ("06_galeria_inferior", "corredores_profundos", 64, 28),
    ("07_alcova", "corredores_profundos", 86, 38),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raiz", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--antes", action="store_true")
    parser.add_argument("--benchmark", action="store_true")
    args = parser.parse_args()
    raiz, saida = args.raiz.resolve(), args.saida.resolve()
    saida.mkdir(parents=True, exist_ok=True)
    os.chdir(raiz)
    sys.path.insert(0, str(raiz))
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    import pygame
    from core.game_scene import Gamescene
    from world.niveis import SALAS_BETA

    pygame.init()
    tela = pygame.display.set_mode((1280, 720))
    random.seed(25)
    cena = Gamescene(tela)

    def posicionar(sala, col, linha):
        cena._carregar_sala(sala)
        cena.player.rect.topleft = (col * 32, linha * 32)
        cena.player.vel.xy = (0, 0)
        cena.tutorial_contextual = None
        cena.hud.limpar_mensagem()
        for _ in range(100):
            cena.camera.atualizar(cena.player.rect)

    estado = {}
    for sala in SALAS_BETA:
        path = raiz / "assets/maps" / (sala + ".tmx")
        root = ET.parse(path).getroot()
        estado[sala] = {
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "tiles": [int(root.get("width")), int(root.get("height"))],
            "objetos": [dict(o.attrib, propriedades={p.get("name"): p.get("value")
                        for p in o.findall("properties/property")})
                        for o in root.findall("objectgroup/object")],
        }
    (saida / "mapas.json").write_text(json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8")
    for nome, sala, col, linha in PONTOS + (() if args.antes else NOVOS):
        posicionar(sala, col, linha)
        for ligado in ((False,) if args.antes else (False, True)):
            cena.efeitos_visuais = ligado
            cena.desenhar()
            sufixo = "ligados" if ligado else "desligados"
            pygame.image.save(tela, str(saida / f"{nome}_{sufixo}.png"))

    if not args.antes:
        from core.menu import MenuInicial
        from ui.estilo import definir_escala_texto
        for escala, sufixo in ((1.0, "100"), (1.5, "150")):
            definir_escala_texto(escala)
            menu = MenuInicial(tela, None)
            menu._ir_para_opcoes()
            menu.aba_opcoes = "video"
            menu.desenhar()
            pygame.image.save(tela, str(saida / f"08_opcoes_visuais_{sufixo}.png"))
        definir_escala_texto(1.0)

    if args.benchmark:
        medidas = []
        # Pontos equivalentes na rota principal + área nova mais profunda.
        pontos = PONTOS[1:3] + (() if args.antes else NOVOS)
        for nome, sala, col, linha in pontos:
            amostras = {False: [], True: []}
            amostras_efeitos = {False: [], True: []}
            for rodada in range(3):
                # Alternar a ordem reduz o viés de aquecimento da máquina.
                for ligado in ((False, True) if rodada % 2 == 0 else (True, False)):
                    if args.antes and ligado:
                        continue
                    random.seed(25)
                    posicionar(sala, col, linha)
                    cena.efeitos_visuais = ligado
                    custo_efeito = [0.0]
                    if hasattr(cena, "atmosfera"):
                        desenhar_efeitos = cena.atmosfera.desenhar

                        def medir_efeitos(*args, **kwargs):
                            inicio = perf_counter()
                            desenhar_efeitos(*args, **kwargs)
                            custo_efeito[0] = (perf_counter() - inicio) * 1000

                        cena.atmosfera.desenhar = medir_efeitos
                    with patch("pygame.key.get_pressed", return_value=defaultdict(bool)):
                        for frame in range(210):
                            inicio = perf_counter()
                            pygame.event.pump()
                            cena.player.hp = cena.player.hp_max
                            cena.atualizar([])
                            cena.desenhar()
                            pygame.display.flip()
                            tempo = (perf_counter() - inicio) * 1000
                            if frame >= 30:
                                amostras[ligado].append(tempo)
                                amostras_efeitos[ligado].append(custo_efeito[0])
            for ligado, tempos in amostras.items():
                if not tempos:
                    continue
                media = statistics.mean(tempos)
                medidas.append(dict(cenario=nome, efeitos=ligado, frames=len(tempos),
                                    media_ms=round(media, 3), fps_sem_limite=round(1000 / media, 1),
                                    custo_efeitos_ms=round(statistics.mean(amostras_efeitos[ligado]), 4),
                                    p95_ms=round(sorted(tempos)[int(len(tempos)*.95)], 3)))
        resultado = dict(python=platform.python_version(), pygame=pygame.version.ver,
                         plataforma=platform.platform(), driver=pygame.display.get_driver(),
                         resolucao=[1280, 720], zoom=1.35,
                         metodo="3 rodadas alternadas, 30 frames de aquecimento + 180 medidos; update/draw/flip; HP reposto; sem Clock.tick",
                         medidas=medidas)
        (saida / "fps.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
    pygame.quit()


if __name__ == "__main__":
    main()
