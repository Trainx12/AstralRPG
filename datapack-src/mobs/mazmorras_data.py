"""Catalogo de mazmorras. Entradas habilitadas para las pruebas de Aternos.

Coordenadas propuestas con plataformas de combate; revisar el recorrido en Minecraft.
Las Minas siguen en mazmorra.MINA y conservan todos sus identificadores.
"""
from copy import deepcopy
import re
from mobs.rutas_mazmorras import ROUTES
from santuario_azeroth import WORLD as SANCTUARY_WORLD, ARRIVAL, CENTER, BOSSES, CHEST, GUIDE, RADIUS, FLOOR_Y, WAVES, ARRIVAL_YAW

try:
    from . import mythic
except ImportError:
    import mythic

# Lectura del terreno de los ZIP, no una recorrida dentro de Minecraft.
# Conteo 3D: cubre rectangulos medidos +4 y hasta +70 Y (zonas_pelea.json).
# El radio de entrada del borde sigue siendo 44; no determina su geometria.
BOSQUE_RADIO_SALA = 108
BOSQUE_RADIO_JEFE = 103
DEFINITIONS = [
    dict(key="bosque", name="Bosque Sombrio", map="bosque.zip", boss="chaman", event="chaman", tier=2,
         points=[(1440.5, 104, 1568.5), (1504.5, 107, 1504.5), (1600.5, 97, 1440.5)],
         arrivals={"sala1": (1440.5, 103, 1569.5)},
         labels=["Sendero de las raices", "Claro corrompido", "Altar del Chaman"],
         enemies=["espantapajaros", "abejorro", "cara"], money=1500),
    dict(key="tumba", name="Tumba del Rey de Arena", map="desierto.zip", boss="momia", event="momia", tier=3,
         points=[(-148.5, 60, -98.5), (-175.5, 88, 203.5), (0.568, 72, 0.512)],
         # Sala2: seleccion WorldEdit (-191,88,195)..(-160,93,211).
         arrivals={"sala1": (-148.426, 62, -97.473), "sala2": (-203.163, 88, 203.533)},
         # Sala final revisada por el dueno: jefe en la primera captura,
         # jugadores en la segunda. El radio incluye ambos extremos de la sala.
         final_arrival=(0.368, 73, -44.104), final_radius=56, final_spawn_radius=0,
         labels=["Patio de los olvidados", "Pasaje de los sellos", "Trono del Rey de Arena"],
         enemies=["espantapajaros", "arana", "cara"], money=2000),
    dict(key="cumbre", name="Cumbre Helada", map="ice-lobby.zip", world="cumbre_hielo",
         boss="yeti", event="yeti", tier=4,
         points=[ROUTES['cumbre'][0][:3], (-101.8,30,56.9)],
         arrivals={"sala1": ROUTES['cumbre'][0][:3], "sala2": ROUTES['cumbre'][1][:3]}, room_radius=34, final_radius=128,
         labels=["Plaza de la fuente", "Trono del Yeti"],
         enemies=["arana", "cara", "espantapajaros"], money=2500),
    dict(key="forja", name="Corazon de la Forja", map="volcano.zip", world="forja_volcano",
         boss="golem_forja", event="golem_forja", tier=5,
         # Llegada para revision del mapa. Colocar el controlador solo despues
         # de que el dueno seleccione una zona de combate para el golem.
         points=[(82.5, 52, -55.5)],
         labels=["Nucleo de la Forja"],
         enemies=["espantapajaros", "arana", "cara"], money=3000),
    dict(key="santuario", name="Santuario Celestial", map="spiritarena.schem",
         world=SANCTUARY_WORLD, boss=None, event="santuario", tier=5,
         points=[CENTER], arrival=ARRIVAL, radius=RADIUS,
         labels=["Prueba de los cinco ecos"],
         enemies=[], money=5000),
]
ARENA = dict(world="arena", map="batalla_de_Jugadores.zip", enabled=True,
             arrival=(-206.5, 73, -2371.5), npc="astral_npc_arena",
             spawn_bounds=((-218, 73, -2383), (-194, 73, -2357)),
             # Reparto aleatorio entre puntos interiores con piso y altura libre.
             spawn_points=[(x + 0.5, 73, z + 0.5)
                           for x in range(-217, -195, 5)
                           for z in range(-2382, -2360, 5)])


def coloso_santuario():
    """Coloso Musgoso de las Minas Olvidadas como jefe Ancestral del Santuario (ola 1).

    Parte del bloque Ancestral del Cangrejo (drops, recompensa, contorno, barra) y cambia cuerpo,
    nombre, modelo y habilidades por las del jefe de la mina (sin el hook de su sala)."""
    _, block, add = variant("santuario", "cangrejo", ancestral=True, boss=True)
    mid = "astral_santuario_coloso_musgoso_eco"
    block = block.replace("astral_santuario_cangrejo_eco:", mid + ":", 1)
    # 29/11: el Cangrejo paso de SPIDER a ZOGLIN (tamanos.py 23/11) y el Coloso quedaba ZOGLIN en el repo.
    block = re.sub(r"(?m)^  Type: (SPIDER|ZOGLIN)$", "  Type: IRON_GOLEM", block, count=1)
    block = block.replace("Cangrejo Ancestral", "Coloso Musgoso Ancestral")
    block = block.replace("Color: PINK", "Color: PURPLE")
    block = block.replace("  - nautilus_shell 1 0.6", "  - moss_block 2-4 0.6").replace("  - prismarine_shard 2-5 1", "  - mossy_cobblestone 2-5 1")
    out = []
    for line in block.splitlines():
        if "AST_MODEL_astral_cangrejo" in line:
            line = line.replace("AST_MODEL_astral_cangrejo_ancestral", "MINA_MODELO_astral_mina_guardian")
        if "AST_FASE_astral_cangrejo" in line or "AST_AFIJO_astral_cangrejo" in line:
            continue
        out.append(line)
    block = "\n".join(out) + "\n"
    # Golpe al piso y disparo con los colores del Coloso, no los del Cangrejo (jefes_combate.py).
    for skill in ("AST_JEFE_SLAM_", "AST_JEFE_DISPARO_", "AST_JEFE_METEORO_", "AST_JEFE_MAGO_", "AST_JEFE_MAGO_METEORO_", "AST_JEFE_DASH_"):
        block = block.replace(skill + "astral_cangrejo", skill + "astral_coloso_musgoso")
    extra = ["  - skill{s=MINA_ONDA_GUARDIAN} @self ~onTimer:160",
             "  - skill{s=MINA_GUARDIAN_F2} @self ~onDamaged ?healthpercent{p=<0.6} ?!hastag{tag=mina.f2}",
             "  - skill{s=MINA_GUARDIAN_F3} @self ~onDamaged ?healthpercent{p=<0.25} ?!hastag{tag=mina.f3}"]
    block = block.replace("  Skills:\n", "  Skills:\n" + "\n".join(extra) + "\n", 1)
    return mid, block, set()


def variant(key, source, ancestral=False, boss=False):
    base = "astral_" + source
    mid = f"astral_{key}_{source}" + ("_eco" if ancestral else "")
    data = deepcopy(mythic.ancestral_def(base) if ancestral else mythic.MOBS[base])
    data['native_death_only'] = key == 'santuario'
    if boss and key in ('bosque','tumba','cumbre','forja'):
        from escala import VIDA_JEFE
        data['hp'] = VIDA_JEFE[key]
        data['dungeon'] = key
        if key == 'bosque':
            # clear borra los goals vanilla de hechizos (incluido invocar vex).
            data['hostile_ai'] = True
        if key == 'cumbre':
            # 13/11/2026: el Yeti ya no espera quieto (lo estaba cuando media 28 bloques; hoy s=2).
            # Persigue como los demas jefes y conserva su pisoton; el hielo de lejos sale de jefes_combate.py.
            data['skills'] = list(data.get('skills', [])) + ['- skill{s=AST_YETI_PISOTON} @self ~onTimer:200']
        # Correa: como ahora persiguen, si no queda nadie cerca vuelven a donde aparecieron (centro de la sala).
        data['skills'] = list(data.get('skills', [])) + ['- teleport @SpawnLocation ~onTimer:100 ?!playerwithin{d=40}']
        # 13/11: si cae al agua (el salto lo puede llevar al pantano), vuelve a donde aparecio.
        # 26/11: tambien el Chaman del Bosque (sin Paso helado puede meterse al rio del altar).
        data['skills'] = list(data.get('skills', [])) + ['- teleport @SpawnLocation ~onTimer:20 ?inblock{m=WATER}']
        if key == 'bosque':
            data['model_skill'] = 'AST_MODEL_astral_chaman_bosque'   # mas chico que el jefe del mundo (dueno 13/11)
        if key == 'forja':
            data['model_skill'] = 'AST_MODEL_astral_golem_forja_mazmorra'
            data['skills'] = list(data.get('skills', [])) + ['- potion{type=FIRE_RESISTANCE;duration=2147483647;level=0;hasParticles=false} @self ~onSpawn']
    if key == 'cumbre' and source == 'yeti' and boss:
        data['model_skill'] = 'AST_MODEL_astral_yeti_cumbre'
    if boss:
        data["suppress_quest"] = True  # credito de sala final, o por eco en el Santuario
        if key == "santuario":
            event = "boss" if source == "cangrejo" else source
            data["skills"] = list(data.get("skills", [])) + [
                f'- command{{c="execute as <target.name> at @s run function astral:quest/event/{event}"}} @PlayersInRadius{{r={RADIUS}}} ~onDeath']
    if ancestral:
        # Conserva modelo, tintado, fases, afijo y drops del Ancestral. La prueba
        # no anuncia un evento mundial ni desaparece a mitad del combate.
        data["skills"] = [s for s in data.get("skills", []) if "@PlayersOnServer" not in s and "AST_ANCESTRAL_SEVA_" not in s]
        original = base + "_ancestral"
        block = mythic.mob_block(original, data, model=base, elite=mythic.ANCESTRALES[base])
        block = block.replace(original + ":\n", mid + ":\n", 1)
    else:
        block = mythic.mob_block(mid, data, model=base)
    # Contorno permanente como la flecha espectral, solo en esta variante de mazmorra.
    block = block.replace("  Options:\n", "  Options:\n    Glowing: true\n", 1)
    # No desaparecer como los mobs del mundo: si no, Minecraft las borra al rato y el control
    # de la sala pasa de oleada (08/11/2026). RESET/LIMPIA las quitan.
    block = block.replace("    Despawn: true\n", "    Despawn: false\n")
    if key == "bosque" and boss:
        # 13/11: el altar tiene un rio enfrente. Sin salto (lo tiraba en medio del agua).
        # 26/11: sin Paso helado (pedido del dueno): ya no lleva botas frost_walker ni congela el agua.
        # 30/11: tampoco embestida (la lanzaria al rio igual que el salto).
        block = "".join(l for l in block.splitlines(keepends=True) if "AST_JEFE_SALTO" not in l and "AST_JEFE_DASH_" not in l
                        and "AST_JEFE_DURO_CHECK" not in l)
    if key == "tumba" and boss:
        # Only this summoned boss can acknowledge victory to its own controller.
        # Se avisa al control de la sala del jefe con un comando vanilla: los targeters de
        # MythicMobs (@Parent, @MobsInRadius) no encuentran al armor stand marker del control.
        block += ("  - command{c=\"execute at <caster.uuid> run tag @e[type=armor_stand,distance=..96,"
                  "name='Control Trono del Rey de Arena'] add tumba.jefe.derrotado\"} @self ~onDeath\n")
    # Tambien esperar/limpiar los ayudantes que invocan sus fases y afijos.
    helpers = set(re.findall(r"summon\{type=([^;}]+)", " ".join(data.get("skills", []))))
    if ancestral:
        helpers.add(base)  # el afijo Invocador puede llamar a la version normal
    for _, _, once, timers in mythic.FASES.get(base, []):
        text = " ".join(once + [s for sk, _ in timers.values() for s in sk])
        helpers.update(re.findall(r"summon\{type=([^;}]+)", text))
    return mid, block, helpers


def catalog():
    out = []
    for definition in DEFINITIONS:
        key = definition["key"]
        blocks, enemies, helpers = [], [], set()
        for source in definition["enemies"]:
            mid, block, _ = variant(key, source)
            enemies.append(mid); blocks.append(block)
        rooms = []
        if key == "santuario":
            from mobs.santuario_invocaciones import attach, IDS
            helpers.update(IDS)
            waves = []
            for source in WAVES:
                if source.isupper():
                    # Mob vanilla provisorio (lugar del jefe nuevo que todavia no existe).
                    waves.append([(source, 1, 0)])
                    continue
                if source == 'trainx':
                    # Jefe final (el dueno): vida y dano propios, sin los factores por oleada de abajo.
                    from mobs.trainx import mob_block as trainx_block
                    mid, block, add = trainx_block()
                    block = attach(source, block)
                    blocks.append(block); helpers.update(add)
                    waves.append([(mid, 1, 0)])
                    continue
                if source == 'coloso_musgoso':
                    mid, block, add = coloso_santuario()
                else:
                    mid, block, add = variant(key, source, ancestral=True, boss=True)
                # Jefes de tier 5 (pedido 12/11/2026): vida del jefe de la Forja, de 60% a 100% por oleada.
                from escala import VIDA_JEFE
                hp = round(VIDA_JEFE['forja'] * (0.6 + 0.1 * WAVES.index(source)))
                block = re.sub(r'(?m)^(  Health: )\S+', lambda m: m[1] + str(hp), block, count=1)
                # Golpe mas fuerte: x1.2 el primero hasta x1.7 el ultimo (despues Skript aplica el x tier 5).
                factor = 1.2 + 0.1 * WAVES.index(source)
                block = re.sub(r'(?m)^(  Damage: )(\S+)', lambda m: m[1] + str(round(float(m[2]) * factor, 1)), block, count=1)
                block = attach(source, block)
                blocks.append(block); helpers.update(add)
                waves.append([(mid, 1, 0)])
            rooms.append(dict(id="sala1", name=definition["labels"][0], centro=definition["points"][0],
                              llegada=definition.get("arrival", definition["points"][0]),
                              r=definition.get("radius", 30), oleadas=waves, extra=sorted(helpers),
                              wave_spawn_points=BOSSES, floor_range=(FLOOR_Y,FLOOR_Y), yaw=ARRIVAL_YAW))
        else:
            boss, block, helpers = variant(key, definition["boss"], boss=True)
            blocks.append(block)
            for i, (point, label) in enumerate(zip(definition["points"], definition["labels"])):
                last = i == len(definition["points"]) - 1
                waves = [[(boss,1,0)]] if last else [[(enemies[i],4+i,2)], [(enemies[i],2,1),(enemies[(i+1)%len(enemies)],3,1)]]
                rooms.append(dict(id=f"sala{i+1}", name=label, centro=point,
                                  llegada=definition.get("arrivals", {}).get(
                                      f"sala{i+1}", definition.get("final_arrival", point) if last else point),
                                  r=definition.get("final_radius", 28) if last else definition.get("room_radius", 18),
                                  spawn_radius=definition.get("final_spawn_radius", 4) if last else 4,
                                  oleadas=waves, extra=sorted(helpers) if last else []))
        dungeon = dict(key=key, name=definition["name"], world=definition.get("world", key), mobs={}, rooms=rooms,
                        npc=f"astral_npc_{key}", reward=[("esencia_elite",4),("alma_corrupta",1)],
                        money=definition["money"], cooldown="30m", event=definition["event"],
                        enabled=definition.get("enabled", True), mob_blocks="\n".join(blocks), tier=definition["tier"], map=definition["map"])
        if key == "tumba":
            dungeon["rooms"][-1]["require_boss_death"] = True
            # Al ganar: cofre en el centro de la base de oro (donde aparece la Momia) y el
            # guia de Expediciones al lado. Bloque de oro comprobado debajo de 0 71 0.
            dungeon["rooms"][-1]["final_npcs"] = {"cofre": (0.5, 72, 0.5), "guia": (0.5, 72, 3.5)}
            configure_tumba_sala2(dungeon)
            configure_tumba_sala1(dungeon)
        else:
            # Cofre del jefe donde llegan a la sala final (piso comprobado: es la llegada).
            dungeon["rooms"][-1]["final_npcs"] = {"cofre": dungeon["rooms"][-1]["llegada"]}
        from mobs.tanda2 import configure
        if key == 'santuario':
            dungeon['rooms'][-1]['final_npcs'] = {'cofre': CHEST, 'guia': GUIDE}
        dungeon = configure(dungeon)
        if key == 'bosque':
            for room in dungeon['rooms']:
                room['entry_r'] = 44
                room['r'] = BOSQUE_RADIO_JEFE if room.get('boss_room') else BOSQUE_RADIO_SALA
        out.append(dungeon)
    return out


def configure_tumba_sala2(dungeon):
    """Dificil para dos tier III. Variantes propias, sin alterar al jefe Momia."""
    prefix = "astral_tumba_s2_"
    specs = {
        "arana": dict(type="CAVE_SPIDER", name="&2Arana Venenosa", hp=32, dmg=6, speed=0.30, money=15),
        "momia": dict(type="HUSK", name="&eMomia del Pasaje", hp=60, dmg=9, speed=0.24, money=20),
        "esqueleto": dict(type="SKELETON", name="&fEsqueleto del Pasaje", hp=40, dmg=7, speed=0.25,
                          equip=["bow HAND"], money=20),
        "cara": dict(type="PHANTOM", name="&cCara Voladora del Pasaje", hp=36, dmg=7, speed=0.30,
                     model=("astral_cara", 1, "FFFFFF"), money=20),
        "espantapajaros": dict(type="VEX", name="&6Espantapajaros del Pasaje", hp=70, dmg=10, speed=0.25,
                              model=("astral_espantapajaros", 1, "FFFFFF"), money=30),
        "golem": dict(type="IRON_GOLEM", name="&6&lGolem Agresivo de Arena", hp=380, dmg=16, speed=0.24,
                      hostile=True, money=100),
    }
    dungeon["mobs"].update({prefix + key: value for key, value in specs.items()})
    room = dungeon["rooms"][1]
    room.update(r=36, extra=[],
                spawn_bounds=((-191, 88, 195), (-160, 93, 211)),
                # Piso solido y tres bloques de aire comprobados en el recorte local.
                spawn_points=[(x, 88, z) for x, z in (
                    (-189.5, 196.5), (-189.5, 199.5), (-183.5, 196.5), (-180.5, 196.5),
                    (-174.5, 196.5), (-171.5, 196.5), (-165.5, 196.5), (-162.5, 196.5),
                    (-162.5, 199.5), (-162.5, 202.5), (-162.5, 205.5), (-162.5, 208.5))],
                golem_points=[(-188.5, 88, 198.5), (-161.5, 88, 208.5)],
                # Base para 1-2 jugadores; refuerzos por encima de dos, por oleada.
                group_scaling={1: (prefix + "momia", 3, 1),
                               2: (prefix + "esqueleto", 4, 1),
                               3: (prefix + "golem", 1, 2)},
                oleadas=[[(prefix + m, n, 0) for m, n in wave] for wave in (
                    [("arana", 5), ("momia", 5), ("esqueleto", 4), ("cara", 2), ("espantapajaros", 1)],
                    [("arana", 7), ("momia", 6), ("esqueleto", 5)],
                    [("golem", 2)])])


def configure_tumba_sala1(dungeon):
    """Mismo balance tier III de sala2, con cantidades y zona propias."""
    prefix = "astral_tumba_s1_"
    for mob in ("arana", "momia", "esqueleto", "cara"):
        data = deepcopy(dungeon["mobs"]["astral_tumba_s2_" + mob])
        data["name"] = data["name"].replace("del Pasaje", "del Patio")
        dungeon["mobs"][prefix + mob] = data
    dungeon["rooms"][0].update(
        r=28, extra=[], spawn_bounds=((-168, 58, -112), (-128, 63, -86)),
        # Puntos sobre piso y libres de obstaculos en el recorte local.
        spawn_points=[(-164.5, 58, -108.5), (-160.5, 58, -104.5),
                      (-160.5, 58, -100.5), (-160.5, 58, -92.5),
                      (-156.5, 58, -108.5), (-156.5, 60, -100.5),
                      (-152.5, 58, -100.5), (-148.5, 60, -100.5),
                      (-148.5, 60, -88.5), (-140.5, 58, -100.5)],
        group_scaling={1: (prefix + "momia", 3, 1), 2: (prefix + "esqueleto", 4, 1)},
        oleadas=[[(prefix + m, n, 0) for m, n in wave] for wave in (
            [("arana", 3), ("momia", 3), ("esqueleto", 2), ("cara", 1)],
            [("arana", 4), ("momia", 3), ("esqueleto", 3)])])
