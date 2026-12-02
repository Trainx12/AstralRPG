"""Parches puntuales de rendimiento. Originales/derivados de terceros nunca se agregan aqui.

No convertir selectores transportables a un radio arbitrario: los proyectiles, bloques,
invocaciones y contadores deben seguir funcionando sin un jugador cerca.
"""
import hashlib


def checked_read(archive, path, digest):
    text = archive.read(path).decode('utf8')
    assert hashlib.sha256(text.encode()).hexdigest() == digest, f'Original cambio: {path}'
    return text


def replace_once(text, old, new):
    assert text.count(old) == 1, f'Parche ambiguo: {old}'
    return text.replace(old, new)


def localize_line(text, fragment, dimension):
    """Solo donde el predicado original demuestra la dimension; sin radios finitos."""
    lines = text.splitlines(keepends=True)
    matches = [i for i, line in enumerate(lines) if fragment in line and not line.lstrip().startswith('#')]
    assert len(matches) == 1, fragment
    i = matches[0]
    line = lines[i].lstrip()
    assert line.startswith('execute ')
    lines[i] = 'execute in ' + dimension + ' ' + line[len('execute '):].replace('@e[', '@e[distance=0..,', 1)
    return ''.join(lines)


def stellarity_patches(archive):
    result = {}
    path = 'data/stellarity/function/main.mcfunction'
    text = checked_read(archive, path, '4a89fd41d9ac8ec107304e843e123bfcb0fbf3ddbbeb76ea80277316620a7881')
    # El ensayo de distance=0.. sin radio finito no mejoro esta ruta. Conservarla.
    # exit_portal_crystal solo comprueba coordenadas, no dimension. Los otros
    # cristales y kohara:main mantienen su alcance original por portabilidad.
    path = 'data/stellarity/function/entity/main.mcfunction'
    text = checked_read(archive, path, '7a00ec8267e69a0c2f20881d6e40a702ee55ee795f197dbe5b66e6fbc315d124')
    old = ('execute as @e[tag=stellarity.shulking.body] at @s run bossbar set stellarity:shulking players @a[distance=..64]\n'
           'execute unless entity @e[tag=stellarity.shulking.body] run bossbar set stellarity:shulking players')
    new = ('scoreboard players set #shulking.compat_seen astral.tmp 0\n'
           'execute as @e[tag=stellarity.shulking.body] at @s run function astral:compat/shulking_bar\n'
           'execute if score #shulking.compat_seen astral.tmp matches 0 run bossbar set stellarity:shulking players')
    result[path] = replace_once(text, old, new)
    result['data/astral/function/compat/shulking_bar.mcfunction'] = (
        'scoreboard players set #shulking.compat_seen astral.tmp 1\n'
        'bossbar set stellarity:shulking players @a[distance=..64]\n')
    return result


def incendium_patches(archive):
    result = {}
    digests = {
        'main': 'f4c6b6f33098156d8e0421c40928e3e7dede5e7e2415e048902938399e91a6ee',
        '2t': 'c5e5ef81ffd252ca70d64255868eb2510770691a54b6ad3bee4b8960b1adea7a',
        '1s': '978efdfd9d321edaa55c9047e5d6609848da30792c9c5e5730716d36e791b4f4',
        '7s': 'd8be0e81c2ca6980d76d2ce8572846b0a464980c61c18d31e38e4626f8488989',
    }
    for name, digest in digests.items():
        path = f'data/incendium/function/clocks/{name}.mcfunction'
        text = checked_read(archive, path, digest)
        if name == 'main':
            # Solo descubrimiento/reparacion inicial: como maximo un tick de espera.
            # Los mobs ya inicializados, proyectiles, escudos y frozen siguen cada tick.
            for selector in ('@e[type=#incendium:mobs_no_player, tag=!in.checked]',
                             '@e[type=#incendium:mobs_no_player] unless score @s in.eid matches 0..32767',
                             '@e[type=#incendium:other, tag=!in.checked]'):
                text = replace_once(text, 'execute as ' + selector,
                                    'execute if score $toggle in.constants matches 1 as ' + selector)
            # Un solo descubrimiento, luego @s: sin excepciones por selector vacio
            # y sin repetir la consulta cuando hay portadores. Incluye mobs con escudo.
            for shield, effect in [('radiation_shield', 'poison'), ('necrotic_shield', 'wither')]:
                selector = f'@e[scores={{in.cd_shield=1..}},predicate=incendium:holding/{shield}]'
                text = replace_once(text, f'execute if entity {selector} run effect clear {selector} {effect}',
                                    f'execute as {selector} run effect clear @s {effect}')
        if name == '7s':
            for fragment in ('type=vex,tag=in.spirit,predicate=incendium:dimension/nether',
                             'type=slime,tag=in.toxic_slime,predicate=incendium:dimension/nether'):
                text = localize_line(text, fragment, 'minecraft:the_nether')
        # 2t: el tridente es transportable; 1s: veneno depende de bioma, no dimension.
        result[path] = text
    return result
