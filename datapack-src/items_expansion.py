# -*- coding: utf-8 -*-
"""Arte de los items nuevos de la Expansion 12/2026 (solo arte + manifiesto, sin sistemas).

Genera e inyecta en el resource pack (namespace astral, bajo items_expansion/, SIN tocar items existentes):
- 6 canas de pescar 3D al nivel del Arsenal (modelo normal + modelo lanzada/_cast + minecraft:fishing_rod/cast).
- 1 Atril del Cronista 3D decorativo (atril_cronista_display) para ItemDisplay en E10.
- 38 iconos de items (textura 32x32 de item + icono 72x72 de menu):
  Cazas (5), Pesca (8), Lore (3), Trofeos raros de caza (4), Drops marinos (6), Peces trofeo (12).
- 4 overlays de calidad para peces trofeo (Bronce, Plata, Oro, Diamante) en 32x32 y 72x72.
- 17 iconos exclusivos de menu (72x72, sin textura 32x32 de item):
  Modificadores de mazmorra (9, con Curacion al matar corregida), Notas (5), Clanes (3).
- Manifiesto unificado: pack-source/items_expansion/manifiesto.json (incluye referencia a las 7 armas E7).
- Vistas previas:
  build/previews/items-expansion-3d.png
  build/previews/items-expansion-iconos.png
  build/previews/items-expansion-vs-ref.png

Uso: python datapack-src/items_expansion.py
"""
import io
import json
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

import varitas3d as v
from varitas3d import Wand, hx
from espadas3d import wrapped_grip, ferrule, jewel

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SRC_DIR = HERE / 'pack-source' / 'items_expansion'
ATLAS_DIR = SRC_DIR / 'atlases'
MANIFEST_PATH = SRC_DIR / 'manifiesto.json'
REF_DIR = ROOT / '.local' / 'coordination' / 'ref-items'
PREV_DIR = ROOT / 'build' / 'previews'

CELL = 128

# ---------------------------------------------------------------------------
# Catalogos de iconos (atlas, col, row, id, nombre, tanda, categoria)
# ---------------------------------------------------------------------------
ITEM_ICONS = [
    # Cazas (5) - cazas_pesca.png
    ('cazas_pesca.png', 0, 0, 'quitina_arana', 'Quitina de araña', 'E4', 'cazas'),
    ('cazas_pesca.png', 1, 0, 'colmillo_lunar', 'Colmillo lunar', 'E4', 'cazas'),
    ('cazas_pesca.png', 2, 0, 'nucleo_brasa', 'Núcleo de brasa', 'E4', 'cazas'),
    ('cazas_pesca.png', 3, 0, 'esencia_vacio', 'Esencia del vacío', 'E4', 'cazas'),
    ('cazas_pesca.png', 0, 1, 'contrato_caza', 'Contrato de caza', 'E4', 'cazas'),
    # Pesca (8) - cazas_pesca.png
    ('cazas_pesca.png', 1, 1, 'carnada_rapida', 'Carnada rápida', 'E5', 'pesca'),
    ('cazas_pesca.png', 2, 1, 'carnada_criaturas', 'Carnada de criaturas', 'E5', 'pesca'),
    ('cazas_pesca.png', 3, 1, 'carnada_trofeos', 'Carnada de trofeos', 'E5', 'pesca'),
    ('cazas_pesca.png', 0, 2, 'tinta_abisal', 'Tinta abisal', 'E5', 'pesca'),
    ('cazas_pesca.png', 1, 2, 'escama_serpiente', 'Escama de serpiente', 'E5', 'pesca'),
    ('cazas_pesca.png', 2, 2, 'aguijon_medusa', 'Aguijón de medusa', 'E5', 'pesca'),
    ('cazas_pesca.png', 3, 2, 'diente_tiburon', 'Diente de tiburón', 'E5', 'pesca'),
    ('cazas_pesca.png', 0, 3, 'perla_leviatan', 'Perla del Leviatán', 'E5', 'pesca'),
    # Lore (3) - cazas_pesca.png
    ('cazas_pesca.png', 1, 3, 'pagina_cronista', 'Página del Cronista', 'E10', 'lore'),
    ('cazas_pesca.png', 2, 3, 'libro_cronista', 'Libro del Cronista', 'E10', 'lore'),
    ('cazas_pesca.png', 3, 3, 'atril_cronista', 'Atril del Cronista', 'E10', 'lore'),
    # Trofeos raros de caza (4) - trofeos_marinos.png
    ('trofeos_marinos.png', 0, 0, 'corona_reina_arana', 'Corona de la Reina Araña', 'E4', 'trofeos_caza'),
    ('trofeos_marinos.png', 1, 0, 'ojo_eclipse', 'Ojo del Eclipse', 'E4', 'trofeos_caza'),
    ('trofeos_marinos.png', 2, 0, 'cuerno_brasa', 'Cuerno de Brasa', 'E4', 'trofeos_caza'),
    ('trofeos_marinos.png', 3, 0, 'corazon_vacio', 'Corazón del Vacío', 'E4', 'trofeos_caza'),
    # Drops marinos (6) - trofeos_marinos.png
    ('trofeos_marinos.png', 4, 0, 'bateria_anguila', 'Batería de anguila', 'E5', 'drops_marinos'),
    ('trofeos_marinos.png', 0, 1, 'caparazon_cangrejo', 'Caparazón de cangrejo', 'E5', 'drops_marinos'),
    ('trofeos_marinos.png', 1, 1, 'coral_ahogado', 'Coral del ahogado', 'E5', 'drops_marinos'),
    ('trofeos_marinos.png', 2, 1, 'escama_salamandra', 'Escama de salamandra', 'E5', 'drops_marinos'),
    ('trofeos_marinos.png', 3, 1, 'nucleo_magma_marino', 'Núcleo de magma marino', 'E5', 'drops_marinos'),
    ('trofeos_marinos.png', 4, 1, 'tentaculo_abisal', 'Tentáculo abisal', 'E5', 'drops_marinos'),
    # 12 Peces trofeo - peces_trofeo.png
    ('peces_trofeo.png', 0, 0, 'pez_lumen', 'Pez Lumen', 'E5', 'peces_trofeo'),
    ('peces_trofeo.png', 1, 0, 'trucha_estelar', 'Trucha Estelar', 'E5', 'peces_trofeo'),
    ('peces_trofeo.png', 2, 0, 'pez_luna', 'Pez Luna', 'E5', 'peces_trofeo'),
    ('peces_trofeo.png', 3, 0, 'pez_globo_cristal', 'Pez Globo de Cristal', 'E5', 'peces_trofeo'),
    ('peces_trofeo.png', 0, 1, 'anguila_aurora', 'Anguila Aurora', 'E5', 'peces_trofeo'),
    ('peces_trofeo.png', 1, 1, 'raya_nebulosa', 'Raya Nebulosa', 'E5', 'peces_trofeo'),
    ('peces_trofeo.png', 2, 1, 'pez_espada_solar', 'Pez Espada Solar', 'E5', 'peces_trofeo'),
    ('peces_trofeo.png', 3, 1, 'carpa_oro_viejo', 'Carpa de Oro Viejo', 'E5', 'peces_trofeo'),
    ('peces_trofeo.png', 0, 2, 'pez_linterna_abisal', 'Pez Linterna Abisal', 'E5', 'peces_trofeo'),
    ('peces_trofeo.png', 1, 2, 'salmon_magma', 'Salmón de Magma', 'E5', 'peces_trofeo'),
    ('peces_trofeo.png', 2, 2, 'pez_fantasma', 'Pez Fantasma', 'E5', 'peces_trofeo'),
    ('peces_trofeo.png', 3, 2, 'pez_cometa', 'Pez Cometa', 'E5', 'peces_trofeo'),
]

MENU_ICONS = [
    # Modificadores de mazmorra (9) - menu_modificadores.png
    ('menu_modificadores.png', 0, 0, 'mod_explosivos', 'Explosivos', 'E8', 'modificadores'),
    ('menu_modificadores.png', 1, 0, 'mod_sangrientos', 'Sangrientos', 'E8', 'modificadores'),
    ('menu_modificadores.png', 2, 0, 'mod_enjambre', 'Enjambre', 'E8', 'modificadores'),
    ('menu_modificadores.png', 0, 1, 'mod_escudados', 'Escudados', 'E8', 'modificadores'),
    ('menu_modificadores.png', 1, 1, 'mod_tormenta', 'Tormenta', 'E8', 'modificadores'),
    ('menu_modificadores.png', 2, 1, 'mod_furia_jefe', 'Furia del jefe', 'E8', 'modificadores'),
    ('menu_modificadores.png', 0, 2, 'mod_botin_doble', 'Botín doble', 'E8', 'modificadores'),
    ('menu_modificadores.png', 1, 2, 'mod_curacion_matar', 'Curación al matar', 'E8', 'modificadores'),
    ('menu_modificadores.png', 2, 2, 'mod_prisa', 'Prisa', 'E8', 'modificadores'),
    # Notas (5) - menu_notas_clanes.png
    ('menu_notas_clanes.png', 0, 0, 'nota_s_plus', 'Nota S+', 'E8', 'notas'),
    ('menu_notas_clanes.png', 1, 0, 'nota_s', 'Nota S', 'E8', 'notas'),
    ('menu_notas_clanes.png', 2, 0, 'nota_a', 'Nota A', 'E8', 'notas'),
    ('menu_notas_clanes.png', 3, 0, 'nota_b', 'Nota B', 'E8', 'notas'),
    ('menu_notas_clanes.png', 0, 1, 'nota_c', 'Nota C', 'E8', 'notas'),
    # Clanes (3) - menu_notas_clanes.png
    ('menu_notas_clanes.png', 1, 1, 'clan_estandarte', 'Estandarte de clan', 'E9', 'clanes'),
    ('menu_notas_clanes.png', 2, 1, 'clan_cofre', 'Cofre de clan', 'E9', 'clanes'),
    ('menu_notas_clanes.png', 3, 1, 'clan_banco', 'Banco del clan', 'E9', 'clanes'),
]

QUALITY_OVERLAYS = [
    ('calidad_bronce', 'Calidad Bronce', '#6e3a1a', '#b96d34', '#efc184', '#fff0cf', False),
    ('calidad_plata', 'Calidad Plata', '#485468', '#9eb0c8', '#dce8f6', '#ffffff', False),
    ('calidad_oro', 'Calidad Oro', '#7c4d0e', '#dca228', '#ffdf6b', '#fffbe0', True),
    ('calidad_diamante', 'Calidad Diamante', '#1a5a78', '#38ccf0', '#a6f4ff', '#ffffff', True),
]

_ATLAS_CACHE = {}


def _load_atlas(name):
    if name not in _ATLAS_CACHE:
        _ATLAS_CACHE[name] = Image.open(ATLAS_DIR / name).convert('RGBA')
    return _ATLAS_CACHE[name]


def _downsample(im, size, alpha_thr=0.45):
    arr = np.asarray(im).astype(float)
    a = arr[..., 3:4] / 255.0
    prem = Image.fromarray(np.dstack([arr[..., :3] * a, arr[..., 3]]).astype(np.uint8), 'RGBA')
    method = Image.Resampling.BOX if size[0] <= 32 else Image.Resampling.LANCZOS
    small = np.asarray(prem.resize(size, method)).astype(float)
    alpha = small[..., 3] / 255.0
    rgb = np.where(alpha[..., None] > 0.02, small[..., :3] / np.maximum(alpha[..., None], 1e-6), 0)
    rgb = np.clip(rgb, 0, 255)
    out_a = np.where(alpha >= alpha_thr, 255, 0).astype(np.uint8)
    rgb[out_a == 0] = 0
    return Image.fromarray(np.dstack([rgb.astype(np.uint8), out_a]), 'RGBA')


def slice_icon(atlas_name, col, row, target_size):
    atlas = _load_atlas(atlas_name)
    cell = atlas.crop((col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL))
    bbox = cell.getbbox()
    if bbox:
        cell = cell.crop(bbox)
    pad = 1 if target_size <= 32 else 2
    inner = target_size - 2 * pad
    scale = inner / max(cell.size)
    nw = max(1, round(cell.width * scale))
    nh = max(1, round(cell.height * scale))
    piece = _downsample(cell, (nw, nh), alpha_thr=0.45 if target_size <= 32 else 0.40)
    out = Image.new('RGBA', (target_size, target_size), (0, 0, 0, 0))
    out.paste(piece, ((target_size - nw) // 2, (target_size - nh) // 2))
    return out


def make_quality_overlay(dark, mid, hi, glint, crown_and_sparkles, size):
    """Marco transparente biselado con brillo en esquinas para calidad de peces trofeo."""
    # Se dibuja a 32x32 pixel-perfect y se escala NEAREST a 72x72 (o directo a 72x72 con escala limpia)
    base = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    # Borde exterior fino sutil en los 4 lados con centro abierto (sin tapar el pez!)
    d.rectangle((0, 0, 31, 31), outline=dark)
    d.rectangle((1, 1, 30, 30), outline=mid)
    # Abrir tramos medios de los bordes para dejar el centro respirar y destacar esquinas
    for x in range(8, 24):
        base.putpixel((x, 0), (0, 0, 0, 0))
        base.putpixel((x, 1), (0, 0, 0, 0))
        base.putpixel((x, 30), (0, 0, 0, 0))
        base.putpixel((x, 31), (0, 0, 0, 0))
    for y in range(8, 24):
        base.putpixel((0, y), (0, 0, 0, 0))
        base.putpixel((1, y), (0, 0, 0, 0))
        base.putpixel((30, y), (0, 0, 0, 0))
        base.putpixel((31, y), (0, 0, 0, 0))

    # Esquinas ornamentadas (escuadras metalicas/cristal con bisel claro)
    corners = [(0, 0, 1, 1), (31, 0, -1, 1), (0, 31, 1, -1), (31, 31, -1, -1)]
    for cx, cy, sx, sy in corners:
        for k in range(8):
            base.putpixel((cx + sx * k, cy), hx(dark) + (255,))
            base.putpixel((cx, cy + sy * k), hx(dark) + (255,))
        for k in range(1, 7):
            base.putpixel((cx + sx * k, cy + sy * 1), hx(mid) + (255,))
            base.putpixel((cx + sx * 1, cy + sy * k), hx(mid) + (255,))
        for k in range(1, 4):
            base.putpixel((cx + sx * k, cy + sy * 2), hx(hi) + (255,))
            base.putpixel((cx + sx * 2, cy + sy * k), hx(hi) + (255,))
        # Remache brillante en cada esquina
        base.putpixel((cx + sx * 1, cy + sy * 1), hx(glint) + (255,))
        base.putpixel((cx + sx * 2, cy + sy * 2), hx(hi) + (255,))

    # Gema/emblema discreto en el centro superior
    d.polygon([(15, 0), (16, 0), (18, 2), (16, 4), (15, 4), (13, 2)], fill=mid, outline=dark)
    base.putpixel((15, 2), hx(glint) + (255,))
    base.putpixel((16, 2), hx(hi) + (255,))

    # Destellos de estrella para Oro y Diamante
    if crown_and_sparkles:
        spark_pts = [(5, 5), (26, 26), (26, 5)] if mid == '#38ccf0' else [(5, 5), (26, 26)]
        for px, py in spark_pts:
            base.putpixel((px, py), hx(glint) + (255,))
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                base.putpixel((px + dx, py + dy), hx(hi) + (255,))

    if size == 32:
        return base
    # Escala limpia 72x72 conservando bordes nitidos pixel-art
    scaled = base.resize((64, 64), Image.Resampling.NEAREST)
    out = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    out.paste(scaled, ((size - 64) // 2, (size - 64) // 2))
    return out


# ---------------------------------------------------------------------------
# 6 Canas de Pescar 3D (normal + lanzada/_cast) + Atril del Cronista 3D
# ---------------------------------------------------------------------------
def _rod_wand(iid, name, colors, cast=False):
    w = Wand(f'{iid}_cast' if cast else iid, name + (' (lanzada)' if cast else ''),
             {k: (hx(c), anim) for k, c, anim in colors},
             tilt=-20, tex_dir='item/items_expansion', tex_name=iid)
    w.refined_materials = True
    return w


def _build_rod(iid, name, style, cast=False):
    """Construye una cana de pescar 3D al nivel del Arsenal (normal o _cast)."""
    palettes = {
        't1_t2': [
            ('wood', '8a5c36', 's'), ('wood2', '634023', 's'), ('grip', 'd6c198', 's'),
            ('wrap', 'a5875a', 's'), ('metal', '8f98a8', 's'), ('metal2', '575f6e', 's'),
            ('reel', '7c5432', 's'), ('line', 'e0d4b8', 's'), ('hook', 'aeb8c6', 's'),
            ('accent', 'c9a66b', 's'),
        ],
        't3_t4': [
            ('wood', '523022', 's'), ('wood2', '381e15', 's'), ('grip', '78452a', 's'),
            ('wrap', 'b86b3a', 's'), ('metal', 'c87542', 's'), ('metal2', '7c4324', 's'),
            ('reel', 'a65d32', 's'), ('line', 'e0d2b4', 's'), ('hook', '9eb0c2', 's'),
            ('gem', '38e4ec', 'pulse'), ('glow', 'c2ffff', 'spark'),
        ],
        't5_t6': [
            ('wood', 'ebe4d0', 's'), ('wood2', 'c4bba4', 's'), ('grip', 'ddd4be', 's'),
            ('wrap', '9aa8b8', 's'), ('metal', '9cb0c4', 's'), ('metal2', '5f7085', 's'),
            ('reel', '7c94ab', 's'), ('line', 'd8e8ec', 's'), ('hook', '96b4cc', 's'),
            ('coral', '28c8d8', 'pulse'), ('coral2', '7af4ff', 'flow'), ('glow', 'e0ffff', 'spark'),
        ],
        't7_t8': [
            ('wood', '3a2468', 's'), ('wood2', '241546', 's'), ('grip', '4a2e7c', 's'),
            ('wrap', '2d1b54', 's'), ('metal', 'f0c44c', 's'), ('metal2', 'b28024', 's'),
            ('reel', '6a38a8', 's'), ('line', 'd68aff', 'flow'), ('hook', 'f0c44c', 's'),
            ('gem', 'c462ff', 'pulse'), ('glow', 'fff0ff', 'spark'), ('banner', '38226b', 's'),
        ],
        't9_t10': [
            ('wood', '1b285c', 's'), ('wood2', '121b40', 's'), ('grip', '243678', 's'),
            ('wrap', '182454', 's'), ('metal', 'f4c84c', 's'), ('metal2', 'b48024', 's'),
            ('reel', '1e3070', 's'), ('line', '46f2ff', 'flow'), ('hook', '9cb4c8', 's'),
            ('gem', '38ecff', 'pulse'), ('glow', 'dcffff', 'spark'), ('star', 'ffea88', 'spark'),
        ],
        'lava': [
            ('wood', '2b222c', 's'), ('wood2', '18121a', 's'), ('grip', '5c3424', 's'),
            ('wrap', '381e18', 's'), ('metal', '4a3e48', 's'), ('metal2', 'a6582c', 's'),
            ('reel', '3a2a28', 's'), ('line', 'ff7a1c', 'flicker'), ('hook', 'ffaa28', 'flicker'),
            ('gem', 'ff5514', 'flicker'), ('glow', 'ffe878', 'spark'),
        ],
    }
    w = _rod_wand(iid, name, palettes[style], cast=cast)

    # 1. Empunadura con vendas y pomo biselado
    wrapped_grip(w, -6.5, 1.5, 'grip', 'wrap', 'metal', 1.85)
    ferrule(w, -7.0, 'metal2', 2.4, 0.7)
    if style in ('t5_t6', 't7_t8', 't9_t10'):
        w.gem((8.0, -7.8, 8.0), 1.0, 'gem' if 'gem' in w.palette else 'coral', 13)
    ferrule(w, 2.0, 'metal', 2.55, 0.65)

    # 2. Carrete octogonal detallado con nucleo/emblema y manivela
    rc = (10.3, 3.8, 8.0)
    w.cen(rc, (3.2, 3.2, 2.9), 'reel')
    w.cen(rc, (2.8, 2.8, 3.3), 'metal', ('z', 45))
    w.cen(rc, (2.2, 2.2, 3.55), 'metal2')
    if style in ('t3_t4', 't5_t6', 't7_t8', 't9_t10', 'lava'):
        hub_mat = 'coral2' if style == 't5_t6' else 'gem'
        w.cen(rc, (1.35, 1.35, 3.8), hub_mat, ('z', 45), 14)
        w.cen(rc, (0.65, 0.65, 3.95), 'glow', ('z', 45), 15)
        if style in ('t7_t8', 't9_t10'):
            # Estrella de 4 puntas en el costado del carrete
            w.cen(rc, (0.4, 2.1, 3.9), 'glow', None, 15)
            w.cen(rc, (2.1, 0.4, 3.9), 'glow', None, 15)
    else:
        w.cen(rc, (1.1, 1.1, 3.7), 'accent', ('z', 45))
    # Manivela del carrete (gira al lanzar)
    crank_y = 1.6 if not cast else 5.8
    w.box((10.0, min(crank_y, 3.8), 9.55), (10.6, max(crank_y, 3.8), 10.0), 'metal')
    w.box((9.8, crank_y - 0.35, 9.65), (10.8, crank_y + 0.35, 10.9), 'metal2')

    # 3. Vara escalonada inclinada suavemente hacia +x (mas fina hacia la punta)
    rod_segs = [
        (90, 5.2, 1.85), (90, 5.0, 1.65), (67.5, 5.0, 1.45),
        (67.5, 4.8, 1.25), (67.5, 4.4, 1.05), (45, 3.6, 0.9),
    ]
    p = (8.0, 2.2)
    guide_pts = []
    for k, (ang, ln, wd) in enumerate(rod_segs):
        col = 'wood' if k % 2 == 0 else 'wood2'
        q = w.seg(p, ang, ln, wd, col, (8 - wd / 2, 8 + wd / 2))
        # Collar / pasahilo metalico en cada tramo
        w.cen((q[0], q[1], 8.0), (wd + 0.55, 0.6, wd + 0.55), 'metal' if k % 2 == 0 else 'metal2')
        guide_pts.append(q)
        # Grietas de magma en la cana de lava
        if style == 'lava' and k < 5:
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            w.cen((mx, my, 8.0), (0.65, 1.35, wd + 0.25), 'gem', ('z', 22.5 if k % 2 else -22.5), 14)
        p = q
    tip = p

    # 4. Detalles unicos por tier (siguiendo exactamente equipo-pesca-exploracion.png)
    if style == 't3_t4':
        # Gema turquesa en rombo de cobre a mitad de la vara
        gx, gy = guide_pts[1]
        w.cen((gx, gy, 8.0), (2.2, 2.2, 2.1), 'metal', ('z', 45))
        w.gem((gx, gy, 8.0), 1.35, 'gem', 14)
    elif style == 't5_t6':
        # Ramitas de coral cian brotando del lomo de la cana de hueso
        for (cx, cy, h1, h2) in ((guide_pts[0][0] - 0.6, guide_pts[0][1] + 0.8, 2.8, 1.6),
                                 (guide_pts[1][0] - 0.5, guide_pts[1][1] + 0.5, 3.4, 2.0)):
            p1 = w.seg((cx, cy), 135, h1, 0.62, 'coral', (7.65, 8.35), 11)
            w.seg(p1, 90, h2, 0.5, 'coral2', (7.72, 8.28), 13)
            w.seg(p1, 157.5, h2 * 0.85, 0.45, 'coral2', (7.72, 8.28), 13)
    elif style == 't7_t8':
        # Rombo dorado + banderin purpura/oro con estrella colgando de la vara
        gx, gy = guide_pts[2]
        w.cen((gx, gy, 8.0), (2.2, 2.2, 2.0), 'metal', ('z', 45))
        w.gem((gx, gy, 8.0), 1.25, 'gem', 14)
        bx, by = guide_pts[3]
        w.box((bx - 0.75, by - 4.4, 7.82), (bx + 0.75, by - 0.3, 8.18), 'banner')
        w.box((bx - 0.85, by - 4.4, 7.78), (bx - 0.65, by - 0.3, 8.22), 'metal')
        w.box((bx + 0.65, by - 4.4, 7.78), (bx + 0.85, by - 0.3, 8.22), 'metal')
        w.cen((bx, by - 2.3, 8.0), (0.6, 0.6, 0.44), 'glow', ('z', 45), 14)
    elif style == 't9_t10':
        # Corona de cristales cian en la punta + 2 cubitos astrales flotando!
        for ang, ln, wd in ((67.5, 3.4, 1.15), (45, 3.8, 1.25), (22.5, 2.8, 0.95), (90, 2.5, 0.9)):
            w.seg(tip, ang, ln, wd, 'gem', (7.45, 8.55), 14)
            w.seg(tip, ang, ln * 0.65, wd * 0.48, 'glow', (7.7, 8.3), 15)
        for sx, sy, sz in ((13.5, 11.2, 8.3), (15.4, 8.8, 7.7)):
            w.cen((sx, sy, sz), (1.35, 1.35, 1.35), 'gem', ('y', 45), 14)
            w.cen((sx, sy, sz), (0.7, 0.7, 0.7), 'glow', ('z', 45), 15)
        # Estrellitas doradas incrustadas en la vara
        for gp in guide_pts[1:4]:
            w.cen((gp[0], gp[1], 8.95), (0.55, 0.55, 0.2), 'star', ('z', 45), 13)
            w.cen((gp[0], gp[1], 7.05), (0.55, 0.55, 0.2), 'star', ('z', 45), 13)

    # 5. Linea y anzuelo (solo en estado normal; en _cast la linea queda tensa saliendo de la punta)
    line_glow = 14 if style in ('t7_t8', 't9_t10', 'lava') else 0
    if not cast:
        # Linea colgando en arcos suaves entre pasahilos
        for a_pt, b_pt in zip(guide_pts[1:-1], guide_pts[2:]):
            mid = ((a_pt[0] + b_pt[0]) / 2 + 0.9, (a_pt[1] + b_pt[1]) / 2 - 1.1)
            for p0, p1 in ((a_pt, mid), (mid, b_pt)):
                dx, dy = p1[0] - p0[0], p1[1] - p0[1]
                ang = round(math.degrees(math.atan2(dy, dx)) / 22.5) * 22.5
                w.seg(p0, ang, math.hypot(dx, dy), 0.34, 'line', (7.83, 8.17), line_glow)
        # Linea vertical desde la punta hasta el anzuelo
        hx0, hy0 = tip[0] + 0.3, tip[1] - 9.8
        w.box((hx0 - 0.18, hy0 + 0.6, 7.82), (hx0 + 0.18, tip[1], 8.18), 'line', None, line_glow)
        # Anzuelo curvo + joya/peso
        if style in ('t3_t4', 't5_t6', 't7_t8', 't9_t10', 'lava'):
            w.gem((hx0, hy0 + 0.6, 8.0), 1.05, 'coral2' if style == 't5_t6' else 'gem', 14)
        else:
            w.cen((hx0, hy0 + 0.6, 8.0), (0.8, 0.8, 0.8), 'metal')
        hook_glow = 15 if style == 'lava' else 0
        w.box((hx0 - 0.32, hy0 - 2.0, 7.68), (hx0 + 0.32, hy0 + 0.2, 8.32), 'hook', None, hook_glow)
        w.box((hx0 - 1.7, hy0 - 2.35, 7.68), (hx0 + 0.32, hy0 - 1.7, 8.32), 'hook', None, hook_glow)
        w.box((hx0 - 1.85, hy0 - 1.9, 7.72), (hx0 - 1.25, hy0 - 0.6, 8.28), 'hook', None, hook_glow)
        if style == 'lava':
            for ex, ey in ((hx0 - 2.2, hy0 + 0.5), (hx0 + 1.2, hy0 - 0.8), (hx0 - 0.6, hy0 - 3.0)):
                w.cen((ex, ey, 8.0), (0.45, 0.45, 0.45), 'glow', ('z', 45), 15)
    else:
        # Estado lanzada (_cast): linea tensa corta saliendo de la punta hacia adelante
        w.seg(tip, 22.5, 2.2, 0.28, 'line', (7.86, 8.14), line_glow)
    return w


RODS_SPEC = [
    ('cana_t1_t2', 'Caña de Madera (T1-T2)', 't1_t2'),
    ('cana_t3_t4', 'Caña de Cobre (T3-T4)', 't3_t4'),
    ('cana_t5_t6', 'Caña de Coral (T5-T6)', 't5_t6'),
    ('cana_t7_t8', 'Caña Estelar (T7-T8)', 't7_t8'),
    ('cana_t9_t10', 'Caña Astral (T9-T10)', 't9_t10'),
    ('cana_lava', 'Caña de Lava', 'lava'),
]


def build_atril_cronista_3d():
    """Atril del Cronista 3D decorativo (para colocar como bloque/ItemDisplay en E10)."""
    w = Wand('atril_cronista_display', 'Atril del Cronista (3D)', {
        'wood': (hx('663e24'), 's'), 'wood2': (hx('452716'), 's'), 'wood_hi': (hx('8c5834'), 's'),
        'gold': (hx('f0c248'), 's'), 'gold2': (hx('b48024'), 's'),
        'page': (hx('32a8f0'), 'pulse'), 'page2': (hx('98ecff'), 'flow'),
        'star': (hx('ffffff'), 'spark'), 'navy': (hx('1d2e68'), 's'),
    }, tilt=-32, tex_dir='item/items_expansion', tex_name='atril_cronista_display')
    w.refined_materials = True
    # Base escalonada con punteras doradas
    w.box((2.0, 0.0, 2.0), (14.0, 2.2, 14.0), 'wood2')
    w.box((3.0, 2.2, 3.0), (13.0, 3.4, 13.0), 'wood')
    for x in (2.2, 13.8):
        for z in (2.2, 13.8):
            w.cen((x, 1.2, z), (1.8, 2.4, 1.8), 'gold')
    # Pedestal central con estrella dorada en el frente
    w.box((4.4, 3.4, 4.4), (11.6, 11.4, 11.6), 'wood')
    w.box((4.0, 10.6, 4.0), (12.0, 11.8, 12.0), 'gold2')
    w.cen((8.0, 7.2, 4.25), (2.2, 2.2, 0.35), 'gold', ('z', 45), 11)
    w.cen((8.0, 7.2, 4.15), (0.9, 2.6, 0.3), 'star', None, 13)
    w.cen((8.0, 7.2, 4.15), (2.6, 0.9, 0.3), 'star', None, 13)
    # Tablero inclinado -22.5 grados hacia el frente (-Z) para lucir la tabla astral
    org = (8.0, 12.6, 8.0)
    w.box((1.4, 11.8, 2.0), (14.6, 13.2, 14.0), 'wood_hi', ('x', -22.5, org))
    w.box((1.2, 12.0, 1.8), (14.8, 13.4, 3.0), 'gold', ('x', -22.5, org))
    w.box((1.2, 12.0, 13.0), (14.8, 13.4, 14.2), 'gold', ('x', -22.5, org))
    # Tabla/grimorio astral azul brillante sobre el atril
    w.box((2.8, 13.2, 3.4), (13.2, 14.0, 12.6), 'navy', ('x', -22.5, org))
    w.box((3.4, 13.8, 4.0), (12.6, 14.2, 12.0), 'page', ('x', -22.5, org), 13)
    w.box((7.5, 14.1, 4.8), (8.5, 14.4, 11.2), 'page2', ('x', -22.5, org), 15)
    w.box((4.8, 14.1, 7.5), (11.2, 14.4, 8.5), 'page2', ('x', -22.5, org), 15)
    w.cen((8.0, 14.3, 8.0), (2.2, 0.4, 2.2), 'star', ('x', -22.5, org), 15)
    return w


def fishing_rods():
    """Devuelve lista de tuplas (rod_normal, rod_cast)."""
    return [(_build_rod(iid, name, style, False), _build_rod(iid, name, style, True))
            for iid, name, style in RODS_SPEC]


def _png(im):
    buf = io.BytesIO()
    im.save(buf, 'PNG')
    return buf.getvalue()


def _rod_display(w):
    """Ajuste de mano especifico para canas de pescar (apuntan hacia adelante y arriba)."""
    d = v.display(w)
    d['thirdperson_righthand'] = {'rotation': [0, -90, 22], 'translation': [0, 3.5, 1.2], 'scale': [0.85, 0.85, 0.85]}
    d['thirdperson_lefthand'] = {'rotation': [0, 90, -22], 'translation': [0, 3.5, 1.2], 'scale': [0.85, 0.85, 0.85]}
    d['firstperson_righthand'] = {'rotation': [0, -90, 14], 'translation': [1.2, 3.2, 1.2], 'scale': [0.66, 0.66, 0.66]}
    d['firstperson_lefthand'] = {'rotation': [0, 90, -14], 'translation': [1.2, 3.2, 1.2], 'scale': [0.66, 0.66, 0.66]}
    return d


def assets():
    """Devuelve {ruta_en_pack: bytes} para sumar a build_pack.py SIN tocar items existentes."""
    files = {}

    # 1. 6 Canas de pescar 3D (normal + cast + item condition minecraft:fishing_rod/cast)
    rod_pairs = fishing_rods()
    all_rod_models = [m for pair in rod_pairs for m in pair]
    problems = v.check(all_rod_models)
    if problems:
        raise ValueError('Problemas en canas 3D: ' + '; '.join(problems))
    for normal, cast in rod_pairs:
        tex_im, frames = v.texture(normal)
        files[f'assets/astral/textures/item/items_expansion/{normal.iid}.png'] = _png(tex_im)
        if frames > 1:
            files[f'assets/astral/textures/item/items_expansion/{normal.iid}.png.mcmeta'] = json.dumps(
                {'animation': {'frametime': v.FRAMETIME, 'interpolate': True}}, indent=1
            ).encode()
        for m in (normal, cast):
            mj = v.model_json(m)
            mj['display'] = _rod_display(m)
            files[f'assets/astral/models/item/items_expansion/{m.iid}.json'] = json.dumps(mj, indent=1).encode()
        files[f'assets/astral/items/items_expansion/{normal.iid}.json'] = json.dumps({
            'model': {
                'type': 'minecraft:condition',
                'property': 'minecraft:fishing_rod/cast',
                'on_false': {'type': 'minecraft:model', 'model': f'astral:item/items_expansion/{normal.iid}'},
                'on_true': {'type': 'minecraft:model', 'model': f'astral:item/items_expansion/{cast.iid}'},
            }
        }, indent=1).encode()

    # 2. Atril del Cronista 3D decorativo
    atril = build_atril_cronista_3d()
    atril_probs = v.check([atril])
    if atril_probs:
        raise ValueError('Problemas en atril 3D: ' + '; '.join(atril_probs))
    atex, aframes = v.texture(atril)
    files['assets/astral/textures/item/items_expansion/atril_cronista_display.png'] = _png(atex)
    if aframes > 1:
        files['assets/astral/textures/item/items_expansion/atril_cronista_display.png.mcmeta'] = json.dumps(
            {'animation': {'frametime': v.FRAMETIME, 'interpolate': True}}, indent=1
        ).encode()
    amj = v.model_json(atril)
    amj['display']['fixed'] = {'rotation': [0, 0, 0], 'translation': [0, 0, 0], 'scale': [1.0, 1.0, 1.0]}
    files['assets/astral/models/item/items_expansion/atril_cronista_display.json'] = json.dumps(amj, indent=1).encode()
    files['assets/astral/items/items_expansion/atril_cronista_display.json'] = json.dumps(
        {'model': {'type': 'minecraft:model', 'model': 'astral:item/items_expansion/atril_cronista_display'}}, indent=1
    ).encode()

    # 3. 38 Iconos de items (textura 32x32 de item + icono 72x72 de menu)
    for atlas_name, col, row, iid, _, _, _ in ITEM_ICONS:
        ic32 = slice_icon(atlas_name, col, row, 32)
        ic72 = slice_icon(atlas_name, col, row, 72)
        files[f'assets/astral/textures/item/items_expansion/{iid}.png'] = _png(ic32)
        files[f'assets/astral/models/item/items_expansion/{iid}.json'] = json.dumps(
            {'parent': 'minecraft:item/generated', 'textures': {'layer0': f'astral:item/items_expansion/{iid}'}}, indent=1
        ).encode()
        files[f'assets/astral/items/items_expansion/{iid}.json'] = json.dumps(
            {'model': {'type': 'minecraft:model', 'model': f'astral:item/items_expansion/{iid}'}}, indent=1
        ).encode()
        # Version 72x72 para menus
        files[f'assets/astral/textures/item/items_expansion/menu/{iid}.png'] = _png(ic72)
        files[f'assets/astral/models/item/items_expansion/menu/{iid}.json'] = json.dumps(
            {'parent': 'minecraft:item/generated', 'textures': {'layer0': f'astral:item/items_expansion/menu/{iid}'}}, indent=1
        ).encode()
        files[f'assets/astral/items/items_expansion/menu/{iid}.json'] = json.dumps(
            {'model': {'type': 'minecraft:model', 'model': f'astral:item/items_expansion/menu/{iid}'}}, indent=1
        ).encode()

    # 4. 4 Overlays de calidad para peces trofeo (Bronce/Plata/Oro/Diamante) en 32x32 y 72x72
    for oid, _, dark, mid, hi, glint, spk in QUALITY_OVERLAYS:
        ov32 = make_quality_overlay(dark, mid, hi, glint, spk, 32)
        ov72 = make_quality_overlay(dark, mid, hi, glint, spk, 72)
        files[f'assets/astral/textures/item/items_expansion/{oid}.png'] = _png(ov32)
        files[f'assets/astral/models/item/items_expansion/{oid}.json'] = json.dumps(
            {'parent': 'minecraft:item/generated', 'textures': {'layer0': f'astral:item/items_expansion/{oid}'}}, indent=1
        ).encode()
        files[f'assets/astral/items/items_expansion/{oid}.json'] = json.dumps(
            {'model': {'type': 'minecraft:model', 'model': f'astral:item/items_expansion/{oid}'}}, indent=1
        ).encode()
        files[f'assets/astral/textures/item/items_expansion/menu/{oid}.png'] = _png(ov72)
        files[f'assets/astral/models/item/items_expansion/menu/{oid}.json'] = json.dumps(
            {'parent': 'minecraft:item/generated', 'textures': {'layer0': f'astral:item/items_expansion/menu/{oid}'}}, indent=1
        ).encode()
        files[f'assets/astral/items/items_expansion/menu/{oid}.json'] = json.dumps(
            {'model': {'type': 'minecraft:model', 'model': f'astral:item/items_expansion/menu/{oid}'}}, indent=1
        ).encode()

    # 5. 17 Iconos exclusivos de menu (72x72, sin textura 32x32 de item)
    for atlas_name, col, row, iid, _, _, _ in MENU_ICONS:
        ic72 = slice_icon(atlas_name, col, row, 72)
        files[f'assets/astral/textures/item/items_expansion/menu/{iid}.png'] = _png(ic72)
        files[f'assets/astral/models/item/items_expansion/menu/{iid}.json'] = json.dumps(
            {'parent': 'minecraft:item/generated', 'textures': {'layer0': f'astral:item/items_expansion/menu/{iid}'}}, indent=1
        ).encode()
        files[f'assets/astral/items/items_expansion/menu/{iid}.json'] = json.dumps(
            {'model': {'type': 'minecraft:model', 'model': f'astral:item/items_expansion/menu/{iid}'}}, indent=1
        ).encode()

    return files


def write_manifest():
    """Genera pack-source/items_expansion/manifiesto.json para que Codex conecte E4/E5/E7/E8/E9/E10."""
    entries = []
    # 6 canas nuevas 3D
    for iid, name, _ in RODS_SPEC:
        entries.append({
            'id': iid,
            'nombre': name,
            'tipo': '3d',
            'categoria': 'canas_pesca',
            'origen': 'items_expansion',
            'item_model': f'astral:items_expansion/{iid}',
            'modelo': f'assets/astral/models/item/items_expansion/{iid}.json',
            'modelo_cast': f'assets/astral/models/item/items_expansion/{iid}_cast.json',
            'textura': f'assets/astral/textures/item/items_expansion/{iid}.png',
            'tanda': 'E5',
        })
    # 7 armas 3D rehechas en E7 (conservan IDs de E7!)
    e7_meta = [
        ('aguijon_colmena', 'Colmillo de la Colmena', 'E4/E7'),
        ('colmillo_eclipse', 'Garra del Eclipse', 'E4/E7'),
        ('martillo_brasas', 'Brasa Eterna', 'E4/E7'),
        ('daga_vacio', 'Fragmento del Vacío', 'E4/E7'),
        ('arpon_abisal', 'Arpón Astral', 'E5/E7'),
        ('cana_batalla', 'Caña de Batalla', 'E5/E7'),
        ('brujula_astral', 'Brújula Astral', 'E7/E10'),
    ]
    for iid, name, tanda in e7_meta:
        entries.append({
            'id': iid,
            'nombre': name,
            'tipo': '3d',
            'categoria': 'armas_especiales',
            'origen': 'e7',
            'item_model': f'astral:e7/{iid}',
            'modelo': f'assets/astral/models/item/e7/{iid}.json',
            'textura': f'assets/astral/textures/item/e7_armas/{iid}.png',
            'tanda': tanda,
        })
    # Atril 3D decorativo
    entries.append({
        'id': 'atril_cronista_display',
        'nombre': 'Atril del Cronista (bloque/display 3D)',
        'tipo': '3d_decorativo',
        'categoria': 'lore',
        'origen': 'items_expansion',
        'item_model': 'astral:items_expansion/atril_cronista_display',
        'modelo': 'assets/astral/models/item/items_expansion/atril_cronista_display.json',
        'textura': 'assets/astral/textures/item/items_expansion/atril_cronista_display.png',
        'tanda': 'E10',
    })
    # 38 iconos de items
    for _, _, _, iid, name, tanda, cat in ITEM_ICONS:
        entries.append({
            'id': iid,
            'nombre': name,
            'tipo': 'icono',
            'categoria': cat,
            'origen': 'items_expansion',
            'item_model': f'astral:items_expansion/{iid}',
            'item_model_menu': f'astral:items_expansion/menu/{iid}',
            'modelo': f'assets/astral/models/item/items_expansion/{iid}.json',
            'textura': f'assets/astral/textures/item/items_expansion/{iid}.png',
            'icono_menu': f'assets/astral/textures/item/items_expansion/menu/{iid}.png',
            'tanda': tanda,
        })
    # 4 overlays de calidad
    for oid, name, *_ in QUALITY_OVERLAYS:
        entries.append({
            'id': oid,
            'nombre': name,
            'tipo': 'overlay',
            'categoria': 'peces_trofeo_calidad',
            'origen': 'items_expansion',
            'item_model': f'astral:items_expansion/{oid}',
            'item_model_menu': f'astral:items_expansion/menu/{oid}',
            'textura': f'assets/astral/textures/item/items_expansion/{oid}.png',
            'icono_menu': f'assets/astral/textures/item/items_expansion/menu/{oid}.png',
            'uso': 'Aplicar como layer1 sobre cualquier pez trofeo (layer0) en modelo item/generated.',
            'tanda': 'E5',
        })
    # 17 iconos exclusivos de menu
    for _, _, _, iid, name, tanda, cat in MENU_ICONS:
        entries.append({
            'id': iid,
            'nombre': name,
            'tipo': 'menu',
            'categoria': cat,
            'origen': 'items_expansion',
            'item_model': f'astral:items_expansion/menu/{iid}',
            'modelo': f'assets/astral/models/item/items_expansion/menu/{iid}.json',
            'icono_menu': f'assets/astral/textures/item/items_expansion/menu/{iid}.png',
            'tanda': tanda,
        })

    manifest = {
        'version': 1,
        'descripcion': 'Arte de items e iconos de la Expansion 12/2026 (E4/E5/E7/E8/E9/E10). Solo arte, sin sistemas.',
        'resumen': {
            'objetos_3d_expansion': len(RODS_SPEC),
            'objetos_3d_e7_rehechos': len(e7_meta),
            'decorativos_3d': 1,
            'iconos_items': len(ITEM_ICONS),
            'overlays_calidad': len(QUALITY_OVERLAYS),
            'iconos_menu': len(MENU_ICONS),
            'total_entradas': len(entries),
        },
        'items': entries,
    }
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return manifest


# ---------------------------------------------------------------------------
# Previews solicitadas
# ---------------------------------------------------------------------------
def _font(size, bold=False):
    for p in (
        'C:/Windows/Fonts/seguisb.ttf' if bold else 'C:/Windows/Fonts/segoeui.ttf',
        'C:/Windows/Fonts/arialbd.ttf' if bold else 'C:/Windows/Fonts/arial.ttf',
    ):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _save_atomic(im, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp.png')
    im.convert('RGB').save(tmp)
    tmp.replace(path)


def render_previews():
    from accesorios_arte import e7_weapons, WEAPON_DISPLAY_NAMES
    from weapon_showcase import render as render3d
    from espadas3d import espada_coloso
    from lanzas3d import astral as lanza_astral

    f_title = _font(22, True)
    f_sub = _font(15, True)
    f_lbl = _font(12, False)
    f_sm = _font(10, False)

    rod_pairs = fishing_rods()
    e7_ws = e7_weapons()
    atril = build_atril_cronista_3d()
    arsenal_ref = [espada_coloso(), v.astral(), lanza_astral()]

    # -----------------------------------------------------------------------
    # 1. build/previews/items-expansion-3d.png
    # Los 13 objetos 3D (en mano/3D y vista diagonal de inventario) + 3 armas actuales del Arsenal
    # -----------------------------------------------------------------------
    cols = 4
    cw, ch = 360, 310
    all_13 = [(n, n.name, c) for n, c in rod_pairs] + [(w, WEAPON_DISPLAY_NAMES.get(w.iid, w.name), None) for w in e7_ws]
    rows_13 = math.ceil(len(all_13) / cols)
    W3 = cols * cw + 40
    H3 = 90 + rows_13 * ch + 340
    im3 = Image.new('RGBA', (W3, H3), '#101622')
    d3 = ImageDraw.Draw(im3)
    d3.text((22, 16), 'EXPANSION 12/2026 — 13 OBJETOS 3D (EN MANO / INVENTARIO) + COMPARACION CON EL ARSENAL', font=f_title, fill='#f5d996')
    d3.text((22, 48), 'Izquierda de cada tarjeta: vista 3D en mano · Derecha: vista diagonal de inventario/suelo (y miniatura lanzada en canas)', font=f_lbl, fill='#9cd6e6')

    for idx, (w, label, cast_w) in enumerate(all_13):
        r, c = divmod(idx, cols)
        x = 20 + c * cw
        y = 82 + r * ch
        d3.rounded_rectangle((x + 6, y + 4, x + cw - 6, y + ch - 8), radius=10, fill='#172033', outline='#364563')
        # Vista 3D en mano (izq)
        hand_ren = render3d(w, (195, 240), yaw=-26, pitch=-10)
        im3.alpha_composite(hand_ren, (x + 12, y + 10))
        # Vista diagonal de inventario (der-arriba)
        inv_ren = render3d(w, (124, 124), yaw=-40, pitch=-18)
        d3.rounded_rectangle((x + 216, y + 16, x + 344, y + 144), radius=6, fill='#232a3d', outline='#576582')
        im3.alpha_composite(inv_ren, (x + 218, y + 18))
        d3.text((x + 280, y + 150), 'Inventario', anchor='mm', font=f_sm, fill='#9eb0c8')
        # Miniatura cast (si es cana) o perfil lateral
        if cast_w is not None:
            cast_ren = render3d(cast_w, (112, 92), yaw=-26, pitch=-10)
            d3.rounded_rectangle((x + 220, y + 162, x + 340, y + 256), radius=6, fill='#1c2436', outline='#465470')
            im3.alpha_composite(cast_ren, (x + 224, y + 164))
            d3.text((x + 280, y + 263), 'Lanzada (_cast)', anchor='mm', font=f_sm, fill='#7fe0f0')
        else:
            side_ren = render3d(w, (112, 92), yaw=42, pitch=-6)
            d3.rounded_rectangle((x + 220, y + 162, x + 340, y + 256), radius=6, fill='#1c2436', outline='#465470')
            im3.alpha_composite(side_ren, (x + 224, y + 164))
            d3.text((x + 280, y + 263), 'Angulo 3/4', anchor='mm', font=f_sm, fill='#a8b5cc')
        d3.text((x + cw // 2, y + ch - 26), f'{label}  ({w.iid} · {len(w.els)} pzas)', anchor='mm', font=f_lbl, fill='#f3e3ba')

    # Fila inferior: Atril 3D + 3 armas actuales del Arsenal para comparar calidad lado a lado
    ay = 82 + rows_13 * ch + 14
    d3.line((20, ay - 6, W3 - 20, ay - 6), fill='#3a4a68', width=2)
    d3.text((22, ay), 'ATRIL 3D DECORATIVO (E10) + REFERENCIA DIRECTA CON 3 ARMAS ACTUALES DEL ARSENAL', font=f_sub, fill='#f5b082')
    bottom_items = [(atril, 'Atril del Cronista (3D E10)', '#4f7a5c')] + [
        (aw, f'Arsenal actual: {aw.name}', '#7a623c') for aw in arsenal_ref
    ]
    for c, (bw, blbl, bcol) in enumerate(bottom_items):
        x = 20 + c * cw
        y = ay + 28
        d3.rounded_rectangle((x + 6, y, x + cw - 6, y + 280), radius=10, fill='#1a2234', outline=bcol, width=2)
        ren = render3d(bw, (240, 232), yaw=-28, pitch=-32 if bw is atril else -10)
        im3.alpha_composite(ren, (x + (cw - 240) // 2, y + 10))
        d3.text((x + cw // 2, y + 258), f'{blbl} ({len(bw.els)} pzas)', anchor='mm', font=f_lbl, fill='#f5e4bc')

    _save_atomic(im3, PREV_DIR / 'items-expansion-3d.png')

    # -----------------------------------------------------------------------
    # 2. build/previews/items-expansion-iconos.png
    # Todos los iconos en grilla: tamano real + x4 (32->128 para items; 72->128 + 32px para menu)
    # -----------------------------------------------------------------------
    cols_ic = 8
    icw, ich = 192, 186
    # Lista completa: 38 items + 4 overlays (con pez ejemplo) + 17 menu icons = 59
    all_ic = []
    for atlas_name, col, row, iid, name, tanda, cat in ITEM_ICONS:
        all_ic.append((iid, name, tanda, slice_icon(atlas_name, col, row, 32), slice_icon(atlas_name, col, row, 72), 'item'))
    sample_fish32 = slice_icon('peces_trofeo.png', 1, 0, 32)
    sample_fish72 = slice_icon('peces_trofeo.png', 1, 0, 72)
    for oid, name, dark, mid, hi, glint, spk in QUALITY_OVERLAYS:
        ov32 = make_quality_overlay(dark, mid, hi, glint, spk, 32)
        ov72 = make_quality_overlay(dark, mid, hi, glint, spk, 72)
        comp32 = sample_fish32.copy(); comp32.alpha_composite(ov32)
        comp72 = sample_fish72.copy(); comp72.alpha_composite(ov72)
        all_ic.append((oid, name + ' (ejemplo)', 'E5', comp32, comp72, 'overlay'))
    for atlas_name, col, row, iid, name, tanda, cat in MENU_ICONS:
        ic72 = slice_icon(atlas_name, col, row, 72)
        all_ic.append((iid, name, tanda, None, ic72, 'menu'))

    rows_ic = math.ceil(len(all_ic) / cols_ic)
    Wi = cols_ic * icw + 40
    Hi = 82 + rows_ic * ich + 20
    imi = Image.new('RGBA', (Wi, Hi), '#101622')
    di = ImageDraw.Draw(imi)
    di.text((22, 14), f'EXPANSION 12/2026 — {len(all_ic)} ICONOS (38 ITEMS + 4 OVERLAYS CALIDAD + 17 MENU)', font=f_title, fill='#f5d996')
    di.text((22, 46), 'Izquierda: ampliado x4 (128 px) · Derecha arriba: menu 72 px · Derecha abajo: tamano real item 32 px', font=f_lbl, fill='#9cd6e6')

    for idx, (iid, name, tanda, im32, im72, kind) in enumerate(all_ic):
        r, c = divmod(idx, cols_ic)
        x = 20 + c * icw
        y = 78 + r * ich
        outline_c = '#3b4a68' if kind == 'item' else ('#b89342' if kind == 'overlay' else '#5d4778')
        di.rounded_rectangle((x + 4, y + 4, x + icw - 4, y + ich - 6), radius=8, fill='#182133', outline=outline_c)
        # x4 zoomed (32x4=128 para items/overlays; 72->120 para menu)
        zoom = (im32.resize((120, 120), Image.Resampling.NEAREST) if im32 is not None
                else im72.resize((120, 120), Image.Resampling.NEAREST))
        imi.alpha_composite(zoom, (x + 10, y + 14))
        # Tamano real menu (48px thumb para que quepa o 72px si hay lugar) + tamano real 32px
        if im32 is not None:
            imi.alpha_composite(im72.resize((48, 48), Image.Resampling.LANCZOS), (x + 134, y + 18))
            di.rectangle((x + 141, y + 82, x + 175, y + 116), fill='#252c3f', outline='#566480')
            imi.alpha_composite(im32, (x + 142, y + 83))
            di.text((x + 158, y + 124), '32px', anchor='mm', font=f_sm, fill='#8fa2be')
        else:
            imi.alpha_composite(im72.resize((52, 52), Image.Resampling.LANCZOS), (x + 132, y + 44))
            di.text((x + 158, y + 108), '72px', anchor='mm', font=f_sm, fill='#c2a8e8')
        di.text((x + icw // 2, y + ich - 34), name[:22], anchor='mm', font=f_lbl, fill='#f2e2ba')
        di.text((x + icw // 2, y + ich - 18), f'{iid} · {tanda}', anchor='mm', font=f_sm, fill='#8ea0bc')

    _save_atomic(imi, PREV_DIR / 'items-expansion-iconos.png')

    # -----------------------------------------------------------------------
    # 3. build/previews/items-expansion-vs-ref.png
    # Lado a lado con las hojas de referencia del dueno
    # -----------------------------------------------------------------------
    Wv, Hv = 1600, 1860
    imv = Image.new('RGBA', (Wv, Hv), '#0f1420')
    dv = ImageDraw.Draw(imv)
    dv.text((24, 16), 'COMPARATIVA LADO A LADO: REFERENCIAS DEL DUENO vs ARTE FINAL GENERADO', font=f_title, fill='#f5d996')

    # Banda 1: Equipo de pesca y exploracion (3D: 6 canas + arpon + cana batalla + brujula)
    y1 = 56
    dv.text((24, y1), '1. EQUIPO DE PESCA Y EXPLORACION (9 MODELOS 3D)', font=f_sub, fill='#9cd6e6')
    ref_eq = ImageOps.contain(Image.open(REF_DIR / 'equipo-pesca-exploracion.png').convert('RGBA'), (750, 560), Image.Resampling.LANCZOS)
    dv.rounded_rectangle((24, y1 + 26, 784, y1 + 594), radius=8, fill='#161d2e', outline='#465470')
    imv.alpha_composite(ref_eq, (24 + (760 - ref_eq.width) // 2, y1 + 30))
    dv.rounded_rectangle((806, y1 + 26, 1576, y1 + 594), radius=8, fill='#161d2e', outline='#3d7a5a')
    eq_models = [n for n, _ in rod_pairs] + [w for w in e7_ws if w.iid in ('arpon_abisal', 'cana_batalla', 'brujula_astral')]
    for idx, m in enumerate(eq_models):
        rr, cc = divmod(idx, 3)
        rx = 824 + cc * 248
        ry = y1 + 38 + rr * 182
        ren = render3d(m, (220, 156), yaw=-26, pitch=-10)
        imv.alpha_composite(ren, (rx, ry))
        dv.text((rx + 110, ry + 164), WEAPON_DISPLAY_NAMES.get(m.iid, m.name), anchor='mm', font=f_sm, fill='#f0dfba')

    # Banda 2: Caza y Oceano (4 armas 3D + 12 peces + 4 trofeos + 6 drops marinos)
    y2 = 666
    dv.text((24, y2), '2. CAZA Y OCEANO (4 ARMAS 3D + 12 PECES TROFEO + 4 TROFEOS + 6 DROPS MARINOS)', font=f_sub, fill='#9cd6e6')
    ref_cz = ImageOps.contain(Image.open(REF_DIR / 'caza-y-oceano.png').convert('RGBA'), (750, 560), Image.Resampling.LANCZOS)
    dv.rounded_rectangle((24, y2 + 26, 784, y2 + 594), radius=8, fill='#161d2e', outline='#465470')
    imv.alpha_composite(ref_cz, (24 + (760 - ref_cz.width) // 2, y2 + 30))
    dv.rounded_rectangle((806, y2 + 26, 1576, y2 + 594), radius=8, fill='#161d2e', outline='#3d7a5a')
    hunt_ws = [w for w in e7_ws if w.iid in ('aguijon_colmena', 'colmillo_eclipse', 'martillo_brasas', 'daga_vacio')]
    for idx, w in enumerate(hunt_ws):
        ren = render3d(w, (175, 170), yaw=-26, pitch=-10)
        imv.alpha_composite(ren, (824 + idx * 185, y2 + 36))
        dv.text((912 + idx * 185, y2 + 214), WEAPON_DISPLAY_NAMES.get(w.iid, w.name), anchor='mm', font=f_sm, fill='#f0dfba')
    # 12 peces + 10 trofeos/marinos debajo
    cz_icons = [t for t in ITEM_ICONS if t[0] in ('peces_trofeo.png', 'trofeos_marinos.png')]
    for idx, (an, col, row, iid, name, _, _) in enumerate(cz_icons):
        rr, cc = divmod(idx, 8)
        ic = slice_icon(an, col, row, 72)
        imv.alpha_composite(ic, (824 + cc * 92, y2 + 234 + rr * 110))
        dv.text((860 + cc * 92, y2 + 314 + rr * 110), name[:13], anchor='mm', font=f_sm, fill='#c8d4e6')

    # Banda 3: Iconos nuevos (Cazas, Pesca, Modificadores con Curacion corregida, Notas, Clanes, Lore)
    y3 = 1274
    dv.text((24, y3), '3. ICONOS NUEVOS (CAZAS, PESCA, MODIFICADORES [CURACION CORREGIDA], NOTAS, CLANES, LORE)', font=f_sub, fill='#9cd6e6')
    ref_ic = ImageOps.contain(Image.open(REF_DIR / 'iconos-nuevos.png').convert('RGBA'), (750, 550), Image.Resampling.LANCZOS)
    dv.rounded_rectangle((24, y3 + 26, 784, y3 + 576), radius=8, fill='#161d2e', outline='#465470')
    imv.alpha_composite(ref_ic, (24 + (760 - ref_ic.width) // 2, y3 + 30))
    dv.rounded_rectangle((806, y3 + 26, 1576, y3 + 576), radius=8, fill='#161d2e', outline='#3d7a5a')
    ic_new = [t for t in ITEM_ICONS if t[0] == 'cazas_pesca.png'] + MENU_ICONS
    for idx, (an, col, row, iid, name, _, _) in enumerate(ic_new):
        rr, cc = divmod(idx, 7)
        ic = slice_icon(an, col, row, 72)
        imv.alpha_composite(ic, (826 + cc * 104, y3 + 38 + rr * 104))
        dv.text((862 + cc * 104, y3 + 116 + rr * 104), name[:14], anchor='mm', font=f_sm, fill='#c8d4e6')

    _save_atomic(imv, PREV_DIR / 'items-expansion-vs-ref.png')
    print('Previews generadas: items-expansion-3d.png, items-expansion-iconos.png, items-expansion-vs-ref.png')


if __name__ == '__main__':
    manifest = write_manifest()
    files = assets()
    render_previews()
    print(f'items_expansion OK: {len(files)} archivos de pack, {manifest["resumen"]["total_entradas"]} entradas en manifiesto')
