"""Persistência portátil e dois ciclos do EXE real, por mensagens Win32 em janela oculta.

Cria somente um save artificial na extração de teste. Não é avaliação visual humana.
"""
import argparse
import ctypes
from ctypes import wintypes
import hashlib
import json
import logging
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time

RAIZ = Path(__file__).resolve().parents[1]


def executar_exe(exe, cwd, reliquias=False):
    user32 = ctypes.windll.user32
    callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows.argtypes = [callback, wintypes.LPARAM]
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0  # SW_HIDE; não captura teclado nem altera o foco do usuário
    env = {k: v for k, v in os.environ.items() if k not in ("SDL_VIDEODRIVER", "SDL_AUDIODRIVER")}
    proc = subprocess.Popen([str(exe)], cwd=cwd, env=env, startupinfo=startup)
    handles = []

    @callback
    def enumerar(hwnd, _):
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == proc.pid:
            handles.append(hwnd)
        return True

    inicio = time.perf_counter()
    for _ in range(100):
        user32.EnumWindows(enumerar, 0)
        if handles or proc.poll() is not None:
            break
        time.sleep(.1)
    assert handles and proc.poll() is None, ("EXE não abriu janela", proc.poll())
    hwnd = handles[0]

    def tecla(vk):
        scan = user32.MapVirtualKeyW(vk, 0)
        # Setas são teclas estendidas; sem este bit o SDL as interpreta como teclado numérico.
        extra = (1 << 24) if 0x25 <= vk <= 0x28 else 0
        user32.PostMessageW(hwnd, 0x100, vk, 1 | scan << 16 | extra)
        time.sleep(.12)
        user32.PostMessageW(hwnd, 0x101, vk, 0xC0000001 | scan << 16 | extra)
        time.sleep(.3)

    time.sleep(2)
    tecla(0x0D)  # Jogar
    tecla(0x0D)  # Slot 1: carregar fixture existente
    time.sleep(2)
    if reliquias:
        tecla(0x49)  # I: inventário
        tecla(0x09)  # Itens
        tecla(0x09)  # Chaves: três relíquias
        tecla(0x27)
        tecla(0x27)
        tecla(0x1B)  # fechar inventário
    tecla(0x1B)  # Pausa
    tecla(0x28)
    tecla(0x28)
    tecla(0x0D)  # Salvar
    time.sleep(.5)
    user32.PostMessageW(hwnd, 0x10, 0, 0)  # WM_CLOSE: saída normal, salva preferências
    for _ in range(60):
        if proc.poll() is not None:
            break
        time.sleep(.1)
    forçado = proc.poll() is None
    if forçado:
        proc.terminate()
        proc.wait(timeout=5)
    return dict(pid=proc.pid, exit_code=proc.returncode, encerramento_forcado=forçado,
                segundos=round(time.perf_counter()-inicio, 2), janela="oculta",
                entradas="Win32 PostMessage para Jogar, slot 1, Pausa/Salvar e WM_CLOSE; sem SendInput global")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pasta", type=Path)
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--reliquias", action="store_true", help="Confere ícones e persistência das três relíquias no EXE")
    args = parser.parse_args()
    pasta, saida = args.pasta.resolve(), args.saida.resolve()
    assert "_rc1_auditada_" in str(pasta), "Usar somente a extração descartável identificada."
    exe, bundle = pasta / "ProfaneEcho.exe", pasta / "_internal"
    assert exe.is_file() and not (pasta / "saves.db").exists(), "Não substituir saves existentes."
    sys.path.insert(0, str(RAIZ))
    sys.frozen, sys._MEIPASS, sys.executable = True, str(bundle), str(exe)
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    os.chdir(bundle)
    import pygame
    from core.runtime import caminho_persistente, raiz_assets
    from core import preferencias
    from core.game_scene import Gamescene
    from entities.objetos.item import get_item
    from save_manager import Savemaneger
    from logging_config import ARQUIVO_LOG
    assert raiz_assets() == bundle
    caminhos = {n: str(caminho_persistente(n)) for n in ("saves.db", "configuracoes_usuario.json", "jogo.log")}
    assert all(Path(p).parent == pasta for p in caminhos.values())
    assert Path(ARQUIVO_LOG) == pasta / "jogo.log"
    pygame.init()
    # As Celas permitem salvar sem inimigos próximos; combate bloqueia o save por regra.
    sala = "bloco_celas_esquecidas"
    s = Gamescene(pygame.display.set_mode((1280, 720)), sala_teste=sala)
    s.player.equipar(get_item(1))
    s.player.rect.topleft = (352, 320)
    s.player.defenir_checkpoint(sala, x=352, y=320)
    s.player.nivel, s.player.ecos, s.player.stamina = 11, 1234, 47
    if args.reliquias:
        from scripts.validar_one_more_try import RELIQUIAS
        for item_id, chave in RELIQUIAS.items():
            s.player.adicionar_ao_inventario(get_item(item_id))
            s.baus_abertos.add(chave)
    db = Savemaneger()
    assert db.salvar(1, s)
    original = db.carregar(1)
    db.fechar()
    prefs = preferencias.normalizar({"video": {"efeitos_visuais": False},
                                    "audio": {"geral": 37, "musica": 0, "efeitos": 0, "interface": 0, "ambiencia": 0}})
    assert preferencias.salvar(prefs)
    pygame.quit()
    ciclos = []
    for i in range(2):
        log = pasta / "jogo.log"
        offset = log.stat().st_size if log.exists() else 0
        db_antes = hashlib.sha256((pasta / "saves.db").read_bytes()).hexdigest()
        db_mtime = (pasta / "saves.db").stat().st_mtime_ns
        prefs_mtime = (pasta / "configuracoes_usuario.json").stat().st_mtime_ns
        ciclo = executar_exe(exe, pasta.parent, args.reliquias)  # cwd fora do exe/repositório
        trecho = log.read_bytes()[offset:].decode("utf-8", errors="replace")
        # A cena inicial é criada e o save em seguida recarrega a sala.
        ciclo["carregamentos_celas_no_log"] = trecho.count("carregando 'bloco_celas_esquecidas' via TMX")
        ciclo["save_sha256_antes"] = db_antes
        ciclo["save_sha256_depois"] = hashlib.sha256((pasta / "saves.db").read_bytes()).hexdigest()
        ciclo["db_gravado_pelo_exe"] = (pasta / "saves.db").stat().st_mtime_ns > db_mtime
        ciclo["preferencias_gravadas_pelo_exe"] = (pasta / "configuracoes_usuario.json").stat().st_mtime_ns > prefs_mtime
        ciclo["erros_log"] = [l for l in trecho.splitlines() if "[ERROR]" in l or "[CRITICAL]" in l]
        if args.reliquias:
            ciclo["icones_carregados_no_exe"] = {
                i: f"[SPRITES] item {i} carregado (48x48)" in trecho for i in RELIQUIAS
            }
            assert all(ciclo["icones_carregados_no_exe"].values()), ciclo
        ciclos.append(ciclo)
        assert ciclo["exit_code"] == 0 and not ciclo["encerramento_forcado"] and not ciclo["erros_log"]
        assert ciclo["carregamentos_celas_no_log"] >= 2
        assert ciclo["db_gravado_pelo_exe"] and ciclo["preferencias_gravadas_pelo_exe"]
        assert preferencias.carregar() == prefs
    db = Savemaneger()
    recuperado = db.carregar(1)
    db.fechar()
    assert recuperado["inventario"] == original["inventario"]
    if args.reliquias:
        assert all(recuperado["inventario"]["chaves"].count(i) == 1 for i in RELIQUIAS)
        assert recuperado["baus_abertos"] == original["baus_abertos"]
    assert recuperado["estado_jogador"]["atributos"]["nivel"] == 11
    assert recuperado["ecos"] == 1234
    assert recuperado["estado_jogador"]["stamina"] > 47, "O EXE deve salvar o estado regenerado"
    with sqlite3.connect(pasta / "saves.db") as conexao:
        assert conexao.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert all(Path(p).is_file() for p in caminhos.values())
    assert not any((bundle / nome).exists() for nome in caminhos)
    resultado = dict(caminhos=caminhos, cwd_lancamento=str(pasta.parent), ciclos=ciclos,
                     efeitos_persistidos=False, volume_geral_persistido=37,
                     save_preservado=True, nivel=11, ecos=1234,
                     reliquias_validadas=list(RELIQUIAS) if args.reliquias else [],
                     stamina_antes=original["estado_jogador"]["stamina"],
                     stamina_depois=recuperado["estado_jogador"]["stamina"],
                     fonte_fixture="Save artificial pela API; EXE carregou e gravou via Pausa/Salvar: mtime, hash e stamina regenerada conferidos; preferências regravadas ao encerrar",
                     limite="Automação de janela oculta; sem inspeção visual humana e sem medição de FPS do EXE")
    saida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(resultado, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
