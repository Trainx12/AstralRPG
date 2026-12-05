"""Prueba local de recetas reales con Paper y jugadores NMS. No usa el panel."""
import argparse
from pathlib import Path
import os
import shutil
import subprocess
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def run(java, base):
    work = ROOT / '.local/forja-t6-05-12/paper-probe'
    server = work / 'paper'
    server.mkdir(parents=True, exist_ok=True)
    for name in ('libraries', 'versions', 'cache'):
        if not server.joinpath(name).exists():
            shutil.copytree(base / name, server / name)
    shutil.copy2(base / 'paper.jar', server / 'paper.jar')
    server.joinpath('eula.txt').write_text('eula=true\n')
    server.joinpath('server.properties').write_text('server-ip=127.0.0.1\nserver-port=25716\nonline-mode=false\nlevel-name=world\nlevel-type=minecraft:flat\ngenerator-settings={"layers":[{"block":"minecraft:bedrock","height":1}],"biome":"minecraft:plains"}\ngenerate-structures=false\nmanagement-server-enabled=false\nview-distance=2\nsimulation-distance=2\n')
    packs = server / 'world/datapacks'
    packs.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ROOT / 'build/AstralRPG-Items.zip') as z, zipfile.ZipFile(packs / 'forjatest.zip', 'w', zipfile.ZIP_DEFLATED) as out:
        for n in z.namelist():
            if n == 'pack.mcmeta' or n.startswith(('data/astral/loot_table/', 'data/astral/item_modifier/',
                    'data/astral/enchantment/', 'data/astral/predicate/', 'data/astral/tags/',
                    'data/astral/function/forge/', 'data/astral/function/altar/')):
                out.writestr(n, z.read(n))
    plugins = server / 'plugins'
    plugins.mkdir(exist_ok=True)
    for name in ('nightcore.jar', 'excellentenchants.jar', 'packetevents.jar'):
        shutil.copy2(base / 'plugins' / name, plugins / name)
    deps = [*server.joinpath('libraries').rglob('*.jar'), *server.joinpath('versions').rglob('*.jar')]
    subprocess.run([str(java), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-encoding', 'UTF-8',
                    '-classpath', os.pathsep.join(map(str, deps)), '-d', str(work),
                    str(ROOT / 'datapack-src/test_runtime/ForjaRenacerProbe.java')], check=True)
    with zipfile.ZipFile(plugins / 'ForjaRenacerProbe.jar', 'w') as z:
        z.write(work / 'ForjaRenacerProbe.class', 'ForjaRenacerProbe.class')
        z.write(ROOT / 'build/runtime/mesa.json', 'mesa.json')
        z.writestr('plugin.yml', "name: ForjaRenacerProbe\nversion: 1\nmain: ForjaRenacerProbe\napi-version: '26.1.2'\ncommands:\n  forjaprobe: {}\n")
    log = work / 'paper.log'
    with log.open('w', encoding='utf8') as out:
        proc = subprocess.Popen([str(java), '-Xms512M', '-Xmx1536M', '-jar', 'paper.jar', '--nogui'],
            cwd=server, stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT, text=True)
        def until(marker, seconds=180):
            for _ in range(seconds):
                text = log.read_text('utf8', errors='replace')
                if marker in text:
                    return text
                if proc.poll() is not None:
                    raise RuntimeError('Paper termino: ' + text[-2000:])
                time.sleep(1)
            raise TimeoutError(marker)
        try:
            until('Done (')
            proc.stdin.write('forjaprobe\n');proc.stdin.flush()
            text = until('FORJATEST DONE', 90)
            if 'FORJATEST FAIL' in text or 'failures=0' not in text:
                raise AssertionError('\n'.join(s for s in text.splitlines() if 'FORJATEST' in s))
            print('\n'.join(s for s in text.splitlines() if 'FORJATEST DONE' in s))
        finally:
            if proc.poll() is None:
                proc.stdin.write('stop\n');proc.stdin.flush()
                try:
                    proc.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    proc.kill();proc.wait()
    print(log)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--java', type=Path, required=True)
    p.add_argument('--base', type=Path, required=True)
    a = p.parse_args()
    run(a.java.resolve(), a.base.resolve())
