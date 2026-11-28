"""Entrega local de vida y XP ancestral; no publica ni instala en remoto."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import zipfile
import yaml
from escala import XP_ANCESTRAL_T2

ROOT = Path(__file__).resolve().parents[1]


def build(java, server, installed_base=None):
    target = ROOT / '.local/ancestrales-28-11/classes'
    target.mkdir(parents=True, exist_ok=True)
    deps = sorted((server / 'libraries').rglob('*.jar')) + [
        server / 'plugins/auraskills.jar', server / 'plugins/mythicmobs.jar',
        ROOT / '.local/tanda5a/GriefPrevention.jar']
    args = ['-encoding', 'UTF-8', '-classpath', os.pathsep.join(map(str, deps)),
            '-d', str(target), str(ROOT / 'datapack-src/runtime/AstralProgression.java')]
    argfile = target.parent / 'compile.args'
    argfile.write_text('\n'.join('"' + x.replace('\\', '/') + '"' for x in args))
    subprocess.run([str(java), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '@' + str(argfile)], check=True)
    out = ROOT / 'build/ancestrales-28-11'
    out.mkdir(parents=True, exist_ok=True)
    base = installed_base or ROOT / 'build/runtime/AstralProgression.jar'
    with zipfile.ZipFile(base) as z:
        entries = {n: z.read(n) for n in z.namelist() if not n.endswith('.class')}
    config = yaml.safe_load(entries['config.yml'])
    config['ancestral-xp-t2'] = XP_ANCESTRAL_T2
    entries['config.yml'] = yaml.safe_dump(config, sort_keys=False).encode()
    entries['plugin.yml'] = re.sub(rb'(?m)^version: .*$', b'version: 1.6.7', entries['plugin.yml'])
    for p in (target / 'astral').glob('AstralProgression*.class'):
        entries[p.relative_to(target).as_posix()] = p.read_bytes()
    with zipfile.ZipFile(out / 'AstralProgression.jar', 'w', zipfile.ZIP_DEFLATED) as z:
        for name, data in sorted(entries.items()):
            z.writestr(zipfile.ZipInfo(name, (2026, 11, 28, 0, 0, 0)), data)
    print(out / 'AstralProgression.jar')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--java', required=True, type=Path)
    p.add_argument('--server', required=True, type=Path)
    p.add_argument('--installed-base', type=Path, help='JAR vigente: conserva todos sus recursos y configuracion')
    a = p.parse_args()
    build(a.java.resolve(), a.server.resolve(), a.installed_base.resolve() if a.installed_base else None)
