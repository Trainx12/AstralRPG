"""Banco aislado y nuevo: tickets reales, Skript y controladores Mythic. Sin panel ni red remota."""
import argparse
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'datapack-src'))


def run(java, base, checks_only=False):
    from mazmorras_copias import script
    from mundos_cargados import script as extra_script, areas_mazmorras
    from infinita import script as inf_script
    from mobs.mazmorra import MINA
    from mobs.mazmorras_data import catalog
    from mobs.terreno import get
    work = ROOT / '.local' / ('mundos-cargados-' + str(time.time_ns()))
    srv = work / 'server'
    srv.mkdir(parents=True)
    for folder in ('libraries', 'versions', 'cache'):
        shutil.copytree(base / folder, srv / folder)
    shutil.copy2(base / 'paper.jar', srv / 'paper.jar')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    (srv / 'eula.txt').write_text('eula=true\n')
    (srv / 'server.properties').write_text(f'server-ip=127.0.0.1\nserver-port={port}\nonline-mode=false\nlevel-name=world\nlevel-type=minecraft:flat\ngenerate-structures=false\nmanagement-server-enabled=false\nspawn-protection=0\nview-distance=2\nsimulation-distance=2\n')
    (srv / 'spigot.yml').write_text('settings:\n  attribute:\n    maxHealth:\n      max: 1.0E15\n    attackDamage:\n      max: 1.0E15\n')
    plugins = srv / 'plugins'
    plugins.mkdir()
    for name in ('mythicmobs', 'bettermodel', 'packetevents', 'skript'):
        shutil.copy2(base / 'plugins' / (name + '.jar'), plugins / (name + '.jar'))
    for folder in ('mobs', 'skills'):
        target = plugins / 'MythicMobs' / folder
        target.mkdir(parents=True)
        # Exclusivamente YAML de HEAD: los retoques locales previos son de otra tarea.
        names = subprocess.check_output(['git', 'ls-tree', '--name-only', 'HEAD', f'build/mythicmobs/{folder}/'], cwd=ROOT, text=True).splitlines()
        for name in names:
            if name.endswith('.yml'):
                (target / Path(name).name).write_bytes(subprocess.check_output(['git', 'show', 'HEAD:' + name], cwd=ROOT))
    shutil.copytree(ROOT / 'build/models', plugins / 'BetterModel/models')
    shutil.copy2(ROOT / 'datapack-src/mobs/bettermodel_config.yml', plugins / 'BetterModel/config.yml')
    if (base / 'plugins/BetterModel/.cache').exists():
        shutil.copytree(base / 'plugins/BetterModel/.cache', plugins / 'BetterModel/.cache')
    scripts = plugins / 'Skript/scripts'
    scripts.mkdir(parents=True)
    (scripts / 'probe.sk').write_text('function astral_renac(p: player) :: number:\n    return 0\n', encoding='utf8')
    for name, text in [('astral_mazmorras_copias', script(minutos=1)),
                       ('astral_mundos_cargados', extra_script()), ('astral_infinita', inf_script())]:
        (scripts / (name + '.sk')).write_text(text, encoding='utf8')
    packs = srv / 'world/datapacks'
    packs.mkdir(parents=True)
    for name in ('build/AstralRPG-Items.zip', 'build/lag-parte2/zzzzz-AstralRPG-Copias.zip'):
        shutil.copy2(ROOT / name, packs / Path(name).name)
    from minijuegos_datapack import Adapter, MAPS
    for world in ('parkour_paradise3', 'parkour_spiral2'):
        cfg = MAPS[world]
        adapter = Adapter(world, ROOT / '.local/mapas' / cfg['source'], cfg['prefix'], cfg['console'])
        files = adapter.build()
        # Simular el adaptador anterior instalado: el overlay debe sustituir estos wrappers.
        for key, target in adapter.schedules.items():
            files[f'data/{adapter.main}/function/astral/s/{key}.mcfunction'] = f'execute in minecraft:{world} run function {target}'
        tick = f'data/{adapter.main}/function/tick_2.mcfunction'
        files[tick] = f'scoreboard players add #{cfg["prefix"]} probe.poll 1\n' + files[tick]
        with zipfile.ZipFile(packs / (world + '-privado.zip'), 'w') as z:
            for name, body in files.items():
                z.writestr(name, body)
    shutil.copy2(ROOT / 'build/mundos-cargados/zzzzzz-AstralRPG-Mundos.zip', packs / 'zzzzzz-AstralRPG-Mundos.zip')
    ds = [d for d in [MINA, *catalog()] if d['key'] != 'santuario']
    config = {'mazmorras': []}
    for d in ds:
        rooms = []
        for r in d['rooms']:
            floors = []
            for x, y, z in r['spawn_points']:
                floors.append([x, y, z, get(d['world'], x, y-1, z)])
            rooms.append({'id': r['id'], 'center': list(r['centro']), 'arrival': list(r['llegada']),
                          'floors': floors, 'npcs': list(r.get('final_npcs', {}).values()),
                          'waves': len(r['oleadas']), 'boss': bool(r.get('boss_room'))})
        config['mazmorras'].append({'key': d['key'], 'world': d['world'], 'rooms': rooms,
                                   'tickets': len(areas_mazmorras()[d['world']])})
    probe = plugins / 'MundosProbe'
    probe.mkdir()
    (probe / 'config.yml').write_text(json.dumps(config), encoding='utf8')
    deps = [*srv.joinpath('libraries').rglob('*.jar'), *srv.joinpath('versions').rglob('*.jar'), *plugins.glob('*.jar')]
    subprocess.run([str(java), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-encoding', 'UTF-8',
                    '-classpath', os.pathsep.join(map(str, deps)), '-d', str(work),
                    str(ROOT / 'datapack-src/test_runtime/MundosProbe.java')], check=True)
    with zipfile.ZipFile(plugins / 'MundosProbe.jar', 'w') as z:
        for p in (work / 'astraltest').glob('*.class'):
            z.write(p, 'astraltest/' + p.name)
        z.writestr('plugin.yml', "name: MundosProbe\nversion: 1\nmain: astraltest.MundosProbe\napi-version: '26.1.2'\ndepend: [MythicMobs,BetterModel]\nloadbefore: [Skript]\ncommands:\n  mundosprobe: {}\n  spawn: {}\n")
    log = work / 'paper.log'
    with log.open('w', encoding='utf8') as output:
        output.write('MUNDOS MODE ' + ('checks-only' if checks_only else 'full') + '\n')
        output.flush()
        proc = subprocess.Popen([str(java), '-Xmx3G', '-jar', 'paper.jar', '--nogui'], cwd=srv,
                                stdin=subprocess.PIPE, stdout=output, stderr=subprocess.STDOUT, text=True)
        def cmd(c):
            proc.stdin.write(c + '\n'); proc.stdin.flush()
        def wait_for(marker, timeout):
            for _ in range(timeout):
                if marker in log.read_text('utf8', errors='replace'):
                    return
                if proc.poll() is not None:
                    raise RuntimeError('Paper termino: ' + str(log))
                time.sleep(1)
            raise TimeoutError(marker + ': ' + str(log))
        try:
            wait_for('For help, type', 240)
            cmd('mundosprobe seed')
            time.sleep(4)
            cmd('mundosprobe controllers')
            cmd('skript reload astral_mazmorras_copias')
            time.sleep(30)
            cmd('mundosprobe empty')
            # Cada recorrido mata las oleadas reales para verificar su progresion;
            # no representa combate manual ni certifica el terreno del mapa privado.
            for d in ([] if checks_only else ds):
                key = d['key']
                cmd('mundosprobe enter ' + key)
                time.sleep(4)
                cmd('mundosprobe active ' + key)
                wait_for('MUNDOS DUNGEON DONE ' + key, 180)
                time.sleep(85 if key == 'forja' else 25)
                cmd('mundosprobe released ' + key)
                time.sleep(4)
                cmd('mundosprobe reentered ' + key)
                time.sleep(25)
            for step, seconds in [('extras', 7), ('extras-active', 7), ('extras-empty', 2),
                                  ('extras-idle', 2),
                                  ('inf-enter', 5), ('inf-active', 4), ('inf-empty', 2),
                                  ('cancel-start', 25), ('cancel-finished', 1),
                                  ('party-start', 4), ('party-active', 25), ('result', 1)]:
                cmd('mundosprobe ' + step)
                time.sleep(seconds)
        finally:
            if proc.poll() is None:
                cmd('stop'); proc.wait(timeout=90)
    content = log.read_text('utf8', errors='replace')
    print('\n'.join(l for l in content.splitlines() if any(t in l for t in ('MUNDOS ', 'MOUNT FAIL', 'Line ', 'Encountered', 'Error loading'))))
    print('Log privado:', log)
    if 'MUNDOS RESULT failures=0' not in content or any(t in content for t in ('MUNDOS FAIL', 'MOUNT FAIL', 'Encountered ', 'Error loading', "Can't understand")):
        raise AssertionError(str(log))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--java', type=Path, required=True)
    parser.add_argument('--base', type=Path, required=True)
    parser.add_argument('--checks-only', action='store_true', help='Solo casos de presencia, carga, cancelacion y party; omite recorridos.')
    args = parser.parse_args()
    run(args.java.resolve(), args.base.resolve(), args.checks_only)
