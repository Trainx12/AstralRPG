"""Localiza cada fase por separado; conserva frecuencia, orden y mundos sin jugadores.

Solo transforma selectores sin radio/orden/limite y con `at @s`: su contexto final
es el mismo. Los otros selectores quedan intactos. Sin indice fresco usa el original.
"""
import re
import hashlib


def localize(files, paths, prefix):
    helpers = {}
    groups = set(files.get('astral-lag-groups.txt', '').splitlines())
    for path in paths:
        body = files[path]
        if isinstance(body, bytes):
            body = body.decode('utf8')
        lines = []
        for number, line in enumerate(body.splitlines()):
            stripped = line.strip()
            match = re.fullmatch(r'execute as (@e\[.*?\]) at @s (.*)', stripped)
            if not match or any(token in match[1] for token in
                                ('distance=', 'x=', 'y=', 'z=', 'dx=', 'dy=', 'dz=', 'sort=', 'limit=')):
                lines.append(line)
                continue
            selector, tail = match.groups()
            # Un segundo selector podria depender del contexto de la fase original.
            if '@e[' in tail:
                lines.append(line)
                continue
            key = prefix + '/' + path.split('/')[1] + '/' + path.split('/function/')[1].removesuffix('.mcfunction') + '_' + str(number)
            function = 'astral:lag/' + key
            type_match = re.search(r'(?:\[|,)\s*type=([^,\]]+)', selector)
            group = type_match[1] if type_match else 'all'
            groups.add(group)
            world_list = 'worlds.g' + hashlib.sha256(group.encode()).hexdigest()[:16]
            helpers['data/astral/function/lag/' + key + '.mcfunction'] = (
                '$execute in $(dimension) as ' + selector.replace('@e[', '@e[x=0,', 1) + ' at @s ' + tail + '\n')
            lines.extend([
                'execute unless score #lag.ready astral.tmp matches 1 run ' + stripped,
                'execute if score #lag.ready astral.tmp matches 1 unless data storage astral:lag ' + world_list + ' run ' + stripped,
                'execute if score #lag.ready astral.tmp matches 1 if data storage astral:lag ' + world_list + '[1] run ' + stripped,
                'execute if score #lag.ready astral.tmp matches 1 if data storage astral:lag ' + world_list + '[0] unless data storage astral:lag ' + world_list + '[1] run function ' +
                function + ' with storage astral:lag ' + world_list + '[0]',
            ])
        # Comprobar frescura en cada entrada; las llamadas anidadas no alteran el reloj.
        files[path] = ('execute store result score #lag.now astral.tmp run time query gametime\n'
                       'scoreboard players operation #lag.now astral.tmp -= #lag.epoch astral.tmp\n'
                       'scoreboard players set #lag.ready astral.tmp 0\n'
                       'execute if score #lag.now astral.tmp matches 0..1 if data storage astral:lag worlds run scoreboard players set #lag.ready astral.tmp 1\n'
                       + '\n'.join(lines) + '\n')
    files.update(helpers)
    files['astral-lag-groups.txt'] = '\n'.join(sorted(groups)) + '\n'
    return helpers
