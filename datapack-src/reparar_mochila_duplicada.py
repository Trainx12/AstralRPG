"""Genera una reparacion puntual e idempotente de identidad; no mueve ni copia contenido."""
import argparse
import json
from pathlib import Path
import re
import uuid

KEY = 'expendablebackpacks:backpack_uuid'
TIER = 'expendablebackpacks:backpack_tier'


def commands(player, old, new):
    if not re.fullmatch(r'[A-Za-z0-9_]{1,16}', player):
        raise ValueError('Nombre de jugador invalido')
    old, new = str(uuid.UUID(old)), str(uuid.UUID(new))
    if old == new:
        raise ValueError('La identidad nueva debe ser distinta')
    predicate = 'minecraft:player_head[minecraft:custom_data~{PublicBukkitValues:{' + json.dumps(KEY) + ':' + json.dumps(old) + ',' + json.dumps(TIER) + ':3}}]'
    tag = '{PublicBukkitValues:{' + json.dumps(KEY) + ':' + json.dumps(new) + '}}'
    modifier = json.dumps({'function': 'minecraft:set_custom_data', 'tag': tag}, separators=(',', ':'))
    slots = [f'hotbar.{i}' for i in range(9)] + [f'inventory.{i}' for i in range(27)] + ['weapon.offhand']
    return [f'execute as {player} if items entity @s {slot} {predicate} run item modify entity @s {slot} {modifier}' for slot in slots]


def script(player, old, new):
    lines = [
        '# Reparacion puntual: conserva todos los componentes del item y el almacen de oro.',
        '# Repetir es seguro: solo coincide con la identidad vieja y tier hierro.',
        'function astralRepararMochilaDuplicada(p: player):',
        f'    if name of {{_p}} is not "{player}":',
        '        stop',
    ]
    for cmd in commands(player, old, new):
        lines.append('    execute console command "' + cmd.replace('"', '""') + '"')
    lines += ['', 'on join:', '    astralRepararMochilaDuplicada(player)', '',
              'command /astralrepararmochila:', '    permission: astral.admin.mochilas',
              '    trigger:', '        loop all players:',
              '            astralRepararMochilaDuplicada(loop-player)',
              '        send "Revision de mochila duplicada ejecutada." to sender', '']
    return '\n'.join(lines)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--player', required=True)
    ap.add_argument('--old-id', required=True)
    ap.add_argument('--new-id', required=True)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(script(a.player, a.old_id, a.new_id), encoding='utf8')
    print(a.out)
