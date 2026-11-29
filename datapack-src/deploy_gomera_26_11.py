"""Entrega 26/11: la Gomera dispara (plugin AstralGomera, gomera.py) y al cargarla apunta al frente.

Pack FINAL privado: base renacer-15-26-11 (074e2aab, el que esta en R2). Solo cambian los modelos
gomera_media y gomera_maxima (pose de 1ra y 3ra persona al estirar, gomera3d.py).
Plugin: build/gomera/AstralGomera.jar -> /plugins (entra al reiniciar). OCULTO: solo ByTrainx hasta `/gomera publico si`.
"""
import hashlib
import json

from deploy_guia_esc import rewrite
from terceros import privado

BASE = privado() / 'build/entregas/renacer-15-26-11/AstralRPG-Textures.zip'
OUT = privado() / 'build/entregas/gomera-26-11'
CAMBIAN = ('assets/astral/models/item/gomera_media.json', 'assets/astral/models/item/gomera_maxima.json')


def change(names, z):
    import gomera3d
    nuevos = gomera3d.assets()
    out = {}
    for n in CAMBIAN:
        assert n in names, n
        viejo, nuevo = json.loads(z.read(n)), json.loads(nuevos[n])
        assert {k: v for k, v in viejo.items() if k != 'display'} == {k: v for k, v in nuevo.items() if k != 'display'}, n
        out[n] = nuevos[n]
    return out


if __name__ == '__main__':
    sha = hashlib.sha1(BASE.read_bytes()).hexdigest()
    assert sha.startswith('074e2aab'), sha
    OUT.mkdir(parents=True, exist_ok=True)
    final = OUT / 'AstralRPG-Textures.zip'
    rewrite(BASE, final, change)
    sha = hashlib.sha1(final.read_bytes()).hexdigest()
    (OUT / 'pack.sha1').write_text(sha + '\n')
    print('FINAL', final, sha)
