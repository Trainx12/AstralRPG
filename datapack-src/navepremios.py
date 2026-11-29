"""Premios de la Nave: registro publico de codigo, acceso privado por defecto.

La receta se reserva sin registrarla: abrir el interruptor habilita uso y botin,
pero publicar la receta y la Guia requiere otra tarea aprobada por el dueno.
"""
RECIPE = ('alas_vacio', 1, [
    ('v', 'minecraft:elytra', 1), ('c', 'nucleo_vacio', 8),
    ('c', 'chispa_astral', 16), ('v', 'minecraft:phantom_membrane', 32),
    ('v', 'minecraft:shulker_shell', 8)], 'Especiales')
PRIVATE_ITEMS = frozenset(('nucleo_vacio', 'alas_vacio'))
ASSET_PATHS = tuple(f'assets/astral/{folder}/{iid}.{ext}'
                    for iid in sorted(PRIVATE_ITEMS)
                    for folder, ext in (('items', 'json'), ('models/item', 'json'), ('textures/item', 'png'))) + (
    'assets/astral/equipment/alas_vacio.json',
    'assets/astral/textures/entity/equipment/wings/alas_vacio.png')


def register(add_item, txt, aura_pdc, req_line, fn):
    add_item('nucleo_vacio', 'minecraft:echo_shard', 'Nucleo del Vacio', 'light_purple',
             [txt('Material de la Nave del Vacio.'),
              txt('Se usa para las Alas del Vacio y otros objetos del Vacio.')],
             {'type': 'material'}, extra={'minecraft:max_stack_size': 64},
             model='astral:nucleo_vacio', kind='material')
    # Elytra de movilidad: no es armadura ni tiene requisito de Combate en el
    # sistema actual. No agregar una restriccion ficticia de equipo ofensivo T5.
    add_item('alas_vacio', 'minecraft:elytra', 'Alas del Vacio', 'light_purple',
             [txt('Planeas como con elitras y no se gastan.'),
              txt('Shift en el aire mientras planeas: impulso hacia adelante (4 s de recarga).'),
              txt('Solo en el Survival, Nether y End.')], {'type': 'utility'},
             extra={'minecraft:unbreakable': {}, 'minecraft:max_stack_size': 1,
                    'minecraft:equippable': {'slot': 'chest', 'asset_id': 'astral:alas_vacio'}},
             model='astral:alas_vacio', glint=True)
    fn('navepremios/identify', [
        'tag @s remove astral.alas_vacio',
        'execute if items entity @s armor.chest *[minecraft:custom_data~{astral:{alas_vacio:1b}}] run tag @s add astral.alas_vacio',
        'execute if items entity @s armor.chest *[minecraft:custom_data~{astral:{id:"alas_vacio"}}] run tag @s add astral.alas_vacio'])


def reward_hook():
    """Se inserta despues del consumo de la victoria; no expone comando de regalo."""
    import economia as E
    s = E.NOTAS.index('S') + 1
    return f'''        # navepremios: inicio (privado por defecto)
        if arg-2 is "nave":
            set {{_np}} to {{navepremios.publico}}
            if name of {{_p}} is "ByTrainx":
                set {{_np}} to true
            if {{_np}} is true:
                execute console command "minecraft:loot give %name of {{_p}}% loot astral:item/nucleo_vacio"
                if {{_n}} is {s}:
                    execute console command "minecraft:loot give %name of {{_p}}% loot astral:item/nucleo_vacio"
        # navepremios: fin
'''


def script():
    from llegada_survival import MUNDOS, HUB_MIN, HUB_MAX
    worlds = ' or '.join(f'"{w}"' for w in MUNDOS)
    return f'''# Generado por datapack-src/navepremios.py. No editar.
# Solo el interruptor es persistente. Las recargas viven en memoria.
command /navepremios <text>:
    permission: op
    trigger:
        if arg-1 is "publico":
            set {{navepremios.publico}} to true
            send "&aPremios de la Nave: abiertos. Recetas todavia desactivadas." to sender
        else if arg-1 is "privado":
            delete {{navepremios.publico}}
            send "&ePremios de la Nave: solo ByTrainx." to sender
        else:
            send "&7/navepremios publico | privado" to sender

function np_mundo(p: player) :: boolean:
    if name of world of {{_p}} is not {worlds}:
        return false
    if name of world of {{_p}} is "world_nether":
        if x-coordinate of {{_p}} is between {HUB_MIN[0]} and {HUB_MAX[0]}:
            if y-coordinate of {{_p}} is between {HUB_MIN[1]} and {HUB_MAX[1]}:
                if z-coordinate of {{_p}} is between {HUB_MIN[2]} and {HUB_MAX[2]}:
                    return false
    return true

function np_identify(p: player) :: boolean:
    execute console command "naveidentify %name of {{_p}}%"
    if scoreboard tags of {{_p}} contains "astral.alas_vacio":
        return true
    return false

function np_permitido(p: player) :: boolean:
    if name of {{_p}} is not "ByTrainx":
        if {{navepremios.publico}} is not true:
            return false
    return np_mundo({{_p}})

on toggle gliding:
    if event-entity is a player:
        if event-entity is not gliding:
            if np_identify(event-entity) is true:
                if np_permitido(event-entity) is false:
                    cancel event

on sneak toggle:
    player is not sneaking
    player is gliding
    np_permitido(player) is true
    np_identify(player) is true
    set {{_u}} to uuid of player
    if {{-np.uso::%{{_u}}%}} is set:
        if difference between now and {{-np.uso::%{{_u}}%}} < 4 seconds:
            send action bar "&dAlas del Vacio: recargando" to player
            stop
    set {{-np.uso::%{{_u}}%}} to now
    set {{_v}} to vector from yaw (yaw of player) and pitch (pitch of player)
    set vector length of {{_v}} to 1.6
    set velocity of player to {{_v}}
    execute console command "execute at %player% run particle minecraft:reverse_portal ~ ~1 ~ 0.3 0.3 0.3 0.02 12 force %player%"
    play sound "entity.firework_rocket.launch" with volume 0.5 and pitch 1.4 to player
    send action bar "&dAlas del Vacio: recargando" to player

# Revoca tambien un vuelo ya iniciado al cerrar el acceso/cambiar de mundo/item.
every 5 ticks:
    loop all players:
        if loop-player is gliding:
            if np_identify(loop-player) is true:
                if np_permitido(loop-player) is false:
                    set gliding state of loop-player to false
        set {{_u}} to uuid of loop-player
        if {{-np.uso::%{{_u}}%}} is set:
            if difference between now and {{-np.uso::%{{_u}}%}} >= 4 seconds:
                delete {{-np.uso::%{{_u}}%}}
                if np_permitido(loop-player) is true:
                    if np_identify(loop-player) is true:
                        send action bar "&dAlas del Vacio: listas" to loop-player

on quit:
    delete {{-np.uso::%uuid of player%}}
'''
