# -*- coding: utf-8 -*-
"""AstralMinusculas (29/11/2026): los comandos andan aunque se escriban en mayuscula (/MENU = /menu).

Solo se pasa a minuscula el nombre del comando; los argumentos quedan como estan. Ver runtime/AstralMinusculas.java.

python minusculas.py --jdk <bin JDK 25> [--server .local/testsrv]  ->  build/minusculas/AstralMinusculas.jar
Subir a /plugins y reiniciar. OCULTO (solo ByTrainx) hasta `/minusculas publico si` (solo con OK del dueno).
`/minusculas` muestra el estado.
"""
import argparse
import os
import subprocess
import zipfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / 'build' / 'minusculas'
VERSION = '1.0.0'
STAMP = (2026, 11, 29, 0, 0, 0)
PROBADORES = ['ByTrainx']
PUBLICO = False   # se abre con /minusculas publico si tras la prueba del dueno

PLUGIN_YML = f"""name: AstralMinusculas
version: {VERSION}
main: astral.AstralMinusculas
api-version: '26.1.2'
commands:
  minusculas:
    description: Comandos en mayuscula (estado y apertura)
    permission: astral.minusculas.admin
permissions:
  astral.minusculas.admin:
    default: op
"""


def config():
    return {'publico': PUBLICO, 'probadores': PROBADORES}


def build(jdk, server):
    jdk, server = Path(jdk), Path(server)
    classes = ROOT / '.local' / 'minusculas-classes'
    classes.mkdir(parents=True, exist_ok=True)
    jars = list((server / 'libraries').rglob('*.jar'))
    javac = [str(jdk / ('java.exe' if os.name == 'nt' else 'java')), '-m', 'jdk.compiler/com.sun.tools.javac.Main']
    subprocess.run([*javac, '-encoding', 'UTF-8', '-source', '25', '-target', '25', '-nowarn', '-classpath',
                    os.pathsep.join(map(str, jars)), '-d', str(classes),
                    str(HERE / 'runtime' / 'AstralMinusculas.java')], check=True)
    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / 'AstralMinusculas.jar'
    with zipfile.ZipFile(dest, 'w', zipfile.ZIP_DEFLATED) as z:
        for p in sorted((classes / 'astral').glob('AstralMinusculas*.class')):
            z.writestr(zipfile.ZipInfo(p.relative_to(classes).as_posix(), STAMP), p.read_bytes())
        z.writestr(zipfile.ZipInfo('plugin.yml', STAMP), PLUGIN_YML)
        z.writestr(zipfile.ZipInfo('config.yml', STAMP), yaml.safe_dump(config(), allow_unicode=True, sort_keys=False))
    return dest


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--jdk', required=True)
    ap.add_argument('--server', default=str(ROOT / '.local' / 'testsrv'))
    a = ap.parse_args()
    print(build(a.jdk, a.server))
