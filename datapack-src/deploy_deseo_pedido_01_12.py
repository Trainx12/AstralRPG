"""FINAL privado 01/12: el deseo lite del Cronista pasa a un solo boton "Pedir" (pedido libre al Admin).

Base: cronista-plata-01-12 (4376bca2, el pack en vivo el 01/12). Solo cambia el dibujo de la ventana
deseo_lite (ventanas_1611: deseo_lite_0/1.png). Tamanos y providers de la fuente quedan iguales (se verifica).
"""
import hashlib
import io
import json

from PIL import Image

from deploy_guia_esc import rewrite
from terceros import privado

BASE = privado() / 'build/entregas/cronista-plata-01-12/AstralRPG-Textures.zip'
OUT = privado() / 'build/entregas/deseo-pedido-01-12'
PARTS = [f'assets/astral/textures/font/ventanas1611/deseo_lite_{n}.png' for n in (0, 1)]


def change(names, z):
    from ventanas_1611 import assets
    files, providers = assets()
    out = {}
    for path in PARTS:
        assert path in names, path
        viejo = Image.open(io.BytesIO(z.read(path)))
        nuevo = Image.open(io.BytesIO(files[path]))
        assert viejo.size == nuevo.size, (path, viejo.size, nuevo.size)
        out[path] = files[path]
    # Los providers del pack en vivo tienen que coincidir con los generados (mismo alto/ascent/avance).
    for n in names:
        if n.endswith('.json') and '/font/' in n and b'ventanas1611/deseo_lite' in z.read(n):
            vivos = [p for p in json.loads(z.read(n))['providers'] if 'deseo_lite' in p.get('file', '')]
            mios = [p for p in providers if 'deseo_lite' in p.get('file', '')]
            assert vivos == mios, (vivos, mios)
    return out


if __name__ == '__main__':
    sha = hashlib.sha1(BASE.read_bytes()).hexdigest()
    assert sha.startswith('4376bca2'), sha
    OUT.mkdir(parents=True, exist_ok=True)
    final = OUT / 'AstralRPG-Textures.zip'
    rewrite(BASE, final, change)
    sha = hashlib.sha1(final.read_bytes()).hexdigest()
    (OUT / 'pack.sha1').write_text(sha + '\n')
    print('FINAL', final, sha)
