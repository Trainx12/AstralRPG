"""Parche aislado contra truncamiento de mochilas; usa el JAR instalado como entrada privada."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
MANAGER = 'com/shweit/expendablebackpacks/storage/BackpackManager.class'
EXPECTED = '97ac03d7736407b27a34d8d378601415c04e34694c001b549856182c77e8925f'


def compile_java(java, jars, sources, target):
    target.mkdir(parents=True, exist_ok=True)
    argfile = target / 'compile.args'
    args = ['-encoding', 'UTF-8', '-classpath', os.pathsep.join(map(str, jars)),
            '-d', str(target), *map(str, sources)]
    argfile.write_text('\n'.join('"' + a.replace('\\', '/') + '"' for a in args), encoding='utf8')
    subprocess.run([str(java), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '@' + str(argfile)], check=True)


def build(java, server, upstream):
    work = ROOT / '.local/mochilas-seguras-build'
    work.mkdir(parents=True, exist_ok=True)
    target = work / 'classes'
    jars = list((server / 'libraries').rglob('*.jar'))
    sources = [ROOT / 'datapack-src/runtime' / f for f in ('BackpackSafety.java', 'PatchBackpackSafety.java')]
    compile_java(java, jars, sources, target)
    dest = ROOT / '.local/mochilas-seguras-entrega/ExpendableBackpacks-1.2.0.jar'
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(upstream) as original:
        raw = original.read(MANAGER)
        if hashlib.sha256(raw).hexdigest() != EXPECTED:
            raise ValueError('BackpackManager no coincide con la version auditada; no se parchea a ciegas.')
        source = work / 'BackpackManager-original.class'
        patched = work / 'BackpackManager.class'
        source.write_bytes(raw)
        subprocess.run([str(java), '-cp', os.pathsep.join(map(str, [target, *jars])),
                        'astral.build.PatchBackpackSafety', str(source), str(patched)], check=True)
        with zipfile.ZipFile(dest, 'w', zipfile.ZIP_DEFLATED) as out:
            for entry in original.infolist():
                if entry.filename == MANAGER:
                    out.writestr(entry, patched.read_bytes())
                elif entry.filename == 'plugin.yml':
                    text = original.read(entry).decode('utf8')
                    if "version: '1.0.0'" not in text:
                        raise ValueError('Version upstream inesperada')
                    out.writestr(entry, text.replace("version: '1.0.0'", "version: '1.0.0-astral.1'"))
                else:
                    out.writestr(entry, original.read(entry))
            helper = target / 'astral/backpacks/BackpackSafety.class'
            out.writestr('astral/backpacks/BackpackSafety.class', helper.read_bytes())
    with zipfile.ZipFile(upstream) as old, zipfile.ZipFile(dest) as new:
        changed = {n for n in old.namelist() if old.read(n) != new.read(n)}
        assert changed == {MANAGER, 'plugin.yml'}, changed
        assert set(new.namelist()) - set(old.namelist()) == {'astral/backpacks/BackpackSafety.class'}
    print(dest)
    print('SHA-256:', hashlib.sha256(dest.read_bytes()).hexdigest())
    print('Verificado: solo cambia el gestor, la version y el guard propio; conserva los parches previos.')
    return dest


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--java', type=Path, required=True)
    ap.add_argument('--server', type=Path, default=ROOT / '.local/tier-soporte-paper/paper')
    ap.add_argument('--upstream', type=Path, required=True)
    a = ap.parse_args()
    build(a.java.resolve(), a.server.resolve(), a.upstream.resolve())
