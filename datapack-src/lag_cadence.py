"""Espacia solo descubrimiento. Los cuerpos con tiempo/combate no se ralentizan.

Se aplica antes del indice: cada helper conserva su selector y alcance originales.
Relojes por entrada (no por entidad), sin objetivos nuevos ni schedules duplicados.
"""
from lag_compat import replace_once


def clock(files, path, key, period):
    files[path] = (f'scoreboard players add #cad.{key} astral.tmp 1\n'
                   f'execute if score #cad.{key} astral.tmp matches {period}.. run '
                   f'scoreboard players set #cad.{key} astral.tmp 0\n' + files[path])


def gate(files, path, fragment, key, phases, name):
    lines = [s for s in files[path].splitlines() if fragment in s and not s.lstrip().startswith('#')]
    assert len(lines) == 1, fragment
    line = lines[0]
    helper = f'data/astral/function/cadence/{name}.mcfunction'
    assert helper not in files
    files[helper] = line.strip() + '\n'
    files[path] = replace_once(files[path], line,
        '\n'.join(f'execute if score #cad.{key} astral.tmp matches {phase} run '
                  f'function astral:cadence/{name}' for phase in phases))


def stellar(files, archive):
    main = 'data/stellarity/function/main.mcfunction'
    kohara = 'data/kohara/function/main.mcfunction'
    clock(files, main, 'stellar', 10)
    clock(files, kohara, 'kohara', 10)
    gate(files, kohara, 'function kohara:items_tick_once/tick_once', 'kohara', [1, 6], 'item_init')
    # No se cambia el orden de particulas: las extra_loops son extensibles.
    gate(files, main, 'run schedule function stellarity:entity/dragon/butcher/scheduled',
         'stellar', [2], 'vanilla_dragon')
    gate(files, main, 'function stellarity:structure/exit_portal/replace',
         'stellar', [4], 'exit_portal')
    entity = 'data/stellarity/function/entity/main.mcfunction'
    gate(files, entity, 'function stellarity:entity/pixie/check', 'stellar', [3, 8], 'pixie_init')
    gate(files, entity, 'function astral:compat/animal_end', 'stellar', [7], 'animal_init')
    # Consecration mezcla animacion y descubrimiento: conservar el cuerpo cada tick.
    # Solo las dos recetas de caldero (sin contadores) pasan a 5 ticks.
    path = 'data/stellarity/function/loop/item_loop.mcfunction'
    text = archive.read(path).decode('utf8')
    start = text.index('execute \\\nif entity @s[tag=stellarity.dragons_breath]')
    files[path] = text[:start] + ('execute if score #cad.stellar astral.tmp matches 0 run function astral:cadence/cauldron_discovery\n'
                                'execute if score #cad.stellar astral.tmp matches 5 run function astral:cadence/cauldron_discovery\n')
    files['data/astral/function/cadence/cauldron_discovery.mcfunction'] = text[start:]


def incendium(files):
    path = 'data/incendium/function/clocks/main.mcfunction'
    clock(files, path, 'inc', 5)
    for fragment, phase, name in [
        ('function incendium:entity/mob/init', 0, 'inc_mob_init'),
        ('function incendium:technical/entity_id/check', 1, 'inc_id'),
        ('function incendium:entity/other/init', 2, 'inc_other_init'),
        ('run particle minecraft:snowflake', 3, 'inc_snow')]:
        # Reemplazar exclusivamente el guard de parte 3, no technical/main ni $toggle.
        files[path] = files[path].replace('execute if score $toggle in.constants matches 1 as ', 'execute as ')
        gate(files, path, fragment, 'inc', [phase], name)
