"""Minas Astrales: genera el Skript (sin skript-reflect), la instalacion y el panel de TAB.

Uso:  python minas.py                          -> build/minas/ y build/lobby/TAB/secciones-config.yml
      python minas.py --schematic <mina.schem> -> prepara el mapa común en .local/minas (no se publican)

Progresion (pedido del duenio): Tier I piedra + mineral, Tier II mineral + bloque compacto, y la
ultima mina es Netherrack con restos ancestrales. Cada mina paga mas por bloque que la anterior.
"""
import argparse
import gzip
from pathlib import Path

from tools import AREA_NAMES, FACING, area_ranges
from sidebar import MUTED, PURPLE, TEXT, bar, board, centered_location, condition, meter, ref, score, section, steps

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/minas"
LOCAL = ROOT / ".local/minas"
WORLD = "astral_minas"
DIM = "minecraft:astral_minas"
SPACING = 512                     # cada mina esta 512 bloques en X despues de la anterior
MAP = "astral-mina-hierro.schem"
PASTE_X, PASTE_Z = 7, 2
PIT = dict(x1=82, x2=112, y1=73, y2=92, z1=78, z2=108)  # Hierro I: X 1106..1136
PIT_OVERRIDES = {19: dict(PIT, y1=37)}  # misma abertura; 31 x 56 x 31 = 53.816
COMMAND_LIMIT = 32768


def pit(i):
    return dict(PIT_OVERRIDES.get(i, PIT))


def mold_regions(i):
    p = pit(i)
    height = p['y2'] - p['y1'] + 1
    # La segunda copia profunda va al este: no cabe debajo de la primera sobre Y -64.
    return [dict(p, x1=p['x1'] + (i - 1) * SPACING + (64 * m if i == 19 else 0),
                 x2=p['x2'] + (i - 1) * SPACING + (64 * m if i == 19 else 0),
                 y1=MOLD_Y if i == 19 else MOLD_Y - m * MOLD_STEP,
                 y2=(MOLD_Y if i == 19 else MOLD_Y - m * MOLD_STEP) + height - 1)
            for m in range(2)]


def slices(box):
    """Tandas horizontales disjuntas, cada una dentro del limite vanilla."""
    layer = (box['x2'] - box['x1'] + 1) * (box['z2'] - box['z1'] + 1)
    step = COMMAND_LIMIT // layer
    assert step > 0
    return [dict(box, y1=y, y2=min(y + step - 1, box['y2']))
            for y in range(box['y1'], box['y2'] + 1, step)]
SPAWN = (89.5, 93, 70.5)          # plataforma junto al pozo
VENDOR = (94.5, 93, 70.5, 0)      # aldeano de venta rapida, mirando al pozo
TRAVEL = (84.5, 93, 70.5, 0)      # aldeano de viajes (lobby u otra mina), del otro lado de la plataforma
MOLD_Y, MOLD_STEP = -20, 25       # moldes de regeneracion debajo del pozo (y -20..-1 y -45..-26)
RESET_MIN = 9                     # minutos entre regeneraciones de una mina con gente
FALL_Y = 66
LOBBY_NPC = (146.511, 102, 237.506, 270.1)   # sobre el piso de minerales del lobby (donde esta en el server, 20/11)

ORES = [  # nombre, mena, bloque, mapa
    ("Carbón", "coal_ore", "coal_block", "carbon"),
    ("Cobre", "copper_ore", "copper_block", "cobre"),
    ("Hierro", "iron_ore", "iron_block", "hierro"),
    ("Oro", "gold_ore", "gold_block", "oro"),
    ("Esmeralda", "emerald_ore", "emerald_block", "esmeralda"),
    ("Diamante", "diamond_ore", "diamond_block", "diamante"),
]
# (nombre, base, mineral, % de mineral, mapa, descripcion)
MIXES = [(f"I · {n}", "stone", ore, 22, m, f"Piedra con mena de {n.lower()}.") for n, ore, _, m in ORES]
MIXES += [(f"II · {n}", ore, block, 30, m, f"Mena y bloques de {n.lower()}.") for n, ore, block, m in ORES]
MIXES += [("II · Restos ancestrales", "netherrack", "ancient_debris", 8, "netherita",
           "Netherrack con restos ancestrales.")]
MIXES += [(f"III · {n}", block, block, 0, m, f"Solo bloques de {n.lower()}.") for n, _, block, m in ORES]
MIXES += [("III · Netherita", "netherite_block", "netherite_block", 0, "netherita", "Solo bloques de netherita.")]
# Para abrir la mina N: bloques picados en la mina N-1 y oro (cerca del 80 % de lo que se gana
# vendiendo esos bloques picados a mano, para que alcance con picar y vender).
# Netherita III ademas pide FINAL_MINUTES de mineria activa en Diamante III.
GOALS = [0, 400, 600, 800, 1000, 1300, 1700, 2200, 2700, 3200, 3700, 4500, 5500,
         7000, 8000, 9500, 12000, 15000, 20000, 500000]
COSTS = [0, 80, 150, 300, 550, 1300, 2500, 4000, 7000, 13000, 25000, 60000, 120000,
         250000, 40000, 70000, 135000, 260000, 700000, 25000000]
FINAL_MINUTES = 4 * 60   # 26/11 (dueno): 4 h (antes 25 h)
from economia import plata as _x, NETHERITA_APERTURA, NETHERITA_BLOQUE  # noqa: E402
from economia import MINAS_SUBA, MINAS_FORTUNA, MINAS_COSTO_FACTOR  # noqa: E402
COSTS = [_x(c) for c in COSTS[:-1]] + [NETHERITA_APERTURA]   # economia x100; Netherita III aparte
# Costos de antes del recorte del 25/11: los siguen pagando los que no tienen el recorte ({am.recorte} privado).
COSTS_VIEJOS = COSTS[:-1] + [2_500_000_000]

# Precio de venta por unidad (oro). Incluye lo que suelta cada bloque (la piedra suelta roca, las
# menas sueltan el mineral) y los bloques en si, por si se pican con Toque de seda.
PRICES = {
    "stone": 0.1, "cobblestone": 0.1, "netherrack": 0.2,
    "coal": 0.6, "coal_ore": 0.6, "deepslate_coal_ore": 0.6, "coal_block": 6,
    "raw_copper": 0.25, "copper_ingot": 0.25, "copper_ore": 0.9, "deepslate_copper_ore": 0.9,
    "copper_block": 9, "raw_copper_block": 2.25,
    "raw_iron": 1.5, "iron_ingot": 1.5, "iron_ore": 1.5, "deepslate_iron_ore": 1.5,
    "iron_block": 14, "raw_iron_block": 13.5,
    "raw_gold": 2.5, "gold_ingot": 2.5, "gold_ore": 2.5, "deepslate_gold_ore": 2.5,
    "gold_block": 22, "raw_gold_block": 22.5,
    "emerald": 5, "emerald_ore": 5, "deepslate_emerald_ore": 5, "emerald_block": 45,
    "diamond": 8, "diamond_ore": 8, "deepslate_diamond_ore": 8, "diamond_block": 72,
    "ancient_debris": 600, "netherite_scrap": 600, "netherite_block": 4000,
    "redstone": 0.3, "lapis_lazuli": 0.3, "quartz": 0.4, "nether_quartz_ore": 0.4,
}
PRICES = {k: _x(v) for k, v in PRICES.items()}
# Precios de antes del recorte del 25/11: los siguen cobrando los que no tienen el recorte ({-am.pricev}).
PRICES_VIEJOS = dict(PRICES, netherite_block=NETHERITA_BLOQUE)
# 25/11: los bloques compactos, los restos y la netherita pasan a ser un "peso" interno que crece de mina en mina
# (antes Restos II pagaba 8 veces mas que III Carbon). Lo que se cobra de verdad es este valor x {-am.mult} del
# rango del jugador (mult()), asi la mina mas alta abierta siempre es la que mas paga, incluso con Fortuna III.
PRICES.update({"coal_block": 3000, "copper_block": 3150, "iron_block": 3300, "gold_block": 3450,
               "emerald_block": 3600, "diamond_block": 3800, "ancient_debris": 31000, "netherite_scrap": 31000,
               "netherite_block": 4500})
DROPS = {"stone": ("cobblestone", 1), "coal_ore": ("coal", 1), "copper_ore": ("raw_copper", 3.5),
         "iron_ore": ("raw_iron", 1), "gold_ore": ("raw_gold", 1), "emerald_ore": ("emerald", 1),
         "diamond_ore": ("diamond", 1)}


def value(material, fortuna=1):
    drop, amount = DROPS.get(material, (material, 1))
    if material in DROPS and material != "stone":
        amount *= fortuna   # Fortuna solo multiplica lo que suelta una mena
    return PRICES[drop] * amount


def mine_value(base, ore, chance, fortuna=1):
    return round(value(base, fortuna) * (100 - chance) / 100 + value(ore, fortuna) * chance / 100, 2)


def _redondo(n):
    """265.880 -> 270.000 (dos cifras)."""
    r = 10 ** max(0, len(str(int(n))) - 2)
    return int(round(n / r) * r)


# 25/11: valor por bloque de cada mina sin multiplicador, con y sin Fortuna III. Los dos tienen que crecer de mina
# en mina: si no, con el multiplicador del rango convendria picar en una mina vieja.
_V = [mine_value(m[1], m[2], m[3]) for m in MIXES]
_VF = [mine_value(m[1], m[2], m[3], MINAS_FORTUNA) for m in MIXES]
for _l in (_V, _VF):
    assert all(a < b for a, b in zip(_l, _l[1:])), _l
# Lo que se paga de verdad por bloque con Fortuna III segun la mina mas alta abierta (economia.py lo explica).
MINAS_VALOR = _VF[:6] + [round(_VF[5] * MINAS_SUBA ** ((n - 6) / (len(MIXES) - 6))) for n in range(7, len(MIXES) + 1)]


# 01/12 (dueno): Netherita III no convenia (790 contra 752 de Diamante III, y cuesta muchisimo llegar).
# Ahora paga el doble que Diamante III. 02/12 (dueno): 3.000.000 por inventario sin hotbar (27 x 64) = 1.736 por bloque.
# Solo cambia la venta rapida de quien tiene Netherita III abierta; MINAS_VALOR (Cavernas/Vacio) queda igual.
NETHERITA_III_VALOR = round(3_000_000 / (27 * 64))


def mult(rank):
    """Multiplicador de la venta rapida segun la mina mas alta abierta ({-am.mult::rango})."""
    if rank <= 6:   # Tier I: pagan igual que antes (Esmeralda I es la referencia)
        return 1
    if rank == len(MIXES):
        return round(NETHERITA_III_VALOR / _VF[rank - 1], 4)
    return round(MINAS_VALOR[rank - 1] / _VF[rank - 1], 4)


# Costos de la mina 7 en adelante: el 85 % de lo que se gana (sin Fortuna) picando lo que pide en la anterior.
for _n in range(7, len(MIXES)):
    COSTS[_n - 1] = _redondo(MINAS_COSTO_FACTOR * GOALS[_n - 1] * _V[_n - 2] * mult(_n - 1))
MINES = [(*mix, goal, cost) for mix, goal, cost in zip(MIXES, GOALS, COSTS, strict=True)]


def _valor_viejo(base, ore, chance):
    def v(material):
        drop, amount = DROPS.get(material, (material, 1))
        return PRICES_VIEJOS[drop] * amount
    return round(v(base) * (100 - chance) / 100 + v(ore) * chance / 100, 2)


def slot(i):
    """Tier I (6 minas), II (7) y III (7) en las filas 2, 3 y 4 del menu."""
    if i <= 6:
        return 9 + i
    return 19 + (i - 7) if i <= 13 else 28 + (i - 14)


COPPER_BLOCKS = ("copper_block", "exposed_copper", "weathered_copper", "oxidized_copper",
                 "waxed_copper_block", "waxed_exposed_copper", "waxed_weathered_copper", "waxed_oxidized_copper")


# Alto del plano en una pared segun el area (2x1, 2x2, 3x3, 4x4).
DRILL_HEIGHT = {2: 2, 3: 2, 4: 3, 5: 4}


def config():
    lines = [f"    set {{-am.count}} to {len(MINES)}", f"    set {{-am.finalMinutes}} to {FINAL_MINUTES}"]
    lines.append("    delete {-am.copper::*}")
    for material in COPPER_BLOCKS:
        lines.append(f'    set {{_t}} to "minecraft:{material}" parsed as item type')
        lines.append("    set {-am.copper::%{_t}%} to true")
    for i, (name, base, ore, chance, _map, desc, goal, cost) in enumerate(MINES, 1):
        for key, v in pit(i).items():
            lines.append(f"    set {{-am.pit::{i}::{key}}} to {v}")
        lines.append(f"    set {{-am.fall::{i}}} to {30 if i == 19 else FALL_Y}")
        s = slot(i)
        lines += [f"    set {{-am.slot::{i}}} to {s}", f"    set {{-am.dest::{s}}} to {i}",
                  f'    set {{-am.name::{i}}} to "{name}"', f'    set {{-am.desc::{i}}} to "{desc}"',
                  f'    set {{-am.base::{i}}} to "minecraft:{base}" parsed as item type',
                  f'    set {{-am.ore::{i}}} to "minecraft:{ore}" parsed as item type',
                  f'    set {{-am.icon::{i}}} to "minecraft:{ore}" parsed as item type',
                  f'    set {{-am.baseid::{i}}} to "minecraft:{"waxed_copper_block" if base == "copper_block" else base}"',
                  f"    set {{-am.chance::{i}}} to {chance}", f"    set {{-am.goal::{i}}} to {goal}",
                  f"    set {{-am.cost::{i}}} to {cost}", f"    set {{-am.costv::{i}}} to {COSTS_VIEJOS[i - 1]}",
                  f"    set {{-am.value::{i}}} to {mine_value(base, ore, chance)}",
                  f"    set {{-am.mult::{i}}} to {mult(i)}",
                  f"    set {{-am.valuev::{i}}} to {_valor_viejo(base, ore, chance)}"]
    lines.append("    delete {-am.price::*}")
    lines.append("    delete {-am.pricev::*}")
    for material, price in PRICES.items():
        lines.append(f'    set {{_t}} to "minecraft:{material}" parsed as item type')
        lines.append(f"    set {{-am.price::%{{_t}}%}} to {price}")
        lines.append(f"    set {{-am.pricev::%{{_t}}%}} to {PRICES_VIEJOS[material]}")
    # El script reconoce el area por la descripcion "Rompe en area NxM" (ver AREA_NAMES).
    assert AREA_NAMES == {1: "1x1", 2: "2x1", 3: "2x2", 4: "3x3", 5: "4x4"}, "actualizar am_tool_area en minas.sk"
    lines.append("    delete {-am.off::*}")
    lines.append("    delete {-am.h::*}")
    for area in range(2, 6):
        lines.append(f"    set {{-am.h::{area}}} to {DRILL_HEIGHT[area]}")
        offsets = {}
        for face, (forward, right) in FACING.items():
            # Piso o techo: cuadrado horizontal (a lo ancho y hacia adelante) alrededor del bloque.
            horizontal, depth = area_ranges(area, 0, True)
            offsets[f"v{face}"] = [(u * right[0] + v * forward[0], 0, u * right[2] + v * forward[2])
                                   for u in horizontal for v in depth if (u, v) != (0, 0)]
            # Pared (25/11, dueno): el plano arranca en el piso del jugador. "r<fila>" = fila del
            # bloque picado contando desde abajo; antes un 4x4 a la altura de la cabeza bajaba 1 bloque.
            horizontal, _ = area_ranges(area, 0, False)
            height = DRILL_HEIGHT[area]
            for row in range(height):
                offsets[f"{face}r{row}"] = [(u * right[0], v, u * right[2])
                                           for u in horizontal for v in range(-row, height - row) if (u, v) != (0, 0)]
        for direction, entries in offsets.items():
            for index, (x, y, z) in enumerate(entries, 1):
                lines.append(f"    set {{-am.off::{area}::{direction}::{index}}} to vector({x}, {y}, {z})")
    return "\n".join(lines)


def _lista(nums, union):
    nums = [str(n) for n in nums]
    return ", ".join(nums[:-1]) + f" {union} " + nums[-1]


RENACER_BONUS = 0.25   # 01/12 (dueno): +25% por renacimiento (antes 15%, y 10% al principio)
RENACER_MAX = 10


def large_reset():
    p = pit(19)
    lines = ['    if {_i} is 19:']
    for m, box in enumerate(mold_regions(19)):
        lines.append(f'        if {{-am.mold::%{{_i}}%}} is {m}:')
        for b in slices(box):
            y = p['y1'] + b['y1'] - box['y1']
            lines.append(f'            execute console command "minecraft:execute in @DIM@ run clone '
                         f'{b["x1"]} {b["y1"]} {b["z1"]} {b["x2"]} {b["y2"]} {b["z2"]} '
                         f'{18 * SPACING + p["x1"]} {y} {p["z1"]} replace"')
    lines += ['        execute console command "minecraft:execute in @DIM@ run forceload remove 9298 78 9392 108"',
              '        delete {-am.reset19}', '    else:']
    return '\n'.join(lines)


def large_mold():
    lines = ['    if {_i} is 19:']
    for m, box in enumerate(mold_regions(19)):
        lines += [f'        if {{_m}} is {m}:',
                  f'            execute console command "minecraft:execute in @DIM@ run forceload add {box["x1"]} 78 {box["x2"]} 108"',
                  '            wait 10 ticks']
        for b in slices(box):
            lines.append(f'            execute console command "minecraft:execute in @DIM@ run fill '
                         f'{b["x1"]} {b["y1"]} {b["z1"]} {b["x2"]} {b["y2"]} {b["z2"]} minecraft:diamond_block"')
        lines += [f'            execute console command "minecraft:execute in @DIM@ run forceload remove {box["x1"]} 78 {box["x2"]} 108"']
    return '\n'.join(lines + ['        stop'])


def script(world=WORLD, dim=DIM):
    text = Path(__file__).with_suffix(".sk").read_text(encoding="utf-8")
    from travel_ui import title, PAGE2_SLOTS
    from ventana_renacer import titulo as renacer_titulo   # 25/11: ventana con el diseno del dueno
    titulos = "\n".join(f'    if {{_n}} is {n}:\n        return "{renacer_titulo(n)}"' for n in range(RENACER_MAX))
    values = {"RENACER_TITULOS": titulos, "RENACER_BONUS": RENACER_BONUS, "RENACER_MAX": RENACER_MAX, "MENU_TITLE": title("minas"), "MENU2_TITLE": title("minas2"),
              "BOSQUE_SLOTS": _lista(PAGE2_SLOTS["minas2"]["bosque"], "and"),
              "BOSQUE_OR": _lista(PAGE2_SLOTS["minas2"]["bosque"], "or"), "SALE_TITLE": title("minas-venta"), "WORLD": world, "DIM": dim, "SPACING": SPACING, "SPAWN_X": SPAWN[0], "SPAWN_Y": SPAWN[1],
              "SPAWN_Z": SPAWN[2], "MOLD_Y": MOLD_Y, "MOLD_STEP": MOLD_STEP, "RESET_MIN": RESET_MIN,
              "FALL_Y": FALL_Y, "PIT_H": PIT["y2"] - PIT["y1"] + 1, "PIT_W": PIT["x2"] - PIT["x1"] + 1}
    for key, v in PIT.items():
        values[f"PIT_{key.upper()}"] = v
        if key.endswith("2"):
            values[f"PIT_{key.upper()}E"] = v + 0.999
    values.update(LARGE_RESET=large_reset(), LARGE_MOLD=large_mold())
    for key in sorted(values, key=len, reverse=True):
        text = text.replace(f"@{key}@", str(values[key]))
    leftover = [w for w in text.split("@")[1::2] if w.isupper()]
    assert not leftover, f"quedaron valores sin reemplazar: {leftover}"
    return text.replace("    # CATALOGO", config())


def sidebar(original):
    """Agrega al TAB un panel para el mundo de minas: igual al normal, pero en lugar de las
    misiones diarias muestra la mina actual y lo que falta para abrir la siguiente."""
    mine = board("minas", ref("am_location"), [
        f"{PURPLE}◷ {MUTED}Regeneración {TEXT}{score('am_regen_m')}m {score('am_regen_s')}s",
        ref("am_subir_row"),
        ref("am_next_row"),
        ref("am_source_row"),
        ref("am_need"),
        ref("am_pay"),
        ref("am_time"),
    ], world=WORLD)
    last = len(MINES)
    block_bar, block_rules = steps("am_bar", score("am_segments"),
                                  [(i, bar(i)) for i in range(9)])
    time_bar, time_rules = meter("am_time_bar", score("am_minutes"), FINAL_MINUTES, " min")
    unlocked = f"{score('am_rank')}<{last}"
    extra = block_rules + time_rules + "".join((
        condition("am_location", f"{score('am_here')}>0", ref("am_here"), centered_location("Minas Astrales")),
        condition("am_subir_row", f"{score('am_subir')}=1", f"{PURPLE}⬆ {MUTED}Salir del pozo {TEXT}/subir", ""),
        condition("am_next_row", unlocked, f"{PURPLE}» {MUTED}Siguiente {ref('am_next')}", ""),
        condition("am_source_row", unlocked, f"{PURPLE}⛏ {MUTED}Picar en {ref('am_current')}", ""),
        condition("am_need", unlocked,
                  f"{PURPLE}⛏ {MUTED}Faltan {TEXT}{score('am_left')}  {block_bar} {TEXT}{score('am_blocks')}/{score('am_goal')}",
                  f"{PURPLE}✓ Todas abiertas"),
        condition("am_pay", unlocked, f"{PURPLE}⛃ {MUTED}Costo {TEXT}{score('am_cost')} oro", ""),
        condition("am_time", f"{score('am_rank')}={last - 1}", f"{PURPLE}◷ {MUTED}Activa {time_bar}", ""),
    ))
    conditions = []

    def label_tree(key, objective, labels, lo, hi):
        identifier = f"am_{key}" if (lo, hi) == (1, len(labels)) else f"am_{key}{lo}_{hi}"
        if lo == hi:
            if key == "here":
                return centered_location(f"Mina · {labels[lo-1]}")
            return f"<white>{labels[lo-1]}"
        mid = (lo + hi) // 2
        yes = label_tree(key, objective, labels, lo, mid)
        no = label_tree(key, objective, labels, mid + 1, hi)
        conditions.extend([f"  {identifier}:", "    conditions:",
                           f'      - "%objective_score_{{{objective}}}%<={mid}"',
                           f'    true: "{yes}"', f'    false: "{no}"'])
        return f"%condition:{identifier}%"

    tiers = {"I": 1, "II": 2, "III": 3}
    labels = [f"{ore} Tier {tiers[tier]}" for tier, ore in (row[0].split(" · ") for row in MINES)]
    for key, objective, options in (("here", "am_here", labels), ("current", "am_rank", labels),
                                     ("next", "am_rank", labels[1:] + ["—"])):
        label_tree(key, objective, options, 1, len(options))
    return original.replace("  scoreboards:\n", "  scoreboards:\n" + mine, 1).replace(
        "\nconditions:\n", "\nconditions:\n" + extra + "\n".join(conditions) + "\n", 1)


def prepare_schematic(source):
    """Arma los 7 mapas en .local/minas a partir del mina.schem que mando el duenio. Quedan solo
    en esta PC: el de Hierro sale de un mapa de terceros y el repo es publico."""
    from mapas import NBT, nbt_payload, nbt_string

    tree = NBT(gzip.decompress(source.read_bytes()), typed=True).root()
    root = tree[1]
    signature = tuple(root[key][1] for key in ("Version", "Width", "Height", "Length"))
    if signature != (2, 180, 124, 190) or root["Offset"][1] != [-436, 134, -209]:
        raise ValueError("No se reconoce el adjunto mina.schem")
    root["Offset"] = (11, [0, 0, 0])
    for axis in "XYZ":
        root["Metadata"][1]["WEOffset" + axis] = (3, 0)

    # Quita la logica del minijuego original antes de importar la construccion.
    forbidden = {"command_block", "chain_command_block", "repeating_command_block",
                 "structure_block", "jigsaw", "spawner", "trial_spawner"}
    palette = root["Palette"][1]
    unsafe = {tag[1] for name, tag in palette.items()
              if name.partition("[")[0].removeprefix("minecraft:") in forbidden}
    safe = {name: tag for name, tag in palette.items() if tag[1] not in unsafe}
    indexes = {tag[1]: index for index, tag in enumerate(safe.values())}
    air = indexes[palette["minecraft:air"][1]]
    indexes.update(dict.fromkeys(unsafe, air))
    root["Palette"] = (10, {name: (3, indexes[tag[1]]) for name, tag in safe.items()})
    root["PaletteMax"] = (3, len(safe))
    packed = bytearray()
    val = shift = 0
    for byte in root["BlockData"][1]:
        val |= (byte & 127) << shift
        if byte >= 128:
            shift += 7
            continue
        index = indexes[val]
        while index >= 128:
            packed.append((index & 127) | 128)
            index >>= 7
        packed.append(index)
        val = shift = 0
    root["BlockData"] = (7, packed)

    entities = []
    for entry in root["BlockEntities"][1]:
        data = entry[1]
        kind = data["Id"][1].removeprefix("minecraft:")
        if kind in forbidden | {"mob_spawner", "sign", "hanging_sign", "lectern"} or "Command" in data:
            continue
        for field in ("Items", "LootTable", "LootTableSeed"):
            data.pop(field, None)
        entities.append(entry)
    root["BlockEntities"] = (9, entities)
    root.pop("Entities", None)
    raw = bytes([tree[0]]) + nbt_string("Schematic") + nbt_payload(tree)
    LOCAL.mkdir(parents=True, exist_ok=True)
    (LOCAL / "astral-mina-hierro.schem").write_bytes(gzip.compress(raw, mtime=0))


def install_commands():
    c = [
        "# Minas Astrales: armado inicial (generado por datapack-src/minas.py).",
        "# 1) Crear el mundo vacio (una sola vez), desde la consola:",
        f'mv create {WORLD} normal --world-type FLAT --no-structures --no-adjust-spawn --generator-settings {{"layers":[{{"block":"minecraft:air","height":1}}],"biome":"minecraft:the_void"}}',
        f"mv modify {WORLD} set pvp false",
        f"mv modify {WORLD} set hunger false",
        f"mv modify {WORLD} set gamemode survival",
        f"mv modify {WORLD} set allow-weather false",
        f"mv gamerule set minecraft:spawn_mobs false {WORLD}",
        f"mv gamerule set minecraft:keep_inventory true {WORLD}",
        f"mv gamerule set minecraft:advance_time false {WORLD}",
        f"minecraft:execute in {DIM} run time set noon",
        f"rg flag -w {WORLD} __global__ block-place deny",
        f"rg flag -w {WORLD} __global__ chest-access deny",
        f"rg flag -w {WORLD} __global__ pistons deny",
        f"rg flag -w {WORLD} __global__ mob-spawning allow",
        "",
        "# 2) Subir astral-mina-hierro.schem a plugins/WorldEdit/schematics/ (ya estan en Aternos).",
        "#    Pegar EN EL JUEGO, en creativo y con OP, mina por mina (esperar que termine cada //paste):",
    ]
    for i, mine in enumerate(MINES, 1):
        x = (i - 1) * SPACING
        c += [f"# Mina {i}: {mine[0]}",
              f"/execute in {DIM} run minecraft:tp @s {x + PASTE_X + 0.5} 64 {PASTE_Z + 0.5}",
              f"//schem load {MAP}",
              "//paste -a",
              f"/fill {x+84} 92 67 {x+96} 92 74 polished_deepslate",
              f"/fill {x+84} 93 67 {x+96} 96 74 air"]
    c += ["# Ampliacion del pozo 19 (despues de pegar su mapa, antes de habilitar minas).",
          f"execute in {DIM} run forceload add 9297 77 9392 109",
          "# Esperar 1 segundo antes de los fill."] + diamond3_excavation() + [
          f"execute in {DIM} run forceload remove 9297 77 9392 109"]
    c += ["",
          "# 3) Subir build/mythicmobs/mobs/astral.yml (trae los aldeanos nuevos) y recargar:",
          "mm reload",
          "#    Aldeanos de venta rapida y de viajes (dos por mina) desde la consola:"]
    for i in range(1, len(MINES) + 1):
        # 20/11: la decoracion del tier I (minas 1-6) subio el piso de la plataforma un bloque (Y 93 ocupado).
        # Tier III (minas 14-20): sobre los faros de la decoracion (venta 98,93,63 / viajes 86,94,64).
        dy = 1 if i <= len(ORES) else 0
        b = (i - 1) * SPACING
        if i > 2 * len(ORES) + 1:
            v, t = (b + 98.5, 94, 63.5), (b + 86.5, 95, 64.5)
        else:
            v = (b + VENDOR[0], VENDOR[1] + dy, VENDOR[2])
            t = (b + TRAVEL[0], TRAVEL[1] + dy, TRAVEL[2])
        c.append(f"mm mobs spawn astral_npc_mina_venta 1 {WORLD},{v[0]},{v[1]},{v[2]},{VENDOR[3]},0")
        c.append(f"mm mobs spawn astral_npc_mina_viaje 1 {WORLD},{t[0]},{t[1]},{t[2]},{TRAVEL[3]},0")
    lx, ly, lz, lyaw = LOBBY_NPC
    c += ["",
          "# 4) Aldeano del lobby (al lado de Expediciones). WorldGuard bloquea mobs en el lobby:",
          "rg flag -w lobby __global__ mob-spawning allow",
          f"mm mobs spawn astral_npc_minas 1 lobby,{lx},{ly},{lz},{lyaw},0",
          "rg flag -w lobby __global__ mob-spawning deny",
          "",
          "# 5) Script y panel. Subir astral_minas.sk a plugins/Skript/scripts/ y la seccion de TAB.",
          "skript reload astral_minas",
          "tab reload",
          "# 6) Rellenar los moldes (tarda ~1 minuto por mina; se puede hacer de a una: /minasmoldes 3)",
          "minasmoldes",
          "minasactivar",
          ]
    return "\n".join(c) + "\n"


def migration_commands():
    commands = [
        "# Mantener una copia del mundo y cerrar el acceso a jugadores durante el reemplazo.",
        "# Deshabilitar astral_minas antes de limpiar y conservar variables.csv y los aldeanos.",
        "# Ejecutar en astral_minas, como OP en creativo. Esperar después de cada comando WorldEdit.",
    ]
    for i, mine in enumerate(MINES):
        x = i * SPACING
        commands += [
            f"# Mina {i + 1}: {mine[0]}",
            f"/execute in {DIM} run minecraft:tp @s {x + PASTE_X + 0.5} 64 {PASTE_Z + 0.5}",
            f"//schem load {MAP}",
            "//paste",  # Con aire, para borrar la construccion anterior dentro de la huella.
            f"/fill {x + 84} 92 67 {x + 96} 92 74 polished_deepslate",
            f"/fill {x + 84} 93 67 {x + 96} 96 74 air",
            f"/execute if block {x + PIT['x1']} 72 {PIT['z1']} bedrock",
            f"/execute if block {x + PIT['x2']} 72 {PIT['z2']} bedrock",
        ]
    commands += ["# Mina 19: aplicar build/deploy/mina-diamante3-27-11.md antes de reabrir (el mapa pegado tiene piso Y 72).",
                 "# Habilitar el script actualizado y comprobar que cargue sin errores.",
                 "# Ejecutar minasmoldes y esperar Moldes listos antes de reabrir el acceso."]
    return "\n".join(commands) + "\n"


def sign_commands():
    commands = []
    tier_numbers = {"I": 1, "II": 2, "III": 3}
    colors = {1: "gold", 2: "aqua", 3: "light_purple"}
    y = PIT["y2"] + 5  # cuatro bloques sobre la cara superior del último bloque
    z = (PIT["z1"] + PIT["z2"] + 1) / 2
    for i, mine in enumerate(MINES):
        roman, material = mine[0].split(" · ", 1)
        tier = tier_numbers[roman]
        x = i * SPACING + (PIT["x1"] + PIT["x2"] + 1) / 2
        tag = f"astral.mina.rotulo.{i + 1}"
        target = f"@e[type=minecraft:text_display,tag={tag},distance=..2,limit=1]"
        text = f'[{{text:"Tier {tier}",color:"{colors[tier]}",bold:1b}},{{text:"\\nMina de {material}",color:"white",bold:1b}}]'
        transform = (
            "{translation:[0f,0f,0f],left_rotation:[0f,0f,0f,1f],"
            "scale:[2f,2f,2f],right_rotation:[0f,0f,0f,1f]}"
        )
        settings = (
            f'{{billboard:"center",shadow:1b,background:1073741824,'
            f'transformation:{transform},text:{text}}}'
        )
        position = f"execute in {DIM} positioned {x} {y} {z}"
        commands.extend([
            f'{position} unless entity {target} run summon minecraft:text_display ~ ~ ~ '
            f'{{Tags:["{tag}"],{settings[1:]}',
            f'{position} run data merge entity {target} {settings}',
        ])
    return "\n".join(commands) + "\n"


def diamond3_excavation():
    commands = [
        f'execute in {DIM} run fill 9297 36 77 9329 36 109 minecraft:bedrock',
        f'execute in {DIM} run fill 9297 37 77 9297 72 109 minecraft:bedrock',
        f'execute in {DIM} run fill 9329 37 77 9329 72 109 minecraft:bedrock',
        f'execute in {DIM} run fill 9298 37 77 9328 72 77 minecraft:bedrock',
        f'execute in {DIM} run fill 9298 37 109 9328 72 109 minecraft:bedrock',
    ]
    for b in slices(dict(pit(19), x1=9298, x2=9328, y2=72)):
        commands.append(f'execute in {DIM} run fill {b["x1"]} {b["y1"]} {b["z1"]} '
                        f'{b["x2"]} {b["y2"]} {b["z2"]} minecraft:air')
    return commands


def diamond3_deploy():
    """Entrega incremental; nunca pega mapas ni instala otras tareas."""
    commands = [
        'execute in minecraft:astral_minas run minecraft:tp ByTrainx 9305.5 93 70.5',
        'sudo ByTrainx /pos1 9297,-45,77',
        'sudo ByTrainx /pos2 9392,92,109',
        'sudo ByTrainx /copy',
        'sudo ByTrainx /schem save mina-diamante3-antes-27-11',
        'save-all flush',
        'execute in minecraft:astral_minas run minecraft:tp ByTrainx 89.5 93 70.5',
    ]
    work = [
        'skript unload astral_minas',
        f'execute in {DIM} run forceload add 9297 77 9392 109',
    ] + diamond3_excavation()
    work += ['skript reload astral_minas', 'minasmoldes 19']
    finish = ['minasreset 19', 'save-all flush',
              f'execute in {DIM} run forceload remove 9297 77 9392 109']
    return '''# Diamante III mas grande — 27/11/2026

Generado por `datapack-src/minas.py`. Estado: **pendiente de despliegue**.
Servidor vigente: Empower (Aternos es copia historica). No subir mundos ni schematics del repo.

## Archivo a instalar

`build/minas/Skript/scripts/astral_minas.sk` -> `plugins/Skript/scripts/astral_minas.sk`.
No requiere TAB, datapack, resource pack, JAR nuevo, apagado ni reinicio: solo recarga del Skript.
El archivo local conserva cambios previos (4 h y renacer +15%) que no forman parte del commit
de esta tarea. La version del commit aislado conserva los valores de su base Git (25 h y +10%).
Claude debe comparar con el script EN VIVO y usar el archivo local acumulado solo si esos cambios
previos corresponden al servidor; no instalar el archivo del commit aislado sobre un servidor de 4 h/+15%.

## Forma y limites

Solo mina 19: X 9298..9328, Y 37..92, Z 78..108, 53.816 bloques (2,8x).
Misma abertura 31x31 y mismo borde superior; piso de bedrock Y 36, paredes nuevas de bedrock
Y 37..72, continuando las originales. No toca superficie, vendedores ni carteles.
Moldes: X 9298..9328 y X 9362..9392, ambos Y -20..35 / Z 78..108.
No se superponen; segundo molde al este para respetar el minimo Y -64 del mundo.
El molde antiguo Y -45..-26 se deja enterrado sin uso. Caida al vacio: Y < 30 solo en la 19.
Clone/fill por tandas de 32.674 y 21.142 bloques, sin subir gamerules.

## 1. Mantenimiento y respaldo

Cerrar temporalmente el acceso al servidor para otros jugadores y evacuar las minas.
Solo ByTrainx conectado, OP y creativo, para la copia WorldEdit. Los comandos siguientes son
DE CONSOLA (sin slash inicial; sudo envia /pos1 etc. a WorldEdit como //pos1).
Guardar antes una copia del script en vivo y de `plugins/Skript/variables.csv` fuera del repo.
No continuar si falla el respaldo o si quedan jugadores: al descargar el script se retira su proteccion.
El respaldo WorldEdit incluye todo el volumen que se modifica (pozo, paredes y ambos moldes).
El schematic es privado: descargarlo del panel y conservarlo fuera de Git.

```text
''' + '\n'.join(commands) + '''
```

Confirmar en consola que WorldEdit guardo `plugins/WorldEdit/schematics/mina-diamante3-antes-27-11.schem`.
Antes de cavar, inspeccionar ese recorte EN VIVO: la plantilla privada local confirma bedrock en piso
y paredes, pero no demuestra que no hubo construcciones nuevas desde esa copia.

## 2. Instalar y ampliar

Subir el script indicado, manteniendo mantenimiento. Ejecutar uno por uno, esperar cada respuesta.
Tras forceload esperar al menos 1 segundo antes del primer fill.

```text
''' + '\n'.join(work) + '''
```

Detenerse si hay errores de carga, fill o clone. Esperar **Moldes listos** antes de seguir.
La mina 19 tiene dos clones por reset; el resto conserva uno.

```text
''' + '\n'.join(finish) + '''
```

Esperar la regeneracion (incluye 10 ticks para cargar chunks). Verificar en consola dos clones
exitosos (32.674 y 21.142 bloques) y ausencia de errores. Repetir `minasreset 19` para probar ambos moldes.
Con ByTrainx: bajar hasta Y 37, picar a mano y con taladro 4x4 cerca de piso/paredes,
confirmar conteo y minutos activos, /subir si esta habilitado y evacuacion al regenerar.
Comprobar vendedor/plataforma/carteles y una mina distinta (limite viejo Y 73).
Mantener cerrado a otros hasta la prueba y OK del dueno; despues restablecer el acceso anterior.
Anuncio pendiente al quedar publico: "Diamante III ahora tiene 2,8 veces mas bloques para minar."

## Recuperacion

Si falla, mantener mantenimiento, descargar el Skript, restaurar el script anterior y usar la copia
privada con WorldEdit (`sudo ByTrainx /schem load mina-diamante3-antes-27-11.schem`,
`sudo ByTrainx /paste -o`, desde consola con ByTrainx OP). Pegar con aire, sin -a ni entidades.
Restaurar solo el recorte, nunca un mundo entero. Recargar el script anterior; volver a verificar
antes de reabrir. Si hiciera falta recuperar region de un respaldo del panel, detener el servidor
y coordinar esa recuperacion puntual; no sobreescribir regiones mientras el mundo esta cargado.
'''


def generate():
    from lobby import TAB_SECTIONS
    outputs = {OUT / "Skript/scripts/astral_minas.sk": script(),
               OUT / "instalacion.txt": install_commands(),
               OUT / "reemplazar-mapas.txt": migration_commands(),
               OUT / "carteles.txt": sign_commands(),
               ROOT / "build/deploy/mina-diamante3-27-11.md": diamond3_deploy(),
               ROOT / "build/lobby/TAB/secciones-config.yml": TAB_SECTIONS}
    for path, content in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    old = OUT / "Skript/scripts/astral_minas_instalar.sk"
    if old.exists():
        old.unlink()
    print(f"minas: {len(MINES)} minas, {len(PRICES)} precios -> {OUT}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schematic", type=Path, help="copia original de mina.schem")
    parser.add_argument("--test-world", help="genera una copia para el server de prueba en otro mundo")
    args = parser.parse_args()
    if args.test_world:
        print(script(args.test_world, "minecraft:overworld"))
    else:
        generate()
    if args.schematic:
        prepare_schematic(args.schematic)
