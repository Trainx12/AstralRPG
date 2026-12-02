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
    from mazmorras_copias import script
    work = ROOT / '.local' / ('lag-parte2-' + str(time.time_ns()))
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
    for name in ('mythicmobs', 'bettermodel', 'packetevents', 'skript'):
        shutil.copy2(base / 'plugins' / (name + '.jar'), plugins / (name + '.jar'))
    shutil.copy2(ROOT / 'build/runtime/AstralDecor.jar', plugins / 'AstralDecor.jar')
    for folder in ('mobs', 'skills'):
        shutil.copytree(ROOT / 'build/mythicmobs' / folder, plugins / 'MythicMobs' / folder)
    # Modelos propios suficientes para las entidades; no se necesita el pack privado para esta prueba logica.
    shutil.copytree(ROOT / 'build/models', plugins / 'BetterModel/models')
    shutil.copy2(ROOT / 'datapack-src/mobs/bettermodel_config.yml', plugins / 'BetterModel/config.yml')
    if (base / 'plugins/BetterModel/.cache').exists():
        shutil.copytree(base / 'plugins/BetterModel/.cache', plugins / 'BetterModel/.cache')
    scripts = plugins / 'Skript/scripts'
    scripts.mkdir(parents=True)
    (scripts / 'astral_mazmorras_copias.sk').write_text(script(minutos=1), encoding='utf8')
    packs = srv / 'world/datapacks'
    packs.mkdir(parents=True)
    shutil.copy2(ROOT / 'build/AstralRPG-Items.zip', packs / 'AstralRPG-Items.zip')
    shutil.copy2(ROOT / 'build/lag-parte2/zzzzz-AstralRPG-Copias.zip', packs / 'zzzzz-AstralRPG-Copias.zip')
    deps = [*srv.joinpath('libraries').rglob('*.jar'), *srv.joinpath('versions').rglob('*.jar'), *plugins.glob('*.jar')]
    subprocess.run([str(java), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-encoding', 'UTF-8',
                    '-classpath', os.pathsep.join(map(str, deps)), '-d', str(work),
                    str(ROOT / 'datapack-src/test_runtime/MountProbe.java'),
                    str(ROOT / 'datapack-src/test_runtime/LagCopiesProbe.java')], check=True)
    with zipfile.ZipFile(plugins / 'LagCopiesProbe.jar', 'w') as z:
        for p in (work / 'astraltest').glob('*.class'):
            z.write(p, 'astraltest/' + p.name)
        z.writestr('plugin.yml', "name: LagCopiesProbe\nversion: 1\nmain: astraltest.LagCopiesProbe\napi-version: '26.1.2'\ndepend: [AstralDecor,MythicMobs,BetterModel]\ncommands:\n  lagprobe: {}\n  spawn: {}\n")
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
            # Controladores reales, sin mapas de terceros; el vuelo creativo evita caidas.
            for i in range(1, 7):
                suffix = '' if i == 1 else '_' + str(i)
                cmd(f'execute in minecraft:santuario_azeroth{suffix} run forceload add 224 224 288 288')
            time.sleep(3)
            for i in range(1, 7):
                suffix = '' if i == 1 else '_' + str(i)
                cmd(f'mm mobs spawn astral_santuario_control_sala1 1 world_minecraft_santuario_azeroth{suffix},256.5,64,256.5')
            # Cambiar el script una vez asegura que las copias instaladas se procesen vacias.
            cmd('skript reload astral_mazmorras_copias')
            time.sleep(25)
            for step, seconds in [('mounts', 3), ('empty', 5), ('active', 25), ('released', 5), ('again', 90), ('finished', 1), ('result', 1)]:
                cmd('lagprobe ' + step)
                time.sleep(seconds)
        finally:
            if proc.poll() is None:
                cmd('stop'); proc.wait(timeout=90)
    content = log.read_text('utf8', errors='replace')
    print('\n'.join(l for l in content.splitlines() if any(t in l for t in ('MOUNT PASS', 'MOUNT FAIL', 'LAG ', 'Line ', 'Encountered', 'Error loading'))))
    print('Log privado:', log)
    if 'LAG RESULT failures=0' not in content or any(t in content for t in ('MOUNT FAIL', 'LAG FAIL', 'Encountered ', 'Error loading', 'Can\'t understand')):
        raise AssertionError(str(log))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--java', type=Path, required=True)
    p.add_argument('--base', type=Path, required=True)
    args = p.parse_args()
    run(args.java.resolve(), args.base.resolve())
