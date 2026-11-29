"""Entrega aislada 28/11: Wither y Warden con vida/dano por tier y cartel [T#] (build.py, mob/jefe_vanilla).

Arma un datapack chico (zz-AstralRPG-WitherWarden.zip) con solo las funciones nuevas, para no pisar el
datapack del server (que tiene cambios que el build local no). Usa mob/jefe_vida, mob/nombre y player/lvl
que ya estan en el server.
Uso: python deploy_wither_warden_28_11.py  -> build/wither-warden-28-11/
"""
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/wither-warden-28-11'
NOMBRE = 'zz-AstralRPG-WitherWarden.zip'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    source = ROOT / 'datapack-src/build.py'
    temporary = ROOT / '.local/wither-warden-generated'
    code = source.read_text(encoding='utf8').replace(
        'OUT = os.path.join(HERE, "..", "build", "AstralRPG-Items")', 'OUT = ' + repr(str(temporary)))
    ns = {'__file__': str(source), '__name__': 'wither_warden_build'}
    exec(compile(code, str(source), 'exec'), ns)
    files = ns['files']
    funcs = ['mob/jefe_vanilla', 'jvan/load', 'jvan/loop', 'jvan/publico', 'jvan/privado', 'jvan/apagar']
    with zipfile.ZipFile(OUT / NOMBRE, 'w', zipfile.ZIP_DEFLATED) as z:
        meta = json.loads(files['pack.mcmeta'])
        meta['pack']['description'] = 'AstralRPG: Wither y Warden por tier (28/11)'
        z.writestr('pack.mcmeta', json.dumps(meta, ensure_ascii=False))
        z.writestr('data/astral/tags/entity_type/jefe_vanilla.json', files['data/astral/tags/entity_type/jefe_vanilla.json'])
        z.writestr('data/minecraft/tags/function/load.json', json.dumps({'values': ['astral:jvan/load']}))
        for f in funcs:
            path = f'data/astral/function/{f}.mcfunction'
            z.writestr(path, files[path])
    print(OUT / NOMBRE)


if __name__ == '__main__':
    main()
