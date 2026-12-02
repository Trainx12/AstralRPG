"""Genera AstralDefensaXP y complemento aislado (cargar DESPUES de Stellarity-Compat).

Primero python build.py; luego python defensa_xp.py --jdk <bin JDK25>.
No distribuye el ZIP principal que puede contener trabajo de otras tareas.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import zipfile

from escala import (DEFENSA_NIVEL_HASTA_14, DEFENSA_NIVEL_DESDE_15,
                    DEFENSA_XP_ESCALA, DEFENSA_XP_TOPE)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/defensa-xp'
STAMP = (2026, 12, 2, 0, 0, 0)
PLUGIN = """name: AstralDefensaXP
version: 1.0.0
main: astral.AstralDefensaXP
api-version: '26.1.2'
depend: [AuraSkills]
softdepend: [Skript, MythicMobs]
commands:
  defensaxp:
    permission: astral.defensaxp.admin
permissions:
  astral.defensaxp.admin:
    default: op
"""


def config():
    return {'publico': False,
            'nivel': {'hasta-14': DEFENSA_NIVEL_HASTA_14, 'desde-15': DEFENSA_NIVEL_DESDE_15},
            'xp': {'escala': DEFENSA_XP_ESCALA, 'tope': DEFENSA_XP_TOPE}}


def generate():
    OUT.mkdir(parents=True, exist_ok=True)
    entry = 'data/astral/function/player/def.mcfunction'
    with zipfile.ZipFile(ROOT / 'build/AstralRPG-Items.zip') as z:
        body = z.read(entry)
    assert body.count(b'astral.dfn matches 1..') == 1, 'Regenerar build.py primero'
    assert b'.astral.stellarity' in body, 'Falta compatibilidad de Stellarity'
    dest = OUT / 'zzz-AstralRPG-DefensaNivel.zip'
    with zipfile.ZipFile(dest, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr(zipfile.ZipInfo('pack.mcmeta', STAMP), json.dumps({'pack': {
            'min_format': [101, 1], 'max_format': [101, 1],
            'description': 'Defensa por nivel: complemento propio, posterior a Stellarity-Compat'}}))
        z.writestr(zipfile.ZipInfo(entry, STAMP), body)
    (OUT / 'descripcion-preparada.txt').write_text(
        'Los golpes fuertes dan mas XP de Defensa.\n'
        'Cada nivel de Defensa suma Defensa (+1, y +2 desde el 15).\n', encoding='utf8')
    return dest


def build(jdk, server):
    generate()
    classes = ROOT / '.local/defensa-xp-classes'
    classes.mkdir(parents=True, exist_ok=True)
    deps = [*server.joinpath('libraries').rglob('*.jar'),
            *server.joinpath('versions').rglob('*.jar'), server / 'plugins/auraskills.jar']
    subprocess.run([str(jdk / ('java.exe' if os.name == 'nt' else 'java')),
        '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-encoding', 'UTF-8', '-nowarn',
        '-source', '25', '-target', '25', '-classpath', os.pathsep.join(map(str, deps)),
        '-d', str(classes), str(ROOT / 'datapack-src/runtime/AstralDefensaXP.java')], check=True)
    dest = OUT / 'AstralDefensaXP.jar'
    with zipfile.ZipFile(dest, 'w', zipfile.ZIP_DEFLATED) as z:
        for p in sorted((classes / 'astral').glob('AstralDefensaXP*.class')):
            z.writestr(zipfile.ZipInfo(p.relative_to(classes).as_posix(), STAMP), p.read_bytes())
        z.writestr(zipfile.ZipInfo('plugin.yml', STAMP), PLUGIN)
        z.writestr(zipfile.ZipInfo('config.yml', STAMP), json.dumps(config()))
    manifest = [{'local': p.relative_to(ROOT).as_posix(), 'destino': target,
                 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}
                for p, target in [(dest, 'plugins/AstralDefensaXP.jar'),
                    (OUT / 'zzz-AstralRPG-DefensaNivel.zip', 'world/datapacks/zzz-AstralRPG-DefensaNivel.zip')]]
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf8')
    return dest


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--jdk', type=Path, required=True)
    ap.add_argument('--server', type=Path, default=ROOT / '.local/testsrv')
    a = ap.parse_args()
    print(build(a.jdk.resolve(), a.server.resolve()))
