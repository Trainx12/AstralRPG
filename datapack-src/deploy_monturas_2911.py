"""29/11: monturas que se conducen. Parche de AstralMounts sobre el AstralDecor 1.24.10 INSTALADO.

BetterModel vacia el equipo del caballo base en los paquetes (hideOption.equipment); sin silla en el
cliente el caballo no se maneja y la silla vanilla aparecia un momento. Ver runtime/AstralMounts.java.
Solo cambian astral/AstralMounts*.class y la version de plugin.yml; nunca compila AstralDecor/Gomera.
"""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
# /plugins/AstralDecor.jar del server el 29/11 (1.24.10, mismo bytecode de AstralMounts que 71bdcb73)
BASE_SHA256 = 'c23e57980116e29e74d5437774aa2ae5d80a88af70e843379e9f55edcc9e7c84'


def build(java, server, base):
    if hashlib.sha256(base.read_bytes()).hexdigest() != BASE_SHA256:
        raise ValueError('La base no es el AstralDecor 1.24.10 instalado el 29/11; bajar el actual y revisar')
    classes = Path(tempfile.mkdtemp(prefix='mount-2911-', dir=ROOT/'.local'))
    deps = [*server.joinpath('libraries').rglob('*.jar'), server/'plugins/mythicmobs.jar', server/'plugins/bettermodel.jar']
    subprocess.run([str(java), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-encoding', 'UTF-8', '-nowarn',
                    '-classpath', os.pathsep.join(map(str, deps)), '-d', str(classes),
                    str(ROOT/'datapack-src/runtime/AstralMounts.java')], check=True)
    dest = ROOT/'build/monturas/AstralDecor.jar'
    dest.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(base) as old, zipfile.ZipFile(dest, 'w', zipfile.ZIP_DEFLATED) as out:
        for name in old.namelist():
            if name.startswith('astral/AstralMounts') and name.endswith('.class'):
                continue
            data = old.read(name)
            if name == 'plugin.yml':
                assert b'version: 1.24.10' in data
                data = data.replace(b'version: 1.24.10', b'version: 1.24.11')
            info = zipfile.ZipInfo(name, (2026, 11, 29, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED
            out.writestr(info, data)
        for p in sorted((classes/'astral').glob('AstralMounts*.class')):
            info = zipfile.ZipInfo('astral/'+p.name, (2026, 11, 29, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED
            out.writestr(info, p.read_bytes())
    with zipfile.ZipFile(base) as old, zipfile.ZipFile(dest) as new:
        changed = {n for n in set(old.namelist()) | set(new.namelist())
                   if n not in old.namelist() or n not in new.namelist() or old.read(n) != new.read(n)}
        assert all(n == 'plugin.yml' or n.startswith('astral/AstralMounts') for n in changed), changed
    print('JAR:', dest, 'SHA-1:', hashlib.sha1(dest.read_bytes()).hexdigest())


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--java', required=True, type=Path)
    p.add_argument('--server', required=True, type=Path)
    p.add_argument('--base', required=True, type=Path)
    a = p.parse_args()
    build(a.java, a.server, a.base)
