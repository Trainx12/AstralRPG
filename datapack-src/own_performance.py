"""Transformaciones conservadoras: mismas funciones, orden y cadencias de juego.

Se aplica al final de build.py y sobre las funciones efectivas descargadas para
la entrega aislada. Rechaza estructuras desconocidas antes de generar un overlay.
"""
import re

PREFIX = 'data/astral/function/'


def optimize(files):
    changed = set()
    def read(name):
        b = files[PREFIX + name + '.mcfunction']
        return b.decode('utf8') if isinstance(b, bytes) else b
    def write(name, body):
        path = PREFIX + name + '.mcfunction'
        files[path] = body
        changed.add(path)

    # Migraciones especiales conservan su orden y sus propios filtros. Solo
    # ahorramos las 82 comprobaciones por casilla de la version general cuando
    # no hay ningun candidato. No cachea: un objeto que entra se ve en el mismo loop.
    body = read('upgrade/check')
    if 'function astral:upgrade/versions_fast' not in body:
        lines = body.splitlines()
        pattern = r'execute if items entity @s (container\.\d+|armor\.\w+|weapon\.offhand) (.+) run function astral:upgrade/slot/[\w_]+'
        matches = [(i, re.fullmatch(pattern, line)) for i, line in enumerate(lines)]
        matches = [(i, m) for i, m in matches if m]
        if len(matches) != 82 or [i for i, _ in matches] != list(range(matches[0][0], matches[-1][0]+1)):
            raise ValueError('upgrade/check cambio: revisar antes de optimizar')
        predicates = list(dict.fromkeys(m[2] for _, m in matches))
        if len(predicates) != 2:
            raise ValueError('Predicados de version inesperados')
        guard = 'execute ' + ' '.join('unless items entity @s ' + slot + ' ' + pred
                                     for slot in ('container.*', 'armor.*', 'weapon.offhand')
                                     for pred in predicates) + ' run return 0\n'
        first, last = matches[0][0], matches[-1][0]
        write('upgrade/versions_fast', guard + '\n'.join(lines[first:last+1]) + '\n')
        write('upgrade/check', '\n'.join(lines[:first] + ['function astral:upgrade/versions_fast'] + lines[last+1:]) + '\n')

    # Existencia de custom_data se comprueba sobre el objeto, sin serializar el
    # jugador. Solo candidatos con PDC necesitan la comprobacion exacta original
    # de la mochila (no asumir que cualquier casco con PDC es una mochila).
    body = read('loop/t5')
    needle = 'execute as @a if data entity @s equipment.head.components.'
    if needle in body:
        write('loop/t5', body.replace(needle, 'execute as @a if items entity @s armor.head *[minecraft:custom_data~{PublicBukkitValues:{}}] if data entity @s equipment.head.components.'))

    # Estas cuatro puntuaciones son maximos del equipo/inventario. Revisar de
    # mayor a menor permite terminar al encontrar el primero, sin cache ni demora.
    body = read('player/lvl')
    if 'function astral:performance/lvl/' not in body:
        groups = {key: [] for key in ('lvl', 'ht', 'wt', 'at')}
        rest = []
        for line in body.splitlines():
            if line.startswith('scoreboard players set @s astral.') and line.endswith(' 0'):
                if line.split()[4] not in {'astral.' + k for k in groups}:
                    raise ValueError('Inicializacion de nivel inesperada')
                continue
            m = re.fullmatch(r'execute (?:if score @s astral\.(\w+) matches \.\.(\d+) )?if items entity @s (.+) run scoreboard players set @s astral\.(lvl|ht|wt|at) (\d+)', line)
            if m:
                guard, bound, item, key, tier = m.groups()
                if guard and (guard != key or int(bound) != int(tier)-1):
                    raise ValueError('Nivel no es un maximo puro')
                groups[key].append((int(tier), item))
            else:
                if 'if items' in line:
                    raise ValueError('Calculo de nivel desconocido')
                rest.append(line)
        if any(not entries for entries in groups.values()):
            raise ValueError('Faltan calculos de nivel')
        calls = []
        for key, entries in groups.items():
            helper = ''.join('execute if items entity @s ' + item + ' run return run scoreboard players set @s astral.' + key + ' ' + str(tier) + '\n'
                             for tier, item in sorted(entries, key=lambda e: -e[0]))
            write('performance/lvl/' + key, helper)
            calls += ['scoreboard players set @s astral.' + key + ' 0', 'function astral:performance/lvl/' + key]
        write('player/lvl', '\n'.join(calls + rest) + '\n')

    return changed
