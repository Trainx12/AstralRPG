"""Entrega aislada 01/12: jefes de Incendium y Stellarity con tier (build.py jext/*, jefes_externos.py).

Arma un datapack chico (zz-AstralRPG-JefesExternos.zip) con solo las funciones nuevas, para no pisar el
datapack del server. Usa player/lvl, que ya esta en el server. El Skript va aparte.
Uso: python deploy_jefes_externos_01_12.py  -> build/jefes-externos-01-12/
"""
import json
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/jefes-externos-01-12'
NOMBRE = 'zz-AstralRPG-JefesExternos.zip'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    funcs = ['jext/jefe', 'jext/load', 'jext/loop', 'jext/cerca', 'jext/lejos', 'jext/candidato', 'jext/publico', 'jext/privado', 'jext/apagar']
    with zipfile.ZipFile(ROOT / 'build/AstralRPG-Items.zip') as src, \
            zipfile.ZipFile(OUT / NOMBRE, 'w', zipfile.ZIP_DEFLATED) as z:
        meta = json.loads(src.read('pack.mcmeta'))
        meta['pack']['description'] = 'AstralRPG: jefes de Incendium y Stellarity por tier (01/12)'
        z.writestr('pack.mcmeta', json.dumps(meta, ensure_ascii=False))
        z.writestr('data/minecraft/tags/function/load.json', json.dumps({'values': ['astral:jext/load']}))
        z.writestr('data/astral/tags/entity_type/jext.json', src.read('data/astral/tags/entity_type/jext.json'))
        for f in funcs:
            path = f'data/astral/function/{f}.mcfunction'
            z.writestr(path, src.read(path))
    shutil.copy2(ROOT / 'build/gameplay/astral_jefes_externos.sk', OUT / 'astral_jefes_externos.sk')
    print(OUT / NOMBRE)


if __name__ == '__main__':
    main()
