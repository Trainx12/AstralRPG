"""Mide cada tick los ancestrales con comandos de consola; solo Paper en .local."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import zipfile
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def plugins_de_prueba(server):
    disabled = []
    try:
        for jar in server.joinpath('plugins').glob('*.jar'):
            if jar.name.lower() not in ('bettermodel.jar', 'mythicmobs.jar', 'astraltamanos.jar',
                                        'ancestralscaleprobe.jar', 'excellentenchants.jar', 'nightcore.jar',
                                        'packetevents.jar'):
                dest = jar.with_suffix('.jar.ancestral-disabled')
                if dest.exists():
                    raise RuntimeError(f'Restaurar primero la prueba interrumpida: {dest}')
                jar.rename(dest)
                disabled.append((jar, dest))
        yield
    finally:
        for jar, dest in reversed(disabled):
            dest.rename(jar)


def run(java, server, label, jar):
    if not server.is_relative_to(ROOT / '.local'):
        raise ValueError('Solo servidor local')
    sys.path.insert(0, str(ROOT / 'datapack-src'))
    from terceros import privado
    work = ROOT / '.local/ancestral-probe'
    work.mkdir(exist_ok=True)
    deps = [*server.joinpath('libraries').rglob('*.jar'), *server.joinpath('versions').rglob('*.jar'),
            server/'plugins/mythicmobs.jar', server/'plugins/bettermodel.jar']
    subprocess.run([str(java), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-encoding', 'UTF-8',
                    '-classpath', os.pathsep.join(map(str, deps)), '-d', str(work),
                    str(ROOT/'datapack-src/test_runtime/AncestralScaleProbe.java')], check=True)
    with zipfile.ZipFile(server/'plugins/AncestralScaleProbe.jar', 'w') as z:
        z.write(work/'astraltest/AncestralScaleProbe.class', 'astraltest/AncestralScaleProbe.class')
        z.writestr('plugin.yml', "name: AncestralScaleProbe\nversion: 1\nmain: astraltest.AncestralScaleProbe\napi-version: '26.1.2'\ndepend: [BetterModel, MythicMobs, AstralTamanos]\ncommands:\n  ancestralprobe: {}\n")
    shutil.copy2(jar, server/'plugins/AstralTamanos.jar')
    # Modelo publico con superposicion privada, igual al circuito de produccion.
    for directory in (ROOT/'build/models', privado()/'build/models'):
        for source in directory.glob('*.bbmodel'):
            shutil.copy2(source, server/'plugins/BetterModel/models'/source.name)
    shutil.copy2(ROOT/'build/mythicmobs/mobs/astral.yml', server/'plugins/MythicMobs/mobs/astral.yml')
    # La copia del servidor conserva los NPC y las skills privadas vigentes.
    source = sorted((ROOT/'.local/ancestral-desarmado-01-12').glob('skills-server-*.yml'))[-1]
    shutil.copy2(source, server/'plugins/MythicMobs/skills/astral.yml')
    log = work/f'{label}.log'
    with plugins_de_prueba(server), log.open('w', encoding='utf8') as out:
        p = subprocess.Popen([str(java), '-Dterminal.jline=false', '-Dterminal.ansi=false', '-Xms512M', '-Xmx2G',
                              '-jar', 'paper.jar', '--nogui'], cwd=server, stdin=subprocess.PIPE,
                             stdout=out, stderr=subprocess.STDOUT, text=True)
        def cmd(c):
            p.stdin.write(c+'\n'); p.stdin.flush()
        try:
            for _ in range(180):
                if 'For help, type' in log.read_text(encoding='utf8', errors='replace'): break
                if p.poll() is not None: raise RuntimeError(f'Paper termino: {log}')
                time.sleep(1)
            else: raise TimeoutError('Paper no arranco')
            cmd('ancestralprobe start'); time.sleep(25)
            cmd('tamanos'); cmd('ancestralprobe result'); time.sleep(1)
        finally:
            if p.poll() is None:
                cmd('stop'); p.wait(timeout=60)
    content = log.read_text(encoding='utf8', errors='replace')
    print('\n'.join(l for l in content.splitlines() if 'ANCESTRAL RESULT' in l or
                    'ANCESTRAL REDRAW' in l or 'AstralTamanos:' in l))
    print('Log privado:', log)
    import re
    result = re.search(r'ANCESTRAL RESULT entities=(\d+) samples=(\d+) failures=(\d+)', content)
    if not result or int(result[1]) != 6 or int(result[2]) < 2000 or int(result[3]) != 0:
        raise AssertionError('La escala cambia o faltan entidades: '+str(log))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--java', type=Path, required=True)
    ap.add_argument('--server', type=Path, default=ROOT/'.local/testsrv')
    ap.add_argument('--label', default='actual')
    ap.add_argument('--jar', type=Path, default=ROOT/'build/tamanos/AstralTamanos.jar')
    a = ap.parse_args()
    run(a.java.resolve(), a.server.resolve(), a.label, a.jar.resolve())
