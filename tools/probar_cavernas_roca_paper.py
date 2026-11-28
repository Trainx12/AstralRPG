"""Prueba el tool/mine de una copia instalada, con Paper local sin plugins ni mundos remotos."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def run(java, datapack):
    base = ROOT / '.local/testsrv'
    work = Path(tempfile.mkdtemp(prefix='paper-roca-', dir=ROOT / '.local/gacha-cavernas-28-11'))
    for folder in ('libraries', 'versions', 'cache'):
        shutil.copytree(base / folder, work / folder)
    shutil.copy2(base / 'paper.jar', work / 'paper.jar')
    (work / 'eula.txt').write_text('eula=true\n')
    (work / 'server.properties').write_text(
        'server-ip=127.0.0.1\nserver-port=25648\nonline-mode=false\nlevel-name=probe\n'
        'level-type=minecraft:flat\ngenerate-structures=false\nview-distance=2\nsimulation-distance=2\n'
        'management-server-enabled=false\n')
    pack = work / 'probe/datapacks/test'
    pack.mkdir(parents=True)
    with zipfile.ZipFile(datapack) as z:
        for name in ('pack.mcmeta', 'data/astral/function/tool/mine.mcfunction',
                     'data/astral/tags/block/drillable.json', 'data/astral/tags/block/tree_logs.json',
                     'data/astral/function/tool/bosque_loot.mcfunction'):
            dest = pack / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(z.read(name))
    for world in ('cavernas_cristal', 'astral_bosque', 'oceano', 'vacio_estelar'):
        dim = pack / f'data/minecraft/dimension/{world}.json'
        dim.parent.mkdir(parents=True, exist_ok=True)
        dim.write_text(json.dumps({'type': 'minecraft:overworld', 'generator': {'type': 'minecraft:flat',
            'settings': {'biome': 'minecraft:plains', 'layers': [], 'features': False, 'lakes': False}}}))
    log = work / 'console.log'
    with log.open('w', encoding='utf8') as output:
        proc = subprocess.Popen([str(java), '-Xms512M', '-Xmx1536M', '-jar', 'paper.jar', '--nogui'],
                                cwd=work, stdin=subprocess.PIPE, stdout=output, stderr=subprocess.STDOUT, text=True)
        def send(command):
            proc.stdin.write(command + '\n')
            proc.stdin.flush()
        try:
            deadline = time.monotonic() + 180
            while 'Done (' not in log.read_text(encoding='utf8', errors='replace'):
                if proc.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError('Paper no arranco; revisar ' + str(log))
                time.sleep(1)
            for world in ('overworld', 'cavernas_cristal'):
                send(f'execute in minecraft:{world} run forceload add 0 0')
            time.sleep(3)
            for world in ('overworld', 'cavernas_cristal'):
                prefix = f'execute in minecraft:{world} positioned 0 100 0 run '
                send(prefix + 'summon armor_stand ~ ~ ~ {Tags:["roca.probe"],NoGravity:1b}')
                send(prefix + 'item replace entity @e[tag=roca.probe,distance=..1,limit=1] weapon.mainhand with diamond_pickaxe')
            time.sleep(.3)
            for world, block, empty in [('cavernas_cristal', b, True) for b in
                    ('stone', 'cobblestone', 'deepslate', 'cobbled_deepslate')] + [
                    ('overworld', 'stone', False), ('cavernas_cristal', 'diamond_ore', False)]:
                prefix = f'execute in minecraft:{world} positioned 0 100 0 run '
                key = world + '_' + block
                send(prefix + 'kill @e[type=item,distance=..4]')
                send(prefix + f'setblock ~ ~ ~ minecraft:{block}')
                send(prefix + 'execute as @e[tag=roca.probe,distance=..1,limit=1] run function astral:tool/mine')
                time.sleep(.3)  # Los items de loot spawn se agregan al mundo al terminar el tick.
                send(prefix + f'execute if block ~ ~ ~ air run say ROCA_AIR_{key}')
                cond = 'unless' if empty else 'if'
                send(prefix + f'execute {cond} entity @e[type=item,distance=..4] run say ROCA_DROP_OK_{key}')
            send('say ROCA_FIN')
            time.sleep(2)
            text = log.read_text(encoding='utf8', errors='replace')
            for world, block in [('cavernas_cristal', b) for b in
                    ('stone', 'cobblestone', 'deepslate', 'cobbled_deepslate', 'diamond_ore')] + [('overworld', 'stone')]:
                for check in ('AIR', 'DROP_OK'):
                    assert f'ROCA_{check}_{world}_{block}' in text, (check, world, block)
            assert 'Failed to load function astral:tool/mine' not in text
            print('Paper: 12 comprobaciones OK; roca sin items en Cavernas, mineral y Survival conservados.')
        finally:
            if proc.poll() is None:
                send('stop')
                proc.wait(timeout=60)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--java', type=Path, required=True)
    parser.add_argument('--datapack', type=Path, required=True)
    args = parser.parse_args()
    run(args.java.resolve(), args.datapack.resolve())
