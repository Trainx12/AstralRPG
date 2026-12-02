"""Tier por copia para renacidos. Estado compartido Skript/datapack/Progression.

La marca se decide antes de teletransportar. Se conserva hasta vaciar la copia;
una entrada tardia solo afecta a las apariciones siguientes.
"""
from escala import TIER_MAZMORRA, TIER_FIJO, TIER_MAX, VIDA_REF, RENAC_MAZ_TIER
from instancias import bukkit

WORLDS = {**TIER_MAZMORRA, **{w: t for w, t in TIER_FIJO.items() if w.startswith('fosa')}}


def tier_efectivo(base, marcada):
    return min(TIER_MAX, base + (RENAC_MAZ_TIER if marcada else 0))


def habilita(nombre, renacimientos, publico=False):
    return renacimientos >= 1 and (publico or nombre.lower() == 'bytrainx')


def infinita_tier(elegido, marcada):
    real = elegido + (RENAC_MAZ_TIER if marcada else 0)
    return min(10, real), max(0, real - 10)


def mob_roll():
    return [f'execute if dimension minecraft:{w} if score {w} astral.renmaz matches 1 run scoreboard players set #mt astral.tmp {tier_efectivo(t, True)}'
            for w, t in WORLDS.items()]


def properties():
    return '\n'.join(f'{bukkit(w)}={w},{t},{tier_efectivo(t, True)},{VIDA_REF[tier_efectivo(t, True)] / VIDA_REF[t]}'
                     for w, t in WORLDS.items()) + '\n'


def script():
    from infinita import WORLDS as INF
    worlds = list(WORLDS) + INF
    lines = ['# Renacidos: +5 una sola vez. Por defecto solo ByTrainx.',
             'on load:',
             '    execute console command "scoreboard objectives add astral.renmaz dummy"',
             '    set {_publico} to 0',
             '    if {renmaz.publico} is true:', '        set {_publico} to 1',
             '    execute console command "scoreboard players set #publico astral.renmaz %{_publico}%"']
    for dim in worlds:
        lines += [f'    renmaz_marcar("{dim}", {{renmaz.activa::{bukkit(dim)}}} ? false)']
    lines += ['', 'function renmaz_habilita(p: player) :: boolean:',
              '    if astral_renac({_p}) < 1:', '        return false',
              '    if {renmaz.publico} is true:', '        return true',
              '    if name of {_p} is "ByTrainx":', '        return true', '    return false', '',
              'function renmaz_marcar(d: text, activa: boolean):',
              '    set {_w} to {_d}',
              '    if {_d} starts with "santuario_azeroth":',
              '        set {_w} to "world_minecraft_%{_d}%"',
              '    set {renmaz.activa::%{_w}%} to {_activa}',
              '    set {_v} to 0', '    if {_activa} is true:', '        set {_v} to 1',
              '    execute console command "scoreboard players set %{_d}% astral.renmaz %{_v}%"', '',
              'function renmaz_tier(w: text, base: number) :: number:',
              '    if {renmaz.activa::%{_w}%} is true:',
              f'        return min(10, {{_base}} + {RENAC_MAZ_TIER})',
              '    return {_base}', '',
              'command /renmaz [<text>] [<text>]:', '    permission: op', '    trigger:',
              '        if arg-1 is "publico":',
              '            if arg-2 is "si":',
              '                set {renmaz.publico} to true',
              '                execute console command "scoreboard players set #publico astral.renmaz 1"',
              '                send "&5Mazmorras renacidas: publico, grupos con un renacido." to sender',
              '            else if arg-2 is "no":',
              '                set {renmaz.publico} to false',
              '                execute console command "scoreboard players set #publico astral.renmaz 0"',
              '                send "&5Mazmorras renacidas: solo grupos con ByTrainx renacido." to sender',
              '            else:', '                send "&7/renmaz publico si|no" to sender',
              '        else if arg-1 is "prueba":',
              '            set {_p} to "ByTrainx" parsed as player',
              '            set {_n} to arg-2 parsed as integer',
              '            {_p} is set', '            {_n} is set', '            {_n} >= 0',
              '            set {astral.renac::%uuid of {_p}%} to {_n}',
              '            set {-renac::%uuid of {_p}%} to {_n}',
              '            execute console command "scoreboard players set ByTrainx astral.renac %{_n}%"',
              '            send "&5Prueba ByTrainx: renacimientos %{_n}%. Restaurar al terminar." to sender',
              '        else if arg-1 is "ver":',
              '            send "&7Publico: &f%{renmaz.publico} ? false%" to sender']
    for dim in worlds:
        w = bukkit(dim)
        lines += [f'            send "&7{dim}: &f%{{renmaz.activa::{w}}}%" to sender']
    lines += ['        else:', '            send "&7/renmaz publico si|no | /renmaz ver" to sender', '']
    return '\n'.join(lines) + '\n'
