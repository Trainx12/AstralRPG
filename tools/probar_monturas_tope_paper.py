"""Ensayo aislado en Paper; nunca conecta ni modifica el servidor remoto."""
import argparse
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def run(java, base):
    sys.path.insert(0, str(ROOT / 'datapack-src'))
    # Solo monturas: no se necesitan scripts de mazmorras
    work = ROOT / '.local' / ('mount-replace-' + str(time.time_ns()))
    srv = work / 'server'
    srv.mkdir(parents=True)
    for folder in ('libraries', 'versions', 'cache'):
        shutil.copytree(base / folder, srv / folder)
    shutil.copy2(base / 'paper.jar', srv / 'paper.jar')
    (srv / 'eula.txt').write_text('eula=true\n')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    (srv / 'server.properties').write_text(f'server-ip=127.0.0.1\nserver-port={port}\nonline-mode=false\nlevel-name=world\nlevel-type=minecraft:flat\ngenerate-structures=false\nmanagement-server-enabled=false\nspawn-protection=0\n')
    plugins = srv / 'plugins'
    plugins.mkdir()
    for name in ('mythicmobs', 'bettermodel', 'packetevents'):
        shutil.copy2(base / 'plugins' / (name + '.jar'), plugins / (name + '.jar'))
    shutil.copy2(ROOT / 'build/runtime/AstralDecor.jar', plugins / 'AstralDecor.jar')
    for folder in ('mobs', 'skills'):
        shutil.copytree(ROOT / 'build/mythicmobs' / folder, plugins / 'MythicMobs' / folder)
    random = plugins / 'MythicMobs/randomspawns'
    random.mkdir(parents=True)
    species = ('grillo', 'chocobo', 'escarabajo', 'lagarto', 'ave', 'pterodactilo')
    biomes = ('plains', 'desert', 'savanna', 'swamp', 'forest', 'jungle')
    (random / 'probe.yml').write_text(''.join(
        f'probe_{name}:\n  Action: REPLACE\n  Type: astral_{name}\n  Worlds: world\n'
        f'  Chance: 1\n  Priority: 100\n  Reason: NATURAL\n  Biomes:\n  - minecraft:{biome}\n'
        '  Conditions:\n  - outside true\n' for name, biome in zip(species, biomes)))
    # Modelos propios suficientes para las entidades; no se necesita el pack privado para esta prueba logica.
    shutil.copytree(ROOT / 'build/models', plugins / 'BetterModel/models')
    shutil.copy2(ROOT / 'datapack-src/mobs/bettermodel_config.yml', plugins / 'BetterModel/config.yml')
    if (base / 'plugins/BetterModel/.cache').exists():
        shutil.copytree(base / 'plugins/BetterModel/.cache', plugins / 'BetterModel/.cache')
    packs = srv / 'world/datapacks'
    packs.mkdir(parents=True)
    # Usar HEAD: el Items del workspace incluye trabajo previo ajeno a esta tarea.
    (packs / 'AstralRPG-Items.zip').write_bytes(subprocess.check_output(
        ['git', 'show', 'HEAD:build/AstralRPG-Items.zip'], cwd=ROOT))
    shutil.copy2(ROOT / 'build/lag-parte2/zzzzz-AstralRPG-Copias.zip', packs / 'zzzzz-AstralRPG-Copias.zip')
    deps = [*srv.joinpath('libraries').rglob('*.jar'), *srv.joinpath('versions').rglob('*.jar'), *plugins.glob('*.jar')]
    subprocess.run([str(java), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-encoding', 'UTF-8',
                    '-classpath', os.pathsep.join(map(str, deps)), '-d', str(work),
                    str(ROOT / 'datapack-src/test_runtime/MountProbe.java'),
                    str(ROOT / 'datapack-src/test_runtime/MountReplaceProbe.java')], check=True)
    with zipfile.ZipFile(plugins / 'MountReplaceProbe.jar', 'w') as z:
        for p in (work / 'astraltest').glob('*.class'):
            z.write(p, 'astraltest/' + p.name)
        z.writestr('plugin.yml', "name: MountReplaceProbe\nversion: 1\nmain: astraltest.MountReplaceProbe\napi-version: '26.1.2'\ndepend: [AstralDecor,MythicMobs,BetterModel]\ncommands:\n  lagprobe: {}\n  spawn: {}\n")
    log = work / 'paper.log'
    with log.open('w', encoding='utf8') as output:
        proc = subprocess.Popen([str(java), '-Xmx2G', '-jar', 'paper.jar', '--nogui'], cwd=srv,
                                stdin=subprocess.PIPE, stdout=output, stderr=subprocess.STDOUT, text=True)
        def cmd(c):
            proc.stdin.write(c + '\n'); proc.stdin.flush()
        try:
            for _ in range(240):
                if 'For help, type' in log.read_text('utf8', errors='replace'):
                    break
                if proc.poll() is not None:
                    raise RuntimeError('Paper termino: ' + str(log))
                time.sleep(1)
            else:
                raise TimeoutError(str(log))
            cmd('lagprobe replace')
            for _ in range(80):
                if 'MOUNT REPLACE DONE' in log.read_text('utf8', errors='replace'):
                    break
                time.sleep(1)
            cmd('lagprobe result')
            time.sleep(1)
        finally:
            if proc.poll() is None:
                cmd('stop'); proc.wait(timeout=90)
    content = log.read_text('utf8', errors='replace')
    print('\n'.join(l for l in content.splitlines() if any(t in l for t in ('MOUNT PASS', 'MOUNT FAIL', 'REPLACE actual', 'Line ', 'Encountered', 'Error loading'))))
    print('Log privado:', log)
    if 'MOUNT REPLACE DONE' not in content or 'MOUNT RESULT failures=0' not in content or any(t in content for t in ('MOUNT FAIL', 'LAG FAIL', 'Encountered ', 'Error loading', 'Can\'t understand')):
        raise AssertionError(str(log))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--java', type=Path, required=True)
    p.add_argument('--base', type=Path, required=True)
    args = p.parse_args()
    run(args.java.resolve(), args.base.resolve())
