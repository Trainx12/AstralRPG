"""Entrega aislada: precio del gacha y roca sin drops del taladro en Cavernas.

El datapack se parchea sobre una copia del instalado, conservando las otras entradas.
No regenera build.py ni los archivos de tareas simultaneas.
"""
import argparse
from pathlib import Path
import zipfile

import cavernas
import lobby
import menus

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/gacha-cavernas-28-11'
MINE = 'data/astral/function/tool/mine.mcfunction'


def patch_mine(text):
    guards = cavernas.tool_mine_lines()[:4]
    if all(line in text.splitlines() for line in guards):
        return text
    anchor = 'execute unless dimension minecraft:cavernas_cristal if block ~ ~ ~ minecraft:note_block[instrument=bell,note=0]'
    lines = text.splitlines()
    positions = [i for i, line in enumerate(lines) if line.startswith(anchor)]
    if len(positions) != 1:
        raise ValueError('La funcion base no tiene la guarda de Cavernas esperada; revisar antes de instalar.')
    pos = positions[0]
    if any('run loot spawn' in line for line in lines[:pos]):
        raise ValueError('La base genera botin antes de la guarda; revisar antes de instalar.')
    return '\n'.join(lines[:pos] + guards + lines[pos:]) + '\n'


def patch_datapack(base, dest):
    if base.resolve() == dest.resolve():
        raise ValueError('La copia base se debe conservar.')
    with zipfile.ZipFile(base) as src:
        original = src.read(MINE).decode('utf-8')
        patched = patch_mine(original).encode('utf-8')
        dest.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(dest, 'w') as out:
            for entry in src.infolist():
                out.writestr(entry, patched if entry.filename == MINE else src.read(entry.filename))
    return patched


def generate():
    gid = 'gacha_rpg'
    paths = {OUT / 'gui_menus/gacha_rpg.yml': menus.gacha_menu(gid, lobby.GACHAS[gid])}
    for guaranteed in (False, True):
        for luck in (False, True):
            suffix = ('_garantia' if guaranteed else '') + ('_suerte' if luck else '')
            paths[OUT / f'crates/{gid}{suffix}.yml'] = lobby.crate_yml(
                gid, lobby.GACHAS[gid], garantia=guaranteed, suerte=luck)
    # Solo el cartel de Armas: nunca repetir el setup completo del lobby.
    holo = next(line for line in lobby.holo_cmds() if 'run summon minecraft:text_display' in line
                and 'Gacha de Armas' in line)
    component = holo.split('text:', 1)[1][:-1]
    x, y, z, _ = lobby.NPC_POS['astral_npc_gacha_rpg']
    paths[OUT / 'cartel-armas.txt'] = (
        f'execute in minecraft:{lobby.WORLD} positioned {x} {y + 1.55} {z} '
        'as @e[type=minecraft:text_display,tag=astral_holo,distance=..0.1] '
        f'run data modify entity @s text set value {component}\n')
    for path, text in paths.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        if path.parent.name == 'crates':
            canonical = ROOT / 'build/lobby/CrazyCrates/crates' / path.name
        elif path.parent.name == 'gui_menus':
            canonical = ROOT / 'build/menus/DeluxeMenus/gui_menus' / path.name
        else:
            continue
        canonical.write_text(text, encoding='utf-8')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--base-datapack', type=Path)
    ap.add_argument('--output-datapack', type=Path)
    args = ap.parse_args()
    generate()
    if args.base_datapack:
        if not args.output_datapack:
            ap.error('--output-datapack es obligatorio con --base-datapack')
        patch_datapack(args.base_datapack, args.output_datapack)
