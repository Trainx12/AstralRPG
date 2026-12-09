# -*- coding: utf-8 -*-
"""Rediseño integral HD 2x de todas las ventanas de la Expansión + Menú Astral + Guía Astral (08/12/2026).

Procesa las 31 referencias activas del dueño (.local/coordination/ref-menus/*.webp) a fondos
pixel-exactos de cofre Minecraft 6 filas (448x560 a K=2, mosaicos <= 224x224 px):
- Deformación por tramos sobre la grilla exacta 9x6 (x=31+18*c, y=57+18*r en px de GUI).
- Limpieza de interiores de casilleros dinámicos (solo ítems/botones reales encima, cero íconos
  ni números falsos pegados al fondo), conservando marcos ilustrados, faroles, gemas, carteles
  y escenas decorativas estáticas (libro, mapa del atlas, caldero, caño alquímico, balanza, tablas).
- Panel de Inventario del jugador integrado con pilares laterales y borde inferior del propio marco.
- 11 fondos de Guía Astral estilo 21-guia-sets-ascender (uno por sistema de la Expansión).
- Íconos HD 72x72 nuevos (misma resolución y marco dorado que astral:menu/* actual) para Menú Astral
  y controles de UI compartidos (astral:ui_r/*).
- Fuentes dedicadas assets/astral/font/r_<ventana>.json (cero colisiones PUA) + proveedores
  minecraft:default en rango libre 0xF500..0xF5FF para las 11 páginas de Guía Astral.
- Previews comparativas lado a lado en build/previews/rediseno-<ventana>.png.
"""
import io
import json
import sys
import zipfile
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

REF_DIR = ROOT / '.local' / 'coordination' / 'ref-menus'
OUT_DIR = HERE / 'pack-source' / 'rediseno_menus'
PANELS_DIR = OUT_DIR / 'paneles'
MENU_ICONS_DIR = OUT_DIR / 'menu_icons'
UI_ICONS_DIR = OUT_DIR / 'ui_icons'
PREVIEW_DIR = ROOT / 'build' / 'previews'
DELTA_OUT = ROOT / 'build' / 'rediseno' / 'pack-delta.zip'

K = 2
W = 224
ROWS = 6
H = 57 + ROWS * 18 + 115  # 280 GUI px -> 560 px a 2x
FIN = 57 + ROWS * 18 - 1  # 164 GUI px

# Cadena de título estándar para TODAS las fuentes dedicadas assets/astral/font/r_<id>.json
# Usa 6 tiles <= 224x224 con START=\uf700, END=\uf701, ADV112=\uf702, tiles 0xF710..0xF715, rewinds 0xF718..0xF71D.
START = '\uf700'
END = '\uf701'
ADV112 = '\uf702'
TITLE_STD = (
    '\uf700'
    '\uf710\uf718\uf702\uf711\uf719'
    '\uf712\uf71a\uf702\uf713\uf71b'
    '\uf714\uf71c\uf702\uf715\uf71d'
    '\uf701'
)

# Bloque PUA libre verificado en FINAL-correcciones-1.zip (minecraft:default) para las 11 páginas de Guía Astral:
# 0xF500..0xF5AF (11 x 16) + controles 0xF5F0..0xF5F2
GUIA_START = '\uf5f0'
GUIA_END = '\uf5f1'
GUIA_ADV112 = '\uf5f2'

GUIA_SYSTEMS = (
    ('sets', 'Sets de Armadura', '20-sets-ascender.webp'),
    ('colecciones', 'Colecciones', '12-colecciones.webp'),
    ('arbol', 'Árbol Minero', '11-arbol-minero.webp'),
    ('cocina', 'Cocina y Alquimia', '14-cocina.webp'),
    ('accesorios', 'Accesorios', '09-accesorios-bolsa.webp'),
    ('cazas', 'Gremio de Cazadores', '25-gremio-cazadores-v2.webp'),
    ('pesca', 'Pesca Astral', '05-pesca.webp'),
    ('mazmods', 'Mazmorras Semanales', '07-mazmorras-semana.webp'),
    ('clanes', 'Clanes', '06-mi-clan.webp'),
    ('lore', 'Cronista y Ruinas', '02-libro-cronista.webp'),
    ('armaduras', 'Armaduras Especiales', '27-armaduras-especiales-v2.webp'),
)

# 29 ventanas de plugins (fuentes dedicadas astral:r_<id>) + menu_astral (menu_ui.py)
# Cada entrada: id -> dict(ref, inv_bar, inv_edge, slot_fill, slot_edge, keep_slots, mode, subtitle_patch, ...)
WINDOW_SPECS = {
    'libro_cronista': dict(
        ref='02-libro-cronista.webp',
        mode='cronista_book',
        grid=(108.0, 1428.0, 162.0, 926.0),
        inv_bar=(225, 206, 174), inv_edge=(112, 82, 54),
        slot_fill=(32, 24, 38), slot_edge=(106, 84, 118),
    ),
    'atlas_ruinas': dict(
        ref='03-atlas-ruinas.webp',
        mode='atlas_map',
        grid=(148.0, 1388.0, 166.0, 926.0),
        inv_bar=(214, 222, 226), inv_edge=(76, 110, 126),
        slot_fill=(28, 28, 36), slot_edge=(96, 102, 114),
    ),
    'pesca': dict(
        ref='05-pesca.webp',
        mode='clean_all',
        inv_bar=(202, 224, 232), inv_edge=(62, 112, 126),
        slot_fill=(26, 28, 36), slot_edge=(88, 102, 116),
    ),
    'mi_clan': dict(
        ref='06-mi-clan.webp',
        mode='clean_all',
        inv_bar=(214, 228, 206), inv_edge=(74, 112, 68),
        slot_fill=(28, 28, 34), slot_edge=(92, 98, 104),
        src_patches=[((685, 160, 888, 206), 'Tu Clan', (248, 232, 186))],
    ),
    'mazmorras_semana': dict(
        ref='07-mazmorras-semana.webp',
        mode='clean_all',
        inv_bar=(216, 204, 232), inv_edge=(104, 76, 136),
        slot_fill=(28, 22, 38), slot_edge=(98, 82, 122),
    ),
    'catalogo_accesorios': dict(
        ref='08-catalogo-accesorios.webp',
        mode='clean_all',
        inv_bar=(220, 206, 232), inv_edge=(108, 78, 132),
        slot_fill=(28, 22, 36), slot_edge=(98, 82, 116),
        src_patches=[((652, 132, 882, 178), 'Catálogo', (248, 234, 196))],
    ),
    'accesorios_bolsa': dict(
        ref='09-accesorios-bolsa.webp',
        mode='clean_all',
        inv_bar=(222, 208, 232), inv_edge=(112, 82, 134),
        slot_fill=(28, 23, 36), slot_edge=(98, 84, 116),
        src_patches=[((628, 158, 912, 204), 'Bolsa Astral', (248, 232, 190))],
    ),
    'clanes': dict(
        ref='10-clanes.webp',
        mode='clean_all',
        inv_bar=(214, 228, 206), inv_edge=(74, 112, 68),
        slot_fill=(28, 28, 34), slot_edge=(92, 98, 104),
    ),
    'arbol_minero': dict(
        ref='11-arbol-minero.webp',
        mode='arbol_tree',
        inv_bar=(210, 224, 232), inv_edge=(72, 106, 128),
        slot_fill=(25, 26, 36), slot_edge=(86, 94, 116),
        src_patches=[
            ((212, 82, 434, 138), 'Corazón', (246, 228, 186)),
            ((1188, 82, 1392, 138), 'Puntos', (246, 228, 186)),
        ],
    ),
    'colecciones': dict(
        ref='12-colecciones.webp',
        mode='clean_all',
        inv_bar=(212, 228, 214), inv_edge=(68, 116, 86),
        slot_fill=(27, 29, 36), slot_edge=(90, 98, 110),
    ),
    'bestiario': dict(
        ref='13-bestiario.webp',
        mode='clean_all',
        inv_bar=(228, 212, 192), inv_edge=(122, 86, 56),
        slot_fill=(30, 25, 32), slot_edge=(100, 86, 88),
        src_patches=[((622, 132, 914, 182), 'Registro', (248, 228, 184))],
    ),
    'cocina': dict(
        ref='14-cocina.webp',
        mode='cocina_pot',
        inv_bar=(234, 216, 190), inv_edge=(132, 84, 52),
        slot_fill=(32, 24, 30), slot_edge=(106, 84, 82),
    ),
    'alquimia': dict(
        ref='15-alquimia.webp',
        mode='alquimia_pipe',
        inv_bar=(214, 224, 210), inv_edge=(82, 118, 76),
        slot_fill=(28, 24, 34), slot_edge=(96, 88, 108),
    ),
    'drops_raros': dict(
        ref='16-drops-raros.webp',
        mode='clean_all',
        inv_bar=(220, 208, 234), inv_edge=(106, 80, 134),
        slot_fill=(26, 23, 34), slot_edge=(92, 84, 112),
        src_patches=[((604, 122, 932, 162), 'Tesoro Astral', (236, 218, 180))],
    ),
    'efectos_activos': dict(
        ref='17-efectos-activos.webp',
        mode='clean_all',
        inv_bar=(214, 224, 226), inv_edge=(80, 112, 118),
        slot_fill=(28, 25, 38), slot_edge=(96, 88, 118),
    ),
    'mascotas': dict(
        ref='18-mascotas.webp',
        mode='mascotas_crown',
        inv_bar=(206, 224, 238), inv_edge=(68, 108, 142),
        slot_fill=(26, 28, 38), slot_edge=(88, 98, 120),
    ),
    'armaduras_especiales': dict(
        ref='27-armaduras-especiales-v2.webp',
        mode='armaduras_v2',
        grid=(112.0, 1424.0, 156.0, 922.0),
        inv_bar=(220, 210, 236), inv_edge=(112, 84, 140),
        slot_fill=(25, 22, 34), slot_edge=(96, 86, 116),
    ),
    'sets_ascender': dict(
        ref='20-sets-ascender.webp',
        mode='sets_hub',
        grid=(186.0, 1350.0, 146.0, 920.0),
        inv_bar=(222, 206, 234), inv_edge=(114, 80, 134),
        slot_fill=(28, 23, 36), slot_edge=(100, 86, 118),
        src_patches=[
            ((430, 56, 1106, 134), 'Sets de Armadura', (252, 232, 176)),
        ],
    ),
    'mision_cronista': dict(
        ref='23-mision-cronista.webp',
        mode='mision_obs',
        inv_bar=(224, 212, 234), inv_edge=(106, 82, 132),
        slot_fill=(28, 24, 38), slot_edge=(98, 86, 118),
    ),
    'mejorar_accesorio': dict(
        ref='24-mejorar-accesorio.webp',
        mode='mejorar_acc',
        inv_bar=(222, 208, 234), inv_edge=(112, 80, 134),
        slot_fill=(28, 23, 36), slot_edge=(98, 84, 116),
    ),
    'gremio_cazadores': dict(
        ref='25-gremio-cazadores-v2.webp',
        mode='gremio_v2',
        inv_bar=(232, 214, 188), inv_edge=(132, 88, 52),
        slot_fill=(30, 25, 32), slot_edge=(102, 86, 88),
    ),
    'fabricar_pesca': dict(
        ref='26-fabricar-pesca.webp',
        mode='arrow_slot23',
        grid=(148.0, 1388.0, 152.0, 916.0),
        inv_bar=(204, 226, 232), inv_edge=(62, 114, 126),
        slot_fill=(26, 28, 36), slot_edge=(88, 102, 116),
    ),
    'decision_cronista': dict(
        ref='28-decision-cronista.webp',
        mode='decision_split',
        inv_bar=(220, 206, 234), inv_edge=(108, 78, 134),
        slot_fill=(28, 23, 38), slot_edge=(98, 84, 118),
    ),
    'contrato_caza': dict(
        ref='29-contrato-caza.webp',
        mode='clean_all',
        inv_bar=(232, 214, 188), inv_edge=(132, 88, 52),
        slot_fill=(30, 25, 32), slot_edge=(102, 86, 86),
    ),
    'banco_clan': dict(
        ref='30-banco-clan.webp',
        mode='banco_dividers',
        inv_bar=(214, 228, 206), inv_edge=(74, 114, 68),
        slot_fill=(28, 28, 34), slot_edge=(92, 100, 104),
        src_patches=[((578, 136, 956, 186), 'Tesoro del Clan', (248, 234, 180))],
    ),
    'crear_clan': dict(
        ref='31-crear-clan-invitar.webp',
        mode='clan_invitar',
        inv_bar=(214, 228, 206), inv_edge=(74, 114, 68),
        slot_fill=(28, 28, 34), slot_edge=(92, 100, 104),
    ),
    'bonus_sets_clases': dict(
        ref='32b-bonus-sets-clases-v2.webp',
        mode='table_full',
        grid=(108.0, 1428.0, 120.0, 864.0),
        bot_src_y=948.0,
        inv_bar=(222, 208, 234), inv_edge=(110, 82, 132),
        slot_fill=(28, 23, 36), slot_edge=(98, 84, 116),
    ),
    'bonus_sets_especiales': dict(
        ref='33-bonus-sets-especiales.webp',
        mode='table_full',
        grid=(108.0, 1428.0, 114.0, 916.0),
        bot_src_y=926.0,
        inv_bar=(222, 208, 234), inv_edge=(110, 82, 132),
        slot_fill=(28, 23, 36), slot_edge=(98, 84, 116),
    ),
}


# ==============================================================================
# UTILIDADES DE IMAGEN Y DEFORMACIÓN POR TRAMOS
# ==============================================================================

def _png_bytes(im):
    buf = io.BytesIO()
    im.save(buf, format='PNG', optimize=True)
    return buf.getvalue()


def _load_font(size, bold=True):
    candidates = [
        'C:/Windows/Fonts/georgiab.ttf' if bold else 'C:/Windows/Fonts/georgia.ttf',
        'C:/Windows/Fonts/segoeuib.ttf' if bold else 'C:/Windows/Fonts/segoeui.ttf',
        'C:/Windows/Fonts/arialbd.ttf' if bold else 'C:/Windows/Fonts/arial.ttf',
    ]
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _detect_symmetric_grid(im):
    """Detecta (x0, x1, y0, y1) de la grilla 9x6 en referencias 1536x1024 forzando simetría horizontal."""
    gray = np.asarray(im.convert('L'), dtype=np.float32)
    mid = gray[175:900, :]
    gx = 2 * mid[:, 6:-6] - mid[:, :-12] - mid[:, 12:]
    prof_x = np.percentile(np.abs(gx), 75, axis=0)
    px = np.zeros(im.width, dtype=np.float32)
    px[6:-6] = prof_x
    best_x = (-1.0, 140.0, 138.0)
    for cx in range(756, 781, 2):
        for cw10 in range(1260, 1496, 4):
            cw = cw10 / 10.0
            x0 = cx - 4.5 * cw
            if x0 < 92 or x0 + 9 * cw > 1444:
                continue
            xs = [int(round(x0 + k * cw)) for k in range(10)]
            s = sum(float(px[x - 2:x + 3].max()) for x in xs)
            if s > best_x[0]:
                best_x = (s, x0, cw)
    midy = gray[:, 170:1366]
    gy = 2 * midy[6:-6, :] - midy[:-12, :] - midy[12:, :]
    prof_y = np.percentile(np.abs(gy), 75, axis=1)
    py = np.zeros(im.height, dtype=np.float32)
    py[6:-6] = prof_y
    best_y = (-1.0, 165.0, 126.0)
    for y0 in range(128, 218, 2):
        for ch10 in range(1160, 1390, 4):
            ch = ch10 / 10.0
            if y0 + 6 * ch > 960:
                continue
            ys = [int(round(y0 + k * ch)) for k in range(7)]
            s = sum(float(py[y - 2:y + 3].max()) for y in ys)
            if s > best_y[0]:
                best_y = (s, float(y0), ch)
    return best_x[1], best_x[1] + 9 * best_x[2], best_y[1], best_y[1] + 6 * best_y[2]


def _warp_piecewise(src, x_src, x_dst, y_src, y_dst, size):
    """Interpolación bilineal por tramos (como ventanas_20_11.py) para encaje pixel-exacto."""
    a = np.asarray(src.convert('RGBA'), dtype=np.float32)
    dx = np.arange(size[0], dtype=np.float32) + 0.5
    dy = np.arange(size[1], dtype=np.float32) + 0.5
    mx = np.interp(dx, np.asarray(x_dst, dtype=np.float32), np.asarray(x_src, dtype=np.float32))
    my = np.interp(dy, np.asarray(y_dst, dtype=np.float32), np.asarray(y_src, dtype=np.float32))
    x0 = np.clip(np.floor(mx - 0.5).astype(np.int32), 0, a.shape[1] - 2)
    y0 = np.clip(np.floor(my - 0.5).astype(np.int32), 0, a.shape[0] - 2)
    fx = np.clip(mx - 0.5 - x0, 0.0, 1.0)
    fy = np.clip(my - 0.5 - y0, 0.0, 1.0)
    out = (
        a[np.ix_(y0, x0)] * ((1 - fy)[:, None, None] * (1 - fx)[None, :, None])
        + a[np.ix_(y0, x0 + 1)] * ((1 - fy)[:, None, None] * fx[None, :, None])
        + a[np.ix_(y0 + 1, x0)] * (fy[:, None, None] * (1 - fx)[None, :, None])
        + a[np.ix_(y0 + 1, x0 + 1)] * (fy[:, None, None] * fx[None, :, None])
    )
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA')


def _strip_outer_bg(im, is_menu_astral=False):
    """Vuelve transparente el fondo externo conectado al borde (negro, marron, violeta o gris oscuro)
    de los paneles 448x560 HD 2x sin comer el marco ilustrado ni exponer generic_54.png (48..400, 80..524)."""
    a = np.asarray(im.convert('RGBA')).copy()
    h, w, _ = a.shape
    rgb = a[..., :3].astype(np.float32)
    alpha = a[..., 3]

    row_has = (alpha > 0).any(axis=1)
    if not row_has.any():
        return Image.fromarray(a, 'RGBA')
    y0 = int(np.where(row_has)[0][0])

    # Gradiente local solo entre vecinos opacos (evita pico artificial en y=y0)
    op = alpha > 0
    gx = np.zeros((h, w), dtype=np.float32)
    gy = np.zeros((h, w), dtype=np.float32)
    valid_x = op[:, 2:] & op[:, :-2]
    gx[:, 1:-1] = np.where(valid_x, np.sqrt(((rgb[:, 2:] - rgb[:, :-2]) ** 2).sum(axis=-1)) * 0.5, 0.0)
    valid_y = op[2:, :] & op[:-2, :]
    gy[1:-1, :] = np.where(valid_y, np.sqrt(((rgb[2:, :] - rgb[:-2, :]) ** 2).sum(axis=-1)) * 0.5, 0.0)
    grad = np.hypot(gx, gy)
    lum = rgb.mean(axis=-1)

    # Zona interior protegida: cubre completo generic_54 (48..400, 80..524) + grilla de casillas
    prot = np.zeros((h, w), dtype=bool)
    if is_menu_astral:
        prot[20:h - 14, 34:w - 34] = True
    else:
        prot[80:524, 48:400] = True

    # Muestrear solo bordes laterales (x=0, w-1) y esquinas exteriores (evitando vigas/carteles centrados)
    perim_coords = []
    for y in range(y0, h):
        if alpha[y, 0] > 0:
            perim_coords.append((y, 0))
        if alpha[y, w - 1] > 0:
            perim_coords.append((y, w - 1))
    for x in list(range(0, 24)) + list(range(w - 24, w)):
        if alpha[y0, x] > 0:
            perim_coords.append((y0, x))
        if alpha[h - 1, x] > 0:
            perim_coords.append((h - 1, x))

    py = np.array([p[0] for p in perim_coords])
    px = np.array([p[1] for p in perim_coords])
    p_rgb = rgb[py, px]
    p_lum = lum[py, px]
    p_grad = grad[py, px]

    smooth = p_grad <= 8.0
    if smooth.sum() < 40:
        smooth = p_grad <= 16.0
    s_rgb = p_rgb[smooth]
    s_lum = p_lum[smooth]
    lum_cut = min(50.0, float(np.percentile(s_lum, 65)) + 3.0)
    bg_samples = s_rgb[s_lum <= lum_cut]
    if len(bg_samples) < 20:
        bg_samples = p_rgb[p_lum <= float(np.percentile(p_lum, 40)) + 2.0]

    bg_med = np.median(bg_samples, axis=0)
    bg_lums = bg_samples.mean(axis=-1)
    bg_lum_med = float(np.median(bg_lums))
    bg_lum_p80 = float(np.percentile(bg_lums, 80))
    bg_dists = np.sqrt(((bg_samples - bg_med[None, :]) ** 2).sum(axis=-1))
    bg_spread = float(np.percentile(bg_dists, 75))

    refs = [bg_med]
    for qv in (15, 50, 80):
        cut = np.percentile(bg_lums, qv)
        idx = int(np.argmin(np.abs(bg_lums - cut)))
        refs.append(bg_samples[idx])
    dist_min = np.min(
        [np.sqrt(((rgb - r[None, None, :]) ** 2).sum(axis=-1)) for r in refs],
        axis=0,
    )

    if is_menu_astral:
        tol = 16.0
        max_lum = bg_lum_p80 + 10.0
        cand = (alpha == 0) | ((dist_min <= tol) & (lum <= max_lum))
    else:
        tol = max(13.0, min(20.0, bg_spread * 1.3 + 10.0))
        max_lum = max(20.0, min(bg_lum_med + 14.0, bg_lum_p80 + 10.0))
        cand = (alpha == 0) | (((dist_min <= tol) | (lum < 12.0)) & (lum <= max_lum) & (grad <= 26.0))

    cand[prot] = False

    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        for y in (0, y0, h - 1):
            if cand[y, x] and not visited[y, x]:
                visited[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if cand[y, x] and not visited[y, x]:
                visited[y, x] = True
                q.append((y, x))

    while q:
        y, x = q.popleft()
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and cand[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    # Limpieza de halo oscuro de 1 px sobre la silueta exterior (sin tocar prot)
    dilated = visited.copy()
    dilated[1:, :] |= visited[:-1, :]
    dilated[:-1, :] |= visited[1:, :]
    dilated[:, 1:] |= visited[:, :-1]
    dilated[:, :-1] |= visited[:, 1:]
    fringe = dilated & (~visited) & (~prot) & ((dist_min <= tol * 1.3) | (lum < 16.0)) & (lum <= max_lum + 10.0)

    mask = visited | fringe
    a[mask, 3] = 0

    # Quitar motas aisladas (< 150 px) desconectadas del marco principal fuera de prot
    rem = a[..., 3] > 0
    seen = np.zeros((h, w), dtype=bool)
    cy, cx = h // 2, w // 2
    if rem[cy, cx]:
        seen[cy, cx] = True
        mq = deque([(cy, cx)])
        while mq:
            y, x = mq.popleft()
            for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= ny < h and 0 <= nx < w and not seen[ny, nx] and rem[ny, nx]:
                    seen[ny, nx] = True
                    mq.append((ny, nx))
        detached = rem & (~seen) & (~prot)
        if detached.any():
            d_seen = np.zeros((h, w), dtype=bool)
            ys, xs = np.where(detached)
            for sy, sx in zip(ys.tolist(), xs.tolist()):
                if d_seen[sy, sx]:
                    continue
                comp = [(sy, sx)]
                d_seen[sy, sx] = True
                cq = deque([(sy, sx)])
                while cq:
                    y, x = cq.popleft()
                    for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                        if 0 <= ny < h and 0 <= nx < w and not d_seen[ny, nx] and detached[ny, nx]:
                            d_seen[ny, nx] = True
                            comp.append((ny, nx))
                            cq.append((ny, nx))
                if len(comp) < 150:
                    for y, x in comp:
                        a[y, x, 3] = 0

    return Image.fromarray(a, 'RGBA')


def _strip_outer_black(im, lum_thr=16):
    """Compatibilidad: delega al recorte adaptativo de borde externo."""
    return _strip_outer_bg(im, is_menu_astral=(lum_thr <= 12))


def _remove_solo_bytrainx_badge(raw):
    """Elimina la placa 'Solo ByTrainx' del encabezado de 21-guia-sets-ascender.webp
    clonando de forma continua el muro de piedra superior y la viga de madera inferior."""
    out = raw.copy()
    stone_src = raw.crop((1106, 48, 1354, 84)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    stone_patch = stone_src.resize((1354 - 1106, 146 - 84), Image.Resampling.LANCZOS)
    wood_src = raw.crop((1106, 151, 1354, 165))
    sp_arr = np.asarray(stone_patch.convert('RGBA'), dtype=np.float32)
    shade = np.linspace(1.0, 0.72, sp_arr.shape[0])[:, None, None]
    sp_arr[..., :3] *= shade
    stone_patch = Image.fromarray(np.clip(sp_arr, 0, 255).astype(np.uint8), 'RGBA')

    patch = Image.new('RGBA', (1354 - 1106, 154 - 84), (0, 0, 0, 0))
    patch.paste(stone_patch, (0, 0))
    patch.paste(wood_src.resize((1354 - 1106, 12), Image.Resampling.LANCZOS), (0, 142 - 84))

    mask = Image.new('L', patch.size, 255)
    md = ImageDraw.Draw(mask)
    for i in range(6):
        val = int(255 * (i + 1) / 6)
        md.rectangle((i, i, patch.width - 1 - i, patch.height - 1 - i), outline=val)
    mask = mask.filter(ImageFilter.GaussianBlur(1.5))
    out.paste(patch, (1106, 84), mask)
    return out


def _draw_slot(d, c, r, fill, edge, y_base=57, inset=0, gold=False):
    """Dibuja un casillero biselado nítido sobre la grilla Minecraft (x=31+18*c, y=y_base+18*r)."""
    x = (31 + 18 * c) * K + inset
    y = (y_base + 18 * r) * K + inset
    s = 16 * K - 2 * inset
    hi = tuple(min(255, v + 28) for v in edge)
    lo = tuple(max(0, v - 14) for v in fill)
    outer = (230, 178, 72) if gold else edge
    if inset == 0:
        d.rectangle((x - 2, y - 2, x + s + 1, y + s + 1), outline=outer, width=2)
    else:
        d.rectangle((x - 1, y - 1, x + s, y + s), outline=outer, width=1)
    d.rectangle((x, y, x + s - 1, y + s - 1), fill=fill)
    d.line((x, y, x + s - 1, y), fill=lo)
    d.line((x, y, x, y + s - 1), fill=lo)
    d.line((x, y + s - 1, x + s - 1, y + s - 1), fill=hi if gold else tuple(max(0, v - 6) for v in edge))
    d.line((x + s - 1, y, x + s - 1, y + s - 1), fill=hi if gold else tuple(max(0, v - 6) for v in edge))


def _draw_inventory_lower(im, top_warped, src_blur, y_grid_end, inv_bar, inv_edge, slot_fill, slot_edge):
    """Compone el panel inferior del Inventario del jugador usando los pilares y borde inferior de la propia referencia."""
    # Pilares laterales extendidos desde los lados del cofre (y=150..290 -> y=328..516)
    left_src = top_warped.crop((0, 150, 58, 290))
    right_src = top_warped.crop((W * K - 58, 150, W * K, 290))
    left_ext = left_src.resize((58, 192), Image.Resampling.LANCZOS)
    right_ext = right_src.resize((58, 192), Image.Resampling.LANCZOS)
    im.paste(left_ext, (0, 326))
    im.paste(right_ext, (W * K - 58, 326))

    # Fondo interior oscuro del inventario (58..390, 326..522)
    d = ImageDraw.Draw(im)
    bg_dark = tuple(max(8, v - 6) for v in slot_fill)
    d.rectangle((56, 326, W * K - 56, 520), fill=bg_dark)
    # Separador ornamental dorado/piedra bajo el cofre
    d.rectangle((56, 327, W * K - 56, 331), fill=slot_edge)
    d.line((56, 328, W * K - 56, 328), fill=tuple(min(255, v + 40) for v in slot_edge))

    # Tira clara 'Inventario' (Minecraft dibuja el texto en gris oscuro en y_gui=168..178)
    y_tira = (FIN + 4) * K
    d.rounded_rectangle((30 * K, y_tira, 193 * K - 1, y_tira + 10 * K - 1), radius=4, fill=inv_bar, outline=inv_edge, width=2)

    # Casillas 3x9 de inventario (y_gui = 179 + 18*r) + barra rápida (y_gui = 237)
    for r in range(3):
        for c in range(9):
            _draw_slot(d, c, r, slot_fill, slot_edge, y_base=FIN + 15)
    for c in range(9):
        _draw_slot(d, c, 0, slot_fill, slot_edge, y_base=FIN + 73)

    # Borde inferior tomado de la propia referencia (y_grid_end..1024 -> 514..560)
    bot_h = H * K - 512  # 48 px
    bot_band = _warp_piecewise(
        src_blur,
        [0, 1536], [0, W * K],
        [y_grid_end, 1024], [0, bot_h],
        (W * K, bot_h),
    )
    im.alpha_composite(bot_band, (0, 512))


def _patch_ribbon_text(im, box, text, color, bg_override=None):
    """Limpia texto hardcodeado dentro de una cinta/subtítulo y dibuja etiqueta limpia centrada."""
    x0, y0, x1, y1 = box
    arr = np.asarray(im.crop(box))
    if bg_override is None:
        # Tomar el color más oscuro típico del fondo de la cinta (percentil 20)
        lum = arr[..., :3].mean(axis=-1)
        mask = lum < np.percentile(lum, 35)
        bg = tuple(int(np.median(arr[mask, i])) for i in range(3)) if mask.any() else (36, 24, 30)
    else:
        bg = bg_override
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((x0 + 2, y0 + 2, x1 - 2, y1 - 2), radius=4, fill=(*bg, 255))
    if text:
        h_box = y1 - y0
        f = _load_font(max(11, int(h_box * 0.58)), bold=True)
        bb = d.textbbox((0, 0), text, font=f)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        while tw > (x1 - x0 - 10) and f.size > 9:
            f = _load_font(f.size - 1, bold=True)
            bb = d.textbbox((0, 0), text, font=f)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
        tx = x0 + (x1 - x0 - tw) // 2 - bb[0]
        ty = y0 + (y1 - y0 - th) // 2 - bb[1]
        d.text((tx + 1, ty + 1), text, font=f, fill=(10, 8, 12, 230))
        d.text((tx, ty), text, font=f, fill=(*color, 255))


# ==============================================================================
# CONSTRUCTORES DE LOS 31 FONDOS (448x560 HD 2x)
# ==============================================================================

def build_menu_astral():
    """01-menu-astral.webp (1122x1402) -> 448x560 HD 2x con placa GUÍA ASTRAL conservada y casillas limpias."""
    src = Image.open(REF_DIR / '01-menu-astral.webp').convert('RGB').filter(ImageFilter.GaussianBlur(1.0))
    # Líneas doradas medidas con exactitud en 01-menu-astral.webp:
    xs_ref = [0.0, 121.0, 221.5, 318.0, 415.5, 513.0, 610.0, 707.5, 804.0, 900.0, 1000.5, 1122.0]
    xs_dst = [0.0] + [(30.5 + 18 * i) * K for i in range(10)] + [float(W * K)]
    ys_ref = [0.0, 311.0, 424.5, 542.0, 658.0, 773.5, 891.0, 1003.5, 1310.0, 1402.0]
    ys_dst = [0.0] + [(56.5 + 18 * i) * K for i in range(7)] + [516.0, float(H * K)]

    im = _warp_piecewise(src, xs_ref, xs_dst, ys_ref, ys_dst, (W * K, H * K))
    im = _strip_outer_bg(im, is_menu_astral=True)
    d = ImageDraw.Draw(im)

    fill = (25, 18, 38, 255)
    gold = (212, 168, 76, 255)
    # Limpiar todos los casilleros excepto la placa ancha GUÍA ASTRAL (fila 5, cols 2..6 = slots 47..51)
    for r in range(6):
        for c in range(9):
            if r == 5 and 2 <= c <= 6:
                continue
            _draw_slot(d, c, r, fill[:3], gold[:3], y_base=57)

    # Tira clara 'Inventario' y grilla de inventario del jugador (coherente con el marco violeta/dorado)
    y_tira = (FIN + 4) * K
    d.rounded_rectangle((30 * K, y_tira, 193 * K - 1, y_tira + 10 * K - 1), radius=4,
                        fill=(218, 206, 236, 255), outline=(120, 92, 148, 255), width=2)
    for r in range(3):
        for c in range(9):
            _draw_slot(d, c, r, (26, 20, 40), (132, 104, 158), y_base=FIN + 15)
    for c in range(9):
        _draw_slot(d, c, 0, (26, 20, 40), (132, 104, 158), y_base=FIN + 73)
    return im


def build_window(wid):
    """Construye el fondo 448x560 HD 2x de una ventana 1536x1024 a partir de su referencia."""
    spec = WINDOW_SPECS[wid]
    raw = Image.open(REF_DIR / spec['ref']).convert('RGBA')
    # Parchear subtítulos hardcodeados DIRECTAMENTE en el espacio fuente 1536x1024 antes del warp
    for box, txt, col in spec.get('src_patches', []):
        _patch_ribbon_text(raw, box, txt, col)
    src_blur = raw.convert('RGB').filter(ImageFilter.GaussianBlur(1.1))
    if 'grid' in spec:
        x0, x1, y0, y1 = spec['grid']
    else:
        x0, x1, y0, y1 = _detect_symmetric_grid(raw)

    # Cabecera proporcional (evita estiramiento vertical; deja margen superior transparente arriba del marco)
    hdr_h = max(76.0, min(106.0, y0 * (W * K / float(raw.width)) * 1.48))
    y_top_dst = 56.5 * K - hdr_h

    x_src = [0.0, x0, x1, float(raw.width)]
    x_dst = [0.0, 30.5 * K, (30.5 + 9 * 18) * K, float(W * K)]
    if spec['mode'] == 'table_full':
        # Mapear la tabla completa (y0..y1) exactamente en filas 0..4 (113..293), dejando fila 5 libre para botones
        y_src = [0.0, y0, y1]
        y_dst = [y_top_dst, 56.5 * K, (56.5 + 5 * 18) * K]
        top_part = _warp_piecewise(src_blur, x_src, x_dst, y_src, y_dst, (W * K, 294))
        if y_top_dst > 0.5:
            arr_t = np.asarray(top_part).copy()
            arr_t[:int(round(y_top_dst)), :, 3] = 0
            top_part = Image.fromarray(arr_t, 'RGBA')
        top = Image.new('RGBA', (W * K, 330), (0, 0, 0, 0))
        top.paste(top_part, (0, 0))
        # Rellenar fondo interior de fila 5 para que nunca queden pixeles transparentes dentro de generic_54
        ImageDraw.Draw(top).rectangle((56, 294, W * K - 56, 329), fill=(*spec['slot_fill'], 255))
        # Continuar pilares laterales sobre fila 5 (294..330)
        top.paste(top_part.crop((0, 220, 62, 290)).resize((62, 36), Image.Resampling.LANCZOS), (0, 294))
        top.paste(top_part.crop((W * K - 62, 220, W * K, 290)).resize((62, 36), Image.Resampling.LANCZOS), (W * K - 62, 294))
    else:
        y_src = [0.0, y0, y1]
        y_dst = [y_top_dst, 56.5 * K, (56.5 + 6 * 18) * K]
        top = _warp_piecewise(src_blur, x_src, x_dst, y_src, y_dst, (W * K, 330))
        if y_top_dst > 0.5:
            # Limpiar zona sobre el marco superior para que sea 100% transparente
            arr_t = np.asarray(top).copy()
            arr_t[:int(round(y_top_dst)), :, 3] = 0
            top = Image.fromarray(arr_t, 'RGBA')

    im = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 0))
    im.paste(top, (0, 0))
    _draw_inventory_lower(
        im, top, src_blur, spec.get('bot_src_y', y1),
        spec['inv_bar'], spec['inv_edge'],
        spec['slot_fill'], spec['slot_edge'],
    )
    im = _strip_outer_bg(im, is_menu_astral=False)

    d = ImageDraw.Draw(im)
    sf, se = spec['slot_fill'], spec['slot_edge']
    mode = spec['mode']

    # Limpieza selectiva según el tipo de ventana
    if mode == 'clean_all':
        for r in range(6):
            for c in range(9):
                _draw_slot(d, c, r, sf, se)

    elif mode == 'cronista_book':
        # Conservar libro abierto + torre en ruinas (cols 0..3, filas 0..3)
        # Limpiar filas 4..5 completas + página derecha (cols 5..8, filas 0..3) con pergamino limpio sin texto viejo
        for r in (4, 5):
            for c in range(9):
                _draw_slot(d, c, r, sf, se)
        parch = (214, 188, 144)
        parch_edge = (144, 112, 72)
        d.rectangle(((31 + 5 * 18) * K - 2, 57 * K - 2, (31 + 9 * 18) * K - 2, (57 + 4 * 18) * K - 2), fill=parch)
        for r in range(4):
            for c in range(5, 9):
                _draw_slot(d, c, r, parch, parch_edge, inset=0)

    elif mode == 'atlas_map':
        # Conservar el mapa pergamino ilustrado completo (filas 0..4); limpiar solo fila 5 (Volver/Cerrar)
        for c in range(9):
            _draw_slot(d, c, 5, sf, se)

    elif mode == 'arbol_tree':
        # Limpiar TODOS los casilleros (cero restos de texto) y trazar las conexiones doradas brillantes del árbol 9-7-5
        for r in range(6):
            for c in range(9):
                in_center = (r == 3 and c == 4)
                _draw_slot(d, c, r, sf, se, gold=in_center)
        # Conexiones doradas brillantes entre fila 1 (9 nodos) -> fila 2 (7 nodos) -> fila 3 (5 nodos)
        gold_glow = (255, 212, 92, 235)
        gold_hi = (255, 242, 178, 255)
        def _cx(c): return (31 + 18 * c + 8) * K
        def _cy_bot(r): return (57 + 18 * r + 16) * K
        def _cy_top(r): return (57 + 18 * r) * K
        # Bus horizontal entre fila 1 y fila 2
        ym1 = (_cy_bot(1) + _cy_top(2)) // 2
        d.line((_cx(0), ym1, _cx(8), ym1), fill=gold_glow, width=3)
        d.line((_cx(0), ym1, _cx(8), ym1), fill=gold_hi, width=1)
        for c in range(9):
            d.line((_cx(c), _cy_bot(1), _cx(c), ym1), fill=gold_glow, width=2)
        for c in range(1, 8):
            d.line((_cx(c), ym1, _cx(c), _cy_top(2)), fill=gold_glow, width=2)
        # Bus horizontal entre fila 2 y fila 3
        ym2 = (_cy_bot(2) + _cy_top(3)) // 2
        d.line((_cx(1), ym2, _cx(7), ym2), fill=gold_glow, width=3)
        d.line((_cx(1), ym2, _cx(7), ym2), fill=gold_hi, width=1)
        for c in range(1, 8):
            d.line((_cx(c), _cy_bot(2), _cx(c), ym2), fill=gold_glow, width=2)
        for c in range(2, 7):
            d.line((_cx(c), ym2, _cx(c), _cy_top(3)), fill=gold_glow, width=2)

    elif mode == 'cocina_pot':
        for r in range(6):
            for c in range(9):
                if (0 <= r <= 3 and 3 <= c <= 5):
                    continue
                _draw_slot(d, c, r, sf, se)

    elif mode == 'alquimia_pipe':
        for r in range(6):
            for c in range(9):
                if r == 2 and 3 <= c <= 5:
                    continue
                _draw_slot(d, c, r, sf, se)

    elif mode == 'mascotas_crown':
        for r in range(6):
            for c in range(9):
                if r == 1 and c == 4:
                    _draw_slot(d, c, r, sf, se, inset=2, gold=True)
                else:
                    _draw_slot(d, c, r, sf, se)

    elif mode == 'armaduras_v2':
        for r in range(6):
            for c in range(9):
                _draw_slot(d, c, r, sf, se)
        top_names = [('Escarcha', (120, 224, 255)), ('Tormenta', (120, 175, 255)),
                     ('Solar', (255, 214, 96)), ('Nigromante', (125, 240, 130))]
        bot_names = [('Reliquia', (245, 198, 108)), ('Gólem', (212, 206, 218)),
                     ('Espectro', (198, 130, 255)), ('Dragón', (226, 128, 255))]
        f = _load_font(10, bold=True)
        for i, (nm, col) in enumerate(top_names):
            x0b = (31 + (i * 2) * 18) * K
            x1b = x0b + 34 * K
            y0b = (57 + 2 * 18) * K + 2
            d.rounded_rectangle((x0b, y0b, x1b, y0b + 14), radius=3, fill=(20, 16, 30, 240), outline=col, width=1)
            bb = d.textbbox((0, 0), nm, font=f)
            tw = bb[2] - bb[0]
            d.text((x0b + (x1b - x0b - tw) // 2, y0b + 1), nm, font=f, fill=col)
        for i, (nm, col) in enumerate(bot_names):
            x0b = (31 + (i * 2) * 18) * K
            x1b = x0b + 34 * K
            y0b = (57 + 2 * 18) * K + 18
            d.rounded_rectangle((x0b, y0b, x1b, y0b + 14), radius=3, fill=(20, 16, 30, 240), outline=col, width=1)
            bb = d.textbbox((0, 0), nm, font=f)
            tw = bb[2] - bb[0]
            d.text((x0b + (x1b - x0b - tw) // 2, y0b + 1), nm, font=f, fill=col)

    elif mode == 'sets_hub':
        for r in range(6):
            for c in range(9):
                gold = (r == 1 and 1 <= c <= 4)
                _draw_slot(d, c, r, sf, se, gold=gold)

    elif mode == 'arrow_slot13':
        for r in range(6):
            for c in range(9):
                if r == 1 and c == 4:
                    continue
                _draw_slot(d, c, r, sf, se)

    elif mode == 'arrow_slot23':
        for r in range(6):
            for c in range(9):
                if r == 2 and c == 5:
                    continue
                _draw_slot(d, c, r, sf, se)

    elif mode == 'mejorar_acc':
        for r in range(6):
            for c in range(9):
                if r == 1 and c == 4:
                    continue
                gold = (r == 3 and 2 <= c <= 4)
                _draw_slot(d, c, r, sf, se, gold=gold)

    elif mode == 'mision_obs':
        for r in range(6):
            for c in range(9):
                if (1 <= r <= 2) and (1 <= c <= 3):
                    continue
                _draw_slot(d, c, r, sf, se)

    elif mode == 'gremio_v2':
        for r in range(6):
            for c in range(9):
                gold = (r == 1 and c in (1, 3, 5, 7)) or (r == 4 and c == 4)
                _draw_slot(d, c, r, sf, se, gold=gold)

    elif mode == 'decision_split':
        # Conservar biblioteca + balanza + portal completos (filas 1..3, cols 1..7)
        for r in range(6):
            for c in range(9):
                if (1 <= r <= 3) and (1 <= c <= 7):
                    continue
                _draw_slot(d, c, r, sf, se)

    elif mode == 'banco_dividers':
        for r in range(6):
            for c in range(9):
                _draw_slot(d, c, r, sf, se)
        f = _load_font(12, bold=True)
        for lbl, y_mid in (('Depositar', (57 + 18) * K - 2), ('Retirar', (57 + 3 * 18) * K - 2)):
            x0b, x1b = 128, 320
            d.rounded_rectangle((x0b, y_mid - 8, x1b, y_mid + 8), radius=4, fill=(44, 30, 18, 245), outline=(218, 172, 74, 255), width=2)
            bb = d.textbbox((0, 0), lbl, font=f)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            d.text((x0b + (x1b - x0b - tw) // 2, y_mid - th // 2 - bb[1]), lbl, font=f, fill=(250, 232, 182, 255))

    elif mode == 'clan_invitar':
        for r in range(6):
            for c in range(9):
                _draw_slot(d, c, r, sf, se)
        for y_line in ((57 + 2 * 18) * K - 2, (57 + 3 * 18) * K - 2):
            d.line((96, y_line, W * K - 96, y_line), fill=(218, 174, 74, 255), width=2)

    elif mode == 'table_full':
        for c in range(9):
            _draw_slot(d, c, 5, sf, se)

    return im


def build_guia_system_panel(sid, title_text, illus_ref):
    """Construye el fondo 448x560 HD 2x de una página de Guía Astral estilo 21-guia-sets-ascender."""
    base_raw = Image.open(REF_DIR / '21-guia-sets-ascender.webp').convert('RGBA')
    # Quitar la placa 'Solo ByTrainx' (la Guia y los 11 sistemas ya son publicos)
    base_raw = _remove_solo_bytrainx_badge(base_raw)
    # Parchear título principal y subtítulo EN EL ESPACIO FUENTE 1536x1024 antes del warp (alineación perfecta)
    _patch_ribbon_text(base_raw, (505, 32, 1028, 104), 'Guía Astral', (252, 232, 176), bg_override=(56, 26, 72))
    _patch_ribbon_text(base_raw, (584, 114, 952, 162), title_text, (248, 236, 204), bg_override=(48, 22, 64))
    base_blur = base_raw.convert('RGB').filter(ImageFilter.GaussianBlur(1.1))
    x0, x1, y0, y1 = _detect_symmetric_grid(base_raw)

    hdr_h = max(76.0, min(106.0, y0 * (W * K / float(base_raw.width)) * 1.48))
    y_top_dst = 56.5 * K - hdr_h
    top = _warp_piecewise(
        base_blur,
        [0.0, x0, x1, float(base_raw.width)],
        [0.0, 30.5 * K, (30.5 + 9 * 18) * K, float(W * K)],
        [0.0, y0, y1],
        [y_top_dst, 56.5 * K, (56.5 + 6 * 18) * K],
        (W * K, 330),
    )
    if y_top_dst > 0.5:
        arr_t = np.asarray(top).copy()
        arr_t[:int(round(y_top_dst)), :, 3] = 0
        top = Image.fromarray(arr_t, 'RGBA')
    im = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 0))
    im.paste(top, (0, 0))
    sf, se = (28, 22, 38), (98, 82, 120)
    _draw_inventory_lower(im, top, base_blur, y1, (220, 206, 234), (108, 80, 134), sf, se)
    im = _strip_outer_bg(im, is_menu_astral=False)

    d = ImageDraw.Draw(im)
    # Limpiar todas las casillas excepto el recuadro de ilustración 3x3 (filas 1..3, cols 1..3)
    for r in range(6):
        for c in range(9):
            if (1 <= r <= 3) and (1 <= c <= 3):
                continue
            _draw_slot(d, c, r, sf, se)

    # Para sistemas distintos a 'sets', reemplazar la ilustración 3x3 con una viñeta limpia de su propia referencia
    box_x0, box_y0 = (31 + 18) * K, (57 + 18) * K
    box_w, box_h = 54 * K - 4, 54 * K - 4
    if sid != 'sets':
        ref_im = Image.open(REF_DIR / illus_ref).convert('RGBA')
        # Recortar centro ilustrativo (evitando bordes negros externos)
        rw, rh = ref_im.size
        crop_boxes = {
            'colecciones': (220, 220, 1320, 780),
            'arbol': (220, 220, 1320, 780),
            'cocina': (420, 180, 1120, 760),
            'accesorios': (240, 220, 1080, 760),
            'cazas': (200, 220, 1340, 760),
            'pesca': (240, 220, 1300, 760),
            'mazmods': (200, 220, 1340, 760),
            'clanes': (240, 220, 1300, 760),
            'lore': (150, 190, 760, 740),
            'armaduras': (120, 160, 1410, 820),
        }
        cb = crop_boxes.get(sid, (200, 200, rw - 200, rh - 200))
        vig = ref_im.crop(cb)
        # Ajuste manteniendo proporción con recorte cuadrado centrado
        side = min(vig.width, vig.height)
        vx0 = (vig.width - side) // 2
        vy0 = (vig.height - side) // 2
        vig = vig.crop((vx0, vy0, vx0 + side, vy0 + side)).resize((box_w, box_h), Image.Resampling.LANCZOS)
        im.paste(vig, (box_x0 + 2, box_y0 + 2))
    # Marco dorado limpio alrededor de la ilustración 3x3
    d.rectangle((box_x0, box_y0, box_x0 + box_w + 3, box_y0 + box_h + 3), outline=(204, 154, 72, 255), width=2)
    return im


# ==============================================================================
# EXTRACCIÓN DE ÍCONOS HD 72x72 (MISMA RESOLUCIÓN QUE astral:menu/* ACTUALES)
# ==============================================================================

def _crop_cell_icon(ref_name, col, row, grid_override=None, top_trim=0.08, bot_trim=0.28, side_trim=0.10, gold_frame=False):
    """Recorta el dibujo de una celda (col, row) de una referencia y lo deja en 72x72 nítido (sin texto abajo)."""
    raw = Image.open(REF_DIR / ref_name).convert('RGBA')
    if ref_name == '01-menu-astral.webp':
        xs = [121.0, 221.5, 318.0, 415.5, 513.0, 610.0, 707.5, 804.0, 900.0, 1000.5]
        ys = [311.0, 424.5, 542.0, 658.0, 773.5, 891.0, 1003.5]
        cx0, cx1 = xs[col], xs[col + 1]
        cy0, cy1 = ys[row], ys[row + 1]
    else:
        gx0, gx1, gy0, gy1 = grid_override if grid_override else _detect_symmetric_grid(raw)
        cw = (gx1 - gx0) / 9.0
        ch = (gy1 - gy0) / 6.0
        cx0, cx1 = gx0 + col * cw, gx0 + (col + 1) * cw
        cy0, cy1 = gy0 + row * ch, gy0 + (row + 1) * ch

    w, h = cx1 - cx0, cy1 - cy0
    x0 = int(round(cx0 + w * side_trim))
    x1 = int(round(cx1 - w * side_trim))
    y0 = int(round(cy0 + h * top_trim))
    y1 = int(round(cy1 - h * bot_trim))
    crop = raw.crop((x0, y0, x1, y1))

    # Centrar en cuadrado sin deformar
    side = max(crop.width, crop.height)
    bg = tuple(int(v) for v in np.median(np.asarray(crop)[0, :, :3], axis=0))
    sq = Image.new('RGBA', (side, side), (*bg, 255))
    sq.alpha_composite(crop, ((side - crop.width) // 2, (side - crop.height) // 2))
    out = sq.resize((72, 72), Image.Resampling.LANCZOS)
    out = ImageEnhance.Contrast(out).enhance(1.12)
    out = ImageEnhance.Color(out).enhance(1.10)
    if gold_frame:
        ImageDraw.Draw(out).rectangle((0, 0, 71, 71), outline='#c9a14f', width=4)
    else:
        ImageDraw.Draw(out).rectangle((0, 0, 71, 71), outline='#a88642', width=2)
    return out


# Nuevos íconos 72x72 del Menú Astral (se conservan los 17 existentes sin tocar)
NEW_MENU_ICONS = {
    'equipo': ('01-menu-astral.webp', 1, 3, 0.06, 0.25, 0.08),
    'clanes': ('01-menu-astral.webp', 2, 3, 0.06, 0.25, 0.08),
    'cazas': ('01-menu-astral.webp', 6, 3, 0.06, 0.25, 0.08),
    'pesca': ('01-menu-astral.webp', 7, 3, 0.06, 0.25, 0.08),
    'arbol_minero': ('01-menu-astral.webp', 2, 4, 0.06, 0.25, 0.08),
    'cocina': ('01-menu-astral.webp', 4, 4, 0.06, 0.25, 0.08),
    'alquimia': ('01-menu-astral.webp', 6, 4, 0.06, 0.25, 0.08),
    'cronista': ('01-menu-astral.webp', 1, 2, 0.06, 0.25, 0.08),
    'colecciones': ('34-lo-nuevo-expansion.webp', 2, 1, 0.08, 0.28, 0.10),
    'accesorios': ('34-lo-nuevo-expansion.webp', 5, 1, 0.08, 0.28, 0.10),
    'mazmods': ('34-lo-nuevo-expansion.webp', 2, 3, 0.08, 0.28, 0.10),
    'armaduras': ('34-lo-nuevo-expansion.webp', 5, 3, 0.08, 0.28, 0.10),
}

# Controles UI compartidos 72x72 (astral:ui_r/<key>)
UI_ICON_SPECS = {
    'volver': ('05-pesca.webp', 0, 5, 0.14, 0.34, 0.16),
    'cerrar': ('05-pesca.webp', 8, 5, 0.14, 0.34, 0.16),
    'anterior': ('02-libro-cronista.webp', 2, 4, 0.16, 0.18, 0.14),
    'siguiente': ('18-mascotas.webp', 6, 5, 0.14, 0.34, 0.14),
    'confirmar': ('22-ascender.webp', 2, 4, 0.08, 0.28, 0.10),
    'cancelar': ('22-ascender.webp', 6, 4, 0.08, 0.28, 0.10),
    'mejorar': ('09-accesorios-bolsa.webp', 2, 4, 0.08, 0.28, 0.10),
    'fabricar': ('05-pesca.webp', 7, 1, 0.08, 0.28, 0.10),
    'invocar': ('29-contrato-caza.webp', 2, 3, 0.08, 0.28, 0.10),
    'cobrar': ('25-gremio-cazadores-v2.webp', 3, 5, 0.08, 0.28, 0.10),
    'ranking': ('06-mi-clan.webp', 4, 3, 0.08, 0.28, 0.10),
    'filtros': ('16-drops-raros.webp', 2, 5, 0.12, 0.34, 0.14),
    'reiniciar': ('11-arbol-minero.webp', 4, 5, 0.14, 0.34, 0.14),
    'guardar': ('18-mascotas.webp', 2, 5, 0.12, 0.34, 0.14),
    'gacha': ('18-mascotas.webp', 4, 5, 0.12, 0.34, 0.14),
    'atlas': ('02-libro-cronista.webp', 4, 5, 0.10, 0.14, 0.10),
    'mision': ('23-mision-cronista.webp', 2, 4, 0.08, 0.28, 0.10),
    'premios': ('02-libro-cronista.webp', 5, 3, 0.10, 0.16, 0.10),
    'paginas': ('02-libro-cronista.webp', 5, 1, 0.10, 0.16, 0.10),
    'conservar': ('28-decision-cronista.webp', 2, 2, 0.08, 0.28, 0.10),
    'revelar': ('28-decision-cronista.webp', 6, 2, 0.08, 0.28, 0.10),
    'aceptar': ('31-crear-clan-invitar.webp', 2, 4, 0.10, 0.30, 0.12),
    'rechazar': ('31-crear-clan-invitar.webp', 6, 4, 0.10, 0.30, 0.12),
    'crear_clan': ('10-clanes.webp', 3, 5, 0.12, 0.34, 0.14),
    'invitar': ('06-mi-clan.webp', 6, 3, 0.08, 0.28, 0.10),
    'banco': ('06-mi-clan.webp', 1, 1, 0.08, 0.28, 0.10),
    'depositar': ('30-banco-clan.webp', 1, 1, 0.08, 0.28, 0.10),
    'retirar': ('30-banco-clan.webp', 1, 3, 0.08, 0.28, 0.10),
    'registro': ('30-banco-clan.webp', 7, 2, 0.08, 0.28, 0.10),
    'cofre_clan': ('06-mi-clan.webp', 3, 1, 0.08, 0.28, 0.10),
    'miembros': ('06-mi-clan.webp', 2, 3, 0.08, 0.28, 0.10),
    'nivel_clan': ('06-mi-clan.webp', 7, 1, 0.08, 0.28, 0.10),
    'misiones_clan': ('06-mi-clan.webp', 5, 1, 0.08, 0.28, 0.10),
    'tabla_sets': ('20-sets-ascender.webp', 2, 4, 0.08, 0.28, 0.10),
    'ascender': ('20-sets-ascender.webp', 6, 4, 0.08, 0.28, 0.10),
    'catalogo': ('09-accesorios-bolsa.webp', 6, 4, 0.08, 0.28, 0.10),
    'secretos': ('07-mazmorras-semana.webp', 2, 3, 0.08, 0.28, 0.10),
    'acertijos': ('07-mazmorras-semana.webp', 4, 3, 0.08, 0.28, 0.10),
    'menos': ('25-gremio-cazadores-v2.webp', 2, 4, 0.14, 0.14, 0.14),
    'mas': ('25-gremio-cazadores-v2.webp', 6, 4, 0.14, 0.14, 0.14),
    'cocinar': ('14-cocina.webp', 4, 4, 0.08, 0.28, 0.10),
    'preparar': ('15-alquimia.webp', 5, 4, 0.08, 0.28, 0.10),
    'recetas': ('14-cocina.webp', 6, 4, 0.08, 0.28, 0.10),
    'formulas': ('15-alquimia.webp', 2, 4, 0.08, 0.28, 0.10),
    'abrir_sistema': ('21-guia-sets-ascender.webp', 4, 4, 0.08, 0.28, 0.10),
    'nombre': ('31-crear-clan-invitar.webp', 2, 0, 0.08, 0.28, 0.10),
    'tag': ('31-crear-clan-invitar.webp', 6, 0, 0.08, 0.28, 0.10),
    'canas': ('05-pesca.webp', 1, 1, 0.08, 0.28, 0.10),
    'carnadas': ('05-pesca.webp', 3, 1, 0.08, 0.28, 0.10),
    'arpon': ('05-pesca.webp', 5, 1, 0.08, 0.28, 0.10),
    'peces': ('05-pesca.webp', 2, 3, 0.08, 0.28, 0.10),
    'criaturas': ('05-pesca.webp', 4, 3, 0.08, 0.28, 0.10),
    'trofeos': ('05-pesca.webp', 6, 3, 0.08, 0.28, 0.10),
    'bestiario': ('12-colecciones.webp', 4, 5, 0.08, 0.28, 0.10),
    'que_es': ('21-guia-sets-ascender.webp', 5, 1, 0.10, 0.14, 0.12),
    'como_consigue': ('21-guia-sets-ascender.webp', 5, 2, 0.10, 0.14, 0.12),
    'como_usa': ('21-guia-sets-ascender.webp', 5, 3, 0.10, 0.14, 0.12),
    'bajas': ('29-contrato-caza.webp', 2, 2, 0.08, 0.28, 0.10),
    'cancelar_sello': ('29-contrato-caza.webp', 6, 3, 0.08, 0.28, 0.10),
    'corazon': ('11-arbol-minero.webp', 4, 3, 0.06, 0.26, 0.08),
    'efectos': ('17-efectos-activos.webp', 1, 1, 0.06, 0.26, 0.08),
    'todo': ('30-banco-clan.webp', 5, 1, 0.08, 0.28, 0.10),
    'mitad': ('30-banco-clan.webp', 3, 1, 0.08, 0.28, 0.10),
    'otra': ('31-crear-clan-invitar.webp', 2, 0, 0.08, 0.28, 0.10),
    'candado': ('11-arbol-minero.webp', 2, 3, 0.08, 0.28, 0.10),
    'premio_a': ('28-decision-cronista.webp', 2, 3, 0.10, 0.16, 0.12),
    'premio_b': ('28-decision-cronista.webp', 6, 3, 0.10, 0.16, 0.12),
    'entregar': ('23-mision-cronista.webp', 6, 4, 0.08, 0.28, 0.10),
    'botin_doble': ('07-mazmorras-semana.webp', 1, 1, 0.08, 0.28, 0.10),
    'enjambre': ('07-mazmorras-semana.webp', 3, 1, 0.08, 0.28, 0.10),
    'tormenta': ('07-mazmorras-semana.webp', 5, 1, 0.08, 0.28, 0.10),
    'furia_jefe': ('07-mazmorras-semana.webp', 7, 1, 0.08, 0.28, 0.10),
    'colmena': ('25-gremio-cazadores-v2.webp', 1, 1, 0.08, 0.28, 0.10),
    'eclipse': ('25-gremio-cazadores-v2.webp', 3, 1, 0.08, 0.28, 0.10),
    'brasas': ('25-gremio-cazadores-v2.webp', 5, 1, 0.08, 0.28, 0.10),
    'coloso': ('25-gremio-cazadores-v2.webp', 7, 1, 0.08, 0.28, 0.10),
}


# ==============================================================================
# CORTE EN 6 MOSAICOS HD <= 224x224 Y PROVEEDORES DE FUENTES
# ==============================================================================

def _slice_6_tiles(im, base_code=0xF710):
    alto = im.height // K
    filas = [(0, 56), (56, 168), (168, alto)]
    out, t = [], 0
    for y0, y1 in filas:
        for x0 in (0, 112):
            pieza = im.crop((x0 * K, y0 * K, (x0 + 112) * K, y1 * K))
            caja = pieza.getbbox()
            if caja:
                avance = -(-caja[2] // K) + 1
                out.append((chr(base_code + t), chr(base_code + 8 + t), pieza, y1 - y0, 53 - y0, x0, avance))
            t += 1
    assert len(out) <= 6
    return out


def guia_sys_title(sid):
    """Título DeluxeMenus (minecraft:default, rango 0xF500..0xF5BF) para la página Guía de un sistema."""
    idx = [s[0] for s in GUIA_SYSTEMS].index(sid)
    base = 0xF500 + 16 * idx
    im = Image.open(PANELS_DIR / f'guia_sys_{sid}.png').convert('RGBA')
    tiles = _slice_6_tiles(im, base_code=base)
    s = ''.join((GUIA_ADV112 if x0 else '') + g + v for g, v, _, _, _, x0, _ in tiles)
    return '&f' + GUIA_START + s + GUIA_END


def _item_model_files(files, ns_dir, key, png_data, scale=1.125):
    tex = f'assets/astral/textures/item/{ns_dir}/{key}.png'
    mod = f'assets/astral/models/{ns_dir}/{key}.json'
    itm = f'assets/astral/items/{ns_dir}/{key}.json'
    files[tex] = png_data
    files[mod] = json.dumps({
        'parent': 'minecraft:item/generated',
        'gui_light': 'front',
        'textures': {'layer0': f'astral:item/{ns_dir}/{key}'},
        'display': {'gui': {'scale': [scale, scale, 1]}},
    }, separators=(',', ':')).encode('utf-8')
    files[itm] = json.dumps({
        'oversized_in_gui': True,
        'model': {'type': 'minecraft:model', 'model': f'astral:{ns_dir}/{key}'},
    }, separators=(',', ':')).encode('utf-8')


def assets():
    """Devuelve (files, default_font_providers) para build_pack.py y pack-delta.zip."""
    files = {}
    default_providers = []
    guia_adv = {GUIA_START: -32, GUIA_END: 32, GUIA_ADV112: 112}

    # 1) 29 fuentes dedicadas assets/astral/font/r_<wid>.json (cero colisiones con default)
    for wid in WINDOW_SPECS:
        p = PANELS_DIR / f'{wid}.png'
        if not p.exists():
            continue
        im = Image.open(p).convert('RGBA')
        d_prov = []
        d_adv = {START: -32, END: 32, ADV112: 112}
        for i, (g, v, pieza, alto, ascent, x0, avance) in enumerate(_slice_6_tiles(im, base_code=0xF710)):
            rel = f'font/rediseno/{wid}_{i}.png'
            files['assets/astral/textures/' + rel] = _png_bytes(pieza)
            d_prov.append({'type': 'bitmap', 'file': 'astral:' + rel, 'height': alto, 'ascent': ascent, 'chars': [g]})
            d_adv[v] = -(avance + x0)
        d_prov.append({'type': 'space', 'advances': d_adv})
        files[f'assets/astral/font/r_{wid}.json'] = json.dumps({'providers': d_prov}, ensure_ascii=False).encode('utf-8')

    # 2) 11 páginas de Guía Astral en minecraft:default (0xF500..0xF5BF + 0xF5F0..0xF5F2)
    for idx, (sid, _, _) in enumerate(GUIA_SYSTEMS):
        p = PANELS_DIR / f'guia_sys_{sid}.png'
        if not p.exists():
            continue
        im = Image.open(p).convert('RGBA')
        base = 0xF500 + 16 * idx
        for i, (g, v, pieza, alto, ascent, x0, avance) in enumerate(_slice_6_tiles(im, base_code=base)):
            rel = f'font/rediseno/guia_sys_{sid}_{i}.png'
            files['assets/astral/textures/' + rel] = _png_bytes(pieza)
            default_providers.append({'type': 'bitmap', 'file': 'astral:' + rel, 'height': alto, 'ascent': ascent, 'chars': [g]})
            guia_adv[v] = -(avance + x0)
    default_providers.append({'type': 'space', 'advances': guia_adv})

    # 3) Íconos HD 72x72 nuevos para Menú Astral (astral:menu/icon_<key>)
    for key in NEW_MENU_ICONS:
        p = MENU_ICONS_DIR / f'icon_{key}.png'
        if p.exists():
            _item_model_files(files, 'menu', f'icon_{key}', p.read_bytes(), scale=1.125)

    # 4) Íconos HD 72x72 de UI compartidos (astral:ui_r/<key>)
    for key in UI_ICON_SPECS:
        p = UI_ICONS_DIR / f'{key}.png'
        if p.exists():
            _item_model_files(files, 'ui_r', key, p.read_bytes(), scale=1.125)

    return files, default_providers


def export_all(build_previews_flag=True):
    PANELS_DIR.mkdir(parents=True, exist_ok=True)
    MENU_ICONS_DIR.mkdir(parents=True, exist_ok=True)
    UI_ICONS_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    DELTA_OUT.parent.mkdir(parents=True, exist_ok=True)

    # 1) Menú Astral (01)
    m_im = build_menu_astral()
    m_im.save(PANELS_DIR / 'menu_astral.png')
    if build_previews_flag:
        _save_preview('menu-astral', REF_DIR / '01-menu-astral.webp', m_im)

    # 2) 29 ventanas de plugins
    for wid, spec in WINDOW_SPECS.items():
        im = build_window(wid)
        im.save(PANELS_DIR / f'{wid}.png')
        if build_previews_flag:
            _save_preview(wid.replace('_', '-'), REF_DIR / spec['ref'], im)

    # 3) 11 páginas de Guía Astral
    for sid, title_text, illus_ref in GUIA_SYSTEMS:
        im = build_guia_system_panel(sid, title_text, illus_ref)
        im.save(PANELS_DIR / f'guia_sys_{sid}.png')
    if build_previews_flag:
        _save_preview('guia-sets-ascender', REF_DIR / '21-guia-sets-ascender.webp',
                      Image.open(PANELS_DIR / 'guia_sys_sets.png').convert('RGBA'))

    # 4) Íconos 72x72 nuevos para Menú Astral
    for key, (ref_name, c, r, tt, bt, st) in NEW_MENU_ICONS.items():
        ic = _crop_cell_icon(ref_name, c, r, top_trim=tt, bot_trim=bt, side_trim=st, gold_frame=True)
        ic.save(MENU_ICONS_DIR / f'icon_{key}.png')

    # 5) Íconos 72x72 de UI compartidos
    for key, (ref_name, c, r, tt, bt, st) in UI_ICON_SPECS.items():
        grid_ov = None
        for spec in WINDOW_SPECS.values():
            if spec['ref'] == ref_name and 'grid' in spec:
                grid_ov = spec['grid']
                break
        ic = _crop_cell_icon(ref_name, c, r, grid_override=grid_ov, top_trim=tt, bot_trim=bt, side_trim=st, gold_frame=False)
        ic.save(UI_ICONS_DIR / f'{key}.png')
    # 09/12: los recortes de arriba quedaban corridos/cortados. botones_ui.py los rehace centrados sobre placa
    # (estilo Menu Astral) desde ui_icons_origen/ y pisa UI_ICONS_DIR.
    import botones_ui
    botones_ui.build()

    # 6) Empaquetar build/rediseno/pack-delta.zip (assets/astral/*)
    files, _ = assets()
    with zipfile.ZipFile(DELTA_OUT, 'w', zipfile.ZIP_DEFLATED) as z:
        for path in sorted(files):
            z.writestr(path, files[path])

    print(f'Rediseño exportado: 1 Menú Astral + {len(WINDOW_SPECS)} ventanas + {len(GUIA_SYSTEMS)} Guía + '
          f'{len(NEW_MENU_ICONS)} íconos menú 72px + {len(UI_ICON_SPECS)} íconos UI 72px -> {DELTA_OUT.name}')


def _save_preview(slug, ref_path, rendered_im):
    """Guarda comparativa lado a lado (referencia a la izquierda, fondo Minecraft 448x560 a la derecha)."""
    ref = Image.open(ref_path).convert('RGBA')
    target_h = 560
    rw = int(round(ref.width * target_h / ref.height))
    ref_rs = ref.resize((rw, target_h), Image.Resampling.LANCZOS)

    # Fondo oscuro estilo Minecraft detrás del cofre + texto 'Inventario' simulado
    mc_bg = Image.new('RGBA', rendered_im.size, (22, 20, 28, 255))
    mc_bg.alpha_composite(rendered_im)
    md = ImageDraw.Draw(mc_bg)
    md.text((34 * K, (FIN + 5) * K), 'Inventario', font=_load_font(12, bold=False), fill=(58, 58, 58, 255))

    pad = 16
    hdr = 34
    canvas = Image.new('RGBA', (rw + rendered_im.width + pad * 3, target_h + hdr + pad * 2), (16, 15, 22, 255))
    cd = ImageDraw.Draw(canvas)
    f = _load_font(16, bold=True)
    cd.text((pad, 8), f'REFERENCIA: {ref_path.name}', font=f, fill=(245, 215, 130, 255))
    cd.text((rw + pad * 2, 8), f'MINECRAFT HD 2x (448x560): {slug}', font=f, fill=(140, 235, 200, 255))
    canvas.alpha_composite(ref_rs, (pad, hdr + pad // 2))
    canvas.alpha_composite(mc_bg, (rw + pad * 2, hdr + pad // 2))
    canvas.save(PREVIEW_DIR / f'rediseno-{slug}.png')


def build_final(base_zip, expected_base_sha1, out_zip):
    """Arma el pack FINAL privado sobre base_zip (ej. FINAL-correcciones-1.zip) aplicando sólo el delta del rediseño."""
    import hashlib
    import menu_ui
    import guia_cofre
    import guia_expansion
    import guia_nuevo
    import pack_audit

    base_zip = Path(base_zip).resolve()
    out_zip = Path(out_zip).resolve()
    raw_base = base_zip.read_bytes()
    actual_sha1 = hashlib.sha1(raw_base).hexdigest()
    if expected_base_sha1 and actual_sha1 != expected_base_sha1.lower():
        raise ValueError(f'Base SHA-1 distinto: {actual_sha1} != {expected_base_sha1}')

    with zipfile.ZipFile(base_zip) as z:
        files = {n: z.read(n) for n in z.namelist() if not n.endswith('/')}
    original = dict(files)

    # 1) Delta de rediseno_menus (29 fuentes dedicadas r_*, 11 páginas Guía 0xF500..0xF5FF, 12 íconos menú + 76 íconos UI 72x72)
    r_files, r_providers = assets()
    # 2) Delta de menu_ui HD 2x (principal_hd_0..5 + 0xEA02 / 0xEA20..0xEA2D)
    m_files, m_providers = menu_ui.assets()
    m_hd_files = {k: v for k, v in m_files.items() if 'principal_hd_' in k}
    # Extraer solo los providers nuevos de menu_ui HD (0xEA20.. y ADV112 0xEA02)
    m_hd_providers = []
    for p in m_providers:
        if p.get('type') == 'bitmap' and 'principal_hd_' in p.get('file', ''):
            m_hd_providers.append(p)
        elif p.get('type') == 'space':
            adv = {k: v for k, v in p.get('advances', {}).items() if ord(k) in (0xEA02, *range(0xEA28, 0xEA2E))}
            if adv:
                m_hd_providers.append({'type': 'space', 'advances': adv})
    # 3) Delta de Guía Astral: 4 páginas índice expandido (0xE380..0xE3FF) + página pública 3 actualizada ('Vacio' sin 'Novedades')
    g_files, g_providers = {}, []
    data = guia_cofre.load()
    from guia_ampliacion import extend_source
    data_ext = extend_source(data)
    guia_expansion.assets(g_files, g_providers, data)
    # También regenerar nueva2 (página 3 pública sin 'Novedades')
    g_pub_files, _ = {}, []
    guia_nuevo.assets(g_pub_files, [])
    for k, v in g_pub_files.items():
        if 'nueva2_' in k:
            g_files[k] = v

    delta = {}
    delta.update(r_files)
    delta.update(m_hd_files)
    delta.update(g_files)
    pack_audit.relocate_model_textures(delta)
    files.update(delta)

    # 4) Inyectar o actualizar en sitio los providers del rediseño en assets/minecraft/font/default.json
    #    Si la base ya tiene nuestros mismos rangos (p.ej. FINAL-correcciones-2.zip), se reemplazan en sitio
    #    para sincronizar los avances (space) con el ancho real tras recortar el borde externo; cualquier otro
    #    rango PUA sigue protegido contra colisiones.
    default_path = 'assets/minecraft/font/default.json'
    font = json.loads(files[default_path])
    managed_cps = set()
    managed_files = set()
    new_providers = list(r_providers) + list(m_hd_providers) + list(g_providers)
    for p in new_providers:
        if p.get('file'):
            managed_files.add(p['file'])
        for row in p.get('chars', []):
            for ch in row:
                managed_cps.add(ord(ch))
        for k in p.get('advances', {}):
            if len(k) == 1:
                managed_cps.add(ord(k))

    cleaned_providers = []
    for p in font.get('providers', []):
        if p.get('type') == 'bitmap' and p.get('file') in managed_files:
            continue
        if p.get('type') == 'space' and p.get('advances'):
            rem_adv = {k: v for k, v in p['advances'].items() if not (len(k) == 1 and ord(k) in managed_cps)}
            if not rem_adv:
                continue
            p = dict(p, advances=rem_adv)
        cleaned_providers.append(p)

    existing_cps = set()
    for p in cleaned_providers:
        for row in p.get('chars', []):
            for ch in row:
                existing_cps.add(ord(ch))
        for k in p.get('advances', {}):
            if len(k) == 1:
                existing_cps.add(ord(k))

    new_cps = set()
    for p in new_providers:
        for row in p.get('chars', []):
            for ch in row:
                cp = ord(ch)
                if cp in existing_cps or cp in new_cps:
                    raise ValueError(f'Colisión PUA detectada en default.json: 0x{cp:04X}')
                new_cps.add(cp)
        for k in p.get('advances', {}):
            if len(k) == 1:
                cp = ord(k)
                if cp in existing_cps or cp in new_cps:
                    raise ValueError(f'Colisión space PUA detectada en default.json: 0x{cp:04X}')
                new_cps.add(cp)

    cleaned_providers.extend(new_providers)
    font['providers'] = cleaned_providers
    files[default_path] = (json.dumps(font, ensure_ascii=False, indent=2) + '\n').encode('utf-8')

    changed = set(delta) | {default_path}
    assert all(files[n] == b for n, b in original.items() if n not in changed)

    out_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_zip, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(files):
            z.writestr(n, files[n])

    # Auditar el ZIP FINAL completo
    pack_audit.audit(out_zip)
    out_bytes = out_zip.read_bytes()
    sha1 = hashlib.sha1(out_bytes).hexdigest()
    sha256 = hashlib.sha256(out_bytes).hexdigest()
    receipt = {
        'base': base_zip.name,
        'base_sha1': actual_sha1,
        'final': out_zip.name,
        'final_sha1': sha1,
        'final_sha256': sha256,
        'entries': len(files),
        'changed_entries': len(changed),
        'new_default_pua_count': len(new_cps),
        'remote_verified': False,
    }
    out_zip.with_suffix('.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    print(f'FINAL generado y auditado: {out_zip.name}')
    print(f'  SHA-1:   {sha1}')
    print(f'  SHA-256: {sha256}')
    print(f'  Entradas: {len(files)} ({len(changed)} actualizadas, {len(new_cps)} glifos PUA nuevos, 0 choques)')
    return receipt


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--final':
        base = Path(sys.argv[2]) if len(sys.argv) > 2 else (
            ROOT / '.local/terceros/AstralRPG-privado/build/entregas/expansion-final/FINAL-correcciones-2.zip'
        )
        out = Path(sys.argv[3]) if len(sys.argv) > 3 else (
            ROOT / '.local/terceros/AstralRPG-privado/build/entregas/expansion-final/FINAL-borde-ventanas-09-12.zip'
        )
        expected = sys.argv[4] if len(sys.argv) > 4 else (
            'da6500442b69cbfc20f780db807cfa3514c3d80d' if base.name == 'FINAL-correcciones-2.zip' else None
        )
        build_final(base, expected, out)
    else:
        export_all(build_previews_flag=True)
