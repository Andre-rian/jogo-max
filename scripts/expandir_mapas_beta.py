"""Expansão localizada dos dois TMX, preservando coordenadas/IDs anteriores.

Uma segunda execução é inócua. Não usar gerar_mapas_beta.py depois desta etapa:
ele reconstrói a base histórica, enquanto os TMX versionados são a fonte atual.
"""
from pathlib import Path
import xml.etree.ElementTree as ET

RAIZ = Path(__file__).resolve().parents[1]


def expandir(nome, altura):
    path = RAIZ / "assets/maps" / f"{nome}.tmx"
    root = ET.parse(path).getroot()
    if root.find("properties/property[@name='expansao_last_dance']") is not None:
        return
    w, h = int(root.get("width")), int(root.get("height"))
    assert h == 24, "Aplicar apenas sobre a beta de 24 linhas; revisar edições no Tiled."
    grids = {}
    for layer in root.findall("layer"):
        values = [int(v) for v in layer.find("data").text.replace("\n", "").split(",") if v.strip()]
        grid = [values[i:i+w] for i in range(0, len(values), w)]
        for y in range(h, altura):
            grid.append([429 if layer.get("name") == "fundo" else
                         1821 if layer.get("name") == "colisao" else 0 for _ in range(w)])
        grids[layer.get("name")] = grid
    objs = root.find("objectgroup[@name='objetos']")
    next_id = max(int(o.get("id")) for o in root.findall("objectgroup/object")) + 1

    def objeto(classe, nome_obj, x, y, **props):
        nonlocal next_id
        obj = ET.SubElement(objs, "object", id=str(next_id), name=nome_obj, type=classe,
                            x=str(x*32), y=str(y*32), width="0", height="0")
        next_id += 1
        p = ET.SubElement(obj, "properties")
        ET.SubElement(p, "property", name="expansao", value="last_dance")
        for k, v in props.items():
            ET.SubElement(p, "property", name=k, value=str(v))

    def cavar(x0, y0, x1, y1):
        for y in range(y0, y1):
            for x in range(x0, x1):
                grids["colisao"][y][x] = 0

    def piso(x0, x1, y, camada="colisao"):
        for x in range(x0, x1):
            grids[camada][y][x] = 2595 if camada == "plataformas" else 1859

    def escada(x, inicio, fim):
        for y in range(inicio, fim):
            grids["escadas"][y][x] = 2628 if y == inicio else 2598

    def decor(x, y, rows):
        for dy, row in enumerate(rows):
            for dx, gid in enumerate(row):
                grids["decoracao_fundo"][y+dy][x+dx] = gid

    if nome == "antigo_arsenal_guardas":
        cavar(47, 26, 68, 32)
        cavar(59, 20, 62, 26)
        piso(59, 62, 20, "plataformas")  # vão de 96px para o jogador de 38px
        piso(47, 68, 32)
        escada(60, 18, 32)
        objeto("inimigo", "Sentinela do deposito", 50, 30, tipo="skeleton",
               patrulha_esq=49*32, patrulha_dir=53*32)
        objeto("bau", "Atadura do deposito", 48, 31, id_item=6)
        for x in (49, 59, 65):
            objeto("tocha", f"Deposito {x}", x, 27, variante="fraca")
        for x in (51, 65, 66):
            decor(x, 31, [[2603]])
        decor(48, 28, [[2594, 2595, 2596], [2609, 2610, 2611]])
        decor(61, 26, [[2640], [2655]])
    else:
        cavar(48, 26, 92, 40)
        cavar(57, 20, 60, 26)
        piso(57, 60, 20, "plataformas")
        piso(48, 92, 40)
        piso(51, 67, 30, "plataformas")
        piso(62, 76, 35, "plataformas")
        escada(58, 18, 30)
        escada(64, 28, 40)
        # Alcova sob um arco baixo: descoberta por exploração, sem porta nova.
        for y in range(26, 37):
            grids["colisao"][y][79] = 1821
        for y in range(26, 36):
            for x in range(80, 92):
                grids["colisao"][y][x] = 1821
        objeto("inimigo", "Olho da galeria inferior", 71, 29, tipo="flying_eye",
               patrulha_esq=69*32, patrulha_dir=76*32)
        objeto("inimigo", "Fungo da alcova", 84, 38, tipo="mushroom",
               patrulha_esq=82*32, patrulha_dir=87*32)
        objeto("bau", "Cinzas da galeria inferior", 53, 29, id_item=7)
        objeto("bau", "Lasca da alcova secreta", 89, 39, id_item=8)
        for x, y in ((51, 26), (66, 31), (76, 36)):
            objeto("tocha", f"Galeria {x}", x, y, variante="fraca")
        decor(87, 36, [[7103, 7104], [7111, 7112], [7119, 7120]])
        decor(73, 26, [[2640], [2655]])
        decor(49, 38, [[7107], [7115]])
        decor(70, 39, [[2648, 2649]])
        objeto("luz_profana", "Eco da alcova", 88, 37)
        objeto("luz_profana", "Cinzas sob a galeria", 53, 29)

    props = root.find("properties")
    ET.SubElement(props, "property", name="expansao_last_dance", value="1")
    root.set("height", str(altura))
    root.set("nextobjectid", str(next_id))
    for layer in root.findall("layer"):
        layer.set("height", str(altura))
        layer.find("data").text = "\n" + ",\n".join(
            ",".join(map(str, row)) for row in grids[layer.get("name")]) + "\n"
    ET.indent(root)
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    expandir("antigo_arsenal_guardas", 36)
    expandir("corredores_profundos", 44)
