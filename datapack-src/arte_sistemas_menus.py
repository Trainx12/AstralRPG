# -*- coding: utf-8 -*-
"""5 Menus Ilustrados de cofre (6 filas, HD 2x 448x560) para la Expansion 12/2026:
- gremio_cazadores (E4)
- pesca (E5)
- clanes (E9)
- libro_cronista (E10)
- mazmorras_mods (E8)

Segunda vuelta de calidad (08/12/2026):
- Marcos arquitectonicos ilustrados con piedra/madera biselada, sombras proyectadas, iluminacion
  radial (faroles, velas, braseros de alma), cristales de amatista, olas marinas, enredaderas,
  estandartes y carteles ornamentados al nivel de Atlas / Comisiones.
- Etiquetas en Clanes en 1 sola linea nitida con icono miniatura (nada de MIEM/BROS partido).
- Conserva 100% los mismos slots libres, misma grilla 9x6 (x=31+18*c, y=57+18*r), huecos
  interiores transparentes y mismos codigos PUA (0xF700..0xF75F) para no romper E8/E9.
"""
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from escape_menu import text as mc_text  # noqa: E402
from services_ui import png, outlined  # noqa: E402

OUT_DIR = HERE / 'pack-source' / 'arte_sistemas' / 'menus'
K = 2
W = 224
ROWS = 6
H = 57 + ROWS * 18 + 115  # 280 gui px -> 560 px a 2x

START = '\uf700'
END = '\uf701'
ADV112 = '\uf702'

MENU_ORDER = (
    'gremio_cazadores',
    'pesca',
    'clanes',
    'libro_cronista',
    'mazmorras_mods',
)

MENU_META = {
    'gremio_cazadores': {
        'sistema': 'E4',
        'nombre': 'Gremio de Cazadores',
        'filas': 6,
        'slots_libres': {
            'cabecera': [4, 8],
            'encargo_colmena': [10, 19, 28],
            'encargo_eclipse': [12, 21, 30],
            'encargo_brasas': [14, 23, 32],
            'encargo_vacio': [16, 25, 34],
            'trofeos_fila': [37, 39, 41, 43],
            'navegacion': [45, 49, 51, 53],
        },
        'descripcion': 'Tablon de madera con 4 pergaminos de caza (cols 1,3,5,7; filas 1-3: jefe/nivel/aceptar) y 4 escudos de trofeo abajo (fila 4).',
    },
    'pesca': {
        'sistema': 'E5',
        'nombre': 'Pesca y Bestiario Marino',
        'filas': 6,
        'slots_libres': {
            'cabecera': [1, 4, 7, 8],
            'vitrina_fila1': list(range(9, 18)),
            'vitrina_fila2': list(range(18, 27)),
            'vitrina_fila3': list(range(27, 36)),
            'pestanas': [37, 39, 41, 43],
            'navegacion': [45, 48, 49, 50, 53],
        },
        'descripcion': 'Vitrina marina de 3 estantes completos (27 slots: 9..35) para peces trofeo, bestiario, canas y carnadas, mas barra de pestanas y Pez del Dia.',
    },
    'clanes': {
        'sistema': 'E9',
        'nombre': 'Menu de Clanes',
        'filas': 6,
        'slots_libres': {
            'cabecera': [0, 4, 8],
            'banco_boton': [9],
            'banco_slots': list(range(11, 18)),
            'miembros_boton': [18],
            'miembros_slots': list(range(20, 27)),
            'misiones_boton': [27],
            'misiones_slots': list(range(29, 36)),
            'acciones': [38, 40, 42],
            'navegacion': [45, 48, 49, 50, 53],
        },
        'descripcion': 'Tres estantes etiquetados (BANCO fila 1, MIEMBROS fila 2, MISIONES fila 3) con boton en col 0 y 7 casillas reales a la derecha (cols 2..8).',
    },
    'libro_cronista': {
        'sistema': 'E10',
        'nombre': 'Libro del Cronista (/lore)',
        'filas': 6,
        'slots_libres': {
            'pagina_derecha_nav': [5, 6, 7, 8],
            'paginas_grilla_3x3': [14, 15, 16, 23, 24, 25, 32, 33, 34],
            'hitos_recompensa': [41, 42, 43],
            'navegacion': [45, 46, 47, 49, 53],
        },
        'descripcion': 'Libro abierto: pagina izquierda ilustrada (isla astral y luna, sin slots encima), pagina derecha con nav (5-8) y grilla 3x3 de paginas (14-16, 23-25, 32-34).',
    },
    'mazmorras_mods': {
        'sistema': 'E8',
        'nombre': 'Mazmorras — Modificadores y Reporte',
        'filas': 6,
        'slots_libres': {
            'semana_modificadores': [10, 19, 28, 37],
            'reporte_nota': [15],
            'reporte_stats': [22, 23, 24, 25],
            'reporte_detalles': [31, 32, 33, 34],
            'reporte_acciones': [40, 41, 42],
            'navegacion': [45, 49, 53],
        },
        'descripcion': 'Izquierda: pergamino SEMANA (slots 10 afijo, 19 bendicion, 28 rotacion, 37 ranking). Derecha: REPORTE DE COMPLETACION con nota (slot 15 con laurel) y stats.',
    },
    'armaduras_especiales': {
        'sistema': 'E13',
        'nombre': 'Armaduras Especiales (fuente astral:e13)',
        'filas': 6,
        'font_id': 'astral:e13',
        'ruta_font_json': 'assets/astral/font/e13.json',
        'slots_libres': {
            'set_0_escarcha': [10, 11, 19, 20],
            'set_1_tormenta': [12, 13, 21, 22],
            'set_2_paladin_solar': [14, 15, 23, 24],
            'set_3_nigromante': [16, 17, 25, 26],
            'set_4_reliquia_antigua': [37, 38, 46, 47],
            'set_5_golem_hierro': [39, 40, 48, 49],
            'set_6_espectro': [41, 42, 50, 51],
            'set_7_dragon_estelar': [43, 44, 52, 53],
        },
        'descripcion': 'Galeria de 8 sets especiales (2x2 slots por set en 10-17/19-26 y 37-44/46-53) con placas tematicas en filas 0 y 3. Usa fuente dedicada astral:e13 (mismos glifos 0xF700..0xF75D).',
    },
}

DEDICATED_MENUS = (
    ('armaduras_especiales', 'astral:e13', 'assets/astral/font/e13.json', 0xF750),
)


def all_used_slots(kind):
    s = set()
    for vals in MENU_META[kind]['slots_libres'].values():
        s.update(vals)
    return sorted(s)


# ==============================================================================
# PRIMITIVAS ILUSTRADAS HD 2x (degradados, piedra esculpida, madera, cristales, luz)
# ==============================================================================
def hx(c, a=255):
    c = c.lstrip('#')
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), a)


def mix(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(len(c1)))


def add_shadow(im, box, radius=6, alpha=110):
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    x0, y0, x1, y1 = box
    for i in range(radius, 0, -2):
        a = int(alpha * (1.0 - (i - 1) / max(1, radius)))
        sd.rounded_rectangle((x0 - i + 3, y0 - i + 4, x1 + i + 3, y1 + i + 5), radius=6, fill=(8, 6, 14, a))
    im.alpha_composite(sh)


def add_glow(im, cx, cy, col, max_r=44, max_a=76):
    gl = Image.new('RGBA', im.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(gl)
    r, g, b, _ = hx(col)
    steps = 7
    for i in range(steps, 0, -1):
        rad = int(max_r * i / steps)
        a = int(max_a * ((1.0 - (i - 1) / steps) ** 1.45))
        gd.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(r, g, b, a))
    im.alpha_composite(gl)


def draw_wood_planks(im, box, base='#4c2e1b', dark='#26150a', hi='#73492c', plank_h=28, vertical=False, seed='wd'):
    x0, y0, x1, y1 = box
    px = im.load()
    rng = random.Random(seed)
    cb, cd, ch = hx(base), hx(dark), hx(hi)
    for y in range(max(0, y0), min(im.height, y1)):
        for x in range(max(0, x0), min(im.width, x1)):
            pos = x - x0 if vertical else y - y0
            perp = y - y0 if vertical else x - x0
            band = pos % plank_h
            idx = pos // plank_h
            tone_shift = math.sin(idx * 1.9 + 0.5) * 0.12
            grain = math.sin(perp * 0.11 + math.sin(pos * 0.35 + idx) * 1.6 + idx * 2.1)
            n = rng.randint(-3, 3)
            if band == 0 or band == plank_h - 1:
                c = cd
            elif band == 1 or band == 2:
                c = mix(cb, ch, 0.42 if band == 1 else 0.18)
            elif band == plank_h - 2:
                c = mix(cb, cd, 0.32)
            else:
                c = mix(cb, ch if grain > 0.35 else cd, 0.16 if grain > 0.35 else (0.14 if grain < -0.35 else 0.0))
                if tone_shift > 0:
                    c = mix(c, ch, tone_shift)
                else:
                    c = mix(c, cd, -tone_shift)
            # Sutil sombreado vertical global (arriba mas luz, abajo mas sombra)
            vt = (y - y0) / max(1, y1 - y0)
            c = mix(c, cd, vt * 0.18)
            px[x, y] = (max(0, min(255, c[0] + n)), max(0, min(255, c[1] + n)), max(0, min(255, c[2] + n)), 255)
    # Clavos sutiles en extremos de tablones
    d = ImageDraw.Draw(im)
    if not vertical:
        for yy in range(y0 + plank_h // 2, y1 - 6, plank_h):
            for nx in (x0 + 10, x1 - 12):
                d.rectangle((nx, yy - 1, nx + 3, yy + 2), fill='#1a110b', outline='#7a5c3e')


def draw_stone_bricks(im, box, base='#2b253a', mortar='#120e1b', hi='#4c4366', bw=34, bh=18, seed='st'):
    x0, y0, x1, y1 = box
    px = im.load()
    rng = random.Random(seed)
    cb, cm, ch = hx(base), hx(mortar), hx(hi)
    for y in range(max(0, y0), min(im.height, y1)):
        row = (y - y0) // bh
        ry = (y - y0) % bh
        off = (bw // 2) if (row % 2) else 0
        for x in range(max(0, x0), min(im.width, x1)):
            rx = (x - x0 + off) % bw
            bseed = ((x - x0 + off) // bw) * 97 + row * 31
            br = random.Random(f'{seed}/{bseed}').uniform(-0.12, 0.12)
            n = rng.randint(-3, 3)
            if ry == bh - 1 or rx == bw - 1:
                c = cm
            elif ry == 0 or rx == 0:
                c = mix(cb, ch, 0.48)
            elif ry == 1:
                c = mix(cb, ch, 0.22)
            elif ry == bh - 2 or rx == bw - 2:
                c = mix(cb, cm, 0.38)
            else:
                c = cb
            vt = (y - y0) / max(1, y1 - y0)
            c = mix(c, cm, vt * 0.20)
            px[x, y] = (
                max(0, min(255, int(c[0] * (1 + br)) + n)),
                max(0, min(255, int(c[1] * (1 + br)) + n)),
                max(0, min(255, int(c[2] * (1 + br)) + n)),
                255,
            )


def draw_sculpted_border(im, outer_box, inner_box, base='#352d47', hi='#645685', lo='#161121',
                         trim='#d8a846', trim_hi='#fff0a6', corner_style='gold'):
    """Marco exterior esculpido en 3D con bloques biselados, esquineras metalicas y remaches."""
    d = ImageDraw.Draw(im)
    ox0, oy0, ox1, oy1 = outer_box
    ix0, iy0, ix1, iy1 = inner_box
    # Contorno exterior grueso oscuro + bisel superior/izquierdo luminoso
    d.rounded_rectangle((ox0 - 2, oy0 - 2, ox1 + 2, oy1 + 2), 10, outline='#09070d', width=3)
    d.rounded_rectangle((ox0, oy0, ox1, oy1), 8, outline=lo, width=2)
    d.line((ox0 + 8, oy0 + 2, ox1 - 8, oy0 + 2), fill=hi, width=2)
    d.line((ox0 + 2, oy0 + 8, ox0 + 2, oy1 - 8), fill=hi, width=2)
    d.line((ox0 + 8, oy1 - 2, ox1 - 8, oy1 - 2), fill=lo, width=2)
    d.line((ox1 - 2, oy0 + 8, ox1 - 2, oy1 - 8), fill=lo, width=2)
    # Moldura interior dorada/metalica con doble bisel
    d.rectangle((ix0 - 4, iy0 - 4, ix1 + 4, iy1 + 4), outline='#0e0a12', width=2)
    d.rectangle((ix0 - 2, iy0 - 2, ix1 + 2, iy1 + 2), outline=trim, width=2)
    d.line((ix0 - 2, iy0 - 2, ix1 + 2, iy0 - 2), fill=trim_hi, width=2)
    d.line((ix0 - 2, iy0 - 2, ix0 - 2, iy1 + 2), fill=trim_hi, width=2)
    # Esquineras metalicas ornamentadas en L con remaches
    corners = [
        (ox0, oy0, 1, 1), (ox1, oy0, -1, 1),
        (ox0, oy1, 1, -1), (ox1, oy1, -1, -1),
    ]
    for cx, cy, sx, sy in corners:
        pts = [
            (cx, cy), (cx + 28 * sx, cy), (cx + 28 * sx, cy + 8 * sy),
            (cx + 12 * sx, cy + 8 * sy), (cx + 8 * sx, cy + 12 * sy),
            (cx + 8 * sx, cy + 28 * sy), (cx, cy + 28 * sy),
        ]
        d.polygon(pts, fill=trim if corner_style == 'gold' else base, outline='#120c08')
        d.ellipse((cx + 4 * sx - 3, cy + 4 * sy - 3, cx + 4 * sx + 3, cy + 4 * sy + 3),
                  fill=trim_hi, outline='#2a1a08')
        d.ellipse((cx + 20 * sx - 2, cy + 4 * sy - 2, cx + 20 * sx + 2, cy + 4 * sy + 2),
                  fill=trim_hi, outline='#2a1a08')
        d.ellipse((cx + 4 * sx - 2, cy + 20 * sy - 2, cx + 4 * sx + 2, cy + 20 * sy + 2),
                  fill=trim_hi, outline='#2a1a08')


def draw_parchment(im, box, base='#edd7a6', edge='#b3894c', dark='#4e3315', ragged=False, shadow=True, seed='pc'):
    if shadow:
        add_shadow(im, box, radius=6, alpha=95)
    x0, y0, x1, y1 = box
    px = im.load()
    rng = random.Random(seed)
    cb, ce, cd = hx(base), hx(edge), hx(dark)
    chi = mix(cb, (255, 248, 228, 255), 0.24)
    for y in range(max(0, y0), min(im.height, y1)):
        for x in range(max(0, x0), min(im.width, x1)):
            if ragged:
                jit_t = int(math.sin(x * 0.22 + 0.7) * 2.5)
                jit_b = int(math.cos(x * 0.26 + 1.1) * 3.0)
                if y < y0 + max(0, jit_t) or y > y1 - 1 - max(0, jit_b):
                    continue
            dist = min(x - x0, x1 - 1 - x, y - y0, y1 - 1 - y)
            n = rng.randint(-4, 4)
            if dist <= 1:
                c = cd
            elif dist <= 4:
                c = ce
            elif dist <= 10:
                c = mix(ce, cb, (dist - 4) / 6.0)
            else:
                # Suave degradado de papel viejo (luz arriba, calido abajo)
                vt = (y - y0) / max(1, y1 - y0)
                stain = math.sin(x * 0.055) * math.cos(y * 0.065)
                c = mix(chi, cb, 0.45 + vt * 0.45)
                if stain > 0.35:
                    c = mix(c, ce, 0.16)
            px[x, y] = (max(0, min(255, c[0] + n)), max(0, min(255, c[1] + n)), max(0, min(255, c[2] + n)), 255)


def draw_crystal_cluster(im, cx, cy, flip_x=1, flip_y=1, col_hi='#f0b8ff', col_mid='#9e3ee6', col_lo='#3f1278', scale=1.0):
    """Racimo de cristales de amatista facetados con halo brillante (estilo Comisiones)."""
    add_glow(im, cx, cy, col_mid, max_r=int(34 * scale), max_a=68)
    d = ImageDraw.Draw(im)
    shards = [
        (0, 0, -6, -30, 8, -24, 10, 4),
        (8, 2, 16, -22, 24, -12, 16, 8),
        (-8, 4, -22, -14, -14, -22, -2, 8),
    ]
    for p0x, p0y, p1x, p1y, p2x, p2y, p3x, p3y in shards:
        pts = [
            (cx + int(p0x * flip_x * scale), cy + int(p0y * flip_y * scale)),
            (cx + int(p1x * flip_x * scale), cy + int(p1y * flip_y * scale)),
            (cx + int(p2x * flip_x * scale), cy + int(p2y * flip_y * scale)),
            (cx + int(p3x * flip_x * scale), cy + int(p3y * flip_y * scale)),
        ]
        mid_top = ((pts[1][0] + pts[2][0]) // 2, (pts[1][1] + pts[2][1]) // 2)
        d.polygon(pts, fill=col_mid, outline='#1a0730')
        # Faceta izquierda clara + faceta derecha sombra
        d.polygon([pts[0], pts[1], mid_top], fill=col_hi)
        d.polygon([pts[0], mid_top, pts[2], pts[3]], fill=col_lo)
        d.line([pts[1], mid_top], fill='#ffffff', width=2)


def draw_vine(im, pts, leaf_hi='#76c94c', leaf_mid='#3e8a2e', leaf_lo='#1d4d18'):
    """Enredadera organica con hojas sombreadas en 3 tonos."""
    d = ImageDraw.Draw(im)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        d.line((x0, y0, x1, y1), fill='#234218', width=4)
        d.line((x0, y0, x1, y1), fill='#4a7a2e', width=2)
    for idx, (lx, ly) in enumerate(pts[1:]):
        sx = 1 if idx % 2 == 0 else -1
        d.ellipse((lx - 7 + sx * 4, ly - 5, lx + 7 + sx * 4, ly + 5), fill=leaf_lo, outline='#132b0e')
        d.ellipse((lx - 5 + sx * 4, ly - 4, lx + 5 + sx * 4, ly + 3), fill=leaf_mid)
        d.ellipse((lx - 3 + sx * 4, ly - 3, lx + 1 + sx * 4, ly), fill=leaf_hi)


def draw_star_pixel(d, cx, cy, r=6, col='#ffe68c', core='#ffffff'):
    d.line((cx - r, cy, cx + r, cy), fill=col, width=2)
    d.line((cx, cy - r, cx, cy + r), fill=col, width=2)
    d.line((cx - r // 2, cy - r // 2, cx + r // 2, cy + r // 2), fill=col, width=1)
    d.line((cx - r // 2, cy + r // 2, cx + r // 2, cy - r // 2), fill=col, width=1)
    d.rectangle((cx - 2, cy - 2, cx + 2, cy + 2), fill=core)


def draw_banner_ribbon(im, caption, cx, cy, w, h, bg='#e3c68c', edge='#9c7238', border='#261308',
                       text_col='#331a08', outline='#fff2cc', gold='#e8b84c', tail_col='#6e4422'):
    """Cartel de titulo estilo pergamino/cinta ornamentada con colas enrolladas y sombra."""
    x0, y0, x1, y1 = cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2
    add_shadow(im, (x0 - 12, y0, x1 + 12, y1), radius=8, alpha=125)
    d = ImageDraw.Draw(im)
    # Colas enrolladas a los lados
    d.polygon([(x0 - 22, y0 + 8), (x0 + 6, y0 + 8), (x0 + 6, y1 - 2), (x0 - 22, y1 - 2), (x0 - 11, (y0 + y1) // 2 + 2)],
              fill=tail_col, outline='#160a04')
    d.polygon([(x1 + 22, y0 + 8), (x1 - 6, y0 + 8), (x1 - 6, y1 - 2), (x1 + 22, y1 - 2), (x1 + 11, (y0 + y1) // 2 + 2)],
              fill=tail_col, outline='#160a04')
    # Pliegue de sombra de las colas
    d.polygon([(x0, y1 - 2), (x0 + 8, y1 - 2), (x0 + 8, y1 + 5)], fill='#1a0d05')
    d.polygon([(x1, y1 - 2), (x1 - 8, y1 - 2), (x1 - 8, y1 + 5)], fill='#1a0d05')
    draw_parchment(im, (x0, y0, x1, y1), base=bg, edge=edge, dark=border, shadow=False, seed=caption)
    d.rectangle((x0, y0, x1, y1), outline=gold, width=2)
    d.line((x0 + 2, y0 + 2, x1 - 2, y0 + 2), fill='#fff5c4', width=2)
    d.rectangle((x0 - 2, y0 - 2, x1 + 2, y1 + 2), outline='#180c04', width=2)
    # Remaches dorados laterales
    for rx in (x0 + 8, x1 - 12):
        d.ellipse((rx, cy - 3, rx + 5, cy + 2), fill='#ffe68c', outline='#3d2308')
    # Moldura oscura superior/inferior del cartel + texto nitido
    cap = Image.new('RGBA', (W, 40), (0, 0, 0, 0))
    outlined(cap, caption, (W // 2, 12), color=text_col, outline=outline)
    cap2 = cap.resize((W * K, 80), Image.Resampling.NEAREST)
    im.alpha_composite(cap2, (0, cy - 32))


def draw_purple_banner(im, cx, top_y, w=32, h=58, fill='#5d24a0', hi='#8742d6', lo='#2d0e54'):
    add_shadow(im, (cx - w // 2, top_y, cx + w // 2, top_y + h), radius=5, alpha=100)
    d = ImageDraw.Draw(im)
    x0, x1 = cx - w // 2, cx + w // 2
    # Barra superior de metal
    d.rectangle((x0 - 4, top_y - 4, x1 + 4, top_y + 2), fill='#4a4452', outline='#14101c', width=2)
    d.polygon([(x0, top_y + 2), (x1, top_y + 2), (x1, top_y + h), (cx, top_y + h - 12), (x0, top_y + h)],
              fill=fill, outline='#18082e')
    # Pliegue vertical con degradado de tela
    d.polygon([(x0 + 2, top_y + 3), (cx, top_y + 3), (cx, top_y + h - 14), (x0 + 2, top_y + h - 2)], fill=hi)
    d.polygon([(cx, top_y + 3), (x1 - 2, top_y + 3), (x1 - 2, top_y + h - 2), (cx, top_y + h - 14)], fill=lo)
    # Ribete dorado + estrella central
    d.line((x0 + 4, top_y + 4, x0 + 4, top_y + h - 6), fill='#e8b84c', width=2)
    d.line((x1 - 4, top_y + 4, x1 - 4, top_y + h - 6), fill='#e8b84c', width=2)
    draw_star_pixel(d, cx, top_y + h // 2 - 4, r=5, col='#ffe48a', core='#ffffff')


def draw_lantern(im, cx, cy, glow_col='#ffaa28', core='#fff8b8', chain_top=None):
    add_glow(im, cx, cy, glow_col, max_r=46, max_a=85)
    d = ImageDraw.Draw(im)
    if chain_top is not None:
        for y in range(chain_top, cy - 14, 6):
            d.rectangle((cx - 2, y, cx + 2, y + 4), outline='#14111a', fill='#5e5868')
    d.rectangle((cx - 10, cy - 14, cx + 10, cy - 9), fill='#36303d', outline='#100d14', width=2)
    d.rectangle((cx - 6, cy - 18, cx + 6, cy - 14), fill='#4a4254', outline='#100d14', width=1)
    d.rectangle((cx - 8, cy - 9, cx + 8, cy + 9), fill=glow_col, outline='#241e2a', width=2)
    d.rectangle((cx - 4, cy - 5, cx + 4, cy + 5), fill=core)
    d.line((cx, cy - 9, cx, cy + 9), fill='#2c2432', width=1)
    d.rectangle((cx - 11, cy + 9, cx + 11, cy + 14), fill='#36303d', outline='#100d14', width=2)


def draw_candle(im, cx, base_y, h=20):
    add_glow(im, cx, base_y - h - 8, '#ff9c24', max_r=38, max_a=80)
    d = ImageDraw.Draw(im)
    # Platillo de metal + vela con cera derritiendose
    d.rectangle((cx - 9, base_y - 2, cx + 9, base_y + 3), fill='#786246', outline='#21160c', width=2)
    d.rectangle((cx - 5, base_y - h, cx + 5, base_y - 2), fill='#efe2c4', outline='#5e4a30', width=2)
    d.rectangle((cx - 3, base_y - h + 2, cx - 1, base_y - h + 8), fill='#fff8e6')
    d.polygon([(cx, base_y - h - 12), (cx - 4, base_y - h - 3), (cx, base_y - h), (cx + 4, base_y - h - 3)], fill='#ff9a1c')
    d.polygon([(cx, base_y - h - 9), (cx - 2, base_y - h - 3), (cx, base_y - h - 1), (cx + 2, base_y - h - 3)], fill='#fff8b8')


# Micro-fuente 3x5 ultra nitida para etiquetas en 1 sola linea (BANCO / MIEMBROS / MISIONES / sets E13)
MICRO_FONT = {
    'A': ('010', '101', '111', '101', '101'),
    'B': ('110', '101', '110', '101', '110'),
    'C': ('011', '100', '100', '100', '011'),
    'D': ('110', '101', '101', '101', '110'),
    'E': ('111', '100', '110', '100', '111'),
    'F': ('111', '100', '110', '100', '100'),
    'G': ('011', '100', '101', '101', '011'),
    'H': ('101', '101', '111', '101', '101'),
    'I': ('111', '010', '010', '010', '111'),
    'L': ('100', '100', '100', '100', '111'),
    'M': ('101', '111', '101', '101', '101'),
    'N': ('110', '101', '101', '101', '101'),
    'O': ('010', '101', '101', '101', '010'),
    'P': ('110', '101', '110', '100', '100'),
    'Q': ('010', '101', '101', '111', '011'),
    'R': ('110', '101', '110', '101', '101'),
    'S': ('011', '100', '010', '001', '110'),
    'T': ('111', '010', '010', '010', '010'),
    'U': ('101', '101', '101', '101', '111'),
    'V': ('101', '101', '101', '101', '010'),
    '0': ('111', '101', '101', '101', '111'),
    '1': ('010', '110', '010', '010', '111'),
    '-': ('000', '000', '111', '000', '000'),
    ' ': ('00', '00', '00', '00', '00'),
}


def draw_micro_text(im, text, cx, y, color='#2c1506', shadow='#fff4d6'):
    """Dibuja texto nitido de 3x5 px en UNA sola linea centrada en cx (entra perfecto en 36 px HD)."""
    px = im.load()
    c_fg = hx(color)
    c_sh = hx(shadow) if shadow else None
    glyphs = [MICRO_FONT.get(ch, MICRO_FONT[' ']) for ch in text.upper()]
    tot_w = sum(len(g[0]) + 1 for g in glyphs) - 1
    x = cx - tot_w // 2
    for g in glyphs:
        gw = len(g[0])
        for ry, row in enumerate(g):
            for rx, bit in enumerate(row):
                if bit == '1':
                    if c_sh and 0 <= x + rx < im.width and 0 <= y + ry + 1 < im.height:
                        px[x + rx, y + ry + 1] = c_sh
                    if 0 <= x + rx < im.width and 0 <= y + ry < im.height:
                        px[x + rx, y + ry] = c_fg
        x += gw + 1


def draw_inventory_section(im, used_slots, slot_bg='#1a1722', slot_edge='#c89e48',
                           slot_hi='#ffe696', inv_bar='#d6c5a0', inv_edge='#7c5b28'):
    """Pinta cada slot activo del cofre con marco biselado 3D y hueco 16x16 gui TRANSPARENTE + Inventario."""
    d = ImageDraw.Draw(im)
    for s in used_slots:
        col, row = s % 9, s // 9
        gx, gy = 31 + col * 18, 57 + row * 18
        x0, y0 = gx * K, gy * K
        # Bisel exterior oscuro -> marco metalico -> interior transparente exacto (32x32 HD)
        d.rectangle((x0 - 1, y0 - 1, x0 + 36, y0 + 36), outline='#0c0910', width=1)
        d.rectangle((x0, y0, x0 + 35, y0 + 35), fill=slot_bg, outline=slot_edge, width=2)
        d.line((x0, y0, x0 + 35, y0), fill=slot_hi, width=1)
        d.line((x0, y0, x0, y0 + 35), fill=slot_hi, width=1)
        d.rectangle((x0 + 2, y0 + 2, x0 + 33, y0 + 33), fill=(0, 0, 0, 0))

    # Placa 'Inventario' con remates laterales (como adventure_ui)
    d.rounded_rectangle((30 * K, 168 * K, 193 * K - 1, 178 * K - 1), 4, fill=inv_bar, outline=inv_edge, width=2)
    d.line((32 * K, 169 * K, 191 * K, 169 * K), fill='#ffffff90', width=2)
    for rx in (31 * K, 192 * K):
        sgn = 1 if rx < 200 else -1
        d.polygon([(rx, 173 * K), (rx + 6 * sgn, 170 * K), (rx + 12 * sgn, 173 * K), (rx + 6 * sgn, 176 * K)], fill=slot_edge)

    # Grilla 3x9 Inventario + 1x9 Hotbar (huecos 16x16 gui transparentes)
    for r in (*range(3), 4):
        gy = 179 + r * 18 if r < 3 else 237
        for c in range(9):
            gx = 31 + c * 18
            x0, y0 = gx * K, gy * K
            d.rectangle((x0 - 1, y0 - 1, x0 + 36, y0 + 36), outline='#0c0910', width=1)
            d.rectangle((x0, y0, x0 + 35, y0 + 35), fill=slot_bg, outline=slot_edge, width=2)
            d.rectangle((x0 + 2, y0 + 2, x0 + 33, y0 + 33), fill=(0, 0, 0, 0))


# ==============================================================================
# 1. GREMIO DE CAZADORES (E4) — Tablon de madera tallada, pergaminos, escudos y faroles
# ==============================================================================
def build_gremio_cazadores():
    im = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Marco exterior de piedra rustica y vigas de roble gruesas
    draw_stone_bricks(im, (6, 12, W * K - 6, H * K - 6), '#2a2224', '#130e10', '#45383c', bw=32, bh=18, seed='gc_st')
    draw_wood_planks(im, (14, 18, W * K - 14, H * K - 12), '#54331d', '#281509', '#7d4f2e', plank_h=28, seed='gc_out')
    draw_wood_planks(im, (42, 98, W * K - 42, H * K - 28), '#3a2213', '#1e1007', '#54321c', plank_h=36, vertical=True, seed='gc_in')
    draw_sculpted_border(im, (12, 16, W * K - 12, H * K - 10), (42, 98, W * K - 42, H * K - 28),
                         base='#4a2c18', hi='#8c5a34', lo='#1a0d05', trim='#c8983e', trim_hi='#ffe68c')

    # 4 Pergaminos de caza con bordes rasgados, sombra, sello rojo y divisores
    for col in (1, 3, 5, 7):
        px0 = (31 + col * 18 - 6) * K
        py0 = (57 + 1 * 18 - 8) * K
        px1 = (31 + col * 18 + 24) * K
        py1 = (57 + 4 * 18 + 2) * K
        draw_parchment(im, (px0, py0, px1, py1), '#efd9aa', '#b88d4e', '#4d3113', ragged=True, shadow=True, seed=f'gc_p{col}')
        cx = (px0 + px1) // 2
        # Chincheta de lacre rojo con brillo
        d.ellipse((cx - 6, py0 + 3, cx + 6, py0 + 15), fill='#c42424', outline='#450909', width=2)
        d.ellipse((cx - 3, py0 + 5, cx, py0 + 8), fill='#ffa6a6')
        # Lineas finas de contrato entre slots
        for row_sep in (2, 3):
            ly = (57 + row_sep * 18) * K - 1
            d.line((px0 + 8, ly, px1 - 8, ly), fill='#9c7640', width=1)

    # 4 Escudos esculpidos de madera y oro en fila 4 (trofeos)
    for col in (1, 3, 5, 7):
        sx = (31 + col * 18 + 9) * K
        sy = (57 + 4 * 18 + 9) * K
        add_shadow(im, (sx - 23, sy - 21, sx + 23, sy + 24), radius=4, alpha=85)
        pts = [(sx - 23, sy - 21), (sx + 23, sy - 21), (sx + 23, sy + 8), (sx, sy + 25), (sx - 23, sy + 8)]
        d.polygon(pts, fill='#4a2a14', outline='#1a0c04')
        pts_in = [(sx - 20, sy - 18), (sx + 20, sy - 18), (sx + 20, sy + 6), (sx, sy + 21), (sx - 20, sy + 6)]
        d.polygon(pts_in, fill='#693d1e', outline='#e0b44c')

    # Cuernos de trofeo decorando los extremos del cartel + estandartes morados del Gremio
    for sx_dir in (-1, 1):
        hx0 = W * K // 2 + sx_dir * 136
        d.polygon([(hx0, 50), (hx0 + sx_dir * 26, 36), (hx0 + sx_dir * 38, 16), (hx0 + sx_dir * 22, 26), (hx0, 38)],
                  fill='#e8dec4', outline='#3d2e1e')
    draw_purple_banner(im, 64, 20, w=32, h=62)
    draw_purple_banner(im, W * K - 64, 20, w=32, h=62)
    draw_banner_ribbon(im, 'GREMIO DE CAZADORES', W * K // 2, 52, 256, 54,
                       bg='#633719', edge='#3b1e0c', border='#1a0b04',
                       text_col='#fff5d6', outline='#1a0b04', gold='#f0c250', tail_col='#42220e')

    # Faroles de hierro forjado colgando en los pilares con luz calida real
    draw_lantern(im, 28, 138, '#ffaa28', '#fff8b8', chain_top=94)
    draw_lantern(im, W * K - 28, 138, '#ffaa28', '#fff8b8', chain_top=94)

    # Enredaderas en esquinas superiores + carcaj con flechas abajo a la derecha
    draw_vine(im, [(16, 22), (24, 48), (18, 74), (26, 98)])
    draw_vine(im, [(W * K - 16, 22), (W * K - 24, 48), (W * K - 18, 74), (W * K - 26, 98)])
    for dy in (-10, -2, 6):
        d.line((W * K - 38, 326 + dy, W * K - 14, 286 + dy), fill='#d9b270', width=3)
        d.polygon([(W * K - 16, 284 + dy), (W * K - 8, 280 + dy), (W * K - 11, 293 + dy)], fill='#f2f6ff', outline='#3a3d4a')
    d.polygon([(W * K - 40, 316), (W * K - 22, 310), (W * K - 26, 344), (W * K - 42, 340)], fill='#6e3e20', outline='#211108')

    draw_inventory_section(im, all_used_slots('gremio_cazadores'), slot_bg='#29160c', slot_edge='#c89a42',
                           slot_hi='#ffe694', inv_bar='#dfc89a', inv_edge='#6e4a1c')
    return im


# ==============================================================================
# 2. PESCA (E5) — Olas esculpidas, piedra marina, estantes navales, canas, corales y red
# ==============================================================================
def build_pesca():
    im = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Marco de piedra de prismarina oceanica oscura + fondo acuatico profundo
    draw_stone_bricks(im, (10, 18, W * K - 10, H * K - 10), '#1a3242', '#0b1824', '#2e5770', bw=34, bh=18, seed='ps_out')
    draw_wood_planks(im, (42, 98, W * K - 42, H * K - 28), '#102436', '#08131f', '#1a3a54', plank_h=36, seed='ps_in')
    # Rayos suaves de luz submarina en el fondo de la vitrina
    rays = Image.new('RGBA', im.size, (0, 0, 0, 0))
    rd = ImageDraw.Draw(rays)
    for rx in (110, 210, 320):
        rd.polygon([(rx - 18, 98), (rx + 18, 98), (rx + 56, 340), (rx - 4, 340)], fill=(96, 224, 248, 18))
    im.alpha_composite(rays)

    draw_sculpted_border(im, (10, 18, W * K - 10, H * K - 10), (42, 98, W * K - 42, H * K - 28),
                         base='#1e4459', hi='#5ec2d4', lo='#091520', trim='#4fb0c2', trim_hi='#b8f8ff')

    # Olas turquesas esculpidas en 2 capas con espuma brillante crestada arriba
    for layer, (y_off, fill_c, out_c, foam_c) in enumerate(((42, '#146278', '#093442', '#70e8f5'),
                                                            (56, '#1f8da6', '#105468', '#e2fdff'))):
        for i in range(16):
            wx = 20 + i * 26 + layer * 8
            wy = y_off + int(math.sin(i * 0.85 + layer) * 8)
            d.ellipse((wx - 22, wy - 16, wx + 22, wy + 22), fill=fill_c, outline=out_c, width=2)
            d.arc((wx - 18, wy - 12, wx + 16, wy + 12), 195, 335, fill=foam_c, width=3)

    # 3 Estantes de madera naval con sombra proyectada y nichos iluminados
    for row in (1, 2, 3):
        sy = (57 + row * 18) * K
        add_shadow(im, (52, sy + 36, W * K - 52, sy + 44), radius=4, alpha=110)
        d.rectangle((54, sy - 4, W * K - 54, sy + 38), fill='#0b1a29', outline='#3c8da3', width=2)
        draw_wood_planks(im, (48, sy + 35, W * K - 48, sy + 44), '#6e4729', '#2e1b0d', '#9c6940', plank_h=9, seed=f'ps_sh{row}')
        d.rectangle((48, sy + 35, W * K - 48, sy + 44), outline='#211208', width=2)

    # Canas de pescar detalladas en los pilares con carrete, sedal y boya flotante
    for sx, flip in ((24, 1), (W * K - 24, -1)):
        d.line((sx, 338, sx + 12 * flip, 114), fill='#3a200e', width=7)
        d.line((sx, 338, sx + 12 * flip, 114), fill='#9c6538', width=4)
        d.ellipse((sx - 3, 298, sx + 9, 310), fill='#c4c8d4', outline='#262c38', width=2)  # carrete
        d.line((sx + 12 * flip, 114, sx + 16 * flip, 212), fill='#d6f6ff', width=2)
        by = 214
        bx = sx + 16 * flip
        d.ellipse((bx - 6, by - 6, bx + 6, by + 6), fill='#e83b2e', outline='#400e0a', width=2)
        d.pieslice((bx - 5, by - 5, bx + 5, by + 5), 0, 180, fill='#ffffff')

    # Corales ramificados vibrantes abajo a la izquierda + red de pesca y barril abajo a la derecha
    for cx, cy, col, hi in ((22, 334, '#e64d82', '#ff9ec2'), (34, 342, '#f07838', '#ffc288'), (16, 318, '#a64ce6', '#e0a8ff')):
        d.polygon([(cx, cy), (cx - 8, cy - 28), (cx - 1, cy - 24), (cx + 4, cy - 34), (cx + 10, cy - 18), (cx + 6, cy)],
                  fill=col, outline='#380d22')
        d.line((cx - 4, cy - 22, cx - 2, cy - 8), fill=hi, width=2)
    # Red de pesca cruzada + flotadores de madera
    for k in range(0, 34, 7):
        d.line((W * K - 44 + k, 294, W * K - 14, 328 - k), fill='#c4b28a', width=2)
        d.line((W * K - 44, 294 + k, W * K - 14 - k, 328), fill='#c4b28a', width=2)
    add_glow(im, 28, 80, '#48e8ff', max_r=30, max_a=65)
    add_glow(im, W * K - 28, 80, '#48e8ff', max_r=30, max_a=65)

    # Cartel marino oscuro con borde aguamarina y texto crema ultra nitido
    draw_banner_ribbon(im, 'PESCA ASTRAL', W * K // 2, 50, 218, 52,
                       bg='#154e63', edge='#0b2f3d', border='#071b24',
                       text_col='#f0fdff', outline='#071e29', gold='#64dcf0', tail_col='#0e3647')
    # Pequeno pez tallado en el borde superior del cartel
    fx, fy = W * K // 2, 24
    d.ellipse((fx - 12, fy - 5, fx + 10, fy + 5), fill='#2c8fa3', outline='#0d303a', width=2)
    d.polygon([(fx + 8, fy), (fx + 18, fy - 6), (fx + 18, fy + 6)], fill='#2c8fa3', outline='#0d303a')

    draw_inventory_section(im, all_used_slots('pesca'), slot_bg='#0b1926', slot_edge='#4fb4c7',
                           slot_hi='#b8f8ff', inv_bar='#cde0e6', inv_edge='#2a5a68')
    return im


# ==============================================================================
# 3. CLANES (E9) — Fortaleza purpura con almenas, cristales, corona y etiquetas en 1 linea!
# ==============================================================================
def _draw_clan_mini_icon(im, kind, cx, cy):
    """Icono pixel-art miniatura de 14x12 HD encima de la etiqueta de 1 linea."""
    d = ImageDraw.Draw(im)
    if kind == 'banco':
        # Cofre/monedas doradas
        d.rounded_rectangle((cx - 8, cy - 5, cx + 8, cy + 5), 2, fill='#8a5624', outline='#261306', width=2)
        d.line((cx - 7, cy - 1, cx + 7, cy - 1), fill='#f2c444', width=2)
        d.rectangle((cx - 2, cy - 2, cx + 2, cy + 2), fill='#fff0a6', outline='#5e380a')
    elif kind == 'miembros':
        # 3 escudos/siluetas de companeros
        for ox, col in ((-6, '#5ea8e6'), (6, '#e67c5e'), (0, '#f2c244')):
            d.ellipse((cx + ox - 3, cy - 6, cx + ox + 3, cy), fill=col, outline='#1e1424')
            d.pieslice((cx + ox - 4, cy, cx + ox + 4, cy + 8), 180, 360, fill=col, outline='#1e1424')
    else:
        # Espadas cruzadas / pergamino de misiones
        d.line((cx - 6, cy + 5, cx + 6, cy - 6), fill='#dce6f2', width=2)
        d.line((cx + 6, cy + 5, cx - 6, cy - 6), fill='#dce6f2', width=2)
        d.line((cx - 7, cy + 2, cx - 3, cy + 6), fill='#e8b846', width=2)
        d.line((cx + 7, cy + 2, cx + 3, cy + 6), fill='#e8b846', width=2)


def build_clanes():
    im = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Fortaleza de piedra morada oscura con almenas arriba
    draw_stone_bricks(im, (10, 22, W * K - 10, H * K - 10), '#282038', '#120d1c', '#453863', bw=32, bh=18, seed='cl_out')
    for x in range(28, W * K - 44, 34):
        d.rectangle((x, 8, x + 22, 26), fill='#362c4d', outline='#100b1a', width=2)
        d.line((x + 2, 10, x + 20, 10), fill='#675690', width=2)
    # Fondo de madera noble violeta-caoba en el interior
    draw_wood_planks(im, (42, 98, W * K - 42, H * K - 28), '#2d1c2e', '#170d18', '#4a2e4c', plank_h=36, seed='cl_in')
    draw_sculpted_border(im, (10, 22, W * K - 10, H * K - 10), (42, 98, W * K - 42, H * K - 28),
                         base='#34284a', hi='#735ca3', lo='#120c1c', trim='#c89844', trim_hi='#ffe894')

    # Silueta nocturna de torres de castillo detras del estandarte principal
    d.rectangle((92, 34, W * K - 92, 92), fill='#1a102e')
    for tx, tw, th in ((104, 18, 42), (128, 14, 32), (W * K - 122, 18, 42), (W * K - 142, 14, 32)):
        d.rectangle((tx, 90 - th, tx + tw, 92), fill='#2c1d4a', outline='#4e367d')
        d.polygon([(tx - 2, 90 - th), (tx + tw // 2, 90 - th - 12), (tx + tw + 2, 90 - th)], fill='#452b73')

    # 3 Estantes horizontales con placa ilustrada + ICONO + ETIQUETA EN 1 SOLA LINEA (sin partir!)
    filas_info = (
        (1, 'banco', 'BANCO'),
        (2, 'miembros', 'MIEMBROS'),
        (3, 'misiones', 'MISIONES'),
    )
    for row, ic_kind, lbl in filas_info:
        ry = (57 + row * 18) * K
        add_shadow(im, (52, ry - 2, W * K - 52, ry + 40), radius=4, alpha=105)
        d.rectangle((54, ry - 3, W * K - 54, ry + 39), fill='#1b1224', outline='#9c7538', width=2)
        d.line((56, ry - 2, W * K - 56, ry - 2), fill='#e6be64', width=1)
        # Placa en columna 1 (x=31+18=49 gui -> 98 px HD, ancho 36 px HD)
        px0 = (31 + 1 * 18) * K
        draw_parchment(im, (px0, ry + 1, px0 + 36, ry + 35), '#f2dfb0', '#b58d4d', '#4a2e12', shadow=False, seed=f'cl_{row}')
        _draw_clan_mini_icon(im, ic_kind, px0 + 18, ry + 12)
        draw_micro_text(im, lbl, px0 + 18, ry + 25, color='#1c0c04', shadow=None)

    # Gran estandarte real morado y dorado CLANES con corona encima
    add_shadow(im, (112, 26, W * K - 112, 92), radius=7, alpha=125)
    d.polygon([(112, 26), (W * K - 112, 26), (W * K - 126, 84), (W * K // 2, 96), (126, 84)],
              fill='#5d22a0', outline='#e8b84c', width=2)
    d.polygon([(118, 30), (W * K - 118, 30), (W * K - 130, 80), (W * K // 2, 91), (130, 80)],
              fill='#4b1885', outline='#9c60e0')
    d.line((116, 28, W * K - 116, 28), fill='#fff0a6', width=3)
    cx = W * K // 2
    d.polygon([(cx - 22, 28), (cx - 18, 10), (cx - 8, 21), (cx, 6), (cx + 8, 21), (cx + 18, 10), (cx + 22, 28)],
              fill='#f5c442', outline='#452506', width=2)
    for gx in (cx - 12, cx, cx + 12):
        d.ellipse((gx - 2, 20, gx + 2, 24), fill='#c448ff')
    cap = Image.new('RGBA', (W, 40), (0, 0, 0, 0))
    outlined(cap, 'CLANES', (W // 2, 12), color='#fff4d0', outline='#1f0938')
    im.alpha_composite(cap.resize((W * K, 80), Image.Resampling.NEAREST), (0, 24))

    draw_purple_banner(im, 64, 22, w=28, h=54)
    draw_purple_banner(im, W * K - 64, 22, w=28, h=54)
    # Cristales de amatista en esquinas inferiores + velas calidas
    draw_crystal_cluster(im, 20, H * K - 22, flip_x=1, flip_y=1, scale=0.85)
    draw_crystal_cluster(im, W * K - 20, H * K - 22, flip_x=-1, flip_y=1, scale=0.85)
    draw_candle(im, 26, 338, h=22)
    draw_candle(im, W * K - 26, 338, h=22)

    draw_inventory_section(im, all_used_slots('clanes'), slot_bg='#1a1224', slot_edge='#c29648',
                           slot_hi='#ffe696', inv_bar='#dccba4', inv_edge='#6e4e20')
    return im


# ==============================================================================
# 4. LIBRO DEL CRONISTA (E10) — Libro abierto iluminado + isla astral detallada + cristales
# ==============================================================================
def build_libro_cronista():
    im = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    draw_stone_bricks(im, (10, 18, W * K - 10, H * K - 10), '#201b2e', '#0e0b17', '#3a3252', bw=32, bh=18, seed='lc_out')
    draw_sculpted_border(im, (10, 18, W * K - 10, H * K - 10), (34, 92, W * K - 34, H * K - 26),
                         base='#2a223b', hi='#64548a', lo='#0d0914', trim='#d4a242', trim_hi='#fff0a6')

    # Cubierta de cuero del tomo abierto con punteras doradas y hojas apiladas
    add_shadow(im, (34, 92, W * K - 34, 338), radius=8, alpha=130)
    d.rounded_rectangle((34, 92, W * K - 34, 336), 8, fill='#542b16', outline='#210f06', width=3)
    d.rectangle((42, 98, W * K - 42, 328), fill='#9e7844', outline='#3d230e', width=2)
    for y_pg in (322, 325):
        d.line((44, y_pg, W * K - 44, y_pg), fill='#d9be8c', width=1)
    mid = W * K // 2
    draw_parchment(im, (48, 102, mid - 2, 320), '#f2e0b8', '#cca86b', '#69491d', shadow=False, seed='lc_left')
    draw_parchment(im, (mid + 2, 102, W * K - 48, 320), '#f2e0b8', '#cca86b', '#69491d', shadow=False, seed='lc_right')
    # Sombra profunda del lomo + cinta marcadora morada con borla dorada
    for dx, a in ((-6, 30), (-4, 55), (-2, 95), (0, 145), (2, 95), (4, 55), (6, 30)):
        d.line((mid + dx, 102, mid + dx, 320), fill=(40, 22, 10, a), width=2)
    d.polygon([(mid - 16, 320), (mid - 2, 320), (mid - 2, 356), (mid - 9, 344), (mid - 16, 356)],
              fill='#742ac2', outline='#240942', width=2)
    d.line((mid - 9, 322, mid - 9, 342), fill='#ffe48a', width=2)

    # --- ILUSTRACION PIXEL-ART RICA EN PAGINA IZQUIERDA (isla astral, ruinas, cascada, luna, nubes)
    ix0, iy0, ix1, iy1 = 58, 114, mid - 12, 308
    for y in range(iy0, iy1):
        t = (y - iy0) / max(1, iy1 - iy0)
        if t < 0.55:
            col = mix((20, 16, 58, 255), (76, 46, 134, 255), t / 0.55)
        else:
            col = mix((76, 46, 134, 255), (156, 108, 198, 255), (t - 0.55) / 0.45)
        d.line((ix0, y, ix1, y), fill=col)
    # Estrellas y nebula suave
    add_glow(im, ix1 - 32, iy0 + 34, '#e6ccff', max_r=36, max_a=72)
    add_glow(im, ix0 + 72, iy0 + 92, '#b86bff', max_r=28, max_a=78)
    rng = random.Random('lc_sky2')
    for _ in range(48):
        sx, sy = rng.randint(ix0 + 4, ix1 - 4), rng.randint(iy0 + 4, iy0 + 120)
        d.point((sx, sy), fill=rng.choice(('#fff6cc', '#b8ecff', '#f0ccff')))
    draw_star_pixel(d, ix0 + 24, iy0 + 26, r=6, col='#ffe68c', core='#ffffff')
    draw_star_pixel(d, ix0 + 54, iy0 + 18, r=4, col='#a8ecff', core='#ffffff')
    draw_star_pixel(d, ix1 - 18, iy0 + 64, r=4, col='#ffd6ff', core='#ffffff')
    # Media luna creciente luminosa
    d.ellipse((ix1 - 54, iy0 + 10, ix1 - 10, iy0 + 54), fill='#fff0ff')
    d.ellipse((ix1 - 62, iy0 + 8, ix1 - 20, iy0 + 48), fill=(42, 28, 92, 255))
    # Islotes secundarios flotantes con cristales
    d.polygon([(ix0 + 10, iy0 + 76), (ix0 + 30, iy0 + 76), (ix0 + 22, iy0 + 94)], fill='#463e5c', outline='#1f1930')
    d.rectangle((ix0 + 10, iy0 + 72, ix0 + 30, iy0 + 78), fill='#3e946e')
    d.polygon([(ix1 - 30, iy0 + 92), (ix1 - 10, iy0 + 92), (ix1 - 18, iy0 + 110)], fill='#463e5c', outline='#1f1930')
    d.rectangle((ix1 - 30, iy0 + 88, ix1 - 10, iy0 + 94), fill='#3e946e')
    # Isla principal flotante con roca facetada, pasto esmeralda y arco de ruinas
    d.polygon([(ix0 + 18, iy0 + 114), (ix1 - 14, iy0 + 114), (ix1 - 32, iy0 + 158), (ix0 + 68, iy0 + 178), (ix0 + 34, iy0 + 148)],
              fill='#4a425e', outline='#211a30', width=2)
    d.polygon([(ix0 + 68, iy0 + 116), (ix1 - 14, iy0 + 116), (ix1 - 32, iy0 + 158), (ix0 + 68, iy0 + 176)], fill='#342d46')
    d.rectangle((ix0 + 18, iy0 + 108, ix1 - 14, iy0 + 118), fill='#44a374', outline='#1d4d3a', width=2)
    # Columnas y arco de templo astral en la isla
    for px in (ix0 + 32, ix0 + 64, ix0 + 96):
        d.rectangle((px, iy0 + 72, px + 11, iy0 + 110), fill='#a6acc2', outline='#3f4357', width=2)
        d.line((px + 2, iy0 + 74, px + 2, iy0 + 108), fill='#e2e6f5', width=2)
    d.rectangle((ix0 + 30, iy0 + 66, ix0 + 110, iy0 + 75), fill='#c4cae0', outline='#3f4357', width=2)
    draw_star_pixel(d, ix0 + 70, iy0 + 92, r=7, col='#d280ff', core='#ffffff')
    # Cascada brillante cayendo a las nubes
    d.rectangle((ix0 + 74, iy0 + 116, ix0 + 90, iy1 - 4), fill='#48dcff')
    d.rectangle((ix0 + 78, iy0 + 116, ix0 + 86, iy1 - 4), fill='#d6fbff')
    # Nubes lavanda-crema con volumen abajo
    for cx, cy, rw, rh, col in (
        (ix0 + 26, iy1 - 12, 28, 14, '#c4b0e0'), (ix0 + 72, iy1 - 8, 36, 16, '#d8c8f0'),
        (ix1 - 24, iy1 - 14, 30, 14, '#c4b0e0'), (ix0 + 50, iy1 - 4, 30, 12, '#efe6ff'),
    ):
        d.ellipse((cx - rw, cy - rh, cx + rw, cy + rh), fill=col)
    # Marco dorado fino alrededor de la pintura
    d.rectangle((ix0 - 2, iy0 - 2, ix1 + 2, iy1 + 2), outline='#4a3014', width=3)
    d.rectangle((ix0, iy0, ix1, iy1), outline='#e0b44c', width=2)

    # Titulo con libro miniatura + laureles dorados + cristales en esquinas
    draw_crystal_cluster(im, 20, 32, flip_x=1, flip_y=-1, scale=0.8)
    draw_crystal_cluster(im, W * K - 20, 32, flip_x=-1, flip_y=-1, scale=0.8)
    draw_crystal_cluster(im, 20, H * K - 22, flip_x=1, flip_y=1, scale=0.85)
    draw_crystal_cluster(im, W * K - 20, H * K - 22, flip_x=-1, flip_y=1, scale=0.85)
    draw_banner_ribbon(im, 'LIBRO DEL CRONISTA', W * K // 2, 50, 250, 50,
                       bg='#5c3119', edge='#381c0c', border='#1a0b04',
                       text_col='#fff5d6', outline='#1c0b04', gold='#f0c454', tail_col='#3d1e0e')
    for sx in (-1, 1):
        for k in range(5):
            lx = W * K // 2 + sx * (132 + k * 5)
            ly = 62 - k * 8
            d.ellipse((lx - 7, ly - 4, lx + 7, ly + 4), fill='#e8b842', outline='#5e3d10', width=1)
            d.point((lx - 2, ly - 1), fill='#fff6b8')

    draw_inventory_section(im, all_used_slots('libro_cronista'), slot_bg='#2e2016', slot_edge='#c89c44',
                           slot_hi='#ffe896', inv_bar='#e4d2aa', inv_edge='#6e4e20')
    return im


# ==============================================================================
# 5. MAZMORRAS — MODIFICADORES Y REPORTE (E8) — Arco portal + braseros alma + laurel
# ==============================================================================
def build_mazmorras_mods():
    im = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    draw_stone_bricks(im, (10, 18, W * K - 10, H * K - 10), '#241f32', '#100c18', '#3e3654', bw=32, bh=18, seed='mz_out')
    draw_stone_bricks(im, (42, 98, W * K - 42, H * K - 28), '#171324', '#0b0912', '#262038', bw=28, bh=16, seed='mz_in')
    draw_sculpted_border(im, (10, 18, W * K - 10, H * K - 10), (42, 98, W * K - 42, H * K - 28),
                         base='#2f2842', hi='#645688', lo='#0d0a14', trim='#9e78c8', trim_hi='#e6ceff')

    # Gran arco de piedra runica con portal violeta luminoso detras del titulo
    cx = W * K // 2
    add_glow(im, cx, 70, '#9638ff', max_r=82, max_a=72)
    d.pieslice((cx - 96, 12, cx + 96, 154), 180, 360, fill='#3c3452', outline='#120e1c', width=3)
    d.pieslice((cx - 86, 20, cx + 86, 150), 180, 360, fill='#52486e', outline='#181226', width=2)
    d.pieslice((cx - 68, 34, cx + 68, 148), 180, 360, fill='#6d22d4', outline='#c982ff', width=2)
    d.pieslice((cx - 46, 48, cx + 46, 144), 180, 360, fill='#a852ff')
    d.pieslice((cx - 24, 60, cx + 24, 140), 180, 360, fill='#f0d0ff')

    # Braseros de fuego de alma cian flanqueando el portal
    for bx in (62, W * K - 62):
        add_glow(im, bx, 56, '#38f0ff', max_r=44, max_a=85)
        # Copa del brasero de piedra y hierro
        d.polygon([(bx - 18, 70), (bx + 18, 70), (bx + 12, 86), (bx - 12, 86)], fill='#463f58', outline='#14101e', width=2)
        d.rectangle((bx - 20, 66, bx + 20, 72), fill='#645b7d', outline='#14101e', width=2)
        # Llama azul-cian en 3 lenguas
        d.polygon([(bx - 12, 66), (bx - 6, 42), (bx, 52), (bx + 4, 36), (bx + 12, 66)], fill='#24d4f0')
        d.polygon([(bx - 7, 66), (bx - 2, 48), (bx + 3, 44), (bx + 7, 66)], fill='#c8fbff')

    # Panel IZQUIERDO: pergamino SEMANA rasgado con sombra y chinchetas
    draw_parchment(im, (50, 106, 168, 334), '#ebd3a0', '#b0884a', '#4a3014', ragged=True, shadow=True, seed='mz_sem')
    for nx in (62, 156):
        d.ellipse((nx - 3, 112, nx + 3, 118), fill='#524a5e', outline='#181420')
    sem_lbl = Image.new('RGBA', (80, 16), (0, 0, 0, 0))
    mc_text(sem_lbl, 'SEMANA', (40, 4), color='#361b08')
    im.alpha_composite(sem_lbl.resize((120, 24), Image.Resampling.NEAREST), (49, 114))

    # Panel DERECHO: REPORTE DE NOTA en pizarra oscura con filigrana dorada y laurel
    add_shadow(im, (174, 106, W * K - 48, 334), radius=6, alpha=110)
    d.rounded_rectangle((174, 106, W * K - 48, 334), 6, fill='#201930', outline='#120c1c', width=3)
    d.rectangle((178, 110, W * K - 52, 330), outline='#cfa044', width=2)
    d.line((180, 112, W * K - 54, 112), fill='#fff0a6', width=2)
    rep_lbl = Image.new('RGBA', (160, 20), (0, 0, 0, 0))
    outlined(rep_lbl, 'REPORTE DE NOTA', (80, 6), color='#ffeba0', outline='#1c122a')
    im.alpha_composite(rep_lbl.resize((200, 25), Image.Resampling.NEAREST), (186, 115))
    # Corona de laurel dorada + brillo astral alrededor del slot de nota (slot 15 -> col 6, row 1)
    nx = (31 + 6 * 18 + 9) * K
    ny = (57 + 1 * 18 + 9) * K
    add_glow(im, nx, ny, '#ffd24c', max_r=38, max_a=62)
    for sx in (-1, 1):
        for k in range(6):
            ang = math.radians(-62 + k * 25)
            lx = nx + sx * int(29 * math.cos(ang))
            ly = ny + int(25 * math.sin(ang))
            d.ellipse((lx - 6, ly - 4, lx + 6, ly + 4), fill='#e8b842', outline='#54340a', width=1)
            d.point((lx - 1, ly - 1), fill='#fff6b8')
    draw_star_pixel(d, nx - 46, ny - 6, r=5, col='#ffe68c')
    draw_star_pixel(d, nx + 46, ny - 6, r=5, col='#ffe68c')
    # Lineas separadoras doradas en el reporte
    for ly in (206, 282):
        d.line((188, ly, W * K - 62, ly), fill='#4a3b68', width=2)

    # Cartel de titulo MAZMORRAS nitido sobre el arco
    cap = Image.new('RGBA', (W, 40), (0, 0, 0, 0))
    outlined(cap, 'MAZMORRAS', (W // 2, 12), color='#fff4d8', outline='#1a0b2c')
    im.alpha_composite(cap.resize((W * K, 80), Image.Resampling.NEAREST), (0, 26))

    draw_crystal_cluster(im, 20, H * K - 22, flip_x=1, flip_y=1, scale=0.8)
    draw_crystal_cluster(im, W * K - 20, H * K - 22, flip_x=-1, flip_y=1, scale=0.8)
    draw_candle(im, 26, 336, h=20)
    draw_candle(im, W * K - 26, 336, h=20)

    draw_inventory_section(im, all_used_slots('mazmorras_mods'), slot_bg='#1a1426', slot_edge='#cfa044',
                           slot_hi='#ffe896', inv_bar='#d8c9ac', inv_edge='#5c4420')
    return im


# ==============================================================================
# 6. ARMADURAS ESPECIALES (E13, fuente astral:e13, 54 slots: 8 vitrinas 2x2)
# ==============================================================================
def build_armaduras_especiales():
    """Galeria real de 8 armaduras especiales (2x2 slots cada set en 10-17/19-26 y 37-44/46-53)."""
    im = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Salon de armeria astral: piedra forjada gris-violeta oscura + interior obsidiana/acero
    draw_stone_bricks(im, (10, 18, W * K - 10, H * K - 10), '#242236', '#100e1a', '#433f63', bw=32, bh=18, seed='e13_out')
    draw_stone_bricks(im, (42, 98, W * K - 42, H * K - 28), '#161422', '#0a0912', '#26233b', bw=28, bh=16, seed='e13_in')
    draw_sculpted_border(im, (10, 18, W * K - 10, H * K - 10), (42, 98, W * K - 42, H * K - 28),
                         base='#2f2c46', hi='#6c6696', lo='#0e0c18', trim='#d8a846', trim_hi='#fff0a6')

    # Columna izquierda de armeria (columna 0 libre: x=62..98, filas 0..5)
    col0_x0 = (31 + 0 * 18) * K
    col0_y0 = (57 + 0 * 18) * K
    col0_y1 = (57 + 6 * 18) * K
    add_shadow(im, (col0_x0 + 2, col0_y0 + 2, col0_x0 + 34, col0_y1 - 2), radius=4, alpha=95)
    d.rounded_rectangle((col0_x0 + 2, col0_y0 + 2, col0_x0 + 34, col0_y1 - 2), 4,
                        fill='#231e34', outline='#b88e3c', width=2)
    d.line((col0_x0 + 4, col0_y0 + 4, col0_x0 + 32, col0_y0 + 4), fill='#ffe896', width=2)
    # Estandarte vertical de armeria + escudo/yelmo decorativo en col 0
    cx0 = col0_x0 + 18
    d.polygon([(cx0 - 11, col0_y0 + 12), (cx0 + 11, col0_y0 + 12), (cx0 + 11, col0_y0 + 96),
               (cx0, col0_y0 + 84), (cx0 - 11, col0_y0 + 96)], fill='#4c2280', outline='#e0b44c', width=2)
    draw_star_pixel(d, cx0, col0_y0 + 48, r=5, col='#ffe68c', core='#ffffff')
    # Pequeno yunque/escudo estilizado abajo en la columna 0
    sy0 = col0_y0 + 132
    d.polygon([(cx0 - 11, sy0), (cx0 + 11, sy0), (cx0 + 11, sy0 + 22), (cx0, sy0 + 34), (cx0 - 11, sy0 + 22)],
              fill='#46526e', outline='#e0b44c', width=2)
    d.polygon([(cx0 - 7, sy0 + 4), (cx0 + 7, sy0 + 4), (cx0 + 7, sy0 + 19), (cx0, sy0 + 28), (cx0 - 7, sy0 + 19)],
              fill='#2b344d', outline='#94a8cc')
    draw_star_pixel(d, cx0, sy0 + 14, r=4, col='#7ceeff', core='#ffffff')
    draw_micro_text(im, 'SETS', cx0, col0_y0 + 186, color='#ffe89e', shadow='#120c1a')
    draw_micro_text(im, 'T1-10', cx0, col0_y0 + 198, color='#98d8f0', shadow='#120c1a')

    # 8 vitrinas tematicas 2x2 con placa de titulo en la fila superior (fila 0 para sets 0..3, fila 3 para sets 4..7)
    sets_layout = [
        # (col_start, header_row, slot_row0, label, accent_hi, accent_lo, bg_tint)
        (1, 0, 1, 'ESCARCHA', '#7ef2ff', '#1b6d8c', '#10212e'),
        (3, 0, 1, 'TORMENTA', '#a698ff', '#3a2d8c', '#18152e'),
        (5, 0, 1, 'PALADIN',  '#ffe478', '#8f5f12', '#261e12'),
        (7, 0, 1, 'NIGRO',    '#c47eff', '#581f8c', '#20142c'),
        (1, 3, 4, 'RELIQUIA', '#f5c462', '#7c4c14', '#241b12'),
        (3, 3, 4, 'GOLEM',    '#d4e2f2', '#52627a', '#1b2029'),
        (5, 3, 4, 'ESPECTRO', '#68f2dc', '#18756a', '#102424'),
        (7, 3, 4, 'DRAGON',   '#f07eff', '#7c189c', '#24122b'),
    ]
    for c0, hdr_r, s_r0, lbl, acc_hi, acc_lo, bg_tint in sets_layout:
        vx0 = (31 + c0 * 18) * K
        vx1 = (31 + (c0 + 2) * 18) * K - 1
        hy0 = (57 + hdr_r * 18) * K
        hy1 = hy0 + 34
        sy0 = (57 + s_r0 * 18) * K
        sy1 = (57 + (s_r0 + 2) * 18) * K - 1

        # Nicho de fondo del set (abarca la placa + los 4 slots 2x2)
        add_shadow(im, (vx0 - 1, hy0 + 4, vx1 + 1, sy1 + 1), radius=3, alpha=85)
        d.rounded_rectangle((vx0 - 1, hy0 + 4, vx1 + 1, sy1 + 1), 4, fill=bg_tint, outline=acc_lo, width=2)
        # Placa superior con nombre del set en 1 sola linea + gema elemental!
        d.rounded_rectangle((vx0 + 2, hy0 + 8, vx1 - 2, hy1 - 2), 3, fill='#1e192c', outline=acc_hi, width=1)
        d.line((vx0 + 4, hy0 + 9, vx1 - 4, hy0 + 9), fill='#ffffff80', width=1)
        # Gemas laterales en la placa
        for gx in (vx0 + 6, vx1 - 6):
            d.rectangle((gx - 2, hy0 + 17, gx + 2, hy0 + 21), fill=acc_hi, outline=acc_lo)
        draw_micro_text(im, lbl, (vx0 + vx1) // 2, hy0 + 17, color=acc_hi, shadow='#0c0914')
        # Sutil linea brillante separando placa y vitrina 2x2
        d.line((vx0 + 4, sy0 - 2, vx1 - 4, sy0 - 2), fill=acc_hi, width=1)

    # Estandartes laterales, cristales astrales y cartel superior "ARMADURAS ESPECIALES"
    draw_purple_banner(im, 58, 22, w=28, h=56)
    draw_purple_banner(im, W * K - 58, 22, w=28, h=56)
    draw_banner_ribbon(im, 'ARMADURAS ESPECIALES', W * K // 2, 50, 276, 52,
                       bg='#2e2447', edge='#1b142e', border='#0e0918',
                       text_col='#fff4d2', outline='#150c24', gold='#f0c450', tail_col='#221938')
    # Yelmo/corona miniatura coronando el cartel
    cx = W * K // 2
    d.polygon([(cx - 14, 24), (cx - 10, 12), (cx, 8), (cx + 10, 12), (cx + 14, 24)],
              fill='#d8a846', outline='#261504', width=2)
    d.rectangle((cx - 8, 17, cx + 8, 21), fill='#231b36')
    d.rectangle((cx - 5, 18, cx - 2, 20), fill='#68f4ff')
    d.rectangle((cx + 2, 18, cx + 5, 20), fill='#68f4ff')

    # Faroles de forja en pilares laterales + cristales en esquinas inferiores
    draw_lantern(im, 26, 152, '#ffae30', '#fff8c2', chain_top=98)
    draw_lantern(im, W * K - 26, 152, '#ffae30', '#fff8c2', chain_top=98)
    draw_crystal_cluster(im, 20, H * K - 22, flip_x=1, flip_y=1, scale=0.8)
    draw_crystal_cluster(im, W * K - 20, H * K - 22, flip_x=-1, flip_y=1, scale=0.8)
    draw_candle(im, 26, 336, h=20)
    draw_candle(im, W * K - 26, 336, h=20)

    draw_inventory_section(im, all_used_slots('armaduras_especiales'), slot_bg='#151220', slot_edge='#cfa044',
                           slot_hi='#ffe896', inv_bar='#d8c9ac', inv_edge='#5c4420')
    return im


BUILDERS = {
    'gremio_cazadores': build_gremio_cazadores,
    'pesca': build_pesca,
    'clanes': build_clanes,
    'libro_cronista': build_libro_cronista,
    'mazmorras_mods': build_mazmorras_mods,
    'armaduras_especiales': build_armaduras_especiales,
}


def panel_hd(kind):
    path = OUT_DIR / f'{kind}.png'
    if path.exists():
        return Image.open(path).convert('RGBA')
    return BUILDERS[kind]()


def _tiles_hd(kind, base_override=None):
    """Divide el fondo HD 2x (448x560) en 6 piezas <=224x224 px para la fuente bitmap de Minecraft."""
    im = panel_hd(kind)
    if base_override is not None:
        base = base_override
    else:
        j = MENU_ORDER.index(kind)
        base = 0xF710 + 16 * j
    alto = im.height // K
    filas = [(0, 56), (56, 168), (168, alto)]
    out, t = [], 0
    for y0, y1 in filas:
        for x0 in (0, 112):
            pieza = im.crop((x0 * K, y0 * K, (x0 + 112) * K, y1 * K))
            caja = pieza.getbbox()
            if caja:
                avance = -(-caja[2] // K) + 1
                out.append((chr(base + t), chr(base + 8 + t), pieza, y1 - y0, 53 - y0, x0, avance))
            t += 1
    assert t <= 8
    return out


def titulo(kind, base_override=None):
    """Cadena lista para usar como menu_title en DeluxeMenus o Component.text en Paper."""
    s = ''.join((ADV112 if x0 else '') + g + v for g, v, _, _, _, x0, _ in _tiles_hd(kind, base_override=base_override))
    return '&f' + START + s + END


def assets():
    """Devuelve (files_dict, font_providers) listos para inyectar en build_pack.py.
    Incluye los 5 menus en minecraft:default (0xF700..0xF75F) + fuentes dedicadas (ej. astral:e13)."""
    import json as _json
    files, providers = {}, []
    advances = {START: -32, END: 32, ADV112: 112}
    for kind in MENU_ORDER:
        for i, (g, v, pieza, alto, ascent, x0, avance) in enumerate(_tiles_hd(kind)):
            rel = f'font/arte_sistemas/{kind}_{i}.png'
            files['assets/astral/textures/' + rel] = png(pieza)
            providers.append({
                'type': 'bitmap',
                'file': 'astral:' + rel,
                'height': alto,
                'ascent': ascent,
                'chars': [g],
            })
            advances[v] = -(avance + x0)
    providers.append({'type': 'space', 'advances': advances})

    # Fuentes dedicadas (no colisionan con minecraft:default)
    for kind, _font_id, font_path, base_code in DEDICATED_MENUS:
        d_prov = []
        d_adv = {START: -32, END: 32, ADV112: 112}
        for i, (g, v, pieza, alto, ascent, x0, avance) in enumerate(_tiles_hd(kind, base_override=base_code)):
            rel = f'font/arte_sistemas/{kind}_{i}.png'
            files['assets/astral/textures/' + rel] = png(pieza)
            d_prov.append({
                'type': 'bitmap',
                'file': 'astral:' + rel,
                'height': alto,
                'ascent': ascent,
                'chars': [g],
            })
            d_adv[v] = -(avance + x0)
        d_prov.append({'type': 'space', 'advances': d_adv})
        files[font_path] = _json.dumps({'providers': d_prov}, ensure_ascii=False).encode('utf-8')

    return files, providers


def export_all():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    meta = []
    for kind in MENU_ORDER:
        im = BUILDERS[kind]()
        im.save(OUT_DIR / f'{kind}.png')
        t = titulo(kind)
        t_esc = t.encode('unicode_escape').decode('ascii')
        info = dict(MENU_META[kind])
        info.update({
            'id': kind,
            'tipo': 'menu_ilustrado',
            'font_id': 'minecraft:default',
            'ruta_png': f'datapack-src/pack-source/arte_sistemas/menus/{kind}.png',
            'resolucion_px': [im.width, im.height],
            'titulo_deluxemenus': t,
            'titulo_unicode_escape': t_esc,
            'bloque_unicode': f"0x{0xF710 + 16 * MENU_ORDER.index(kind):04X}..0x{0xF710 + 16 * MENU_ORDER.index(kind) + 15:04X}",
            'total_slots_libres': len(all_used_slots(kind)),
            'todos_slots_libres': all_used_slots(kind),
        })
        meta.append(info)
    for kind, font_id, font_path, base_code in DEDICATED_MENUS:
        im = BUILDERS[kind]()
        im.save(OUT_DIR / f'{kind}.png')
        t_raw = titulo(kind, base_override=base_code)[2:]  # sin &f (Component.text().font(astral:e13))
        t_esc = t_raw.encode('unicode_escape').decode('ascii')
        info = dict(MENU_META[kind])
        info.update({
            'id': kind,
            'tipo': 'menu_ilustrado_fuente_dedicada',
            'font_id': font_id,
            'ruta_font_json': font_path,
            'rutas_tiles_pack': [f'assets/astral/textures/font/arte_sistemas/{kind}_{i}.png' for i in range(6)],
            'ruta_png': f'datapack-src/pack-source/arte_sistemas/menus/{kind}.png',
            'resolucion_px': [im.width, im.height],
            'titulo_componente': t_raw,
            'titulo_unicode_escape': t_esc,
            'bloque_unicode': f"0x{base_code:04X}..0x{base_code + 15:04X} (en {font_id})",
            'total_slots_libres': len(all_used_slots(kind)),
            'todos_slots_libres': all_used_slots(kind),
        })
        meta.append(info)
    return meta


def build_previews(out_dir=ROOT / 'build' / 'previews', ref_dir=ROOT / '.local' / 'coordination' / 'ref-items'):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    from arte_sistemas_mobs import _font, _fit

    W_S, H_S = 1920, 1300
    sheet = Image.new('RGBA', (W_S, H_S), (16, 17, 25, 255))
    d = ImageDraw.Draw(sheet)
    d.text((24, 10), 'ASTRALRPG — 5 MENUS ILUSTRADOS (2da vuelta HD 2x) | Mismos slots libres y mismos codigos PUA 0xF700..0xF75F',
           font=_font(21), fill=(255, 224, 130, 255))
    d.text((24, 38), 'Marcos esculpidos con luz radial, sombras, cristales, olas, enredaderas y etiquetas en 1 sola linea en Clanes (BANCO / MIEMBROS / MISIONES)',
           font=_font(13), fill=(150, 238, 195, 255))

    def mock_menu(kind):
        bg = Image.new('RGBA', (W * K, H * K), (42, 44, 54, 255))
        bg.alpha_composite(panel_hd(kind))
        bd = ImageDraw.Draw(bg)
        for s in all_used_slots(kind):
            c, r = s % 9, s // 9
            x, y = (31 + c * 18) * K + 6, (57 + r * 18) * K + 10
            bd.text((x, y), str(s), font=_font(12), fill=(190, 200, 220, 165))
        inv = Image.new('RGBA', (100, 16), (0, 0, 0, 0))
        mc_text(inv, 'Inventario', (50, 3), color='#3c3c3c')
        bg.alpha_composite(inv.resize((180, 28), Image.Resampling.NEAREST), (30, 168 * K - 2))
        return bg

    positions = [(24, 68), (404, 68), (784, 68), (24, 672), (404, 672)]
    for kind, (px, py) in zip(MENU_ORDER, positions):
        card = Image.new('RGBA', (368, 592), (24, 26, 36, 255))
        cd = ImageDraw.Draw(card)
        cd.rectangle((0, 0, 367, 591), outline=(100, 88, 138, 255), width=2)
        cd.text((10, 6), f"{MENU_META[kind]['sistema']} — {kind}", font=_font(15), fill=(255, 232, 175, 255))
        cd.text((10, 26), f"6 filas | {len(all_used_slots(kind))} slots libres | PUA 0xF7xx", font=_font(12), fill=(170, 185, 215, 255))
        m_im = mock_menu(kind)
        card.alpha_composite(_fit(m_im, 356, 540, bg=(20, 22, 32, 255)), (6, 46))
        sheet.alpha_composite(card, (px, py))

    ref_p = Path(ref_dir) / 'menus-ilustrados.png'
    if ref_p.exists():
        rim = Image.open(ref_p).convert('RGBA')
        d.rectangle((1168, 68, 1895, 659), fill=(20, 22, 32, 255), outline=(140, 110, 60, 255), width=2)
        d.text((1180, 74), 'REFERENCIA DEL DUENO (menus-ilustrados.png)', font=_font(14), fill=(255, 215, 120, 255))
        sheet.alpha_composite(_fit(rim, 724, 560, bg=(20, 22, 32, 255)), (1170, 96))

    cur_box = Image.new('RGBA', (1112, 592), (24, 26, 36, 255))
    cbd = ImageDraw.Draw(cur_box)
    cbd.rectangle((0, 0, 1111, 591), outline=(88, 130, 155, 255), width=2)
    cbd.text((14, 10), 'COMPARACION CON MENUS ACTUALES DE ASTRALRPG (adventure_ui / ventanas_20_11):', font=_font(16), fill=(155, 215, 240, 255))
    cur_candidates = [
        ('ACTUAL: Atlas / Expediciones / Mazmorras', ROOT / 'build/Servicios-preview/atlas-expediciones-mazmorras.png'),
        ('ACTUAL: Comisiones (ventanas_20_11)', HERE / 'pack-source/arte-20-11/comisiones.png'),
    ]
    cx = 14
    for lbl, cp in cur_candidates:
        if cp.exists():
            cim = Image.open(cp).convert('RGBA')
            w_slot = 660 if 'atlas' in str(cp) else 410
            cur_box.alpha_composite(_fit(cim, w_slot, 518, bg=(20, 22, 32, 255)), (cx, 56))
            cbd.text((cx + 6, 36), lbl, font=_font(13), fill=(195, 215, 235, 255))
            cx += w_slot + 14
    sheet.alpha_composite(cur_box, (784, 672))
    sheet.save(out_dir / 'arte-menus.png')

    # Preview dedicada del panel E13 (Armaduras especiales, fuente astral:e13) con numeros de slot y armaduras reales
    e13_sheet = Image.new('RGBA', (980, 650), (16, 17, 25, 255))
    ed = ImageDraw.Draw(e13_sheet)
    ed.text((22, 12), 'ASTRALRPG — PANEL E13: ARMADURAS ESPECIALES (fuente astral:e13 | 54 slots)',
            font=_font(20), fill=(255, 224, 130, 255))
    ed.text((22, 38), '8 sets x (2 cols x 2 filas): 10-17/19-26 y 37-44/46-53 | Mismo string de titulo de AstralArmadurasNuevas',
            font=_font(13), fill=(150, 238, 195, 255))
    # Izquierda: panel con numeros de slot
    e13_mock = mock_menu('armaduras_especiales')
    e13_sheet.alpha_composite(_fit(e13_mock, 460, 566, bg=(20, 22, 32, 255)), (22, 68))
    ed.rectangle((22, 68, 481, 633), outline=(145, 115, 195, 255), width=2)
    # Derecha: panel simulado con los iconos reales de las 32 piezas E3e puestos en sus slots!
    e13_live = Image.new('RGBA', (W * K, H * K), (42, 44, 54, 255))
    e13_live.alpha_composite(panel_hd('armaduras_especiales'))
    inv_l = Image.new('RGBA', (100, 16), (0, 0, 0, 0))
    mc_text(inv_l, 'Inventario', (50, 3), color='#3c3c3c')
    e13_live.alpha_composite(inv_l.resize((180, 28), Image.Resampling.NEAREST), (30, 168 * K - 2))
    armor_tex_dir = HERE / 'pack-source' / 'armaduras_nuevas' / 'textures' / 'item'
    e13_ids = ('escarcha', 'tormenta', 'paladin_solar', 'nigromante',
               'reliquia_antigua', 'golem_hierro', 'espectro', 'dragon_estelar')
    e13_pieces = ('helmet', 'chestplate', 'leggings', 'boots')
    for n, sid in enumerate(e13_ids):
        for x, piece in enumerate(e13_pieces):
            slot = (n // 4) * 27 + (n % 4) * 2 + 10 + (x // 2) * 9 + (x % 2)
            ic_p = armor_tex_dir / f'{sid}_{piece}.png'
            if ic_p.exists():
                ic = Image.open(ic_p).convert('RGBA').resize((32, 32), Image.Resampling.NEAREST)
                c, r = slot % 9, slot // 9
                e13_live.alpha_composite(ic, ((31 + c * 18) * K + 2, (57 + r * 18) * K + 2))
    e13_sheet.alpha_composite(_fit(e13_live, 460, 566, bg=(20, 22, 32, 255)), (498, 68))
    ed.rectangle((498, 68, 957, 633), outline=(215, 175, 85, 255), width=2)
    e13_sheet.save(out_dir / 'arte-e13-menu.png')


if __name__ == '__main__':
    info = export_all()
    build_previews()
    print(f'Exportados {len(info)} menus ilustrados HD.')
    for it in info:
        print(' -', it['id'], it['bloque_unicode'], 'slots:', it['total_slots_libres'], 'titulo_esc:', it['titulo_unicode_escape'])
