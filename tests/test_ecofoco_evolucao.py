from collections import defaultdict
from unittest.mock import patch

import pygame
import pytest

from core.game_scene import Gamescene
from core.menu_fogueira import MenuFogueira, custo_nivel
from save_manager import Savemaneger
from scripts.validar_dano_ecofoco import jogador
from world.niveis import SALAS_BETA
from ui.estilo import definir_escala_texto


@pytest.fixture(autouse=True, params=(1.0, 1.25, 1.5))
def escala_texto(request):
    definir_escala_texto(request.param)
    yield
    definir_escala_texto(1.0)


@pytest.fixture
def cena():
    c = jogador(pygame.Surface((1280, 720)))
    c._carregar_sala(SALAS_BETA[2])
    c.inimigos.clear()
    c.player.nivel = 1
    return c


def _abrir_foco(cena, ecos=100000):
    p = cena.player
    foco = cena.fogueiras[0]
    p.rect.midbottom = foco.rect.midbottom
    p.vel.xy = (0, 0)
    p.ecos = ecos
    p.cooldown_interacao = 0
    with patch("pygame.key.get_pressed", return_value=defaultdict(bool, {pygame.K_e: True})):
        cena.atualizar([])
    assert cena.menu_fogueira.aberto
    assert foco.ativa
    return foco


def _tecla(cena, key):
    with patch("pygame.key.get_pressed", return_value=defaultdict(bool)):
        cena.atualizar([pygame.event.Event(pygame.KEYDOWN, key=key)])


def _mouse(cena, tipo, pos):
    with patch("pygame.key.get_pressed", return_value=defaultdict(bool)), \
            patch("pygame.mouse.get_pos", return_value=(-500, -500)):
        evento = pygame.event.Event(tipo, pos=pos, button=1)
        cena.atualizar([evento])


def _entrar_level_up(cena):
    botoes = []
    with patch("core.menu_fogueira.desenhar_botao", side_effect=lambda tela, rect, texto, *a, **kw: botoes.append((rect.copy(), texto))):
        cena.menu_fogueira.desenhar()
    rect = next(r for r, texto in botoes if texto == cena.menu_fogueira.opcoes[1])
    _mouse(cena, pygame.MOUSEMOTION, rect.center)
    assert cena.menu_fogueira.opcao_selecionada == 1
    _mouse(cena, pygame.MOUSEBUTTONDOWN, rect.center)
    assert cena.menu_fogueira.estado == MenuFogueira.LEVEL_UP


def _selecionar_e_adicionar(cena, indice):
    menu = cena.menu_fogueira
    _, linha = menu._rects_levelup_atributos()[indice]
    _mouse(cena, pygame.MOUSEMOTION, linha.center)
    assert menu.atributo_selecionado == indice
    _, _, mais = menu._rects_levelup_botoes()[indice]
    _mouse(cena, pygame.MOUSEBUTTONDOWN, mais.center)
    assert sum(menu.pendente.values()) == 1


def _confirmar(cena):
    menu = cena.menu_fogueira
    _mouse(cena, pygame.MOUSEBUTTONDOWN, menu._rect_levelup_confirmar().center)


@pytest.mark.parametrize(
    "indice,atributo",
    [(0, "vigor"), (1, "resistencia"), (2, "forca"), (3, "destreza")],
)
def test_confirmacao_por_mouse_evolui_somente_atributo_selecionado(cena, indice, atributo):
    p = cena.player
    iniciais = {a: getattr(p, a) for a in ("vigor", "resistencia", "forca", "destreza")}
    _abrir_foco(cena)
    _entrar_level_up(cena)
    _selecionar_e_adicionar(cena, indice)
    _confirmar(cena)

    assert getattr(p, atributo) == iniciais[atributo] + 1
    assert p.nivel == 2
    assert p.ecos == 100000 - custo_nivel(1)
    assert sum(cena.menu_fogueira.pendente.values()) == 0

    for outro in ("vigor", "resistencia", "forca", "destreza"):
        if outro != atributo:
            assert getattr(p, outro) == iniciais[outro]

    assert p.hp == p.hp_max == p.HP_BASE + p.vigor * p.HP_POR_VIGOR
    assert p.stamina == p.stamina_max == p.STAMINA_BASE + p.resistencia * p.STAMINA_POR_RES


def test_confirmacao_sem_ecos_nao_desconta_nem_altera_atributos(cena):
    p = cena.player
    inicial = (p.nivel, p.vigor, p.hp_max, p.ecos)
    _abrir_foco(cena)
    _entrar_level_up(cena)
    _selecionar_e_adicionar(cena, 0)
    p.ecos = 0

    _confirmar(cena)

    assert (p.nivel, p.vigor, p.hp_max, p.ecos) == inicial[:3] + (0,)
    assert cena.menu_fogueira.aberto
    assert cena.menu_fogueira.estado == MenuFogueira.LEVEL_UP


def test_multiplas_evolucoes_consecutivas_pelo_mesmo_menu(cena):
    p = cena.player
    _abrir_foco(cena)
    _entrar_level_up(cena)

    _selecionar_e_adicionar(cena, 0)
    _confirmar(cena)
    _selecionar_e_adicionar(cena, 1)
    _confirmar(cena)

    assert (p.nivel, p.vigor, p.resistencia) == (3, 11, 11)
    assert p.ecos == 100000 - custo_nivel(1) - custo_nivel(2)
    assert p.hp_max == p.HP_BASE + 11 * p.HP_POR_VIGOR
    assert p.stamina_max == p.STAMINA_BASE + 11 * p.STAMINA_POR_RES


def test_fechar_menu_sem_confirmar_preserva_estado(cena):
    p = cena.player
    _abrir_foco(cena)
    inicial = (p.nivel, p.vigor, p.ecos, p.hp_max)
    _entrar_level_up(cena)
    _selecionar_e_adicionar(cena, 0)

    _tecla(cena, pygame.K_ESCAPE)
    assert cena.menu_fogueira.estado == MenuFogueira.MENU_PRINCIPAL
    assert sum(cena.menu_fogueira.pendente.values()) == 0
    _tecla(cena, pygame.K_ESCAPE)
    assert not cena.menu_fogueira.aberto

    assert (p.nivel, p.vigor, p.ecos, p.hp_max) == inicial


def test_salvar_e_carregar_preserva_evolucao(cena, tmp_path, monkeypatch):
    p = cena.player
    _abrir_foco(cena)
    _entrar_level_up(cena)
    _selecionar_e_adicionar(cena, 0)
    _confirmar(cena)
    _selecionar_e_adicionar(cena, 2)
    _confirmar(cena)

    monkeypatch.setattr("save_manager.CAMINHO_DB", str(tmp_path / "evolucao.db"))
    db = Savemaneger()
    try:
        assert db.salvar(1, cena)
        nova = Gamescene(cena.tela)
        nova.carregar_save(db.carregar(1))
    finally:
        db.fechar()

    assert (nova.player.nivel, nova.player.vigor, nova.player.forca) == (3, 11, 11)
    assert nova.player.ecos == p.ecos
    assert nova.player.hp_max == p.hp_max
    assert nova.player.stamina_max == p.stamina_max


def test_morte_respawn_no_ecofoco_preserva_evolucao_e_reabre_menu(cena):
    p = cena.player
    _abrir_foco(cena)
    _entrar_level_up(cena)
    _selecionar_e_adicionar(cena, 0)
    _confirmar(cena)
    _tecla(cena, pygame.K_ESCAPE)
    _tecla(cena, pygame.K_ESCAPE)
    assert not cena.menu_fogueira.aberto
    assert (p.nivel, p.vigor, p.hp_max) == (2, 11, p.HP_BASE + 11 * p.HP_POR_VIGOR)

    p.vivo = False
    with patch("pygame.key.get_pressed", return_value=defaultdict(bool)):
        cena.atualizar([])
    assert cena.morrendo
    cena.timer_morto = 1
    with patch("pygame.key.get_pressed", return_value=defaultdict(bool)):
        cena.atualizar([])

    assert not cena.morrendo
    assert p.vivo
    assert (p.nivel, p.vigor, p.hp_max) == (2, 11, p.HP_BASE + 11 * p.HP_POR_VIGOR)
    assert p.hp == p.hp_max
    assert any(f.ativa for f in cena.fogueiras)

    cena.drops_ecos.clear()
    cena.drops_ecos_por_sala.clear()
    foco = cena.fogueiras[0]
    p.rect.midbottom = foco.rect.midbottom
    p.cooldown_interacao = 0
    with patch("pygame.key.get_pressed", return_value=defaultdict(bool, {pygame.K_e: True})):
        cena.atualizar([])
    assert cena.menu_fogueira.aberto
