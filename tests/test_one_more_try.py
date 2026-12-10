"""Relíquias opcionais: arte, UI, aquisição única e compatibilidade de persistência."""
from collections import defaultdict
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from unittest.mock import patch
import xml.etree.ElementTree as ET

import pygame
import pytest

from core.game_scene import Gamescene
from entities.objetos.item import Registro_Itens, Reliquia, get_item
from save_manager import Savemaneger
from scripts.validar_one_more_try import PartidaOneMoreTry, RELIQUIAS
from ui import sprites_itens
from ui.estilo import definir_escala_texto
from ui.icones import desenhar_icone_item
from world.validacao_tiled import validar_mapa_tmx

RAIZ = Path(__file__).resolve().parents[1]
NOMES = {11: "Estatueta de PeLezin", 12: "Ampulheta da Última Tentativa", 13: "Ídolo do Recomeço"}


def passo(cena, *keys):
    with patch("pygame.key.get_pressed", return_value=defaultdict(bool, {k: True for k in keys})):
        cena.atualizar([])


def coletar(cena, item_id):
    sala, col, linha = RELIQUIAS[item_id]
    cena._carregar_sala(sala)
    cena.inimigos.clear()
    bau = next(b for b in cena.baus if b.id_item == item_id)
    cena.player.rect.midbottom = (col * 32 + 16, (linha + 1) * 32)
    cena.player.vel.xy = (0, 0)
    cena.player.cooldown_interacao = 0
    passo(cena, pygame.K_e)
    for _ in range(45):
        passo(cena)
    assert (sala, col, linha) in cena.baus_abertos
    assert cena.player.inventario["chaves"].count(item_id) == 1
    return bau


def test_ids_sem_duplicatas_e_registro_estavel():
    def pares_unicos(pares):
        assert len(pares) == len({k for k, _ in pares})
        return dict(pares)
    banco = json.loads((RAIZ / "itens.json").read_text(encoding="utf-8"), object_pairs_hook=pares_unicos)
    assert sorted(map(int, banco)) == list(range(1, 14))
    assert sorted(Registro_Itens) == list(range(1, 14))
    for item_id, nome in NOMES.items():
        item = get_item(item_id)
        assert isinstance(item, Reliquia) and item.tipo == "reliquia"
        assert item.nome == nome
        assert not any(hasattr(item, campo) for campo in ("dano", "efeito", "requisitos", "quantidade"))


@pytest.mark.parametrize("item_id", RELIQUIAS)
def test_icones_transparentes_legiveis_carregam_no_pipeline(item_id):
    sprites_itens.limpar_cache()
    sprite = sprites_itens.obter_sprite_item(item_id)
    assert sprite is not None and sprite.get_size() == (48, 48)
    assert sprite.get_bounding_rect(min_alpha=16).height >= 43
    for pos in ((0, 0), (47, 0), (0, 47), (47, 47)):
        assert sprite.get_at(pos).a == 0
    tela = pygame.Surface((64, 64), pygame.SRCALPHA)
    desenhar_icone_item(tela, get_item(item_id), 32, 32, 0, 0, 64, pygame.font.Font(None, 14))
    assert pygame.mask.from_surface(tela).count() > 200


@pytest.mark.parametrize("escala", (1.0, 1.5))
@pytest.mark.parametrize("item_id", RELIQUIAS)
def test_descricao_inteira_e_nome_aparecem_no_inventario(item_id, escala):
    definir_escala_texto(escala)
    try:
        cena = Gamescene(pygame.Surface((1280, 720)))
        cena.player.adicionar_ao_inventario(get_item(item_id))
        inv = cena.inventario
        inv.aba_atual, inv.slot_selecionado, inv.aberto = 2, 0, True
        inv._garantir_escala()
        textos = []

        class FonteRegistrada:
            def __init__(self, fonte):
                self.fonte = fonte
            def __getattr__(self, nome):
                return getattr(self.fonte, nome)
            def render(self, texto, *args, **kwargs):
                textos.append(texto)
                return self.fonte.render(texto, *args, **kwargs)

        inv.fonte_pequena = FonteRegistrada(inv.fonte_pequena)
        inv.fonte_titulo = FonteRegistrada(inv.fonte_titulo)
        inv.desenhar(cena.player)
        renderizado = " ".join(textos)
        assert get_item(item_id).descricao in renderizado
        assert get_item(item_id).nome in renderizado
        assert not inv._opcao_contexto_valida("Equipar", get_item(item_id), cena.player)
        assert not inv._opcao_contexto_valida("Usar", get_item(item_id), cena.player)
    finally:
        definir_escala_texto(1.0)


@pytest.mark.parametrize("item_id", RELIQUIAS)
def test_bau_coleta_uma_vez_sem_bonus_e_sem_duplicacao(item_id):
    cena = Gamescene(pygame.Surface((1280, 720)))
    p = cena.player
    antes = (p.vigor, p.resistencia, p.forca, p.destreza, p.calcular_dano("normal"))
    bau = coletar(cena, item_id)
    p.adicionar_ao_inventario(get_item(item_id))
    bau._dar_item(p, cena.hud)
    assert p.inventario["chaves"].count(item_id) == 1
    assert (p.vigor, p.resistencia, p.forca, p.destreza, p.calcular_dano("normal")) == antes
    cena._carregar_sala(RELIQUIAS[item_id][0])
    assert not any(b.id_item == item_id for b in cena.baus)


@pytest.mark.parametrize("item_id", RELIQUIAS)
def test_save_antigo_coleta_load_morte_e_respawn_preservam_reliquia(item_id, tmp_path, monkeypatch):
    monkeypatch.setattr("save_manager.CAMINHO_DB", str(tmp_path / "reliquias.db"))
    cena = Gamescene(pygame.Surface((1280, 720)))
    db = Savemaneger()
    try:
        assert db.salvar(1, cena)  # save sem relíquias ou marcas de baús novos
        cena.carregar_save(db.carregar(1))
        coletar(cena, item_id)
        inventario = deepcopy(cena.player.inventario)
        assert db.salvar(1, cena)
        nova = Gamescene(cena.tela)
        nova.carregar_save(db.carregar(1))
        assert nova.player.inventario == inventario
        nova.player.receber_dano(nova.player.hp)
        for _ in range(182):
            passo(nova)
        assert nova.player.vivo and nova.player.inventario["chaves"].count(item_id) == 1
        nova._carregar_sala(RELIQUIAS[item_id][0])
        assert not any(b.id_item == item_id for b in nova.baus)
        assert db.salvar(1, nova)
        assert db.carregar(1)["inventario"]["chaves"].count(item_id) == 1
    finally:
        db.fechar()


def test_mapas_preservam_camadas_objetos_e_transicoes_anteriores():
    baseline = json.loads((RAIZ / "tests/fixtures/one_more_try_mapas_base.json").read_text(encoding="utf-8"))
    for item_id, (sala, col, linha) in RELIQUIAS.items():
        mapa = RAIZ / f"assets/maps/{sala}.tmx"
        assert not validar_mapa_tmx(str(mapa))
        root = ET.parse(mapa).getroot()
        assert {l.get("name"): hashlib.sha256(ET.tostring(l)).hexdigest() for l in root.findall("layer")} == baseline[sala]["camadas"]
        objetos = {o.get("id"): ET.tostring(o, encoding="unicode").strip() for o in root.findall("objectgroup/object")}
        assert all(objetos[k] == v for k, v in baseline[sala]["objetos"].items())
        novos = [o for o in root.findall("objectgroup/object") if o.get("id") not in baseline[sala]["objetos"]]
        assert len(novos) == 1 and novos[0].get("type") == "bau"
        assert (float(novos[0].get("x")), float(novos[0].get("y"))) == (col * 32, linha * 32)


def test_percurso_alcanca_tres_reliquias_sem_teleporte_e_finaliza_chefe():
    resultado = PartidaOneMoreTry(pygame.Surface((1280, 720))).executar()
    assert resultado["reliquias"] == {11: 1, 12: 1, 13: 1}
    assert resultado["marcos"][-1]["nome"] == "05_fim_beta"
    assert "EsqueletoBoss" in resultado["inimigos_derrotados"]
