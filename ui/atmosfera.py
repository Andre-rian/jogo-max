"""Atmosfera em software: atlas pequenos reutilizados e composição atrás dos atores.

Não modifica sprites, Ecofocos, HUD, física ou o gerador aleatório do combate.
Desligado, o método retorna sem desenhar nem criar superfícies.
"""
from functools import lru_cache
import math

import pygame


@lru_cache(maxsize=3)
def _halos(raio, cor):
    """Oito intensidades suaves, pré-renderizadas uma vez por tipo de luz."""
    resultado = []
    for nivel in range(8):
        surf = pygame.Surface((raio * 2, raio * 2)).convert()
        # Anéis opacos sobre preto: BLEND_RGB_ADD usa preto como transparência.
        for r in range(raio, 0, -1):
            peso = (1 - r / raio) ** 2 * (0.72 + nivel * 0.04)
            pygame.draw.circle(surf, tuple(round(c * peso) for c in cor), (raio, raio), r)
        resultado.append(surf)
    return tuple(resultado)


class Atmosfera:
    MAX_LUZES_VISIVEIS = 12
    MAX_PARTICULAS = 14

    def __init__(self, sala, tochas, objetos):
        self.profunda = sala == "corredores_profundos"
        self.luzes = [(t.rect.centerx, t.rect.top + 12, "tocha") for t in tochas]
        self.luzes.extend((int(o["x"]) + 16, int(o["y"]) + 16, "eco")
                          for o in objetos or [] if o["tipo"] == "luz_profana")
        self._sombra = None
        self._sombra_chave = None
        self.luzes_desenhadas = 0

    def desenhar(self, vista, camera, ligado=True, tempo=None):
        self.luzes_desenhadas = 0
        if not ligado:
            return
        tempo = pygame.time.get_ticks() / 1000 if tempo is None else tempo
        ox, oy = int(camera.offset.x), int(camera.offset.y)
        w, h = vista.get_size()
        if self.profunda:
            subterraneo = oy > 640
            chave = (w, h, subterraneo)
            if chave != self._sombra_chave:
                faixa = pygame.Surface((1, 64)).convert()
                for y in range(64):
                    perda = 3 + y // 12 + (3 if subterraneo else 0)
                    faixa.set_at((0, y), (255-perda, 254-perda, 255-perda//2))
                self._sombra = pygame.transform.scale(faixa, (w, h))
                self._sombra_chave = chave
            vista.blit(self._sombra, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        visivel = pygame.Rect(ox, oy, w, h)
        for x, y, tipo in self.luzes:
            raio = 72 if tipo == "tocha" else 48
            area = pygame.Rect(x-raio, y-raio, raio*2, raio*2)
            if not visivel.colliderect(area):
                continue
            cor = (38, 19, 6) if tipo == "tocha" else (21, 9, 34)
            fase = x * 0.013 + y * 0.007
            nivel = max(0, min(7, round(3.5 + 3.5 * math.sin(tempo * 0.8 + fase))))
            vista.blit(_halos(raio, cor)[nivel], (area.x-ox, area.y-oy),
                       special_flags=pygame.BLEND_RGB_ADD)
            self.luzes_desenhadas += 1
            if self.luzes_desenhadas >= self.MAX_LUZES_VISIVEIS:
                break
        if self.profunda:
            # Poucos pixels, em duas profundidades, sem RNG nem alocação por partícula.
            for i in range(self.MAX_PARTICULAS):
                plano = 0.93 if i % 2 else 1.0
                x = int((i * 197 + math.sin(tempo * .18 + i) * 7 - ox * plano) % w)
                y = int((i * 89 - tempo * (1.5 + i % 3) - oy * plano) % h)
                pygame.draw.circle(vista, (68, 62, 81) if i % 2 else (44, 44, 59), (x, y), 1)
