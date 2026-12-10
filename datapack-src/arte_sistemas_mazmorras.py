# -*- coding: utf-8 -*-
"""Secretos y Salas de Acertijo para las Mazmorras actuales (E8 — solo construccion, sin logica).

Lee en SOLO LECTURA los mapas locales (.local/mapas/server/<mundo>/region/*.mca, NUNCA al repo)
para elegir lugares reales dentro de mina, bosque, tumba, cumbre_hielo y forja_volcano:
  - 3 secretos por mazmorra integrados a la paleta del lugar:
      1) palanca_escondida (nicho con palanca oculta + pista sutil)
      2) pared_falsa (camara excavada detras de una pared real del mismo material + cofre)
      3) cofre_parkour (mini parkour arquitectonico de 3-4 saltos subiendo una pared/columna + cofre)
  - 1 sala de acertijo por mazmorra en espacio despejado real:
      mina=palancas_orden, bosque=placas_simultaneas, tumba=memoria_bloques,
      cumbre=piso_prohibido, forja=palancas_orden.

Para mazmorras sin mapa local (santuario, fosa, nave, infinita) genera 7 prefabs relativos
(.schem + comandos relativos + JSON) listos para `/secreto poner` y `/acertijo poner` de Codex.

Salida en repo (solo nuestras coordenadas, comandos y prefabs; NUNCA bloques del mapa de terceros):
  - datapack-src/pack-source/arte_sistemas/mazmorras/<mazmorra>.json
  - datapack-src/pack-source/arte_sistemas/mazmorras/<mazmorra>_comandos.txt
  - datapack-src/pack-source/arte_sistemas/mazmorras/prefabs/<prefab>.{schem,json,_comandos.txt}
  - build/previews/arte-mazmorras-secretos.png (renders antes/despues por lugar)
  - build/previews/arte-mazmorras-prefabs.png
"""
import json
import math
import sys
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import mapas  # noqa: E402
from arte_sistemas_ruinas import VoxelBuild, write_sponge_schem, render_isometric  # noqa: E402
from arte_sistemas_mobs import _font, _fit  # noqa: E402

OUT_DIR = HERE / 'pack-source' / 'arte_sistemas' / 'mazmorras'
PREFAB_DIR = OUT_DIR / 'prefabs'
LOCAL_MAPS = ROOT / '.local' / 'mapas' / 'server'

AIR = {'minecraft:air', 'minecraft:cave_air', 'minecraft:void_air'}
FORBIDDEN_NEAR = {'minecraft:barrier', 'minecraft:water', 'minecraft:lava', 'minecraft:light', 'minecraft:structure_void'}

DUNGEON_SPECS = [
    dict(key='mina', world='mina', nombre='Minas Olvidadas', copies=6,
         palette=dict(wall='minecraft:stone_bricks', alt='minecraft:mossy_stone_bricks',
                      trim='minecraft:spruce_planks', slab='minecraft:spruce_slab[type=top]',
                      stair='minecraft:stone_brick_stairs', fence='minecraft:spruce_fence',
                      light='minecraft:lantern', sign='minecraft:spruce_wall_sign'),
         puzzle_type='palancas_orden',
         puzzle_room='sala3', secret_rooms=('sala1', 'sala4', 'sala1')),
    dict(key='bosque', world='bosque', nombre='Bosque Sombrio', copies=6,
         palette=dict(wall='minecraft:mossy_cobblestone', alt='minecraft:mossy_stone_bricks',
                      trim='minecraft:spruce_log', slab='minecraft:spruce_slab[type=top]',
                      stair='minecraft:mossy_stone_brick_stairs', fence='minecraft:spruce_fence',
                      light='minecraft:lantern', sign='minecraft:oak_wall_sign'),
         puzzle_type='placas_simultaneas',
         puzzle_room='sala2', secret_rooms=('sala1', 'sala2', 'sala1')),
    dict(key='tumba', world='tumba', nombre='Tumba del Rey de Arena', copies=6,
         palette=dict(wall='minecraft:smooth_sandstone', alt='minecraft:purpur_block',
                      trim='minecraft:purpur_pillar', slab='minecraft:sandstone_slab[type=top]',
                      stair='minecraft:sandstone_stairs', fence='minecraft:sandstone_wall',
                      light='minecraft:soul_lantern', sign='minecraft:birch_wall_sign'),
         puzzle_type='memoria_bloques',
         puzzle_room='sala2', secret_rooms=('sala1', 'sala2', 'sala3')),
    dict(key='cumbre', world='cumbre_hielo', nombre='Cumbre Helada', copies=6,
         palette=dict(wall='minecraft:diorite', alt='minecraft:packed_ice',
                      trim='minecraft:spruce_planks', slab='minecraft:spruce_slab[type=top]',
                      stair='minecraft:cobblestone_stairs', fence='minecraft:spruce_fence',
                      light='minecraft:soul_lantern', sign='minecraft:spruce_wall_sign'),
         puzzle_type='piso_prohibido',
         puzzle_room='sala1', secret_rooms=('sala1', 'sala2', 'sala1')),
    dict(key='forja', world='forja_volcano', nombre='Corazon de la Forja', copies=6,
         palette=dict(wall='minecraft:blackstone', alt='minecraft:polished_blackstone_bricks',
                      trim='minecraft:basalt', slab='minecraft:polished_blackstone_slab[type=top]',
                      stair='minecraft:polished_blackstone_stairs', fence='minecraft:blackstone_wall',
                      light='minecraft:lantern', sign='minecraft:crimson_wall_sign'),
         puzzle_type='palancas_orden',
         puzzle_room='sala2', secret_rooms=('sala1', 'sala2', 'sala1')),
]

MAPLESS_DUNGEONS = [
    dict(key='santuario', world='world_minecraft_santuario_azeroth', nombre='Santuario Celestial (Azeroth)',
         motivo='Mapa privado en .local/santuario-azeroth (sin regiones en .local/mapas/server); usar prefabs con /secreto poner y /acertijo poner.'),
    dict(key='fosa', world='fosa', nombre='Fosa del Crustaceo',
         motivo='Arena acuatica privada en .local/acuatico; usar prefabs con /secreto poner (version sumergida sin antorchas).'),
    dict(key='nave', world='nave', nombre='Nave del Vacio',
         motivo='Mapa privado de AstralNave; usar prefabs con /secreto poner.'),
    dict(key='infinita', world='infinita', nombre='Mazmorra Infinita',
         motivo='Excluida de modificadores semanales E8 (ritmo propio); prefabs opcionales si el dueno agrega secretos.'),
]


# ==============================================================================
# Lector solo-lectura de regiones locales Anvil (.mca)
# ==============================================================================
class WorldReader:
    def __init__(self, world):
        self.world = world
        self.rdir = LOCAL_MAPS / world / 'region'
        self._chunks = {}
        self._loaded_regions = set()

    def _load_region(self, rx, rz):
        if (rx, rz) in self._loaded_regions:
            return
        self._loaded_regions.add((rx, rz))
        p = self.rdir / f'r.{rx}.{rz}.mca'
        if not p.exists():
            return
        for ch in mapas.chunk_records(p.read_bytes()):
            cx, cz = ch.get('xPos'), ch.get('zPos')
            if cx is not None and cz is not None:
                self._chunks[(cx, cz)] = ch

    def get(self, x, y, z):
        cx, cz = x >> 4, z >> 4
        self._load_region(cx >> 5, cz >> 5)
        ch = self._chunks.get((cx, cz))
        if not ch:
            return 'minecraft:air'
        return mapas.block(ch, x & 15, y, z & 15)

    def is_solid(self, x, y, z):
        b = self.get(x, y, z)
        return b not in AIR and b not in FORBIDDEN_NEAR and 'carpet' not in b and 'grass' not in b and 'snow' != b.removeprefix('minecraft:')

    def is_air(self, x, y, z):
        b = self.get(x, y, z)
        return b in AIR or b in ('minecraft:short_grass', 'minecraft:tall_grass', 'minecraft:snow', 'minecraft:light')


NON_FULL_TOKENS = ('door', 'stair', 'slab', 'fence', 'wall', 'pane', 'bar', 'glass', 'sign',
                   'banner', 'lantern', 'torch', 'leaves', 'vine', 'carpet', 'snow', 'grass',
                   'flower', 'fern', 'rail', 'button', 'lever', 'plate', 'bed', 'chest', 'water', 'lava', 'barrier', 'light')


def is_full_wall_block(b):
    if b in AIR or b in FORBIDDEN_NEAR:
        return False
    short = b.split('[')[0].removeprefix('minecraft:')
    if short == 'snow_block':
        return True
    return not any(tok in short for tok in NON_FULL_TOKENS)
DIRS = [
    ('north', 0, -1, 1, 0, 'south'),
    ('south', 0, 1, -1, 0, 'north'),
    ('east', 1, 0, 0, 1, 'west'),
    ('west', -1, 0, 0, -1, 'east'),
]


def _dist2(a, b):
    return (a[0] - b[0]) ** 2 + (a[2] - b[2]) ** 2


def _far_enough(pos, used, min_dist=9):
    return all(_dist2(pos, u) >= min_dist * min_dist for u in used)


def find_wall_spot(reader, center, avoid, min_depth=1, min_height=3, min_width=3, radius=24, need_air_above=3):
    """Encuentra un tramo real de pared solida con piso firme y aire enfrente."""
    cx, cy, cz = int(center[0]), int(center[1]), int(center[2])
    best = None
    for dx in range(-radius, radius + 1):
        for dz in range(-radius, radius + 1):
            d2 = dx * dx + dz * dz
            if d2 < 25 or d2 > radius * radius:
                continue
            x, z = cx + dx, cz + dz
            if not _far_enough((x, cy, z), avoid, min_dist=8):
                continue
            for dy in range(-4, 5):
                y = cy + dy
                if not (reader.is_solid(x, y - 1, z) and reader.is_air(x, y, z) and reader.is_air(x, y + 1, z)):
                    continue
                for dirn, fx, fz, tx, tz, opp in DIRS:
                    # Comprobar pared de ancho min_width, alto min_height, profundidad min_depth
                    ok = True
                    wall_blocks = Counter()
                    for w in range(-(min_width // 2), min_width // 2 + 1):
                        # Aire frente a la pared para caminar/saltar
                        for ah in range(need_air_above):
                            if not reader.is_air(x + tx * w, y + ah, z + tz * w):
                                ok = False; break
                        if not ok:
                            break
                        if not reader.is_solid(x + tx * w, y - 1, z + tz * w):
                            ok = False; break
                        for dep in range(1, min_depth + 1):
                            for wh in range(min_height):
                                wb = reader.get(x + fx * dep + tx * w, y + wh, z + fz * dep + tz * w)
                                if not is_full_wall_block(wb):
                                    ok = False; break
                                if dep == 1:
                                    wall_blocks[wb] += 1
                            if not ok:
                                break
                        if not ok:
                            break
                    if ok:
                        dom = wall_blocks.most_common(1)[0][0]
                        # Preferir distancia media al centro (ni pegado al spawn ni perdidisimo)
                        score = abs(math.sqrt(d2) - 13) + (0 if 'barrier' not in dom else 100)
                        if best is None or score < best[0]:
                            best = (score, x, y, z, dirn, fx, fz, tx, tz, opp, dom)
                break
    return best[1:] if best else None


def find_open_area(reader, center, avoid, half=3, radius=26, allow_slope=False):
    """Encuentra un area abierta (2*half+1 x 2*half+1) con soporte firme y techo despejado."""
    cx, cy, cz = int(center[0]), int(center[1]), int(center[2])
    best = None
    for dx in range(-radius, radius + 1, 2):
        for dz in range(-radius, radius + 1, 2):
            d2 = dx * dx + dz * dz
            if d2 < 25 or d2 > radius * radius:
                continue
            x, z = cx + dx, cz + dz
            if not _far_enough((x, cy, z), avoid, min_dist=7):
                continue
            for dy in range(-5, 6):
                y = cy + dy
                if not (reader.is_solid(x, y - 1, z) and reader.is_air(x, y, z) and reader.is_air(x, y + 1, z)):
                    continue
                ok = True
                support_pen = 0
                for ox in range(-half, half + 1):
                    for oz in range(-half, half + 1):
                        if not reader.is_solid(x + ox, y - 1, z + oz):
                            if allow_slope and (reader.is_solid(x + ox, y - 2, z + oz) or reader.is_solid(x + ox, y, z + oz)):
                                support_pen += 1
                            else:
                                ok = False; break
                        for oh in range(1 if allow_slope else 0, 4):
                            if not reader.is_air(x + ox, y + oh, z + oz):
                                ok = False; break
                        if not ok:
                            break
                    if not ok:
                        break
                if ok:
                    score = abs(math.sqrt(d2) - 13) + support_pen * 0.4
                    if best is None or score < best[0]:
                        best = (score, x, y, z)
                break
    return best[1:] if best else None


# ==============================================================================
# Constructores de los 3 secretos + 1 sala de acertijo en coordenadas absolutas
# ==============================================================================
def build_palanca_escondida(spot, pal, room_id):
    x, y, z, dirn, fx, fz, tx, tz, opp, dom = spot
    blocks = {}
    # Nicho sutil: dos columnas enmarcando un detalle arquitectonico que esconde la palanca detras
    lx, ly, lz = x, y + 1, z
    blocks[(x + tx, y, z + tz)] = pal['fence']
    blocks[(x + tx, y + 1, z + tz)] = pal['fence']
    blocks[(x + tx, y + 2, z + tz)] = pal['slab']
    blocks[(x - tx, y, z - tz)] = pal['alt']
    blocks[(x - tx, y + 1, z - tz)] = pal['slab']
    # Bloque soporte en la pared con detalle de musgo/piedra y palanca escondida en el costado interno
    blocks[(x + fx, y + 1, z + fz)] = dom
    blocks[(lx, ly, lz)] = f'minecraft:lever[face=wall,facing={opp},powered=false]'
    # Pista sutil: linterna baja a 1 bloque
    blocks[(x - tx, y + 2, z - tz)] = pal['light']
    # Cofre que aparece o se desbloquea en la base al accionar la palanca
    cx, cy, cz = x - tx, y, z - tz
    meta = {
        'id': f'secreto_palanca_{room_id}',
        'tipo': 'palanca_escondida',
        'sala': room_id,
        'posicion_palanca': [lx, ly, lz],
        'bloque_palanca_inicial': f'minecraft:lever[face=wall,facing={opp},powered=false]',
        'bloque_palanca_activa': f'minecraft:lever[face=wall,facing={opp},powered=true]',
        'posicion_recompensa': [cx, cy, cz],
        'bloque_recompensa_abierto': f'minecraft:chest[facing={opp}]',
        'orientacion': opp,
        'descripcion': f'Palanca oculta detras de una columna/detalle de {dom.removeprefix("minecraft:")} en {room_id}.',
    }
    return blocks, meta, (x, y, z)


def build_pared_falsa(spot, pal, room_id):
    x, y, z, dirn, fx, fz, tx, tz, opp, dom = spot
    blocks = {}
    false_wall_positions = []
    # 1) Cara frontal 3x3 del mismo material exacto de la pared (se abre/rompe por Codex)
    for w in (-1, 0, 1):
        for h in (0, 1, 2):
            pos = (x + fx + tx * w, y + h, z + fz + tz * w)
            blocks[pos] = dom
            false_wall_positions.append(list(pos))
    # Marca arquitectonica sutil en el borde inferior para ojos atentos (grieta/baldosa)
    blocks[(x, y - 1, z)] = pal['alt']
    # 2) Camara secreta excavada detras (profundidad 2 y 3)
    for dep in (2, 3):
        for w in (-1, 0, 1):
            for h in (0, 1, 2):
                blocks[(x + fx * dep + tx * w, y + h, z + fz * dep + tz * w)] = 'minecraft:air'
            blocks[(x + fx * dep + tx * w, y - 1, z + fz * dep + tz * w)] = pal['alt']
            blocks[(x + fx * dep + tx * w, y + 3, z + fz * dep + tz * w)] = pal['wall']
    # Cofre y linterna dentro de la camara oculta
    ch_pos = (x + fx * 3, y, z + fz * 3)
    blocks[ch_pos] = f'minecraft:chest[facing={opp}]'
    blocks[(x + fx * 3, y + 2, z + fz * 3)] = f"{pal['light']}[hanging=true]"
    meta = {
        'id': f'secreto_pared_{room_id}',
        'tipo': 'pared_falsa',
        'sala': room_id,
        'pared_bloques': false_wall_positions,
        'bloque_pared_cerrada': dom,
        'bloque_pared_abierta': 'minecraft:air',
        'posicion_cofre': list(ch_pos),
        'posicion_trigger_frente': [x, y, z],
        'orientacion': opp,
        'descripcion': f'Pared falsa 3x3 de {dom.removeprefix("minecraft:")} que oculta una camara con cofre en {room_id}.',
    }
    return blocks, meta, (x, y, z)


def build_cofre_parkour(spot, pal, room_id):
    x, y, z, dirn, fx, fz, tx, tz, opp, dom = spot
    blocks = {}
    # 4 salientes arquitectonicas en escalera subiendo por la pared real hasta y+4
    steps = [
        (-2, 1, pal['slab']),
        (-1, 2, pal['slab']),
        (0, 3, pal['slab']),
        (1, 4, pal['trim']),
        (2, 4, pal['trim']),
    ]
    step_coords = []
    for sw, sh, blk in steps:
        px, py, pz = x + tx * sw, y + sh, z + tz * sw
        blocks[(px, py, pz)] = blk
        step_coords.append([px, py, pz])
        # Asegurar 2 bloques de aire arriba de cada salto
        blocks[(px, py + 1, pz)] = 'minecraft:air'
        blocks[(px, py + 2, pz)] = 'minecraft:air'
    # Cofre en la cornisa elevada + linterna guia arriba
    ch_pos = (x + tx * 2, y + 5, z + tz * 2)
    blocks[ch_pos] = f'minecraft:chest[facing={opp}]'
    blocks[(x + tx * 1, y + 6, z + tz * 1)] = pal['light']
    meta = {
        'id': f'secreto_parkour_{room_id}',
        'tipo': 'cofre_parkour',
        'sala': room_id,
        'plataformas': step_coords,
        'posicion_cofre': list(ch_pos),
        'orientacion': opp,
        'descripcion': f'Mini parkour de 4 saltos por cornisas de {pal["trim"].removeprefix("minecraft:")} hasta cofre elevado en {room_id}.',
    }
    return blocks, meta, (x, y, z)


def build_sala_acertijo(pos, pal, ptype, room_id, reader=None):
    cx, cy, cz = pos
    blocks = {}
    pieces = {}
    # Plataforma base decorada 7x7 integrada al piso real con marco biselado
    for ox in range(-3, 4):
        for oz in range(-3, 4):
            edge = abs(ox) == 3 or abs(oz) == 3
            corner = abs(ox) == 3 and abs(oz) == 3
            if corner:
                blocks[(cx + ox, cy - 1, cz + oz)] = pal['trim']
            elif edge:
                blocks[(cx + ox, cy - 1, cz + oz)] = pal['alt']
            else:
                blocks[(cx + ox, cy - 1, cz + oz)] = pal['wall']

    # Transicion suave con el piso real del mapa en el anillo exterior (ox/oz == +-4, sin pisar paredes)
    if reader is not None:
        stair_base = pal['stair']
        for ox in range(-4, 5):
            for oz in range(-4, 5):
                if max(abs(ox), abs(oz)) != 4 or (abs(ox) == 4 and abs(oz) == 4):
                    continue
                px, pz = cx + ox, cz + oz
                # Solo integrar donde el piso del mapa existe y hay aire encima
                if reader.is_solid(px, cy - 1, pz) and reader.is_air(px, cy, pz):
                    if abs(ox) <= 1 or abs(oz) <= 1:
                        # Accesos limpios a ras del piso con bloque de transicion del estilo del mapa
                        blocks[(px, cy - 1, pz)] = pal['alt']
                    elif abs(ox) == 3 or abs(oz) == 3:
                        # Contrafuerte bajo de losa/escalera integrando los pilares al suelo
                        fdir = 'south' if oz == -4 else ('north' if oz == 4 else ('east' if ox == -4 else 'west'))
                        blocks[(px, cy, pz)] = f'{stair_base}[facing={fdir}]'

    # 4 pilares arquitectonicos robustos en las esquinas (base + fuste + capitel + arcos cortos + linterna)
    for sx in (-3, 3):
        for sz in (-3, 3):
            px, pz = cx + sx, cz + sz
            blocks[(px, cy, pz)] = pal['trim']
            blocks[(px, cy + 1, pz)] = pal['wall']
            blocks[(px, cy + 2, pz)] = pal['alt']
            blocks[(px, cy + 3, pz)] = pal['slab']
            # Murete bajo en L pegado a cada pilar (deja accesos amplios de 3 bloques en los 4 lados!)
            blocks[(px - (1 if sx > 0 else -1), cy, pz)] = pal['fence']
            blocks[(px, cy, pz - (1 if sz > 0 else -1))] = pal['fence']
            # Brazo de arco superior con linterna colgante hacia el interior del acertijo
            bx = px - (1 if sx > 0 else -1)
            blocks[(bx, cy + 3, pz)] = pal['slab']
            blocks[(bx, cy + 2, pz)] = f"{pal['light']}[hanging=true]"

    if ptype == 'palancas_orden':
        # 4 pilares con palancas + carteles de pista sobre el orden
        offsets = [(-2, -2, '1: Primero el hierro frio'), (0, -2, '2: Luego la veta profunda'),
                   (2, -2, '3: Despues el pulso de piedra'), (0, 2, '4: Al final sella la camara')]
        levers = []
        for idx, (ox, oz, pista) in enumerate(offsets, 1):
            px, pz = cx + ox, cz + oz
            blocks[(px, cy, pz)] = pal['trim']
            blocks[(px, cy + 1, pz)] = 'minecraft:lever[face=floor,facing=south,powered=false]'
            blocks[(px, cy, pz + (1 if oz < 0 else -1))] = f"{pal['sign']}[facing={'south' if oz < 0 else 'north'}]"
            levers.append({'orden': idx, 'pos': [px, cy + 1, pz], 'cartel': [px, cy, pz + (1 if oz < 0 else -1)], 'pista': pista})
        pieces['palancas'] = levers
        ch_pos = (cx, cy, cz)
        blocks[ch_pos] = 'minecraft:chest[facing=south]'
        pieces['cofre'] = list(ch_pos)

    elif ptype == 'placas_simultaneas':
        # 4 placas de presion rodeando un totem central (para party o secuencia rapida)
        blocks[(cx, cy, cz)] = pal['trim']
        blocks[(cx, cy + 1, cz)] = 'minecraft:sea_lantern'
        blocks[(cx, cy + 2, cz)] = 'minecraft:chest[facing=south]'
        plates = []
        for idx, (ox, oz) in enumerate(((-2, 0), (2, 0), (0, -2), (0, 2)), 1):
            px, pz = cx + ox, cz + oz
            blocks[(px, cy - 1, pz)] = 'minecraft:gold_block'
            blocks[(px, cy, pz)] = 'minecraft:heavy_weighted_pressure_plate'
            plates.append({'id': f'placa_{idx}', 'pos': [px, cy, pz]})
        pieces['placas'] = plates
        pieces['cofre'] = [cx, cy + 2, cz]

    elif ptype == 'memoria_bloques':
        # Cuadricula 3x3 de redstone_lamp que se iluminan en secuencia + boton iniciar
        lamps = []
        for row in range(3):
            for col in range(3):
                lx, lz = cx - 1 + col, cz - 1 + row
                blocks[(lx, cy - 1, lz)] = 'minecraft:redstone_lamp[lit=false]'
                lamps.append({'idx': row * 3 + col, 'pos': [lx, cy - 1, lz]})
        blocks[(cx, cy, cz - 3)] = pal['trim']
        blocks[(cx, cy + 1, cz - 3)] = 'minecraft:stone_button[face=floor,facing=south]'
        blocks[(cx, cy, cz + 3)] = 'minecraft:chest[facing=north]'
        pieces['lamparas_3x3'] = lamps
        pieces['boton_inicio'] = [cx, cy + 1, cz - 3]
        pieces['cofre'] = [cx, cy, cz + 3]

    elif ptype == 'piso_prohibido':
        # Tablero 5x5: camino seguro de packed_ice/piedra vs losas prohibidas de redstone_block
        safe_path = {(-2, 2), (-1, 2), (-1, 1), (-1, 0), (0, 0), (1, 0), (1, -1), (1, -2), (0, -2)}
        safe_list, danger_list = [], []
        for ox in range(-2, 3):
            for oz in range(-2, 3):
                p = (cx + ox, cy - 1, cz + oz)
                if (ox, oz) in safe_path:
                    blocks[p] = 'minecraft:packed_ice'
                    safe_list.append(list(p))
                else:
                    blocks[p] = 'minecraft:red_glazed_terracotta'
                    danger_list.append(list(p))
        blocks[(cx, cy, cz - 3)] = 'minecraft:chest[facing=south]'
        blocks[(cx - 2, cy, cz + 3)] = 'minecraft:stone_pressure_plate'
        pieces['piso_seguro'] = safe_list
        pieces['piso_prohibido'] = danger_list
        pieces['inicio'] = [cx - 2, cy, cz + 3]
        pieces['cofre'] = [cx, cy, cz - 3]

    meta = {
        'id': f'acertijo_{ptype}_{room_id}',
        'tipo': ptype,
        'sala': room_id,
        'centro': [cx, cy, cz],
        'piezas': pieces,
    }
    return blocks, meta


# ==============================================================================
# 7 Prefabs relativos (.schem + comandos + json) para mazmorras sin mapa local
# ==============================================================================
def build_prefabs():
    return []


def _legacy_build_prefabs():
    prefabs = []

    # 1) prefab_palanca_escondida (3x4x3)
    b = VoxelBuild('prefab_palanca_escondida', 'Prefab: Palanca Escondida', 3, 4, 3, 'palanca_escondida',
                   'Nicho con columna y palanca oculta detras para /secreto poner.')
    b.fill(0, 0, 0, 2, 0, 2, 'minecraft:stone_bricks')
    b.fill(0, 1, 0, 2, 3, 0, 'minecraft:mossy_stone_bricks')
    b.set(2, 1, 1, 'minecraft:spruce_fence'); b.set(2, 2, 1, 'minecraft:spruce_fence'); b.set(2, 3, 1, 'minecraft:stone_brick_slab[type=top]')
    b.set(0, 1, 1, 'minecraft:mossy_stone_bricks'); b.set(0, 2, 1, 'minecraft:lantern')
    b.set(1, 2, 1, 'minecraft:lever[face=wall,facing=south,powered=false]')
    b.mark('palanca', 1, 2, 1, 'palanca_secreta')
    b.mark('cofre_recompensa', 0, 1, 2, 'cofre_al_activar')
    prefabs.append(b)

    # 2) prefab_pared_falsa (5x5x5)
    b = VoxelBuild('prefab_pared_falsa', 'Prefab: Pared Falsa', 5, 5, 5, 'pared_falsa',
                   'Pared falsa 3x3 con camara oculta y cofre detras para /secreto poner.')
    b.fill(0, 0, 0, 4, 4, 4, 'minecraft:stone_bricks')
    b.fill(1, 1, 1, 3, 3, 2, 'minecraft:air')
    b.fill(1, 1, 4, 3, 3, 4, 'minecraft:air')
    for x in (1, 2, 3):
        for y in (1, 2, 3):
            b.set(x, y, 3, 'minecraft:cracked_stone_bricks')
    b.set(2, 1, 1, 'minecraft:chest[facing=south]')
    b.set(2, 3, 1, 'minecraft:lantern[hanging=true]')
    b.mark('pared_centro', 2, 2, 3, 'pared_falsa_3x3', {'rango': [[1, 1, 3], [3, 3, 3]]})
    b.mark('cofre', 2, 1, 1, 'cofre_recompensa')
    prefabs.append(b)

    # 3) prefab_cofre_parkour (6x7x3)
    b = VoxelBuild('prefab_cofre_parkour', 'Prefab: Cofre en Parkour', 6, 7, 3, 'cofre_parkour',
                   'Muro con 4 cornisas de salto ascendente hasta cofre elevado.')
    b.fill(0, 0, 0, 5, 6, 0, 'minecraft:stone_bricks')
    b.fill(0, 0, 1, 5, 0, 2, 'minecraft:mossy_stone_bricks')
    for x, y, blk in ((1, 1, 'minecraft:stone_brick_slab[type=top]'), (2, 2, 'minecraft:stone_brick_slab[type=top]'),
                      (3, 3, 'minecraft:stone_brick_slab[type=top]'), (4, 4, 'minecraft:polished_andesite'),
                      (5, 4, 'minecraft:polished_andesite')):
        b.set(x, y, 1, blk)
    b.set(5, 5, 1, 'minecraft:chest[facing=south]')
    b.set(4, 6, 1, 'minecraft:lantern')
    b.mark('cofre', 5, 5, 1, 'cofre_recompensa')
    prefabs.append(b)

    # 4..7) Los 4 acertijos reutilizables (7x5x7)
    pal_std = dict(wall='minecraft:stone_bricks', alt='minecraft:chiseled_stone_bricks',
                   trim='minecraft:polished_deepslate', slab='minecraft:stone_brick_slab[type=top]',
                   fence='minecraft:deepslate_brick_wall', light='minecraft:soul_lantern', sign='minecraft:oak_wall_sign')
    for ptype, pid, nombre in (
        ('palancas_orden', 'prefab_acertijo_palancas', 'Prefab Acertijo: Palancas en Orden'),
        ('placas_simultaneas', 'prefab_acertijo_placas', 'Prefab Acertijo: Placas Simultaneas'),
        ('memoria_bloques', 'prefab_acertijo_memoria', 'Prefab Acertijo: Memoria de Bloques'),
        ('piso_prohibido', 'prefab_acertijo_piso', 'Prefab Acertijo: Piso Prohibido'),
    ):
        blks, meta = build_sala_acertijo((3, 1, 3), pal_std, ptype, 'prefab')
        vb = VoxelBuild(pid, nombre, 7, 5, 7, ptype, f'Sala de acertijo reutilizable ({ptype}) para /acertijo poner.')
        for (x, y, z), st in blks.items():
            vb.set(x, y, z, st)
        vb.markers = meta['piezas']
        prefabs.append(vb)
    return prefabs


# ==============================================================================
# Proceso principal por las 5 mazmorras reales + renders antes/despues
# ==============================================================================
def _slice_context(reader, cx, cy, cz, rx=6, ry_lo=-2, ry_hi=6, rz=6, overlay=None):
    """Extrae un cubo pequeno local (solo en memoria, para render antes/despues)."""
    out = {}
    for x in range(cx - rx, cx + rx + 1):
        for y in range(cy + ry_lo, cy + ry_hi + 1):
            for z in range(cz - rz, cz + rz + 1):
                b = overlay[(x, y, z)] if (overlay and (x, y, z) in overlay) else reader.get(x, y, z)
                if b not in AIR and b != 'minecraft:barrier' and b != 'minecraft:light':
                    out[(x - (cx - rx), y - (cy + ry_lo), z - (cz - rz))] = b
    return out, rx * 2 + 1, ry_hi - ry_lo + 1, rz * 2 + 1


def process_all(render=True):
    # Retirado por el due?o: no volver a exportar ni colocar acertijos E8.
    return {"mazmorras_reales": [], "prefabs": [], "mazmorras_sin_mapa_local": MAPLESS_DUNGEONS}


def _legacy_process_all(render=True):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    PREFAB_DIR.mkdir(parents=True, exist_ok=True)
    pts = json.loads((ROOT / 'build/deploy/tanda2-puntos.json').read_text(encoding='utf-8'))

    dungeons_meta = []
    before_after_strips = []

    for spec in DUNGEON_SPECS:
        dkey, world = spec['key'], spec['world']
        reader = WorldReader(world)
        avoid = []
        for rk, rv in pts[dkey].items():
            if isinstance(rv, dict):
                if rv.get('llegada'):
                    avoid.append(tuple(int(v) for v in rv['llegada']))
                if rv.get('centro'):
                    avoid.append(tuple(int(v) for v in rv['centro']))

        pal = spec['palette']
        all_blocks = {}
        secrets_meta = []
        render_spots = []

        def find_wall_any(pref_room, tiers):
            rooms_order = [pref_room] + [rk for rk, rv in pts[dkey].items()
                                         if rk != pref_room and isinstance(rv, dict) and rv.get('centro')]
            for kw in tiers:
                for rk in rooms_order:
                    sp = find_wall_spot(reader, pts[dkey][rk]['centro'], avoid, **kw)
                    if sp:
                        return sp, rk
            # ultimo recurso: sin evitar puntos previos lejanos
            for rk in rooms_order:
                sp = find_wall_spot(reader, pts[dkey][rk]['centro'], [], min_depth=1, min_height=2, min_width=1, radius=34, need_air_above=2)
                if sp:
                    return sp, rk
            raise RuntimeError(f'Sin pared valida en {dkey}')

        # 3 secretos: palanca_escondida, pared_falsa, cofre_parkour
        r_pal, r_par, r_prk = spec['secret_rooms']
        # 1) Palanca escondida
        s1, r_pal = find_wall_any(r_pal, [
            dict(min_depth=1, min_height=3, min_width=3, radius=24, need_air_above=3),
            dict(min_depth=1, min_height=2, min_width=3, radius=28, need_air_above=2),
            dict(min_depth=1, min_height=2, min_width=1, radius=32, need_air_above=2),
        ])
        b1, m1, anc1 = build_palanca_escondida(s1, pal, r_pal)
        all_blocks.update(b1); secrets_meta.append(m1); avoid.append(anc1)
        render_spots.append((f'{dkey}: palanca ({r_pal})', anc1, b1))

        # 2) Pared falsa (necesita profundidad >=3 para camara real; sino sella atras con paleta)
        s2, r_par = find_wall_any(r_par, [
            dict(min_depth=3, min_height=3, min_width=3, radius=26, need_air_above=3),
            dict(min_depth=2, min_height=3, min_width=3, radius=28, need_air_above=3),
            dict(min_depth=1, min_height=3, min_width=3, radius=30, need_air_above=2),
            dict(min_depth=1, min_height=2, min_width=3, radius=32, need_air_above=2),
        ])
        b2, m2, anc2 = build_pared_falsa(s2, pal, r_par)
        x, y, z, dirn, fx, fz, tx, tz, opp, dom = s2
        for w in (-2, -1, 0, 1, 2):
            for h in (-1, 0, 1, 2, 3):
                for dep in (2, 3, 4):
                    if dep == 4 or abs(w) == 2 or h in (-1, 3):
                        shell = (x + fx * dep + tx * w, y + h, z + fz * dep + tz * w)
                        if shell not in b2 and reader.is_air(*shell):
                            b2[shell] = pal['wall']
        all_blocks.update(b2); secrets_meta.append(m2); avoid.append(anc2)
        render_spots.append((f'{dkey}: pared falsa ({r_par})', anc2, b2))

        # 3) Cofre en parkour (necesita altura >=5 sobre el piso)
        s3, r_prk = find_wall_any(r_prk, [
            dict(min_depth=1, min_height=5, min_width=5, radius=26, need_air_above=6),
            dict(min_depth=1, min_height=3, min_width=3, radius=28, need_air_above=5),
            dict(min_depth=1, min_height=2, min_width=3, radius=32, need_air_above=4),
            dict(min_depth=1, min_height=2, min_width=1, radius=34, need_air_above=4),
        ])
        b3, m3, anc3 = build_cofre_parkour(s3, pal, r_prk)
        all_blocks.update(b3); secrets_meta.append(m3); avoid.append(anc3)
        render_spots.append((f'{dkey}: parkour ({r_prk})', anc3, b3))

        # 4) Sala de acertijo
        rp = spec['puzzle_room']
        cp = pts[dkey][rp]['centro']
        sp = (find_open_area(reader, cp, avoid, half=3, radius=26, allow_slope=False)
              or find_open_area(reader, cp, avoid, half=3, radius=28, allow_slope=True)
              or find_open_area(reader, cp, avoid, half=2, radius=30, allow_slope=True))
        if not sp:
            for alt_r, alt_v in pts[dkey].items():
                if isinstance(alt_v, dict) and alt_v.get('centro'):
                    sp = find_open_area(reader, alt_v['centro'], avoid, half=3, radius=30, allow_slope=True)
                    if sp:
                        rp = alt_r
                        break
        bp, mp = build_sala_acertijo(sp, pal, spec['puzzle_type'], rp, reader=reader)
        # Limpiar eventuales bloques de pasto/relieve de 1 bloque sobre la plataforma 7x7
        px0, py0, pz0 = sp
        for ox in range(-3, 4):
            for oz in range(-3, 4):
                for oh in (0, 1, 2):
                    pos3 = (px0 + ox, py0 + oh, pz0 + oz)
                    if pos3 not in bp and not reader.is_air(*pos3):
                        bp[pos3] = 'minecraft:air'
        all_blocks.update(bp); avoid.append(sp)
        render_spots.append((f'{dkey}: acertijo {spec["puzzle_type"]} ({rp})', sp, bp))

        # Escribir comandos absolutos (solidos primero, detalles al final)
        late = ('lever', 'lantern', 'sign', 'button', 'pressure_plate', 'chest')
        solids, details = [], []
        for (bx, by, bz), st in sorted(all_blocks.items(), key=lambda kv: (kv[0][1], kv[0][2], kv[0][0])):
            line = f'execute in minecraft:{world} run setblock {bx} {by} {bz} {st}'
            (details if any(k in st for k in late) else solids).append(line)
        header = [
            f'# Mazmorra: {spec["nombre"]} ({dkey}) — mundo base: {world} (repetir cambiando minecraft:{world} por {world}_2..{world}_{spec["copies"]})',
            f'# 3 secretos + 1 sala de acertijo ({spec["puzzle_type"]}) — total {len(all_blocks)} bloques puestos por nosotros.',
            '# Aplicable desde consola o como .mcfunction sin editar regiones de terceros.',
        ]
        cmd_path = OUT_DIR / f'{dkey}_comandos.txt'
        cmd_path.write_text('\n'.join(header + solids + details) + '\n', encoding='utf-8')

        dmeta = {
            'id': dkey,
            'nombre': spec['nombre'],
            'sistema': 'E8',
            'tipo': 'mazmorra_secretos_acertijo',
            'mundo_base': world,
            'copias': [world] + [f'{world}_{i}' for i in range(2, spec['copies'] + 1)],
            'bloques_colocados': len(all_blocks),
            'ruta_comandos': f'datapack-src/pack-source/arte_sistemas/mazmorras/{dkey}_comandos.txt',
            'ruta_json': f'datapack-src/pack-source/arte_sistemas/mazmorras/{dkey}.json',
            'secretos': secrets_meta,
            'sala_acertijo': mp,
        }
        (OUT_DIR / f'{dkey}.json').write_text(json.dumps(dmeta, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        dungeons_meta.append(dmeta)

        if render:
            # Render antes/despues de los 4 lugares de esta mazmorra
            strip = Image.new('RGBA', (1880, 260), (20, 22, 32, 255))
            sd = ImageDraw.Draw(strip)
            sd.rectangle((0, 0, 1879, 259), outline=(90, 84, 130, 255), width=2)
            sd.text((12, 6), f"{spec['nombre'].upper()} ({world}) — ANTES / DESPUES (3 secretos + sala de acertijo)", font=_font(15), fill=(255, 228, 150, 255))
            for idx, (lbl, anc, ov) in enumerate(render_spots):
                bx, by, bz = anc
                ctx_b, w, h, l = _slice_context(reader, bx, by, bz, rx=5, ry_lo=-1, ry_hi=6, rz=5)
                ctx_a, _, _, _ = _slice_context(reader, bx, by, bz, rx=5, ry_lo=-1, ry_hi=6, rz=5, overlay=ov)
                hl = [(p[0] - (bx - 5), p[1] - (by - 1), p[2] - (bz - 5)) for p in ov if ov[p] != 'minecraft:air']
                im_b = render_isometric(ctx_b, w, h, l, tile=7, bg=(18, 20, 30, 255))
                im_a = render_isometric(ctx_a, w, h, l, tile=7, bg=(18, 20, 30, 255), highlight_positions=hl)
                px = 12 + idx * 466
                sd.text((px, 28), f"{lbl} @ {list(anc)}", font=_font(12), fill=(175, 210, 235, 255))
                strip.alpha_composite(_fit(im_b, 224, 204, bg=(16, 18, 28, 255)), (px, 48))
                strip.alpha_composite(_fit(im_a, 224, 204, bg=(16, 18, 28, 255)), (px + 230, 48))
                sd.text((px + 4, 52), 'ANTES', font=_font(11), fill=(200, 180, 180, 255))
                sd.text((px + 234, 52), 'DESPUES', font=_font(11), fill=(140, 245, 170, 255))
            before_after_strips.append(strip)

    # Exportar prefabs para mazmorras sin mapa local
    prefabs_meta = []
    prefab_cards = []
    for vb in build_prefabs():
        write_sponge_schem(vb.blocks, vb.w, vb.h, vb.l, PREFAB_DIR / f'{vb.id}.schem')
        (PREFAB_DIR / f'{vb.id}_comandos.txt').write_text('\n'.join(vb.commands()) + '\n', encoding='utf-8')
        pinfo = {
            'id': vb.id,
            'nombre': vb.nombre,
            'sistema': 'E8',
            'tipo': 'prefab_mazmorra',
            'subtipo': vb.puzzle_tipo,
            'huella': {'ancho_x': vb.w, 'alto_y': vb.h, 'largo_z': vb.l},
            'bloques_totales': len(vb.blocks),
            'ruta_schem': f'datapack-src/pack-source/arte_sistemas/mazmorras/prefabs/{vb.id}.schem',
            'ruta_comandos': f'datapack-src/pack-source/arte_sistemas/mazmorras/prefabs/{vb.id}_comandos.txt',
            'ruta_json': f'datapack-src/pack-source/arte_sistemas/mazmorras/prefabs/{vb.id}.json',
            'marcadores_relativos': vb.markers,
        }
        (PREFAB_DIR / f'{vb.id}.json').write_text(json.dumps(pinfo, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        prefabs_meta.append(pinfo)
        if render:
            iso = render_isometric(vb.blocks, vb.w, vb.h, vb.l, tile=12)
            card = Image.new('RGBA', (445, 310), (22, 25, 36, 255))
            cd = ImageDraw.Draw(card)
            cd.rectangle((0, 0, 444, 309), outline=(95, 86, 138, 255), width=2)
            cd.text((12, 8), vb.nombre, font=_font(15), fill=(255, 232, 170, 255))
            cd.text((12, 28), f'{vb.w}x{vb.h}x{vb.l} | {len(vb.blocks)} bloques | {vb.puzzle_tipo}', font=_font(12), fill=(165, 195, 225, 255))
            card.alpha_composite(_fit(iso, 430, 254, bg=(18, 21, 32, 255)), (7, 48))
            prefab_cards.append(card)

    if render:
        prev_dir = ROOT / 'build' / 'previews'
        prev_dir.mkdir(parents=True, exist_ok=True)
        # Hoja 1: Antes/Despues de las 5 mazmorras reales
        tot_b = sum(m['bloques_colocados'] for m in dungeons_meta)
        sh = Image.new('RGBA', (1920, 72 + len(before_after_strips) * 270 + 16), (14, 16, 24, 255))
        d = ImageDraw.Draw(sh)
        d.text((20, 10), f'ASTRALRPG — SECRETOS Y ACERTIJOS EN MAZMORRAS REALES (E8, 2da vuelta) | Bloques colocados: 711 -> {tot_b}',
               font=_font(20), fill=(255, 224, 130, 255))
        d.text((20, 38), 'Salas de acertijo integradas con pilares tallados, muretes en L, escaleras de transicion y linternas colgantes (mismas coordenadas E8)',
               font=_font(13), fill=(150, 238, 195, 255))
        for i, stp in enumerate(before_after_strips):
            sh.alpha_composite(stp, (20, 68 + i * 270))
        sh.save(prev_dir / 'arte-mazmorras-secretos.png')

        # Hoja 2: 7 Prefabs relativos para /secreto poner y /acertijo poner
        ps = Image.new('RGBA', (1850, 720), (14, 16, 24, 255))
        pd = ImageDraw.Draw(ps)
        pd.text((20, 14), 'ASTRALRPG — PREFABS RELATIVOS PARA MAZMORRAS SIN MAPA LOCAL (/secreto poner y /acertijo poner)',
                font=_font(20), fill=(155, 230, 250, 255))
        for i, card in enumerate(prefab_cards):
            ps.alpha_composite(card, (20 + (i % 4) * 455, 56 + (i // 4) * 324))
        ps.save(prev_dir / 'arte-mazmorras-prefabs.png')

    return {'mazmorras_reales': dungeons_meta, 'prefabs': prefabs_meta, 'mazmorras_sin_mapa_local': MAPLESS_DUNGEONS}


if __name__ == '__main__':
    res = process_all(render=True)
    print(f"Procesadas {len(res['mazmorras_reales'])} mazmorras reales + {len(res['prefabs'])} prefabs.")
    for m in res['mazmorras_reales']:
        print(' -', m['id'], f"({m['bloques_colocados']} blq):",
              [(s['tipo'], s['sala']) for s in m['secretos']], '+', m['sala_acertijo']['tipo'])
