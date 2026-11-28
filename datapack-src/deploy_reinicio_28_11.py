"""Prepara ancestrales y Guia sobre copias vigentes, sin sobrescribir otras tareas.

Las copias instaladas y la entrega reconciliada permanecen privadas en .local.
No instala archivos, no cambia mundos y no abre funciones privadas al publico.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile

import yaml
from mobs.mythic import ANCESTRALES, ANCESTRAL_VIDA

ROOT = Path(__file__).resolve().parents[1]


def prepare(installed, output):
    files = {}
    remote = 'plugins/MythicMobs/mobs/astral.yml'
    original = (installed / remote).read_bytes()
    text = original.decode('utf8')
    parsed = yaml.safe_load(text)
    old = 'modifier add astral:ancestral 4 add_multiplied_total'
    new = f'modifier add astral:ancestral {ANCESTRAL_VIDA - 1} add_multiplied_total'
    assert text.count(old) == len(ANCESTRALES), 'Cambió la base ancestral; revisar antes de instalar'
    updated = text.replace(old, new)
    changed = yaml.safe_load(updated)
    assert {k for k in parsed if parsed[k] != changed[k]} == {k + '_ancestral' for k in ANCESTRALES}
    files[remote] = updated.encode('utf8')

    remote = 'plugins/DeluxeMenus/config.yml'
    original = (installed / remote).read_bytes()
    config = yaml.safe_load(original)
    assert 'g_guia_drops' not in config['gui_menus'], 'La guia ya fue registrada; revisar entrega'
    # gui_menus es la ultima seccion del archivo actual. Conservar todos los bytes previos.
    text = original.decode('utf8')
    assert re.findall(r'^([^ #][^:]*):', text, re.M)[-1] == 'gui_menus'
    files[remote] = original.rstrip(b'\r\n') + b'\n  g_guia_drops:\n    file: g_guia_drops.yml\n'
    updated = yaml.safe_load(files[remote])
    expected = dict(config['gui_menus'], g_guia_drops={'file': 'g_guia_drops.yml'})
    assert updated == dict(config, gui_menus=expected)
    for name in ('g_atlas_seccion_materiales.yml', 'g_guia_materiales.yml', 'g_guia_drops.yml'):
        files['plugins/DeluxeMenus/gui_menus/' + name] = (ROOT / 'build/menus/DeluxeMenus/gui_menus' / name).read_bytes()

    plugin = (ROOT / 'build/ancestrales-28-11/AstralProgression.jar').read_bytes()
    with zipfile.ZipFile(ROOT / 'build/ancestrales-28-11/AstralProgression.jar') as newjar, \
            zipfile.ZipFile(installed / 'plugins/AstralProgression.jar') as oldjar:
        assert set(newjar.namelist()) == set(oldjar.namelist())
        for name in newjar.namelist():
            if not name.endswith('.class') and name not in ('plugin.yml', 'config.yml'):
                assert newjar.read(name) == oldjar.read(name), name
        assert yaml.safe_load(newjar.read('config.yml')) == dict(yaml.safe_load(oldjar.read('config.yml')), **{'ancestral-xp-t2': 10000})
    files['plugins/update/AstralProgression.jar'] = plugin

    output.mkdir(parents=True, exist_ok=True)
    # La reconciliacion de Combat habia conservado la funcion anterior del taladro.
    # Aplicar el filtro de roca sobre el datapack realmente instalado, una sola funcion.
    from deploy_gacha_cavernas_28_11 import patch_datapack, MINE
    datapack = 'world/datapacks/AstralRPG-Items.zip'
    patch_datapack(installed / datapack, output / datapack)
    with zipfile.ZipFile(installed / datapack) as oldzip, zipfile.ZipFile(output / datapack) as newzip:
        assert oldzip.namelist() == newzip.namelist()
        assert [n for n in oldzip.namelist() if oldzip.read(n) != newzip.read(n)] == [MINE]
    files[datapack] = (output / datapack).read_bytes()
    manifest = {}
    for name, data in files.items():
        dest = output / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        manifest[name] = hashlib.sha256(data).hexdigest()
    (output / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    with zipfile.ZipFile(output / 'actualizacion-28-11.zip', 'w', zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    print(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--installed', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    prepare(args.installed, args.output)
