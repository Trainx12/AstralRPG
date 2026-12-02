"""Genera un overlay privado sobre el Incendium exacto instalado; no redistribuye el original."""
import json
import hashlib
import zipfile
from pathlib import Path
from lag_compat import incendium_patches
from lag_worlds import localize
from lag_cadence import incendium as apply_cadence

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT / '.local/incendium/Incendium-5.4.12.zip'
OUT = ROOT / '.local/incendium/AstralIncendium-Compat.zip'


def generate():
    assert hashlib.sha256(ORIGINAL.read_bytes()).hexdigest() == 'd96a5e4a7f3cbe991e2a305aa5c34e5381b64af4e8b25801ff4bdb84bb49886a', 'Incendium original cambio'
    # Toda validacion ocurre antes de abrir la salida.
    with zipfile.ZipFile(ORIGINAL) as source:
        patches = incendium_patches(source)
        meta = json.loads(source.read('pack.mcmeta'))
    apply_cadence(patches)
    localize(patches, [p for p in patches if '/cadence/' in p or p == 'data/incendium/function/clocks/main.mcfunction'], 'inc')
    meta['pack']['description'] = 'Astral: rendimiento compatible de Incendium'
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as target:
        for name, body in {'pack.mcmeta': json.dumps(meta), **patches}.items():
            target.writestr(zipfile.ZipInfo(name, (2026, 12, 2, 0, 0, 0)), body)
    print(OUT)
    return OUT


if __name__ == '__main__':
    generate()
