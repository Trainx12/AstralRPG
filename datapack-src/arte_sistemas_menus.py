# -*- coding: utf-8 -*-
"""5 Menus Ilustrados de cofre (6 filas, HD 2x 448x560) para la Expansion 12/2026:
- gremio_cazadores (E4)
- pesca (E5)
- clanes (E9)
- libro_cronista (E10)
- mazmorras_mods (E8)

Usa el mismo sistema de glifos bitmap 2x que ventanas_19_11.py / ventanas_20_11.py, en el bloque PUA
100% libre 0xF700..0xF75F (START=\\uf700, END=\\uf701, ADV112=\\uf702, 16 codepoints por menu).
Cada casilla activa queda perfectamente alineada a la grilla de 9 columnas (x=31+18*c, y=57+18*r)
con hueco interior transparente (16x16 gui) para items reales: NO hay iconos pintados dentro de los slots.
"""
import io
import json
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

# Bloque Unicode PUA libre verificado contra build/AstralRPG-Textures.zip (max usado 0xF6CD)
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
}


def all_used_slots(kind):
    s = set()
    for vals in MENU_META[kind]['slots_libres'].values():
        s.update(vals)
    return sorted(s)


# ------------------------------------------------------------------ primitivas HD 2x
def hx(c, a=255):
    c = c.lstrip('#')
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), a)


def mix(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(len(c1)))


def draw_wood_planks(im, box, base='#4a2d1b', dark='#2e1a0e', hi='#633d25', plank_h=24, vertical=False, seed='wd'):
    x0, y0, x1, y1 = box
    px = im.load()
    rng = random.Random(seed)
    cb, cd, ch = hx(base), hx(dark), hx(hi)
    for y in range(max(0, y0), min(im.height, y1)):
        for x in range(max(0, x0), min(im.width, x1)):
            pos = x if vertical else y
            band = pos % plank_h
            idx = pos // plank_h
            grain = math.sin((y if vertical else x) * 0.17 + idx * 2.3) * 0.5 + 0.5
            n = rng.randint(-6, 6)
            if band == 0 or band == plank_h - 1:
                c = cd
            elif band == 1:
                c = mix(cb, ch, 0.45)
            else:
                c = mix(cb, ch if grain > 0.65 else cd, 0.18 if grain > 0.65 else 0.12)
            px[x, y] = (max(0, min(255, c[0] + n)), max(0, min(255, c[1] + n)), max(0, min(255, c[2] + n)), 255)


def draw_stone_bricks(im, box, base='#272334', mortar='#14111c', hi='#3c364f', bw=32, bh=16, seed='st'):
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
            br = random.Random(f'{seed}/{bseed}').uniform(-0.10, 0.10)
            n = rng.randint(-5, 5)
            if ry == bh - 1 or rx == bw - 1:
                c = cm
            elif ry == 0 or rx == 0:
                c = mix(cb, ch, 0.4)
            else:
                c = cb
            px[x, y] = (
                max(0, min(255, int(c[0] * (1 + br)) + n)),
                max(0, min(255, int(c[1] * (1 + br)) + n)),
                max(0, min(255, int(c[2] * (1 + br)) + n)),
                255,
            )


def draw_parchment(im, box, base='#e6cfa0', edge='#a07c45', dark='#5a3e1c', ragged=False, seed='pc'):
    x0, y0, x1, y1 = box
    px = im.load()
    rng = random.Random(seed)
    cb, ce, cd = hx(base), hx(edge), hx(dark)
    for y in range(max(0, y0), min(im.height, y1)):
        for x in range(max(0, x0), min(im.width, x1)):
            if ragged:
                jitter = int(math.sin(x * 0.25 + y * 0.15) * 2.5)
                if y < y0 + max(0, jitter) or y > y1 - 1 - max(0, -jitter):
                    continue
            dist = min(x - x0, x1 - 1 - x, y - y0, y1 - 1 - y)
            n = rng.randint(-6, 6)
            if dist <= 1:
                c = cd
            elif dist <= 4:
                c = ce
            elif dist <= 8:
                c = mix(ce, cb, (dist - 4) / 4)
            else:
                stain = math.sin(x * 0.06) * math.cos(y * 0.07)
                c = mix(cb, ce, 0.16) if stain > 0.45 else cb
            px[x, y] = (max(0, min(255, c[0] + n)), max(0, min(255, c[1] + n)), max(0, min(255, c[2] + n)), 255)


def draw_gold_frame(d, box, outer='#1d140a', gold='#d8a846', hi='#ffe48a', inner='#5e3d14', width=4):
    x0, y0, x1, y1 = box
    d.rectangle((x0, y0, x1, y1), outline=outer, width=2)
    d.rectangle((x0 + 2, y0 + 2, x1 - 2, y1 - 2), outline=gold, width=max(2, width - 2))
    d.line((x0 + 3, y0 + 3, x1 - 3, y0 + 3), fill=hi, width=2)
    d.line((x0 + 3, y0 + 3, x0 + 3, y1 - 3), fill=hi, width=2)
    d.rectangle((x0 + width, y0 + width, x1 - width, y1 - width), outline=inner, width=2)
    # Remaches dorados en las 4 esquinas
    for rx, ry in ((x0 + 6, y0 + 6), (x1 - 10, y0 + 6), (x0 + 6, y1 - 10), (x1 - 10, y1 - 10)):
        d.rectangle((rx, ry, rx + 4, ry + 4), fill=hi, outline=outer)


def draw_star_pixel(d, cx, cy, r=6, col='#ffe68c', core='#ffffff'):
    d.line((cx - r, cy, cx + r, cy), fill=col, width=2)
    d.line((cx, cy - r, cx, cy + r), fill=col, width=2)
    d.rectangle((cx - 2, cy - 2, cx + 2, cy + 2), fill=core)


def draw_banner_ribbon(im, caption, cx, cy, w, h, bg='#6b3f1e', border='#261308', text_col='#fff4d2', outline='#1e0f06'):
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2
    # Colas del cartel a los lados
    d.polygon([(x0 - 16, y0 + 6), (x0 + 4, y0 + 6), (x0 + 4, y1 - 2), (x0 - 16, y1 - 2), (x0 - 8, (y0 + y1) // 2)],
              fill='#4a2a12', outline='#1b0d05')
    d.polygon([(x1 + 16, y0 + 6), (x1 - 4, y0 + 6), (x1 - 4, y1 - 2), (x1 + 16, y1 - 2), (x1 + 8, (y0 + y1) // 2)],
              fill='#4a2a12', outline='#1b0d05')
    draw_parchment(im, (x0, y0, x1, y1), base=bg, edge='#9a6b32', dark=border, seed=caption)
    d.rectangle((x0, y0, x1, y1), outline='#e2b852', width=2)
    d.rectangle((x0 - 2, y0 - 2, x1 + 2, y1 + 2), outline='#1b0d05', width=2)
    # Texto nitido de Minecraft escalado 2x con alto contraste
    cap = Image.new('RGBA', (W, 40), (0, 0, 0, 0))
    outlined(cap, caption, (W // 2, 12), color=text_col, outline=outline)
    cap2 = cap.resize((W * K, 80), Image.Resampling.NEAREST)
    im.alpha_composite(cap2, (0, cy - 32))


def draw_purple_banner(d, cx, top_y, w=26, h=46):
    x0, x1 = cx - w // 2, cx + w // 2
    d.polygon([(x0, top_y), (x1, top_y), (x1, top_y + h), (cx, top_y + h - 10), (x0, top_y + h)],
              fill='#582496', outline='#1b0a33')
    d.line((x0 + 3, top_y + 2, x0 + 3, top_y + h - 4), fill='#e0b44c', width=2)
    d.line((x1 - 3, top_y + 2, x1 - 3, top_y + h - 4), fill='#e0b44c', width=2)
    draw_star_pixel(d, cx, top_y + h // 2 - 4, r=5, col='#ffe48a', core='#ffffff')


def draw_lantern(im, cx, cy, glow_col='#ffaa28', core='#fff6a8'):
    # Halo suave de luz
    glow = Image.new('RGBA', im.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    r, g, b, _ = hx(glow_col)
    for rad, alpha in ((34, 24), (24, 42), (14, 72)):
        gd.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(r, g, b, alpha))
    im.alpha_composite(glow)
    d = ImageDraw.Draw(im)
    d.rectangle((cx - 8, cy - 12, cx + 8, cy - 8), fill='#2c2630', outline='#110e14')
    d.rectangle((cx - 7, cy - 8, cx + 7, cy + 8), fill=glow_col, outline='#2c2630', width=2)
    d.rectangle((cx - 3, cy - 4, cx + 3, cy + 4), fill=core)
    d.rectangle((cx - 9, cy + 8, cx + 9, cy + 12), fill='#2c2630', outline='#110e14')


def draw_candle(im, cx, base_y, h=18):
    draw_lantern(im, cx, base_y - h - 6, '#ff9a22', '#fff6b0')
    d = ImageDraw.Draw(im)
    d.rectangle((cx - 4, base_y - h, cx + 4, base_y), fill='#e8dcc0', outline='#5e4a30')
    d.rectangle((cx - 2, base_y - h - 6, cx + 2, base_y - h), fill='#ffe47a')


def draw_inventory_section(im, used_slots, slot_bg='#1a1722', slot_edge='#b89144', inv_bar='#d6c5a0', inv_edge='#7c5b28'):
    """Pinta el borde exacto de cada slot activo del cofre (hueco 16x16 transparente) + Inventario del jugador."""
    d = ImageDraw.Draw(im)
    # Casillas del cofre (6 filas x 9 columnas)
    for s in used_slots:
        col, row = s % 9, s // 9
        gx, gy = 31 + col * 18, 57 + row * 18
        x0, y0 = gx * K, gy * K
        # Marco biselado 18x18 gui (36x36 px) con interior 16x16 gui (32x32 px) TRANSPARENTE
        d.rectangle((x0, y0, x0 + 35, y0 + 35), fill=slot_bg, outline=slot_edge, width=2)
        d.line((x0 + 2, y0 + 2, x0 + 33, y0 + 2), fill='#0d0b12', width=2)
        d.line((x0 + 2, y0 + 2, x0 + 2, y0 + 33), fill='#0d0b12', width=2)
        d.rectangle((x0 + 2, y0 + 2, x0 + 33, y0 + 33), fill=(0, 0, 0, 0))

    # Tira clara 'Inventario' (para que el texto gris oscuro del juego sea 100% legible)
    d.rounded_rectangle((30 * K, 168 * K, 193 * K - 1, 178 * K - 1), 4, fill=inv_bar, outline=inv_edge, width=2)
    d.line((32 * K, 169 * K, 191 * K, 169 * K), fill='#ffffff80', width=2)

    # Grilla 3x9 Inventario + 1x9 Hotbar (huecos 16x16 gui transparentes)
    for r in (*range(3), 4):
        gy = 179 + r * 18 if r < 3 else 237
        for c in range(9):
            gx = 31 + c * 18
            x0, y0 = gx * K, gy * K
            d.rectangle((x0, y0, x0 + 35, y0 + 35), fill=slot_bg, outline=slot_edge, width=2)
            d.rectangle((x0 + 2, y0 + 2, x0 + 33, y0 + 33), fill=(0, 0, 0, 0))


def _base_canvas(theme_fn):
    im = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 0))
    theme_fn(im)
    return im


# ==============================================================================
# 1. GREMIO DE CAZADORES (E4)
# ==============================================================================
def build_gremio_cazadores():
    im = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Marco exterior de madera robusta y acero forjado
    draw_wood_planks(im, (14, 18, W * K - 14, H * K - 10), '#4a2b18', '#29160b', '#663d24', plank_h=28, seed='gc_out')
    draw_gold_frame(d, (14, 18, W * K - 14, H * K - 10), outer='#1a0f08', gold='#9b7638', hi='#e2c072', inner='#2a160a', width=8)
    # Tablero interior de tablones verticales mas oscuros
    draw_wood_planks(im, (42, 100, W * K - 42, H * K - 28), '#382012', '#211108', '#4f2e1a', plank_h=36, vertical=True, seed='gc_in')
    # 4 pergaminos verticales clavados en cols 1, 3, 5, 7 (filas 1-3)
    for col in (1, 3, 5, 7):
        px0 = (31 + col * 18 - 5) * K
        py0 = (57 + 1 * 18 - 6) * K
        px1 = (31 + col * 18 + 23) * K
        py1 = (57 + 4 * 18 + 4) * K
        draw_parchment(im, (px0, py0, px1, py1), '#e7d0a0', '#b0884a', '#523618', seed=f'gc_p{col}')
        # Chincheta roja de lacre arriba
        cx = (px0 + px1) // 2
        d.ellipse((cx - 5, py0 + 2, cx + 5, py0 + 12), fill='#c42828', outline='#4a0d0d', width=2)
        d.point((cx - 2, py0 + 5), fill='#ff9a9a')
    # 4 escudos de madera en fila 4 (trofeos/recompensas de cada caza)
    for col in (1, 3, 5, 7):
        sx = (31 + col * 18 + 9) * K
        sy = (57 + 4 * 18 + 9) * K
        d.polygon([(sx - 22, sy - 20), (sx + 22, sy - 20), (sx + 22, sy + 8), (sx, sy + 24), (sx - 22, sy + 8)],
                  fill='#5a351c', outline='#d4a64a')
    # Estandartes morados del gremio y faroles calidos a los lados
    draw_purple_banner(d, 74, 24, w=34, h=58)
    draw_purple_banner(d, W * K - 74, 24, w=34, h=58)
    draw_banner_ribbon(im, 'GREMIO DE CAZADORES', W * K // 2, 54, 250, 52)
    draw_lantern(im, 34, 134)
    draw_lantern(im, W * K - 34, 134)
    # Flechas cruzadas decorativas abajo a la derecha
    for dy in (-6, 0, 6):
        d.line((W * K - 40, 310 + dy, W * K - 18, 286 + dy), fill='#d8b87a', width=3)
        d.polygon([(W * K - 20, 284 + dy), (W * K - 12, 282 + dy), (W * K - 15, 292 + dy)], fill='#eceff5')
    draw_inventory_section(im, all_used_slots('gremio_cazadores'), slot_bg='#2b180e', slot_edge='#c29642', inv_bar='#d9c192', inv_edge='#6e4a1c')
    return im


# ==============================================================================
# 2. PESCA (E5)
# ==============================================================================
def build_pesca():
    im = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Marco de piedra oceanica oscura + interior marino profundo
    draw_stone_bricks(im, (14, 22, W * K - 14, H * K - 10), '#1d2c3d', '#0e1722', '#2e455e', bw=34, bh=18, seed='ps_out')
    draw_gold_frame(d, (14, 22, W * K - 14, H * K - 10), outer='#0b131c', gold='#4fa8b8', hi='#a4f0ff', inner='#162838', width=8)
    # Olas turquesas esculpidas arriba detras del cartel
    for i in range(18):
        wx = 28 + i * 22
        wy = 46 + int(math.sin(i * 0.9) * 10)
        d.ellipse((wx - 18, wy - 14, wx + 18, wy + 22), fill='#1a7a8f', outline='#5de0ee', width=2)
        d.arc((wx - 14, wy - 10, wx + 14, wy + 12), 190, 340, fill='#d6fbff', width=2)
    # Fondo interior marino oscuro con 3 estantes de madera naval
    draw_wood_planks(im, (42, 102, W * K - 42, H * K - 28), '#132232', '#0b141f', '#1d344c', plank_h=36, seed='ps_in')
    for row in (1, 2, 3):
        sy = (57 + row * 18) * K
        d.rectangle((56, sy - 4, W * K - 56, sy + 38), fill='#0d1a28', outline='#3f8ca0', width=2)
        d.rectangle((52, sy + 36, W * K - 52, sy + 42), fill='#6b4528', outline='#2c1a0e')  # repisa de madera
    # Canas de pescar estilizadas en los pilares laterales
    for sx, flip in ((28, 1), (W * K - 28, -1)):
        d.line((sx, 330, sx + 8 * flip, 118), fill='#8c5934', width=5)
        d.line((sx + 8 * flip, 118, sx + 14 * flip, 185), fill='#cfeef5', width=2)
        d.ellipse((sx + 10 * flip - 4, 185, sx + 10 * flip + 4, 193), fill='#e64232', outline='#ffffff')  # boya
    # Coral rosa a la izquierda y red de pesca abajo a la derecha
    for dx, dy in ((24, 300), (34, 290), (20, 286)):
        d.polygon([(dx, dy + 24), (dx - 6, dy), (dx + 6, dy + 4)], fill='#e65a88', outline='#7a1e3e')
    for k in range(0, 28, 6):
        d.line((W * K - 44 + k, 292, W * K - 18, 318 - k), fill='#b8a888', width=1)
        d.line((W * K - 44, 292 + k, W * K - 18 - k, 318), fill='#b8a888', width=1)
    draw_banner_ribbon(im, 'PESCA ASTRAL', W * K // 2, 54, 214, 48, bg='#1b5a6e', border='#0c2b36', text_col='#ecfcff', outline='#0a222b')
    draw_inventory_section(im, all_used_slots('pesca'), slot_bg='#0c1824', slot_edge='#4ca8ba', inv_bar='#c8dbe0', inv_edge='#2a5a68')
    return im


# ==============================================================================
# 3. CLANES (E9)
# ==============================================================================
def build_clanes():
    im = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    draw_stone_bricks(im, (14, 24, W * K - 14, H * K - 10), '#241f32', '#120f1a', '#3a324f', bw=32, bh=16, seed='cl_out')
    draw_gold_frame(d, (14, 24, W * K - 14, H * K - 10), outer='#100c18', gold='#9b76c8', hi='#e2c072', inner='#1a1426', width=8)
    # Almenas de castillo arriba
    for x in range(36, W * K - 50, 32):
        d.rectangle((x, 12, x + 20, 26), fill='#302942', outline='#14101f', width=2)
    # Interior de estanteria de madera oscura noble
    draw_wood_planks(im, (42, 102, W * K - 42, H * K - 28), '#2c1e2a', '#191018', '#422c3d', plank_h=36, seed='cl_in')
    # 3 filas con placa lateral izquierda (BANCO / MIEMBROS / MISIONES en 1-2 lineas nitidas sin recortar)
    etiquetas = ((1, ('BANCO',)), (2, ('MIEM', 'BROS')), (3, ('MISI', 'ONES')))
    for row, lines in etiquetas:
        ry = (57 + row * 18) * K
        d.rectangle((54, ry - 3, W * K - 54, ry + 39), fill='#1b1320', outline='#8c6a38', width=2)
        px0 = (31 + 1 * 18 - 1) * K
        draw_parchment(im, (px0, ry + 2, px0 + 36, ry + 34), '#e2ca96', '#a88446', '#4a3216', seed=f'cl_{row}')
        if len(lines) == 1:
            tag = Image.new('RGBA', (44, 14), (0, 0, 0, 0))
            mc_text(tag, lines[0], (22, 3), color='#261306')
            im.alpha_composite(tag, (px0 - 4, ry + 11))
        else:
            for li, ln in enumerate(lines):
                tag = Image.new('RGBA', (44, 14), (0, 0, 0, 0))
                mc_text(tag, ln, (22, 2), color='#261306')
                im.alpha_composite(tag, (px0 - 4, ry + 6 + li * 11))
    # Gran estandarte morado y dorado CLANES arriba con corona
    d.polygon([(114, 26), (W * K - 114, 26), (W * K - 126, 82), (W * K // 2, 94), (126, 82)],
              fill='#5e239e', outline='#e6b84c')
    d.line((122, 30, W * K - 122, 30), fill='#ffe48a', width=3)
    # Corona dorada sobre el estandarte
    cx = W * K // 2
    d.polygon([(cx - 18, 28), (cx - 14, 12), (cx - 6, 22), (cx, 10), (cx + 6, 22), (cx + 14, 12), (cx + 18, 28)],
              fill='#f2c244', outline='#4a2c0a')
    cap = Image.new('RGBA', (W, 40), (0, 0, 0, 0))
    outlined(cap, 'CLANES', (W // 2, 12), color='#fff2cc', outline='#230b3d')
    im.alpha_composite(cap.resize((W * K, 80), Image.Resampling.NEAREST), (0, 22))
    draw_purple_banner(d, 64, 24, w=28, h=52)
    draw_purple_banner(d, W * K - 64, 24, w=28, h=52)
    draw_candle(im, 32, 336, h=22)
    draw_candle(im, W * K - 32, 336, h=22)
    draw_inventory_section(im, all_used_slots('clanes'), slot_bg='#1a1322', slot_edge='#b88e46', inv_bar='#d6c5a0', inv_edge='#6e4e20')
    return im


# ==============================================================================
# 4. LIBRO DEL CRONISTA (E10)
# ==============================================================================
def build_libro_cronista():
    im = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Fondo de piedra runica oscura
    draw_stone_bricks(im, (14, 22, W * K - 14, H * K - 10), '#201b2c', '#100d18', '#332c45', bw=32, bh=16, seed='lc_out')
    draw_gold_frame(d, (14, 22, W * K - 14, H * K - 10), outer='#0e0a16', gold='#c89c42', hi='#ffe48a', inner='#281f38', width=8)
    # Cubierta de cuero del libro abierto + lomo central + cinta morada
    d.rounded_rectangle((36, 94, W * K - 36, 334), 8, fill='#522d18', outline='#241208', width=3)
    d.rectangle((44, 100, W * K - 44, 326), fill='#8c6838', outline='#3d2410', width=2)  # borde de hojas apiladas
    # Pagina izquierda y pagina derecha en pergamino iluminado
    mid = W * K // 2
    draw_parchment(im, (50, 104, mid - 2, 320), '#eedcb4', '#c9aa6e', '#6e4e22', seed='lc_left')
    draw_parchment(im, (mid + 2, 104, W * K - 50, 320), '#eedcb4', '#c9aa6e', '#6e4e22', seed='lc_right')
    # Sombra del lomo central + cinta marcadora morada
    for dx, a in ((-4, 45), (-2, 85), (0, 130), (2, 85), (4, 45)):
        d.line((mid + dx, 104, mid + dx, 320), fill=(48, 28, 14, a), width=2)
    d.polygon([(mid - 16, 320), (mid - 2, 320), (mid - 2, 354), (mid - 9, 344), (mid - 16, 354)],
              fill='#6d29b8', outline='#260b45')

    # ILUSTRACION PIXEL-ART ORIGINAL en la pagina izquierda (isla flotante astral, ruinas y luna)
    ix0, iy0, ix1, iy1 = 62, 118, mid - 14, 306
    # Cielo nocturno degradado violeta -> indigo
    for y in range(iy0, iy1):
        t = (y - iy0) / max(1, iy1 - iy0)
        col = mix((34, 24, 78, 255), (126, 86, 178, 255), t)
        d.line((ix0, y, ix1, y), fill=col)
    # Estrellas y media luna luminosa
    rng = random.Random('lc_sky')
    for _ in range(38):
        sx, sy = rng.randint(ix0 + 4, ix1 - 4), rng.randint(iy0 + 4, iy0 + 110)
        d.point((sx, sy), fill='#fff5cc' if rng.random() < 0.5 else '#b4e4ff')
    draw_star_pixel(d, ix0 + 26, iy0 + 28, r=5, col='#ffe68c', core='#ffffff')
    draw_star_pixel(d, ix1 - 24, iy0 + 52, r=4, col='#a8ecff', core='#ffffff')
    # Media luna creciente
    d.ellipse((ix1 - 54, iy0 + 12, ix1 - 12, iy0 + 54), fill='#f2e2ff')
    d.ellipse((ix1 - 62, iy0 + 10, ix1 - 22, iy0 + 48), fill=(52, 36, 102, 255))
    # Isla flotante principal con ruinas astrales y cascada
    d.polygon([(ix0 + 18, iy0 + 114), (ix1 - 16, iy0 + 114), (ix1 - 36, iy0 + 158), (ix0 + 62, iy0 + 174), (ix0 + 34, iy0 + 144)],
              fill='#4b445e', outline='#241e33')
    d.rectangle((ix0 + 18, iy0 + 108, ix1 - 16, iy0 + 118), fill='#3e8c68', outline='#1e4d3a')  # pasto mistico
    # Arco de ruinas sobre la isla
    for px in (ix0 + 36, ix0 + 68, ix0 + 96):
        d.rectangle((px, iy0 + 76, px + 10, iy0 + 110), fill='#9ea4b8', outline='#464a5c')
    d.rectangle((ix0 + 34, iy0 + 70, ix0 + 108, iy0 + 78), fill='#bcc2d4', outline='#464a5c')
    draw_star_pixel(d, ix0 + 72, iy0 + 92, r=6, col='#c478ff', core='#ffffff')
    # Cascada brillante cayendo a las nubes
    d.rectangle((ix0 + 74, iy0 + 116, ix0 + 88, iy1 - 6), fill='#5ce4ff')
    d.rectangle((ix0 + 78, iy0 + 116, ix0 + 84, iy1 - 6), fill='#d4fbff')
    # Nubes lavanda abajo
    for cx, cy, rw, rh in ((ix0 + 28, iy1 - 12, 26, 14), (ix0 + 64, iy1 - 8, 32, 16), (ix1 - 28, iy1 - 14, 28, 14)):
        d.ellipse((cx - rw, cy - rh, cx + rw, cy + rh), fill='#d2c0ea')
    draw_gold_frame(d, (ix0 - 2, iy0 - 2, ix1 + 2, iy1 + 2), outer='#4a3014', gold='#cfa048', hi='#ffe896', inner='#5c3d18', width=4)

    # Titulo con laureles dorados arriba
    draw_banner_ribbon(im, 'LIBRO DEL CRONISTA', W * K // 2, 52, 248, 48)
    # Hojas de laurel doradas a los lados del cartel
    for sx in (-1, 1):
        for k in range(4):
            lx = W * K // 2 + sx * (132 + k * 5)
            ly = 62 - k * 8
            d.ellipse((lx - 6, ly - 4, lx + 6, ly + 4), fill='#d8a840', outline='#5e3d10')

    draw_inventory_section(im, all_used_slots('libro_cronista'), slot_bg='#302218', slot_edge='#c29642', inv_bar='#e0cea4', inv_edge='#6e4e20')
    return im


# ==============================================================================
# 5. MAZMORRAS — MODIFICADORES Y REPORTE (E8)
# ==============================================================================
def build_mazmorras_mods():
    im = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    draw_stone_bricks(im, (14, 22, W * K - 14, H * K - 10), '#242030', '#110e1a', '#3a344c', bw=32, bh=16, seed='mz_out')
    draw_gold_frame(d, (14, 22, W * K - 14, H * K - 10), outer='#0e0b14', gold='#8c6aa8', hi='#d4b8f0', inner='#1a1626', width=8)
    # Arco de portal morado detras del cartel MAZMORRAS
    cx = W * K // 2
    d.pieslice((cx - 88, 18, cx + 88, 150), 180, 360, fill='#3c2f52', outline='#140e1f', width=3)
    d.pieslice((cx - 66, 36, cx + 66, 146), 180, 360, fill='#7a2de0', outline='#c982ff', width=2)
    # Braseros de fuego de alma cian flanqueando el arco
    draw_lantern(im, 64, 62, '#34e8ff', '#e4ffff')
    draw_lantern(im, W * K - 64, 62, '#34e8ff', '#e4ffff')
    d.rectangle((50, 74, 78, 86), fill='#4a4458', outline='#181422', width=2)
    d.rectangle((W * K - 78, 74, W * K - 50, 86), fill='#4a4458', outline='#181422', width=2)

    # Interior oscuro
    d.rectangle((42, 102, W * K - 42, H * K - 28), fill='#171422')
    # Panel IZQUIERDO: pergamino SEMANA (cols 0..2, filas 0..4)
    draw_parchment(im, (52, 108, 166, 332), '#e3c894', '#a88448', '#4e3518', ragged=True, seed='mz_sem')
    sem_lbl = Image.new('RGBA', (80, 16), (0, 0, 0, 0))
    mc_text(sem_lbl, 'SEMANA', (40, 4), color='#361b08')
    im.alpha_composite(sem_lbl.resize((120, 24), Image.Resampling.NEAREST), (49, 114))

    # Panel DERECHO: REPORTE DE COMPLETACION (cols 3..8, filas 0..4)
    d.rounded_rectangle((172, 108, W * K - 50, 332), 6, fill='#20192e', outline='#c89c42', width=3)
    draw_gold_frame(d, (174, 110, W * K - 52, 330), outer='#140f1e', gold='#c89c42', hi='#ffe48a', inner='#382c52', width=4)
    rep_lbl = Image.new('RGBA', (160, 20), (0, 0, 0, 0))
    outlined(rep_lbl, 'REPORTE DE NOTA', (80, 6), color='#ffe89c', outline='#1c122a')
    im.alpha_composite(rep_lbl.resize((200, 25), Image.Resampling.NEAREST), (186, 116))
    # Corona de laurel dorada alrededor del slot de nota (slot 15 -> col 6, row 1)
    nx = (31 + 6 * 18 + 9) * K
    ny = (57 + 1 * 18 + 9) * K
    for sx in (-1, 1):
        for k in range(5):
            ang = math.radians(-55 + k * 28)
            lx = nx + sx * int(28 * math.cos(ang))
            ly = ny + int(24 * math.sin(ang))
            d.ellipse((lx - 5, ly - 3, lx + 5, ly + 3), fill='#e8b842', outline='#5e3d0e')
    draw_star_pixel(d, nx - 44, ny, r=5)
    draw_star_pixel(d, nx + 44, ny, r=5)

    cap = Image.new('RGBA', (W, 40), (0, 0, 0, 0))
    outlined(cap, 'MAZMORRAS', (W // 2, 12), color='#fff2d2', outline='#1b0d2c')
    im.alpha_composite(cap.resize((W * K, 80), Image.Resampling.NEAREST), (0, 26))
    draw_candle(im, 32, 336, h=20)
    draw_candle(im, W * K - 32, 336, h=20)
    draw_inventory_section(im, all_used_slots('mazmorras_mods'), slot_bg='#1a1426', slot_edge='#c89c42', inv_bar='#d4c5a8', inv_edge='#5c4420')
    return im


BUILDERS = {
    'gremio_cazadores': build_gremio_cazadores,
    'pesca': build_pesca,
    'clanes': build_clanes,
    'libro_cronista': build_libro_cronista,
    'mazmorras_mods': build_mazmorras_mods,
}


def panel_hd(kind):
    path = OUT_DIR / f'{kind}.png'
    if path.exists():
        return Image.open(path).convert('RGBA')
    return BUILDERS[kind]()


def _tiles_hd(kind):
    """Divide el fondo HD 2x (448x560) en 6 piezas <=224x224 px para la fuente bitmap de Minecraft."""
    im = panel_hd(kind)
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


def titulo(kind):
    """Cadena lista para usar como menu_title en DeluxeMenus o Component.text en Paper."""
    s = ''.join((ADV112 if x0 else '') + g + v for g, v, _, _, _, x0, _ in _tiles_hd(kind))
    return '&f' + START + s + END


def assets():
    """Devuelve (files_dict, font_providers) listos para inyectar en build_pack.py."""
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
            'ruta_png': f'datapack-src/pack-source/arte_sistemas/menus/{kind}.png',
            'resolucion_px': [im.width, im.height],
            'titulo_deluxemenus': t,
            'titulo_unicode_escape': t_esc,
            'bloque_unicode': f"0x{0xF710 + 16 * MENU_ORDER.index(kind):04X}..0x{0xF710 + 16 * MENU_ORDER.index(kind) + 15:04X}",
            'total_slots_libres': len(all_used_slots(kind)),
            'todos_slots_libres': all_used_slots(kind),
        })
        meta.append(info)
    return meta


def build_previews(out_dir=ROOT / 'build' / 'previews', ref_dir=ROOT / '.local' / 'coordination' / 'ref-items'):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    from arte_sistemas_mobs import _font, _fit

    # Componer los 5 menus sobre fondo vanilla simulado + numeros de slot + referencia + menu actual
    W_S, H_S = 1920, 1280
    sheet = Image.new('RGBA', (W_S, H_S), (16, 17, 25, 255))
    d = ImageDraw.Draw(sheet)
    d.text((24, 14), 'ASTRALRPG — 5 MENUS ILUSTRADOS (HD 2x, grilla 9 cols exacta, huecos transparentes para items reales)',
           font=_font(22), fill=(255, 224, 130, 255))

    def mock_menu(kind):
        bg = Image.new('RGBA', (W * K, H * K), (42, 44, 54, 255))
        bg.alpha_composite(panel_hd(kind))
        bd = ImageDraw.Draw(bg)
        # Mostrar numero de cada slot libre suavemente para confirmar alineacion de la grilla 9x6
        for s in all_used_slots(kind):
            c, r = s % 9, s // 9
            x, y = (31 + c * 18) * K + 6, (57 + r * 18) * K + 10
            bd.text((x, y), str(s), font=_font(12), fill=(190, 200, 220, 165))
        # Texto 'Inventario' simulado como Minecraft
        inv = Image.new('RGBA', (100, 16), (0, 0, 0, 0))
        mc_text(inv, 'Inventario', (50, 3), color='#3c3c3c')
        bg.alpha_composite(inv.resize((180, 28), Image.Resampling.NEAREST), (30, 168 * K - 2))
        return bg

    # 3 menus arriba izquierda, 2 abajo izquierda
    positions = [(24, 56), (404, 56), (784, 56), (24, 660), (404, 660)]
    for kind, (px, py) in zip(MENU_ORDER, positions):
        card = Image.new('RGBA', (368, 592), (24, 26, 36, 255))
        cd = ImageDraw.Draw(card)
        cd.rectangle((0, 0, 367, 591), outline=(100, 88, 138, 255), width=2)
        cd.text((10, 6), f"{MENU_META[kind]['sistema']} — {kind}", font=_font(15), fill=(255, 232, 175, 255))
        cd.text((10, 26), f"6 filas | {len(all_used_slots(kind))} slots libres | PUA 0xF7xx", font=_font(12), fill=(170, 185, 215, 255))
        m_im = mock_menu(kind)
        card.alpha_composite(_fit(m_im, 356, 540, bg=(20, 22, 32, 255)), (6, 46))
        sheet.alpha_composite(card, (px, py))

    # Referencia del dueno arriba derecha
    ref_p = Path(ref_dir) / 'menus-ilustrados.png'
    if ref_p.exists():
        rim = Image.open(ref_p).convert('RGBA')
        sheet.alpha_composite(_fit(rim, 728, 592, bg=(20, 22, 32, 255)), (1168, 56))
        d.rectangle((1168, 56, 1895, 647), outline=(140, 110, 60, 255), width=2)
        d.text((1180, 64), 'REFERENCIA DEL DUENO (menus-ilustrados.png)', font=_font(14), fill=(255, 215, 120, 255))

    # Comparacion con menu actual (atlas-expediciones-mazmorras.png o ventana_comisiones.png) abajo derecha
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
    sheet.alpha_composite(cur_box, (784, 660))
    sheet.save(out_dir / 'arte-menus.png')


if __name__ == '__main__':
    info = export_all()
    build_previews()
    print(f'Exportados {len(info)} menus ilustrados HD.')
    for it in info:
        print(' -', it['id'], it['bloque_unicode'], 'slots:', it['total_slots_libres'])
