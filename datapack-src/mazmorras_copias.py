"""Entrada a las 6 copias de cada mazmorra, parties y limite de 8 minutos despues del jefe.

- `mazentrar <jugador> <mazmorra>` (consola; lo usan los NPC y /mazmorras): si un companero de party ya
  esta en una copia de esa mazmorra, va ahi; si no, toma la primera copia libre y lleva a los companeros
  de party que esten en el lobby. Sin copias libres: "Mazmorra ocupada".
- `mazfin <mundo>` (consola; lo usa el controlador al ganar): 8 minutos despues, los que sigan en esa
  copia vuelven al spawn y la copia queda libre.
- `/party`: invitar, aceptar, rechazar, salir, echar. Solo en memoria (se borra al reiniciar).

python mazmorras_copias.py -> build/mazmorras/astral_mazmorras_copias.sk
"""
from pathlib import Path

from instancias import COPIES, DUNGEON_WORLDS, copias, bukkit

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'build/mazmorras/astral_mazmorras_copias.sk'
MINUTOS_FIN = 8
PARTY_MAX = 6
LIBRE_TRAS = 15        # segundos que una copia vacia espera antes de recibir otro grupo (reinicio de salas)


def dungeons():
    from viajes_mazmorras import destinations
    out = []
    for d in destinations():
        if not d.get('enabled', False):
            continue
        room = d['rooms'][0]
        x, y, z = room['llegada']
        out.append(dict(key=d['key'], name=d['name'], dims=copias(DUNGEON_WORLDS[d['key']]),
                        arrival=(x, y, z, room.get('yaw', 0))))
    # Fosa del Crustaceo (oceano_fosa.py): 3 copias, entrada escondida en el Oceano Astral (no esta en /mazmorras).
    import oceano_fosa
    out.append(dict(key='fosa', name=oceano_fosa.NOMBRE, dims=list(oceano_fosa.WORLDS), arrival=oceano_fosa.LLEGADA))
    # Nave del Vacio (nave.py): 3 copias; la vista desde afuera y las salas las maneja AstralNave.
    import nave
    out.append(dict(key='nave', name=nave.NOMBRE, dims=list(nave.WORLDS), arrival=nave.llegada()))
    return out


def requisitos():
    """28/11/2026: nadie entra (ni llevado por la party) sin haber ganado la mazmorra anterior.
    Mismo permiso que las expediciones (astral.completada.<anterior>); los OP pasan."""
    from viajes_mazmorras import PROGRESO, completada, destinations
    names = {d['key']: d['name'] for d in destinations()}
    L = []
    for i, key in enumerate(PROGRESO[1:], 1):
        prev = PROGRESO[i - 1]
        L += [f'    if {{_key}} is "{key}":',
              f'        set {{_req}} to "{completada(prev)}"',
              f'        set {{_reqn}} to "{names[prev]}"']
    L += ['    if {_req} is set:',
          '        if {_p} does not have permission {_req}:',
          '            send "&cPrimero termina la mazmorra &f%{_reqn}%&c." to {_p}',
          '            stop']
    return L


def revision_party():
    """28/11/2026 (pedido del dueno): la party entra completa o no entra nadie.
    - Alguien sin la mazmorra anterior ganada: cartel a los que estan en el lobby y en el chat quien y cual le falta.
    - Alguien fuera del lobby (Survival u otro mundo): tampoco entra el lider; al de afuera le llega
      "Intento de inicio de mazmorra"."""
    cartel = ('send title "&c&lMazmorra bloqueada" with subtitle "&fAlguien no cumple con lo necesario para esta mazmorra" '
              'to {_aca::*} for 4 seconds with fadein 5 ticks and fadeout 10 ticks')
    return [
        '        # Revision de la party (28/11/2026): entran todos o ninguno.',
        '        loop {_m::*}:',
        '            if loop-value is {_p}:',
        '                add loop-value to {_aca::*}',
        '            else if name of world of loop-value is "lobby" or name of world of {_p}:',
        '                add loop-value to {_aca::*}',
        '            else:',
        '                add loop-value to {_lejos::*}',
        '            if {_req} is set:',
        '                if loop-value does not have permission {_req}:',
        '                    add loop-value to {_falta::*}',
        '        if {_falta::*} is set:',
        '            ' + cartel,
        '            loop {_falta::*}:',
        '                send "&e%name of loop-value% &cno cumple con lo necesario: &ftiene que vencer &e%{_reqn}% &fantes de entrar a &e%{_nombre}%&f." to {_aca::*}',
        '            stop',
        '        if {_lejos::*} is set:',
        '            ' + cartel,
        '            loop {_lejos::*}:',
        '                send "&e%name of loop-value% &cno esta en el lobby y no se puede comenzar la mazmorra. &fQue vuelva al lobby o sacalo de la party para iniciar." to {_aca::*}',
        '            send title "&e&lIntento de inicio de mazmorra" with subtitle "&fTu party quiere entrar a %{_nombre}%" to {_lejos::*} for 4 seconds with fadein 5 ticks and fadeout 10 ticks',
        '            send "&eTus companeros de party quieren iniciar &f%{_nombre}%&e, pero no pueden mientras estes en el Survival (fuera del lobby). &fVolve al lobby con &a/spawn &fo sali de la party con &c/party salir&f." to {_lejos::*}',
        '            stop',
    ]


def all_worlds():
    return [bukkit(dim) for d in dungeons() for dim in d['dims']]


def noche_worlds():
    """Mazmorras siempre de noche (pedido 13/11/2026): todas las copias y la Infinita.
    La Fosa queda afuera: es bajo el agua y de noche no se ve nada."""
    from infinita import WORLDS as INFINITA
    pares = [(dim, bukkit(dim)) for d in dungeons() if d['key'] != 'fosa' for dim in d['dims']]
    return pares + [(w, w) for w in INFINITA]


def noche():
    """Skript: medianoche fija. La regla se pone al cargar (y cuando se carga una copia); la hora se repasa cada minuto."""
    L = ['# Mazmorras siempre de noche (sin avance del tiempo). Comandos de consola sin spam: log_admin_commands false.',
         'function maz_noche(reglas: boolean):']
    for dim, name in noche_worlds():
        L += [f'    set {{_w}} to world("{name}")',
              '    if {_w} is set:',
              '        if {_reglas} is true:',
              f'            execute console command "execute in minecraft:{dim} run gamerule minecraft:advance_time false"',
              '        if time in {_w} is not 0:00:',
              '            set time in {_w} to 0:00']
    L += ['', 'on load:', '    wait 5 seconds', '    maz_noche(true)', '',
          'on world load:', '    wait 1 second', '    maz_noche(true)', '',
          'every 1 minute:', '    maz_noche(false)', '']
    return L


# Limpieza (15/11/2026): lo que quedo tirado de la pelea anterior (items, flechas, tridentes, experiencia).
# distance=0.. limita el kill a la dimension de esa copia.
LIMPIAR = ('item', 'arrow', 'spectral_arrow', 'trident', 'experience_orb')


def limpiar(dim_expr, indent):
    return [f'{indent}execute console command "execute in minecraft:{dim_expr} run minecraft:kill @e[type=minecraft:{t},distance=0..]"'
            for t in LIMPIAR]


def carga_santuario():
    from mundos_cargados import areas_mazmorras, ticket_commands
    L = ['# Tickets propios de cada copia; no descarga mundos.',
         'function maz_carga(d: text, cargar: boolean):']
    for dim, areas in areas_mazmorras().items():
        L += [f'    if {{_d}} is "{dim}":',
              '        if {_cargar} is true:',
              *ticket_commands(dim, areas, 'add', '            '),
              '        else:',
              *ticket_commands(dim, areas, 'remove', '            ')]
    L += ['', 'on load:',
          '    delete {-maz.reserva::*}',
          '    delete {-maz.entrando::*}',
          '    delete {-maz.limpiando::*}',
          '    delete {-maz.vacia::*}',
          '', 'function maz_soltar(d: text, w: world):',
          '    # RESET de Mythic: 200 ticks. Espera en ticks, tambien bajo lag.',
          '    set {-maz.limpiando::%name of {_w}%} to true',
          '    maz_carga({_d}, true)',
          '    wait 15 seconds',
          '    if maz_jugadores({_w}) is 0:',
          '        if {-maz.reserva::%name of {_w}%} is not set:',
          '            maz_carga({_d}, false)',
          '    delete {-maz.limpiando::%name of {_w}%}', '']
    return L


def script(minutos=MINUTOS_FIN):
    MINUTOS_FIN = minutos  # la prueba local usa 1 minuto
    L = [f'# Generado por mazmorras_copias.py: {COPIES} copias por mazmorra, parties y {MINUTOS_FIN} minutos tras el jefe.',
         '# Variables {-...}: solo memoria. Se borran al reiniciar (nadie queda adentro tras un reinicio).',
         '',
         'function party_miembros(p: player) :: players:',
         '    set {_l} to {-party.lider::%uuid of {_p}%}',
         '    if {_l} is not set:',
         '        return {_p}',
         '    return {-party.miembros::%{_l}%::*}',
         '',
         'function party_avisar(l: text, m: text):',
         '    loop {-party.miembros::%{_l}%::*}:',
         '        send "&d[Party] &f%{_m}%" to loop-value',
         '',
         'function party_sacar(p: player):',
         '    set {_l} to {-party.lider::%uuid of {_p}%}',
         '    if {_l} is not set:',
         '        stop',
         '    if {_l} is "%uuid of {_p}%":',
         '        party_avisar({_l}, "%name of {_p}% disolvio la party.")',
         '        loop {-party.miembros::%{_l}%::*}:',
         '            delete {-party.lider::%uuid of loop-value%}',
         '        delete {-party.miembros::%{_l}%::*}',
         '        stop',
         '    delete {-party.miembros::%{_l}%::%uuid of {_p}%}',
         '    delete {-party.lider::%uuid of {_p}%}',
         '    party_avisar({_l}, "%name of {_p}% salio de la party.")',
         '    send "&dSaliste de la party." to {_p}',
         '',
         'command /party [<text>] [<text>]:',
         '    aliases: grupo',
         '    executable by: players',
         '    description: Grupo para entrar juntos a las mazmorras.',
         '    trigger:',
         '        set {_l} to {-party.lider::%uuid of player%}',
         '        if arg-1 is not set:',
         '            if {_l} is not set:',
         f'                send "&dParty: &fno estas en ninguna. &7/party invitar <jugador> (hasta {PARTY_MAX})." to player',
         '                stop',
         '            loop {-party.miembros::%{_l}%::*}:',
         '                add name of loop-value to {_n::*}',
         '            send "&dParty (%size of {_n::*}%): &f%{_n::*}%" to player',
         '            send "&7Entran juntos a la misma mazmorra. /party salir para dejarla." to player',
         '            stop',
         '        if arg-1 is "invitar":',
         '            set {_t} to arg-2 parsed as player',
         '            if {_t} is not set:',
         '                send "&cEse jugador no esta conectado. Uso: /party invitar <jugador>" to player',
         '                stop',
         '            if {_t} is player:',
         '                send "&cNo podes invitarte a vos mismo." to player',
         '                stop',
         '            if {-party.lider::%uuid of {_t}%} is set:',
         '                send "&c%name of {_t}% ya esta en una party." to player',
         '                stop',
         '            if {_l} is not set:',
         '                set {_l} to "%uuid of player%"',
         '                set {-party.lider::%uuid of player%} to {_l}',
         '                set {-party.miembros::%{_l}%::%uuid of player%} to player',
         '            if {_l} is not "%uuid of player%":',
         '                send "&cSolo el lider de la party puede invitar." to player',
         '                stop',
         f'            if size of {{-party.miembros::%{{_l}}%::*}} >= {PARTY_MAX}:',
         f'                send "&cLa party esta llena (maximo {PARTY_MAX})." to player',
         '                stop',
         '            set {-party.inv::%uuid of {_t}%} to {_l}',
         '            set {-party.invt::%uuid of {_t}%} to now',
         '            send "&dInvitaste a &f%name of {_t}%&d. Tiene 60 segundos para aceptar." to player',
         '            send "&d%name of player% te invito a su party. &fEscribi &a/party aceptar &fo &c/party rechazar&f." to {_t}',
         '            stop',
         '        if arg-1 is "aceptar":',
         '            set {_i} to {-party.inv::%uuid of player%}',
         '            if {_i} is not set:',
         '                send "&cNo tenes invitaciones." to player',
         '                stop',
         '            delete {-party.inv::%uuid of player%}',
         '            if difference between {-party.invt::%uuid of player%} and now > 60 seconds:',
         '                send "&cLa invitacion vencio. Pedi otra." to player',
         '                stop',
         '            if {-party.lider::%{_i}%} is not set:',
         '                send "&cEsa party ya no existe." to player',
         '                stop',
         '            if {_l} is set:',
         '                party_sacar(player)',
         f'            if size of {{-party.miembros::%{{_i}}%::*}} >= {PARTY_MAX}:',
         '                send "&cLa party se lleno." to player',
         '                stop',
         '            set {-party.lider::%uuid of player%} to {_i}',
         '            set {-party.miembros::%{_i}%::%uuid of player%} to player',
         '            party_avisar({_i}, "%name of player% se unio a la party.")',
         '            stop',
         '        if arg-1 is "rechazar":',
         '            delete {-party.inv::%uuid of player%}',
         '            send "&7Invitacion rechazada." to player',
         '            stop',
         '        if arg-1 is "salir":',
         '            if {_l} is not set:',
         '                send "&cNo estas en una party." to player',
         '                stop',
         '            party_sacar(player)',
         '            stop',
         '        if arg-1 is "echar":',
         '            if {_l} is not "%uuid of player%":',
         '                send "&cSolo el lider puede echar." to player',
         '                stop',
         '            set {_t} to arg-2 parsed as player',
         '            if {_t} is not set:',
         '                send "&cUso: /party echar <jugador>" to player',
         '                stop',
         '            if {-party.lider::%uuid of {_t}%} is not {_l}:',
         '                send "&cEse jugador no esta en tu party." to player',
         '                stop',
         '            if {_t} is player:',
         '                stop',
         '            party_sacar({_t})',
         '            send "&cTe echaron de la party." to {_t}',
         '            stop',
         '        send "&dParty: &f/party invitar <jugador>, aceptar, rechazar, salir, echar <jugador>" to player',
         '',
         'on quit:',
         '    party_sacar(player)',
         '    delete {-party.inv::%uuid of player%}',
         '',
         'function maz_jugadores(w: world) :: number:',
         '    return size of all players in {_w}',
         '',
         *carga_santuario(),
         'function maz_entrar(p: player, key: text):',
         '    if {-maz.entrando::%uuid of {_p}%} is set:',
         '        stop']
    for d in dungeons():
        x, y, z, yaw = d['arrival']
        L += [f'    if {{_key}} is "{d["key"]}":',
              f'        set {{_nombre}} to "{d["name"]}"',
              f'        set {{_tp}} to "{x} {y} {z} {yaw} 0"']
        for n, dim in enumerate(d['dims'], 1):
            L += [f'        set {{_dim::{n}}} to "{dim}"', f'        set {{_mundo::{n}}} to "{bukkit(dim)}"']
    L += ['    if {_nombre} is not set:',
          '        stop',
          *requisitos(),
          '    # 1) Si un companero de party ya esta adentro, va a su copia.',
          '    set {_m::*} to party_miembros({_p})',
          '    set {_elegida} to 0',
          f'    loop {COPIES} times:',
          '        set {_w} to world({_mundo::%loop-number%})',
          '        if {_w} is set:',
          '            loop {_m::*}:',
          '                loop-value-2 is not {_p}',
          '                world of loop-value-2 is {_w}',
          '                set {_elegida} to loop-number',
          '        if {_elegida} > 0:',
          '            exit loop',
          '    if {_elegida} > 0:',
          '        set {_grupo::*} to {_p}',
          '    else:',
          '        set {_nueva} to true',
          *revision_party(),
          '        # 2) Primera copia vacia (y vacia hace un rato, para que se reinicien las salas).',
          f'        loop {COPIES} times:',
          '            set {_w} to world({_mundo::%loop-number%})',
          '            if {_w} is set:',
          '                if {-maz.reserva::%{_mundo::%loop-number%}%} is set:',
          '                    continue',
          '                if {-maz.limpiando::%{_mundo::%loop-number%}%} is set:',
          '                    continue',
          '                if maz_jugadores({_w}) is 0:',
          '                    if {-maz.vacia::%{_mundo::%loop-number%}%} is set:',
          f'                        if difference between {{-maz.vacia::%{{_mundo::%loop-number%}}%}} and now >= {LIBRE_TRAS} seconds:',
          '                            set {_elegida} to loop-number',
          '                            exit loop',
          '        if {_elegida} is 0:',
          '            send "&cMazmorra ocupada: &flas %size of {_dim::*}% copias de %{_nombre}% estan en uso. &7Proba en unos minutos." to {_p}',
          '            stop',
          '        # La party entra junta: los companeros que esten en el lobby.',
          '        loop {_m::*}:',
          '            if loop-value is {_p}:',
          '                add loop-value to {_grupo::*}',
          '            else if name of world of loop-value is "lobby" or name of world of {_p}:',
          '                add loop-value to {_grupo::*}',
          '    set {_d} to {_dim::%{_elegida}%}',
          '    set {_wn} to {_mundo::%{_elegida}%}',
          '    set {-maz.reserva::%{_wn}%} to true',
          '    loop {_grupo::*}:',
          '        set {_origen::%uuid of loop-value%} to world of loop-value',
          '        set {-maz.entrando::%uuid of loop-value%} to true',
          '    maz_carga({_d}, true)',
          '    wait 2 seconds',
          '    loop {_grupo::*}:',
          '        delete {-maz.entrando::%uuid of loop-value%}',
          '        if loop-value is not online:',
          '            set {_cancelar} to true',
          '        if world of loop-value is not {_origen::%uuid of loop-value%}:',
          '            set {_cancelar} to true',
          '    if {_cancelar} is true:',
          '        delete {-maz.reserva::%{_wn}%}',
          '        delete {-maz.vacia::%{_wn}%}',
          '        stop',
          '    if {_nueva} is true:',
          '        renmaz_marcar({_d}, false)',
          '    loop {_grupo::*}:',
          '        if renmaz_habilita(loop-value) is true:',
          '            renmaz_marcar({_d}, true)',
          '            renmaz_capturar({_d}, loop-value)',
          # 08/12 (dueno): la Nave toma el mayor tier de skill del grupo para todos (piso T5), no solo renacidos.
          '    if {_d} starts with "nave":',
          '        loop {_grupo::*}:',
          '            execute console command "renmazskill %name of loop-value% %{_d}%"',
          '    if {_nueva} is true:',
          '        delete {-maz.fin::%{_mundo::%{_elegida}%}%}',
          '        delete {-maz.aviso::%{_mundo::%{_elegida}%}%}',
          '        # Puntaje (mazmorras_puntaje.py): el reloj y las muertes empiezan con la party nueva.',
          '        execute console command "mazpuntaje inicio %{_mundo::%{_elegida}%}%"',
          '        execute console command "astralpartyinternal fresh %{_mundo::%{_elegida}%}%"',
          *[f'        if {{_key}} is "{key}":\n            execute console command "execute in minecraft:%{{_d}}% run function astral:tanda2/{key}/fresh"' for key in ('mina','bosque','tumba','cumbre','forja')],
          *limpiar('%{_d}%', '        '),
          '    delete {-maz.vacia::%{_mundo::%{_elegida}%}%}',
          '    loop {_grupo::*}:',
          '        if {renmaz.activa::%{_wn}%} is true:',
          '            send "&5Mazmorra renacida: &ftier %renmaz_tier({_wn}, {-renmaz.base::%{_wn}%})%" to loop-value',
          '        send "&8[&7%{_nombre}%&8] &7Entrando a la copia &f%{_elegida}%&7... &8(Para salir: /spawn)" to loop-value',
          '        execute console command "execute in minecraft:%{_d}% run minecraft:tp %uuid of loop-value% %{_tp}%"',
          '    delete {-maz.reserva::%{_wn}%}',
          '    # Copia nueva para el grupo: se borra lo que quedo tirado cerca de la llegada (las salas se limpian al vaciarse).',
          '    if {_grupo::*} is set:',
          '        wait 2 seconds',
          '        loop {_grupo::*}:',
          '            execute console command "astralencuentro entrada %uuid of loop-value%"',
          *limpiar('%{_d}%', '        '),
          '',
          'command /mazentrar <player> <text>:',
          '    executable by: console',
          '    trigger:',
          '        maz_entrar(arg-1, arg-2)',
          '',
          'command /mazfin <text>:',
          '    executable by: console',
          '    trigger:',
          '        if {-maz.fin::%arg-1%} is set:',
          '            stop',
          '        set {-maz.fin::%arg-1%} to now',
          '        execute console command "mazpuntaje fin %arg-1%"',
          '        set {_w} to world(arg-1)',
          '        if {_w} is set:',
          '            loop all players:',
          '                world of loop-player is {_w}',
          f'                send "&6Ganaron! &fTienen {MINUTOS_FIN} minutos para abrir el cofre. Despues vuelven al spawn." to loop-player',
          # 15/11/2026: el cartel grande de la Fosa ("Fosa conquistada") en todas las mazmorras.
          '                play sound "ui.toast.challenge_complete" with volume 1 to loop-player',
          '',
          'function maz_nombre(w: text) :: text:',
          *[l for d in dungeons() for l in (f'    if {{_w}} is ' + ' or '.join(f'"{bukkit(dim)}"' for dim in d['dims']) + ':',
                                            f'        return "{d["name"]}"')],
          '    return "Mazmorra"',
          '',
          '']
    L += noche()
    L += ['every 5 seconds:']
    for name in all_worlds():
        L += [f'    set {{_w}} to world("{name}")',
              f'    if {{-maz.reserva::{name}}} is set:',
              '        delete {_w}',
              '    if {_w} is set:',
              '        if maz_jugadores({_w}) is 0:',
              f'            if {{-maz.vacia::{name}}} is not set:',
              f'                set {{-maz.vacia::{name}}} to now',
              f'                renmaz_marcar("{name.removeprefix("world_minecraft_")}", false)',
              f'                maz_soltar("{name.removeprefix("world_minecraft_")}", {{_w}})',
              '                # recien vacia: las salas siguen cargadas, se borra lo que quedo de la pelea',
              *limpiar(name.removeprefix('world_minecraft_'), '                '),
              f'            delete {{-maz.fin::{name}}}',
              f'            delete {{-maz.aviso::{name}}}',
              '        else:',
              f'            if {{-maz.vacia::{name}}} is set:',
              f'                maz_carga("{name.removeprefix("world_minecraft_")}", true)',
              f'            delete {{-maz.vacia::{name}}}',
              f'            if {{-maz.fin::{name}}} is set:',
              f'                set {{_t}} to difference between {{-maz.fin::{name}}} and now',
              f'                if {{_t}} >= {MINUTOS_FIN} minutes:',
              '                    loop all players:',
              '                        world of loop-player is {_w}',
              '                        send "&eSe termino el tiempo en la mazmorra: volviste al spawn." to loop-player',
              '                        execute console command "spawn %name of loop-player%"',
              f'                    delete {{-maz.fin::{name}}}',
              f'                    delete {{-maz.aviso::{name}}}',
              f'                else if {{_t}} >= {MINUTOS_FIN - 1} minutes:',
              f'                    if {{-maz.aviso::{name}}} is not set:',
              f'                        set {{-maz.aviso::{name}}} to true',
              '                        loop all players:',
              '                            world of loop-player is {_w}',
              '                            send "&eQueda 1 minuto: despues volves al spawn." to loop-player']
    from party import bridge
    from renacer_mazmorras import script as renmaz_script, WORLDS, COPY_SKILL_WORLDS
    bases = ['on load:'] + [f'    set {{-renmaz.base::{bukkit(w)}}} to {t}' for w, t in {**WORLDS, **COPY_SKILL_WORLDS}.items()]
    return renmaz_script() + '\n'.join(bases) + '\n\n' + bridge('\n'.join(L) + '\n')


def generate():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(script(), encoding='utf8')
    return OUT


if __name__ == '__main__':
    print(generate())
