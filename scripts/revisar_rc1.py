"""Capturas e benchmarks automatizados de revisão; não altera a lógica da RC1.

SDL dummy, 1280x720. Fixtures de captura posicionam atores; benchmarks repõem HP
para sustentar a carga de combate. Não equivalem a jogar o executável nem a uma
avaliação visual humana. A campanha sem essas fixtures é validada separadamente.
"""
import argparse
from collections import defaultdict
import csv
import json
import math
import os
from pathlib import Path
import platform
import random
import statistics
import sys
from time import perf_counter
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame
from core.game_scene import Gamescene
from core.audio import audio
from entities.objetos.item import get_item

AREAS = {
    "deposito": ("antigo_arsenal_guardas", 57, 32, "skeleton", (48, 31)),
    "galeria": ("corredores_profundos", 64, 30, "flying_eye", (53, 29)),
    "alcova": ("corredores_profundos", 81, 40, "mushroom", (89, 39)),
    "chefe": ("arena_chefe", 22, 20, "boss_carrasco", None),
}


def preparar(tela, area, efeitos):
    random.seed(25)
    sala, col, piso, tipo, _ = AREAS[area]
    s = Gamescene(tela, sala_teste=sala, preferencias={"video": {"efeitos_visuais": efeitos}})
    s.player.equipar(get_item(1))
    s.player.rect.midbottom = (col*32+16, piso*32)
    s.player.vel.xy = (0, 0)
    s.hud.limpar_mensagem()
    s.tutorial_contextual = None
    alvo = next(i for i in s.inimigos if i.SOM_ID == tipo and (area == "chefe" or i.rect.y > 640))
    for _ in range(100):
        s.camera.atualizar(s.player.rect)
    return s, alvo


def teclas_combate(s, alvo, frame):
    p = s.player
    delta = alvo.rect.centerx - p.rect.centerx
    contornar = getattr(alvo, "_escudo_ativo", False) and (delta < 0) == alvo.olhando_dir
    keys = []
    if abs(delta) > 58 or contornar or p.olhando_dir != (delta > 0):
        keys.append(pygame.K_d if delta > 0 else pygame.K_a)
    if p.stamina > 24 and not contornar and frame % 40 < 22:
        keys.append(pygame.K_k)
    return keys


def capturar(saida, tela):
    destino = saida / "capturas"
    destino.mkdir(exist_ok=True)
    registro = []
    for area in ("deposito", "galeria", "alcova"):
        for tipo in ("area", "combate", "recompensa"):
            estados = []
            for efeitos in (False, True):
                s, alvo = preparar(tela, area, efeitos)
                keys = defaultdict(bool)
                with patch("pygame.key.get_pressed", return_value=keys):
                    if tipo == "recompensa":
                        # Composição de arte isolada; os percursos reais comprovam a coleta após combate.
                        s.inimigos.clear()
                        col, linha = AREAS[area][4]
                        bau = next(b for b in s.baus if (b.col, b.linha) == (col, linha))
                        s.player.rect.midbottom = (col*32+16, (linha+1)*32)
                        keys[pygame.K_e] = True
                        s.atualizar([])
                        keys.clear()
                        for _ in range(40):
                            s.atualizar([])
                        assert (s.sala_atual, col, linha) in s.baus_abertos
                    elif tipo == "combate":
                        for frame in range(800):
                            s.player.hp = s.player.hp_max
                            keys.clear()
                            keys.update({k: True for k in teclas_combate(s, alvo, frame)})
                            antes = alvo.hp
                            s.atualizar([])
                            if alvo.hp < antes:
                                break
                        else:
                            raise AssertionError(f"Sem impacto no encontro {area}")
                    else:
                        for _ in range(20):
                            s.atualizar([])
                for _ in range(90):
                    s.camera.atualizar(s.player.rect)
                estado = dict(player=list(s.player.rect), hp=s.player.hp, inimigo_hp=alvo.hp,
                              camera=list(s.camera.offset), inventario=s.player.inventario)
                estados.append(estado)
                with patch("pygame.time.get_ticks", return_value=7200):
                    s.desenhar()
                nome = f"{area}_{tipo}_{'ligados' if efeitos else 'desligados'}.png"
                pygame.image.save(tela, destino / nome)
                registro.append(dict(arquivo="capturas/"+nome, area=area, tipo=tipo,
                                     efeitos=efeitos, resolucao=list(tela.get_size()), estado=estado))
            assert estados[0] == estados[1], (area, tipo, "Par visual com estados diferentes")
    (saida / "capturas.json").write_text(json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8")
    print("18 capturas 1280x720; pares com estado/câmera idênticos.")


def estatisticas(tempos):
    ordenados = sorted(tempos)
    maior_1s = max(sum(tempos[i:i+60]) for i in range(len(tempos)-59))
    sequencia = maior_sequencia = 0
    for t in tempos:
        sequencia = sequencia+1 if t > 1000/60 else 0
        maior_sequencia = max(maior_sequencia, sequencia)
    return dict(frames=len(tempos), fps_medio=1000/statistics.mean(tempos),
                fps_minimo_frame=1000/max(tempos), fps_minimo_janela_60_frames=60000/maior_1s,
                frame_max_ms=max(tempos), p95_ms=ordenados[int(len(tempos)*.95)],
                p99_ms=ordenados[int(len(tempos)*.99)],
                fps_1pct_low=1000/statistics.mean(ordenados[-max(1, math.ceil(len(tempos)*.01)):]),
                acima_16_67ms=sum(t > 1000/60 for t in tempos),
                acima_33_33ms=sum(t > 1000/30 for t in tempos),
                acima_50ms=sum(t > 50 for t in tempos), sequencia_acima_16_67ms=maior_sequencia)


def benchmark(saida, tela):
    medidas, linhas = [], []
    cenarios = [("exploracao", a) for a in ("deposito", "galeria", "alcova")]
    cenarios += [("combate", a) for a in AREAS]
    for tipo, area in cenarios:
        for rodada in range(2):
            for efeitos in ((False, True) if rodada == 0 else (True, False)):
                s, alvo = preparar(tela, area, efeitos)
                if tipo == "exploracao":
                    # Movimentação segura dentro do desvio; IA dos demais atores continua ativa.
                    col = {"deposito": 65, "galeria": 54, "alcova": 64}[area]
                    piso = 40 if area == "alcova" else AREAS[area][2]
                    s.player.rect.midbottom = (col*32+16, piso*32)
                centro = s.player.rect.centerx
                direita = True
                keys = defaultdict(bool)
                tempos, dano_dado, dano_recebido, projeteis_max = [], 0, 0, 0
                with patch("pygame.key.get_pressed", return_value=keys):
                    for frame in range(450):
                        keys.clear()
                        if tipo == "combate":
                            keys.update({k: True for k in teclas_combate(s, alvo, frame)})
                        else:
                            if s.player.rect.centerx >= centro+28:
                                direita = False
                            elif s.player.rect.centerx <= centro-28:
                                direita = True
                            keys[pygame.K_d if direita else pygame.K_a] = True
                        # Fixture de carga sustentada: impede morte e troca de cena.
                        s.player.hp = s.player.hp_max
                        alvo.hp = alvo.hp_max
                        hp, hp_alvo = s.player.hp, alvo.hp
                        inicio = perf_counter()
                        pygame.event.pump()
                        audio.atualizar()
                        s.atualizar([])
                        s.desenhar()
                        pygame.display.flip()
                        ms = (perf_counter()-inicio)*1000
                        if frame >= 90:
                            tempos.append(ms)
                            dano_dado += max(0, hp_alvo-alvo.hp)
                            dano_recebido += max(0, hp-s.player.hp)
                            projeteis_max = max(projeteis_max, len(s.projeteis))
                            linhas.append((tipo, area, rodada, int(efeitos), frame-90, ms))
                if tipo == "combate":
                    assert dano_dado > 0, (area, "Combate não aplicou dano")
                m = dict(tipo=tipo, area=area, rodada=rodada, efeitos=efeitos,
                         dano_dado=dano_dado, dano_recebido=dano_recebido,
                         projeteis_max=projeteis_max, zoom=s.camera.zoom, **estatisticas(tempos))
                medidas.append(m)
        print(f"Medido: {tipo}/{area}", flush=True)
    with (saida / "frames_benchmark.csv").open("w", newline="", encoding="utf-8") as arquivo:
        w = csv.writer(arquivo)
        w.writerow(("tipo", "area", "rodada", "efeitos", "frame", "ms"))
        w.writerows(linhas)
    resumo = []
    for tipo, area in cenarios:
        for efeitos in (False, True):
            tempos = [r[5] for r in linhas if r[:2] == (tipo, area) and r[3] == int(efeitos)]
            agregado = estatisticas(tempos)
            rodadas = [m for m in medidas if (m["tipo"], m["area"], m["efeitos"]) == (tipo, area, efeitos)]
            # Uma janela/sequência nunca atravessa a reinicialização entre rodadas.
            agregado["fps_minimo_janela_60_frames"] = min(m["fps_minimo_janela_60_frames"] for m in rodadas)
            agregado["sequencia_acima_16_67ms"] = max(m["sequencia_acima_16_67ms"] for m in rodadas)
            resumo.append(dict(tipo=tipo, area=area, efeitos=efeitos, **agregado))
    dados = dict(driver=pygame.display.get_driver(), resolucao=[1280, 720],
                 python=sys.version, pygame=pygame.version.ver, plataforma=platform.platform(),
                 metodo="Automatizado SDL dummy; 2 rodadas alternadas, 90 frames de aquecimento e 360 medidos por rodada; update/draw/flip e áudio dummy; sem Clock.tick; HP reposto em fixture; nenhuma avaliação perceptiva humana",
                 minimo="1000/maior tempo de um frame; janela de 60 frames também informada",
                 resumo=resumo, rodadas=medidas)
    (saida / "benchmark.json").write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("modo", choices=("arte", "benchmark"))
    parser.add_argument("--saida", type=Path, required=True)
    args = parser.parse_args()
    saida = args.saida.resolve()
    saida.mkdir(parents=True, exist_ok=True)
    os.chdir(RAIZ)
    pygame.init()
    tela = pygame.display.set_mode((1280, 720))
    if args.modo == "arte":
        capturar(saida, tela)
    else:
        audio.inicializar()
        benchmark(saida, tela)
        audio.stop_all_sfx()
    pygame.quit()


if __name__ == "__main__":
    main()
