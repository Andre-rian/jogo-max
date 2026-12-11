"""Eventos Win32/SDL reais em janela oculta; não é uma avaliação visual humana.

Valida SCALED em janela e tela cheia sem mover o cursor global ou acessar saves
pessoais. O mesmo fluxo percorre os botões desenhados da pausa e evolui os quatro
atributos no Ecofoco em 100%, 125% e 150%, salvando em SQLite temporário.
"""
import argparse
from collections import defaultdict
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
os.environ['SDL_VIDEODRIVER'] = 'windows'
os.environ['SDL_AUDIODRIVER'] = 'dummy'

import pygame
from core.game_scene import Gamescene
from core.menu_fogueira import MenuFogueira, custo_nivel
from save_manager import Savemaneger
from ui.estilo import definir_escala_texto
from ui.overlays import layout_pausa
from world.niveis import SALAS_BETA


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--saida', type=Path, required=True)
    args = parser.parse_args()
    pygame.init()
    resultados = []
    user32 = ctypes.windll.user32
    user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    try:
        for fullscreen in (False, True):
            flags = pygame.SCALED | pygame.HIDDEN | (pygame.FULLSCREEN if fullscreen else 0)
            tela = pygame.display.set_mode((1280, 720), flags)
            hwnd = pygame.display.get_wm_info()['window']
            pygame.event.pump()
            time.sleep(.1)
            tamanho = pygame.display.get_window_size()

            def enviar(pos, clique=False):
                pygame.event.clear()
                w, h = pygame.display.get_window_size()
                fator = min(w / 1280, h / 720)
                x = round((w - 1280 * fator) / 2 + pos[0] * fator)
                y = round((h - 720 * fator) / 2 + pos[1] * fator)
                packed = x | y << 16
                assert user32.PostMessageW(hwnd, 0x200, 0, packed)
                if clique:
                    assert user32.PostMessageW(hwnd, 0x201, 1, packed)
                    assert user32.PostMessageW(hwnd, 0x202, 0, packed)
                eventos = []
                for _ in range(15):
                    pygame.event.pump()
                    eventos.extend(pygame.event.get())
                    tipo = pygame.MOUSEBUTTONDOWN if clique else pygame.MOUSEMOTION
                    if any(e.type == tipo for e in eventos):
                        break
                    time.sleep(.01)
                mouse = [e for e in eventos if e.type == tipo]
                assert mouse, ('SDL nao recebeu evento Win32', fullscreen, pos)
                # Após WM_MOUSEMOVE o SDL pode sincronizar o cursor físico que
                # está fora desta janela oculta. Verificamos o primeiro evento
                # nativo enviado, sem mover o cursor do usuário para o teste.
                assert all(abs(mouse[0].pos[i] - pos[i]) <= 2 for i in (0, 1)), (pos, mouse[0].pos, tamanho)
                return [mouse[0]]

            for escala in (1, 1.25, 1.5):
                definir_escala_texto(escala)
                cena = Gamescene(tela)
                cena.pausado = True
                acionados = []
                cena._ativar_opcao_pausa = lambda: acionados.append(cena.opcao_pausa_selecionada)
                for i, rect in layout_pausa(cena.opcoes_pause)[1]:
                    cena._atualizar_pausa(enviar(rect.center))
                    assert cena.opcao_pausa_selecionada == i
                    cena._atualizar_pausa(enviar(rect.center, True))
                    assert acionados[-1] == i
                    cena.desenhar()
                    pygame.display.flip()
                cena.pausado = False
                cena._carregar_sala(SALAS_BETA[2])
                cena.inimigos.clear()
                foco = cena.fogueiras[0]
                cena.player.rect.midbottom = foco.rect.midbottom
                cena.player.ecos = 100000
                with patch('pygame.key.get_pressed', return_value=defaultdict(bool, {pygame.K_e: True})):
                    cena.atualizar([])
                menu = cena.menu_fogueira
                assert menu.aberto
                menu.atualizar(enviar(menu._rects_menu_principal()[1][1].center, True))
                assert menu.estado == MenuFogueira.LEVEL_UP
                p = cena.player
                for idx, atributo in enumerate(('vigor', 'resistencia', 'forca', 'destreza')):
                    antes, nivel, ecos = getattr(p, atributo), p.nivel, p.ecos
                    menu.atualizar(enviar(menu._rects_levelup_atributos()[idx][1].center))
                    assert menu.atributo_selecionado == idx
                    menu.atualizar(enviar(menu._rects_levelup_botoes()[idx][2].center, True))
                    menu.atualizar(enviar(menu._rect_levelup_confirmar().center, True))
                    assert getattr(p, atributo) == antes + 1 and p.nivel == nivel + 1
                    assert p.ecos == ecos - custo_nivel(nivel)
                    cena.desenhar()
                    pygame.display.flip()
                menu.atualizar(enviar(menu._rects_levelup_botoes()[0][2].center, True))
                p.ecos = 0
                nivel = p.nivel
                menu.atualizar(enviar(menu._rect_levelup_confirmar().center, True))
                assert p.nivel == nivel and p.ecos == 0
                with tempfile.TemporaryDirectory(prefix='pe_mouse_win32_') as tmp, \
                        patch('save_manager.CAMINHO_DB', str(Path(tmp) / 'teste.db')):
                    db = Savemaneger()
                    try:
                        assert db.salvar(1, cena)
                        nova = Gamescene(tela)
                        nova.carregar_save(db.carregar(1))
                        assert all(getattr(nova.player, a) == getattr(p, a) for a in
                                   ('vigor', 'resistencia', 'forca', 'destreza', 'nivel', 'ecos', 'hp_max', 'stamina_max'))
                    finally:
                        db.fechar()
                resultados.append(dict(tela_cheia=fullscreen, escala=escala, resolucao_logica=tela.get_size(),
                                        janela=tamanho, botoes_pausa=acionados, atributos=4,
                                        ecos_insuficientes=True, save_load=True, driver=pygame.display.get_driver()))
                print(f'OK fullscreen={fullscreen} escala={escala} janela={tamanho}', flush=True)
    finally:
        pygame.quit()
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_text(json.dumps(dict(metodo='janela SDL oculta, mensagens Win32 reais; sem avaliacao humana',
                                          resultados=resultados), indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
