"""Actualizacion de requisitos v32 sin reconstruir ni borrar equipo del jugador."""
import json
import re


def modifier(raw):
    tag = {'astral': {'v': int(re.search(r'\bv:(\d+)', raw)[1])}}
    req = re.search(r'"auraskills:((?:item|armor)_requirements)":\{"auraskills:fighting":(\d+)\}', raw)
    if req:
        tag['PublicBukkitValues'] = {'auraskills:'+req[1]: {'auraskills:fighting': int(req[2])}}
    # set_custom_data fusiona compuestos NBT; no reemplaza el resto del PDC.
    return json.dumps([{'function':'minecraft:set_custom_data', 'tag':json.dumps(tag, separators=(',', ':'))}])


def apply(files, items, stack_versions):
    for path in tuple(files):
        if not path.startswith('data/astral/item_modifier/upgrade/'):
            continue
        iid = path.split('/')[4].removesuffix('.json')
        if iid in items and iid not in stack_versions:
            files[path] = modifier(items[iid]['components']['minecraft:custom_data'])
