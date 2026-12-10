import json
import os
import logging

logger = logging.getLogger(__name__)


#carrega o banco de itens
import sys
from pathlib import Path as _Path
_caminho = os.path.join(sys._MEIPASS, "itens.json") if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS") else os.path.join(os.path.dirname(__file__), "..", "..", "itens.json")
try:
    with open(_caminho, encoding="utf-8") as f:
        _banco = json.load(f)
except (FileNotFoundError, OSError, json.JSONDecodeError) as e:
    logger.warning(f"[ITENS] não foi possível carregar '{_caminho}': {e}")
    _banco = {}

class Item:
    #classe bas para todos os itens do jogo

    def __init__(self, id_, dados):
        
        self.id = id_
        self.nome = dados["nome"]
        self.descricao = dados["descricao"]
        self.tipo = dados["tipo"]    #fala se é arma, consumivel, armadura, chave e ect
        self.icone = dados.get("icone", "generico")     #icones dos itens no inventario


class Arma(Item):
    def __init__(self, id_, dados):
        super().__init__(id_, dados)

        self.dano = dados["dano"]
        self.escalonamento = dados["escalonamento"] #se a arma é pesada ou argil

        self.requisitos = {
            "forca" : dados["req_forca"],
            "destreza" : dados["req_destreza"]
        }

    def pode_equipar(self, player):
       
        return (player.forca >= self.requisitos["forca"] and 
                player.destreza >= self.requisitos["destreza"])
    
    def cumpre_requisitos(self, player):
        return self.pode_equipar(player)
    

class Consumivel(Item):

    def __init__(self, id_, dados):
        super().__init__(id_, dados) 

        self.efeito = dados["efeito"]
        self.quantidade = dados["quantidade"]
        self.cargas_max = dados.get("cargas_max", None)
        self.cargas = self.cargas_max if self.cargas_max else None
        self.duracao = dados.get("duracao", 0)
        self.valor = dados.get("valor", 1.0)
        self.cura_percentual = dados.get("cura_percentual", None)

    def usar(self, player, inventario_dict):
        id_ = str(self.id)
        if inventario_dict["itens"].get(id_, 0) <= 0:
            return False
        if self.efeito == "cura":
            if player.hp >= player.hp_max:
                return False
            from entities.objetos.pocao import Cura_percentual
            percentual = self.cura_percentual if self.cura_percentual is not None else Cura_percentual
            player.hp = min(player.hp_max, player.hp + int(player.hp_max * percentual))
        if self.efeito == "stamina":
            player.buff_stamina_duracao = self.duracao
            player.buff_stamina_valor = self.valor
        if self.efeito == "ecos":
            player.ecos += int(self.valor)

        #diminui a quantidade no inventario
        if id_ in inventario_dict["itens"]:
            inventario_dict["itens"][id_] -= 1
            if inventario_dict["itens"][id_] <= 0:
                inventario_dict["itens"].pop(id_)

        return True
class Chave(Item):

    def __init__(self, id_, dados):
        super().__init__(id_, dados)


class Material(Item):
    def __init__(self, id_, dados):
        super().__init__(id_, dados)
        self.quantidade = dados.get("quantidade", 1)


class Reliquia(Item):

    def __init__(self, id_, dados):
        super().__init__(id_, dados)



# Registro - mapea os ids dos objetos
_fabricas = {
    "arma" : Arma,
    "consumivel" : Consumivel,
    "chave" : Chave,
    "material" : Material,
    "reliquia" : Reliquia,
}

Registro_Itens = {}
for id_str, dados in _banco.items():
    id_ = int(id_str)
    fabrica = _fabricas.get(dados["tipo"])
    if fabrica:
        Registro_Itens[id_] = fabrica(id_, dados)



def get_item(id):
    #retorna uma nova istancia de itens pelo o id
    dados = _banco.get(str(id))
    if not dados:
        return None
    
    fabrica = _fabricas.get(dados["tipo"])
    return fabrica(int(id), dados) if fabrica else None



#atalhos pra quebra galho
EspadaLonga = Registro_Itens.get(1)
MachadadoDeGuerra = Registro_Itens.get(3)
