"""Campanha e três relíquias com teclado simulado, física real e saves temporários."""
import argparse
import json
import os
from pathlib import Path
import sys

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
from scripts import validar_beta_final as beta
from scripts.validar_bloco_celas import Percurso
from scripts.validar_expansao import PartidaExpansao

RELIQUIAS = {
    11: ("bloco_celas_esquecidas", 83, 17),
    12: ("antigo_arsenal_guardas", 55, 31),
    13: ("corredores_profundos", 86, 39),
}


class PartidaOneMoreTry(PartidaExpansao):
    def coletar_reliquia(self, item_id):
        self.passo(pygame.K_e)
        self.repousar(45)
        assert self.scene.player.inventario["chaves"].count(item_id) == 1
        assert RELIQUIAS[item_id] in self.scene.baus_abertos
        self.marco(f"reliquia_{item_id}")

    def explorar_celas(self):
        percurso = Percurso(self.scene)
        percurso.andar(80 * 32 + 16)
        percurso.escalar(16 * 32)
        percurso.andar(83 * 32 + 16)
        self.frames += percurso.frames
        self.coletar_reliquia(11)
        self.passo(pygame.K_s, pygame.K_SPACE)
        self.repousar(60)

    def explorar_arsenal(self):
        super().explorar_arsenal()
        # Retorno ao depósito já explorado: a recompensa anterior permanece coletada.
        self.andar(60 * 32 + 16)
        self.escalar_pes(32 * 32)
        self.andar(55 * 32 + 16)
        self.coletar_reliquia(12)
        self.andar(60 * 32 + 16)
        self.escalar_pes(20 * 32)
        self.andar(64 * 32)

    def explorar_corredores(self):
        super().explorar_corredores()
        self.andar(58 * 32 + 16)
        self.escalar_pes(30 * 32)
        self.andar(64 * 32 + 16)
        self.escalar_pes(40 * 32)
        self.andar(86 * 32 + 16)
        self.coletar_reliquia(13)
        self.andar(64 * 32 + 16)
        self.escalar_pes(30 * 32)
        self.andar(58 * 32 + 16, combate=False)
        self.escalar_pes(20 * 32)
        self.andar(61 * 32 + 16)

    def executar(self):
        resultado = super().executar()
        assert all(self.scene.player.inventario["chaves"].count(i) == 1 for i in RELIQUIAS)
        resultado["reliquias"] = {i: self.scene.player.inventario["chaves"].count(i) for i in RELIQUIAS}
        return resultado


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capturas", action="store_true")
    parser.add_argument("--saida", type=Path, default=RAIZ / "docs/beta/easter_egg_20261210/percurso")
    args = parser.parse_args()
    saida = args.saida.resolve()
    saida.mkdir(parents=True, exist_ok=True)
    beta.SAIDA = saida
    os.chdir(RAIZ)
    pygame.init()
    try:
        tela = pygame.display.set_mode((1280, 720))
        resultado = PartidaOneMoreTry(tela, args.capturas).executar()
        (saida / "percurso.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
