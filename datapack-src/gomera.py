# -*- coding: utf-8 -*-
"""AstralGomera (26/11/2026): dispara la Gomera del Refugio (item del Modo Historia, historia_items.py).
Antes vivia dentro de AstralDecor 1.25, que nunca se subio: en el server la Gomera se estiraba pero no tiraba nada.
Sonidos: goma al estirar, clic al quedar tensada, chasquido al soltar, golpe de piedra al pegar.
python gomera.py --jdk <bin JDK 25> [--server .local/testsrv]  ->  build/gomera/AstralGomera.jar
Subir a /plugins y reiniciar. ABIERTA A TODOS desde 26/11 (pedido del dueno); `/gomera publico no` la vuelve a cerrar.
El modelo 3D (y la pose al cargar) sale de gomera3d.py en el pack.
"""
import argparse
import json
import os
import subprocess
import zipfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / 'build' / 'gomera'
VERSION = '1.0.0'
STAMP = (2026, 11, 26, 0, 0, 0)
PROBADORES = ['ByTrainx']
PUBLICO = True   # 26/11: el dueno pidio abrirla a todos

PLUGIN_YML = f"""name: AstralGomera
version: {VERSION}
main: astral.gomera.AstralGomera
api-version: '26.1.2'
softdepend: [MythicMobs]
commands:
  gomera:
    description: Estado de la Gomera del Refugio
    permission: astral.gomera.admin
permissions:
  astral.gomera.admin:
    default: op
"""


def build(jdk, server):
    from historia_items import runtime_data
    from minijuegos import arena_worlds
    jdk, server = Path(jdk), Path(server)
    classes = ROOT / '.local' / 'gomera-classes'
    classes.mkdir(parents=True, exist_ok=True)
    jars = list((server / 'libraries').rglob('*.jar')) + [server / 'plugins' / 'mythicmobs.jar']
    javac = [str(jdk / ('java.exe' if os.name == 'nt' else 'java')), '-m', 'jdk.compiler/com.sun.tools.javac.Main']
    subprocess.run([*javac, '-encoding', 'UTF-8', '-source', '25', '-target', '25', '-nowarn', '-classpath',
                    os.pathsep.join(map(str, jars)), '-d', str(classes), str(HERE / 'runtime' / 'AstralGomera.java')], check=True)
    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / 'AstralGomera.jar'
    with zipfile.ZipFile(dest, 'w', zipfile.ZIP_DEFLATED) as z:
        for p in sorted((classes / 'astral' / 'gomera').glob('AstralGomera*.class')):
            z.writestr(zipfile.ZipInfo(p.relative_to(classes).as_posix(), STAMP), p.read_bytes())
        z.writestr(zipfile.ZipInfo('plugin.yml', STAMP), PLUGIN_YML)
        z.writestr(zipfile.ZipInfo('config.yml', STAMP), yaml.safe_dump({'publico': PUBLICO, 'probadores': PROBADORES}, sort_keys=False))
        z.writestr(zipfile.ZipInfo('gomera.json', STAMP), json.dumps(runtime_data()))
        z.writestr(zipfile.ZipInfo('spell-arenas.txt', STAMP), '\n'.join(arena_worlds()))
    return dest


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--jdk', required=True)
    ap.add_argument('--server', default=str(ROOT / '.local' / 'testsrv'))
    a = ap.parse_args()
    print(build(a.jdk, a.server))
