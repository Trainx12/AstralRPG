"""Prueba aislada del JAR real parcheado y del script de reparacion; no toca el servidor remoto."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'datapack-src'))
from mochilas_seguras import compile_java
from reparar_mochila_duplicada import commands, script


def run(java, source, skript):
    work = Path(tempfile.mkdtemp(prefix='mochilas-seguras-test-', dir=ROOT / '.local'))
    server = work / 'paper'
    for name in ('libraries', 'versions', 'cache'):
        shutil.copytree(source / name, server / name)
    shutil.copy2(source / 'paper.jar', server / 'paper.jar')
    (server / 'eula.txt').write_text('eula=true\n')
    (server / 'server.properties').write_text('online-mode=false\nserver-port=25653\nmanagement-server-enabled=false\nlevel-type=minecraft:flat\ngenerator-settings={"layers":[{"block":"minecraft:bedrock","height":1},{"block":"minecraft:dirt","height":2},{"block":"minecraft:grass_block","height":1}],"biome":"minecraft:plains"}\nspawn-protection=0\nview-distance=2\nsimulation-distance=2\n')
    plugins = server / 'plugins'
    plugins.mkdir()
    patched = ROOT / '.local/mochilas-seguras-entrega/ExpendableBackpacks-1.2.0.jar'
    shutil.copy2(patched, plugins / patched.name)
    shutil.copy2(skript, plugins / 'Skript.jar')
    params = ('TandaProbe', '0c5670b1-3dba-4007-8c21-560d1c19caad', '64e97d80-9cd6-4ea8-8904-110d3efc954a')
    scripts = plugins / 'Skript/scripts'
    scripts.mkdir(parents=True)
    (scripts / 'astral_mochila_reparar.sk').write_text(script(*params), encoding='utf8')
    probe = plugins / 'MochilasSegurasProbe'
    probe.mkdir()
    (probe / 'repair-commands.txt').write_text('\n'.join(commands(*params)), encoding='utf8')
    jars = list((server / 'libraries').rglob('*.jar')) + list((server / 'versions').rglob('*.jar')) + [patched]
    classes = work / 'classes'
    compile_java(java, jars, [ROOT / 'datapack-src/test_runtime/MochilasSegurasProbe.java'], classes)
    with zipfile.ZipFile(plugins / 'MochilasSegurasProbe.jar', 'w') as jar:
        for f in (classes / 'astraltest').glob('MochilasSegurasProbe*.class'):
            jar.write(f, 'astraltest/' + f.name)
        jar.writestr('plugin.yml', "name: MochilasSegurasProbe\nversion: 1\nmain: astraltest.MochilasSegurasProbe\napi-version: '26.1.2'\ndepend: [ExpendableBackpacks, Skript]\ncommands:\n  mochilassegurasprobe: {}\n")
    logfile = work / 'paper.log'
    with logfile.open('w', encoding='utf8') as output:
        process = subprocess.Popen([str(java), '-Xms512M', '-Xmx2G', '-jar', 'paper.jar', '--nogui'],
                                   cwd=server, stdin=subprocess.PIPE, stdout=output, stderr=subprocess.STDOUT, text=True)
        def command(s):
            process.stdin.write(s + '\n'); process.stdin.flush()
        try:
            for _ in range(150):
                text = logfile.read_text(encoding='utf8', errors='replace')
                if 'For help, type' in text: break
                if process.poll() is not None: raise RuntimeError(str(logfile))
                time.sleep(1)
            else: raise TimeoutError(str(logfile))
            time.sleep(5)
            command('mochilassegurasprobe')
            for _ in range(35):
                text = logfile.read_text(encoding='utf8', errors='replace')
                if 'MOCHILAS RESULT' in text: break
                time.sleep(1)
            else: raise TimeoutError(str(logfile))
        finally:
            if process.poll() is None:
                command('stop')
                try: process.wait(timeout=25)
                except subprocess.TimeoutExpired:
                    process.terminate(); process.wait(timeout=10)
    text = logfile.read_text(encoding='utf8', errors='replace')
    print('\n'.join(line for line in text.splitlines() if 'MOCHILAS' in line or 'Error' in line or 'ERROR' in line or '[Skript]' in line))
    print('Registro:', logfile)
    assert 'MOCHILAS RESULT checks=16 failures=0' in text, str(logfile)
    assert 'MOCHILAS FAIL' not in text
    assert 'Encountered' not in text, str(logfile)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--java', type=Path, required=True)
    ap.add_argument('--source', type=Path, default=ROOT / '.local/tier-soporte-paper/paper')
    ap.add_argument('--skript', type=Path, required=True)
    a = ap.parse_args()
    run(a.java.resolve(), a.source.resolve(), a.skript.resolve())
