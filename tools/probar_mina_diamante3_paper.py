"""Prueba local aislada: carga Skript, limites y ambos moldes profundos.

No accede al servidor remoto. Requiere un Paper local con dependencias de Minas.
"""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'datapack-src'))
import minas


def run(base, java, work):
    server = work / 'paper'
    server.mkdir(parents=True, exist_ok=True)
    for name in ('libraries', 'versions', 'cache'):
        if not (server / name).exists():
            shutil.copytree(base / name, server / name)
    shutil.copy2(base / 'paper.jar', server / 'paper.jar')
    (server / 'eula.txt').write_text('eula=true\n')
    (server / 'server.properties').write_text(
        'server-ip=127.0.0.1\nserver-port=25647\nonline-mode=false\nlevel-name=world\n'
        'level-type=minecraft:flat\ngenerator-settings={"layers":[{"block":"minecraft:bedrock","height":1}],"biome":"minecraft:plains"}\n'
        'generate-structures=false\nmanagement-server-enabled=false\nview-distance=2\nsimulation-distance=2\n')
    plugins = server / 'plugins'
    plugins.mkdir(exist_ok=True)
    for name in ('skript.jar', 'Vault.jar', 'EssentialsX.jar', 'AstralMinasLimite.jar', 'nightcore.jar', 'excellentenchants.jar'):
        shutil.copy2(base / 'plugins' / name, plugins / name)
    scripts = plugins / 'Skript/scripts'
    scripts.mkdir(parents=True, exist_ok=True)
    (scripts / 'astral_minas.sk').write_text(minas.script('world', 'minecraft:overworld'), encoding='utf8')
    (scripts / 'probe.sk').write_text('''function rk_sumar(p: player, tipo: text, valor: number):
    stop

command /d3probe:
    executable by: console
    trigger:
        set {_w} to world "world"
        set {_a} to am_in_pit(location(9298, 37, 78, {_w}), 19)
        set {_b} to am_in_pit(location(9328.999, 92.999, 108.999, {_w}), 19)
        set {_c} to am_in_pit(location(9298, 36.999, 78, {_w}), 19)
        set {_d} to am_in_pit(location(9298, 37, 77.999, {_w}), 19)
        set {_e} to am_in_pit(location(8786, 37, 78, {_w}), 18)
        set {_f} to am_in_pit(location(8786, 73, 78, {_w}), 18)
        send "D3BOUNDS %{_a}% %{_b}% %{_c}% %{_d}% %{_e}% %{_f}%" to sender
''', encoding='utf8')
    log = work / 'paper.log'
    with log.open('w', encoding='utf8') as out:
        process = subprocess.Popen([str(java), '-Xms512M', '-Xmx1536M', '-jar', 'paper.jar', '--nogui'],
                                   cwd=server, stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT, text=True)
        def command(text, delay=2):
            process.stdin.write(text + '\n')
            process.stdin.flush()
            time.sleep(delay)
        try:
            for _ in range(180):
                text = log.read_text('utf8', errors='replace')
                if 'Done (' in text:
                    break
                if process.poll() is not None:
                    raise RuntimeError('Paper termino: ' + str(log))
                time.sleep(1)
            else:
                raise TimeoutError('Paper no inicio')
            command('skript reload all', 8)
            text = log.read_text('utf8', errors='replace')
            assert 'All scripts loaded without errors.' in text, text[-12000:]
            command('d3probe')
            command('execute in minecraft:overworld run forceload add 9297 77 9392 109')
            for text in minas.diamond3_excavation():
                command(text.replace(minas.DIM, 'minecraft:overworld'), 0.1)
            command('minasmoldes 19', 6)
            command('minasreset 19', 3)
            command('minasreset 19', 3)
            command('minasmoldes 18', 6)
            command('execute in minecraft:overworld run forceload add 8786 78 8816 108')
            command('minasreset 18', 3)
            command('execute in minecraft:overworld run forceload add 9297 77 9329 109')
            command('execute in minecraft:overworld if block 9298 36 78 minecraft:bedrock run minecraft:scoreboard players set D3FLOOR_OK am_goal 1')
            command('execute in minecraft:overworld if block 9298 37 77 minecraft:bedrock run minecraft:scoreboard players set D3WALL_OK am_goal 1')
            command('execute in minecraft:overworld if block 9298 72 78 minecraft:diamond_block run minecraft:scoreboard players set D3OLD_FLOOR_REMOVED am_goal 1')
            text = log.read_text('utf8', errors='replace')
            assert 'D3BOUNDS true true false false false true' in text
            assert text.count('Successfully cloned 32674 block(s)') == 2, text[-9000:]
            assert text.count('Successfully cloned 21142 block(s)') == 2, text[-9000:]
            assert 'Successfully cloned 19220 block(s)' in text
            assert all(s in text for s in ('D3FLOOR_OK', 'D3WALL_OK', 'D3OLD_FLOOR_REMOVED'))
            assert 'Encountered' not in text and 'Cannot access blocks outside' not in text
        finally:
            if process.poll() is None:
                command('stop', 1)
                process.wait(timeout=60)
    print('OK: Skript, limites, dos moldes 19 (4 clones), mina 18 intacta. Log: ' + str(log))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, required=True)
    parser.add_argument('--java', type=Path, required=True)
    parser.add_argument('--work', type=Path, default=ROOT / '.local/mina19-task/runtime')
    args = parser.parse_args()
    run(args.base.resolve(), args.java.resolve(), args.work.resolve())
