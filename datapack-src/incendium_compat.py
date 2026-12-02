"""Genera un overlay privado sobre el Incendium exacto instalado; no redistribuye el original."""
import json
import zipfile
from pathlib import Path
from lag_compat import incendium_patches

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT / '.local/incendium/Incendium-5.4.12.zip'
OUT = ROOT / '.local/incendium/AstralIncendium-Compat.zip'


def generate():
    # Toda validacion ocurre antes de abrir la salida.
    with zipfile.ZipFile(ORIGINAL) as source:
        patches = incendium_patches(source)
        meta = json.loads(source.read('pack.mcmeta'))
    meta['pack']['description'] = 'Astral: rendimiento compatible de Incendium'
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as target:
        for name, body in {'pack.mcmeta': json.dumps(meta), **patches}.items():
            target.writestr(zipfile.ZipInfo(name, (2026, 12, 2, 0, 0, 0)), body)
    print(OUT)
    return OUT


if __name__ == '__main__':
    generate()
