"""Recorta e reduz as artes fornecidas, sem redesenhá-las nem alterar as fontes."""
import argparse
import hashlib
import json
import os
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame

RAIZ = Path(__file__).resolve().parents[1]
ARTES = (
    (11, "estatueta_pelezin.png", "pelezin.png", "Estatueta de PeLezin"),
    (12, "ampulheta_ultima_tentativa.png", "ampulheta.png", "Ampulheta da Última Tentativa"),
    (13, "idolo_recomeco.png", "pelezin_heroi.png", "Ídolo do Recomeço"),
)


def preparar(origem):
    # O ruído com alpha quase zero nas bordas não deve encolher o personagem.
    recorte = origem.get_bounding_rect(min_alpha=16).inflate(12, 12).clip(origem.get_rect())
    assert recorte.width and recorte.height
    arte = origem.subsurface(recorte).copy()
    fator = 46 / max(arte.get_size())
    tamanho = tuple(max(1, round(n * fator)) for n in arte.get_size())
    reduzida = pygame.transform.scale(arte, tamanho)  # vizinho mais próximo
    icone = pygame.Surface((48, 48), pygame.SRCALPHA)
    icone.blit(reduzida, ((48 - tamanho[0]) // 2, (48 - tamanho[1]) // 2))
    return arte, icone, recorte


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fontes", type=Path, default=RAIZ / "assets/sprites/_entrada/easter_egg_one_more_try")
    parser.add_argument("--saida", type=Path, default=RAIZ / "assets/sprites/itens/reliquias")
    parser.add_argument("--previa", type=Path, default=RAIZ / "docs/beta/easter_egg_20261210/previa_icones.png")
    args = parser.parse_args()
    pygame.init()
    pygame.display.set_mode((1, 1))
    args.saida.mkdir(parents=True, exist_ok=True)
    args.previa.parent.mkdir(parents=True, exist_ok=True)
    preview = pygame.Surface((1050, 590))
    preview.fill((20, 22, 32))
    fonte = pygame.font.SysFont("Segoe UI", 18)
    pequena = pygame.font.SysFont("Segoe UI", 15)
    registros = []
    for indice, (item_id, nome, alternativo, titulo) in enumerate(ARTES):
        path = args.fontes / nome
        if not path.exists():
            path = RAIZ / "assets/sprites/_entrada" / alternativo
        origem = pygame.image.load(str(path)).convert_alpha()
        arte, icone, rect = preparar(origem)
        destino = args.saida / nome
        pygame.image.save(icone, str(destino))
        x = indice * 350
        preview.blit(fonte.render(titulo, True, (215, 207, 233)), (x + 12, 12))
        preview.blit(pequena.render("Arte-fonte recortada", True, (170, 170, 190)), (x + 12, 42))
        area = pygame.Rect(x + 12, 68, 326, 280)
        for cy in range(area.top, area.bottom, 14):
            for cx in range(area.left, area.right, 14):
                cor = (49, 51, 65) if ((cx-area.left)//14 + (cy-area.top)//14) % 2 else (36, 38, 50)
                pygame.draw.rect(preview, cor, (cx, cy, min(14, area.right-cx), min(14, area.bottom-cy)))
        fator = min(300 / arte.get_width(), 260 / arte.get_height())
        thumb = pygame.transform.scale(arte, tuple(round(n*fator) for n in arte.get_size()))
        preview.blit(thumb, thumb.get_rect(center=area.center))
        preview.blit(pequena.render("Inventário: 48×48", True, (195, 190, 210)), (x + 14, 365))
        preview.blit(icone, (x + 45, 400))
        preview.blit(pequena.render("Ampliação 3× sem suavização", True, (195, 190, 210)), (x + 125, 385))
        preview.blit(pygame.transform.scale(icone, (144, 144)), (x + 155, 415))
        registros.append({"id": item_id, "fonte": str(path.relative_to(RAIZ)),
                          "fonte_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                          "sprite": str(destino.relative_to(RAIZ)), "recorte": list(rect),
                          "tamanho": [48, 48], "filtro": "vizinho mais proximo",
                          "alpha": "preservado; sem fundo opaco"})
    pygame.image.save(preview, str(args.previa))
    args.previa.with_suffix(".json").write_text(json.dumps(registros, ensure_ascii=False, indent=2), encoding="utf-8")
    pygame.quit()
    print(json.dumps(registros, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
