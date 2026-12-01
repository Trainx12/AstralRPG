"""Entrega aislada del arreglo del Cronista; conserva objetos y modelos instalados.

python deploy_cronista.py
python deploy_cronista.py --base <datapack-descargado.zip> --output <zip-local>
python deploy_cronista.py --mythic-base <carpeta-MythicMobs-descargada> --mythic-output <carpeta-local>
Los YAML se parchean solo en los hooks de misiones, conservando la version privada.
"""
import argparse
from pathlib import Path
import zipfile

import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/cronista-01-12'
MOBS = ('astral.yml', 'mazmorra.yml', 'santuario.yml', 'correcciones-goblin.yml', 'fosa.yml')
STAMP = (2026, 12, 1, 0, 0, 0)


def payload():
    from misiones import generate
    from historia_items import ITEMS_HISTORIA
    files = {f'data/astral/function/{name}.mcfunction': ''
             for name in ['load', 'loop/t20'] + [f'drop/elite{t}' for t in range(1, 6)]}
    items = {f'{c}_1_{p}': {} for c in ('berserker', 'mago', 'arquero')
             for p in ('helmet', 'chestplate', 'leggings', 'boots')}
    items.update({iid: {} for iid in ITEMS_HISTORIA})
    generate(files, items, bridge=False)
    return {n: text.encode('utf8') for n, text in files.items() if n.startswith((
            'data/astral/function/quest/', 'data/astral/dialog/cronista/',
            'data/astral/advancement/quest/'))}


def write_zip(path, files):
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name, STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)


def patch_pack(base, output):
    if base.resolve() == output.resolve():
        raise ValueError('La salida debe ser distinta del datapack original')
    with zipfile.ZipFile(base) as z:
        files = {n: z.read(n) for n in z.namelist()}
    if 'data/astral/function/quest/event/hostil.mcfunction' not in files:
        raise ValueError('La base no es el datapack AstralRPG instalado')
    files.update(payload())
    write_zip(output, files)


def quest_hook(skill):
    return 'astral:quest/event/' in skill or 'aq.hostil_hook' in skill


def patch_mythic(base, output):
    if base.resolve() == output.resolve():
        raise ValueError('La salida debe ser distinta de los originales descargados')
    for filename in MOBS:
        source = ROOT / 'build/mythicmobs/mobs' / filename
        original = base / 'mobs' / filename
        data = yaml.safe_load(original.read_text(encoding='utf8'))
        generated = yaml.safe_load(source.read_text(encoding='utf8'))
        for mid, mob in generated.items():
            hooks = [s for s in mob.get('Skills', []) if quest_hook(s)]
            if not hooks:
                continue
            if mid not in data:
                raise ValueError(f'Falta el mob {mid} en {original}; revisar la version del servidor')
            skills = data[mid].setdefault('Skills', [])
            skills[:] = [s for s in skills if not quest_hook(s)] + hooks
        dest = output / 'mobs' / filename
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=10000), encoding='utf8')
        print(dest)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base', type=Path)
    p.add_argument('--output', type=Path)
    p.add_argument('--mythic-base', type=Path)
    p.add_argument('--mythic-output', type=Path)
    args = p.parse_args()
    if args.base:
        if not args.output:
            p.error('--base requiere --output')
        patch_pack(args.base, args.output)
        print(args.output)
    elif args.mythic_base:
        if not args.mythic_output:
            p.error('--mythic-base requiere --mythic-output')
        patch_mythic(args.mythic_base, args.mythic_output)
    else:
        target = OUT / 'AstralRPG-Cronista-parche.zip'
        write_zip(target, payload())
        print(target)


if __name__ == '__main__':
    main()
