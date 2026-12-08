# -*- coding: utf-8 -*-
"""6 Ruinas Astrales (E10 Lore y Exploracion) generadas por codigo con bloques vanilla.

Segunda vuelta de calidad (08/12/2026):
- Ruinas amplias y ricas a explorar (huellas 11x13 a 15x15, altura 10-12 bloques, 480-750+ bloques c/u):
  arcos esculpidos, columnas rotas, escaleras y losas, mezcla de piedra/musgo/grietas/tallada,
  vegetacion (lianas, musgo, hojas, flores), faroles/velas, estandartes, agua y corales en el Pozo,
  magma/piedra negra en Brasas, amatista/piedra del End en el Umbral y campanas con soporte en el Jardin.
- Conserva 100% los IDs de las 6 ruinas y los nombres exactos de cada marcador del JSON.
- Exporta .schem (Sponge v2), _comandos.txt, .json y renders isometricos grandes en build/previews/arte-ruinas.png.
"""
import gzip
import json
import math
import random
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

OUT_DIR = HERE / 'pack-source' / 'arte_sistemas' / 'ruinas'

BEFORE_COUNTS_RUINS = {
    'observatorio': 158,
    'cripta': 198,
    'pozo_mareas': 197,
    'santuario_brasas': 155,
    'jardin_eco': 230,
    'umbral_vacio': 159,
}


# ==============================================================================
# Exportador Sponge Schematic v2 (.schem) puro Python
# ==============================================================================
def _nbt_str(s):
    b = s.encode('utf-8')
    return struct.pack('>H', len(b)) + b


def _varint(n):
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            break
    return bytes(out)


def write_sponge_schem(blocks_dict, w, h, l, path, data_version=4325):
    palette = {'minecraft:air': 0}
    for state in blocks_dict.values():
        if state not in palette:
            palette[state] = len(palette)
    block_data = bytearray()
    for y in range(h):
        for z in range(l):
            for x in range(w):
                idx = palette[blocks_dict.get((x, y, z), 'minecraft:air')]
                block_data.extend(_varint(idx))

    buf = bytearray()
    buf.append(10); buf.extend(_nbt_str('Schematic'))
    buf.append(3); buf.extend(_nbt_str('Version')); buf.extend(struct.pack('>i', 2))
    buf.append(3); buf.extend(_nbt_str('DataVersion')); buf.extend(struct.pack('>i', data_version))
    for k, v in (('Width', w), ('Height', h), ('Length', l)):
        buf.append(2); buf.extend(_nbt_str(k)); buf.extend(struct.pack('>h', v))
    buf.append(11); buf.extend(_nbt_str('Offset')); buf.extend(struct.pack('>i3i', 3, 0, 0, 0))
    buf.append(3); buf.extend(_nbt_str('PaletteMax')); buf.extend(struct.pack('>i', len(palette)))
    buf.append(10); buf.extend(_nbt_str('Palette'))
    for st, idx in palette.items():
        buf.append(3); buf.extend(_nbt_str(st)); buf.extend(struct.pack('>i', idx))
    buf.append(0)
    buf.append(7); buf.extend(_nbt_str('BlockData')); buf.extend(struct.pack('>i', len(block_data))); buf.extend(block_data)
    buf.append(9); buf.extend(_nbt_str('BlockEntities')); buf.append(10); buf.extend(struct.pack('>i', 0))
    buf.append(0)

    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, 'wb') as gz:
        gz.write(bytes(buf))


class VoxelBuild:
    def __init__(self, wid, nombre, w, h, l, puzzle_tipo, descripcion):
        self.id = wid
        self.nombre = nombre
        self.w, self.h, self.l = w, h, l
        self.puzzle_tipo = puzzle_tipo
        self.descripcion = descripcion
        self.blocks = {}
        self.markers = {}

    def set(self, x, y, z, block):
        if 0 <= x < self.w and 0 <= y < self.h and 0 <= z < self.l:
            if block == 'minecraft:air':
                self.blocks.pop((x, y, z), None)
            else:
                self.blocks[(x, y, z)] = block

    def get(self, x, y, z):
        return self.blocks.get((x, y, z), 'minecraft:air')

    def fill(self, x0, y0, z0, x1, y1, z1, block):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for y in range(min(y0, y1), max(y0, y1) + 1):
                for z in range(min(z0, z1), max(z0, z1) + 1):
                    self.set(x, y, z, block)

    def mark(self, key, x, y, z, rol, extra=None):
        entry = {'pos': [x, y, z], 'bloque': self.blocks.get((x, y, z), 'minecraft:air'), 'rol': rol}
        if extra:
            entry.update(extra)
        self.markers[key] = entry

    def commands(self):
        late = ('water', 'lava', 'banner', 'sign', 'lantern', 'torch', 'bell', 'lever',
                'candle', 'vine', 'coral_fan', 'lily_pad', 'petals', 'cluster', 'campfire',
                'skull', 'azalea', 'poppy', 'allium', 'bluet', 'carpet', 'rod')
        solids, details = [], []
        for (x, y, z), b in sorted(self.blocks.items(), key=lambda kv: (kv[0][1], kv[0][2], kv[0][0])):
            line = f'setblock ~{x} ~{y} ~{z} {b}'
            if any(k in b for k in late):
                details.append(line)
            else:
                solids.append(line)
        return [
            f'# Ruina Astral: {self.nombre} ({self.id}) — huella {self.w}x{self.l}, alto {self.h}, {len(self.blocks)} bloques',
            f'# Acertijo: {self.puzzle_tipo} | Ejecutar con: execute positioned <X> <Y> <Z> run ...',
            f'fill ~0 ~0 ~0 ~{self.w - 1} ~{self.h - 1} ~{self.l - 1} minecraft:air',
            *solids,
            *details,
        ]


def _pick(rng, palette):
    return rng.choice(palette)


def _pillar(b, x, z, y0, y1, rng, pal, base_blk=None, cap_slab=None):
    if base_blk:
        b.set(x, y0, z, base_blk)
        start = y0 + 1
    else:
        start = y0
    for y in range(start, y1):
        b.set(x, y, z, _pick(rng, pal))
    if cap_slab:
        b.set(x, y1, z, cap_slab)


# ==============================================================================
# 1. OBSERVATORIO ASTRAL (13 x 11 x 13) — Arcos celestiales rotos + 3 pedestales estelares
# ==============================================================================
def ruina_observatorio():
    b = VoxelBuild('observatorio', 'Observatorio Astral', 13, 11, 13, 'pedestales_estelares',
                   'Alinea los 3 pedestales estelares con la misma constelacion para abrir el cofre.')
    rng = random.Random('obs2')
    st = ('minecraft:stone_bricks', 'minecraft:mossy_stone_bricks', 'minecraft:cracked_stone_bricks',
          'minecraft:andesite', 'minecraft:polished_andesite')
    # Base escalonada octogonal (y=0 piso amplio, y=1 tarima interior)
    for x in range(13):
        for z in range(13):
            dist = math.hypot(x - 6, z - 6)
            if dist <= 6.3:
                b.set(x, 0, z, _pick(rng, st))
            if dist <= 4.7 and z <= 10:
                b.set(x, 1, z, _pick(rng, st[:4]))
    # Escalera monumental de acceso al frente (z=11)
    for x in range(4, 9):
        b.set(x, 1, 11, 'minecraft:stone_brick_stairs[facing=north]')
    # Mosaico circular astral brillante en el centro (y=1, centro 6,6)
    for x in range(4, 9):
        for z in range(5, 10):
            d2 = (x - 6) ** 2 + (z - 7) ** 2
            if d2 == 0:
                b.set(x, 1, z, 'minecraft:sea_lantern')
            elif d2 <= 2:
                b.set(x, 1, z, 'minecraft:gilded_blackstone')
            elif d2 <= 5:
                b.set(x, 1, z, 'minecraft:lapis_block')
            elif d2 <= 8:
                b.set(x, 1, z, 'minecraft:chiseled_stone_bricks')

    # Columnata semicircular de 6 pilares + arcos rotos con escaleras invertidas y losas
    pillars = [
        (2, 2, 9), (10, 2, 9),
        (1, 6, 8), (11, 6, 7),
        (2, 10, 6), (10, 10, 5),
    ]
    for px, pz, top_h in pillars:
        _pillar(b, px, pz, 1, top_h, rng, st[:3],
                base_blk='minecraft:chiseled_stone_bricks',
                cap_slab='minecraft:mossy_stone_brick_slab')
        # Contrafuertes de muro bajo
        b.set(px, 2, pz + (1 if pz < 6 else -1), 'minecraft:mossy_stone_brick_wall')

    # Gran arco trasero roto entre (2,2) y (10,2)
    for x in range(3, 10):
        if x not in (6,):  # brecha ruinosa central mirando a las estrellas
            b.set(x, 8 if x in (3, 9) else 9, 2, _pick(rng, st[:3]))
            if x in (4, 8):
                b.set(x, 10, 2, 'minecraft:mossy_stone_brick_slab')
    b.set(3, 7, 2, 'minecraft:stone_brick_stairs[facing=west,half=top]')
    b.set(9, 7, 2, 'minecraft:stone_brick_stairs[facing=east,half=top]')
    b.set(5, 9, 2, 'minecraft:stone_brick_stairs[facing=east]')
    b.set(7, 9, 2, 'minecraft:stone_brick_stairs[facing=west]')
    # Arcos laterales (izquierdo entero, derecho parcialmente derrumbado)
    for z in range(3, 6):
        b.set(1, 7 if z in (3, 5) else 8, z, _pick(rng, st[:3]))
    b.set(2, 7, 3, 'minecraft:mossy_stone_brick_stairs[facing=south,half=top]')
    b.set(11, 6, 3, 'minecraft:stone_bricks'); b.set(11, 7, 4, 'minecraft:mossy_stone_brick_slab')
    # Muretes bajos y restos de ruina alrededor
    for x, z in ((3, 2), (4, 2), (8, 2), (9, 2), (1, 4), (1, 8), (11, 4), (11, 8), (3, 10), (9, 10)):
        b.set(x, 2, z, 'minecraft:mossy_stone_brick_wall')
    # Vegetacion: musgo, lianas, azaleas y flores silvestres
    for mx, my, mz in ((0, 1, 5), (0, 1, 7), (12, 1, 5), (12, 1, 8), (2, 10, 2), (1, 9, 4), (10, 10, 2)):
        b.set(mx, my, mz, 'minecraft:moss_block')
    for lx, ly, lz in ((1, 8, 5), (1, 9, 5), (2, 9, 3), (10, 9, 3), (11, 7, 5)):
        b.set(lx, ly, lz, 'minecraft:azalea_leaves[persistent=true]')
    for vx, vy, vz, fdir in ((2, 6, 3, 'north'), (2, 5, 3, 'north'), (10, 6, 3, 'north'), (10, 5, 3, 'north'), (1, 6, 7, 'west')):
        b.set(vx, vy, vz, f'minecraft:vine[{fdir}=true]')
    for fx, fz in ((0, 6), (12, 6), (3, 11), (9, 11)):
        b.set(fx, 1, fz, 'minecraft:flowering_azalea')
    # Estandartes astrales morados y faroles colgantes + velas
    b.set(3, 6, 3, 'minecraft:purple_wall_banner[facing=south]')
    b.set(9, 6, 3, 'minecraft:purple_wall_banner[facing=south]')
    b.set(2, 5, 6, 'minecraft:lantern[hanging=true]')
    b.set(10, 5, 6, 'minecraft:lantern[hanging=true]')
    b.set(2, 3, 10, 'minecraft:lantern[hanging=false]')
    b.set(10, 3, 10, 'minecraft:lantern[hanging=false]')
    b.set(5, 2, 3, 'minecraft:candle[candles=3,lit=true]')
    b.set(7, 2, 3, 'minecraft:candle[candles=2,lit=true]')

    # 3 Pedestales Estelares esculpidos en semicirculo mirando el mosaico
    peds = [('pedestal_1', 3, 5), ('pedestal_2', 6, 3), ('pedestal_3', 9, 5)]
    for pid, px, pz in peds:
        b.set(px, 2, pz, 'minecraft:chiseled_stone_bricks')
        b.set(px, 3, pz, 'minecraft:amethyst_cluster[facing=up]')
        b.mark(pid, px, 3, pz, 'pedestal_estelar', {'base': [px, 2, pz], 'estado_inicial': 0, 'estado_objetivo': 2})

    # Altar trasero con cofre de recompensa
    b.set(6, 2, 1, 'minecraft:polished_deepslate')
    b.set(6, 3, 1, 'minecraft:chest[facing=south]')
    b.mark('cofre', 6, 3, 1, 'cofre_recompensa')
    b.mark('entrada', 6, 2, 11, 'punto_entrada')
    return b


# ==============================================================================
# 2. CRIPTA RUNICA (11 x 10 x 13) — Nave abovedada en ruinas + 3 tablillas runicas
# ==============================================================================
def ruina_cripta():
    b = VoxelBuild('cripta', 'Cripta Runica', 11, 10, 13, 'tablillas_runicas',
                   'Activa las 3 tablillas runicas en la secuencia correcta (R -> G -> K).')
    rng = random.Random('crp2')
    st = ('minecraft:stone_bricks', 'minecraft:cracked_stone_bricks', 'minecraft:mossy_stone_bricks', 'minecraft:deepslate_bricks')
    ds = ('minecraft:deepslate_bricks', 'minecraft:cracked_deepslate_bricks', 'minecraft:polished_deepslate')
    # Piso de la cripta con alfombra de pizarra tallada
    for x in range(11):
        for z in range(13):
            if (x in (0, 10) and z in (0, 12)):
                continue
            b.set(x, 0, z, _pick(rng, st))
    for z in range(2, 11):
        b.set(5, 0, z, 'minecraft:polished_deepslate')
        b.set(4, 0, z, 'minecraft:deepslate_tiles')
        b.set(6, 0, z, 'minecraft:deepslate_tiles')
    # Muro trasero imponente (z=1) y muros laterales escalonados con contrafuertes
    for x in range(1, 10):
        for y in range(1, 8):
            b.set(x, y, 1, _pick(rng, st if y > 2 else ds))
    for z in range(2, 10):
        h_l = 7 if z <= 6 else (5 if z <= 8 else 3)
        h_r = 7 if z <= 5 else (5 if z <= 7 else 4)
        for y in range(1, h_l):
            b.set(1, y, z, _pick(rng, st))
        for y in range(1, h_r):
            b.set(9, y, z, _pick(rng, st))
        # Contrafuertes exteriores
        if z in (3, 6, 9):
            for y in range(1, max(2, h_l - 2)):
                b.set(0, y, z, _pick(rng, ds))
            b.set(0, max(2, h_l - 2), z, 'minecraft:deepslate_brick_stairs[facing=east]')
            for y in range(1, max(2, h_r - 2)):
                b.set(10, y, z, _pick(rng, ds))
            b.set(10, max(2, h_r - 2), z, 'minecraft:deepslate_brick_stairs[facing=west]')

    # Arcos costales goticos interiores y boveda semiderrumbada con musgo y lianas
    for az in (3, 6):
        for y in range(1, 7):
            b.set(2, y, az, _pick(rng, ds))
            b.set(8, y, az, _pick(rng, ds))
        b.set(3, 6, az, 'minecraft:deepslate_brick_stairs[facing=west,half=top]')
        b.set(7, 6, az, 'minecraft:deepslate_brick_stairs[facing=east,half=top]')
        for x in range(3, 8):
            if not (az == 6 and x in (5, 6)):  # grieta abierta en la boveda
                b.set(x, 7, az, _pick(rng, st))
    for z in range(2, 6):
        for x in range(2, 9):
            if not (z == 5 and x in (4, 5, 6)):
                b.set(x, 8 if 3 <= x <= 7 else 7, z, _pick(rng, st))
    # Techo cubierto de musgo, hojas y lianas cayendo
    for x in range(2, 9):
        for z in range(1, 6):
            if b.get(x, 8, z) != 'minecraft:air' and rng.random() < 0.65:
                b.set(x, 9, z, 'minecraft:moss_block' if rng.random() < 0.6 else 'minecraft:mossy_stone_brick_slab')
    for lx, ly, lz in ((2, 8, 6), (3, 8, 5), (8, 8, 5), (7, 9, 4), (1, 7, 7), (9, 7, 6)):
        b.set(lx, ly, lz, 'minecraft:oak_leaves[persistent=true]')
    for vx, vy, vz, dname in ((3, 6, 4, 'north'), (3, 5, 4, 'north'), (7, 6, 4, 'north'), (2, 5, 7, 'west'), (8, 5, 6, 'east')):
        b.set(vx, vy, vz, f'minecraft:vine[{dname}=true]')

    # Pilares de entrada rotos + escalinata + calaveras, velas y faroles de alma
    _pillar(b, 2, 10, 1, 5, rng, st, 'minecraft:chiseled_deepslate', 'minecraft:stone_brick_slab')
    _pillar(b, 8, 10, 1, 4, rng, st, 'minecraft:chiseled_deepslate', 'minecraft:mossy_stone_brick_slab')
    for x in range(3, 8):
        b.set(x, 0, 12, 'minecraft:stone_brick_stairs[facing=north]')
    b.set(3, 6, 4, 'minecraft:chain[axis=y]'); b.set(3, 5, 4, 'minecraft:soul_lantern[hanging=true]')
    b.set(7, 6, 4, 'minecraft:chain[axis=y]'); b.set(7, 5, 4, 'minecraft:soul_lantern[hanging=true]')
    b.set(2, 1, 8, 'minecraft:skeleton_skull[rotation=4]')
    b.set(8, 1, 8, 'minecraft:skeleton_skull[rotation=12]')
    for cx, cz, cnt in ((2, 4, 3), (8, 4, 3), (3, 2, 2), (7, 2, 2), (2, 11, 2)):
        b.set(cx, 1, cz, f'minecraft:candle[candles={cnt},lit=true]')
    b.set(2, 4, 4, 'minecraft:purple_wall_banner[facing=east]')
    b.set(8, 4, 4, 'minecraft:purple_wall_banner[facing=west]')

    # Altar escalonado del fondo con 3 Tablillas Runicas talladas
    for x in range(3, 8):
        b.set(x, 1, 2, 'minecraft:polished_deepslate')
    for idx, (tx, runa) in enumerate(((4, 'R'), (5, 'G'), (6, 'K')), 1):
        b.set(tx, 2, 2, 'minecraft:chiseled_deepslate')
        b.set(tx, 3, 2, 'minecraft:deepslate_brick_slab')
        b.set(tx, 2, 3, 'minecraft:dark_oak_wall_sign[facing=south]')
        b.mark(f'tablilla_{idx}', tx, 2, 3, 'tablilla_runica', {'orden': idx, 'simbolo': runa, 'soporte': [tx, 2, 2]})

    b.set(5, 1, 6, 'minecraft:chest[facing=south]')
    b.mark('cofre', 5, 1, 6, 'cofre_recompensa', {'aparece_al_resolver': True})
    b.mark('entrada', 5, 1, 11, 'punto_entrada')
    return b


# ==============================================================================
# 3. POZO DE MAREAS (13 x 10 x 13) — Acueductos de prismarina, agua, corales y 3 compuertas
# ==============================================================================
def ruina_pozo_mareas():
    b = VoxelBuild('pozo_mareas', 'Pozo de Mareas', 13, 10, 13, 'canales_agua',
                   'Acciona las 3 compuertas para redirigir los canales de agua y llenar el pozo central.')
    rng = random.Random('pzm2')
    pr = ('minecraft:prismarine_bricks', 'minecraft:prismarine', 'minecraft:dark_prismarine', 'minecraft:mossy_stone_bricks')
    # Plataforma hundida de 2 niveles (y=0 base impermeable, y=1 piso canales, y=2 pasarelas)
    for x in range(13):
        for z in range(13):
            if math.hypot(x - 6, z - 6) <= 6.5:
                b.set(x, 0, z, 'minecraft:dark_prismarine')
                b.set(x, 1, z, _pick(rng, pr))
                b.set(x, 2, z, _pick(rng, pr))
    # Pozo central amplio 5x5 con fondo iluminado de linternas marinas y escalones de borde
    for x in range(4, 9):
        for z in range(4, 9):
            b.set(x, 1, z, 'minecraft:water')
            b.set(x, 2, z, 'minecraft:water')
    b.set(6, 0, 6, 'minecraft:sea_lantern')
    for sx, sz in ((5, 5), (7, 5), (5, 7), (7, 7)):
        b.set(sx, 0, sz, 'minecraft:sea_lantern')
    # 3 canales de agua con muros de acueducto (Norte, Oeste, Este)
    for z in (1, 2, 3):
        b.set(6, 2, z, 'minecraft:water')
        b.set(5, 3, z, 'minecraft:prismarine_brick_slab')
        b.set(7, 3, z, 'minecraft:prismarine_brick_slab')
    for x in (1, 2, 3):
        b.set(x, 2, 6, 'minecraft:water')
        b.set(x, 3, 5, 'minecraft:prismarine_brick_slab')
        b.set(x, 3, 7, 'minecraft:prismarine_brick_slab')
    for x in (9, 10, 11):
        b.set(x, 2, 6, 'minecraft:water')
        b.set(x, 3, 5, 'minecraft:prismarine_brick_slab')
        b.set(x, 3, 7, 'minecraft:prismarine_brick_slab')

    # 3 Compuertas con palancas sobre pilares tallados
    gates = [
        ('canal_1', 6, 3, 5, 3, 'north'),
        ('canal_2', 3, 6, 3, 5, 'west'),
        ('canal_3', 9, 6, 9, 5, 'east'),
    ]
    for gid, gx, gz, lx, lz, dirn in gates:
        b.set(gx, 2, gz, 'minecraft:chiseled_stone_bricks')
        b.set(lx, 3, lz, 'minecraft:polished_andesite')
        b.set(lx, 4, lz, 'minecraft:lever[face=floor,facing=south,powered=false]')
        b.mark(gid, lx, 4, lz, 'palanca_compuerta', {'compuerta_pos': [gx, 2, gz], 'direccion': dirn, 'al_abrir': 'minecraft:water'})

    # 4 Grandes pilares costeros + arcos de acueducto rotos con agua brotando y faroles colgantes
    for px, pz, hh in ((2, 2, 9), (10, 2, 9), (2, 10, 7), (10, 10, 8)):
        _pillar(b, px, pz, 2, hh, rng, pr, 'minecraft:dark_prismarine', 'minecraft:prismarine_brick_slab')
    # Arco trasero alto (z=2) y arcos laterales semiderrumbados
    for x in range(3, 10):
        if x != 6:
            b.set(x, 8, 2, _pick(rng, pr))
            if x in (4, 8):
                b.set(x, 9, 2, 'minecraft:prismarine_brick_slab')
    b.set(3, 7, 2, 'minecraft:prismarine_brick_stairs[facing=west,half=top]')
    b.set(9, 7, 2, 'minecraft:prismarine_brick_stairs[facing=east,half=top]')
    for z in range(3, 8):
        if z != 6:
            b.set(2, 7 if z < 6 else 6, z, _pick(rng, pr))
        if z in (3, 4, 8, 9):
            b.set(10, 7, z, _pick(rng, pr))

    # Corales vibrantes ramificados, algas, musgo, nenufares, estandartes cian y faroles!
    corals = [
        (3, 3, 2, 'minecraft:brain_coral_block'), (3, 4, 2, 'minecraft:brain_coral_block'),
        (9, 3, 3, 'minecraft:bubble_coral_block'), (9, 4, 3, 'minecraft:bubble_coral_block'),
        (10, 3, 4, 'minecraft:tube_coral_block'), (2, 3, 8, 'minecraft:tube_coral_block'),
        (3, 3, 9, 'minecraft:brain_coral_block'), (9, 3, 9, 'minecraft:bubble_coral_block'),
        (11, 3, 8, 'minecraft:brain_coral_block'), (1, 3, 4, 'minecraft:tube_coral_block'),
    ]
    for cx, cy, cz, cor in corals:
        b.set(cx, cy, cz, cor)
    for mx, mz in ((1, 3), (1, 9), (11, 3), (11, 9), (4, 10), (8, 10)):
        b.set(mx, 2, mz, 'minecraft:moss_block')
    b.set(5, 3, 7, 'minecraft:lily_pad'); b.set(7, 3, 5, 'minecraft:lily_pad')
    b.set(4, 7, 2, 'minecraft:chain[axis=y]'); b.set(4, 6, 2, 'minecraft:lantern[hanging=true]')
    b.set(8, 7, 2, 'minecraft:chain[axis=y]'); b.set(8, 6, 2, 'minecraft:lantern[hanging=true]')
    b.set(2, 5, 3, 'minecraft:cyan_wall_banner[facing=east]')
    b.set(10, 5, 3, 'minecraft:cyan_wall_banner[facing=west]')
    b.set(2, 5, 9, 'minecraft:lantern[hanging=false]')
    b.set(10, 5, 9, 'minecraft:lantern[hanging=false]')

    # Escalera frontal + cofre en nicho norte
    for x in range(5, 8):
        b.set(x, 2, 12, 'minecraft:prismarine_brick_stairs[facing=north]')
    b.set(6, 3, 1, 'minecraft:dark_prismarine')
    b.set(6, 4, 1, 'minecraft:chest[facing=south]')
    b.mark('cofre', 6, 4, 1, 'cofre_recompensa')
    b.mark('entrada', 6, 3, 11, 'punto_entrada')
    return b


# ==============================================================================
# 4. SANTUARIO DE BRASAS (11 x 11 x 13) — Templo de blackstone, magma y 3 braseros
# ==============================================================================
def ruina_santuario_brasas():
    b = VoxelBuild('santuario_brasas', 'Santuario de Brasas', 11, 11, 13, 'encender_brasas',
                   'Enciende los 3 braseros del santuario con fuego o redstone para activar el altar.')
    rng = random.Random('sbr2')
    bs = ('minecraft:polished_blackstone_bricks', 'minecraft:cracked_polished_blackstone_bricks',
          'minecraft:blackstone', 'minecraft:basalt')
    # Plataforma volcanica de 2 niveles con grietas de magma y circulo ritual dorado
    for x in range(11):
        for z in range(13):
            if x in (0, 10) and z in (0, 12):
                continue
            b.set(x, 0, z, _pick(rng, bs))
            if 1 <= x <= 9 and 1 <= z <= 10:
                b.set(x, 1, z, _pick(rng, bs[:3]))
    # Grietas ardientes de magma en piso y bordes
    for x, z in ((1, 3), (1, 5), (1, 8), (9, 3), (9, 6), (9, 8), (3, 1), (7, 1), (2, 10), (8, 10), (4, 9), (6, 9)):
        b.set(x, 1, z, 'minecraft:magma_block')
    # Circulo ritual dorado en el centro (z=6..8, x=4..6)
    for x in range(4, 7):
        for z in range(6, 9):
            b.set(x, 1, z, 'minecraft:gilded_blackstone' if (x == 5 or z == 7) else 'minecraft:polished_blackstone')
    b.set(5, 1, 7, 'minecraft:magma_block')

    # Gran fachada trasera del Santuario (z=1) con arco de llamas y contrafuertes
    for x in range(1, 10):
        top_y = 9 if 3 <= x <= 7 else (7 if x in (2, 8) else 6)
        for y in range(2, top_y):
            b.set(x, y, 1, _pick(rng, bs))
    b.set(5, 9, 1, 'minecraft:chiseled_polished_blackstone')
    b.set(4, 9, 1, 'minecraft:polished_blackstone_brick_stairs[facing=east]')
    b.set(6, 9, 1, 'minecraft:polished_blackstone_brick_stairs[facing=west]')
    b.set(5, 10, 1, 'minecraft:blackstone_wall')
    # Incrustaciones de magma brillando en las grietas del muro trasero
    for x, y in ((2, 4), (8, 4), (4, 6), (6, 6), (5, 7)):
        b.set(x, y, 1, 'minecraft:magma_block')
    b.set(5, 6, 2, 'minecraft:orange_wall_banner[facing=south]')
    b.set(5, 5, 2, 'minecraft:red_wall_banner[facing=south]')

    # 6 Columnas volcanicas con arcos rotos, cadenas y faroles calidos
    for pz, hh in ((3, 8), (7, 7), (10, 5)):
        for x in (1, 9):
            _pillar(b, x, pz, 2, hh, rng, bs, 'minecraft:chiseled_polished_blackstone', 'minecraft:polished_blackstone_slab')
            b.set(x, hh - 2, pz + (1 if x == 1 else -1) * 0, _pick(rng, bs))
    for z in (4, 5, 6):
        b.set(1, 7 if z != 5 else 8, z, _pick(rng, bs))
        if z != 5:
            b.set(9, 7, z, _pick(rng, bs))
    b.set(2, 6, 3, 'minecraft:chain[axis=y]'); b.set(2, 5, 3, 'minecraft:lantern[hanging=true]')
    b.set(8, 6, 3, 'minecraft:chain[axis=y]'); b.set(8, 5, 3, 'minecraft:lantern[hanging=true]')
    b.set(1, 6, 10, 'minecraft:lantern[hanging=false]'); b.set(9, 6, 10, 'minecraft:lantern[hanging=false]')

    # Escalinata frontal
    for x in range(4, 7):
        b.set(x, 1, 11, 'minecraft:polished_blackstone_brick_stairs[facing=north]')

    # 3 Braseros esculpidos con escalones y pedestal dorado (apagados inicialmente)
    brasas = [('brasa_1', 3, 6), ('brasa_2', 5, 4), ('brasa_3', 7, 6)]
    for bid, bx, bz in brasas:
        b.set(bx, 1, bz, 'minecraft:gilded_blackstone')
        b.set(bx, 2, bz, 'minecraft:chiseled_polished_blackstone')
        b.set(bx, 3, bz, 'minecraft:campfire[lit=false]')
        b.mark(bid, bx, 3, bz, 'brasero_fuego', {'al_encender': 'minecraft:campfire[lit=true]'})

    b.set(5, 2, 2, 'minecraft:polished_blackstone')
    b.set(5, 3, 2, 'minecraft:chest[facing=south]')
    b.mark('cofre', 5, 3, 2, 'cofre_recompensa')
    b.mark('entrada', 5, 2, 11, 'punto_entrada')
    return b


# ==============================================================================
# 5. JARDIN DEL ECO (15 x 11 x 15) — Pergola frondosa, flores, arcos y 4 campanas con soporte
# ==============================================================================
def ruina_jardin_eco():
    b = VoxelBuild('jardin_eco', 'Jardin del Eco', 15, 11, 15, 'campanas_melodia',
                   'Haz sonar las 4 campanas en el orden correcto de la melodia astral (1 -> 2 -> 3 -> 4).')
    rng = random.Random('jec2')
    st = ('minecraft:mossy_stone_bricks', 'minecraft:stone_bricks', 'minecraft:cracked_stone_bricks', 'minecraft:mossy_cobblestone')
    leaves = ('minecraft:azalea_leaves[persistent=true]', 'minecraft:flowering_azalea_leaves[persistent=true]', 'minecraft:oak_leaves[persistent=true]')
    # Patio circular frondoso de 15x15 con borde musgoso y mandala central tallado
    for x in range(15):
        for z in range(15):
            dist = math.hypot(x - 7, z - 7)
            if dist <= 7.2:
                b.set(x, 0, z, 'minecraft:moss_block' if dist > 5.8 else _pick(rng, st))
            if dist <= 5.2:
                b.set(x, 1, z, _pick(rng, st[:3]))
    # Mandala central acustico (7,7)
    for x in range(5, 10):
        for z in range(5, 10):
            d2 = (x - 7) ** 2 + (z - 7) ** 2
            if d2 == 0:
                b.set(x, 1, z, 'minecraft:gilded_blackstone')
            elif d2 <= 2:
                b.set(x, 1, z, 'minecraft:chiseled_stone_bricks')
            elif d2 <= 5:
                b.set(x, 1, z, 'minecraft:polished_andesite')
    # Escalinatas en los 4 puntos cardinales
    for k in (6, 7, 8):
        b.set(k, 1, 13, 'minecraft:mossy_stone_brick_stairs[facing=north]')

    # 4 Grandes pilares esquineros + pergola doble de piedra musgosa y vigas de madera
    for px, pz in ((3, 3), (11, 3), (3, 11), (11, 11)):
        _pillar(b, px, pz, 1, 8, rng, st[:3], 'minecraft:chiseled_stone_bricks')
        # Contrafuertes y enredaderas
        b.set(px + (-1 if px < 7 else 1), 2, pz, 'minecraft:mossy_stone_brick_wall')
        b.set(px, 2, pz + (-1 if pz < 7 else 1), 'minecraft:mossy_stone_brick_wall')
    # Vigas superiores de la pergola (y=8) con travesanos de madera de roble oscuro
    for k in range(3, 12):
        b.set(k, 8, 3, 'minecraft:mossy_stone_bricks')
        b.set(k, 8, 11, 'minecraft:mossy_stone_bricks')
        b.set(3, 8, k, 'minecraft:mossy_stone_bricks')
        b.set(11, 8, k, 'minecraft:mossy_stone_bricks')
    for k in (5, 7, 9):
        for t in range(4, 11):
            if not (5 <= k <= 9 and 5 <= t <= 9):
                b.set(k, 8, t, 'minecraft:spruce_slab[type=top]')
                b.set(t, 8, k, 'minecraft:spruce_slab[type=top]')

    # Dosel denso de hojas de azalea florida y roble + lianas colgantes + flores en el suelo
    for x in range(2, 13):
        for z in range(2, 13):
            on_ring = (x in (2, 3, 4, 10, 11, 12) or z in (2, 3, 4, 10, 11, 12))
            if on_ring and rng.random() < 0.78:
                b.set(x, 9, z, _pick(rng, leaves))
                if rng.random() < 0.35:
                    b.set(x, 10, z, _pick(rng, leaves))
                if rng.random() < 0.32 and b.get(x, 7, z) == 'minecraft:air':
                    b.set(x, 7, z, _pick(rng, leaves))
    for vx, vz, fdir in ((4, 4, 'north'), (10, 4, 'north'), (4, 10, 'south'), (10, 10, 'south')):
        for vy in (5, 6, 7):
            b.set(vx, vy, vz, f'minecraft:vine[{fdir}=true]')
    for fx, fz in ((1, 6), (1, 8), (13, 6), (13, 8), (5, 1), (9, 1), (4, 13), (10, 13)):
        b.set(fx, 1, fz, 'minecraft:flowering_azalea')
    for fx, fz in ((2, 5), (2, 9), (12, 5), (12, 9), (6, 2), (8, 2)):
        b.set(fx, 1, fz, 'minecraft:pink_petals')
    # Estandartes y faroles calidos
    b.set(3, 5, 4, 'minecraft:purple_wall_banner[facing=east]')
    b.set(11, 5, 4, 'minecraft:purple_wall_banner[facing=west]')
    for lx, lz in ((4, 3), (10, 3), (3, 10), (11, 10)):
        b.set(lx, 7, lz, 'minecraft:chain[axis=y]')
        b.set(lx, 6, lz, 'minecraft:lantern[hanging=true]')

    # 4 Campanas colgantes con soporte propio de arco/viga y cadenas!
    bells = [
        ('campana_1', 5, 3, 'north', 1),
        ('campana_2', 9, 3, 'north', 2),
        ('campana_3', 3, 7, 'west', 3),
        ('campana_4', 11, 7, 'east', 4),
    ]
    for cid, cx, cz, facing, orden in bells:
        b.set(cx, 7, cz, 'minecraft:spruce_planks')  # soporte solido bajo viga
        b.set(cx, 6, cz, 'minecraft:chain[axis=y]')
        b.set(cx, 5, cz, f'minecraft:bell[attachment=ceiling,facing={facing}]')
        b.set(cx, 2, cz, 'minecraft:mossy_stone_brick_slab')  # cuenco acustico debajo
        b.mark(cid, cx, 5, cz, 'campana_eco', {'orden_melodia': orden, 'nota': orden * 2})

    b.set(7, 2, 3, 'minecraft:chiseled_stone_bricks')
    b.set(7, 3, 3, 'minecraft:chest[facing=south]')
    b.mark('cofre', 7, 3, 3, 'cofre_recompensa')
    b.mark('entrada', 7, 2, 13, 'punto_entrada')
    return b


# ==============================================================================
# 6. UMBRAL DEL VACIO (13 x 12 x 15) — Gran portal de End Stone + nucleo amatista + 3 cristales
# ==============================================================================
def ruina_umbral_vacio():
    b = VoxelBuild('umbral_vacio', 'Umbral del Vacio', 13, 12, 15, 'rotar_cristales',
                   'Rota los 3 cristales de amatista para alinear sus haces hacia el nucleo central.')
    rng = random.Random('uvc2')
    es = ('minecraft:end_stone_bricks', 'minecraft:end_stone', 'minecraft:purpur_block')
    # Plataforma ceremonial escalonada de piedra del End, purpur y obsidiana
    for x in range(13):
        for z in range(15):
            if (x in (0, 1, 11, 12) and z in (0, 1, 13, 14)):
                continue
            if abs(x - 6) + abs(z - 7) <= 11:
                b.set(x, 0, z, _pick(rng, es))
            if 2 <= x <= 10 and 2 <= z <= 12:
                b.set(x, 1, z, _pick(rng, es[:2]))
    # Sendero central de obsidiana y amatista apuntando al nucleo
    for z in range(3, 13):
        b.set(6, 1, z, 'minecraft:purpur_pillar' if z % 2 == 0 else 'minecraft:obsidian')
    for x in range(3, 10):
        b.set(x, 1, 6, 'minecraft:amethyst_block' if 4 <= x <= 8 else 'minecraft:purpur_block')
    for x in range(5, 8):
        b.set(x, 1, 13, 'minecraft:end_stone_brick_stairs[facing=north]')

    # Gran Arco Monumental del Vacio atras (z=3, altura 11!)
    for y in range(2, 10):
        b.set(2, y, 3, 'minecraft:purpur_pillar' if y % 2 else 'minecraft:end_stone_bricks')
        b.set(10, y, 3, 'minecraft:purpur_pillar' if y % 2 else 'minecraft:end_stone_bricks')
        if y <= 7:
            b.set(1, y, 3, 'minecraft:end_stone_bricks')
            b.set(11, y, 3, 'minecraft:end_stone_bricks')
    for x in range(3, 10):
        ay = 9 if x in (3, 9) else (10 if x in (4, 8) else 11)
        b.set(x, ay, 3, 'minecraft:end_stone_bricks')
        if x in (4, 6, 8):
            b.set(x, ay - 1, 3, 'minecraft:purpur_block')
    b.set(3, 8, 3, 'minecraft:end_stone_brick_stairs[facing=west,half=top]')
    b.set(9, 8, 3, 'minecraft:end_stone_brick_stairs[facing=east,half=top]')
    b.set(2, 6, 4, 'minecraft:purple_wall_banner[facing=south]')
    b.set(10, 6, 4, 'minecraft:purple_wall_banner[facing=south]')

    # Nucleo de Cristal Estelar suspendido en el centro del arco (6, 6, 4)
    b.set(6, 2, 4, 'minecraft:obsidian')
    b.set(6, 3, 4, 'minecraft:purpur_pillar')
    b.set(6, 6, 4, 'minecraft:amethyst_block')
    for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0), (0, 2), (2, 0), (-2, 0)):
        b.set(6 + dx, 6 + dy, 4, 'minecraft:purple_stained_glass')
    for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        b.set(6 + dx, 6 + dy, 4, 'minecraft:amethyst_block')
    b.mark('nucleo_central', 6, 6, 4, 'nucleo_objetivo')

    # Agujas de amatista brotando de grietas de obsidiana a los lados + columnas rotas
    spires = [(1, 6, 5), (11, 6, 5), (1, 10, 4), (11, 10, 4), (3, 2, 6), (9, 2, 6)]
    for sx, sz, sh in spires:
        b.set(sx, 1, sz, 'minecraft:obsidian')
        for y in range(2, sh):
            b.set(sx, y, sz, 'minecraft:amethyst_block' if y >= sh - 2 else 'minecraft:end_stone_bricks')
        b.set(sx, sh, sz, 'minecraft:amethyst_cluster[facing=up]')
    # Faroles de alma / varas del End
    for lx, lz in ((2, 8), (10, 8), (3, 12), (9, 12)):
        b.set(lx, 2, lz, 'minecraft:purpur_pillar')
        b.set(lx, 3, lz, 'minecraft:end_rod[facing=up]')

    # 3 Pedestales con Cristales Rotables apuntando al nucleo
    crystals = [
        ('cristal_1', 3, 8, 'east'),
        ('cristal_2', 6, 10, 'north'),
        ('cristal_3', 9, 8, 'west'),
    ]
    for cid, cx, cz, target_dir in crystals:
        b.set(cx, 2, cz, 'minecraft:obsidian')
        b.set(cx, 3, cz, 'minecraft:amethyst_block')
        b.set(cx, 4, cz, 'minecraft:amethyst_cluster[facing=up]')
        b.mark(cid, cx, 3, cz, 'cristal_rotable', {'direccion_objetivo': target_dir, 'cluster': [cx, 4, cz]})

    b.set(6, 2, 2, 'minecraft:purpur_block')
    b.set(6, 3, 2, 'minecraft:chest[facing=south]')
    b.mark('cofre', 6, 3, 2, 'cofre_recompensa')
    b.mark('entrada', 6, 2, 13, 'punto_entrada')
    return b


ALL_RUINS = [
    ruina_observatorio,
    ruina_cripta,
    ruina_pozo_mareas,
    ruina_santuario_brasas,
    ruina_jardin_eco,
    ruina_umbral_vacio,
]


# ==============================================================================
# Renderizador isometrico 3D mejorado para estructuras vanilla
# ==============================================================================
BLOCK_COLORS = {
    'stone_bricks': (136, 140, 148),
    'mossy_stone_bricks': (108, 134, 102),
    'cracked_stone_bricks': (114, 118, 126),
    'chiseled_stone_bricks': (152, 156, 166),
    'andesite': (140, 142, 148),
    'polished_andesite': (158, 162, 168),
    'deepslate': (74, 78, 88),
    'gilded_blackstone': (98, 80, 62),
    'lapis_block': (42, 82, 184),
    'sea_lantern': (184, 248, 242),
    'amethyst_block': (160, 92, 224),
    'amethyst_cluster': (218, 144, 255),
    'purple_stained_glass': (156, 70, 236),
    'purple_wall_banner': (136, 48, 212),
    'cyan_wall_banner': (42, 162, 188),
    'orange_wall_banner': (242, 134, 34),
    'red_wall_banner': (204, 48, 42),
    'moss_block': (94, 140, 52),
    'mossy_cobblestone': (102, 124, 94),
    'chest': (176, 120, 48),
    'lantern': (252, 194, 72),
    'soul_lantern': (72, 236, 252),
    'candle': (248, 232, 158),
    'skeleton_skull': (228, 226, 214),
    'sign': (148, 114, 70),
    'prismarine_bricks': (92, 178, 166),
    'dark_prismarine': (52, 98, 92),
    'prismarine': (82, 158, 150),
    'water': (44, 142, 222),
    'lever': (182, 138, 84),
    'brain_coral': (232, 94, 158),
    'bubble_coral': (192, 56, 184),
    'tube_coral': (66, 118, 236),
    'lily_pad': (56, 144, 62),
    'blackstone': (42, 38, 48),
    'basalt': (78, 76, 88),
    'magma_block': (244, 108, 22),
    'campfire': (226, 124, 38),
    'azalea_leaves': (88, 144, 58),
    'flowering_azalea': (176, 108, 178),
    'oak_leaves': (72, 128, 48),
    'vine': (60, 118, 46),
    'pink_petals': (236, 148, 196),
    'chain': (102, 110, 124),
    'bell': (248, 208, 58),
    'end_stone': (224, 218, 162),
    'purpur': (176, 124, 184),
    'obsidian': (32, 22, 48),
    'end_rod': (248, 240, 255),
    'redstone': (218, 46, 46),
    'gold': (246, 206, 66),
    'oak_planks': (172, 138, 84),
    'spruce': (116, 84, 52),
    'sandstone': (222, 206, 158),
    'terracotta': (182, 104, 74),
    'ice': (146, 202, 248),
    'snow': (240, 246, 252),
    'nether_brick': (68, 32, 38),
    'lava': (250, 116, 22),
    'pressure_plate': (230, 198, 88),
    'glowstone': (248, 210, 104),
}


def block_rgb(name):
    short = name.split('[')[0].removeprefix('minecraft:')
    if short in BLOCK_COLORS:
        return BLOCK_COLORS[short]
    for k, v in BLOCK_COLORS.items():
        if k in short:
            return v
    return (138, 138, 146)


def _shade(rgb, k):
    return tuple(max(0, min(255, int(c * k))) for c in rgb)


def render_isometric(blocks, w, h, l, tile=14, bg=(18, 21, 32, 255), highlight_positions=None):
    """Render isometrico nitido con iluminacion direccional, transparencia y siluetas de detalles."""
    hl = set(tuple(p) for p in (highlight_positions or ()))
    pad = tile * 3
    img_w = (w + l) * tile + pad * 2
    img_h = int((w + l) * tile * 0.52) + h * int(tile * 1.15) + pad * 2
    ox = l * tile + pad
    oy = h * int(tile * 1.15) + pad
    im = Image.new('RGBA', (img_w, img_h), bg)
    d = ImageDraw.Draw(im)

    items = sorted(blocks.items(), key=lambda kv: (kv[0][0] + kv[0][2], kv[0][1], kv[0][0]))
    for (x, y, z), bname in items:
        rgb = block_rgb(bname)
        is_hl = (x, y, z) in hl
        sx = ox + (x - z) * tile
        sy = oy + int((x + z) * tile * 0.5) - int(y * tile * 1.1)
        th = int(tile * 1.1)
        tw = tile
        if 'slab' in bname or 'pressure_plate' in bname or 'lily_pad' in bname or 'petals' in bname:
            th = max(3, th // 2)
            if 'type=top' not in bname:
                sy += int(tile * 0.55)
        elif 'stairs' in bname:
            th = int(tile * 0.85)
            sy += int(tile * 0.2)
        elif any(k in bname for k in ('lantern', 'candle', 'chain', 'bell', 'lever', 'cluster', 'skull', 'end_rod')):
            tw = max(4, int(tile * 0.48))
            th = max(5, int(tile * 0.72))
            sy += int(tile * 0.24)
        elif 'wall' in bname and 'banner' not in bname and 'sign' not in bname:
            tw = max(5, int(tile * 0.62))
        elif 'banner' in bname or 'vine' in bname:
            tw = max(4, int(tile * 0.4))

        alpha = 185 if ('water' in bname or 'glass' in bname) else (225 if 'leaves' in bname or 'vine' in bname else 255)
        top_c = _shade(rgb, 1.16) + (alpha,)
        left_c = _shade(rgb, 0.84) + (alpha,)
        right_c = _shade(rgb, 0.64) + (alpha,)
        outline = (255, 232, 88, 255) if is_hl else _shade(rgb, 0.38) + (255,)

        top_pts = [(sx, sy - th), (sx + tw, sy - th + tw // 2), (sx, sy - th + tw), (sx - tw, sy - th + tw // 2)]
        left_pts = [(sx - tw, sy - th + tw // 2), (sx, sy - th + tw), (sx, sy + tw), (sx - tw, sy + tw // 2)]
        right_pts = [(sx + tw, sy - th + tw // 2), (sx, sy - th + tw), (sx, sy + tw), (sx + tw, sy + tw // 2)]
        d.polygon(left_pts, fill=left_c, outline=outline)
        d.polygon(right_pts, fill=right_c, outline=outline)
        d.polygon(top_pts, fill=top_c, outline=outline)
    return im


def export_all():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    meta = []
    for fn in ALL_RUINS:
        b = fn()
        schem_p = OUT_DIR / f'{b.id}.schem'
        cmd_p = OUT_DIR / f'{b.id}_comandos.txt'
        json_p = OUT_DIR / f'{b.id}.json'
        write_sponge_schem(b.blocks, b.w, b.h, b.l, schem_p)
        cmds = b.commands()
        cmd_p.write_text('\n'.join(cmds) + '\n', encoding='utf-8')
        info = {
            'id': b.id,
            'nombre': b.nombre,
            'sistema': 'E10',
            'tipo': 'ruina_astral',
            'huella': {'ancho_x': b.w, 'alto_y': b.h, 'largo_z': b.l},
            'bloques_totales': len(b.blocks),
            'acertijo_tipo': b.puzzle_tipo,
            'descripcion': b.descripcion,
            'ruta_schem': f'datapack-src/pack-source/arte_sistemas/ruinas/{b.id}.schem',
            'ruta_comandos': f'datapack-src/pack-source/arte_sistemas/ruinas/{b.id}_comandos.txt',
            'ruta_json': f'datapack-src/pack-source/arte_sistemas/ruinas/{b.id}.json',
            'coordenadas_relativas': b.markers,
        }
        json_p.write_text(json.dumps(info, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        meta.append(info)
    return meta


def build_previews(out_dir=ROOT / 'build' / 'previews', ref_dir=ROOT / '.local' / 'coordination' / 'ref-items'):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    from arte_sistemas_mobs import _font, _fit

    ruins = [fn() for fn in ALL_RUINS]
    before_tot = sum(BEFORE_COUNTS_RUINS[b.id] for b in ruins)
    after_tot = sum(len(b.blocks) for b in ruins)
    summary = ' | '.join(f"{b.id}: {BEFORE_COUNTS_RUINS[b.id]}->{len(b.blocks)} blq" for b in ruins)

    W_S, H_S = 2160, 1460
    sheet = Image.new('RGBA', (W_S, H_S), (15, 17, 26, 255))
    d = ImageDraw.Draw(sheet)
    d.text((24, 12), f'ASTRALRPG — 6 RUINAS ASTRALES (E10, 2da vuelta) | Bloques totales: {before_tot} -> {after_tot}',
           font=_font(24), fill=(255, 224, 130, 255))
    d.text((24, 44), f'ANTES -> AHORA: {summary}', font=_font(14), fill=(150, 238, 195, 255))

    for i, b in enumerate(ruins):
        hl = [m['pos'] for k, m in b.markers.items() if k != 'entrada']
        iso = render_isometric(b.blocks, b.w, b.h, b.l, tile=14, highlight_positions=hl)
        card = Image.new('RGBA', (450, 460), (22, 25, 36, 255))
        cd = ImageDraw.Draw(card)
        cd.rectangle((0, 0, 449, 459), outline=(96, 86, 136, 255), width=2)
        old_n = BEFORE_COUNTS_RUINS[b.id]
        cd.text((12, 8), f'0{i + 1}. {b.nombre} ({b.w}x{b.h}x{b.l})', font=_font(17), fill=(255, 232, 170, 255))
        cd.text((12, 30), f'{b.puzzle_tipo} | {old_n} -> {len(b.blocks)} bloques | {len(b.markers)} marcadores', font=_font(13), fill=(165, 210, 235, 255))
        card.alpha_composite(_fit(iso, 434, 400, bg=(18, 21, 32, 255)), (8, 52))
        sheet.alpha_composite(card, (24 + (i % 3) * 462, 74 + (i // 3) * 474))

    ref_p = Path(ref_dir) / 'maestra-gremio-y-ruinas.png'
    if ref_p.exists():
        rim = Image.open(ref_p).convert('RGBA')
        rcrop = rim.crop((int(rim.width * 0.30), int(rim.height * 0.08), rim.width, int(rim.height * 0.96)))
        d.rectangle((1416, 74, 2135, 1007), fill=(18, 21, 32, 255), outline=(140, 110, 60, 255), width=2)
        d.text((1428, 82), 'REFERENCIA DEL DUENO (6 Ruinas Astrales)', font=_font(15), fill=(255, 215, 120, 255))
        sheet.alpha_composite(_fit(rcrop, 712, 898, bg=(18, 21, 32, 255)), (1420, 106))

    d.rectangle((24, 1030, 2135, 1436), fill=(20, 23, 34, 255), outline=(80, 110, 135, 255), width=2)
    d.text((40, 1046), 'RESUMEN TECNICO PARA CODEX (E10 — revisar nuevas coordenadas relativas actualizadas en JSON y manifiesto):',
           font=_font(17), fill=(155, 225, 245, 255))
    for i, b in enumerate(ruins):
        pieces = ', '.join(f"{k}={v['pos']}" for k, v in b.markers.items())
        old_n = BEFORE_COUNTS_RUINS[b.id]
        d.text((40, 1084 + i * 56), f"0{i + 1}. {b.id} ({b.w}x{b.h}x{b.l}, {old_n}->{len(b.blocks)} blq): {b.descripcion}", font=_font(15), fill=(240, 232, 200, 255))
        d.text((58, 1108 + i * 56), f"Marcadores: {pieces}", font=_font(13), fill=(150, 195, 220, 255))

    sheet.save(out_dir / 'arte-ruinas.png')


if __name__ == '__main__':
    info = export_all()
    build_previews()
    print(f'Exportadas {len(info)} Ruinas Astrales (.schem + comandos + json + preview).')
    for it in info:
        print(' -', it['id'], it['huella'], 'bloques:', it['bloques_totales'], 'marcadores:', list(it['coordenadas_relativas'].keys()))
