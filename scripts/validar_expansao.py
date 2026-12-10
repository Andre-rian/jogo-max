"""Campanha completa com os dois desvios, teclado/IA/física reais e SQLite temporário."""
import argparse
import json
from pathlib import Path
import os
import sys

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
from scripts import validar_beta_final as beta


class PartidaExpansao(beta.PartidaBeta):
    def escalar_pes(self, y):
        for _ in range(450):
            p = self.scene.player
            if abs(p.rect.bottom - y) <= 3:
                self.repousar(2)
                return
            self.passo(pygame.K_w if p.rect.bottom > y else pygame.K_s)
        raise AssertionError(("Escada bloqueada", y, p.rect))

    def explorar_arsenal(self):
        self.andar(60 * 32 + 16)
        self.escalar_pes(32 * 32)
        self.marco("02c_entrada_deposito")
        self.andar(48 * 32 + 16)
        self.passo(pygame.K_e)
        self.repousar(45)
        assert self.scene.player.inventario["itens"].get("6", 0) == 2
        self.marco("02d_recompensa_deposito")
        self.andar(60 * 32 + 16)
        self.escalar_pes(20 * 32)
        self.andar(64 * 32)
        self.marco("02e_retorno_deposito")

    def explorar_corredores(self):
        self.andar(58 * 32 + 16)
        self.escalar_pes(30 * 32)
        self.andar(53 * 32 + 16)
        self.passo(pygame.K_e)
        self.repousar(45)
        assert self.scene.player.inventario["itens"].get("7", 0) == 2
        self.marco("03e_galeria_inferior")
        self.andar(64 * 32 + 16)
        self.escalar_pes(40 * 32)
        self.andar(89 * 32 + 16)
        self.passo(pygame.K_e)
        self.repousar(45)
        assert self.scene.player.inventario["materiais"].get("8", 0) == 1
        self.marco("03f_alcova_secreta")
        self.andar(64 * 32 + 16)
        self.escalar_pes(30 * 32)
        self.andar(58 * 32 + 16, combate=False)
        self.escalar_pes(20 * 32)
        self.andar(61 * 32 + 16)
        self.marco("03g_retorno_galeria")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capturas", action="store_true")
    parser.add_argument("--saida", type=Path, default=RAIZ / "docs/beta/expansao/percurso_opcional")
    args = parser.parse_args()
    saida = args.saida.resolve()
    saida.mkdir(parents=True, exist_ok=True)
    beta.SAIDA = saida
    os.chdir(RAIZ)
    pygame.init()
    tela = pygame.display.set_mode((1280, 720))
    resultado = PartidaExpansao(tela, args.capturas).executar()
    (saida / "percurso.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    pygame.quit()


if __name__ == "__main__":
    main()
