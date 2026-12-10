"""Reúne evidências existentes em um ZIP pequeno; não executa nem modifica o jogo."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import xml.etree.ElementTree as ET
import zipfile
from artefatos import pasta as pasta_artefatos, raiz_artefatos, caminho_io

RAIZ = Path(__file__).resolve().parents[1]
BASE = RAIZ / "docs/beta/rc1_validacao_20261205"
DESTINO = pasta_artefatos("revisoes") / "revisao_rc1"
PACOTE = pasta_artefatos("releases") / "ProfaneEcho_Expansao_RC1_Auditada_Windows.zip"
REVISAO = pasta_artefatos("revisoes") / "ProfaneEcho_RC1_Revisao_Artistica_20261205.zip"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def ler(nome):
    return json.loads((BASE / nome).read_text(encoding="utf-8"))


def limpar(valor):
    if isinstance(valor, dict):
        return {k: limpar(v) for k, v in valor.items()}
    if isinstance(valor, list):
        return [limpar(v) for v in valor]
    if isinstance(valor, str):
        for path, substituto in ((RAIZ, "<REPOSITORIO>"), (RAIZ.parent, "<PASTA_DE_TRABALHO>")):
            valor = valor.replace(str(path), substituto).replace(path.as_posix(), substituto)
        return valor
    return valor


def gravar_json(nome, dados):
    (DESTINO / nome).write_text(json.dumps(limpar(dados), ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    global DESTINO, REVISAO, PACOTE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artefatos", type=Path)
    parser.add_argument("--verificar", action="store_true", help="Confere insumos sem gerar outra revisao")
    parser.add_argument("--destino", type=Path)
    parser.add_argument("--zip-revisao", type=Path)
    parser.add_argument("--pacote", type=Path)
    args = parser.parse_args()
    DESTINO = (args.destino or pasta_artefatos("revisoes", args.artefatos) / "revisao_rc1").resolve()
    REVISAO = (args.zip_revisao or pasta_artefatos("revisoes", args.artefatos) / REVISAO.name).resolve()
    PACOTE = (args.pacote or pasta_artefatos("releases", args.artefatos) / PACOTE.name).resolve()
    if not args.verificar:
        assert not DESTINO.exists() and not REVISAO.exists(), "Usar destino novo para a revisao."
    pacote, benchmark, persistencia = ler("pacote.json"), ler("benchmark.json"), ler("persistencia_final.json")
    assert pacote["sha256"] == sha(PACOTE) and pacote["crc"] == "ok"
    assert all(c["exit_code"] == 0 and c["db_gravado_pelo_exe"] and c["preferencias_gravadas_pelo_exe"]
               for c in persistencia["ciclos"])
    suite = ET.parse(BASE / "testes.xml").getroot().find("testsuite")
    assert int(suite.get("tests")) == 444
    assert all(suite.get(k) == "0" for k in ("failures", "errors", "skipped"))
    inicial = ler("estado_inicial.json")
    alterados = [n for n, digest in inicial["arquivos"].items() if sha(RAIZ / n) != digest]
    assert not alterados, alterados
    estavel = pasta_artefatos("releases", args.artefatos) / "ProfaneEcho_Beta_Windows.zip"
    original = pasta_artefatos("releases", args.artefatos) / "ProfaneEcho_Expansao_RC1_Windows.zip"
    assert sha(estavel) == inicial["zip_estavel"] and sha(original) == inicial["zip_rc1"]
    pasta_estavel = pasta_artefatos("releases", args.artefatos) / "ProfaneEcho_Beta_Windows"
    backup = pasta_artefatos("backups", args.artefatos) / "ProfaneEcho_Backup_PreExpansao_2026-12-05_150902/ProfaneEcho_Beta_Windows"
    pasta_estavel, backup = caminho_io(pasta_estavel), caminho_io(backup)
    a = {p.relative_to(pasta_estavel).as_posix(): sha(p) for p in pasta_estavel.rglob("*") if p.is_file()}
    b = {p.relative_to(backup).as_posix(): sha(p) for p in backup.rglob("*") if p.is_file()}
    assert a == b
    if args.verificar:
        print("Insumos, candidata e beta estavel conferidos nos novos caminhos.")
        return
    DESTINO.mkdir(parents=True)
    (DESTINO / "evidencias").mkdir()
    (DESTINO / "capturas").mkdir()
    (DESTINO / "comparativos").mkdir()
    for nome in ("pacote.json", "coleta_anterior.json", "coleta_rc1.json", "comparacao_coleta.json",
                 "campanha_pacote.json", "persistencia_final.json", "capturas.json", "benchmark.json"):
        gravar_json("evidencias/" + nome, ler(nome))
    gravar_json("AUDITORIA_FONTES.json", dict(resultado="aprovado", **pacote["fontes"]))
    preservacao = dict(arquivos_protegidos_inalterados=len(inicial["arquivos"]), arquivos_alterados=alterados,
                      zip_estavel_sha256=sha(estavel), zip_rc1_original_sha256=sha(original),
                      arquivos_da_pasta_estavel_iguais_ao_backup=len(a),
                      saves_config_log_do_repositorio="hashes preservados", git="Sem add, commit ou push")
    gravar_json("evidencias/preservacao.json", preservacao)
    (BASE / "preservacao_final.json").write_text(json.dumps(preservacao, ensure_ascii=False, indent=2), encoding="utf-8")
    suite.set("hostname", "maquina-local")
    ET.ElementTree(suite).write(DESTINO / "evidencias/testes.xml", encoding="utf-8", xml_declaration=True)
    shutil.copy2(BASE / "frames_benchmark.csv", DESTINO / "evidencias/frames_benchmark.csv")
    with zipfile.ZipFile(PACOTE) as z:
        assert z.testzip() is None
        arquivos = [dict(arquivo=i.filename, bytes=i.file_size, crc32=f"{i.CRC:08x}",
                         sha256=hashlib.sha256(z.read(i)).hexdigest()) for i in z.infolist()]
    gravar_json("MANIFESTO_ZIP.json", dict(zip=PACOTE.name, bytes=PACOTE.stat().st_size, sha256=sha(PACOTE),
                                         quantidade=len(arquivos), arquivos=arquivos))
    capturas = ler("capturas.json")
    for c in capturas:
        shutil.copy2(BASE / c["arquivo"], DESTINO / c["arquivo"])
    pares = []
    titulos = {"deposito": "Depósito do Arsenal", "galeria": "Galeria inferior", "alcova": "Alcova secreta"}
    for area, titulo in titulos.items():
        for tipo, detalhe in (("area", "área"), ("combate", "encontro"), ("recompensa", "recompensa")):
            pares.append(dict(titulo=f"{titulo}: {detalhe}",
                              antes=f"capturas/{area}_{tipo}_desligados.png", depois=f"capturas/{area}_{tipo}_ligados.png",
                              a="Efeitos desligados", b="Efeitos ligados",
                              nota="Renderização automatizada da RC1, 1280×720; mesmo estado e câmera em ambos os lados. Fixture de composição, não captura do EXE."))
    for codigo, titulo in (("01_celas", "Celas"), ("02_arsenal_acesso", "Acesso do Arsenal"),
                          ("03_corredores_acesso", "Acesso dos Corredores"), ("04_arena", "Arena")):
        for versao in ("antes", "depois"):
            arquivo = RAIZ / f"docs/beta/expansao/{versao}/{codigo}_desligados.png"
            shutil.copy2(arquivo, DESTINO / f"comparativos/{codigo}_{versao}.png")
        pares.append(dict(titulo=f"Antes/depois: {titulo}", antes=f"comparativos/{codigo}_antes.png",
                          depois=f"comparativos/{codigo}_depois.png", a="Antes da expansão", b="RC1",
                          nota="Capturas arquivadas da implementação, 1280×720, efeitos desligados e mesma posição no mundo. A câmera pode mudar com a altura do mapa. As salas opcionais não existiam antes."))
    for nome in ("03b_ecofoco_menu", "05_fim_beta"):
        shutil.copy2(RAIZ / f"docs/beta/expansao/percurso_opcional/{nome}.png", DESTINO / f"capturas/{nome}_arquivo.png")
    gravar_json("comparativos/pares.json", pares)
    dados_bench = benchmark["resumo"]
    linhas = []
    nomes = {**titulos, "chefe": "Chefe"}
    for m in dados_bench:
        linhas.append(f"| {'Exploração' if m['tipo']=='exploracao' else 'Combate'} — {nomes[m['area']]} | "
                      f"{'Ligados' if m['efeitos'] else 'Desligados'} | {m['fps_medio']:.1f} | {m['fps_minimo_frame']:.1f} | "
                      f"{m['p95_ms']:.2f} | {m['acima_33_33ms']} |")
    pior = max(dados_bench, key=lambda m: m["frame_max_ms"])
    pendencias = """# Pendências para aprovação

- Teste visual humano do EXE no Windows alvo: iluminação, legibilidade, enquadramento, encontros e recompensas.
- Confirmar com mouse físico as quatro evoluções do Ecofoco, salvar/reabrir e concluir a campanha no EXE. A cobertura automatizada passou; essa confirmação humana não foi realizada.
- Medir FPS e avaliar interrupções perceptíveis em gameplay visível no EXE. O benchmark entregue usa SDL dummy e não comprova desempenho da janela real.
- Os registros anteriores de áudio incluem itens `SEM_REGISTRO`. Foram preservados e incluídos; não foram reclassificados como licenciados nesta revisão de distribuição.
- Promoção da RC1 depende de aprovação explícita. A beta estável permanece preservada.

Sem recurso obrigatório de runtime ausente na auditoria final. O número histórico 450 está retificado; sua origem sem registro de execução não é uma perda comprovada de testes.
"""
    (DESTINO / "PENDENCIAS.md").write_text(pendencias, encoding="utf-8")
    relatorio = f"""# RELATÓRIO DE VALIDAÇÃO RC1 — PROFANE ECHO

**05/12/2026 — candidata empacotada e auditada, pronta para teste visual humano.** A beta estável não foi substituída. Nenhuma funcionalidade ou código de runtime foi alterado neste fechamento.

## Resultado e limites

| Verificação | Resultado | Tipo de evidência |
|---|---|---|
| Suíte | **444 coletados e aprovados**, zero falhas, erros ou pulos; 46,17 s | pytest no código-fonte |
| Testes anteriores | **426 + 18 = 444**, zero perdas e zero desseleções | Coleta do backup pré-expansão comparada à RC1 |
| Ecofoco | 9 casos de evolução e 17 de dano/Ecofoco aprovados; mouse simulado confirma Vigor, Resistência, Força e Destreza | Eventos Pygame via `atualizar()`, incluindo save/load e morte/retorno |
| Campanha | Quatro fases, desvios, recompensas, save/load, respawn, chefe e tela final aprovados em 10.699 frames | Teclado simulado, física/IA reais, recursos do ZIP e `_MEIPASS` simulado |
| Windows EXE | Dois ciclos de abrir, carregar, Pausa/Salvar e fechar; retorno 0, sem erros no log | Executável real, automação Win32, janela oculta |
| GUI e arte | 18 capturas novas + 8 antes/depois + 2 de arquivo, todas 1280×720 | Renderização automatizada; teste visual humano ainda pendente |
| ZIP | CRC aprovado; {pacote['arquivos_zip']:,} arquivos, 5.649 assets e 21 referências TMX/TSX conferidos | Auditoria estática e comparação de hashes |

A campanha acima roda pelo Python com os recursos empacotados; **não é uma campanha jogada no executável**. Os 75 módulos extraídos do EXE correspondem ao código validado (bytecode, constantes e escopo; caminhos de debug ignorados). O smoke de inicialização e a automação do EXE não equivalem à aprovação visual humana.

## 450, 426 e 444

O backup anterior à expansão coleta **426** testes. A expansão acrescentou os **18** casos de `test_expansao_final.py`. Um teste foi renomeado de `test_distribuicao_dos_cinco_itens_sem_repeticao` para `test_reliquias_unicas_e_recompensas_limitadas_na_expansao`; nenhum teste antigo ficou sem correspondência, nenhum arquivo foi excluído e `pytest.ini` permaneceu igual.

O relatório histórico dizia **450 passed**, mas não há log ou coleta preservada que sustente esse número. O cache acumulado de 486 nodeids também não representa uma execução. O baseline comprovado é **426**, e não se pode inferir que seis testes foram removidos. `docs/RELATORIO_THE_LAST_DANCE.md` foi retificado. [Comparação completa](@@evidencias/comparacao_coleta.json).

## Fontes, assets e empacotamento

A falha estava na expectativa do validador: `fontes/` contém referências de desenvolvimento, não a tipografia usada pelo jogo. `ui.estilo` chama `pygame.font.SysFont`, selecionando candidatas do sistema (neste Windows, Palatino Linotype e Georgia). Na ausência de todas as candidatas, usa **`_internal/pygame/freesansbold.ttf`**, presente no ZIP. A simulação dessa ausência renderizou títulos/texto e conferiu glifos portugueses com o fallback extraído.

O artefato inspecionado contém `assets/sprites/_entrada/fontes/antiquity_print/antiquity-print.ttf` e o fallback do Pygame; **não contém Orbitron**. O runtime não referencia Orbitron nem Antiquity. Nenhuma fonte foi duplicada para satisfazer a auditoria. [Resultado das fontes](@@AUDITORIA_FONTES.json).

No modo PyInstaller, `core.runtime.raiz_assets()` e o diretório de trabalho de `main.py` apontam para `_MEIPASS` (`_internal`). Referências dos mapas resolvem a partir dos respectivos TMX/TSX. `itens.json` e os assets do ZIP coincidem com os arquivos validados. A execução fora do repositório confirmou a independência de caminhos do projeto e de `.venv`.

O build Windows original foi concluído; este fechamento **reempacotou o mesmo EXE**, sem recompilá-lo. Foram retirados 15 documentos/vídeo de desenvolvimento de `_internal/fontes` e incluídos a licença MIT do projeto, a licença do Python e os textos oficiais do pygame-ce 2.5.7 e suas dependências. Créditos, registros de arte/áudio e licenças do NumPy estão presentes, com links locais principais válidos. A origem dos textos do pygame está registrada em `creditos/pygame-ce-2.5.7/ORIGEM.json` no ZIP, a partir do [repositório oficial, versão 2.5.7](https://github.com/pygame-community/pygame-ce/tree/2.5.7/docs/licenses).

Não foram encontrados saves, preferências pessoais, logs, `.env`, `.git`, `.venv`, caches, `.tmp`, `.bak` ou vídeos de desenvolvimento no ZIP. Os dados criados pelos testes ficaram somente nas extrações descartáveis, fora do pacote.

## Persistência portátil

`saves.db`, `configuracoes_usuario.json` e `jogo.log` ficam **ao lado de `ProfaneEcho.exe`**, fora de `_internal`, independentemente da pasta de lançamento. Extraia todo o ZIP para uma pasta gravável, como Documentos. Não é necessário instalar Python ou colocar o jogo no repositório. Pasta protegida contra escrita não faz parte do modo portátil validado.

Um save artificial com nível 11, 1.234 Ecos e inventário equipado foi carregado e gravado pelo EXE em dois ciclos. Hash/mtime do banco e mtime das preferências mudaram; stamina passou de 47 para {persistencia['stamina_depois']:.1f} por regeneração e foi salva. Nível, Ecos, inventário e opções persistiram; SQLite passou em `integrity_check`. Cada processo encerrou normalmente, sem erros. [Evidência do EXE](@@evidencias/persistencia_final.json).

O esquema e a migração de saves existentes não foram alterados; os testes de save antigo e recompensas da expansão passaram. Para transportar uma partida, feche o jogo, guarde uma cópia e transfira `saves.db` e, se desejado, `configuracoes_usuario.json` para junto do novo EXE. Nenhum save pessoal foi utilizado ou substituído.

## Desempenho automatizado

Windows 11 Home 10.0.26300, Ryzen 7 5700G, Radeon integrada; Python 3.14.7 e pygame-ce 2.5.7. SDL de vídeo/áudio **dummy**, 1280×720, zoom 1,35, sem limitador: `update + draw + flip + audio`. Dois ciclos em ordem alternada, 90 frames de aquecimento + 360 medidos por ciclo: **720 frames por opção/cenário**. A fixture repõe HP para manter combate, com dano efetivo confirmado.

Estes são FPS equivalentes ao tempo de processamento automatizado, **não FPS medidos do EXE em gameplay visível**. Média = 1000/tempo médio; mínimo = 1000/maior tempo de um frame. Variação entre ciclos impede atribuir toda diferença aos efeitos.

| Cenário | Efeitos | FPS médio | FPS mínimo | P95 (ms) | Frames >33,33 ms |
|---|---|---:|---:|---:|---:|
{chr(10).join(linhas)}

Houve um pico isolado de **{pior['frame_max_ms']:.2f} ms** no combate do depósito com efeitos desligados ({pior['acima_33_33ms']}/720 frames acima de 33,33 ms). É um sinal de possível interrupção; **quedas perceptíveis não foram avaliadas por uma pessoa no EXE**. [Amostras brutas](@@evidencias/frames_benchmark.csv) e [estatísticas por rodada](@@evidencias/benchmark.json).

## Revisão artística e identificação

Abra [index.html](@@index.html) após extrair o pacote de revisão. Os nove pares novos mostram depósito, galeria e alcova em exploração, combate e recompensa, com efeitos ligados/desligados e estado/câmera idênticos. Recompensas usam fixture de composição sem inimigos; a coleta no percurso foi validada separadamente. Os quatro pares antes/depois são capturas arquivadas da implementação, na mesma posição do mundo; a altura maior dos mapas pode mudar a câmera. Ecofoco e tela final são duas capturas de arquivo identificadas.

- Distribuição: `{PACOTE.name}` — **{pacote['bytes']:,} bytes**, {pacote['arquivos_zip']:,} arquivos.
- SHA-256 do ZIP: `{pacote['sha256']}`.
- SHA-256 do EXE: `{pacote['manifesto']['executavel_sha256']}` (igual à RC1 original).
- [Manifesto completo, com hash por arquivo](@@MANIFESTO_ZIP.json).
- Preservados: os {len(inicial['arquivos'])} arquivos monitorados do projeto e os **{len(a)} arquivos da pasta estável**, iguais ao backup. ZIP estável: `{sha(estavel)}`.
- Sem `git add`, commit ou push. O ZIP RC1 original também permanece intacto.

[Pendências para aprovação](@@PENDENCIAS.md): teste visual humano, mouse físico no Ecofoco, desempenho perceptível do EXE, registros de áudio anteriores e autorização explícita antes de promover a candidata.
"""
    (DESTINO / "RELATORIO_VALIDACAO_RC1.md").write_text(relatorio.replace("@@", ""), encoding="utf-8")
    (RAIZ / "docs/RELATORIO_VALIDACAO_RC1.md").write_text(relatorio.replace("@@", DESTINO.as_posix() + "/"), encoding="utf-8")
    (BASE / "RELATORIO_VALIDACAO_RC1.md").write_text(relatorio.replace("@@", DESTINO.as_posix() + "/"), encoding="utf-8")
    pagina = """<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Profane Echo — revisão RC1</title><style>
:root{color-scheme:dark;font:16px system-ui;background:#101117;color:#e6e2eb}body{margin:24px auto;max-width:1360px;padding:0 20px}h1{font-size:26px}p{line-height:1.5;max-width:1080px}a{color:#c2adf7}button,select{font:inherit;background:#252331;color:inherit;border:1px solid #656070;padding:8px;border-radius:4px;margin:4px}select{max-width:95%}label{margin:4px}input[type=range]{width:min(500px,90%)}.scroll{overflow:auto;border:1px solid #5c5268}.frame{position:relative;width:1280px;aspect-ratio:1280/720}.frame img{display:block;width:100%;height:100%}#after{position:absolute;inset:0;clip-path:inset(0 0 0 50%)}.labels{display:flex;justify-content:space-between;max-width:1280px;padding:8px 0;color:#d0c2e9}.fit .frame{max-width:100%}details{margin:24px 0}small{color:#b7b0bf}.archive{display:flex;gap:16px;flex-wrap:wrap}.archive img{max-width:320px;height:auto}
</style><h1>Profane Echo · The Last Dance · RC1</h1>
<p><b>Revisão artística — 05/12/2026.</b> Capturas automatizadas do render do jogo, sem edição dos pixels, em 1280×720. Aprovação visual humana e desempenho do EXE ainda pendentes.</p>
<p><a href="RELATORIO_VALIDACAO_RC1.md">Relatório</a> · <a href="PENDENCIAS.md">Pendências</a> · <a href="AUDITORIA_FONTES.json">Auditoria de fontes</a> · <a href="MANIFESTO_ZIP.json">Manifesto do ZIP</a></p>
<label for="scene">Comparativo</label><select id="scene"></select><p id="note"></p>
<button id="onlyA">Mostrar antes / desligados</button><button id="both">Comparar</button><button id="onlyB">Mostrar depois / ligados</button>
<p><label>Divisão <input id="split" type="range" min="0" max="100" value="50"></label><label><input id="fit" type="checkbox"> Ajustar à largura da tela</label></p>
<div class="labels"><a id="linkA"></a><a id="linkB"></a></div><div class="scroll" id="view"><div class="frame"><img id="before"><img id="after"></div></div>
<p><small>A visualização começa em tamanho nativo. Arraste a divisão ou abra os PNGs pelos links. Ajustar a largura altera somente a exibição no navegador.</small></p>
<details><summary>Ecofoco e tela final — capturas de arquivo da expansão</summary><p>Renderizações automatizadas do percurso; não são screenshots do executável Windows nesta revisão.</p><div class="archive"><a href="capturas/03b_ecofoco_menu_arquivo.png"><img src="capturas/03b_ecofoco_menu_arquivo.png" alt="Ecofoco, captura de arquivo"></a><a href="capturas/05_fim_beta_arquivo.png"><img src="capturas/05_fim_beta_arquivo.png" alt="Tela final, captura de arquivo"></a></div></details>
<script>const pairs=__PARES__;const $=id=>document.getElementById(id);pairs.forEach((p,i)=>{let o=document.createElement('option');o.value=i;o.textContent=p.titulo;$('scene').append(o)});
function split(n){$('split').value=n;$('after').style.clipPath=`inset(0 0 0 ${n}%)`}
function show(){let p=pairs[+$('scene').value];$('before').src=p.antes;$('before').alt=p.a;$('after').src=p.depois;$('after').alt=p.b;$('linkA').href=p.antes;$('linkA').textContent=p.a+' · PNG 1280×720';$('linkB').href=p.depois;$('linkB').textContent=p.b+' · PNG 1280×720';$('note').textContent=p.nota;split(50)}
$('scene').onchange=show;$('split').oninput=e=>split(e.target.value);$('onlyA').onclick=()=>split(100);$('onlyB').onclick=()=>split(0);$('both').onclick=()=>split(50);$('fit').onchange=e=>$('view').classList.toggle('fit',e.target.checked);show();</script></html>"""
    (DESTINO / "index.html").write_text(pagina.replace("__PARES__", json.dumps(pares, ensure_ascii=False)), encoding="utf-8")
    (DESTINO / "LEIA-ME.txt").write_text("Extraia todo este ZIP e abra index.html. Não exige internet.\n"
                                         "Distribuição do jogo em ZIP separado: " + PACOTE.name + "\n"
                                         "Este pacote contém evidências, sem executável nem saves.\n", encoding="utf-8")
    # Validar resolução diretamente pelo cabeçalho PNG, sem regravar as imagens.
    imagens = list(DESTINO.rglob("*.png"))
    assert len(imagens) == 28
    for p in imagens:
        dados = p.read_bytes()
        assert dados[:8] == b"\x89PNG\r\n\x1a\n"
        assert (int.from_bytes(dados[16:20]), int.from_bytes(dados[20:24])) == (1280, 720), p
    for p in pares:
        assert (DESTINO / p["antes"]).is_file() and (DESTINO / p["depois"]).is_file()
    for href in re.findall(r"\]\(([^)]+)\)", (DESTINO / "RELATORIO_VALIDACAO_RC1.md").read_text(encoding="utf-8")):
        if not href.startswith("https://"):
            assert (DESTINO / href).is_file(), href
    gravar_json("MANIFESTO_REVISAO.json", {p.relative_to(DESTINO).as_posix(): sha(p)
                                         for p in sorted(DESTINO.rglob("*")) if p.is_file()})
    with zipfile.ZipFile(REVISAO, "x", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(DESTINO.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(DESTINO).as_posix())
    with zipfile.ZipFile(REVISAO) as z:
        assert z.testzip() is None
        quantidade = len(z.namelist())
    resultado = dict(zip=str(REVISAO), bytes=REVISAO.stat().st_size, sha256=sha(REVISAO),
                     arquivos=quantidade, imagens_1280x720=len(imagens), pares=len(pares), crc="ok")
    (BASE / "entrega_final.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(resultado, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
