"""Armaduras viejas que seguian pidiendo Defensa (05/12/2026).

El 23/11 las armaduras pasaron a pedir la skill de su clase. La actualizacion de items (set_custom_data)
SUMA datos: a las piezas fabricadas antes le agrego la skill nueva pero les dejo
`auraskills:defense` en PublicBukkitValues, y AuraSkills la sigue pidiendo aunque la descripcion diga otra cosa.

Este datapack chico (namespace propio, no toca upgrade/check ni los complementos zz) revisa cada 2 s
inventario, armadura puesta, mano secundaria y cofre de Ender, y a la pieza que tenga Defensa en sus
requisitos le borra SOLO esa linea (el resto de los requisitos, gemas, forja, etc. quedan iguales).

python req_armadura.py  ->  build/req-armadura/zzzz-AstralRPG-ReqArmadura.zip (world/datapacks, entra al reiniciar)
"""
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/req-armadura'
NS = 'astral_reqfix'
STAMP = (2026, 12, 5, 0, 0, 0)
# Niveles de Defensa que llegaron a pedir las armaduras (6 = T1 viejo, el resto ARMOR_DEFENSE_LEVELS).
VIEJOS = (3, 6, 10, 14, 18, 22, 26, 30, 34, 38, 42)
REQ = 'PublicBukkitValues."auraskills:armor_requirements"'
PRED = '*[' + '|'.join(
    'minecraft:custom_data~{PublicBukkitValues:{"auraskills:armor_requirements":{"auraskills:defense":%d}}}' % v
    for v in VIEJOS) + ']'

# slot de /item  ->  ruta NBT del jugador
SLOTS = ([(f'container.{n}', f'Inventory[{{Slot:{n}b}}]') for n in range(36)]
         + [(f'armor.{p}', f'equipment.{p}') for p in ('feet', 'legs', 'chest', 'head')]
         + [('weapon.offhand', 'equipment.offhand')]
         + [(f'enderchest.{n}', f'EnderItems[{{Slot:{n}b}}]') for n in range(27)])


def files():
    f = {}

    def fn(name, lines):
        f[f'data/{NS}/function/{name}.mcfunction'] = '\n'.join(lines) + '\n'

    f['data/minecraft/tags/function/load.json'] = json.dumps({'values': [f'{NS}:load']})
    fn('load', [f'schedule function {NS}:loop 40t replace'])
    fn('loop', [f'execute as @a run function {NS}:check', f'schedule function {NS}:loop 40t replace'])
    grupos = ['container.*', 'armor.*', 'weapon.offhand', 'enderchest.*']
    guard = 'execute ' + ' '.join(f'unless items entity @s {g} {PRED}' for g in grupos) + ' run return 0'
    lines = [guard]
    for slot, path in SLOTS:
        name = slot.replace('.', '_')
        fn(f's/{name}', [
            f'data modify storage {NS}:r r set value {{}}',
            f'data modify storage {NS}:r r set from entity @s {path}.components."minecraft:custom_data".{REQ}',
            f'data remove storage {NS}:r r."auraskills:defense"',
            f'item modify entity @s {slot} {NS}:sin_defensa',
        ])
        lines.append(f'execute if items entity @s {slot} {PRED} run function {NS}:s/{name}')
    fn('check', lines)
    f[f'data/{NS}/item_modifier/sin_defensa.json'] = json.dumps([{
        'function': 'minecraft:copy_custom_data',
        'source': {'type': 'minecraft:storage', 'source': f'{NS}:r'},
        'ops': [{'source': 'r', 'target': REQ, 'op': 'replace'}]}])
    return f


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / 'zzzz-AstralRPG-ReqArmadura.zip'
    with zipfile.ZipFile(dest, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr(zipfile.ZipInfo('pack.mcmeta', STAMP), json.dumps({'pack': {
            'min_format': [101, 1], 'max_format': [101, 1],
            'description': 'Armaduras viejas: saca el requisito de Defensa'}}))
        for name, body in sorted(files().items()):
            z.writestr(zipfile.ZipInfo(name, STAMP), body)
    print(dest)


if __name__ == '__main__':
    main()
