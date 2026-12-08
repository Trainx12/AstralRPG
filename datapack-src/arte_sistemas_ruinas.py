# -*- coding: utf-8 -*-
"""6 Ruinas Astrales (E10 Lore y Exploracion) generadas por codigo con bloques vanilla.

Huellas exactas de la referencia (maestra-gremio-y-ruinas.png):
  1. observatorio     (9x11)  — 3 pedestales estelares a alinear
  2. cripta           (7x9)   — 3 tablillas runicas en secuencia
  3. pozo_mareas      (9x9)   — 3 canales de agua hacia el pozo central
  4. santuario_brasas (7x11)  — 3 brasas a encender
  5. jardin_eco       (11x11) — 4 campanas (carrillones) en orden melodico
  6. umbral_vacio     (9x13)  — 3 cristales que rotan hacia el nucleo central

Por cada ruina exporta en datapack-src/pack-source/arte_sistemas/ruinas/:
  - <id>.schem         (Sponge Schematic v2 gzipped NBT compatible con WorldEdit)
  - <id>_comandos.txt  (comandos setblock ~x ~y ~z relativos, aplicables por funcion/consola)
  - <id>.json          (huella, coordenadas relativas de cada pieza del acertijo y cofre)
Y render isometrico 3D comparativo en build/previews/arte-ruinas.png.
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


# ==============================================================================
# Exportador Sponge Schematic v2 (.schem) puro Python (sin dependencias externas)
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
    """Escribe un archivo .schem Sponge v2 valido para WorldEdit.
    blocks_dict: {(x, y, z): 'minecraft:...'}.
    """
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
    # Root TAG_Compound "Schematic"
    buf.append(10); buf.extend(_nbt_str('Schematic'))
    # Version = 2 (TAG_Int)
    buf.append(3); buf.extend(_nbt_str('Version')); buf.extend(struct.pack('>i', 2))
    # DataVersion (TAG_Int)
    buf.append(3); buf.extend(_nbt_str('DataVersion')); buf.extend(struct.pack('>i', data_version))
    # Width, Height, Length (TAG_Short)
    for k, v in (('Width', w), ('Height', h), ('Length', l)):
        buf.append(2); buf.extend(_nbt_str(k)); buf.extend(struct.pack('>h', v))
    # Offset (TAG_Int_Array) = [0, 0, 0]
    buf.append(11); buf.extend(_nbt_str('Offset')); buf.extend(struct.pack('>i3i', 3, 0, 0, 0))
    # PaletteMax (TAG_Int)
    buf.append(3); buf.extend(_nbt_str('PaletteMax')); buf.extend(struct.pack('>i', len(palette)))
    # Palette (TAG_Compound)
    buf.append(10); buf.extend(_nbt_str('Palette'))
    for st, idx in palette.items():
        buf.append(3); buf.extend(_nbt_str(st)); buf.extend(struct.pack('>i', idx))
    buf.append(0)
    # BlockData (TAG_Byte_Array)
    buf.append(7); buf.extend(_nbt_str('BlockData')); buf.extend(struct.pack('>i', len(block_data))); buf.extend(block_data)
    # BlockEntities (empty TAG_List of TAG_Compound)
    buf.append(9); buf.extend(_nbt_str('BlockEntities')); buf.append(10); buf.extend(struct.pack('>i', 0))
    # End root
    buf.append(0)

    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, 'wb') as gz:
        gz.write(bytes(buf))


# ==============================================================================
# Helper de construccion voxel
# ==============================================================================
class VoxelBuild:
    def __init__(self, wid, nombre, w, h, l, puzzle_tipo, descripcion):
        self.id = wid
        self.nombre = nombre
        self.w, self.h, self.l = w, h, l
        self.puzzle_tipo = puzzle_tipo
        self.descripcion = descripcion
        self.blocks = {}
        self.markers = {}   # nombre -> {'pos': [x,y,z], 'bloque': ..., 'rol': ...}

    def set(self, x, y, z, block):
        if 0 <= x < self.w and 0 <= y < self.h and 0 <= z < self.l:
            if block == 'minecraft:air':
                self.blocks.pop((x, y, z), None)
            else:
                self.blocks[(x, y, z)] = block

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
        """Comandos relativos setblock ~x ~y ~z, con solidos primero y decoracion/liquidos al final."""
        late = ('water', 'lava', 'banner', 'sign', 'lantern', 'torch', 'bell', 'lever',
                'candle', 'vine', 'coral', 'lily_pad', 'petals', 'cluster', 'campfire', 'skull')
        solids, details = [], []
        for (x, y, z), b in sorted(self.blocks.items(), key=lambda kv: (kv[0][1], kv[0][2], kv[0][0])):
            line = f'setblock ~{x} ~{y} ~{z} {b}'
            if any(k in b for k in late):
                details.append(line)
            else:
                solids.append(line)
        return [
            f'# Ruina Astral: {self.nombre} ({self.id}) — huella {self.w}x{self.l}, alto {self.h}',
            f'# Acertijo: {self.puzzle_tipo} | Ejecutar con: execute positioned <X> <Y> <Z> run ...',
            f'fill ~0 ~0 ~0 ~{self.w - 1} ~{self.h - 1} ~{self.l - 1} minecraft:air',
            *solids,
            *details,
        ]


def _pick(rng, palette):
    return rng.choice(palette)


# ==============================================================================
# 1. OBSERVATORIO (9 x 11, h=8) — 3 pedestales estelares + arcos musgosos
# ==============================================================================
def ruina_observatorio():
    b = VoxelBuild('observatorio', 'Observatorio Astral', 9, 8, 11, 'pedestales_estelares',
                   'Alinea los 3 pedestales estelares con la misma constelacion para abrir el cofre.')
    rng = random.Random('obs')
    st = ('minecraft:stone_bricks', 'minecraft:mossy_stone_bricks', 'minecraft:cracked_stone_bricks', 'minecraft:andesite')
    # Plataforma irregular redondeada 9x11
    for x in range(9):
        for z in range(11):
            if (x in (0, 8) and z in (0, 10)):
                continue
            b.set(x, 0, z, _pick(rng, st))
    # Mosaico circular dorado/azul astral en el centro (z=5..7, x=3..5)
    for x in range(3, 6):
        for z in range(5, 8):
            b.set(x, 0, z, 'minecraft:gilded_blackstone' if (x == 4 or z == 6) else 'minecraft:lapis_block')
    b.set(4, 0, 6, 'minecraft:sea_lantern')
    # Dos arcos de ruina atras y al costado izquierdo/derecho
    for px, pz, top_h in ((1, 1, 6), (7, 1, 6), (1, 5, 5), (7, 5, 5), (1, 9, 4), (7, 9, 4)):
        for y in range(1, top_h):
            b.set(px, y, pz, _pick(rng, st))
        b.set(px, top_h, pz, 'minecraft:mossy_stone_brick_slab')
    # Dintel del arco trasero roto + estandartes morados
    for x in range(2, 7):
        if x != 4:
            b.set(x, 5, 1, _pick(rng, st))
    b.set(2, 6, 1, 'minecraft:stone_brick_stairs[facing=east]')
    b.set(6, 6, 1, 'minecraft:stone_brick_stairs[facing=west]')
    b.set(2, 4, 2, 'minecraft:purple_wall_banner[facing=south]')
    b.set(6, 4, 2, 'minecraft:purple_wall_banner[facing=south]')
    # Arcos laterales
    for x in (1, 7):
        for z in (2, 3, 4):
            b.set(x, 5, z, _pick(rng, st))
        b.set(x, 1, 3, 'minecraft:mossy_cobblestone_wall')
    # Muretes bajos y musgo
    for x, z in ((2, 1), (6, 1), (1, 7), (7, 7), (2, 9), (6, 9)):
        b.set(x, 1, z, 'minecraft:mossy_stone_brick_wall')
    b.set(0, 1, 4, 'minecraft:moss_block'); b.set(8, 1, 6, 'minecraft:moss_block')
    b.set(1, 3, 6, 'minecraft:lantern[hanging=false]'); b.set(7, 3, 6, 'minecraft:lantern[hanging=false]')

    # 3 Pedestales Estelares en semicirculo frente al mosaico
    peds = [('pedestal_1', 2, 3), ('pedestal_2', 4, 2), ('pedestal_3', 6, 3)]
    for pid, px, pz in peds:
        b.set(px, 1, pz, 'minecraft:chiseled_stone_bricks')
        b.set(px, 2, pz, 'minecraft:amethyst_cluster[facing=up]')
        b.mark(pid, px, 2, pz, 'pedestal_estelar', {'base': [px, 1, pz], 'estado_inicial': 0, 'estado_objetivo': 2})

    # Cofre del tesoro (en altar central trasero; Codex lo habilita/abre al resolver)
    b.set(4, 1, 1, 'minecraft:chest[facing=south]')
    b.mark('cofre', 4, 1, 1, 'cofre_recompensa')
    b.mark('entrada', 4, 1, 10, 'punto_entrada')
    return b


# ==============================================================================
# 2. CRIPTA (7 x 9, h=7) — 3 tablillas runicas en secuencia + velas y faroles de alma
# ==============================================================================
def ruina_cripta():
    b = VoxelBuild('cripta', 'Cripta Runica', 7, 7, 9, 'tablillas_runicas',
                   'Activa las 3 tablillas runicas en la secuencia correcta (R -> G -> K).')
    rng = random.Random('crp')
    st = ('minecraft:stone_bricks', 'minecraft:cracked_stone_bricks', 'minecraft:mossy_stone_bricks', 'minecraft:deepslate_bricks')
    for x in range(7):
        for z in range(9):
            b.set(x, 0, z, _pick(rng, st))
    # Muros de la cripta (espalda z=0..1, lados x=0 y x=6) con nicho abovedado
    for y in range(1, 6):
        for x in range(7):
            b.set(x, y, 0, _pick(rng, st))
        for z in range(1, 7):
            if y <= 4 or z <= 4:
                b.set(0, y, z, _pick(rng, st))
                b.set(6, y, z, _pick(rng, st))
    # Techo abovedado semiderrumbado con musgo y lianas
    for z in range(1, 5):
        for x in range(1, 6):
            if not (x == 3 and z == 4):
                b.set(x, 5, z, _pick(rng, st))
        b.set(1, 6, z, 'minecraft:moss_block' if z % 2 else 'minecraft:stone_brick_slab')
        b.set(5, 6, z, 'minecraft:moss_block' if z % 2 == 0 else 'minecraft:stone_brick_slab')
    # Faroles de alma colgando, calavera y velas
    b.set(2, 4, 3, 'minecraft:soul_lantern[hanging=true]')
    b.set(4, 4, 3, 'minecraft:soul_lantern[hanging=true]')
    b.set(1, 1, 5, 'minecraft:skeleton_skull[rotation=4]')
    b.set(1, 1, 3, 'minecraft:candle[candles=3,lit=true]')
    b.set(5, 1, 3, 'minecraft:candle[candles=2,lit=true]')
    b.set(1, 3, 2, 'minecraft:purple_wall_banner[facing=east]')
    b.set(5, 3, 2, 'minecraft:purple_wall_banner[facing=west]')
    # 3 Tablillas runicas elevadas en la pared del fondo
    for idx, (tx, runa) in enumerate(((2, 'R'), (3, 'G'), (4, 'K')), 1):
        b.set(tx, 1, 1, 'minecraft:polished_deepslate')
        b.set(tx, 2, 1, 'minecraft:chiseled_deepslate')
        b.set(tx, 2, 2, 'minecraft:dark_oak_wall_sign[facing=south]')
        b.mark(f'tablilla_{idx}', tx, 2, 2, 'tablilla_runica', {'orden': idx, 'simbolo': runa, 'soporte': [tx, 2, 1]})
    # Escalinata de entrada
    for x in range(2, 5):
        b.set(x, 0, 8, 'minecraft:stone_brick_stairs[facing=north]')
    b.set(3, 1, 4, 'minecraft:chest[facing=south]')
    b.mark('cofre', 3, 1, 4, 'cofre_recompensa', {'aparece_al_resolver': True})
    b.mark('entrada', 3, 1, 7, 'punto_entrada')
    return b


# ==============================================================================
# 3. POZO DE MAREAS (9 x 9, h=7) — Canales de agua + prismarina y corales
# ==============================================================================
def ruina_pozo_mareas():
    b = VoxelBuild('pozo_mareas', 'Pozo de Mareas', 9, 7, 9, 'canales_agua',
                   'Acciona las 3 compuertas para redirigir los canales de agua y llenar el pozo central.')
    rng = random.Random('pzm')
    pr = ('minecraft:prismarine_bricks', 'minecraft:prismarine', 'minecraft:mossy_stone_bricks', 'minecraft:dark_prismarine')
    for x in range(9):
        for z in range(9):
            b.set(x, 0, z, 'minecraft:dark_prismarine')
            b.set(x, 1, z, _pick(rng, pr))
    # Pozo central hundido (x=3..5, z=3..5) a y=1 lleno de agua/linterna marina
    for x in range(3, 6):
        for z in range(3, 6):
            b.set(x, 1, z, 'minecraft:water')
    b.set(4, 0, 4, 'minecraft:sea_lantern')
    # 3 canales de agua desde Norte (4,1,1..2), Oeste (1..2,1,4), Este (6..7,1,4)
    for cx, cz in ((4, 1), (4, 2), (1, 4), (2, 4), (6, 4), (7, 4)):
        b.set(cx, 1, cz, 'minecraft:water')
    # Compuertas (bloques de prismarina + palancas) que controlan los 3 canales
    gates = [
        ('canal_1', 4, 2, 3, 2, 'north'),
        ('canal_2', 2, 4, 2, 3, 'west'),
        ('canal_3', 6, 4, 6, 3, 'east'),
    ]
    for gid, gx, gz, lx, lz, dirn in gates:
        b.set(gx, 1, gz, 'minecraft:chiseled_stone_bricks')  # bloque compuerta cerrado
        b.set(lx, 2, lz, 'minecraft:lever[face=floor,facing=south,powered=false]')
        b.mark(gid, lx, 2, lz, 'palanca_compuerta', {'compuerta_pos': [gx, 1, gz], 'direccion': dirn, 'al_abrir': 'minecraft:water'})

    # Pilares ruinosos en las 4 esquinas con arcos, faroles y corales
    for px, pz, hh in ((1, 1, 6), (7, 1, 6), (1, 7, 5), (7, 7, 5)):
        for y in range(2, hh):
            b.set(px, y, pz, _pick(rng, pr))
        b.set(px, hh, pz, 'minecraft:prismarine_brick_slab')
    for x in range(2, 7):
        if x != 4:
            b.set(x, 5, 1, _pick(rng, pr))
    b.set(2, 4, 2, 'minecraft:lantern[hanging=true]')
    b.set(6, 4, 2, 'minecraft:lantern[hanging=true]')
    b.set(1, 4, 2, 'minecraft:cyan_wall_banner[facing=east]')
    b.set(7, 4, 2, 'minecraft:cyan_wall_banner[facing=west]')
    # Corales decorativos y nenufares
    for x, z, cor in ((2, 1, 'minecraft:brain_coral_block'), (7, 3, 'minecraft:bubble_coral_block'),
                      (2, 6, 'minecraft:tube_coral_block'), (6, 7, 'minecraft:brain_coral_block')):
        b.set(x, 2, z, cor)
    b.set(3, 2, 5, 'minecraft:lily_pad')
    b.set(4, 2, 1, 'minecraft:chest[facing=south]')
    b.mark('cofre', 4, 2, 1, 'cofre_recompensa')
    b.mark('entrada', 4, 2, 8, 'punto_entrada')
    return b


# ==============================================================================
# 4. SANTUARIO DE BRASAS (7 x 11, h=8) — 3 brasas a encender + piedra negra y magma
# ==============================================================================
def ruina_santuario_brasas():
    b = VoxelBuild('santuario_brasas', 'Santuario de Brasas', 7, 8, 11, 'encender_brasas',
                   'Enciende los 3 braseros del santuario con fuego o redstone para activar el altar.')
    rng = random.Random('sbr')
    bs = ('minecraft:polished_blackstone_bricks', 'minecraft:cracked_polished_blackstone_bricks', 'minecraft:blackstone', 'minecraft:basalt')
    for x in range(7):
        for z in range(11):
            b.set(x, 0, z, _pick(rng, bs))
    # Grietas de magma en los bordes y circulo dorado central
    for x, z in ((0, 3), (0, 7), (6, 4), (6, 8), (1, 1), (5, 1), (2, 9), (4, 9)):
        b.set(x, 0, z, 'minecraft:magma_block')
    for x in range(2, 5):
        for z in range(5, 8):
            b.set(x, 0, z, 'minecraft:gilded_blackstone' if (x == 3 or z == 6) else 'minecraft:polished_blackstone')
    # Muro trasero imponente del santuario con estandarte de llama
    for x in range(7):
        for y in range(1, 7 if 1 <= x <= 5 else 5):
            b.set(x, y, 0, _pick(rng, bs))
    b.set(3, 7, 0, 'minecraft:chiseled_polished_blackstone')
    b.set(3, 5, 1, 'minecraft:orange_wall_banner[facing=south]')
    b.set(3, 4, 1, 'minecraft:red_wall_banner[facing=south]')
    # Pilares laterales con brasas y cadenas
    for pz, hh in ((2, 6), (5, 5), (9, 4)):
        for x in (0, 6):
            for y in range(1, hh):
                b.set(x, y, pz, _pick(rng, bs))
            b.set(x, hh, pz, 'minecraft:blackstone_wall')
    # 3 Braseros (apagados inicialmente con campfire[lit=false], Codex los enciende!)
    brasas = [('brasa_1', 1, 5), ('brasa_2', 3, 3), ('brasa_3', 5, 5)]
    for bid, bx, bz in brasas:
        b.set(bx, 1, bz, 'minecraft:chiseled_polished_blackstone')
        b.set(bx, 2, bz, 'minecraft:campfire[lit=false]')
        b.mark(bid, bx, 2, bz, 'brasero_fuego', {'al_encender': 'minecraft:campfire[lit=true]'})
    b.set(3, 1, 1, 'minecraft:chest[facing=south]')
    b.mark('cofre', 3, 1, 1, 'cofre_recompensa')
    b.mark('entrada', 3, 1, 10, 'punto_entrada')
    return b


# ==============================================================================
# 5. JARDIN DEL ECO (11 x 11, h=8) — 4 campanas colgantes + pergola de azalea
# ==============================================================================
def ruina_jardin_eco():
    b = VoxelBuild('jardin_eco', 'Jardin del Eco', 11, 8, 11, 'campanas_melodia',
                   'Haz sonar las 4 campanas en el orden correcto de la melodia astral (1 -> 2 -> 3 -> 4).')
    rng = random.Random('jec')
    st = ('minecraft:mossy_stone_bricks', 'minecraft:stone_bricks', 'minecraft:mossy_cobblestone', 'minecraft:moss_block')
    for x in range(11):
        for z in range(11):
            if (x in (0, 10) and z in (0, 10)) or (x in (0, 10) and z in (1, 9)):
                continue
            b.set(x, 0, z, _pick(rng, st))
    # Mosaico central circular con piedra labrada y oro
    for x in range(4, 7):
        for z in range(4, 7):
            b.set(x, 0, z, 'minecraft:chiseled_stone_bricks' if (x == 5 and z == 5) else 'minecraft:polished_andesite')
    b.set(5, 0, 5, 'minecraft:gilded_blackstone')
    # Pergola cuadrada de 4 pilares + vigas superiores cubiertas de hojas y azaleas floridas
    for px, pz in ((2, 2), (8, 2), (2, 8), (8, 8)):
        for y in range(1, 6):
            b.set(px, y, pz, _pick(rng, st[:3]))
        b.set(px, 6, pz, 'minecraft:mossy_stone_bricks')
    for k in range(2, 9):
        b.set(k, 6, 2, 'minecraft:mossy_stone_bricks')
        b.set(k, 6, 8, 'minecraft:mossy_stone_bricks')
        b.set(2, 6, k, 'minecraft:mossy_stone_bricks')
        b.set(8, 6, k, 'minecraft:mossy_stone_bricks')
    # Follaje frondoso encima y flores alrededor
    leaves = ('minecraft:azalea_leaves[persistent=true]', 'minecraft:flowering_azalea_leaves[persistent=true]', 'minecraft:oak_leaves[persistent=true]')
    for x in range(1, 10):
        for z in range(1, 10):
            if (x in (1, 2, 8, 9) or z in (1, 2, 8, 9)) and rng.random() < 0.72:
                b.set(x, 7, z, _pick(rng, leaves))
                if rng.random() < 0.35:
                    b.set(x, 5, z, _pick(rng, leaves))
    for fx, fz in ((1, 4), (1, 6), (9, 4), (9, 6), (4, 1), (6, 1)):
        b.set(fx, 1, fz, 'minecraft:flowering_azalea')
    b.set(2, 3, 3, 'minecraft:purple_wall_banner[facing=east]')
    b.set(8, 3, 3, 'minecraft:purple_wall_banner[facing=west]')
    b.set(3, 5, 2, 'minecraft:lantern[hanging=true]')
    b.set(7, 5, 2, 'minecraft:lantern[hanging=true]')

    # 4 Campanas colgando con cadenas bajo los arcos
    bells = [
        ('campana_1', 4, 2, 'north', 1),
        ('campana_2', 6, 2, 'north', 2),
        ('campana_3', 2, 5, 'west', 3),
        ('campana_4', 8, 5, 'east', 4),
    ]
    for cid, cx, cz, facing, orden in bells:
        b.set(cx, 5, cz, 'minecraft:chain[axis=y]')
        b.set(cx, 4, cz, f'minecraft:bell[attachment=ceiling,facing={facing}]')
        b.mark(cid, cx, 4, cz, 'campana_eco', {'orden_melodia': orden, 'nota': orden * 2})

    b.set(5, 1, 2, 'minecraft:chest[facing=south]')
    b.mark('cofre', 5, 1, 2, 'cofre_recompensa')
    b.mark('entrada', 5, 1, 10, 'punto_entrada')
    return b


# ==============================================================================
# 6. UMBRAL DEL VACIO (9 x 13, h=9) — 3 cristales que rotan + nucleo de amatista
# ==============================================================================
def ruina_umbral_vacio():
    b = VoxelBuild('umbral_vacio', 'Umbral del Vacio', 9, 9, 13, 'rotar_cristales',
                   'Rota los 3 cristales de amatista para alinear sus haces hacia el nucleo central.')
    rng = random.Random('uvc')
    es = ('minecraft:end_stone_bricks', 'minecraft:end_stone', 'minecraft:purpur_block', 'minecraft:obsidian')
    for x in range(9):
        for z in range(13):
            if x in (0, 8) and z in (0, 1, 11, 12):
                continue
            b.set(x, 0, z, _pick(rng, es[:3]))
    # Sendero de purpur y obsidiana hacia el nucleo
    for z in range(2, 11):
        b.set(4, 0, z, 'minecraft:purpur_pillar' if z % 2 == 0 else 'minecraft:obsidian')
    for x in range(2, 7):
        b.set(x, 0, 5, 'minecraft:amethyst_block' if x in (3, 4, 5) else 'minecraft:purpur_block')
    # Gran portal/arco del Vacio detras del nucleo (z=2)
    for y in range(1, 8):
        b.set(1, y, 2, 'minecraft:purpur_pillar' if y % 2 else 'minecraft:end_stone_bricks')
        b.set(7, y, 2, 'minecraft:purpur_pillar' if y % 2 else 'minecraft:end_stone_bricks')
    for x in range(2, 7):
        b.set(x, 7 if x in (2, 6) else 8, 2, 'minecraft:end_stone_bricks')
    b.set(1, 5, 3, 'minecraft:purple_wall_banner[facing=south]')
    b.set(7, 5, 3, 'minecraft:purple_wall_banner[facing=south]')
    # Nucleo de cristal flotante central en (4, 4, 3)
    b.set(4, 1, 3, 'minecraft:purpur_pillar')
    b.set(4, 2, 3, 'minecraft:chiseled_stone_bricks')
    b.set(4, 4, 3, 'minecraft:amethyst_block')
    for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        b.set(4 + dx, 4 + dy, 3, 'minecraft:purple_stained_glass')
    b.mark('nucleo_central', 4, 4, 3, 'nucleo_objetivo')

    # Columnas bajas con racimos de amatista decorativos
    for cx, cz in ((1, 6), (7, 6), (1, 10), (7, 10)):
        b.set(cx, 1, cz, 'minecraft:end_stone_bricks')
        b.set(cx, 2, cz, 'minecraft:amethyst_block')
        b.set(cx, 3, cz, 'minecraft:amethyst_cluster[facing=up]')

    # 3 Pedestales con cristales rotables apuntando al nucleo
    crystals = [
        ('cristal_1', 2, 7, 'east'),
        ('cristal_2', 4, 9, 'north'),
        ('cristal_3', 6, 7, 'west'),
    ]
    for cid, cx, cz, target_dir in crystals:
        b.set(cx, 1, cz, 'minecraft:obsidian')
        b.set(cx, 2, cz, 'minecraft:amethyst_block')
        b.set(cx, 3, cz, 'minecraft:amethyst_cluster[facing=up]')
        b.mark(cid, cx, 2, cz, 'cristal_rotable', {'direccion_objetivo': target_dir, 'cluster': [cx, 3, cz]})

    b.set(4, 1, 1, 'minecraft:chest[facing=south]')
    b.mark('cofre', 4, 1, 1, 'cofre_recompensa')
    b.mark('entrada', 4, 1, 12, 'punto_entrada')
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
# Renderizador isometrico 3D para estructuras vanilla
# ==============================================================================
BLOCK_COLORS = {
    'stone_bricks': (130, 132, 138),
    'mossy_stone_bricks': (108, 128, 102),
    'cracked_stone_bricks': (112, 114, 120),
    'chiseled_stone_bricks': (146, 148, 156),
    'andesite': (138, 140, 144),
    'polished_andesite': (152, 154, 158),
    'deepslate': (76, 78, 86),
    'gilded_blackstone': (72, 62, 74),
    'lapis_block': (42, 78, 168),
    'sea_lantern': (178, 240, 234),
    'amethyst_block': (152, 88, 214),
    'amethyst_cluster': (204, 132, 255),
    'purple_stained_glass': (148, 66, 224),
    'purple_wall_banner': (132, 46, 204),
    'cyan_wall_banner': (42, 154, 178),
    'orange_wall_banner': (236, 128, 32),
    'red_wall_banner': (196, 48, 42),
    'moss_block': (94, 134, 52),
    'mossy_cobblestone': (102, 120, 94),
    'chest': (168, 116, 48),
    'lantern': (248, 186, 68),
    'soul_lantern': (72, 232, 248),
    'candle': (246, 228, 154),
    'skeleton_skull': (224, 222, 210),
    'sign': (144, 110, 68),
    'prismarine_bricks': (92, 172, 160),
    'dark_prismarine': (54, 96, 90),
    'prismarine': (82, 154, 146),
    'water': (48, 138, 212),
    'lever': (172, 132, 82),
    'brain_coral': (222, 92, 152),
    'bubble_coral': (184, 54, 176),
    'tube_coral': (66, 112, 228),
    'lily_pad': (56, 138, 62),
    'blackstone': (44, 40, 50),
    'basalt': (78, 76, 86),
    'magma_block': (236, 102, 24),
    'campfire': (218, 118, 38),
    'azalea_leaves': (88, 138, 58),
    'flowering_azalea': (166, 106, 168),
    'oak_leaves': (74, 124, 48),
    'chain': (96, 104, 118),
    'bell': (242, 202, 58),
    'end_stone': (218, 212, 156),
    'purpur': (172, 122, 178),
    'obsidian': (32, 22, 46),
    'redstone': (214, 46, 46),
    'gold': (242, 202, 66),
    'oak_planks': (168, 134, 82),
    'spruce': (114, 84, 52),
    'sandstone': (218, 202, 154),
    'terracotta': (178, 102, 74),
    'ice': (142, 198, 246),
    'snow': (238, 244, 250),
    'nether_brick': (68, 32, 38),
    'lava': (248, 112, 22),
    'pressure_plate': (226, 196, 88),
    'glowstone': (246, 206, 102),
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


def render_isometric(blocks, w, h, l, tile=11, bg=(20, 23, 34, 255), highlight_positions=None):
    """Render isometrico nitido con iluminacion direccional y siluetas de slabs/vallas/campanas/linternas."""
    hl = set(tuple(p) for p in (highlight_positions or ()))
    pad = tile * 3
    img_w = (w + l) * tile + pad * 2
    img_h = int((w + l) * tile * 0.52) + h * int(tile * 1.15) + pad * 2
    ox = l * tile + pad
    oy = h * int(tile * 1.15) + pad
    im = Image.new('RGBA', (img_w, img_h), bg)
    d = ImageDraw.Draw(im)

    # Orden pintor: atras hacia adelante (x+z ascendente, y ascendente)
    items = sorted(blocks.items(), key=lambda kv: (kv[0][0] + kv[0][2], kv[0][1], kv[0][0]))
    for (x, y, z), bname in items:
        rgb = block_rgb(bname)
        is_hl = (x, y, z) in hl
        sx = ox + (x - z) * tile
        sy = oy + int((x + z) * tile * 0.5) - int(y * tile * 1.1)
        th = int(tile * 1.1)
        tw = tile
        # Bloques parciales (slabs, linternas, velas, campanas, palancas, placas)
        if 'slab' in bname or 'pressure_plate' in bname or 'lily_pad' in bname:
            th = max(3, th // 2)
            sy += int(tile * 0.55)
        elif any(k in bname for k in ('lantern', 'candle', 'chain', 'bell', 'lever', 'cluster', 'skull')):
            tw = max(4, int(tile * 0.45))
            th = max(5, int(tile * 0.7))
            sy += int(tile * 0.25)
        elif 'wall' in bname and 'banner' not in bname and 'sign' not in bname:
            tw = max(5, int(tile * 0.6))

        top_c = _shade(rgb, 1.14) + (235 if 'water' in bname or 'glass' in bname else 255,)
        left_c = _shade(rgb, 0.84) + (235 if 'water' in bname or 'glass' in bname else 255,)
        right_c = _shade(rgb, 0.66) + (235 if 'water' in bname or 'glass' in bname else 255,)
        outline = (255, 232, 92, 255) if is_hl else _shade(rgb, 0.42) + (255,)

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

    W_S, H_S = 1920, 1180
    sheet = Image.new('RGBA', (W_S, H_S), (15, 17, 26, 255))
    d = ImageDraw.Draw(sheet)
    d.text((24, 14), 'ASTRALRPG — 6 RUINAS ASTRALES (E10): Renders isometricos (piezas de acertijo resaltadas en oro) vs Referencia',
           font=_font(22), fill=(255, 224, 130, 255))

    for i, fn in enumerate(ALL_RUINS):
        b = fn()
        hl = [m['pos'] for k, m in b.markers.items() if k != 'entrada']
        iso = render_isometric(b.blocks, b.w, b.h, b.l, tile=12, highlight_positions=hl)
        card = Image.new('RGBA', (376, 355), (22, 25, 36, 255))
        cd = ImageDraw.Draw(card)
        cd.rectangle((0, 0, 375, 354), outline=(96, 86, 136, 255), width=2)
        cd.text((12, 8), f'0{i + 1}. {b.nombre} ({b.w}x{b.l})', font=_font(16), fill=(255, 232, 170, 255))
        cd.text((12, 28), f'{b.puzzle_tipo} | {len(b.blocks)} bloques | {len(b.markers)} marcadores', font=_font(12), fill=(165, 195, 225, 255))
        card.alpha_composite(_fit(iso, 362, 300, bg=(18, 21, 32, 255)), (7, 48))
        sheet.alpha_composite(card, (24 + (i % 3) * 388, 56 + (i // 3) * 368))

    # Referencia (mitad derecha de maestra-gremio-y-ruinas.png)
    ref_p = Path(ref_dir) / 'maestra-gremio-y-ruinas.png'
    if ref_p.exists():
        rim = Image.open(ref_p).convert('RGBA')
        rcrop = rim.crop((int(rim.width * 0.30), int(rim.height * 0.08), rim.width, int(rim.height * 0.96)))
        sheet.alpha_composite(_fit(rcrop, 704, 724, bg=(18, 21, 32, 255)), (1192, 56))
        d.rectangle((1192, 56, 1895, 779), outline=(140, 110, 60, 255), width=2)
        d.text((1204, 64), 'REFERENCIA DEL DUENO (6 Ruinas Astrales)', font=_font(14), fill=(255, 215, 120, 255))

    # Nota de pie con coordenadas clave para Codex
    d.rectangle((24, 804, 1895, 1156), fill=(20, 23, 34, 255), outline=(80, 110, 135, 255), width=2)
    d.text((40, 818), 'RESUMEN TECNICO PARA CODEX (E10) — .schem Sponge v2 + _comandos.txt + .json de coordenadas relativas:',
           font=_font(16), fill=(155, 225, 245, 255))
    for i, fn in enumerate(ALL_RUINS):
        b = fn()
        pieces = ', '.join(f"{k}={v['pos']}" for k, v in b.markers.items())
        d.text((40, 852 + i * 46), f"0{i + 1}. {b.id} ({b.w}x{b.h}x{b.l}, {len(b.blocks)} blq): {b.descripcion}", font=_font(14), fill=(240, 232, 200, 255))
        d.text((58, 872 + i * 46), f"Marcadores: {pieces}", font=_font(12), fill=(150, 185, 210, 255))

    sheet.save(out_dir / 'arte-ruinas.png')


if __name__ == '__main__':
    info = export_all()
    build_previews()
    print(f'Exportadas {len(info)} Ruinas Astrales (.schem + comandos + json + preview).')
    for it in info:
        print(' -', it['id'], it['huella'], 'bloques:', it['bloques_totales'], 'marcadores:', list(it['coordenadas_relativas'].keys()))
