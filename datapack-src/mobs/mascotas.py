# -*- coding: utf-8 -*-
"""
Mascotas de AstralRPG (MythicMobs + modelos de BetterModel en creatures.py, MASCOTAS).

Como funciona:
  - Tener una mascota = tener el permiso astral.mascota.<id> (LuckPerms). Se gana matando ciertos mobs, en la mazmorra
    o en la Gacha de Monturas (PET_GANAR_<ID>).
  - /mascotas (alias en commands.yml) hace '/trigger mascota set 99'. Un controlador invisible en el lobby
    (astral_mascotas_control, en un chunk siempre cargado) mira a todos los jugadores cada 1/4 de segundo:
      99 = mostrar el menu (botones Invocar / Guardar), 1..23 = invocar esa mascota, 98 = guardar.
  - La mascota sigue a su dueno (goToOwner, tambien entre mundos) y cada 2 segundos le da sus efectos.
    Si el dueno guarda, cambia de mascota o se desconecta, la mascota desaparece.
  - Nivel: suben con los mobs que mata el dueno mientras la mascota esta afuera (1 nivel cada 25, hasta 30).
    Nivel 10 y 20: efecto extra. Nivel 30: se ve mas grande y con particulas.
  - Se pueden invocar en todos los mundos. Los bonus solo se activan en mazmorras.

Salida: ../../build/mythicmobs/{mobs,skills}/mascotas.yml y ../../build/mascotas/comandos.txt
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
OUT = os.path.join(HERE, "..", "..", "build")
KILLS_POR_NIVEL = 25
NIVEL_MAX = 30
from santuario_azeroth import BUKKIT_WORLD as SANCTUARY_BUKKIT_WORLD
from instancias import expand as _copias
MUNDOS_BONUS = _copias(("mina", "bosque", "tumba", "cumbre_hielo", "forja_volcano", "santuario_interstellar", "santuario_azeroth", SANCTUARY_BUKKIT_WORLD))


def condicion_mazmorra():
    return "  - world{w=" + ",".join(MUNDOS_BONUS) + "} true"

# id: numero del boton, nombre, color, como se consigue, efectos por nivel (desde 1, desde 10, desde 20)
#   efecto = (efecto de pocion, nivel 0 = I)
RETIRADAS = ("lobo", "cuervo", "golem", "zorro", "dragon")
MASCOTAS = {
    "fenix": dict(n=6, nombre="Fenix", color="#FF7A2A", fuente="Gacha de Monturas (legendario)",
                  efectos=[[], [], []], rescate=[600, 420, 300],
                  texto=["Te salva con poca vida (cada 10 min)", "cada 7 min", "cada 5 min"]),
}
from terceros import pet_definitions, EFFECT_NAMES
MASCOTAS.update(pet_definitions())

CONTROL = (180.5, 92, 190.5)        # debajo de la plaza del lobby (chunk siempre cargado con forceload)


def beneficios_actuales(pid, nivel):
    """Descripcion del bonus real: acumula efectos y reemplaza mejoras del mismo tipo."""
    d = MASCOTAS[pid]
    tier = 2 if nivel >= 20 else (1 if nivel >= 10 else 0)
    if d.get('rescate'):
        return [f"Rescate con poca vida (cada {d['rescate'][tier] // 60} min)"]
    nombres = {**{k: v.removesuffix(' I') for k, v in EFFECT_NAMES.items()}, 'strength': 'Fuerza', 'speed': 'Velocidad', 'resistance': 'Resistencia',
               'night_vision': 'Vision nocturna', 'luck': 'Suerte', 'regeneration': 'Regeneracion',
               'absorption': '2 corazones de absorcion', 'jump_boost': 'Salto',
               'fire_resistance': 'Resistencia al fuego', 'haste': 'Prisa'}
    efectos = {}
    for etapa in d['efectos'][:tier + 1]:
        for efecto, amp in etapa:
            efectos[efecto] = max(efectos.get(efecto, 0), amp)
    resultado = [nombres[e] + ((' I' if amp == 0 else ' II') if e in
                 ('strength', 'speed', 'resistance', 'regeneration', 'jump_boost', 'haste') else '')
                 for e, amp in efectos.items()]
    if d.get('brillo'):
        resultado.append('Marca a los mobs cercanos')
    return resultado


def q(s):
    return "'" + str(s).replace("'", "''") + "'"


def sk(s):
    return "  - " + q(s)


def mob_yml():
    L = ["# Mascotas (generado por datapack-src/mobs/mascotas.py)", ""]
    for pid, d in MASCOTAS.items():
        n = d["n"]
        skills = [f"skill{{s=PET_MODELO_{pid}}} @self ~onSpawn", f"skill{{s=PET_MODELO_{pid}}} @self ~onLoad",
                  # Dueno por nombre (lo anota MASC_INVOCAR justo antes de invocar). Buscar "el jugador
                  # mas cercano" fallaba con jugadores en creativo: la mascota quedaba sin dueno y
                  # 'remove ?!hasowner' la borraba al instante.
                  "remove @self ~onTimer:40 ?!hasowner", "remove @self ~onTimer:20 ?!ownerIsOnline",
                  f"skill{{s=PET_{pid}_CHEQUEO}} @owner ~onTimer:20",
                  f"skill{{s=PET_{pid}_BONUS1}} @owner ~onTimer:40",
                  f"skill{{s=PET_{pid}_BONUS2}} @owner ~onTimer:40",
                  f"skill{{s=PET_{pid}_BONUS3}} @owner ~onTimer:40",
                  f"skill{{s=PET_{pid}_EVOLUCION}} @owner ~onTimer:100",
                  f"skill{{s=PET_{pid}_EVOLUCION_NUEVA}} @owner ~onTimer:100",
                  # 26/11: antes '?!playerwithin{d=20}' miraba a CUALQUIER jugador: con companeros cerca no
                  # volvia nunca al dueno y se quedaba con ellos. Ahora mide la distancia al dueno.
                  "skill{s=PET_LEJOS} @owner ~onTimer:20"]
        if d.get("brillo"):
            skills.append(f"skill{{s=PET_{pid}_MARCA}} @owner ~onTimer:40")
        if d.get("rescate"):
            for t in range(3):
                skills.append(f"skill{{s=PET_{pid}_RESCATE{t + 1}}} @owner ~onTimer:10 ?!hastag{{tag=pet.rescate}}")
        L += [f"astral_pet_{pid}:", "  Type: PIG", f"  Display: {q('&f' + d['nombre'])}", "  Health: 40", "  Options:",
              "    Invincible: true", "    Silent: true", "    Collidable: false", "    Despawn: false", "    Persistent: false",
              "    PreventOtherDrops: true", "    PreventItemPickup: true", "    MovementSpeed: 0.32", "    FollowRange: 48",
              "  AIGoalSelectors:", "  - clear", "  - float",
              "  - goToOwner{followrange=4;minrange=2;speed=1.5;teleporttoworld=true}", "  - lookatplayers",
              "  AITargetSelectors:", "  - clear", "  Skills:"] + [sk(x) for x in skills] + [""]
    x, y, z = CONTROL
    tim = [f"skill{{s=MASC_MENU}} @PlayersOnServer ~onTimer:5", "skill{s=MASC_GUARDAR} @PlayersOnServer ~onTimer:5",
           "skill{s=MASC_NIVELES} @self ~onTimer:20"]
    for pid in MASCOTAS:
        tim += [f"skill{{s=MASC_INVOCAR_{pid}}} @PlayersOnServer ~onTimer:5", f"skill{{s=MASC_NOTIENE_{pid}}} @PlayersOnServer ~onTimer:5"]
    L += ["astral_mascotas_control:", "  Type: ARMOR_STAND", "  Display: 'Control de mascotas'", "  Health: 100", "  Options:",
          "    Invisible: true", "    Marker: true", "    Invincible: true", "    Silent: true", "    NoGravity: true",
          "    Despawn: false", "    Persistent: true", "    Collidable: false", "  Skills:"] + [sk(t) for t in tim] + [""]
    return "\n".join(L) + "\n"


# 28/11: escala minima de la entidad (Minecraft no deja menos) y el modelo compensado para verse igual.
PET_ESCALA = 0.0625
PET_MODELO_S = 1 / PET_ESCALA


def skill_yml():
    L = ["# Mascotas (generado por datapack-src/mobs/mascotas.py)", ""]
    p = "<target.name>"
    for pid, d in MASCOTAS.items():
        n = d["n"]
        lv = f"plv_{pid}"
        model = d.get('modelo', f'astral_pet_{pid}')
        # clearlag_exclude: ClearLag no la limpia ni la despawnea por distancia.
        L += [f"PET_MODELO_{pid}:", "  Skills:", "  - addtag{tag=astral.seen} @self", "  - addtag{tag=clearlag_exclude} @self",
              "  - addtag{tag=astral.pet} @self",
              '  - command{c="minecraft:data merge entity <caster.uuid> {Invulnerable:1b}"} @self',
              f"  - addtag{{tag=astral.pet.{pid}}} @self",
              # 28/11: sin caja. El chancho base queda al minimo (1/16) y el modelo se agranda x16: se ve igual,
              # pero no ataja golpes, flechas ni clics en las mazmorras. step_height 1 para que suba bloques igual.
              f'  - command{{c="minecraft:attribute <caster.uuid> minecraft:scale base set {PET_ESCALA}"}} @self',
              '  - command{c="minecraft:attribute <caster.uuid> minecraft:step_height base set 1"} @self',
              f"  - model{{m={model};s={PET_MODELO_S:g}}} @self", ""]
        # chequeo: si el dueno ya no la tiene elegida, la mascota se va
        L += [f"PET_{pid}_CHEQUEO:", "  TargetConditions:", f"  - score{{o=petsel;v={n}}} false", "  Skills:",
              sk("particles{p=poof;amount=12;hS=0.4;vS=0.4} @self"), sk("remove @self"), ""]
        # efectos por nivel (duran 3 s y se renuevan cada 2 s: si la mascota se va, se terminan solos)
        for t, (efs, desde) in enumerate(zip(d["efectos"], (1, 10, 20))):
            cond = ["  TargetConditions:", "  - hastag{tag=astral.pet.new} false", condicion_mazmorra()]
            if desde > 1:
                cond.append(f"  - score{{o={lv};v={desde}to{NIVEL_MAX}}} true")
            lines = [sk(f"potion{{type={e};duration=70;level={a};hasParticles=false}}") for e, a in efs]
            if not lines:
                lines = [sk("delay 1")]
            L += [f"PET_{pid}_BONUS{t + 1}:"] + cond + ["  Skills:"] + lines + [""]
        # nivel 30: mas grande y con particulas
        L += [f"PET_{pid}_EVOLUCION:", "  TargetConditions:", "  - hastag{tag=astral.pet.new} false", f"  - score{{o={lv};v={NIVEL_MAX}to{NIVEL_MAX}}} true", "  Skills:",
              # tambien aca: una mascota que ya estaba afuera antes del cambio se veria x16 hasta volver a invocarla
              sk(f'command{{c="minecraft:attribute <caster.uuid> minecraft:scale base set {PET_ESCALA}"}} @self'),
              sk(f"model{{m={model};s={1.35 * PET_MODELO_S:g}}} @self"),
              # rastro de su color en efectos Alto (plugin AstralEfectos)
              sk("addtag{tag=astral.pet.evo} @self"),
              sk("particles{p=end_rod;amount=6;hS=0.4;vS=0.6;speed=0.01} @self"), ""]
        L += [f"PET_{pid}_EVOLUCION_NUEVA:", "  TargetConditions:", "  - hastag{tag=astral.pet.new} true",
              "  - score{o=pet.newlv;v=100} true", "  Skills:",
              sk(f"model{{m={model};s={1.35 * PET_MODELO_S:g}}} @self"),
              sk("addtag{tag=astral.pet.evo} @self"),
              sk("particles{p=end_rod;amount=6;hS=0.4;vS=0.6;speed=0.01} @self"), ""]
        if d.get("brillo"):
            L += [f"PET_{pid}_MARCA:", "  TargetConditions:", "  - hastag{tag=astral.pet.new} false", condicion_mazmorra(), "  Skills:", sk(f"skill{{s=PET_{pid}_MARCA_UNO}} @LivingInRadius{{r=14}}"), "",
                  f"PET_{pid}_MARCA_UNO:", "  TargetConditions:", "  - isplayer false", "  Skills:",
                  sk("potion{type=GLOWING;duration=60;level=0;hasParticles=false}"), ""]
        if d.get("rescate"):
            for t, cd in enumerate(d["rescate"]):
                desde, hasta = (1, 9) if t == 0 else ((10, 19) if t == 1 else (20, NIVEL_MAX))
                L += [f"PET_{pid}_RESCATE{t + 1}:", "  TargetConditions:", "  - hastag{tag=astral.pet.new} false", condicion_mazmorra(), "  - healthpercent{p=<0.3} true",
                      f"  - score{{o={lv};v={desde}to{hasta}}} true", "  Skills:",
                      sk("addtag{tag=pet.rescate} @self"),
                      sk("potion{type=REGENERATION;duration=100;level=2}"), sk("potion{type=ABSORPTION;duration=400;level=1}"),
                      sk("potion{type=RESISTANCE;duration=60;level=2}"),
                      sk("particles{p=totem_of_undying;amount=60;hS=0.6;vS=1;speed=0.4}"), sk("sound{s=item.totem.use;v=0.8}"),
                      sk(f'message{{m="&6&lEl Fenix te salvo! &7(otra vez en {cd // 60} minutos)"}}'),
                      sk(f"delay {cd * 20}"), sk("removetag{tag=pet.rescate} @self"), ""]
        # controlador: invocar / no la tenes
        L += [f"MASC_INVOCAR_{pid}:", "  TargetConditions:", "  - hastag{tag=astral.pet.new} false", f"  - score{{o=mascota;v={n}}} true",
              f"  - haspermission{{p=astral.mascota.{pid}}} true", "  Skills:",
              sk(f'command{{c="scoreboard players set {p} mascota 0"}}'),
              # petsel en 0 primero: PET_*_CHEQUEO (cada 20 ticks) borra la mascota que ya estaba,
              # aunque sea la misma; MASC_CREAR la elige de nuevo despues de 25 ticks y la invoca.
              sk(f'command{{c="scoreboard players set {p} petsel 0"}}'),
              # El jugador invoca en su posicion y Mythic asigna su UUID como dueno.
              # No compartir un nombre global entre pedidos concurrentes.
              sk(f"sudoskill{{s=MASC_CREAR_{pid}}}"),
              sk("particles{p=happy_villager;amount=20;hS=0.6;vS=0.6}"),
              sk(f'message{{m="&7Invocaste a tu &f{d["nombre"]}&7. &8(/mascotas para guardarla)"}}'), ""]
        L += [f"MASC_CREAR_{pid}:", "  Skills:", sk("delay 25"),
              sk(f'command{{c="scoreboard players set <caster.name> petsel {n}"}}'),
              # El puntaje recien puesto no se ve en la misma pasada: sin esta espera,
              # MASC_APARECER lo leia en 0 y no invocaba nada (12/11/2026).
              sk("delay 3"),
              sk(f"skill{{s=MASC_APARECER_{pid}}} @self"), "",
              f"MASC_APARECER_{pid}:", "  Conditions:", "  - isplayer true",
              f"  - score{{o=petsel;v={n}}} true", "  Skills:",
              sk(f"summon{{type=astral_pet_{pid};amount=1;radius=0;onSurface=false;summonerIsOwner=true;summonerIsParent=false;sync=true}} @self"), ""]
        L += [f"MASC_NOTIENE_{pid}:", "  TargetConditions:", "  - hastag{tag=astral.pet.new} false", f"  - score{{o=mascota;v={n}}} true",
              f"  - haspermission{{p=astral.mascota.{pid}}} false", "  Skills:",
              sk(f'command{{c="scoreboard players set {p} mascota 0"}}'),
              sk(f'message{{m="&cTodavia no tenes al {d["nombre"]}. &7Se consigue en: {d["fuente"]}."}}'), ""]
        # ganarla
        L += [f"PET_GANAR_{pid.upper()}:", "  TargetConditions:", "  - isplayer true",
              f"  - haspermission{{p=astral.mascota.{pid}}} false", "  Skills:",
              sk(f'command{{c="mascotaadmin premio {pid} {p}"}}'),
              sk("sound{s=ui.toast.challenge_complete}"),
              sk(f"command{{c=\"tellraw @a ['',{{text:'(!) ',color:'gold',bold:true}},{{text:'{p}',color:'yellow'}},"
                 f"{{text:' consiguio la mascota ',color:'gray'}},{{text:'{d['nombre']}',color:'{d['color']}',bold:true}}]\"}}"),
              sk('message{m="&7Escribi &f/mascotas &7para invocarla."}'), ""]
    # menu
    L += ["MASC_MENU:", "  TargetConditions:", "  - score{o=mascota;v=99} true", "  Skills:",
          sk(f'command{{c="scoreboard players set {p} mascota 0"}}'),
          sk(f"command{{c=\"tellraw {p} ['',{{text:'✦ Mascotas ✦ ',color:'#FFB347',bold:true}},"
             f"{{text:'(una a la vez - bonus solo en mazmorras)',color:'gray'}}]\"}}"),
          sk("skill{s=MASC_MENU_NINGUNA}")] + [sk(f"skill{{s=MASC_MENU_{pid}}}") for pid in MASCOTAS] + [
          sk(f"command{{c=\"tellraw {p} {{text:'[Guardar mascota]',color:'gray',click_event:{{action:'run_command',command:'/trigger mascota set 98'}}}}\"}}"),
          ""]
    L += ["MASC_MENU_NINGUNA:", "  TargetConditions:"] + [f"  - haspermission{{p=astral.mascota.{pid}}} false" for pid in MASCOTAS] + [
          "  Skills:", sk('message{m="&7Todavia no tenes mascotas. &8Algunas caen de mobs raros, otras de la mazmorra o la Gacha de Monturas."}'), ""]
    for pid, d in MASCOTAS.items():
        n = d["n"]
        L += [f"MASC_MENU_{pid}:", "  TargetConditions:", f"  - haspermission{{p=astral.mascota.{pid}}} true", "  Skills:",
              sk(f"command{{c=\"tellraw {p} ['',{{text:' {d['nombre']} ',color:'{d['color']}',bold:true}},"
                 f"{{text:'nivel ',color:'gray'}},{{score:{{name:'{p}',objective:'plv_{pid}'}},color:'yellow'}},{{text:'  ',color:'gray'}},"
                 f"{{text:'[Invocar]',color:'green',click_event:{{action:'run_command',command:'/trigger mascota set {n}'}},"
                 f"hover_event:{{action:'show_text',value:'{' / '.join(d['texto'])} (nivel 1 / 10 / 20)'}}}}]\"}}"), ""]
    L += ["MASC_GUARDAR:", "  TargetConditions:", "  - hastag{tag=astral.pet.new} false", "  - score{o=mascota;v=98} true", "  Skills:",
          sk(f'command{{c="scoreboard players set {p} mascota 0"}}'), sk(f'command{{c="scoreboard players set {p} petsel 0"}}'),
          sk('message{m="&7Guardaste tu mascota."}'), "",
          # Compatibilidad con controladores cargados antes de /mm reload.
          "MASC_LOBBY:", "  Skills:", sk("delay 1"), ""]
    # niveles: mobs que mato el dueno con la mascota afuera -> experiencia -> nivel
    L += ["MASC_ARENA:", "  Skills:", sk("delay 1"), ""]
    niv = []
    for pid, d in MASCOTAS.items():
        n = d["n"]
        niv += [f'command{{c="execute as @a[tag=!astral.pet.new,scores={{petsel={n},petkills=1..}}] run scoreboard players operation @s pxp_{pid} += @s petkills"}} @self',
                f'command{{c="execute as @a[tag=!astral.pet.new,scores={{petsel={n}}}] run scoreboard players operation @s plv_{pid} = @s pxp_{pid}"}} @self',
                f'command{{c="execute as @a[tag=!astral.pet.new,scores={{petsel={n}}}] run scoreboard players operation @s plv_{pid} /= #nivel petkills"}} @self',
                f'command{{c="execute as @a[tag=!astral.pet.new,scores={{petsel={n}}}] run scoreboard players add @s plv_{pid} 1"}} @self',
                f'command{{c="execute as @a[tag=!astral.pet.new,scores={{plv_{pid}={NIVEL_MAX + 1}..}}] run scoreboard players set @s plv_{pid} {NIVEL_MAX}"}} @self',
                # Progreso dentro del nivel (0-24): lo usa la barra de "Mi companero".
                f'command{{c="execute as @a[tag=!astral.pet.new,scores={{petsel={n}}}] run scoreboard players operation @s pmod_{pid} = @s pxp_{pid}"}} @self',
                f'command{{c="execute as @a[tag=!astral.pet.new,scores={{petsel={n}}}] run scoreboard players operation @s pmod_{pid} %= #nivel petkills"}} @self']
    # 'execute if entity @a' evita el aviso 'No entity was found' en la consola cuando no hay nadie conectado
    # solo se resetea a quien mato algo, y con 'execute as' (si no, a los OP les llega "Se ha cambiado la puntuacion" cada vez)
    niv += ['command{c="execute as @a[scores={petkills=1..}] run scoreboard players set @s petkills 0"} @self',
            'command{c="execute if entity @a run scoreboard players enable @a mascota"} @self']
    L += ["MASC_NIVELES:", "  Skills:"] + [sk(x) for x in niv] + [""]
    # se llama con @owner: si el dueno esta a mas de 10 bloques, la mascota aparece al lado suyo
    L += ["PET_LEJOS:", "  TargetConditions:", "  - distance{d=>10} true", "  Skills:",
          sk("particles{p=poof;amount=8;hS=0.3;vS=0.3} @self"), sk("teleport"), ""]
    return "\n".join(L) + "\n"


def commands():
    x, y, z = CONTROL
    C = ["# Mascotas: comandos de consola (sin /). Generado por datapack-src/mobs/mascotas.py",
         "scoreboard objectives add mascota trigger",
         "scoreboard objectives add petsel dummy",
         "scoreboard objectives add petkills minecraft.custom:minecraft.mob_kills",
         f"scoreboard players set #nivel petkills {KILLS_POR_NIVEL}"]
    for pid in MASCOTAS:
        C += [f"scoreboard objectives add pxp_{pid} dummy", f"scoreboard objectives add plv_{pid} dummy",
              f"scoreboard objectives add pmod_{pid} dummy"]
    C += ["# controlador (en un chunk del lobby que queda siempre cargado)",
          f"execute in minecraft:lobby run forceload add {int(x)} {int(z)}",
          "rg flag -w lobby __global__ mob-spawning allow",
          f"mm mobs spawn astral_mascotas_control 1 lobby,{x},{y},{z}",
          "# ClearLag: en plugins/ClearLag/config.yml -> optimizations.mob-spawn-limiter.exempt-spawn-reasons",
          "#   agregar CUSTOM (las mascotas las invoca MythicMobs; sin esto el limite de 20 pasivos las cancela)",
          "# Permitir mascotas invocadas; desactivar apariciones naturales.",
          "# WorldGuard worlds/lobby/config.yml: mobs.block-plugin-spawning: false; despues wg reload.",
          "mv gamerule set minecraft:spawn_mobs false lobby",
          "rg flag -w lobby __global__ mob-spawning allow",
          "# /mascotas: agregar en commands.yml (raiz de Files), dentro de 'aliases:'",
          "#   mascotas:",
          "#   - minecraft:trigger mascota set 99",
          "# despues: reiniciar (los alias se cargan al arrancar)",
          "# para dar una mascota a mano: lp user <jugador> permission set astral.mascota.<id> true"]
    return "\n".join(C) + "\n"


def migration_skript():
    lines = ['# Generado por mobs/mascotas.py; no borrar las variables de compensacion.',
             'on join:', '    wait 2 seconds', '    set {_u} to uuid of player',
             '    set {_n} to name of player',
             '    execute console command "execute as %name of player% if score @s petsel matches 1..5 run scoreboard players set @s petsel 0"',
             '    execute console command "execute as %name of player% if score @s mascota matches 1..5 run scoreboard players set @s mascota 0"']
    for pid in RETIRADAS:
        lines += [f'    execute console command "execute at %name of player% run kill @e[tag=astral.pet.{pid},distance=0..]"',
                  f'    if player has permission "astral.mascota.{pid}":',
                  f'        if {{astral.pet_retiro_1611::%{{_u}}%::{pid}}} is not true:',
                  f'            set {{astral.pet_retiro_1611::%{{_u}}%::{pid}}} to true',
                  '            execute console command "crates give virtual gacha_monturas 1 %{_n}% -s"',
                  f'            send "&6Tu mascota retirada ({pid}) fue compensada con 1 llave virtual de la Gacha de Monturas. &eUsala con /crates mass-open gacha_monturas virtual 1." to player']
    # 26/11: al volver a entrar aparece la misma mascota que tenia afuera (petsel queda guardado al salir;
    # MASC_INVOCAR la invoca de nuevo). Regla del dueno: solo ByTrainx hasta `/mascotavuelve publico`.
    lines += ['    wait 3 seconds', '    player is online', '    if player has scoreboard tag "astral.pet.new":', '        stop',
              '    if {astral.mascotavuelve.publico} is not true:', '        name of player is not "ByTrainx"', '        stop',
              '    execute console command "execute as %name of player% if score @s petsel matches 6.. run scoreboard players operation @s mascota = @s petsel"',
              '',
              'command /mascotavuelve <text>:', '    permission: op', '    trigger:',
              '        if arg-1 is "publico":', '            set {astral.mascotavuelve.publico} to true',
              '            send "&aMascota al reconectar: abierta para todos." to sender',
              '        else if arg-1 is "privado":', '            delete {astral.mascotavuelve.publico}',
              '            send "&eMascota al reconectar: solo ByTrainx." to sender',
              '        else:', '            send "&7/mascotavuelve publico | privado" to sender']
    return '\n'.join(lines) + '\n'


def main():
    for sub in ("mobs", "skills"):
        os.makedirs(os.path.join(OUT, "mythicmobs", sub), exist_ok=True)
    os.makedirs(os.path.join(OUT, "mascotas"), exist_ok=True)
    open(os.path.join(OUT, "mythicmobs", "mobs", "mascotas.yml"), "w", encoding="utf-8").write(mob_yml())
    open(os.path.join(OUT, "mythicmobs", "skills", "mascotas.yml"), "w", encoding="utf-8").write(skill_yml())
    open(os.path.join(OUT, "mascotas", "comandos.txt"), "w", encoding="utf-8").write(commands())
    open(os.path.join(OUT, "mascotas", "astral_mascotas_retiro.sk"), "w", encoding="utf8").write(migration_skript())
    print(f"mascotas: {len(MASCOTAS)}")


if __name__ == "__main__":
    main()
