"""Botões renderizados devem ser os mesmos alvos dos eventos, em cada escala."""
from unittest.mock import Mock, patch

import pygame
import pytest

from core.game_scene import Gamescene
from core.menu import MenuInicial
from core.inventario import Inventario
from core.menu_fogueira import MenuFogueira
from entities.player import Player
from ui.estilo import definir_escala_texto
from ui.overlays import desenhar_tela_pausa
from ui.fim_beta import TelaFimBeta


@pytest.fixture(autouse=True, params=(1.0, 1.25, 1.5))
def escala(request, monkeypatch):
    definir_escala_texto(request.param)
    # A fila pode conter cliques mais antigos que o estado atual do cursor.
    monkeypatch.setattr(pygame.mouse, 'get_pos', lambda: (-999, -999))
    yield
    definir_escala_texto(1.0)


def eventos(pos, clique=False):
    return [pygame.event.Event(pygame.MOUSEBUTTONDOWN if clique else pygame.MOUSEMOTION,
                               pos=pos, button=1, rel=(1, 0), buttons=(0, 0, 0))]


def test_pausa_aponta_destaca_e_aciona_cada_botao_desenhado():
    cena = Gamescene(pygame.Surface((1280, 720)))
    botoes = []
    with patch('ui.overlays.desenhar_botao', side_effect=lambda tela, rect, *a, **k: botoes.append(rect.copy())):
        desenhar_tela_pausa(cena.tela, 0, cena.opcoes_pause, 0)
    cena._ativar_opcao_pausa = Mock()
    for i, rect in enumerate(botoes):
        for pos in (rect.center, (rect.left + 1, rect.bottom - 2)):
            cena._atualizar_pausa(eventos(pos))
            assert cena.opcao_pausa_selecionada == i
            cena._atualizar_pausa(eventos(pos, True))
            assert cena.opcao_pausa_selecionada == i
    assert cena._ativar_opcao_pausa.call_count == 2 * len(botoes)


def test_ecofoco_aponta_e_clica_bordas_dos_botoes_renderizados():
    menu = MenuFogueira(pygame.Surface((1280, 720)), Player(0, 0), Mock(), Mock())
    menu.abrir()
    botoes = []
    with patch('core.menu_fogueira.desenhar_botao', side_effect=lambda tela, rect, *a, **k: botoes.append(rect.copy())):
        menu.desenhar()
    menu._confirmar_opcao = Mock()
    for i, rect in enumerate(botoes):
        for pos in (rect.center, (rect.right - 2, rect.bottom - 2)):
            menu.atualizar(eventos(pos))
            assert menu.opcao_selecionada == i
            menu.atualizar(eventos(pos, True))
            assert menu.opcao_selecionada == i
    assert menu._confirmar_opcao.call_count == 2 * len(botoes)


def test_menu_principal_e_slots_usam_posicao_do_evento():
    saves = Mock(); saves.listar_slots.return_value = {1: None, 2: None, 3: None}
    menu = MenuInicial(pygame.Surface((1280, 720)), saves)
    menu._ativar_principal = Mock()
    rects, nomes = menu._rects_principal()
    for i, rect in enumerate(rects):
        menu.atualizar(eventos(rect.center))
        assert menu.opcao_principal == i
        menu.atualizar(eventos(rect.center, True))
        menu._ativar_principal.assert_called_with(nomes[i])
    menu.tela_menu = 'slots'; menu.callback_iniciar = Mock()
    for i, rect in menu._rects_slots()[0]:
        menu.atualizar(eventos(rect.center))
        assert menu.slot_selecionado == i
        menu.atualizar(eventos(rect.center, True))
        menu.callback_iniciar.assert_called_with(i, None)


def test_clique_nao_usa_movimento_posterior_do_mesmo_lote():
    menu = MenuInicial(pygame.Surface((1280, 720)), Mock())
    menu._ativar_principal = Mock()
    rects, nomes = menu._rects_principal()
    menu.atualizar(eventos(rects[0].center, True) + eventos(rects[1].center))
    menu._ativar_principal.assert_called_once_with(nomes[0])


def test_opcoes_hover_clique_abas_e_slider_sem_alterar_preferencias_pessoais(tmp_path):
    menu = MenuInicial(pygame.Surface((1280, 720)), Mock(), caminho_preferencias=tmp_path / 'prefs.json')
    menu.tela_menu = 'opcoes'
    menu._set_tamanho_texto = Mock()
    for idx, chave, rect in menu._layout_opcoes()[4]:
        menu.atualizar(eventos(rect.center))
        assert menu.item_opcao_selecionado == idx
        menu.atualizar(eventos(rect.center, True))
        menu._set_tamanho_texto.assert_called_with(chave, salvar=True)
    for aba in ('audio', 'video'):
        menu.atualizar(eventos(menu._layout_opcoes()[1][aba].center, True))
        assert menu.aba_opcoes == aba
        if aba == 'audio':
            for idx, chave, _, track in menu._layout_opcoes()[5]:
                menu.arrastando_slider = None
                menu.atualizar(eventos(track.center))
                assert menu.item_opcao_selecionado == idx
                menu.atualizar(eventos(track.center, True))
                assert menu.preferencias['audio'][chave] == 50
        else:
            rect = menu._rect_efeitos_visuais(menu._layout_opcoes()[2])
            menu.atualizar(eventos(rect.center, True))
            assert menu.preferencias['video']['efeitos_visuais'] is False
    menu._restaurar_padroes_opcoes = Mock()
    rect = menu._layout_opcoes()[-1]
    menu.atualizar(eventos(rect.center))
    assert menu.item_opcao_selecionado == menu._total_itens_opcoes() - 1
    menu.atualizar(eventos(rect.center, True))
    menu._restaurar_padroes_opcoes.assert_called_once()


def test_inventario_abas_grid_e_acoes_usam_posicao_do_evento():
    inventario = Inventario(pygame.Surface((1280, 720)))
    inventario.aberto = True
    player = Player(0, 0)
    player.inventario['equipamentos'] = [1, 2]
    for i in range(len(inventario.abas)):
        pos = (inventario.painel_x + (i + .5) * (inventario.painel_w // len(inventario.abas)),
               inventario.painel_y - 18)
        inventario.atualizar(eventos(pos, True), player)
        assert inventario.aba_atual == i
    inventario.aba_atual = 0
    itens = inventario._itens_da_aba(player)
    assert len(itens) >= 2
    layout = inventario._layout_colunas(inventario.painel_x, inventario.painel_y,
                                      inventario.painel_w, inventario.painel_h, inventario._pad_conteudo())
    for i, rect in enumerate(inventario._rects_grid(itens, layout)):
        inventario.menu_contexto = None
        inventario.atualizar(eventos(rect.center), player)
        assert inventario.slot_selecionado == i
        inventario.atualizar(eventos(rect.center, True), player)
        assert inventario.menu_contexto['item'].id == itens[i].id
        menu = inventario.menu_contexto
        inventario._confirmar_opcao_contexto_ui = Mock()
        for j, opcao in enumerate(menu['opcoes']):
            pos = (menu['x'] + 55, menu['y'] + 4 + j * 28 + 14)
            inventario.atualizar(eventos(pos), player)
            assert inventario.opcao_contexto_selecionada == j
            inventario.atualizar(eventos(pos, True), player)
            inventario._confirmar_opcao_contexto_ui.assert_called_with(opcao, player)


def test_tela_final_aceita_apenas_clique_dentro_do_botao():
    fim = TelaFimBeta(pygame.Surface((1280, 720)))
    fim.desenhar()
    assert fim.atualizar(eventos(fim.botao.center, True))
    assert not fim.atualizar(eventos((fim.botao.left, fim.botao.bottom + 1), True))
