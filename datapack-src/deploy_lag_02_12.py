"""Entrega aislada: solo funciones propias del arreglo de lag, sin el Items acumulado."""
import json
import hashlib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/lag-02-12/zzzz-AstralRPG-Lag.zip'


def generate():
    names = ['data/astral/function/loop/t20.mcfunction',
             'data/astral/function/mob/vida_tick.mcfunction',
             'data/astral/tags/entity_type/jext.json']
    names += ['data/astral/function/jext/' + name + '.mcfunction' for name in
              ('jefe', 'load', 'loop', 'cerca', 'lejos', 'candidato', 'publico', 'privado', 'apagar')]
    with zipfile.ZipFile(ROOT / 'build/AstralRPG-Items.zip') as src:
        content = {name: src.read(name) for name in names}
        content.update({name: src.read(name) for name in src.namelist()
                        if name.startswith('data/astral/function/lag/own/')})
        content['astral-lag-groups.txt'] = src.read('astral-lag-groups.txt')
        meta = json.loads(src.read('pack.mcmeta'))
    meta['pack']['description'] = 'Astral: busquedas de jefes y nombres de vida (02/12)'
    content['pack.mcmeta'] = json.dumps(meta).encode()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, body in content.items():
            z.writestr(zipfile.ZipInfo(name, (2026, 12, 2, 0, 0, 0)), body)
    paths = [OUT, ROOT / 'build/stellarity/AstralStellarity-Compat.zip',
             ROOT / '.local/incendium/AstralIncendium-Compat.zip']
    manifest = {'estado': 'preparado, sin instalar', 'archivos': [
        {'local': p.relative_to(ROOT).as_posix(), 'remoto': '/world/datapacks/' + p.name,
         'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in paths]}
    (OUT.parent / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf8')
    print(OUT)
    return OUT


if __name__ == '__main__':
    generate()
