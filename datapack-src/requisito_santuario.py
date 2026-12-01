"""Santuario vencido para forjar equipo tier 6+ (01/12/2026, pedido del dueno).

La Forja es del datapack (build.py, forge/sin_sant y altar/sin_sant) y no puede leer permisos de LuckPerms.
Este script copia el permiso `astral.completada.santuario` (lo da MythicMobs al ganar el Santuario,
mobs/mazmorra.py) a la marca `astral.santuario = 1`, que si lee la Forja.

Los OP no se marcan solos (tienen todos los permisos): `/reqsant dar <jugador>`.
Regla del dueno: el requisito solo frena a ByTrainx hasta `/reqsant publico`.

    python requisito_santuario.py  ->  build/gameplay/astral_req_santuario.sk  (plugins/Skript/scripts/)
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PERMISO = 'astral.completada.santuario'


def script():
    return f'''# Generado por datapack-src/requisito_santuario.py: no editar a mano.
# Marca astral.santuario = 1 a quien vencio el Santuario (la Forja del datapack pide la marca para tier 6+).

on load:
    execute console command "scoreboard objectives add astral.santuario dummy"
    execute console command "scoreboard objectives add astral.reqsant dummy"

function astral_reqsant_marcar(p: player):
    {{_p}} is online
    {{_p}} is not op
    {{astral.reqsant.ok::%uuid of {{_p}}%}} is not set
    {{_p}} has permission "{PERMISO}"
    set {{astral.reqsant.ok::%uuid of {{_p}}%}} to true
    execute console command "scoreboard players set %name of {{_p}}% astral.santuario 1"

on join:
    wait 2 seconds
    astral_reqsant_marcar(player)

# Al ganar el Santuario MythicMobs da el permiso: se marca en menos de 20 s.
every 20 seconds:
    loop all players:
        astral_reqsant_marcar(loop-player)

command /reqsant [<text>] [<offline player>]:
    permission: op
    trigger:
        if arg-1 is "publico":
            execute console command "scoreboard players set #pub astral.reqsant 1"
            send "&aSantuario para forjar tier 6: ahora vale para todos." to sender
        else if arg-1 is "privado":
            execute console command "scoreboard players set #pub astral.reqsant 0"
            send "&eSantuario para forjar tier 6: solo ByTrainx." to sender
        else if arg-1 is "dar":
            arg-2 is set
            set {{astral.reqsant.ok::%uuid of arg-2%}} to true
            execute console command "scoreboard players set %name of arg-2% astral.santuario 1"
            send "&a%name of arg-2% ya puede forjar tier 6." to sender
        else if arg-1 is "quitar":
            arg-2 is set
            # Queda anotado para que no se vuelva a marcar solo.
            set {{astral.reqsant.ok::%uuid of arg-2%}} to false
            execute console command "scoreboard players reset %name of arg-2% astral.santuario"
            send "&e%name of arg-2% ya no puede forjar tier 6 (hasta /reqsant dar)." to sender
        else:
            send "&7/reqsant publico | privado | dar <jugador> | quitar <jugador>" to sender
'''


if __name__ == '__main__':
    out = ROOT.parent / 'build/gameplay/astral_req_santuario.sk'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(script(), encoding='utf-8', newline='\n')
    print(out)
