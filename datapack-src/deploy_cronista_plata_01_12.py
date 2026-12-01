"""Entrega aislada: historia x5 y tarjetas actuales sobre FINAL ccc1eaea.

No sube a R2 ni al servidor. El datapack base debe ser la copia instalada con
el arreglo anterior del Cronista. Se rechaza una base incompatible.
"""
import argparse
import hashlib
import json
from pathlib import Path
from unittest.mock import patch
import zipfile

import cronista_ui
import deploy_cronista
import misiones
from deploy_guia_esc import rewrite
from terceros import privado

ROOT = Path(__file__).resolve().parents[1]
BASE_SHA = 'ccc1eaeaa69eb25c4a0d5832fa02c8cfad3636d4'
BASE = privado() / 'build/entregas/renacer-25-01-12/AstralRPG-Textures.zip'
OUT = privado() / 'build/entregas/cronista-plata-01-12'


def digest(path):
    return hashlib.sha1(path.read_bytes()).hexdigest()


def story_delta():
    new = deploy_cronista.payload()
    with patch.object(misiones, 'STORY_MONEY', [n // 5 for n in misiones.STORY_MONEY]):
        old = deploy_cronista.payload()
    return old, {n: b for n, b in new.items() if old.get(n) != b}


def patch_datapack(base, output):
    old, delta = story_delta()
    with zipfile.ZipFile(base) as z:
        for n in delta:
            if n not in z.namelist() or z.read(n) != old[n]:
                raise ValueError(f'Base incompatible en {n}; descargar datapack instalado actual')
    rewrite(base, output, lambda names, z: delta)
    return delta


def pack_change(names, z):
    files, _ = cronista_ui.assets()
    # Solo tarjetas de historia: no cambiar fuentes, diarias, marcos ni arte privado.
    story = {n: b for n, b in files.items() if '/cronista/story_' in n}
    missing = set(story) - set(names)
    if missing:
        raise ValueError(f'Faltan tarjetas del Cronista en la base: {sorted(missing)}')
    return {n: b for n, b in story.items() if z.read(n) != b}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--datapack-base', type=Path, required=True)
    args = ap.parse_args()
    if digest(BASE) != BASE_SHA:
        raise ValueError('El FINAL base no coincide con ccc1eaea instalado')
    OUT.mkdir(parents=True, exist_ok=True)
    final = OUT / 'AstralRPG-Textures.zip'
    rewrite(BASE, final, pack_change)
    sha = digest(final)
    (OUT / 'pack.sha1').write_text(sha + '\n', encoding='utf8')
    datapack = OUT / 'AstralRPG-Items.zip'
    delta = patch_datapack(args.datapack_base, datapack)
    deploy_cronista.write_zip(ROOT / 'build/cronista-plata-01-12/AstralRPG-Cronista-parche.zip', delta)
    manifest = dict(final=str(final), sha1=sha, base_sha1=BASE_SHA,
                    datapack=str(datapack), datapack_sha1=digest(datapack),
                    datapack_base=str(args.datapack_base.resolve()),
                    datapack_base_sha1=digest(args.datapack_base),
                    datapack_changed=sorted(delta))
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf8')
    print(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    main()
