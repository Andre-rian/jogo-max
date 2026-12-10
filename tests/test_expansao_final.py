"""Regressões da expansão: percurso, saves antigos, inimigos e interruptor visual."""
from collections import defaultdict
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import random
from types import SimpleNamespace
from unittest.mock import Mock, patch
import xml.etree.ElementTree as ET

import pygame
import pytest

from core import preferencias
from core.game_scene import Gamescene
from core.menu import MenuInicial
from save_manager import Savemaneger
from scripts.validar_expansao import PartidaExpansao
from ui.atmosfera import Atmosfera
from ui.estilo import definir_escala_texto
from world.niveis import SALAS_BETA

RAIZ = Path(__file__).resolve().parents[1]


def passo(cena, *keys):
    with patch("pygame.key.get_pressed", return_value=defaultdict(bool, {k: True for k in keys})):
        cena.atualizar([])


def test_campanha_com_desvios_recompensas_retorno_e_chefe():
    resultado = PartidaExpansao(pygame.Surface((1280, 720))).executar()
    assert resultado["marcos"][-1]["nome"] == "05_fim_beta"
    assert resultado["inimigos_derrotados"].count("Skeleton") == 3
    assert resultado["inimigos_derrotados"].count("Mushroom") == 2
    assert resultado["inimigos_derrotados"].count("FlyingEye") == 2
    assert {"02e_retorno_deposito", "03g_retorno_galeria"} <= {m["nome"] for m in resultado["marcos"]}


def test_objetos_anteriores_e_mapas_protegidos_preservados():
    antes = json.loads((RAIZ / "docs/beta/expansao/antes/mapas.json").read_text(encoding="utf-8"))
    for sala in SALAS_BETA:
        path = RAIZ / "assets/maps" / f"{sala}.tmx"
        root = ET.parse(path).getroot()
        atuais = {o.get("id"): dict(o.attrib, propriedades={p.get("name"): p.get("value")
                  for p in o.findall("properties/property")}) for o in root.findall("objectgroup/object")}
        for objeto in antes[sala]["objetos"]:
            assert atuais[objeto["id"]] == objeto
        # As Celas receberam um baú opcional; camadas/objetos antigos são protegidos
        # também por test_one_more_try. A arena continua byte a byte intacta.
        if sala == SALAS_BETA[3]:
            assert hashlib.sha256(path.read_bytes()).hexdigest() == antes[sala]["sha256"]


@pytest.mark.parametrize("sala", SALAS_BETA[1:3])
def test_patrulhas_opcionais_apoiadas_e_sem_emboscada_na_transicao(sala):
    cena = Gamescene(pygame.Surface((1280, 720)), sala_teste=sala)
    novos = [i for i in cena.inimigos if i.rect.y > 640]
    assert novos
    for _ in range(300):
        passo(cena)
        for i in novos:
            assert i.rect.collidelist(cena.mapa.rects_solidos) == -1
            assert 25 * 32 <= i.rect.top < cena.altura_mapa
            assert abs(i.rect.centerx - cena.player.rect.centerx) > i.Alcance_detec
    for i in novos:
        if i.TEM_GRAVIDADE:
            assert any(r.top == i.rect.bottom and r.left <= i.rect.centerx < r.right
                       for r in cena.mapa.rects_solidos)


def test_recompensas_opcionais_persistem_e_save_antigo_recebe_baus(tmp_path, monkeypatch):
    monkeypatch.setattr("save_manager.CAMINHO_DB", str(tmp_path / "expansao.db"))
    cena = Gamescene(pygame.Surface((1280, 720)))
    alvos = [(SALAS_BETA[1], 48, 31), (SALAS_BETA[2], 53, 29), (SALAS_BETA[2], 89, 39)]
    banco = Savemaneger()
    try:
        # Um save anterior não conhece os objetos novos; IDs antigos continuam válidos.
        cena.baus_abertos = {(SALAS_BETA[1], 43, 14), (SALAS_BETA[2], 27, 13)}
        assert cena.salvar(banco, 1)
        cena.carregar_save(banco.carregar(1))
        for sala, col, linha in alvos:
            cena._carregar_sala(sala)
            cena.inimigos.clear()
            bau = next(b for b in cena.baus if (b.col, b.linha) == (col, linha))
            cena.player.rect.midbottom = bau.rect.midbottom
            cena.player.vel.xy = (0, 0)
            cena.player.cooldown_interacao = 0
            passo(cena, pygame.K_e)
            for _ in range(45):
                passo(cena)
            assert (sala, col, linha) in cena.baus_abertos
        inventario = deepcopy(cena.player.inventario)
        posicao = cena.player.rect.topleft
        assert cena.salvar(banco, 1)
        nova = Gamescene(cena.tela)
        nova.carregar_save(banco.carregar(1))
        assert nova.player.inventario == inventario
        assert nova.player.rect.topleft == posicao
        assert nova.player.rect.collidelist(nova.mapa.rects_solidos) == -1
        nova.player.receber_dano(nova.player.hp)
        for _ in range(182):
            passo(nova)
        assert nova.player.vivo
        nova._descansar_fogueira()
        for sala, col, linha in alvos:
            nova._carregar_sala(sala)
            assert not any((b.col, b.linha) == (col, linha) for b in nova.baus)
    finally:
        banco.fechar()


def test_patamares_inferiores_suportam_drop_sem_prender():
    cena = Gamescene(pygame.Surface((1280, 720)), sala_teste=SALAS_BETA[2])
    cena.inimigos.clear()
    p = cena.player
    p.rect.midbottom = (66 * 32 + 12, 30 * 32)
    for _ in range(5):
        passo(cena)
    assert p._sobre_plataforma
    passo(cena, pygame.K_s, pygame.K_SPACE)
    for _ in range(45):
        passo(cena)
        assert p.rect.collidelist(cena.mapa.rects_solidos) == -1
    assert p.rect.bottom == 35 * 32 and p._sobre_plataforma
    passo(cena, pygame.K_s, pygame.K_SPACE)
    for _ in range(45):
        passo(cena)
    assert p.rect.bottom == 40 * 32


@pytest.mark.parametrize("escala", [1.0, 1.25, 1.5])
def test_interruptor_mouse_teclado_persistencia_e_layout(tmp_path, escala):
    definir_escala_texto(escala)
    try:
        path = tmp_path / "preferencias.json"
        menu = MenuInicial(pygame.Surface((1280, 720)), Mock(),
                           preferencias={"audio": {"geral": 65}}, caminho_preferencias=path)
        menu._ir_para_opcoes()
        abas = menu._layout_opcoes()[1]
        menu.atualizar([pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=abas["video"].center)])
        assert menu.aba_opcoes == "video"
        painel, _, conteudo, _, _, _, restaurar = menu._layout_opcoes()
        botao = menu._rect_efeitos_visuais(conteudo)
        assert painel.contains(botao) and painel.contains(restaurar)
        assert not botao.colliderect(restaurar)
        assert menu.fonte_opcao.size("Efeitos visuais: Desligados")[0] < botao.width
        menu.atualizar([pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=botao.center)])
        lido = preferencias.carregar(path)
        assert lido["video"]["efeitos_visuais"] is False and lido["audio"]["geral"] == 65
        cena = Gamescene(menu.tela, preferencias=lido)
        assert not cena.efeitos_visuais
        menu.desenhar()
        menu.atualizar([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)])
        assert preferencias.carregar(path)["video"]["efeitos_visuais"] is True
        menu.atualizar([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB)])
        assert menu.aba_opcoes == "acessibilidade"
    finally:
        definir_escala_texto(1.0)


@pytest.mark.parametrize("video", [None, [], {"efeitos_visuais": "false"}, {"efeitos_visuais": 0}])
def test_preferencias_antigas_ou_invalidas_mantem_padrao(video):
    assert preferencias.normalizar({"video": video})["video"]["efeitos_visuais"] is True


def test_efeitos_desligados_preservam_pixels_e_ligados_limitam_trabalho():
    tochas = [SimpleNamespace(rect=pygame.Rect(i*120, 70, 32, 64)) for i in range(100)]
    efeito = Atmosfera(SALAS_BETA[2], tochas, [])
    tela = pygame.Surface((950, 533))
    tela.fill((30, 40, 60))
    antes = pygame.image.tobytes(tela, "RGB")
    camera = SimpleNamespace(offset=pygame.Vector2())
    with patch("ui.atmosfera._halos", side_effect=AssertionError("Efeito desligado alocou luz")):
        efeito.desenhar(tela, camera, ligado=False)
    assert pygame.image.tobytes(tela, "RGB") == antes
    estado_rng = random.getstate()
    efeito.desenhar(tela, camera, tempo=1.0)
    assert random.getstate() == estado_rng
    assert 0 < efeito.luzes_desenhadas <= 9  # somente tochas que cruzam a vista
    sombra = efeito._sombra
    efeito.desenhar(tela, camera, tempo=1.1)
    assert efeito._sombra is sombra
    assert pygame.image.tobytes(tela, "RGB") != antes


@pytest.mark.parametrize("flags", [0, 0x80000000, 0x40000000, 0xE0000000])
def test_cache_tiles_preserva_pixels_flips_tinturas_e_folha(tmp_path, flags):
    from world.tile_map import TileRef
    folha = pygame.Surface((64, 64), pygame.SRCALPHA)
    folha.fill((73, 91, 137, 255))
    pygame.draw.rect(folha, (240, 120, 50, 180), (32, 0, 12, 18))
    path = tmp_path / "tiles.png"
    pygame.image.save(folha, path)
    ref = TileRef("teste", str(path), 1, 0, gid=1 | flags)
    original = pygame.image.tobytes(ref.get_surface(), "RGBA")
    for tint in ((110, 140, 230, 255), (220, 230, 100, 190)):
        esperado = folha.subsurface((32, 0, 32, 32)).copy()
        if flags & 0x20000000:
            esperado = pygame.transform.rotate(esperado, 90)
        esperado = pygame.transform.flip(esperado, bool(flags & 0x80000000), bool(flags & 0x40000000))
        esperado.fill(tint, special_flags=pygame.BLEND_RGBA_MULT)
        ref.tintcolor = pygame.Color(*tint)
        assert pygame.image.tobytes(ref.get_surface(), "RGBA") == pygame.image.tobytes(esperado, "RGBA")
        assert ref.get_surface() is ref.get_surface()
    ref.tintcolor = None
    assert pygame.image.tobytes(ref.get_surface(), "RGBA") == original
