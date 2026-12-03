"""Tickets administrados por presencia. No descarga mundos ni toca survival/Nether/End."""
import math
from instancias import copias, bukkit


def areas_mazmorras():
    from mobs.mazmorra import MINA
    from mobs.mazmorras_data import catalog
    from santuario_azeroth import WORLD, BOUNDS
    from oceano_fosa import WORLDS as FOSAS
    from nave import WORLDS as NAVES
    from infinita import WORLDS as INFINITAS
    areas = {}
    for dungeon in [MINA, *catalog()]:
        if dungeon['key'] == 'santuario':
            continue
        points = sorted({(math.floor(r['centro'][0]), math.floor(r['centro'][2]))
                         for r in dungeon['rooms']})
        # Un ticket por chunk, aunque dos centros compartan chunk.
        chunks = {(x // 16, z // 16) for x, z in points}
        for dim in copias(dungeon['world']):
            areas[dim] = [(x * 16, z * 16) for x, z in sorted(chunks)]
    for dim in copias(WORLD):
        areas[dim] = [BOUNDS]
    # Gestores por presencia: mantener su arena durante la partida y su limpieza.
    for dim in FOSAS:
        areas[dim] = [(-50, 35, 54, 153)]
        if dim == 'fosa_3':
            areas[dim].append((0, 0))  # ticket residual observado el 02/12
    for dim in NAVES:
        areas[dim] = [(-80, -112, 95, 111)]
    for dim in INFINITAS:
        areas[dim] = [(-48, -46, 51, 48)]
    return areas


def extras():
    return {
        # [11,11] (mascotas globales) se conserva: puede servir a jugadores fuera del lobby.
        'lobby': [(128, 256, 223, 335)],
        'parkour_paradise3': [(-34, 766)],
        'parkour_spiral2': [(0, -96)],
        # Arena PvP: no tiene controlador remoto necesario. Se retira al quedar vacia.
        'arena': [(0, 0)],
    }


def ticket_commands(dim, areas, action, indent=''):
    return [f'{indent}execute console command "execute in minecraft:{dim} run forceload {action} '
            + ' '.join(map(str, area)) + '"' for area in areas]


def script():
    lines = ['# Generado por mundos_cargados.py. Solo tickets auditados; no remove all.',
             'on load:', '    delete {-mundos.presencia::*}',
             '', 'function mundos_entrada(p: player):']
    for dim, areas in extras().items():
        lines += [f'    if name of world of {{_p}} is "{dim}":',
                  *ticket_commands(dim, areas, 'add', '        '),
                  f'        set {{-mundos.presencia::{dim}}} to true']
    lines += ['', 'on world change:', '    mundos_entrada(player)',
              '', 'on join:', '    mundos_entrada(player)', '', 'every 5 seconds:']
    for dim, areas in extras().items():
        lines += [f'    set {{_w}} to world("{bukkit(dim)}")', '    if {_w} is set:',
                  '        set {_hay} to false',
                  '        loop all players in {_w}:', '            set {_hay} to true',
                  '            exit loop',
                  f'        if {{-mundos.presencia::{dim}}} is not {{_hay}}:',
                  f'            set {{-mundos.presencia::{dim}}} to {{_hay}}',
                  '            if {_hay} is true:',
                  *ticket_commands(dim, areas, 'add', '                '),
                  '            else:',
                  *ticket_commands(dim, areas, 'remove', '                ')]
    return '\n'.join(lines) + '\n'


def generate():
    from pathlib import Path
    out = Path(__file__).resolve().parents[1] / 'build/mazmorras/astral_mundos_cargados.sk'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(script(), encoding='utf8')
    return out


if __name__ == '__main__':
    print(generate())
