"""Mazmorra Infinita (pedido del dueno 12/11/2026): practicar y farmear contra el tier elegido.

- /infinita: ventana para elegir tier (1..10 y X+; VI-X en una segunda ventana) y otra para la velocidad de aparicion
  (Facil, Normal, Dificil, Pesadilla). La party entra junta; 6 copias para varios grupos.
- 20 minutos en el tier elegido; despues +1 tier cada 10 minutos (5 minutos antes avisa:
  "Te veo muy tranquilo, creo que podes dar mas pelea"). En 5+ sigue subiendo: +25% vida y dano.
- Mobs vanilla con el tier del datapack (mob/tN): dano, XP y nombre como el resto del juego.
  Creepers (algunos nucleares) sin romper bloques ni lastimar a otros mobs. Todos atacan al jugador.
- Mapa: doubledungeonspawn.schem (privado), pegado igual en las 6 salas (ver bloque MAPA).

python infinita.py -> build/infinita/astral_infinita.sk y build/infinita/comandos.txt
El datapack (inf/apply/*) lo agrega build.py con generate(files).
"""
from pathlib import Path
import math

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'build/infinita'
COPIES = 6
WORLDS = ['infinita'] + [f'infinita_{n}' for n in range(2, COPIES + 1)]

# ===================== MAPA (UNICO LUGAR) =====================================================
# doubledungeonspawn.schem (del dueno, de terceros: solo en .local/infinita-mapa, nunca al repo).
# Cupula redonda: piso a y=62 (pies en 63), pedestal en el centro y antorchas de alma flotando
# (se conservan: WorldEdit pega sin fisica). Se pega con su origen en PASTE_ORIGIN
# (tools/pegar_infinita.py) y se suben las mismas regiones a las 6 salas.
SCHEM = '.local/infinita-mapa/doubledungeonspawn.schem'
PASTE_ORIGIN = (0, 64, 0)
REGIONS = ('r.-1.-1.mca', 'r.-1.0.mca', 'r.0.-1.mca', 'r.0.0.mca')
ARRIVAL = (0.5, 63, 8.5, 180)   # al sur del pedestal, mirando al centro
# Piso comprobado (2 de aire arriba y piso alrededor), en circulo a 24-30 bloques del centro.
SPAWN_POINTS = [(24.5, 63, 0.5), (26.5, 63, 15.5), (15.5, 63, 26.5), (0.5, 63, 30.5), (-14.5, 63, 26.5),
                (-25.5, 63, 15.5), (-27.5, 63, 0.5), (-25.5, 63, -14.5), (-14.5, 63, -25.5), (0.5, 63, -29.5),
                (15.5, 63, -25.5), (26.5, 63, -14.5)]
# ===============================================================================================

TIERS = [(1, 'Tier I', 'LIME_DYE'), (2, 'Tier II', 'GREEN_DYE'), (3, 'Tier III', 'YELLOW_DYE'),
         (4, 'Tier IV', 'ORANGE_DYE'), (5, 'Tier V', 'RED_DYE'),
         # Tiers 6-10 (14/11/2026): segunda ventana. X+ (11) sigue subiendo +25% vida y dano.
         (6, 'Tier VI', 'PINK_DYE'), (7, 'Tier VII', 'CYAN_DYE'), (8, 'Tier VIII', 'RED_DYE'),
         (9, 'Tier IX', 'WHITE_DYE'), (10, 'Tier X', 'PURPLE_DYE'), (11, 'Tier X+', 'NETHER_STAR')]
TIER_PLUS = TIERS[-1][0]   # 11 = Tier X+
# (id, nombre, material, segundos entre apariciones)
SPEEDS = [(1, 'Facil', 'LIME_WOOL', 4), (2, 'Normal', 'YELLOW_WOOL', 3), (3, 'Dificil', 'ORANGE_WOOL', 2),
          (4, 'Pesadilla', 'RED_WOOL', 1)]
PRIMERA_SUBIDA = 20 * 60
CADA_SUBIDA = 10 * 60
AVISO = 5 * 60
MENSAJE_AVISO = 'Te veo muy tranquilo, creo que podes dar mas pelea'
EXTRA_5MAS = 0.25           # +25% vida y dano por cada subida dentro de 5+
TOPE_VIVOS = (10, 8)        # mobs vivos maximos: 10 + 8 por jugador
# (summon, peso, NBT extra)
# summon no equipa armas: se las damos. SNBT con comillas simples (en Skript la comilla doble se duplica).
def _arma(item):
    return ",equipment:{mainhand:{id:'minecraft:" + item + "',count:1}}"


MOBS = [('zombie', 3, ''), ('husk', 1, ''), ('drowned', 1, _arma('trident')), ('zombie_villager', 1, ''),
        ('skeleton', 2, _arma('bow')), ('stray', 1, _arma('bow')), ('bogged', 1, _arma('bow')),
        ('wither_skeleton', 1, _arma('stone_sword')), ('spider', 2, ''), ('cave_spider', 1, ''), ('creeper', 2, ''),
        ('creeper', 1, ",powered:1b,ExplosionRadius:6b,CustomName:'Creeper Nuclear',CustomNameVisible:1b"),
        ('witch', 1, ''), ('pillager', 1, _arma('crossbow')), ('vindicator', 1, _arma('iron_axe')), ('enderman', 1, '')]


def generate(files):
    """Funciones del datapack: aplicar el tier elegido (y el extra de 5+) a cada mob nuevo."""
    def fn(path, lines):
        files[f'data/astral/function/{path}.mcfunction'] = '\n'.join(lines) + '\n'
    for t in range(1, TIER_PLUS):
        # mob/nombre arma el cartel [Tn] con #mt: sin esto mostraba el tier del ultimo mob de otro mundo.
        fn(f'inf/apply/t{t}', ['tag @s add astral.seen', f'scoreboard players set #mt astral.tmp {t}', f'function astral:mob/t{t}',
                               f'scoreboard players set @s astral.mt {t}', 'function astral:inf/plus',
                               'data modify entity @s Health set value 1.0E30f', 'function astral:mob/nombre',
                               'tag @s remove inf.nuevo'])
    plus = []
    for k in range(1, 41):
        f = round(EXTRA_5MAS * k, 3)
        plus += [f'execute if score #inf_plus astral.tmp matches {k} run attribute @s minecraft:max_health modifier add astral:infinita {f} add_multiplied_total',
                 f'execute if score #inf_plus astral.tmp matches {k} run attribute @s minecraft:attack_damage modifier add astral:infinita {f} add_multiplied_total']
    fn('inf/plus', plus)


def menu_button():
    """Boton en /mazmorras (casilla 47, fila de abajo)."""
    return dict(material='SPAWNER', slot=47, display_name='&5&lMazmorra Infinita',
                lore=['&7Elegi tu tier y la velocidad de los mobs.', '&7Cada 10 minutos sube la dificultad.',
                      '&7Entra con tu party. 6 salas para varios grupos.'],
                click_commands=['[close]', '[player] infinita<delay=3>'])


def script(primera=None, cada=None, aviso=None):
    # La prueba local acorta los tiempos (segundos); el server usa 20/10/5 minutos.
    PRIMERA_SUBIDA = primera or globals()['PRIMERA_SUBIDA']
    CADA_SUBIDA = cada or globals()['CADA_SUBIDA']
    AVISO = aviso or globals()['AVISO']
    W = ' or '.join(f'"{w}"' for w in WORLDS)
    weights = [m for m in MOBS for _ in range(m[1])]
    L = ['# Generado por infinita.py: Mazmorra Infinita (6 copias, tier, velocidad, subida cada 10 min).',
         '# Variables {-...}: solo memoria. Usa party_miembros() de astral_mazmorras_copias.sk.',
         '',
         'on load:',
         '    delete {-inf.entrando::*}',
         '    delete {-inf.cargando::*}',
         *[f'    execute console command "scoreboard objectives add {o} dummy"' for o in ('inf.tier', 'inf.plus', 'inf.min', 'inf.seg', 'inf.kills', 'astral.infprev')],
         '    wait 5 seconds',
         *[f'    set {{_w}} to world("{w}")\n    if {{_w}} is set:\n'
           f'        if {{-inf.cargando::{w}}} is not set:\n'
           f'            if size of all players in {{_w}} is 0:\n                inf_limpiar("{w}")' for w in WORLDS],
         '',
         'function inf_mundo(w: world) :: boolean:',
         f'    if name of {{_w}} is {W}:',
         '        return true',
         '    return false',
         '',
         'function inf_tier_real(n: text) :: text:',
         '    set {_t} to {-inf.tier::%{_n}%} + ({-inf.plus::%{_n}%} ? 0)',
         '    if {_t} > 10:',
         '        return "Tier X+ (+%{_t} - 10% de X+)"',
         '    return inf_nombre_tier({_t})',
         '',
         'function inf_jugadores(w: world) :: number:',
         '    set {_c} to 0',
         '    loop all players:',
         '        world of loop-player is {_w}',
         '        gamemode of loop-player is survival or adventure',
         '        add 1 to {_c}',
         '    return {_c}',
         '',
         'function inf_nombre_tier(t: number) :: text:',
         *[f'    if {{_t}} is {t}:\n        return "{n}"' for t, n, _ in TIERS],
         f'    return "{TIERS[-1][1]}"',
         '',
         '# Ventanas ilustradas de DeluxeMenus (infinita_ui.py): infinita_tier -> infinita_vel.',
         '# Al hacer clic, la consola ejecuta infelegir <jugador> tier|vel <n>.',
         'command /infinita:',
         '    executable by: players',
         '    description: Mazmorra Infinita: elegi tier y velocidad.',
         '    trigger:',
         '        delete {-inf.elige.tier::%uuid of player%}',
         '        remove "astral.rmpreview" from scoreboard tags of player',
         '        execute console command "scoreboard players set %name of player% astral.infprev 0"',
         '        set {_grupo::*} to party_miembros(player)',
         '        loop {_grupo::*}:',
         '            if renmaz_habilita(loop-value) is true:',
         '                add "astral.rmpreview" to scoreboard tags of player',
         '                execute console command "scoreboard players set %name of player% astral.infprev 1"',
         '        execute console command "dm open infinita_tier %name of player%"',
         '',
         'command /infelegir <player> <text> <number>:',
         '    executable by: console',
         '    trigger:',
         '        if arg-2 is "tier":',
         f'            if arg-3 is between 1 and {len(TIERS)}:',
         '                set {-inf.elige.tier::%uuid of arg-1%} to arg-3',
         '        else if arg-2 is "vel":',
         f'            if arg-3 is between 1 and {len(SPEEDS)}:',
         '                inf_entrar(arg-1, {-inf.elige.tier::%uuid of arg-1%}, arg-3)',
         '',
         'function inf_entrar(p: player, tier: number, vel: number):',
         '    if {-inf.entrando::%uuid of {_p}%} is set:',
         '        stop',
         '    if {_tier} is not set:',
         '        set {_tier} to 1',
         *[f'    set {{_w::{i}}} to "{w}"' for i, w in enumerate(WORLDS, 1)],
         '    set {_m::*} to party_miembros({_p})',
         '    set {_elegida} to 0',
         f'    loop {COPIES} times:',
         '        set {_mundo} to world({_w::%loop-number%})',
         '        if {_mundo} is set:',
         '            loop {_m::*}:',
         '                loop-value-2 is not {_p}',
         '                world of loop-value-2 is {_mundo}',
         '                set {_elegida} to loop-number',
         '        if {_elegida} > 0:',
         '            exit loop',
         '    if {_elegida} > 0:',
         '        set {_grupo::*} to {_p}',
         '    else:',
         f'        loop {COPIES} times:',
         '            set {_mundo} to world({_w::%loop-number%})',
         '            if {_mundo} is set:',
         '                if inf_jugadores({_mundo}) is 0:',
         '                    if {-inf.on::%{_w::%loop-number%}%} is not set:',
         '                        set {_elegida} to loop-number',
         '                        exit loop',
         '        if {_elegida} is 0:',
         f'            send "&cMazmorra ocupada: &flas {COPIES} salas de la Mazmorra Infinita estan en uso. &7Proba en un rato." to {{_p}}',
         '            stop',
         '        loop {_m::*}:',
         '            if loop-value is {_p}:',
         '                add loop-value to {_grupo::*}',
         '            else if name of world of loop-value is "lobby":',
         '                add loop-value to {_grupo::*}',
         '        set {_n} to {_w::%{_elegida}%}',
         '        renmaz_marcar({_n}, false)',
         '        set {-inf.on::%{_n}%} to true',
         '        set {-inf.tier::%{_n}%} to {_tier}',
         '        set {-inf.plus::%{_n}%} to 0',
         '        set {-inf.vel::%{_n}%} to {_vel}',
         # 29/11 (dueno): tier de arranque e id de la partida, para el ranking (rankings.py).
         '        set {-inf.t0::%{_n}%} to {_tier}',
         '        set {-inf.id::%{_n}%} to "%{_n}%-%unix timestamp of now%"',
         '        set {-inf.seg::%{_n}%} to 0',
         f'        set {{-inf.next::%{{_n}}%}} to {PRIMERA_SUBIDA}',
         '        set {-inf.kills::%{_n}%} to 0',
         '        set {-inf.olas::%{_n}%} to 0',
         '        delete {-inf.golems::%{_n}%}',
         '        set {-inf.cd::%{_n}%} to 0',
         '        delete {-inf.avisado::%{_n}%}',
         '    set {_n} to {_w::%{_elegida}%}',
         '    if {-inf.cargando::%{_n}%} is set:',
         '        stop',
         '    set {-inf.cargando::%{_n}%} to true',
         '    loop {_grupo::*}:',
         '        set {-inf.entrando::%uuid of loop-value%} to true',
         '        set {_origen::%uuid of loop-value%} to world of loop-value',
         '    maz_carga({_n}, true)',
         '    wait 2 seconds',
         '    loop {_grupo::*}:',
         '        delete {-inf.entrando::%uuid of loop-value%}',
         '        if loop-value is not online:',
         '            set {_cancelar} to true',
         '        else if world of loop-value is not {_origen::%uuid of loop-value%}:',
         '            set {_cancelar} to true',
         '    if {_cancelar} is true:',
         '        delete {-inf.cargando::%{_n}%}',
         '        if inf_jugadores(world({_n})) is 0:',
         '            inf_limpiar({_n})',
         '        stop',
         '    if {renmaz.activa::%{_n}%} is not true:',
         '        loop {_grupo::*}:',
         '            if renmaz_habilita(loop-value) is true:',
         '                renmaz_marcar({_n}, true)',
         '                set {_real} to {-inf.tier::%{_n}%} + {-inf.plus::%{_n}%} + 5',
         '                set {-inf.tier::%{_n}%} to min(11, {_real})',
         '                set {-inf.plus::%{_n}%} to max(0, {_real} - 11)',
         '                add 5 to {-inf.t0::%{_n}%}',
         '                exit loop',
         '    set {_i} to 0',
         '    loop {_grupo::*}:',
         '        set {_dx} to ceil({_i} / 2) * 2',
         '        if mod({_i}, 2) is 1:',
         '            set {_dx} to -1 * {_dx}',
         '        add 1 to {_i}',
         f'        execute console command "execute in minecraft:%{{_n}}% run minecraft:tp %uuid of loop-value% %{ARRIVAL[0]} + {{_dx}}% {ARRIVAL[1]} {ARRIVAL[2]} {ARRIVAL[3]} 0"',
         '        send "&5[Mazmorra Infinita] &fSala %{_elegida}% - %inf_tier_real({_n})%. &7Para salir: /spawn" to loop-value',
         '        if {renmaz.activa::%{_n}%} is true:',
         '            send "&5Mazmorra renacida: &f%inf_tier_real({_n})%" to loop-value',
         '    delete {-inf.cargando::%{_n}%}',
         '',
         'every 1 second:',
         '    loop {-inf.on::*}:',
         '        set {_n} to loop-index',
         '        if {-inf.cargando::%{_n}%} is set:',
         '            continue',
         '        set {_mundo} to world({_n})',
         '        if {_mundo} is not set:',
         '            delete {-inf.on::%{_n}%}',
         '        else:',
         '            set {_pj} to inf_jugadores({_mundo})',
         '            if {_pj} is 0:',
         '                inf_limpiar({_n})',
         '            else:',
         '                inf_tick({_n}, {_mundo}, {_pj})',
         '',
         'function inf_limpiar(n: text):',
         '    renmaz_marcar({_n}, false)',
         '    execute console command "execute in minecraft:%{_n}% run minecraft:kill @e[tag=inf.mob,distance=0..]"',
         # 15/11/2026: tambien lo que quedo tirado de la partida anterior.
         *[f'    execute console command "execute in minecraft:%{{_n}}% run minecraft:kill @e[type=minecraft:{t},distance=0..]"'
           for t in ('item', 'arrow', 'spectral_arrow', 'trident', 'experience_orb')],
         '    delete {-inf.on::%{_n}%}',
         '    delete {-inf.tier::%{_n}%}',
         '    delete {-inf.plus::%{_n}%}',
         '    delete {-inf.vel::%{_n}%}',
         '    delete {-inf.t0::%{_n}%}',
         '    delete {-inf.id::%{_n}%}',
         '    delete {-inf.seg::%{_n}%}',
         '    delete {-inf.next::%{_n}%}',
         '    delete {-inf.kills::%{_n}%}',
         '    delete {-inf.olas::%{_n}%}',
         '    delete {-inf.golems::%{_n}%}',
         '    delete {-inf.cd::%{_n}%}',
         '    delete {-inf.avisado::%{_n}%}',
         '    maz_carga({_n}, false)',
         '',
         'function inf_tick(n: text, w: world, pj: number):',
         '    add 1 to {-inf.seg::%{_n}%}',
         '    set {_r} to {-inf.next::%{_n}%} - {-inf.seg::%{_n}%}',
         '    # Aviso 5 minutos antes de cada subida.',
         f'    if {{_r}} <= {AVISO}:',
         '        if {-inf.avisado::%{_n}%} is not set:',
         '            set {-inf.avisado::%{_n}%} to true',
         '            loop all players:',
         '                world of loop-player is {_w}',
         f'                send title "&c&lAtencion" with subtitle "&e{MENSAJE_AVISO}" to loop-player for 4 seconds',
         f'                send "&5[Mazmorra Infinita] &e{MENSAJE_AVISO}. &7En 5 minutos sube la dificultad." to loop-player',
         '    if {_r} <= 0:',
         f'        if {{-inf.tier::%{{_n}}%}} < {TIER_PLUS}:',
         '            add 1 to {-inf.tier::%{_n}%}',
         '        else:',
         '            add 1 to {-inf.plus::%{_n}%}',
         f'        add {CADA_SUBIDA} to {{-inf.next::%{{_n}}%}}',
         '        delete {-inf.avisado::%{_n}%}',
         '        set {_r} to {-inf.next::%{_n}%} - {-inf.seg::%{_n}%}',
         '        loop all players:',
         '            world of loop-player is {_w}',
         '            send title "&4&lSUBE LA DIFICULTAD" with subtitle "&f%inf_tier_real({_n})%" to loop-player for 3 seconds',
         '            play sound "entity.wither.spawn" with volume 0.6 to loop-player',
         '    # Cada 5 minutos, tiers VI+: chance 8% frasco y 1% barril por jugador presente.',
         '    if {-inf.tier::%{_n}%} >= 6:',
         '        if mod({-inf.seg::%{_n}%}, 300) is 0:',
         '            loop all players in {_w}:',
         '                execute console command "execute as %name of loop-player% run function astral:xp/infinita"',
         '    # Barra de accion: tier, tiempo a la proxima subida y bajas.',
         '    set {_t} to inf_tier_real({_n})',
         '    set {_mm} to floor({_r} / 60)',
         '    set {_ss} to mod({_r}, 60)',
         '    set {_sz} to "%{_ss}%"',
         '    if {_ss} < 10:',
         '        set {_sz} to "0%{_ss}%"',
         '    loop all players:',
         '        world of loop-player is {_w}',
         '        send action bar "&5%{_t}% &8| &fSube en &e%{_mm}%:%{_sz}% &8| &fBajas: &a%{-inf.kills::%{_n}%}%" to loop-player',
         '        # Valores para el panel lateral (panel_mundos.py).',
         '        execute console command "scoreboard players set %name of loop-player% inf.tier %{-inf.tier::%{_n}%}%"',
         '        execute console command "scoreboard players set %name of loop-player% inf.plus %{-inf.plus::%{_n}%}%"',
         '        execute console command "scoreboard players set %name of loop-player% inf.min %{_mm}%"',
         '        execute console command "scoreboard players set %name of loop-player% inf.seg %{_ss}%"',
         '        execute console command "scoreboard players set %name of loop-player% inf.kills %{-inf.kills::%{_n}%}%"',
         '    # Que todos ataquen al jugador (arañas y endermans incluidos).',
         '    # Solo jugadores en supervivencia/aventura (en creativo nadie recibe dano).',
         '    loop all players in {_w}:',
         '        gamemode of loop-player is survival or adventure',
         '        add loop-player to {_ps::*}',
         '    set {_vivos} to 0',
         '    loop all entities in {_w}:',
         '        if scoreboard tags of loop-entity contains "inf.mob":',
         '            add 1 to {_vivos}',
         '            if target of loop-entity is not set:',
         '                if {_ps::*} is set:',
         '                    set target of loop-entity to random element out of {_ps::*}',
         '    # Aparicion: un grupo cada X segundos segun la velocidad; un mob por jugador.',
         '    add 1 to {-inf.cd::%{_n}%}',
         *[f'    if {{-inf.vel::%{{_n}}%}} is {v}:\n        set {{_cada}} to {s}' for v, n, mat, s in SPEEDS],
         '    if {-inf.cd::%{_n}%} < {_cada}:',
         '        stop',
         '    set {-inf.cd::%{_n}%} to 0',
         f'    set {{_tope}} to {TOPE_VIVOS[0]} + {TOPE_VIVOS[1]} * {{_pj}}',
         '    if {-inf.golems::%{_n}%} is true:',
         '        if {_vivos} + 3 <= {_tope}:',
         '            inf_golems({_n})',
         '            delete {-inf.golems::%{_n}%}',
         '        stop',
         '    if {_vivos} >= {_tope}:',
         '        stop',
         '    add 1 to {-inf.olas::%{_n}%}',
         '    if mod({-inf.olas::%{_n}%}, 10) is 0:',
         '        set {-inf.golems::%{_n}%} to true',
         '        stop',
         '    loop {_pj} times:',
         '        if {_vivos} < {_tope}:',
         '            inf_spawn({_n})',
         '            add 1 to {_vivos}',
         '',
         'function inf_golems(n: text):',
         *[f'    execute console command "mm mobs spawn astral_golem_{kind}_infinita 1 %{{_n}}%,{x},{y},{z}"' for kind,(x,y,z) in zip(('bosque','hielo','cristal'),SPAWN_POINTS[:3])],
         '    set {_t} to {-inf.tier::%{_n}%}',
         '    set {_extra} to {-inf.plus::%{_n}%}',
         f'    if {{_t}} is {TIER_PLUS}:',
         f'        set {{_t}} to {TIER_PLUS - 1}',
         '        add 1 to {_extra}',
         '    execute console command "scoreboard players set #inf_plus astral.tmp %{_extra}%"',
         '    execute console command "execute in minecraft:%{_n}% as @e[tag=inf.nuevo,distance=0..] run function astral:inf/apply/t%{_t}%"',
         '',
         'function inf_spawn(n: text):',
         *[f'    set {{_p::{i}}} to "{x} {y} {z}"' for i, (x, y, z) in enumerate(SPAWN_POINTS, 1)],
         f'    set {{_pos}} to {{_p::%random integer between 1 and {len(SPAWN_POINTS)}%}}',
         f'    set {{_k}} to random integer between 1 and {len(weights)}',
         *[f'    if {{_k}} is {i}:\n        set {{_s}} to "{t} %{{_pos}}% {{Tags:[\'inf.mob\',\'inf.nuevo\']{nbt}}}"'
           for i, (t, w, nbt) in enumerate(weights, 1)],
         '    execute console command "execute in minecraft:%{_n}% run summon %{_s}%"',
         '    set {_t} to {-inf.tier::%{_n}%}',
         '    set {_extra} to {-inf.plus::%{_n}%}',
         f'    if {{_t}} is {TIER_PLUS}:',
         f'        set {{_t}} to {TIER_PLUS - 1}',
         '        add 1 to {_extra}',
         '    execute console command "scoreboard players set #inf_plus astral.tmp %{_extra}%"',
         '    execute console command "execute in minecraft:%{_n}% as @e[tag=inf.nuevo,distance=0..] run function astral:inf/apply/t%{_t}%"',
         '',
         '# Bajas de la partida.',
         'on death:',
         '    if scoreboard tags of victim contains "inf.mob":',
         '        add 1 to {-inf.kills::%name of world of victim%}',
         '',
         '# Creepers (y cualquier mob de la sala) no lastiman a otros mobs; las explosiones no rompen bloques (mob_griefing false).',
         'on damage:',
         '    if scoreboard tags of victim contains "inf.mob":',
         '        if damage cause is entity explosion or block explosion:',
         '            cancel event',
         '            stop',
         '        if attacker is set:',
         '            if scoreboard tags of attacker contains "inf.mob":',
         '                cancel event',
         '',
         '# Quien muere sale de la partida y vuelve al lobby (inventario conservado por keep_inventory).',
         'on death of player:',
         '    if scoreboard tags of victim contains "astral.party.fallen":',
         '        stop',
         '    if inf_mundo(world of victim) is true:',
         '        set {-inf.salio::%uuid of victim%} to true',
         '',
         'on respawn:',
         '    if {-inf.salio::%uuid of player%} is set:',
         '        delete {-inf.salio::%uuid of player%}',
         '        wait 2 ticks',
         '        execute console command "spawn %name of player%"',
         '']
    return '\n'.join(L)


def commands():
    """Crear las 6 salas (una vez). Las regiones del mapa se suben con el server apagado (ver build/deploy)."""
    x, y, z, yaw = ARRIVAL
    out = ['# Mazmorra Infinita: crear las 6 salas una vez; despues subir las regiones del mapa (server apagado).']
    for w in WORLDS:
        out += [f'mv create {w} normal --world-type FLAT --no-structures --no-adjust-spawn '
                '--generator-settings {"layers":[{"block":"minecraft:air","height":1}],"biome":"minecraft:the_void"}',
                f'mv modify {w} set difficulty hard', f'mv modify {w} set gamemode survival',
                f'mv modify {w} set pvp false', f'mv modify {w} set allow-weather false',
                f'mv gamerule set minecraft:spawn_mobs false {w}', f'mv gamerule set minecraft:keep_inventory true {w}',
                f'mv gamerule set minecraft:mob_griefing false {w}', f'mv gamerule set minecraft:advance_time false {w}',
                f'rg flag -w {w} __global__ build deny', f'rg flag -w {w} __global__ block-break deny',
                f'rg flag -w {w} __global__ block-place deny', f'rg flag -w {w} __global__ chest-access deny',
                f'rg flag -w {w} __global__ pvp deny', f'rg flag -w {w} __global__ mob-spawning allow',
                f'rg flag -w {w} __global__ interact allow', f'rg flag -w {w} __global__ use deny',
                f'execute in minecraft:{w} run setworldspawn {int(x)} {y} {int(z)}']
    return chr(10).join(out) + chr(10)


def generate_files():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/'astral_infinita.sk').write_text(script(), encoding='utf8')
    (OUT/'comandos.txt').write_text(commands(), encoding='utf8')


if __name__ == '__main__':
    generate_files()
    print(OUT)
