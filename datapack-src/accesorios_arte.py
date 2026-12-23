"""Arte E7 rehecho a nivel del Arsenal y E6:
- 42 iconos pixel art 72x72 (14 lineas x talisman/anillo/reliquia) desde atlas limpios en pack-source/art/e7/.
- Bolsa de Accesorios ilustrada (2 a 6 filas) inspirada en menus-ilustrados.png, alineada pixel a pixel a la grilla de 9 columnas.
- 7 armas 3D a nivel del Arsenal (varitas3d + espadas3d + weapon_details) con brillo animado y glowmask fino.
"""
import copy
import io
import json
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

import varitas3d as v
from varitas3d import Wand, hx
from espadas3d import blade, wrapped_grip, ferrule, jewel, plate, rune

HERE = Path(__file__).resolve().parent
ART_DIR = HERE / 'pack-source' / 'art' / 'e7'
OLD_PREVIEW = HERE.parent / '.local' / 'e7-old-accesorios-preview.png'

# Mapa de cada linea al atlas limpio de 128x128 por celda (col 0=talisman, 1=anillo, 2=reliquia).
ATLAS_MAP = {
    'roble': ('atlas_1.png', 0),
    'hierro': ('atlas_1.png', 1),
    'amatista': ('atlas_1.png', 2),
    'trigo': ('atlas_1.png', 3),
    'coral': ('atlas_2.png', 0),
    'estrella': ('atlas_2.png', 1),
    'colmena': ('atlas_2.png', 2),
    'eclipse': ('atlas_2.png', 3),
    'brasas': ('atlas_3.png', 0),
    'vacio': ('atlas_3.png', 1),
    'perla': ('atlas_3.png', 2),
    'dragon': ('atlas_4.png', 0),
    'cripta': ('atlas_4.png', 1),
    'cronista': ('atlas_4.png', 2),
}

_ATLAS_CACHE = {}

WEAPON_DISPLAY_NAMES = {
    'aguijon_colmena': 'Colmillo de la Colmena',
    'colmillo_eclipse': 'Garra del Eclipse',
    'martillo_brasas': 'Brasa Eterna',
    'daga_vacio': 'Fragmento del Vacio',
    'arpon_abisal': 'Arpon Astral',
    'cana_batalla': 'Cana de Batalla',
    'brujula_astral': 'Brujula Astral',
}


def _load_atlas(filename):
    if filename not in _ATLAS_CACHE:
        _ATLAS_CACHE[filename] = Image.open(ART_DIR / filename).convert('RGBA')
    return _ATLAS_CACHE[filename]


def _downsample_rgba(im, size):
    """Redimension premultiplicada para evitar halos oscuros/claros al bajar de 128 a 72 px."""
    arr = np.asarray(im).astype(float)
    a = arr[..., 3:4] / 255.0
    prem = Image.fromarray(np.dstack([arr[..., :3] * a, arr[..., 3]]).astype(np.uint8), 'RGBA')
    small = np.asarray(prem.resize(size, Image.Resampling.LANCZOS)).astype(float)
    alpha = small[..., 3] / 255.0
    rgb = np.where(alpha[..., None] > 0.02, small[..., :3] / np.maximum(alpha[..., None], 1e-6), 0)
    rgb = np.clip(rgb, 0, 255)
    out_a = np.where(alpha >= 0.42, 255, 0).astype(np.uint8)
    rgb[out_a == 0] = 0
    return Image.fromarray(np.dstack([rgb.astype(np.uint8), out_a]), 'RGBA')


def icon(line, stage):
    """Devuelve el icono 72x72 limpio de una linea y etapa (1=talisman, 2=anillo, 3=reliquia)."""
    fname, row = ATLAS_MAP[line]
    col = stage - 1
    atlas = _load_atlas(fname)
    cell = atlas.crop((col * 128, row * 128, (col + 1) * 128, (row + 1) * 128))
    bbox = cell.getbbox()
    if bbox:
        cell = cell.crop(bbox)
    inner = 68
    scale = inner / max(cell.size)
    nw = max(1, round(cell.width * scale))
    nh = max(1, round(cell.height * scale))
    piece = _downsample_rgba(cell, (nw, nh))
    out = Image.new('RGBA', (72, 72), (0, 0, 0, 0))
    out.paste(piece, ((72 - nw) // 2, (72 - nh) // 2))
    return out


# ---------------------------------------------------------------------------
# 7 Armas 3D de E7 al nivel del Arsenal actual (texturas en item/e7_armas/)
# ---------------------------------------------------------------------------
def _w(iid, name, colors, tilt=-28):
    w = Wand(iid, name, {k: (hx(c), anim) for k, c, anim in colors},
             tilt=tilt, tex_dir='item/e7_armas', tex_name=iid)
    w.refined_materials = True
    return w


def build_aguijon_colmena():
    """Colmillo de la Colmena: hoja curva de quitina purpura con filo venenoso brillante y pinzas."""
    w = _w('aguijon_colmena', 'Colmillo de la Colmena', [
        ('chitin', '612b7c', 's'), ('chitin2', '36164a', 's'), ('chitin_hi', '9a54cc', 's'),
        ('dark', '1d1129', 's'), ('venom', '49f032', 'pulse'), ('venom2', 'b6ff68', 'flow'),
        ('emerald', '1d9634', 's'), ('grip', '2b1b36', 's'), ('wrap', '6c3a6e', 's'),
        ('gold', 'c49c46', 's'), ('spark', 'dcffaa', 'spark'),
    ], tilt=-24)
    wrapped_grip(w, -6.6, 2.4, 'grip', 'wrap', 'chitin2', 1.7)
    ferrule(w, -7.1, 'chitin2', 2.4, 0.55)
    w.cen((8, -8.0, 8), (1.7, 1.7, 1.5), 'chitin', ('z', 45))
    jewel(w, 8, -8.0, 0.72, 'chitin2', 'venom', 'spark', 0.92)
    # Guarda en pinzas de insecto con gema esmeralda central
    w.cen((8, 3.6, 8), (5.6, 1.4, 2.1), 'chitin2')
    jewel(w, 8, 3.8, 1.22, 'chitin', 'venom', 'venom2', 1.24)
    for side in (-1, 1):
        p = w.seg((8 + side * 2.3, 3.7), 22.5 if side == 1 else 157.5, 2.3, 1.2, 'chitin', (7.05, 8.95))
        p2 = w.seg(p, -45 if side == 1 else 225, 2.6, 1.0, 'chitin2', (7.15, 8.85))
        w.cen((*p2, 8), (0.85, 0.85, 1.4), 'chitin_hi', ('z', 45))
        # Dientes venenosos internos en la guarda
        w.seg((8 + side * 2.1, 4.4), 67.5 if side == 1 else 112.5, 1.6, 0.65, 'venom', (7.55, 8.45), 12)
    # Hoja curva segmentada de quitina (curva hacia +x como colmillo de arana)
    segs = [
        (90, 3.8, 3.4, 'chitin'),
        (90, 3.6, 3.5, 'chitin2'),
        (67.5, 3.6, 3.3, 'chitin'),
        (67.5, 3.4, 3.0, 'chitin2'),
        (45, 3.3, 2.6, 'chitin'),
        (45, 3.0, 2.2, 'chitin2'),
        (22.5, 2.8, 1.6, 'chitin'),
        (0, 2.4, 1.0, 'chitin_hi'),
        (-22.5, 1.6, 0.6, 'venom2'),
    ]
    p = (7.4, 4.8)
    for k, (ang, ln, wd, col) in enumerate(segs):
        q = w.seg(p, ang, ln, wd, col, (7.25, 8.75))
        # Placa dorsal de quitina en relieve con reborde claro
        if k < len(segs) - 1:
            a = math.radians(ang)
            nx, ny = -math.sin(a), math.cos(a)
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            w.seg(p, ang, ln * 0.82, 0.72, 'chitin_hi' if k % 2 == 0 else 'dark',
                  (7.05, 8.95), 0, wd * 0.44)
            # Espina dorsal de quitina
            if k in (1, 3, 5, 6):
                w.cen((mx + nx * (wd * 0.56), my + ny * (wd * 0.56), 8),
                      (0.9, 1.25, 1.0), 'chitin_hi', ('z', 45))
            # Filo interno venenoso brillante (mas visible y serrado)
            w.seg(p, ang, ln * 0.98, 1.05, 'venom' if k % 2 == 0 else 'venom2',
                  (7.52, 8.48), 14, -(wd * 0.46))
            if k in (1, 2, 3, 4, 5):
                w.cen((mx - nx * (wd * 0.62), my - ny * (wd * 0.62), 8),
                      (0.75, 0.75, 0.75), 'venom2', ('z', 45), 15)
            # Vetas verdes entre placas
            plate(w, mx, my, wd * 0.58, 0.28, 'venom', 0.84, glow=13, angle=0 if ang == 90 else -22.5)
        p = q
    # Gotas/chispas toxicas flotando junto al colmillo
    for cx, cy in ((12.4, 16.5), (15.2, 23.0), (10.8, 11.2)):
        w.cen((cx, cy, 8), (0.5, 0.65, 0.5), 'spark', ('z', 45), 14)
    return w


def build_colmillo_eclipse():
    """Garra del Eclipse: cimitarra de placas de acero/sombra en arco con media luna dorada en la guarda."""
    w = _w('colmillo_eclipse', 'Garra del Eclipse', [
        ('silver', 'c2d0e2', 's'), ('steel', '7c8aa2', 's'), ('dark', '2d3246', 's'),
        ('shadow', '171926', 's'), ('edge', 'f0f6ff', 's'), ('moon', 'ffd858', 'pulse'),
        ('moon2', 'fff6c2', 'spark'), ('violet', '8b62c8', 'pulse'),
        ('grip', '222433', 's'), ('wrap', '4d546d', 's'),
    ], tilt=-24)
    wrapped_grip(w, -6.8, 2.5, 'grip', 'wrap', 'dark', 1.7)
    ferrule(w, -7.2, 'steel', 2.4, 0.5)
    w.cen((8, -8.1, 8), (1.8, 1.5, 1.5), 'dark', ('z', 45))
    # Guarda en garras metalicas oscuras con emblema central de media luna dorada
    w.cen((8, 3.8, 8), (5.8, 1.6, 2.3), 'dark')
    for side in (-1, 1):
        p = w.seg((8 + side * 2.4, 3.9), 22.5 if side == 1 else 157.5, 2.2, 1.15, 'steel', (7.0, 9.0))
        p2 = w.seg(p, -45 if side == 1 else 225, 2.4, 0.95, 'dark', (7.15, 8.85))
        w.seg(p2, -67.5 if side == 1 else 247.5, 1.2, 0.55, 'edge', (7.55, 8.45))
    # Media luna dorada brillante en ambas caras de la guarda (mas ancha y legible)
    for side in (-1, 1):
        z = 8 + side * 1.28
        w.cen((8.0, 4.1, z), (2.7, 2.7, 0.26), 'shadow', ('z', 45))
        w.cen((7.3, 4.1, z + side * 0.16), (0.95, 2.3, 0.22), 'moon', None, 15)
        w.cen((8.1, 5.2, z + side * 0.16), (1.45, 0.65, 0.22), 'moon2', ('z', -22.5), 15)
        w.cen((8.1, 3.0, z + side * 0.16), (1.45, 0.65, 0.22), 'moon2', ('z', 22.5), 15)
    # Hoja garra de placas de plata escalonadas curvandose hacia +x
    segs = [
        (90, 3.8, 3.5), (90, 3.6, 3.6), (67.5, 3.6, 3.4),
        (67.5, 3.4, 3.1), (45, 3.3, 2.7), (45, 3.0, 2.2),
        (22.5, 2.8, 1.6), (0, 2.5, 1.0), (-22.5, 1.6, 0.55),
    ]
    p = (7.4, 4.9)
    for k, (ang, ln, wd) in enumerate(segs):
        col = 'silver' if k % 2 == 0 else 'steel'
        q = w.seg(p, ang, ln, wd, col, (7.3, 8.7))
        # Lomo exterior plateado escalonado (dientes de garra)
        a = math.radians(ang)
        nx, ny = -math.sin(a), math.cos(a)
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        w.seg(p, ang, ln * 0.85, 0.72, 'edge' if k % 2 == 0 else 'silver', (7.1, 8.9), 0, wd * 0.44)
        if k in (1, 2, 4, 6):
            w.cen((mx + nx * (wd * 0.58), my + ny * (wd * 0.58), 8),
                  (1.1, 0.9, 1.1), 'silver', ('z', 45))
        # Filo interno sombrio + linea fina de acero afilado
        w.seg(p, ang, ln * 0.98, 0.62, 'dark', (7.45, 8.55), 0, -(wd * 0.34))
        w.seg(p, ang, ln * 0.98, 0.32, 'edge', (7.72, 8.28), 4, -(wd * 0.50))
        # Separacion oscura entre placas superpuestas
        plate(w, mx, my, wd * 0.62, 0.24, 'shadow', 0.76, angle=0 if ang == 90 else -22.5)
        p = q
    # Destellos lunares sutiles
    for cx, cy in ((13.5, 24.5), (11.5, 14.0)):
        w.cen((cx, cy, 8), (0.45, 0.45, 0.45), 'violet', ('z', 45), 12)
    return w


def build_martillo_brasas():
    """Brasa Eterna (ID conservado martillo_brasas): espadon volcanico de obsidiana y magma vivo."""
    w = _w('martillo_brasas', 'Brasa Eterna', [
        ('obs', '281c2e', 's'), ('obs2', '160f1c', 's'), ('basalt', '47344d', 's'),
        ('edge', '6d5066', 's'), ('magma', 'ff5514', 'flicker'), ('lava', 'ff9820', 'flow'),
        ('core', 'ffeb78', 'pulse'), ('ember', 'ffc844', 'spark'),
        ('iron', '3b2b34', 's'), ('bronze', '9c582e', 's'),
        ('grip', '23161e', 's'), ('wrap', '6e2e1e', 's'),
    ], tilt=-26)
    wrapped_grip(w, -7.2, 2.3, 'grip', 'wrap', 'iron', 1.85)
    ferrule(w, -7.6, 'obs', 2.6, 0.6)
    w.cen((8, -8.5, 8), (2.0, 1.8, 1.7), 'obs2', ('z', 45))
    jewel(w, 8, -8.5, 0.85, 'bronze', 'magma', 'core', 0.96)
    # Guarda volcanica con cuernos de obsidiana y nucleo ardiente
    w.cen((8, 3.6, 8), (6.8, 1.8, 2.5), 'obs')
    for side in (-1, 1):
        p = w.seg((8 + side * 2.5, 3.8), 22.5 if side == 1 else 157.5, 2.4, 1.4, 'obs2', (6.95, 9.05))
        p2 = w.seg(p, 67.5 if side == 1 else 112.5, 1.8, 1.0, 'basalt', (7.15, 8.85))
        w.cen((*p2, 8), (0.8, 0.8, 1.2), 'magma', ('z', 45), 13)
        w.seg((8 + side * 2.4, 2.9), -45 if side == 1 else 225, 1.9, 0.95, 'obs', (7.2, 8.8))
    jewel(w, 8, 3.8, 1.35, 'iron', 'magma', 'core', 1.38)
    # Hoja ancha de obsidiana fracturada con punta biselada asimetrica
    profile = [(4.8, 5.2), (9.0, 5.4), (17.5, 5.5), (24.5, 5.2), (28.0, 3.8), (30.2, 1.4), (31.0, 0.25)]
    w.blade_scale = 1.08
    blade(w, profile, 'obs', 'obs2', 'edge', 'basalt', depth=1.75, step=1.15)
    # Mosaico de placas de obsidiana + grietas vivas de magma (sin franjas rectas)
    for i in range(18):
        y = 6.2 + i * 1.32
        cx = 8.0 + 1.1 * math.sin(i * 0.7)
        plate(w, cx, y, 0.78 + (i % 3) * 0.18, 1.38, 'lava' if i % 2 == 0 else 'magma', 0.94, glow=14)
        if i % 2 == 0:
            plate(w, cx, y, 0.42, 0.72, 'core', 1.01, glow=15)
        if i % 3 in (1, 2):
            side = 1 if i % 3 == 1 else -1
            for s in range(2):
                bx = cx + side * (0.85 + s * 0.85)
                by = y + s * 0.55
                if abs(bx - 8) < 2.5:
                    plate(w, bx, by, 0.72, 0.42, 'magma' if s else 'lava', 0.88 if abs(bx - 8) < 1.35 else 0.74, glow=14, angle=side * 22.5)
    # Esquirlas de obsidiana y brasas flotando en el filo
    for cx, cy in ((4.2, 14.0), (11.8, 21.5), (5.0, 27.0), (11.2, 9.5)):
        w.cen((cx, cy, 8), (0.48, 0.48, 0.48), 'ember', ('z', 45), 15)
    return w


def build_daga_vacio():
    """Fragmento del Vacio (ID conservado daga_vacio): hoja de cristal violeta con fragmentos flotando."""
    w = _w('daga_vacio', 'Fragmento del Vacio', [
        ('void', '1d1133', 's'), ('dark', '381e61', 's'), ('amethyst', '8234d4', 's'),
        ('crystal', 'bc62ff', 'pulse'), ('glow', 'f0a6ff', 'pulse'), ('core', 'fff0ff', 'spark'),
        ('edge', 'd88aff', 'flow'), ('grip', '1b102c', 's'), ('wrap', '4f2980', 's'),
        ('trim', '6c44a6', 's'),
    ], tilt=-28)
    wrapped_grip(w, -6.8, 2.3, 'grip', 'wrap', 'dark', 1.65)
    ferrule(w, -7.2, 'dark', 2.3, 0.5)
    w.gem((8, -8.3, 8), 1.45, 'crystal', 14, 1.3)
    # Guarda angular de obsidiana y amatista con gema luminosa central
    w.cen((8, 3.6, 8), (6.0, 1.5, 2.1), 'void')
    for side in (-1, 1):
        p = w.seg((8 + side * 2.2, 3.8), 22.5 if side == 1 else 157.5, 2.4, 1.15, 'dark', (7.1, 8.9))
        w.seg(p, 45 if side == 1 else 135, 1.8, 0.8, 'amethyst', (7.3, 8.7), 6)
        w.seg((8 + side * 2.1, 3.1), -45 if side == 1 else 225, 1.7, 0.8, 'void', (7.25, 8.75))
    jewel(w, 8, 3.8, 1.28, 'trim', 'glow', 'core', 1.24)
    # Hoja cristalina facetada (nucleo luminoso y filos afilados)
    profile = [(4.8, 3.8), (8.0, 4.2), (18.0, 3.9), (24.5, 3.1), (28.5, 1.4), (30.8, 0.2)]
    w.blade_scale = 1.12
    blade(w, profile, 'amethyst', 'dark', 'edge', 'crystal', depth=1.55, step=1.1, glow=12)
    # Nucleo prismatico brillante a lo largo del nervio y facetas diagonales
    for i in range(8):
        y = 7.4 + i * 2.7
        plate(w, 8.0, y, 0.64, 2.0, 'glow' if i % 2 == 0 else 'crystal', 0.86, glow=14)
        for side in (-1, 1):
            plate(w, 8.0 + side * 0.95, y + 0.4, 0.7, 1.1, 'crystal' if (i + side) % 2 else 'void', 0.68, glow=9, angle=side * 22.5)
    # 6 Fragmentos cristalinos del vacio flotando alrededor de la hoja (identidad de la referencia!)
    shards = [
        (3.4, 12.2, 8.2, 1.15, 1.9, 22.5),
        (12.5, 14.5, 7.8, 1.1, 1.8, -22.5),
        (3.6, 19.6, 7.7, 1.25, 2.2, 22.5),
        (12.4, 21.8, 8.3, 1.05, 1.7, -22.5),
        (4.8, 26.2, 8.0, 0.95, 1.5, 45),
        (11.4, 27.4, 8.0, 0.85, 1.4, -45),
    ]
    for sx, sy, sz, sw, sh, ang in shards:
        w.cen((sx, sy, sz), (sw, sh, sw * 0.7), 'crystal', ('z', ang), 14)
        w.cen((sx, sy, sz), (sw * 0.48, sh * 0.55, sw * 0.82), 'core', ('z', ang), 15)
    return w


def build_arpon_abisal():
    """Arpon Astral (ID conservado arpon_abisal): lanza azul noche con oro, estandarte y punta de cristal con barbas."""
    w = _w('arpon_abisal', 'Arpon Astral', [
        ('navy', '1e285c', 's'), ('navy2', '30408c', 's'), ('gold', 'f0c44c', 's'),
        ('gold2', 'b48024', 's'), ('steel', '90a8c0', 's'), ('ice', '6ad8f6', 's'),
        ('crystal', '3cf0ff', 'pulse'), ('edge', 'dcffff', 's'), ('core', 'ffffff', 'spark'),
        ('banner', '25367d', 's'), ('wrap', '3d4670', 's'),
    ], tilt=-24)
    # Asta larga azul noche con anillos de oro y ventana de energia cian
    w.box((7.3, -10.5, 7.3), (8.7, 19.8, 8.7), 'navy')
    wrapped_grip(w, -6.5, 0.5, 'navy', 'wrap', 'gold', 1.65)
    for y in (-10.0, -7.2, 1.2, 10.2, 16.5, 18.8):
        ferrule(w, y, 'gold' if y > 0 else 'gold2', 2.2, 0.45)
    # Pomo cristalino en la base
    w.cen((8, -11.4, 8), (2.2, 1.4, 2.2), 'steel')
    w.gem((8, -11.6, 8), 1.35, 'crystal', 14, 1.1)
    # Ventana de energia cian en el medio del asta
    for side in (-1, 1):
        plate(w, 8.0, 5.8, 0.55, 6.2, 'crystal', 0.78, glow=13)
        plate(w, 8.0, 5.8, 0.24, 5.6, 'core', 0.84, glow=15)
    # Banderin astral azul noche colgando cerca del pomo
    w.box((9.0, -5.2, 7.85), (10.6, -4.6, 8.15), 'gold')
    w.box((9.5, -9.8, 7.82), (10.6, -5.0, 8.18), 'banner')
    w.box((9.4, -9.8, 7.78), (9.65, -5.0, 8.22), 'gold')
    w.box((10.45, -9.8, 7.78), (10.7, -5.0, 8.22), 'gold')
    w.cen((10.05, -7.4, 8.0), (0.45, 0.45, 0.42), 'gold', ('z', 45), 11)
    # Collar reforzado de acero y oro del arpon
    w.cen((8, 19.8, 8), (2.8, 1.6, 2.4), 'steel')
    w.cen((8, 19.0, 8), (3.1, 0.65, 2.6), 'gold')
    # Cabeza de arpon de cristal con 3 pares de barbas afiladas
    w.blade_scale = 1.25
    blade(w, [(20.4, 2.6), (23.5, 3.2), (27.5, 2.2), (31.4, 0.18)], 'ice', 'navy2', 'edge', 'steel', depth=1.45, step=0.5, glow=8)
    for side in (-1, 1):
        # Barbas grandes inferiores y medianas hacia atras
        p = w.seg((8 + side * 1.4, 21.8), -45 if side == 1 else 225, 2.6, 1.05, 'steel', (7.35, 8.65))
        w.seg(p, -67.5 if side == 1 else 247.5, 1.4, 0.55, 'edge', (7.6, 8.4), 6)
        p2 = w.seg((8 + side * 1.3, 25.0), -22.5 if side == 1 else 202.5, 2.2, 0.9, 'ice', (7.45, 8.55))
        w.seg(p2, -45 if side == 1 else 225, 1.1, 0.48, 'edge', (7.65, 8.35), 8)
        w.seg((8 + side * 0.9, 27.8), -22.5 if side == 1 else 202.5, 1.4, 0.6, 'edge', (7.65, 8.35), 9)
    # Nucleo de cristal cian brillante en la cabeza del arpon
    jewel(w, 8, 22.8, 1.25, 'steel', 'crystal', 'core', 0.92)
    return w


def build_cana_batalla():
    """Cana de Batalla: cana corta azul noche/oro con carrete de combate grande y latigo de energia cian."""
    w = _w('cana_batalla', 'Cana de Batalla', [
        ('navy', '1d2656', 's'), ('navy2', '303f85', 's'), ('gold', 'f2c64e', 's'),
        ('gold2', 'b28024', 's'), ('steel', '90a2b8', 's'), ('dark', '30384e', 's'),
        ('grip', '282442', 's'), ('wrap', '4d4678', 's'),
        ('cyan', '44f2ff', 'flow'), ('glow', 'ccffff', 'pulse'), ('spark', 'ffffff', 'spark'),
    ], tilt=-20)
    # Empunadura acolchada con pomo dorado
    wrapped_grip(w, -6.5, 1.8, 'grip', 'wrap', 'gold', 2.0)
    ferrule(w, -7.2, 'gold', 2.7, 0.85)
    ferrule(w, 2.2, 'gold', 2.8, 0.75)
    # Carrete grande de combate montado a la derecha del mango (octogonal con nucleo cian y manivela)
    rc = (10.6, 4.4, 8.0)
    w.cen(rc, (3.6, 3.6, 3.2), 'dark')
    w.cen(rc, (3.2, 3.2, 3.6), 'gold', ('z', 45))
    w.cen(rc, (2.6, 2.6, 3.9), 'steel')
    w.cen(rc, (1.5, 1.5, 4.2), 'cyan', ('z', 45), 14)
    w.cen(rc, (0.8, 0.8, 4.35), 'spark', ('z', 45), 15)
    # Manivela dorada del carrete
    w.box((10.3, 1.6, 9.7), (10.9, 4.4, 10.2), 'gold')
    w.box((10.1, 1.2, 9.8), (11.1, 2.0, 11.1), 'gold2')
    # Cuerpo curvo de la cana corta de batalla con aros dorados
    rod_segs = [
        (90, 4.8, 1.9), (90, 4.4, 1.7), (67.5, 4.2, 1.5),
        (45, 3.8, 1.3), (22.5, 3.4, 1.1), (0, 2.8, 0.9),
    ]
    p = (8.0, 2.5)
    for k, (ang, ln, wd) in enumerate(rod_segs):
        q = w.seg(p, ang, ln, wd, 'navy' if k % 2 == 0 else 'navy2', (8 - wd / 2, 8 + wd / 2))
        # Anillo dorado y pasahilo en cada union
        w.cen((q[0], q[1], 8.0), (wd + 0.55, 0.65, wd + 0.55), 'gold')
        if k >= 2:
            w.cen((q[0] + 0.4, q[1] - 0.7, 8.0), (0.55, 0.55, 0.55), 'cyan', ('z', 45), 13)
        p = q
    # Latigo de linea de energia cian brillante en curva S dramatica desde la punta hasta el anzuelo
    whip_pts = [
        p, (p[0] + 1.4, p[1] - 2.4), (p[0] + 0.6, p[1] - 5.2),
        (p[0] - 2.2, p[1] - 7.6), (p[0] - 4.4, p[1] - 10.2),
        (p[0] - 2.6, p[1] - 12.8), (p[0] + 0.4, p[1] - 14.2),
        (p[0] + 1.2, p[1] - 17.0), (p[0] - 0.8, p[1] - 19.6),
    ]
    for a_pt, b_pt in zip(whip_pts, whip_pts[1:]):
        dx, dy = b_pt[0] - a_pt[0], b_pt[1] - a_pt[1]
        ang = round(math.degrees(math.atan2(dy, dx)) / 22.5) * 22.5
        ln = math.hypot(dx, dy)
        w.seg(a_pt, ang, ln, 0.52, 'cyan', (7.74, 8.26), 14)
        w.seg(a_pt, ang, ln * 0.7, 0.24, 'glow', (7.86, 8.14), 15)
    # Anzuelo de batalla en acero y cristal cian en la punta del latigo
    hx0, hy0 = whip_pts[-1]
    w.gem((hx0, hy0, 8.0), 1.3, 'cyan', 15)
    w.box((hx0 - 0.4, hy0 - 2.4, 7.6), (hx0 + 0.4, hy0 - 0.4, 8.4), 'steel')
    w.box((hx0 - 2.0, hy0 - 2.8, 7.6), (hx0 + 0.4, hy0 - 2.0, 8.4), 'steel')
    w.box((hx0 - 2.2, hy0 - 2.2, 7.65), (hx0 - 1.4, hy0 - 0.7, 8.35), 'steel')
    w.cen((hx0 - 1.8, hy0 - 0.5, 8.0), (0.7, 0.7, 0.7), 'glow', ('z', 45), 14)
    return w


def build_brujula_astral():
    """Brujula Astral: baston de madera/oro con astrolabio/brujula dorada arriba (sin letras) y cubos flotando."""
    w = _w('brujula_astral', 'Brujula Astral', [
        ('wood', '5c3c2a', 's'), ('wood2', '3e261a', 's'), ('navy', '1c2656', 's'),
        ('navy2', '2e3e86', 's'), ('gold', 'f4c74c', 's'), ('gold2', 'b68222', 's'),
        ('bronze', '8a6024', 's'), ('cyan', '38ecff', 'pulse'), ('core', 'd6ffff', 'pulse'),
        ('spark', 'ffffff', 'spark'), ('banner', '25377c', 's'), ('star', 'ffea88', 'spark'),
    ], tilt=-24)
    # Pomo rombo dorado con gema cian
    w.cen((8, -8.2, 8), (2.4, 2.4, 1.8), 'gold', ('z', 45))
    jewel(w, 8, -8.2, 1.05, 'gold2', 'cyan', 'core', 0.96)
    # Vara de madera tallada con anillos de oro y runas
    w.box((7.2, -6.5, 7.2), (8.8, 14.5, 8.8), 'wood')
    wrapped_grip(w, -4.5, 3.0, 'wood2', 'bronze', 'gold', 1.7)
    for y in (5.0, 9.2, 13.4):
        ferrule(w, y, 'gold', 2.35, 0.55)
    for y in (6.8, 11.2):
        rune(w, 8.0, y, 'gold', depth=0.88)
    # Cuello con gema cian y dos banderines astrales colgando
    w.cen((8, 14.8, 8), (3.0, 1.8, 2.2), 'gold2')
    jewel(w, 8, 14.8, 0.95, 'gold', 'cyan', 'core', 1.18)
    for side in (-1, 1):
        bx = 8 + side * 2.4
        w.box((bx - 0.65, 9.6, 7.82), (bx + 0.65, 14.4, 8.18), 'banner')
        w.box((bx - 0.72, 9.6, 7.78), (bx - 0.52, 14.4, 8.22), 'gold')
        w.box((bx + 0.52, 9.6, 7.78), (bx + 0.72, 14.4, 8.22), 'gold')
        w.cen((bx, 11.8, 8.0), (0.5, 0.5, 0.44), 'star', ('z', 45), 12)
    # Gran aro de brujula dorada con dial azul noche y rosa de los vientos cian (SIN letras N/S/E/O)
    cx, cy = 8.0, 22.0
    # Fondo del dial azul noche estrellado
    w.cen((cx, cy, 8.0), (8.2, 8.2, 1.1), 'navy')
    w.cen((cx, cy, 8.0), (7.6, 7.6, 1.25), 'navy2', ('z', 45))
    # Aro exterior dorado octogonal biselado + aro interior bronce
    r_out = 4.9
    for k in range(8):
        a = math.radians(k * 45)
        px, py = cx + r_out * math.sin(a), cy + r_out * math.cos(a)
        if k % 4 == 0:
            w.cen((px, py, 8.0), (4.2, 1.25, 1.9), 'gold')
            w.cen((px, py, 8.0), (3.6, 0.5, 2.05), 'gold2')
        elif k % 4 == 2:
            w.cen((px, py, 8.0), (1.25, 4.2, 1.9), 'gold')
            w.cen((px, py, 8.0), (0.5, 3.6, 2.05), 'gold2')
        else:
            ang = -45 if k in (1, 5) else 45
            w.cen((px, py, 8.0), (4.2, 1.25, 1.9), 'gold', ('z', ang))
    # 4 remates cardinales geometricos dorados + 4 rayos diagonales exteriores
    for k in range(4):
        a = math.radians(k * 90)
        px, py = cx + (r_out + 1.15) * math.sin(a), cy + (r_out + 1.15) * math.cos(a)
        w.cen((px, py, 8.0), (1.45, 1.45, 1.65), 'gold', ('z', 45))
        if k == 0:  # punta superior mas larga como flecha del norte
            w.cen((cx, cy + r_out + 2.35, 8.0), (0.85, 1.5, 0.9), 'gold')
            w.cen((cx, cy + r_out + 3.0, 8.0), (0.55, 0.55, 0.6), 'star', ('z', 45), 14)
        else:
            w.cen((px, py, 8.0), (0.7, 0.7, 1.85), 'gold2')
    for k in range(4):
        a = math.radians(k * 90 + 45)
        px, py = cx + (r_out + 1.2) * math.sin(a), cy + (r_out + 1.2) * math.cos(a)
        w.cen((px, py, 8.0), (0.8, 1.6, 0.9), 'gold2', ('z', -45 if k in (0, 2) else 45))
    # Rosa de los vientos central: estrella brillante de 4 puntas cian + 4 rayos dorados diagonales
    for ang in (45, -45):
        w.cen((cx, cy, 8.0), (0.55, 6.2, 1.55), 'gold', ('z', ang))
    w.cen((cx, cy, 8.0), (1.25, 7.6, 1.75), 'cyan', None, 14)
    w.cen((cx, cy, 8.0), (7.6, 1.25, 1.75), 'cyan', None, 14)
    w.cen((cx, cy, 8.0), (0.55, 6.8, 1.95), 'core', None, 15)
    w.cen((cx, cy, 8.0), (6.8, 0.55, 1.95), 'core', None, 15)
    w.gem((cx, cy, 8.0), 2.1, 'core', 15, 1.0)
    # 2 cubitos astrales cian flotando a los lados
    for sx, sy, sz in ((1.6, 19.2, 8.3), (14.4, 17.6, 7.7)):
        w.cen((sx, sy, sz), (1.35, 1.35, 1.35), 'cyan', ('y', 45), 14)
        w.cen((sx, sy, sz), (0.75, 0.75, 0.75), 'core', ('z', 45), 15)
    return w


def e7_weapons():
    return [
        build_aguijon_colmena(),
        build_colmillo_eclipse(),
        build_martillo_brasas(),
        build_daga_vacio(),
        build_arpon_abisal(),
        build_cana_batalla(),
        build_brujula_astral(),
    ]


# ---------------------------------------------------------------------------
# Bolsa de Accesorios ilustrada (2 a 6 filas, alineada a la grilla 9xN)
# ---------------------------------------------------------------------------
def build_bolsa_panel(rows):
    """Compone el marco ilustrado de Bolsa de Accesorios para `rows` filas de cofre (2..6).

    Medidas exactas del contenedor vanilla:
    - Ancho total: 224 px (grilla de 9 slots empieza en x=31, cada slot 18x18 -> termina x=193).
    - Encabezado: y=0..56 (SPLIT=56; fila 0 de slots empieza en y=57).
    - Filas del cofre: rows * 18 px (filas 0..rows-2 = estantes de madera; fila rows-1 = controles).
    - Placa 'Inventario': y = 57 + rows*18 + 3 (alto 10 px).
    - Inventario del jugador (3 filas): y = 57 + rows*18 + 14 (54 px), gap 4 px, hotbar (18 px).
    - Borde inferior: 22 px. Altura total = 280 - (6 - rows) * 18.
    """
    from escape_menu import text
    from services_ui import outlined

    marco = Image.open(ART_DIR / 'bolsa_marco.png').convert('RGBA')
    mw, mh = marco.size  # 499 x 420
    height = 280 - (6 - rows) * 18
    chest_y0 = 56
    chest_h = rows * 18 + 2
    chest_y1 = chest_y0 + chest_h
    inv_label_y = 57 + rows * 18 + 3
    inv_y0 = 57 + rows * 18 + 14
    hotbar_y0 = inv_y0 + 3 * 18 + 4

    im = Image.new('RGBA', (224, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # 1. Cuerpo base piedra oscura + bordes laterales tallados con enredaderas del marco original
    d.rectangle((0, 48, 223, height - 1), fill='#1b1a29', outline='#0d0c14')
    # Laterales piedra/madera con hiedra de bolsa_marco (x=0..54 y x=445..499, y=106..328)
    left_side = marco.crop((0, 106, 54, 326)).resize((27, max(24, chest_h + 14)), Image.Resampling.LANCZOS)
    right_side = marco.crop((445, 106, mw, 326)).resize((27, max(24, chest_h + 14)), Image.Resampling.LANCZOS)
    im.alpha_composite(left_side, (0, 50))
    im.alpha_composite(right_side, (197, 50))

    # Laterales inferiores de piedra oscura hasta el fondo
    lower_h = max(16, height - (chest_y1 + 6))
    left_low = marco.crop((0, 290, 46, mh - 14)).resize((27, lower_h), Image.Resampling.LANCZOS)
    right_low = marco.crop((mw - 46, 290, mw, mh - 14)).resize((27, lower_h), Image.Resampling.LANCZOS)
    im.alpha_composite(left_low, (0, chest_y1 + 4))
    im.alpha_composite(right_low, (197, chest_y1 + 4))

    # Borde inferior tallado de piedra
    bottom_bar = marco.crop((0, mh - 20, mw, mh)).resize((224, 16), Image.Resampling.LANCZOS)
    im.alpha_composite(bottom_bar, (0, height - 16))
    # Esquinas inferiores: mochilita de aventurero (izq) y cristal astral con libros (der), sin pisar los slots!
    satchel = marco.crop((0, 320, 94, mh - 6)).resize((26, 30), Image.Resampling.LANCZOS)
    crystals = marco.crop((mw - 94, 320, mw, mh - 6)).resize((26, 30), Image.Resampling.LANCZOS)
    im.alpha_composite(satchel, (0, height - 34))
    im.alpha_composite(crystals, (198, height - 34))

    # 2. Encabezado ilustrado (y=0..56): pergamino limpio + banderines purpura + enredaderas
    head = marco.crop((0, 0, mw, 108)).resize((224, 56), Image.Resampling.LANCZOS)
    im.alpha_composite(head, (0, 0))
    # Titulo en dos lineas centradas dentro del pergamino crema (como en menus-ilustrados.png, 0 superposicion!)
    for line_txt, ty in (('BOLSA DE', 11), ('ACCESORIOS', 21)):
        for dx, dy in ((0, 1), (1, 0)):
            text(im, line_txt, (112 + dx, ty + dy), color='#f5e2b5')
        text(im, line_txt, (112, ty), color='#3b2210')

    # 3. Gabinete interior de madera de nogal + terciopelo oscuro estrellado + estantes alineados a 18px!
    d = ImageDraw.Draw(im)
    # Marco interior de madera de nogal rodeando el area del cofre (x=25..198, y=54..chest_y1+2)
    d.rectangle((25, 54, 198, chest_y1 + 2), fill='#3a2213', outline='#1b0f08')
    d.rectangle((26, 55, 197, chest_y1 + 1), outline='#8e5b2e')
    d.rectangle((28, 56, 195, chest_y1 - 1), fill='#171424')

    # Estrellitas sutiles en el terciopelo azul noche
    for r in range(rows - 1):
        ry = 57 + r * 18
        # Fondo nicho terciopelo por fila
        d.rectangle((30, ry, 193, ry + 17), fill='#1a172b')
        for c in range(9):
            sx = 31 + c * 18
            # Nicho oscuro de cada ranura (deja hueco transparente solo en el centro del inventario del jugador;
            # en las casillas del cofre el item se dibuja ENCIMA del glifo de fondo, asi que el estante queda detras!)
            d.rectangle((sx, ry, sx + 17, ry + 15), fill='#221d36', outline='#342c4c')
            d.line((sx + 1, ry + 1, sx + 16, ry + 1), fill='#141022')
            d.line((sx + 1, ry + 1, sx + 1, ry + 14), fill='#141022')
            # Separador de madera vertical muy fino entre nichos
            if c > 0:
                d.line((sx, ry, sx, ry + 15), fill='#4d2e19')
        # Estante real de madera de nogal biselada justo debajo de los iconos de la fila!
        d.rectangle((29, ry + 15, 194, ry + 17), fill='#7a4923')
        d.line((29, ry + 15, 194, ry + 15), fill='#b87c44')  # brillo superior del estante
        d.line((29, ry + 17, 194, ry + 17), fill='#2b170b')  # sombra inferior del estante

    # 4. Fila inferior del cofre (fila rows-1): barra de controles con marcos de laton/oro en las 5 casillas activas
    ctrl_y = 57 + (rows - 1) * 18
    d.rectangle((29, ctrl_y, 194, ctrl_y + 17), fill='#241c2f', outline='#5e4529')
    d.line((29, ctrl_y, 194, ctrl_y), fill='#b08542')
    for c in range(9):
        sx = 31 + c * 18
        if c in (0, 2, 4, 6, 8):
            # Ranura de boton de control destacada en oro/bronce
            d.rectangle((sx, ctrl_y, sx + 17, ctrl_y + 17), fill='#1b1526', outline='#cfa252')
            d.rectangle((sx + 1, ctrl_y + 1, sx + 16, ctrl_y + 16), fill='#261f38', outline='#5a4326')
        else:
            # Adorno entre botones (remache dorado)
            d.rectangle((sx + 2, ctrl_y + 2, sx + 15, ctrl_y + 15), fill='#1c1729', outline='#382c42')
            d.polygon([(sx + 8, ctrl_y + 6), (sx + 11, ctrl_y + 9), (sx + 8, ctrl_y + 12), (sx + 5, ctrl_y + 9)],
                      fill='#8a6936')

    # 5. Area del Inventario del jugador (con placa legible y huecos 100% transparentes)
    d.rectangle((27, chest_y1 + 1, 196, height - 15), fill='#221f30', outline='#5a4636')
    # Placa de "Inventario" en pergamino claro para que el texto oscuro de Minecraft se lea perfecto
    d.rectangle((31, inv_label_y, 192, inv_label_y + 9), fill='#c8b896', outline='#8f6e3c')
    d.line((32, inv_label_y + 1, 191, inv_label_y + 1), fill='#efe2c0')
    for x in (31, 192):
        dx = 3 if x < 100 else -3
        d.polygon([(x, inv_label_y + 4), (x + dx, inv_label_y + 1), (x + dx * 2, inv_label_y + 4), (x + dx, inv_label_y + 7)],
                  fill='#cfa252')

    # 3 filas de inventario + hotbar: bordes dorados/piedra y centro transparente (0,0,0,0)
    for row in (*range(3), 4):
        y = inv_y0 + row * 18 if row < 3 else hotbar_y0
        for col in range(9):
            x = 31 + col * 18
            d.rectangle((x, y, x + 17, y + 17), outline='#8e7652')
            d.rectangle((x + 1, y + 1, x + 16, y + 16), fill=(0, 0, 0, 0))

    return im


def _png(im):
    buf = io.BytesIO()
    im.save(buf, 'PNG')
    return buf.getvalue()


def generate(cfg, art_path, preview):
    from services_ui import glyph_parts
    from weapon_showcase import render as render_weapon

    files = {}
    icons = {}

    # 1. 42 Iconos de accesorios (72x72)
    for iid, a in cfg['items'].items():
        image = icon(a['line'], a['stage'])
        icons[iid] = image
        files[f'assets/astral/textures/item/e7/{iid}.png'] = _png(image)
        files[f'assets/astral/models/item/e7/{iid}.json'] = json.dumps(
            dict(parent='minecraft:item/generated', textures={'layer0': f'astral:item/e7/{iid}'})
        ).encode()
        files[f'assets/astral/items/e7/{iid}.json'] = json.dumps(
            {'model': {'type': 'minecraft:model', 'model': f'astral:item/e7/{iid}'}}
        ).encode()

    # 2. 7 Armas 3D al nivel del Arsenal (texturas en item/e7_armas/ para pasar pack_audit, merge_pack y probar_accesorios_paper)
    weapons = e7_weapons()
    problems = v.check(weapons)
    if problems:
        raise ValueError('Problemas en modelos 3D E7: ' + '; '.join(problems))
    for w in weapons:
        tex_im, frames = v.texture(w)
        files[f'assets/astral/textures/item/e7_armas/{w.iid}.png'] = _png(tex_im)
        if frames > 1:
            files[f'assets/astral/textures/item/e7_armas/{w.iid}.png.mcmeta'] = json.dumps(
                {'animation': {'frametime': v.FRAMETIME, 'interpolate': True}}, indent=1
            ).encode()
        mj = v.model_json(w)
        if w.iid == 'cana_batalla':
            # 22/12: la cana de batalla se construye hacia +X; rotar +90 en Y apunta hacia adelante (-Z).
            mj['display']['thirdperson_righthand'] = {'rotation': [0, 90, -22], 'translation': [0, 3.5, 1.2], 'scale': [0.85, 0.85, 0.85]}
            mj['display']['thirdperson_lefthand'] = {'rotation': [0, -90, 22], 'translation': [0, 3.5, 1.2], 'scale': [0.85, 0.85, 0.85]}
            mj['display']['firstperson_righthand'] = {'rotation': [0, 90, -14], 'translation': [1.2, 3.2, 1.2], 'scale': [0.66, 0.66, 0.66]}
            mj['display']['firstperson_lefthand'] = {'rotation': [0, -90, 14], 'translation': [1.2, 3.2, 1.2], 'scale': [0.66, 0.66, 0.66]}
        files[f'assets/astral/models/item/e7/{w.iid}.json'] = json.dumps(mj, indent=1).encode()
        files[f'assets/astral/items/e7/{w.iid}.json'] = json.dumps(
            {'model': {'type': 'minecraft:model', 'model': f'astral:item/e7/{w.iid}'}}, indent=1
        ).encode()

    # 3. Bolsa de Accesorios ilustrada (2 a 6 filas)
    views = []
    sample_icons = list(icons.values())
    for rows in range(2, 7):
        im = build_bolsa_panel(rows)
        providers = []
        advances = {'\uec00': -32, '\uec04': 32}
        for n, ((part, ascent), char, back) in enumerate(zip(glyph_parts(im, 56), ('\uec01', '\uec03'), ('\uec02', '\uec05'))):
            path = f'font/e7/bolsa_{rows}_{n}.png'
            files['assets/astral/textures/' + path] = _png(part)
            providers.append(dict(type='bitmap', file='astral:' + path, height=part.height, ascent=ascent, chars=[char]))
            advances[back] = -(part.getbbox()[2] + 1)
        providers += [dict(type='space', advances=advances), dict(type='reference', id='minecraft:default')]
        files[f'assets/astral/font/e7_bolsa_{rows}.json'] = json.dumps(dict(providers=providers)).encode()

        # Mockup visual para la preview (con iconos reales colocados en los estantes)
        mock = Image.new('RGBA', im.size, '#151822')
        mock.alpha_composite(im)
        for n, ic in enumerate(sample_icons[:(rows - 1) * 9]):
            mock.alpha_composite(ic.resize((16, 16), Image.Resampling.LANCZOS),
                                 (32 + (n % 9) * 18, 58 + (n // 9) * 18))
        views.append(mock)

    # 4. Preview completa (antes vs despues + 42 iconos + 3 tamanos de Bolsa + 7 armas 3D)
    _save_preview(icons, views, weapons, preview)
    return files


def _font(size, bold=False):
    for p in (
        'C:/Windows/Fonts/seguisb.ttf' if bold else 'C:/Windows/Fonts/segoeui.ttf',
        'C:/Windows/Fonts/arialbd.ttf' if bold else 'C:/Windows/Fonts/arial.ttf',
    ):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _save_preview(icons, views, weapons, preview_path):
    from weapon_showcase import render as render_weapon

    f_title = _font(22, True)
    f_sub = _font(15, True)
    f_lbl = _font(12, False)

    W = 1480
    # Secciones: encabezado + 42 iconos (3x14) + Bolsa (3 tamanos) + 7 armas 3D + comparativa ANTES/DESPUES
    has_old = OLD_PREVIEW.exists()
    H = 1480 if has_old else 1120
    sheet = Image.new('RGBA', (W, H), '#111622')
    d = ImageDraw.Draw(sheet)

    d.text((22, 14), 'E7 ACCESORIOS — REDISEÑO COMPLETO (42 ICONOS + BOLSA ILUSTRADA + 7 ARMAS 3D)', font=f_title, fill='#f5d996')

    # --- Seccion 1: 42 Iconos (14 columnas x 3 filas: fila=etapa, col=linea) ---
    d.text((22, 48), '42 ICONOS PIXEL ART (72 px · Talisman / Anillo / Reliquia por linea)', font=f_sub, fill='#9cd6e6')
    lines_order = list(ATLAS_MAP.keys())
    for c, line in enumerate(lines_order):
        cx = 22 + c * 103
        d.text((cx + 48, 72), line.upper(), anchor='mm', font=f_lbl, fill='#e6d6a8')
        for stage in (1, 2, 3):
            iid = f'{line}_{stage}'
            cy = 86 + (stage - 1) * 84
            d.rounded_rectangle((cx + 6, cy, cx + 88, cy + 80), radius=6, fill='#1b2236', outline='#39435f')
            sheet.alpha_composite(icons[iid], (cx + 11, cy + 4))

    # --- Seccion 2: Bolsa de Accesorios (2, 4 y 6 filas a 1.5x) ---
    by0 = 352
    d.text((22, by0), 'BOLSA DE ACCESORIOS ILUSTRADA (2, 4 Y 6 FILAS · ALINEADA A 9 COLUMNAS)', font=f_sub, fill='#9cd6e6')
    bx = 24
    for rows, view in ((2, views[0]), (4, views[2]), (6, views[4])):
        scaled = view.resize((round(view.width * 1.45), round(view.height * 1.45)), Image.Resampling.NEAREST)
        sheet.alpha_composite(scaled, (bx, by0 + 28))
        d.text((bx + scaled.width // 2, by0 + 36 + scaled.height), f'Bolsa {rows} filas', anchor='mm', font=f_lbl, fill='#dce5f0')
        bx += scaled.width + 24

    # --- Seccion 3: Las 7 Armas 3D al nivel del Arsenal ---
    wy0 = 815
    d.text((22, wy0), '7 ARMAS 3D REHECHAS AL NIVEL DEL ARSENAL (CON ANIMACION Y GLOWMASK)', font=f_sub, fill='#9cd6e6')
    cell_w = 204
    for n, w in enumerate(weapons):
        wx = 24 + n * cell_w
        d.rounded_rectangle((wx, wy0 + 26, wx + cell_w - 10, wy0 + 288), radius=10, fill='#182032', outline='#3c4a66')
        ren = render_weapon(w, (cell_w - 22, 232), yaw=-26, pitch=-10)
        sheet.alpha_composite(ren, (wx + 6, wy0 + 30))
        d.text((wx + (cell_w - 10) // 2, wy0 + 266), WEAPON_DISPLAY_NAMES.get(w.iid, w.name), anchor='mm', font=f_lbl, fill='#f3e3ba')
        d.text((wx + (cell_w - 10) // 2, wy0 + 280), f'({w.iid} · {len(w.els)} pzas)', anchor='mm', font=_font(10), fill='#8e9fb8')

    # --- Seccion 4: Comparativa ANTES vs DESPUES ---
    if has_old:
        cy0 = 1118
        d.line((20, cy0 - 6, W - 20, cy0 - 6), fill='#3a455e', width=2)
        d.text((22, cy0), 'COMPARATIVA DIRECTA: ANTES (E7 ORIGINAL) vs DESPUES (REDISEÑO ACTUAL)', font=f_sub, fill='#f5b082')
        old_im = Image.open(OLD_PREVIEW).convert('RGBA')
        # Panel ANTES (izquierda)
        old_fit = ImageOps.contain(old_im, (680, 320), Image.Resampling.LANCZOS)
        d.rounded_rectangle((22, cy0 + 26, 718, cy0 + 354), radius=8, fill='#171c29', outline='#6e3d42')
        sheet.alpha_composite(old_fit, (22 + (696 - old_fit.width) // 2, cy0 + 30))
        d.text((370, cy0 + 344), 'ANTES: iconos vectoriales planos, menu superpuesto, armas de cubos simples', anchor='mm', font=f_lbl, fill='#f09c9c')
        # Panel DESPUES (derecha: miniatura del nuevo diseño de arriba)
        new_crop = sheet.crop((14, 60, W - 14, 1108))
        new_fit = ImageOps.contain(new_crop, (680, 320), Image.Resampling.LANCZOS)
        d.rounded_rectangle((746, cy0 + 26, 1456, cy0 + 354), radius=8, fill='#171c29', outline='#3f7a5a')
        sheet.alpha_composite(new_fit, (746 + (710 - new_fit.width) // 2, cy0 + 30))
        d.text((1101, cy0 + 344), 'DESPUES: 42 iconos pixel art, Bolsa ilustrada a medida, 7 armas 3D nivel Arsenal', anchor='mm', font=f_lbl, fill='#9ef0b8')

    preview_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = preview_path.with_suffix('.tmp.png')
    sheet.convert('RGB').save(tmp)
    tmp.replace(preview_path)


if __name__ == '__main__':
    from accesorios import config, ART, OUT
    from cocina import write_zip
    from pack_audit import audit
    cfg = config()
    preview = HERE.parent / 'build' / 'previews' / 'accesorios.png'
    delta = generate(cfg, ART, preview)
    OUT.mkdir(parents=True, exist_ok=True)
    write_zip(OUT / 'pack-delta.zip', delta)
    checked = audit(OUT / 'pack-delta.zip')
    print(f'E7 pack-delta.zip regenerado ({len(delta)} archivos, {checked} refs auditadas) -> {preview}')
