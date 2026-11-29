"""FINAL privado 26/11: Renacer de Minas pasa a +15% por renacimiento (antes 10%).

Base: mochila-ender-26-11 (34bfaa0b = Bazar 0312be09 + mochila ender). Solo cambia los 10 numeros del bonus
de la ventana del Renacer (renacer_bonus_N.png) y sus providers en la fuente default.
"""
import hashlib
import json

from deploy_guia_esc import rewrite
from terceros import privado

BASE = privado() / 'build/entregas/mochila-ender-26-11/AstralRPG-Textures.zip'
OUT = privado() / 'build/entregas/renacer-15-26-11'
FONT = 'assets/minecraft/font/default.json'


def change(names, z):
    from ventana_renacer import bonus_providers
    files, prov = bonus_providers()
    assert all(n in names for n in files), 'el pack base no tiene la ventana del Renacer'
    nuevos = {p['file']: p for p in prov}
    font = json.loads(z.read(FONT))
    cambiados = 0
    for i, p in enumerate(font['providers']):
        if p.get('file') in nuevos:
            font['providers'][i] = nuevos[p['file']]
            cambiados += 1
    assert cambiados == len(prov), cambiados
    out = dict(files)
    out[FONT] = json.dumps(font, ensure_ascii=False).encode()
    return out


if __name__ == '__main__':
    sha = hashlib.sha1(BASE.read_bytes()).hexdigest()
    assert sha.startswith('34bfaa0b'), sha
    OUT.mkdir(parents=True, exist_ok=True)
    final = OUT / 'AstralRPG-Textures.zip'
    rewrite(BASE, final, change)
    sha = hashlib.sha1(final.read_bytes()).hexdigest()
    (OUT / 'pack.sha1').write_text(sha + '\n')
    print('FINAL', final, sha)
