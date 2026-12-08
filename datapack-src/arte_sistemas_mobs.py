# -*- coding: utf-8 -*-
"""Modelos 3D BetterModel (.bbmodel) de los 4 Jefes de Caza (E4) y la Maestra del Gremio (NPC lobby).

Segunda vuelta de calidad (08/12/2026):
- Pintura pixel-art limpia con degradados suaves con desplazamiento de tono (luz arriba, sombra abajo,
  bordes de oclusion ambiental y brillos nitidos), sin ruido moteado al azar.
- Geometria esculpida de alta densidad (190-300+ cubos en jefes, ~95 en la Maestra del Gremio) con
  biseles, capas de pelaje/placas, piezas chicas y extremidades articuladas.
- Conserva 100% IDs, nombres de archivos, animaciones, b_astral_hitbox, mtag_nombre y tamanos jugables.
"""
import math
import os
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MOBS_DIR = HERE / 'mobs'
for _p in (str(HERE), str(MOBS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bbmodel import Model, hexc, uid, save  # noqa: E402
from animaciones import kf, wave, bob  # noqa: E402
from creatures_tanda3c import PixelModel, shade, rgba  # noqa: E402
from build_models import preview3d  # noqa: E402

SIDES = ('north', 'south', 'east', 'west')
FK = {'up': 1.10, 'down': 0.70, 'north': 1.0, 'south': 0.92, 'east': 0.88, 'west': 0.88}

BEFORE_COUNTS_BOSSES = {
    'astral_rey_colmena': 83,
    'astral_lobo_eclipse': 62,
    'astral_senor_brasas': 44,
    'astral_coloso_vacio': 35,
    'astral_npc_maestra_gremio': 40,
}


def swing(amp, speed=1.0, phase=0):
    return f"math.sin(q.anim_time * 360 * {round(speed, 4)} + {phase}) * {amp}"


# ==============================================================================
# UTILIDADES DE COLOR Y SHADERS PIXEL-ART LIMPIOS (degradados + AO + brillos)
# ==============================================================================
def _rgb(c):
    return hexc(c) if isinstance(c, str) else tuple(c[:3])


def lerp_rgb(c1, c2, t):
    t = max(0.0, min(1.0, t))
    a, b = _rgb(c1), _rgb(c2)
    return (int(a[0] + (b[0] - a[0]) * t),
            int(a[1] + (b[1] - a[1]) * t),
            int(a[2] + (b[2] - a[2]) * t))


def ramp3(top, mid, bot, t):
    if t <= 0.5:
        return lerp_rgb(top, mid, t * 2.0)
    return lerp_rgb(mid, bot, (t - 0.5) * 2.0)


def p_grad(top, mid, bot, hi=None, rim=None, jitter=0.014, seed=0):
    """Degradado suave direccional (luz arriba, sombra abajo, bisel superior y AO en bordes)."""
    def fn(f):
        rng = random.Random(f'g/{seed}/{f.cube["from"]}/{f.face}')
        k0 = FK[f.face]
        for y in range(f.h):
            t = y / max(1, f.h - 1) if f.face in SIDES else (0.18 if f.face == 'up' else 0.88)
            base_row = ramp3(top, mid, bot, t)
            for x in range(f.w):
                c = base_row
                is_edge = f.w > 2 and f.h > 2 and (x == 0 or x == f.w - 1 or y == 0 or y == f.h - 1)
                if f.face in SIDES and y == 0 and f.h >= 3 and hi:
                    c = lerp_rgb(c, hi, 0.45)
                elif f.face == 'up' and (x == 0 or y == 0) and f.w >= 3 and f.h >= 3 and hi:
                    c = lerp_rgb(c, hi, 0.35)
                elif is_edge:
                    c = lerp_rgb(c, rim or bot, 0.35 if y == f.h - 1 else 0.22)
                n = 1.0 + rng.uniform(-jitter, jitter)
                f.set(x, y, shade(c, k0 * n))
    return fn


def p_fur_layered(pal5, tip=None, seed=0):
    """Pelaje limpio estilo Yeti (FurModel): mechones verticales de 1-2px con degradado hacia la punta, cero ruido."""
    c_ramp = [_rgb(c) for c in pal5]
    tip_rgb = _rgb(tip) if tip else None

    def fn(f):
        rng = random.Random(f'fl/{seed}/{f.cube["from"]}/{f.face}')
        if f.face == 'up':
            for y in range(f.h):
                for x in range(f.w):
                    t = 0.25 if (x + y) % 3 else 0.0
                    f.set(x, y, lerp_rgb(c_ramp[0], c_ramp[1], t))
            return
        if f.face == 'down':
            f.fill(c_ramp[4])
            return
        # Definir mechones suaves por columna (sin salt-and-pepper)
        cols = []
        tone = 1
        for x in range(f.w):
            if x % 2 == 0 or rng.random() < 0.35:
                tone = rng.choice((0, 1, 1, 2))
            gap = rng.random() < 0.26
            gap_y = rng.randint(max(1, f.h // 3), max(1, f.h - 1))
            cols.append((tone, gap, gap_y))
        for x in range(f.w):
            tone, gap, gap_y = cols[x]
            for y in range(f.h):
                vy = y / max(1, f.h - 1)
                idx = tone + (1 if vy > 0.55 else 0) + (1 if vy > 0.85 else 0)
                if gap and y >= gap_y:
                    idx += 1
                col = c_ramp[min(4, idx)]
                if tip_rgb and f.h >= 3 and y >= f.h - 2 and not gap and (x % 2 == 0):
                    col = lerp_rgb(col, tip_rgb, 0.65 if y == f.h - 1 else 0.32)
                f.set(x, y, shade(col, FK[f.face]))
    return fn


def p_glow(col, core=None, edge=None):
    """Emisivo con degradado radial suave hacia el nucleo brillante."""
    c_mid = _rgb(col)
    c_core = _rgb(core) if core else lerp_rgb(c_mid, '#ffffff', 0.65)
    c_edge = _rgb(edge) if edge else shade(c_mid, 0.62)

    def fn(f):
        cx, cy = (f.w - 1) / 2.0, (f.h - 1) / 2.0
        rmax = max(1.0, math.hypot(cx, cy))
        for y in range(f.h):
            for x in range(f.w):
                d = math.hypot(x - cx, y - cy) / rmax
                if f.w >= 3 and f.h >= 3 and (x == 0 or y == 0 or x == f.w - 1 or y == f.h - 1):
                    c = lerp_rgb(c_mid, c_edge, 0.7)
                elif d < 0.45:
                    c = lerp_rgb(c_core, c_mid, d / 0.45)
                else:
                    c = lerp_rgb(c_mid, c_edge, (d - 0.45) / 0.55)
                f.set(x, y, c)
    return fn


def p_crystal(top='#f5d0ff', mid='#b646ff', bot='#4b108c', spec='#ffffff'):
    """Cristal facetado con banda diagonal de luz y bordes oscuros."""
    def fn(f):
        k0 = FK[f.face]
        for y in range(f.h):
            for x in range(f.w):
                t = (x + y * 1.3) / max(1.0, f.w + f.h * 1.3 - 2)
                c = ramp3(top, mid, bot, t)
                if f.w >= 3 and f.h >= 3:
                    if abs(x - y) <= 0 and y < f.h * 0.65:
                        c = lerp_rgb(c, spec, 0.72)
                    elif x == 0 or y == 0:
                        c = lerp_rgb(c, spec, 0.38)
                    elif x == f.w - 1 or y == f.h - 1:
                        c = lerp_rgb(c, bot, 0.65)
                f.set(x, y, shade(c, max(0.85, k0)))
    return fn


def p_chitin_plate(top='#4a362a', mid='#2c1e18', bot='#150e0b', hi='#735542', honey_top=False):
    """Quitina brillante con bisel de luz arriba, degradado suave y opcional glaseado de miel arriba."""
    def fn(f):
        rng = random.Random(f'cp/{f.cube["from"]}/{f.face}')
        k0 = FK[f.face]
        for y in range(f.h):
            t = y / max(1, f.h - 1) if f.face in SIDES else (0.15 if f.face == 'up' else 0.9)
            row_c = ramp3(top, mid, bot, t)
            for x in range(f.w):
                c = row_c
                if f.face in SIDES and f.h >= 4:
                    if y == 1:
                        c = lerp_rgb(c, hi, 0.52)
                    elif y == f.h - 1:
                        c = lerp_rgb(c, bot, 0.55)
                    elif (y % 4 == 3) and f.h >= 6:
                        c = lerp_rgb(c, bot, 0.28)
                elif f.face == 'up' and f.w >= 3 and f.h >= 3:
                    edge_d = min(x, y, f.w - 1 - x, f.h - 1 - y)
                    if edge_d == 0:
                        c = lerp_rgb(c, bot, 0.35)
                    elif edge_d == 1:
                        c = lerp_rgb(c, hi, 0.42)
                f.set(x, y, shade(c, k0 * (1.0 + rng.uniform(-0.015, 0.015))))
        if honey_top and f.face in SIDES and f.h >= 4 and f.w >= 3:
            for x in range(f.w):
                dl = 1 + ((x * 5 + 3) % max(2, min(4, f.h // 2)))
                if (x + 1) % 3 != 0:
                    for yy in range(min(dl, f.h)):
                        hc = '#ffe258' if yy == dl - 1 else ('#ffae1a' if yy == 0 else '#e37e0c')
                        f.set(x, yy, hc)
    return fn


def p_honeycomb_rich(wall='#662e06', deep='#c76608', mid='#f29c14', bright='#ffdf4a', spec='#fff8c2'):
    """Celdas hexagonales nitidas y legibles con miel brillante en relieve."""
    def fn(f):
        k0 = max(0.82, FK[f.face])
        for y in range(f.h):
            for x in range(f.w):
                # Rejilla hexagonal escalonada de 5x4 px por celda
                row = y // 4
                ox = 2 if (row % 2) else 0
                cx = (x + ox) % 5
                cy = y % 4
                is_wall = (cx == 0) or (cy == 0 and cx in (0, 1, 4)) or (cy == 3 and cx in (0, 4))
                if is_wall:
                    c = wall
                elif cy == 1 and cx == 2:
                    c = spec
                elif cy == 1 and cx in (1, 3):
                    c = bright
                elif cy == 2 and cx in (2, 3):
                    c = mid
                else:
                    c = deep
                f.set(x, y, shade(c, k0))
    return fn


def p_volcanic_plate(top='#3a313e', mid='#231d27', bot='#110d14', hi='#574a5e', cracks=0,
                     lava_hi='#fff49e', lava_mid='#ff8814', lava_lo='#a82200'):
    """Roca basaltica biselada con degradado limpio y grietas de lava graduadas (sin puntos al azar)."""
    def fn(f):
        rng = random.Random(f'vp/{f.cube["from"]}/{f.face}')
        k0 = FK[f.face]
        for y in range(f.h):
            t = y / max(1, f.h - 1) if f.face in SIDES else (0.15 if f.face == 'up' else 0.9)
            row_c = ramp3(top, mid, bot, t)
            for x in range(f.w):
                c = row_c
                if f.w >= 3 and f.h >= 3:
                    if y == 0 or (f.face == 'up' and x == 0):
                        c = lerp_rgb(c, hi, 0.42)
                    elif y == f.h - 1 or x == f.w - 1 or x == 0:
                        c = lerp_rgb(c, bot, 0.48)
                # Sutil bloqueado de roca tallada sin ruido sucio
                if f.w >= 6 and f.h >= 6 and ((y == f.h // 2 and 1 <= x <= f.w - 2) or (x == f.w // 2 and y > f.h // 2)):
                    c = lerp_rgb(c, bot, 0.38)
                f.set(x, y, shade(c, k0 * (1.0 + rng.uniform(-0.015, 0.015))))
        if cracks > 0 and f.w >= 5 and f.h >= 5 and f.face != 'down':
            for ci in range(cracks):
                x = rng.randint(1, f.w - 2)
                y = rng.randint(1, f.h - 2)
                ln = rng.randint(3, max(4, (f.w + f.h) // 2))
                dx = rng.choice((-1, 1))
                dy = rng.choice((-1, 1))
                for s in range(ln):
                    # Halo naranja alrededor del nucleo caliente
                    for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        nx, ny = x + ox, y + oy
                        if 0 <= nx < f.w and 0 <= ny < f.h:
                            f.set(nx, ny, lava_lo)
                    c = lava_hi if (ln // 3 <= s <= 2 * ln // 3) else lava_mid
                    f.set(x, y, c)
                    if rng.random() < 0.65:
                        x = max(1, min(f.w - 2, x + dx))
                    if rng.random() < 0.65:
                        y = max(1, min(f.h - 2, y + dy))
    return fn


def p_void_plate(top='#2e2248', mid='#19122a', bot='#0b0714', hi='#4d3a78',
                 rune=False, rune_col='#c252ff', rune_core='#f8d8ff'):
    """Obsidiana del Vacio con bisel limpio y runa geometrica opcional (solo en placas clave)."""
    def fn(f):
        rng = random.Random(f'vd/{f.cube["from"]}/{f.face}')
        k0 = FK[f.face]
        for y in range(f.h):
            t = y / max(1, f.h - 1) if f.face in SIDES else (0.15 if f.face == 'up' else 0.9)
            row_c = ramp3(top, mid, bot, t)
            for x in range(f.w):
                c = row_c
                if f.w >= 3 and f.h >= 3:
                    if y == 0 or (f.face == 'up' and x == 0):
                        c = lerp_rgb(c, hi, 0.45)
                    elif y == f.h - 1 or x == 0 or x == f.w - 1:
                        c = lerp_rgb(c, bot, 0.50)
                f.set(x, y, shade(c, k0 * (1.0 + rng.uniform(-0.012, 0.012))))
        if rune and f.face in SIDES and f.w >= 5 and f.h >= 6:
            cx, cy = f.w // 2, f.h // 2
            # Simbolo runico simetrico limpio (eje central + chevrones)
            for dy in range(-2, 3):
                if 1 <= cy + dy < f.h - 1:
                    f.set(cx, cy + dy, rune_core if abs(dy) <= 1 else rune_col)
            for sx in (-1, 1):
                if 1 <= cx + sx < f.w - 1 and 1 <= cy - 1 < f.h - 1:
                    f.set(cx + sx, cy - 1, rune_col)
                if 1 <= cx + sx < f.w - 1 and 1 <= cy + 1 < f.h - 1:
                    f.set(cx + sx, cy + 1, rune_col)
    return fn


def p_noise(base, hi=None, lo=None, seed=0, grad=0.14, blobs=12, edge=0.86):
    """Compatibilidad mejorada: degradado suave limpio (sin manchas feas al azar)."""
    b = _rgb(base)
    top = _rgb(hi) if hi else shade(b, 1.16)
    bot = _rgb(lo) if lo else shade(b, 0.78)
    return p_grad(top, b, bot, hi=shade(top, 1.08), rim=shade(bot, 0.82), jitter=0.016, seed=seed)


def p_magma_rock(rock='#221e25', rock_hi='#38313d', rock_lo='#131016', veins=0.22,
                 lava1='#ff5200', lava2='#ffaa18', lava3='#fff3a0'):
    cracks = 2 if veins >= 0.2 else (1 if veins > 0.08 else 0)
    return p_volcanic_plate(rock_hi, rock, rock_lo, hi=shade(rock_hi, 1.2), cracks=cracks,
                            lava_hi=lava3, lava_mid=lava2, lava_lo=lava1)


def p_seq(*fns):
    def fn(f):
        for g in fns:
            g(f)
    return fn


def p_on(faces, fn):
    faces = (faces,) if isinstance(faces, str) else faces
    return lambda f: fn(f) if f.face in faces else None


def p_rows(face, data, pal, ox=0, oy=0):
    return lambda f: f.rows(data, pal, ox, oy) if f.face == face else None


def cbox(m, bone, a, b, paint, rotation=None, origin=None, **faces):
    """Cubo PixelModel con pintura limpia por cara."""
    a2 = [min(a[k], b[k]) for k in range(3)]
    b2 = [max(a[k], b[k]) for k in range(3)]
    art = {'*': paint}
    art.update(faces)
    m.cube(bone, a2, b2, '#808080', art=art, rotation=rotation, origin=origin)


def cmirror(m, bone, a, b, paint, rotation=None, origin=None, **faces):
    """Agrega un cubo y su espejo en X."""
    cbox(m, bone, a, b, paint, rotation=rotation, origin=origin, **faces)
    ra = (-b[0], a[1], a[2])
    rb = (-a[0], b[1], b[2])
    rot = (rotation[0], -rotation[1], -rotation[2]) if rotation else None
    org = (-origin[0], origin[1], origin[2]) if origin else None
    cbox(m, bone, ra, rb, paint, rotation=rot, origin=org, **faces)


def rbox(m, bone, a, b, paint, r=None, rotation=None, origin=None, **faces):
    """Caja esculpida con biseles redondeados (3 cajas achaflanadas superpuestas, estilo rcube)."""
    a2 = [min(a[k], b[k]) for k in range(3)]
    b2 = [max(a[k], b[k]) for k in range(3)]
    d = [b2[k] - a2[k] for k in range(3)]
    if r is None:
        r = min(min(d) * 0.22, 2.0)
    r = min(r, min(d) * 0.42)
    if r < 0.45:
        cbox(m, bone, a2, b2, paint, rotation=rotation, origin=origin, **faces)
        return
    org = origin or [(a2[k] + b2[k]) / 2.0 for k in range(3)]
    for axis in (0, 1, 2):
        lo = [a2[k] + (0.0 if k == axis else r) for k in range(3)]
        hi = [b2[k] - (0.0 if k == axis else r) for k in range(3)]
        cbox(m, bone, lo, hi, paint, rotation=rotation, origin=org, **(faces if axis == 2 else {}))


def rmirror(m, bone, a, b, paint, r=None, rotation=None, origin=None, **faces):
    rbox(m, bone, a, b, paint, r=r, rotation=rotation, origin=origin, **faces)
    ra = (-b[0], a[1], a[2])
    rb = (-a[0], b[1], b[2])
    rot = (rotation[0], -rotation[1], -rotation[2]) if rotation else None
    org = (-origin[0], origin[1], origin[2]) if origin else None
    rbox(m, bone, ra, rb, paint, r=r, rotation=rot, origin=org, **faces)


# ==============================================================================
# 1. REY DE LA COLMENA (~250+ cubos, arana gigante con abdomen panal + 8 patas 3 tramos)
# ==============================================================================
def rey_colmena():
    m = PixelModel('astral_rey_colmena', hitbox=((-26, 0, -24), (26, 44, 24)))
    chitin = p_chitin_plate('#52392a', '#312119', '#170f0c', '#7a5943', honey_top=True)
    chitin_d = p_chitin_plate('#3a271f', '#211612', '#100a08', '#5c4134', honey_top=False)
    chitin_hi = p_chitin_plate('#694b36', '#422d20', '#201510', '#946e52', honey_top=False)
    honey = p_honeycomb_rich()
    amber = p_glow('#ff9c14', '#ffe966', '#9e4404')
    amber_hi = p_glow('#ffd230', '#fffad0', '#c86208')
    eye_g = p_glow('#38ff2e', '#e2ffad', '#0f660c')
    venom = p_glow('#68ff3d', '#e4ffaa', '#1a7a10')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 17, 0), 'death_root')

    # --- Cefalotorax esculpido (caparazon en capas, placas laterales, cintura pedicelo)
    rbox(m, 'body', (-9.5, 13.5, -12.5), (9.5, 23.5, 5.5), chitin, r=1.8)
    rbox(m, 'body', (-8.0, 22.0, -11.0), (8.0, 26.8, 4.5), chitin_d, r=1.4)
    # Cresta dorsal con celdas doradas incrustadas en el cefalotorax
    rbox(m, 'body', (-5.2, 25.8, -8.5), (5.2, 29.0, 2.5), honey, r=0.9)
    cbox(m, 'body', (-3.2, 28.5, -6.5), (3.2, 30.2, 0.5), amber)
    # Esternon inferior oscuro
    cbox(m, 'body', (-7.2, 11.8, -9.5), (7.2, 14.0, 4.0), chitin_d)
    # Placas costales laterales + espinas dorsales del cefalotorax
    for i, z in enumerate((-9.0, -4.5, 0.0, 4.0)):
        cmirror(m, 'body', (7.5, 20.5, z - 1.4), (11.2, 24.8, z + 1.4), chitin_d,
                rotation=(0, -10, -28), origin=(8.2, 22.0, z))
        cmirror(m, 'body', (6.2, 24.5, z - 1.0), (8.6, 27.6 + (i % 2), z + 1.0), chitin_hi,
                rotation=(-12, 0, -18), origin=(6.8, 25.0, z))
    # Pedicelo (cintura estrecha que separa claramente cefalotorax y abdomen!)
    rbox(m, 'body', (-4.6, 15.8, 4.8), (4.6, 21.8, 10.2), chitin_d, r=1.0)
    cbox(m, 'body', (-5.4, 17.4, 6.2), (5.4, 20.2, 8.8), chitin_hi)

    # --- Abdomen gigante aracnido (forma organica ovoidal en 4 capas + panal hexagonal + costillas quitina)
    m.bone('abdomen', (0, 20.5, 9.5), 'body', rotation=(12, 0, 0))
    # Nucleo ovoidal del abdomen esculpido en capas suaves
    rbox(m, 'abdomen', (-10.8, 15.5, 9.5), (10.8, 31.5, 20.5), honey, r=2.0)
    rbox(m, 'abdomen', (-12.5, 16.5, 16.5), (12.5, 34.5, 31.0), honey, r=2.2)
    rbox(m, 'abdomen', (-10.0, 18.0, 29.0), (10.0, 32.0, 37.5), honey, r=2.0)
    rbox(m, 'abdomen', (-6.5, 19.5, 36.0), (6.5, 28.5, 41.5), chitin_d, r=1.4)
    # Domo superior de panal brillante escalonado
    rbox(m, 'abdomen', (-9.5, 32.5, 14.0), (9.5, 38.0, 30.5), honey, r=1.6)
    rbox(m, 'abdomen', (-6.8, 37.0, 17.5), (6.8, 41.2, 28.0), amber, r=1.2)
    # Costillas oscuras de quitina abrazando el abdomen como exoesqueleto
    for z, w, y_lo, y_hi in ((12.5, 11.8, 16.0, 32.5), (19.5, 13.5, 16.8, 35.2), (26.5, 13.0, 17.5, 34.0), (33.0, 10.6, 18.8, 31.5)):
        cmirror(m, 'abdomen', (w - 2.6, y_lo, z), (w + 0.8, y_hi - 3.0, z + 2.4), chitin_d,
                rotation=(8, 0, 10), origin=(w - 1.0, (y_lo + y_hi) / 2, z + 1.2))
        cbox(m, 'abdomen', (-w + 2.5, y_lo - 1.2, z), (w - 2.5, y_lo + 1.6, z + 2.4), chitin_d)
        cmirror(m, 'abdomen', (w - 5.2, y_hi - 2.5, z + 0.2), (w - 1.2, y_hi + 0.8, z + 2.2), chitin_hi,
                rotation=(0, 0, -28), origin=(w - 3.0, y_hi - 1.0, z + 1.2))
    # Celdas de panal sobresalientes en el lomo (cresta de colmena dorada luminosa)
    for cx, cy, cz, s, hh in (
        (-5.5, 38.5, 18.0, 2.2, 4.8), (3.5, 39.2, 19.5, 2.4, 5.8), (-1.2, 40.0, 23.5, 2.6, 6.2),
        (6.8, 34.8, 25.0, 2.0, 4.4), (-7.8, 33.8, 23.0, 2.0, 4.2), (0.8, 36.5, 28.5, 2.1, 4.6),
        (-4.5, 34.5, 14.0, 1.8, 3.8), (5.5, 35.0, 15.0, 1.8, 4.0),
    ):
        cbox(m, 'abdomen', (cx - s, cy, cz - s), (cx + s, cy + hh, cz + s), honey)
        cbox(m, 'abdomen', (cx - s * 0.65, cy + hh - 0.8, cz - s * 0.65), (cx + s * 0.65, cy + hh + 1.0, cz + s * 0.65), amber_hi)
    # Gotas brillantes de miel cayendo del abdomen
    for gx, gy, gz, ln in ((-9.2, 16.0, 15.0, 5.2), (8.8, 16.0, 18.5, 6.0), (-4.0, 15.2, 24.5, 6.8),
                           (5.2, 15.8, 28.0, 5.5), (-7.5, 17.0, 31.5, 4.5), (1.5, 16.5, 13.0, 4.2)):
        cbox(m, 'abdomen', (gx - 0.8, gy - ln, gz - 0.8), (gx + 0.8, gy + 0.5, gz + 0.8), amber)
        cbox(m, 'abdomen', (gx - 1.1, gy - ln - 1.4, gz - 1.1), (gx + 1.1, gy - ln + 0.4, gz + 1.1), amber_hi)
    # Hileras traseras (spinnerets de arana)
    cmirror(m, 'abdomen', (1.8, 20.5, 40.5), (4.2, 23.2, 44.5), chitin_d, rotation=(-12, 12, 0), origin=(3.0, 21.8, 41.0))

    # --- Cabeza aracnida feroz con 8 ojos verde esmeralda, pedipalpos y queliceros venenosos
    m.bone('head', (0, 18.0, -12.0), 'body')
    rbox(m, 'head', (-8.6, 12.8, -22.5), (8.6, 23.6, -11.0), chitin, r=1.5)
    rbox(m, 'head', (-6.8, 22.5, -20.5), (6.8, 26.2, -12.5), chitin_d, r=1.0)
    # Placa frontal de miel y cejas quitinosas
    cbox(m, 'head', (-4.2, 25.4, -19.2), (4.2, 27.6, -14.2), amber)
    cmirror(m, 'head', (1.4, 21.4, -23.4), (6.4, 23.2, -21.2), chitin_d, rotation=(10, 0, -14), origin=(3.8, 22.2, -22.2))
    # 8 ojos verdes brillantes en cuencas oscuras (2 grandes centrales + 2 medios + 4 chicos)
    cmirror(m, 'head', (1.6, 17.4, -23.1), (5.2, 21.0, -21.8), chitin_d)
    cmirror(m, 'head', (2.1, 17.9, -23.6), (4.7, 20.5, -22.2), eye_g)
    cmirror(m, 'head', (5.6, 18.6, -22.9), (7.8, 20.8, -21.6), eye_g)
    cmirror(m, 'head', (1.0, 21.4, -23.0), (2.7, 23.0, -21.8), eye_g)
    cmirror(m, 'head', (6.4, 15.8, -22.4), (8.1, 17.5, -21.2), eye_g)
    # Pedipalpos articulados a los lados de la boca
    cmirror(m, 'head', (6.8, 12.5, -26.5), (9.6, 15.5, -20.5), chitin_d, rotation=(14, -18, 0), origin=(8.0, 14.0, -21.0))
    cmirror(m, 'head', (6.2, 9.5, -30.5), (8.6, 12.8, -25.5), chitin_hi, rotation=(28, -8, 0), origin=(7.5, 11.5, -26.0))
    # Queliceros articulados + colmillos venenosos brillantes
    for b, sx in (('mand_l', 1), ('mand_r', -1)):
        m.bone(b, (3.8 * sx, 14.0, -21.5), 'head')
        x0, x1 = sorted((1.4 * sx, 5.4 * sx))
        rbox(m, b, (x0, 9.6, -26.8), (x1, 15.2, -21.0), chitin_d, r=0.6)
        fx0, fx1 = sorted((2.0 * sx, 4.2 * sx))
        cbox(m, b, (fx0, 6.2, -28.0), (fx1, 10.6, -25.4), chitin_hi, rotation=(16, 0, -10 * sx), origin=(3.1 * sx, 10.0, -26.4))
        cbox(m, b, (min(1.6 * sx, 3.2 * sx), 4.8, -28.4), (max(1.6 * sx, 3.2 * sx), 7.2, -26.6), venom)
    cbox(m, 'head', (-0.8, 6.2, -24.4), (0.8, 12.2, -23.0), venom)  # gota de veneno verde

    # --- 8 PATAS ARTICULADAS EN 3 TRAMOS (coxa -> femur espinoso -> rodilla miel -> tibia -> garra tarsal)
    leg_specs = [
        (1, -9.0, -38, 16.5, 31.0, 32.5),
        (2, -3.0, -14, 18.5, 33.5, 36.0),
        (3, 3.2, 14, 18.5, 32.5, 35.0),
        (4, 9.2, 36, 16.5, 30.0, 31.5),
    ]
    walk_ch = {}
    idle_ch = {
        'body': {'position': (0, wave(0.8, 0.38), 0)},
        'abdomen': {'rotation': ('12+' + wave(3.5, 0.38, 40), 0, 0), 'scale': (1, '1+math.sin(q.anim_time*140)*0.025', 1)},
        'head': {'rotation': (wave(3, 0.38, 90), wave(4, 0.25), 0)},
        'mand_l': {'rotation': (wave(7, 0.75), 0, wave(5, 0.75))},
        'mand_r': {'rotation': (wave(7, 0.75, 180), 0, wave(-5, 0.75))},
    }
    for idx, z0, yaw_deg, k_dx, ky, f_dx in leg_specs:
        for side, sx in (('l', 1), ('r', -1)):
            bn = f'leg_{side}{idx}'
            hx, hy = 8.4 * sx, 18.5
            m.bone(bn, (hx, hy, z0), 'body', rotation=(0, yaw_deg * sx, 0))
            # Coxa / articulacion de cadera
            cbox(m, bn, (hx - 2.6, hy - 2.8, z0 - 2.6), (hx + 2.6, hy + 2.8, z0 + 2.6), chitin_d)
            # Tramo 1: Femur robusto inclinado hacia arriba + placa de armadura dorsal + espinas
            kx = (8.4 + k_dx) * sx
            fem_len = math.hypot(k_dx, ky - hy)
            fem_ang = math.degrees(math.atan2(ky - hy, k_dx)) * sx
            fx_lo, fx_hi = sorted((hx, hx + fem_len * sx))
            cbox(m, bn, (fx_lo, hy - 2.2, z0 - 2.2), (fx_hi, hy + 2.2, z0 + 2.2), chitin,
                 rotation=(0, 0, fem_ang), origin=(hx, hy, z0))
            cbox(m, bn, (min(hx + 3 * sx, hx + (fem_len - 2) * sx), hy + 1.8, z0 - 1.6),
                 (max(hx + 3 * sx, hx + (fem_len - 2) * sx), hy + 3.4, z0 + 1.6), chitin_d,
                 rotation=(0, 0, fem_ang), origin=(hx, hy, z0))
            # Pelos/pinchos en el femur
            for frac in (0.35, 0.68):
                px = hx + k_dx * frac * sx
                py = hy + (ky - hy) * frac
                cbox(m, bn, (px - 0.8, py + 1.5, z0 - 0.8), (px + 0.8, py + 4.4, z0 + 0.8), chitin_hi,
                     rotation=(0, 0, -25 * sx), origin=(px, py + 1.8, z0))
            # Rodilla articulada con caparazon y nucleo de miel brillante
            rbox(m, bn, (kx - 3.0, ky - 2.9, z0 - 3.0), (kx + 3.0, ky + 3.1, z0 + 3.0), chitin_d, r=0.7)
            cbox(m, bn, (kx - 2.3, ky + 1.2, z0 - 2.3), (kx + 2.3, ky + 4.3, z0 + 2.3), amber_hi)

            # Tramo 2 + 3: Tibia larga bajando + anillo medio + tarso afilado con garras
            low = f'{bn}_low'
            m.bone(low, (kx, ky, z0), bn)
            mid_dx = (f_dx - k_dx) * 0.56
            mx = kx + mid_dx * sx
            my = ky * 0.42
            tib1_len = math.hypot(mid_dx, ky - my)
            tib1_ang = math.degrees(math.atan2(mid_dx, ky - my)) * sx
            cbox(m, low, (kx - 2.1, ky - tib1_len, z0 - 2.1), (kx + 2.1, ky, z0 + 2.1), chitin,
                 rotation=(0, 0, tib1_ang), origin=(kx, ky, z0))
            # Gota de miel colgando de la rodilla
            cbox(m, low, (kx - 0.9, ky - 7.5, z0 - 0.9), (kx + 0.9, ky - 2.2, z0 + 0.9), amber)
            # Anillo articular entre tibia y tarso + pinchos laterales
            cbox(m, low, (mx - 2.2, my - 1.6, z0 - 2.2), (mx + 2.2, my + 1.8, z0 + 2.2), chitin_d)
            cbox(m, low, (mx - 0.9, my + 0.5, z0 - 0.9), (mx + 3.2 * sx if sx > 0 else mx + 0.9, my + 2.2, z0 + 0.9),
                 amber if idx % 2 == 0 else chitin_hi)
            # Tramo 3: Tarso afilado hasta el suelo (fx, 0)
            fx = (8.4 + f_dx) * sx
            tar_dx = (fx - mx) * sx
            tar_len = math.hypot(tar_dx, my)
            tar_ang = math.degrees(math.atan2(tar_dx, my)) * sx
            cbox(m, low, (mx - 1.5, my - tar_len, z0 - 1.5), (mx + 1.5, my, z0 + 1.5), chitin_d,
                 rotation=(0, 0, tar_ang), origin=(mx, my, z0))
            # Punta de garra bifurcada en el piso
            cbox(m, low, (fx - 1.8, 0.0, z0 - 2.2), (fx + 1.8, 3.2, z0 + 2.2), chitin_d)
            cbox(m, low, (min(fx, fx + 3.4 * sx), 0.0, z0 - 1.1), (max(fx, fx + 3.4 * sx), 2.0, z0 + 1.1), chitin_hi)

            ph = 0 if (idx + (sx > 0)) % 2 == 0 else 180
            walk_ch[bn] = {'rotation': (0, f"{yaw_deg * sx}+" + wave(14 * sx, 1.0, ph), wave(10 * sx, 1.0, ph + 90))}
            walk_ch[low] = {'rotation': (0, 0, wave(-8 * sx, 1.0, ph))}

    walk_ch['body'] = {'position': (0, bob(1.4, 1.0), 0), 'rotation': (-2, 0, wave(3, 1.0))}
    walk_ch['abdomen'] = {'rotation': ('12+' + wave(4, 2.0), wave(4, 1.0), 0)}

    attack_ch = {
        'body': {'rotation': kf((0, 0, 0, 0), (0.28, 16, 0, 0), (0.48, -14, 0, 0), (0.85, 0, 0, 0)),
                 'position': kf((0, 0, 0, 0), (0.28, 0, 2.5, 1.5), (0.48, 0, -1.5, -4.5), (0.85, 0, 0, 0))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.28, -14, 0, 0), (0.48, 16, 0, 0), (0.85, 0, 0, 0))},
        'mand_l': {'rotation': kf((0, 0, 0, 0), (0.28, -20, -28, 0), (0.48, 22, 16, 0), (0.85, 0, 0, 0))},
        'mand_r': {'rotation': kf((0, 0, 0, 0), (0.28, -20, 28, 0), (0.48, 22, -16, 0), (0.85, 0, 0, 0))},
        'leg_l1': {'rotation': kf((0, 0, -38, 0), (0.28, 0, -20, -38), (0.48, 0, -44, 12), (0.85, 0, -38, 0))},
        'leg_r1': {'rotation': kf((0, 0, 38, 0), (0.28, 0, 20, 38), (0.48, 0, 44, -12), (0.85, 0, 38, 0))},
    }
    telarana_ch = {
        'body': {'rotation': kf((0, 0, 0, 0), (0.35, -18, 0, 0), (0.65, 10, 0, 0), (1.2, 0, 0, 0)),
                 'position': kf((0, 0, 0, 0), (0.35, 0, 1.5, 2), (0.65, 0, 0, -3), (1.2, 0, 0, 0))},
        'abdomen': {'rotation': kf((0, 12, 0, 0), (0.35, 34, 0, 0), (0.65, -8, 0, 0), (1.2, 12, 0, 0)),
                    'scale': kf((0, 1, 1, 1), (0.35, 1.15, 1.15, 1.15), (0.65, 0.94, 0.94, 1.05), (1.2, 1, 1, 1))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.35, 15, 0, 0), (0.65, -20, 0, 0), (1.2, 0, 0, 0))},
    }
    salto_ch = {
        'body': {'position': kf((0, 0, 0, 0), (0.32, 0, -5, 1), (0.62, 0, 14, -3), (0.85, 0, -4, -5), (1.3, 0, 0, 0)),
                 'rotation': kf((0, 0, 0, 0), (0.32, -12, 0, 0), (0.62, 18, 0, 0), (0.85, -16, 0, 0), (1.3, 0, 0, 0))},
        'abdomen': {'rotation': kf((0, 12, 0, 0), (0.32, 24, 0, 0), (0.62, -15, 0, 0), (0.85, 15, 0, 0), (1.3, 12, 0, 0))},
    }
    death_ch = {
        'death_root': {'rotation': kf((0, 0, 0, 0), (0.4, 0, 0, 55), (0.85, 0, 0, 155), (1.1, 0, 0, 172)),
                       'position': kf((0, 0, 0, 0), (0.4, 0, 8, 0), (0.85, 0, 26, 0), (1.1, 0, 28, 0))},
        'abdomen': {'scale': kf((0, 1, 1, 1), (1.1, 0.9, 0.85, 0.9))},
    }

    m.anim('idle', 2.6, idle_ch)
    m.anim('walk', 1.0, walk_ch)
    m.anim('attack', 0.85, attack_ch, loop='once')
    m.anim('telarana', 1.2, telarana_ch, loop='once')
    m.anim('salto_colmena', 1.3, salto_ch, loop='once')
    m.anim('death', 1.1, death_ch, loop='once')
    return m


# ==============================================================================
# 2. LOBO ECLIPSE (~230+ cubos, pelaje real en capas degradado violeta->plata, luna, runas)
# ==============================================================================
def lobo_eclipse():
    m = PixelModel('astral_lobo_eclipse', hitbox=((-18, 0, -28), (18, 48, 28)))
    # Paletas de pelaje suaves (NADA de bloques blancos tipo ropa!)
    fur_deep = p_fur_layered(('#3b2f58', '#2a2142', '#1d1630', '#140e24', '#0c0818'), seed='ld')
    fur_mid = p_fur_layered(('#574a78', '#41355e', '#2f2547', '#201834', '#140e24'), tip='#8e8ab0', seed='lm')
    fur_mane = p_fur_layered(('#8b86a8', '#6b658c', '#4c456e', '#342c52', '#211a38'), tip='#cfd4ea', seed='lmn')
    fur_tip = p_fur_layered(('#b0b4cc', '#8b8ea8', '#686888', '#4a4768', '#302c48'), tip='#e6ebf8', seed='lt')
    fur_rune = p_seq(fur_deep, p_on(('east', 'west'), lambda f: (
        # Glifo runico limpio en los costados musculosos
        f.rect(f.w // 2, 2, 1, max(3, f.h - 4), '#c452ff'),
        f.rect(f.w // 2, max(2, f.h // 2 - 1), 1, 2, '#f8d2ff'),
        f.rect(max(1, f.w // 2 - 2), max(2, f.h // 3), 4, 1, '#b846ff'),
        f.rect(max(1, f.w // 2 - 1), min(f.h - 2, f.h * 2 // 3), 3, 1, '#b846ff'),
    )))
    claw_c = p_grad('#3e354f', '#221c2e', '#0e0b16', hi='#64587c')
    eye_v = p_glow('#d45cff', '#ffffff', '#7212c2')
    maw_v = p_glow('#a432f0', '#f4c4ff', '#4b0d82')
    fang_w = p_grad('#ffffff', '#e4e8f4', '#b4bccf')
    moon_g = p_glow('#ffe07c', '#fffbe0', '#c88418')
    moon_sh = p_grad('#3e2d5c', '#211638', '#110a20')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 22, 0), 'death_root')

    # --- Torso lupino agazapado (hombros bajos y poderosos, cintura delgada, grupa musculosa)
    rbox(m, 'body', (-9.2, 20.5, -18.5), (9.2, 36.5, 0.5), fur_rune, r=1.8)
    rbox(m, 'body', (-7.4, 22.8, -1.0), (7.4, 34.0, 17.5), fur_deep, r=1.6)
    # Pecho profundo con pelaje en V degradado violeta->humo plateado
    rbox(m, 'body', (-6.8, 18.2, -17.5), (6.8, 23.0, -3.0), fur_mid, r=1.2)
    cbox(m, 'body', (-4.2, 16.4, -19.2), (4.2, 22.5, -15.5), fur_mane, rotation=(18, 0, 0), origin=(0, 20.0, -17.5))
    # Columna dorsal de mechones en capas siguiendo el lomo (violeta oscuro -> puntas plateadas)
    for i, (z, y, w, h, rx) in enumerate((
        (-16.5, 34.5, 8.6, 8.2, -32),
        (-12.5, 36.2, 9.2, 8.8, -28),
        (-8.2, 36.0, 8.4, 8.0, -24),
        (-3.8, 34.6, 7.2, 6.8, -20),
        (0.8, 33.2, 6.0, 5.6, -16),
        (5.5, 32.4, 5.2, 4.8, -14),
        (10.5, 31.8, 4.4, 4.2, -12),
    )):
        pnt = fur_tip if i < 2 else (fur_mane if i < 5 else fur_mid)
        cbox(m, 'body', (-w, y - 2.0, z - 1.8), (w, y + h - 2.5, z + 2.2), pnt,
             rotation=(rx, 0, 0), origin=(0, y, z))
        # Cresta central afilada del mechon
        cbox(m, 'body', (-w * 0.45, y + 1.2, z - 1.2), (w * 0.45, y + h, z + 1.5), fur_tip if i < 4 else fur_mane,
             rotation=(rx - 8, 0, 0), origin=(0, y + 2.0, z))
    # Mechones laterales de pelaje en cascada (3 capas por lado siguiendo el pecho y costados!)
    for y, z, ln, rz, pnt in (
        (33.5, -16.5, 6.2, -26, fur_tip),
        (29.0, -15.0, 6.8, -32, fur_mane),
        (24.5, -13.5, 6.0, -38, fur_mid),
        (33.0, -11.0, 6.0, -28, fur_mane),
        (28.0, -9.5, 6.2, -34, fur_mid),
        (23.5, -8.0, 5.2, -40, fur_deep),
        (31.5, -5.0, 5.0, -28, fur_mid),
        (27.0, -3.5, 4.8, -35, fur_deep),
    ):
        cmirror(m, 'body', (7.8, y - 1.6, z - 1.5), (7.8 + ln, y + 1.8, z + 1.5), pnt,
                rotation=(0, -26, rz), origin=(8.2, y, z))

    # --- Media Luna / Eclipse arqueada suave detras de la melena (segmentos continuos sin huecos)
    m.bone('eclipse', (0, 44.5, -5.5), 'body')
    for ang in range(-58, 128, 11):
        rad = math.radians(ang)
        t = (ang + 58) / 186.0
        thick = 0.7 + 1.15 * math.sin(t * math.pi)  # mas ancha en el centro, afilada en las puntas
        mx = math.cos(rad) * 11.8
        my = 44.5 + math.sin(rad) * 11.0
        cbox(m, 'eclipse', (mx - thick, my - 1.6, -6.2), (mx + thick, my + 1.6, -4.8), moon_g,
             rotation=(0, 0, ang), origin=(mx, my, -5.5))
    # Contorno oscuro interior sutil que acentua la curva de eclipse
    for ang in range(-38, 108, 14):
        rad = math.radians(ang)
        mx = math.cos(rad) * 9.8 + 1.1
        my = 44.5 + math.sin(rad) * 9.2
        cbox(m, 'eclipse', (mx - 0.75, my - 1.5, -6.0), (mx + 0.75, my + 1.5, -5.0), moon_sh,
             rotation=(0, 0, ang), origin=(mx, my, -5.5))

    # --- Cabeza lupina feroz agazapada, hocico esculpido, colmillos y orejas peludas
    m.bone('head', (0, 31.5, -17.5), 'body')
    rbox(m, 'head', (-7.2, 27.0, -30.5), (7.2, 39.2, -16.5), fur_deep, r=1.4)
    # Frente con capas de pelaje plateado hacia atras
    cbox(m, 'head', (-6.0, 37.5, -29.0), (6.0, 41.2, -18.0), fur_mane, rotation=(-10, 0, 0), origin=(0, 39.0, -23.0))
    cbox(m, 'head', (-4.2, 39.2, -26.5), (4.2, 42.6, -17.0), fur_tip, rotation=(-18, 0, 0), origin=(0, 40.0, -22.0))
    # Patillas / mechones de mejilla barridos hacia atras
    cmirror(m, 'head', (6.4, 28.0, -26.5), (10.8, 32.0, -18.0), fur_mane, rotation=(0, -24, -18), origin=(7.0, 30.0, -23.0))
    cmirror(m, 'head', (6.6, 31.5, -25.5), (10.2, 35.0, -17.5), fur_tip, rotation=(0, -26, -12), origin=(7.0, 33.0, -22.0))
    # Hocico largo y afilado + puente nasal + trufa negra
    rbox(m, 'head', (-4.4, 30.8, -42.5), (4.4, 36.8, -29.5), fur_mid, r=0.9)
    cbox(m, 'head', (-2.6, 35.4, -41.5), (2.6, 37.6, -30.0), fur_mane)
    cbox(m, 'head', (-2.2, 34.4, -44.0), (2.2, 37.2, -41.6), claw_c)
    # Cejas feroces inclinadas + ojos violeta incandescente
    cmirror(m, 'head', (2.2, 36.4, -31.8), (6.8, 38.4, -29.6), fur_tip, rotation=(10, 0, -16), origin=(4.4, 37.2, -30.8))
    cmirror(m, 'head', (2.8, 34.2, -31.4), (6.6, 36.4, -29.8), eye_v)
    # Runa lunar sutil en la frente
    cbox(m, 'head', (-1.0, 37.2, -31.2), (1.0, 39.4, -30.2), eye_v)
    # Colmillos superiores afilados
    cmirror(m, 'head', (2.6, 28.2, -41.2), (4.0, 31.4, -39.6), fang_w)
    cmirror(m, 'head', (1.2, 29.0, -40.8), (2.2, 31.0, -39.6), fang_w)
    cmirror(m, 'head', (3.0, 29.2, -37.2), (4.1, 31.2, -35.8), fang_w)
    # Orejas altas de lobo en 3 piezas (exterior oscuro, borde plateado, interior violeta)
    cmirror(m, 'head', (3.8, 38.8, -24.5), (7.8, 49.5, -19.8), fur_deep, rotation=(-18, 0, -14), origin=(5.8, 39.5, -22.0))
    cmirror(m, 'head', (4.4, 48.0, -23.8), (7.2, 52.8, -20.8), fur_tip, rotation=(-22, 0, -14), origin=(5.8, 48.5, -22.0))
    cmirror(m, 'head', (4.8, 40.2, -25.0), (7.0, 47.0, -23.6), maw_v, rotation=(-18, 0, -14), origin=(5.8, 39.5, -22.0))

    # Mandibula inferior articulada con fauces violetas y colmillos
    m.bone('jaw', (0, 29.2, -29.5), 'head', rotation=(16, 0, 0))
    rbox(m, 'jaw', (-3.8, 25.4, -41.2), (3.8, 29.4, -29.0), fur_deep, r=0.7)
    cbox(m, 'jaw', (-2.6, 28.6, -39.8), (2.6, 30.0, -30.0), maw_v)
    cbox(m, 'jaw', (-2.8, 24.0, -36.5), (2.8, 26.2, -29.5), fur_mane, rotation=(14, 0, 0), origin=(0, 25.5, -33.0))
    cmirror(m, 'jaw', (2.2, 29.0, -40.4), (3.4, 31.4, -39.0), fang_w)
    cmirror(m, 'jaw', (2.4, 29.0, -36.6), (3.4, 30.6, -35.4), fang_w)

    # --- 4 Patas lupinas musculosas (pelaje oscuro degradado con mechones atras, NADA de botas blancas!)
    legs = [
        ('leg_fl', 9.0, -13.5, -12, True),
        ('leg_fr', -9.0, -13.5, -12, True),
        ('leg_bl', 8.4, 13.5, 16, False),
        ('leg_br', -8.4, 13.5, 16, False),
    ]
    for bn, lx, lz, tilt, front in legs:
        sx = 1 if lx > 0 else -1
        m.bone(bn, (lx, 23.0, lz), 'body')
        # Muslo/hombro musculoso con runa sutil
        rbox(m, bn, (lx - 3.8, 11.5, lz - 4.0), (lx + 3.8, 25.0, lz + 4.0), fur_rune, r=0.9,
             rotation=(tilt, 0, 0), origin=(lx, 22.0, lz))
        # Mechones de pelaje detras del codo / corvejon (degradado a gris humo, siguiendo la pata)
        cbox(m, bn, (lx - 2.4, 11.5, lz + 2.8), (lx + 2.4, 17.5, lz + 6.5), fur_mane,
             rotation=(22, 0, 0), origin=(lx, 15.0, lz + 3.5))
        cbox(m, bn, (lx - 1.6, 8.5, lz + 2.4), (lx + 1.6, 13.5, lz + 5.6), fur_tip,
             rotation=(28, 0, 0), origin=(lx, 11.5, lz + 3.2))
        # Antebrazo/canilla oscura con degradado suave hacia las garras
        rbox(m, bn, (lx - 3.0, 3.2, lz - 3.2), (lx + 3.0, 13.0, lz + 3.2), fur_mid, r=0.7)
        # Veta runica fina en la pata delantera
        if front:
            cbox(m, bn, (lx - 0.8, 6.0, lz - 3.5), (lx + 0.8, 11.5, lz - 2.8), eye_v)
        # Zarpa ancha con 3 dedos esculpidos y garras oscuras afiladas
        rbox(m, bn, (lx - 3.6, 0.4, lz - 5.4), (lx + 3.6, 4.2, lz + 3.2), fur_deep, r=0.6)
        for dx in (-2.6, -0.5, 1.6):
            cbox(m, bn, (lx + dx, 0.2, lz - 6.8), (lx + dx + 1.4, 2.8, lz - 4.4), fur_mid)
            cbox(m, bn, (lx + dx + 0.2, 0.0, lz - 8.4), (lx + dx + 1.2, 1.8, lz - 6.6), claw_c)

    # --- Cola tupida en capas con degradado violeta->plateado y destello runico
    m.bone('tail', (0, 30.5, 17.0), 'body', rotation=(-26, 0, 0))
    rbox(m, 'tail', (-4.2, 26.2, 16.0), (4.2, 34.8, 30.0), fur_deep, r=1.1)
    cbox(m, 'tail', (-3.2, 31.8, 17.5), (3.2, 36.8, 29.0), fur_mane, rotation=(-12, 0, 0), origin=(0, 33.0, 22.0))
    cmirror(m, 'tail', (3.0, 27.5, 19.0), (5.8, 32.5, 29.0), fur_mid, rotation=(0, 14, 0), origin=(3.5, 30.0, 22.0))
    m.bone('tail_tip', (0, 30.5, 29.5), 'tail', rotation=(20, 0, 0))
    rbox(m, 'tail_tip', (-3.4, 26.8, 28.5), (3.4, 34.4, 41.0), fur_mane, r=0.9)
    cbox(m, 'tail_tip', (-2.2, 28.0, 39.0), (2.2, 33.2, 46.5), fur_tip)
    cbox(m, 'tail_tip', (-1.0, 29.8, 31.0), (1.0, 32.6, 44.5), eye_v)

    idle_ch = {
        'body': {'scale': (1, '1+math.sin(q.anim_time*128)*0.02', 1)},
        'head': {'rotation': (wave(3, 0.36), wave(5, 0.25, 40), 0)},
        'jaw': {'rotation': ('16+' + wave(6, 0.72), 0, 0)},
        'tail': {'rotation': (-26, wave(14, 0.45), 0)},
        'tail_tip': {'rotation': (20, wave(18, 0.45, 50), 0)},
        'eclipse': {'position': (0, wave(1.0, 0.36), 0)},
    }
    walk_ch = {
        'leg_fl': {'rotation': (wave(32, 1.05), 0, 0)},
        'leg_br': {'rotation': (wave(32, 1.05), 0, 0)},
        'leg_fr': {'rotation': (wave(-32, 1.05), 0, 0)},
        'leg_bl': {'rotation': (wave(-32, 1.05), 0, 0)},
        'body': {'position': (0, bob(1.8, 1.05), 0), 'rotation': (wave(4, 1.05), 0, wave(3, 1.05))},
        'head': {'rotation': (wave(-4, 1.05), 0, 0)},
        'tail': {'rotation': (-20, wave(20, 1.05), 0)},
    }
    attack_ch = {
        'body': {'rotation': kf((0, 0, 0, 0), (0.25, 14, 0, 0), (0.45, -16, 0, 0), (0.8, 0, 0, 0)),
                 'position': kf((0, 0, 0, 0), (0.25, 0, 2, 2), (0.45, 0, -1, -6), (0.8, 0, 0, 0))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.25, -12, 0, 0), (0.45, 12, 0, 0), (0.8, 0, 0, 0))},
        'jaw': {'rotation': kf((0, 16, 0, 0), (0.25, 44, 0, 0), (0.45, 4, 0, 0), (0.8, 16, 0, 0))},
        'leg_fl': {'rotation': kf((0, 0, 0, 0), (0.25, 45, 0, 0), (0.45, -24, 0, 0), (0.8, 0, 0, 0))},
    }
    aullido_ch = {
        'body': {'rotation': kf((0, 0, 0, 0), (0.35, 22, 0, 0), (1.1, 24, 0, 0), (1.5, 0, 0, 0)),
                 'position': kf((0, 0, 0, 0), (0.35, 0, 2.5, 1), (1.1, 0, 2.5, 1), (1.5, 0, 0, 0))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.35, -48, 0, 0), (1.1, -52, 0, 0), (1.5, 0, 0, 0))},
        'jaw': {'rotation': kf((0, 16, 0, 0), (0.35, 46, 0, 0), (1.1, 50, 0, 0), (1.5, 16, 0, 0))},
        'tail': {'rotation': kf((0, -26, 0, 0), (0.35, -42, 0, 0), (1.5, -26, 0, 0))},
    }
    zarpazo_ch = {
        'body': {'rotation': kf((0, 0, 0, 0), (0.3, 24, 14, 0), (0.55, -18, -16, 0), (0.8, -10, 12, 0), (1.1, 0, 0, 0)),
                 'position': kf((0, 0, 0, 0), (0.3, 0, 4, 1), (0.55, 0, -1, -5), (1.1, 0, 0, 0))},
        'leg_fl': {'rotation': kf((0, 0, 0, 0), (0.3, 72, 0, -14), (0.55, -25, 0, 8), (1.1, 0, 0, 0))},
        'leg_fr': {'rotation': kf((0, 0, 0, 0), (0.35, 68, 0, 14), (0.72, -25, 0, -8), (1.1, 0, 0, 0))},
    }
    death_ch = {
        'death_root': {'rotation': kf((0, 0, 0, 0), (0.45, 0, 0, 70), (1.0, 0, 0, 90)),
                       'position': kf((0, 0, 0, 0), (0.45, 0, 8, 0), (1.0, 0, 12, 0))},
        'jaw': {'rotation': kf((0, 16, 0, 0), (1.0, 30, 0, 0))},
    }

    m.anim('idle', 2.8, idle_ch)
    m.anim('walk', 0.95, walk_ch)
    m.anim('attack', 0.8, attack_ch, loop='once')
    m.anim('aullido', 1.5, aullido_ch, loop='once')
    m.anim('zarpazo_eclipse', 1.1, zarpazo_ch, loop='once')
    m.anim('death', 1.0, death_ch, loop='once')
    return m


# ==============================================================================
# 3. SENOR DE LAS BRASAS (~240+ cubos, nucleo volcanico real SIN 'T', placas y punos)
# ==============================================================================
def senor_brasas():
    m = PixelModel('astral_senor_brasas', hitbox=((-24, 0, -16), (24, 66, 16)))
    rock = p_volcanic_plate('#3e3542', '#26202a', '#130f16', '#5d5064', cracks=1)
    rock_d = p_volcanic_plate('#2e2733', '#1b161f', '#0d0a10', '#483d50', cracks=0)
    rock_crk = p_volcanic_plate('#382f3c', '#211b25', '#100c13', '#52455a', cracks=2)
    lava_core = p_glow('#ff9e18', '#fffce0', '#d43600')
    lava_mid = p_glow('#ff5c00', '#ffdc4a', '#9c1c00')
    lava_deep = p_glow('#d93800', '#ff9214', '#6e1000')
    horn1 = p_grad('#ff8414', '#d43a00', '#4a1812', hi='#ffd65a')
    horn2 = p_grad('#ffd63a', '#ff7a0c', '#b82a00', hi='#fff9c2')
    horn3 = p_grad('#fff8b8', '#ffcf32', '#ff7c0e', hi='#ffffff')
    eye_o = p_glow('#ff9a00', '#fffce0', '#b82600')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 26, 0), 'death_root')

    # --- Nucleo interno incandescente del torso (asoma entre las placas de roca como magma real!)
    cbox(m, 'body', (-9.5, 29.0, -7.8), (9.5, 50.0, 7.8), lava_deep)
    cbox(m, 'body', (-6.5, 34.5, -9.2), (6.5, 45.5, 8.6), lava_mid)
    # Nucleo volcanico central en el pecho (brillo blanco-amarillo profundo rodeado de piedras)
    cbox(m, 'body', (-4.2, 36.8, -9.9), (4.2, 43.2, -7.0), lava_core)
    cbox(m, 'body', (-2.4, 38.2, -10.3), (2.4, 41.8, -8.5), p_glow('#fff7b0', '#ffffff', '#ffad20'))

    # --- Placas de roca basaltica esculpidas rodeando el nucleo (dejan grietas radiales organicas, CERO 'T'!)
    # Pectorales superiores izquierdo y derecho (inclinados en V sobre el nucleo)
    rmirror(m, 'body', (3.6, 42.8, -10.8), (13.2, 52.8, 9.8), rock, r=1.4)
    rmirror(m, 'body', (5.4, 33.2, -10.6), (12.8, 41.6, 9.2), rock_crk, r=1.2)
    # Placa superior de clavicula y cuello rocoso
    rbox(m, 'body', (-7.5, 48.0, -10.2), (7.5, 53.5, 8.8), rock_d, r=1.0)
    # Placas diagonales menores rodeando el crater del nucleo para darle forma irregular volcanica
    cmirror(m, 'body', (2.6, 40.5, -11.1), (6.6, 45.0, -7.8), rock_d, rotation=(0, 0, 24), origin=(4.6, 42.8, -9.5))
    cmirror(m, 'body', (2.4, 34.2, -11.0), (6.4, 38.2, -7.8), rock_d, rotation=(0, 0, -22), origin=(4.4, 36.2, -9.5))
    # Espalda acorazada con respiraderos de magma
    rmirror(m, 'body', (2.8, 33.0, 5.5), (12.0, 51.5, 11.2), rock_d, r=1.2)
    for y in (36.0, 42.0, 48.0):
        cbox(m, 'body', (-2.6, y, 7.6), (2.6, y + 3.2, 10.6), lava_mid)
        cbox(m, 'body', (-4.2, y + 2.8, 7.8), (4.2, y + 4.8, 11.2), rock)
    # Cintura de piedra angosta con magma goteando en las juntas + placas de cadera
    rbox(m, 'body', (-7.6, 22.5, -6.8), (7.6, 32.8, 6.8), rock_d, r=1.1)
    cbox(m, 'body', (-6.0, 29.8, -7.4), (6.0, 32.2, 7.4), lava_deep)
    cbox(m, 'body', (-5.4, 21.8, -8.2), (5.4, 28.0, 7.8), rock)
    cmirror(m, 'body', (5.0, 22.5, -7.8), (9.2, 29.5, 7.8), rock_d, rotation=(0, 0, -12), origin=(7.0, 26.0, 0))
    # Gotas de magma cayendo del pecho y la cintura
    for gx, gy, gz, ln in ((-6.8, 32.0, -9.6, 4.2), (7.2, 32.0, -9.4, 3.6), (0.0, 34.0, -10.2, 4.8), (-3.5, 22.0, -7.2, 3.4)):
        cbox(m, 'body', (gx - 0.8, gy - ln, gz - 0.8), (gx + 0.8, gy, gz + 0.8), lava_mid)
        cbox(m, 'body', (gx - 1.1, gy - ln - 1.2, gz - 1.1), (gx + 1.1, gy - ln + 0.4, gz + 1.1), lava_core)

    # Hombreras volcanicas escalonadas colosales (roca negra + magma brillando en las fisuras)
    rmirror(m, 'body', (12.0, 44.0, -11.2), (22.5, 55.8, 11.2), rock_d, r=1.5)
    rmirror(m, 'body', (13.2, 54.0, -8.5), (21.2, 59.5, 8.5), rock, r=1.1)
    cmirror(m, 'body', (15.0, 58.2, -5.0), (19.6, 63.0, 4.5), rock_d, rotation=(-8, 0, -16), origin=(17.0, 59.0, 0))
    cmirror(m, 'body', (12.6, 48.0, -11.8), (20.8, 51.4, -9.8), lava_mid)
    cmirror(m, 'body', (12.6, 48.0, 9.8), (20.8, 51.4, 11.8), lava_deep)

    # --- Cabeza volcanica hundida + cuernos grandes curvos incandescentes
    m.bone('head', (0, 52.5, -2.0), 'body')
    rbox(m, 'head', (-7.4, 51.0, -9.4), (7.4, 63.0, 6.2), rock, r=1.3)
    rbox(m, 'head', (-6.2, 61.5, -8.2), (6.2, 65.8, 5.2), rock_d, r=1.0)
    # Frente pesada sobresaliente + ojos de horno
    cbox(m, 'head', (-7.2, 58.2, -10.8), (7.2, 61.0, -8.2), rock_d)
    cmirror(m, 'head', (1.8, 55.4, -10.0), (5.6, 58.2, -8.8), eye_o)
    # Mandibula volcanica hendida con magma adentro
    cbox(m, 'head', (-4.6, 51.4, -10.2), (4.6, 54.4, -8.4), lava_mid)
    cbox(m, 'head', (-5.8, 50.6, -10.5), (-2.2, 53.6, -8.6), rock_d)
    cbox(m, 'head', (2.2, 50.6, -10.5), (5.8, 53.6, -8.6), rock_d)
    cbox(m, 'head', (-1.4, 50.4, -10.4), (1.4, 52.6, -8.8), rock_d)
    # Cuernos curvos gruesos en 6 segmentos degradados (roca -> rojo -> naranja -> oro incandescente)
    horn_segs = [
        (6.8, 12.2, 57.5, 62.6, -4.5, 1.0, horn1, (0, 0, 12)),
        (11.4, 16.4, 59.5, 65.2, -5.2, 0.2, horn1, (0, 0, 26)),
        (14.8, 19.2, 63.8, 69.2, -5.8, -0.8, horn2, (0, 0, 16)),
        (14.5, 18.6, 68.2, 73.0, -6.4, -1.8, horn2, (0, 0, -10)),
        (12.2, 16.0, 71.8, 75.8, -6.8, -2.6, horn3, (0, 0, -28)),
        (9.6, 13.0, 74.2, 77.2, -7.0, -3.4, horn3, (0, 0, -42)),
    ]
    for sx in (1, -1):
        for x0, x1, y0, y1, z0, z1, pnt, rot in horn_segs:
            a0, a1 = sorted((x0 * sx, x1 * sx))
            rrot = (rot[0], rot[1] * sx, rot[2] * sx)
            cbox(m, 'head', (a0, y0, z0), (a1, y1, z1), pnt, rotation=rrot,
                 origin=((a0 + a1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))

    # --- Brazos enormes con placas de roca, punos colosales y dedos articulados
    for bn, sx in (('arm_l', 1), ('arm_r', -1)):
        m.bone(bn, (22.5 * sx, 48.0, 0), 'body', rotation=(0, 0, 18 * sx))
        # Brazo superior musculoso + placa de codo
        ux0, ux1 = sorted((18.5 * sx, 27.8 * sx))
        rbox(m, bn, (ux0, 31.5, -6.0), (ux1, 48.0, 6.0), rock, r=1.2)
        cbox(m, bn, (min(19.5 * sx, 26.5 * sx), 30.0, -4.8), (max(19.5 * sx, 26.5 * sx), 34.0, 4.8), lava_deep)
        # Antebrazo / guantelete gigante de piedra volcanica con fisuras brillantes
        fx0, fx1 = sorted((18.2 * sx, 33.4 * sx))
        rbox(m, bn, (fx0, 12.2, -8.2), (fx1, 31.8, 8.2), rock_crk, r=1.5)
        # Anillo de roca de la muneca + placa externa acorazada
        cbox(m, bn, (min(28.5 * sx, 34.6 * sx), 15.0, -6.5), (max(28.5 * sx, 34.6 * sx), 29.0, 6.5), rock_d)
        cbox(m, bn, (min(20.0 * sx, 31.2 * sx), 26.5, -8.8), (max(20.0 * sx, 31.2 * sx), 30.0, 8.8), rock_d)
        # Nucleo ardiente en el puno y grietas de nudillos
        kx0, kx1 = sorted((20.5 * sx, 31.4 * sx))
        cbox(m, bn, (kx0, 14.0, -8.8), (kx1, 20.8, -7.2), lava_mid)
        cbox(m, bn, (min(22.5 * sx, 29.4 * sx), 15.2, -9.1), (max(22.5 * sx, 29.4 * sx), 19.4, -8.0), lava_core)
        cbox(m, bn, (min(32.4 * sx, 34.4 * sx), 16.5, -4.2), (max(32.4 * sx, 34.4 * sx), 24.5, 4.2), lava_mid)
        # 4 dedos de piedra + pulgar interior con lava brillando entre los nudillos
        for z in (-5.6, -1.8, 2.0, 5.8):
            cbox(m, bn, (min(21.0 * sx, 30.6 * sx), 9.0, z - 1.5), (max(21.0 * sx, 30.6 * sx), 13.0, z + 1.5), rock_d)
            cbox(m, bn, (min(22.0 * sx, 29.2 * sx), 11.4, z - 1.1), (max(22.0 * sx, 29.2 * sx), 12.8, z + 1.1), lava_mid)
        cbox(m, bn, (min(17.0 * sx, 21.5 * sx), 10.5, -7.8), (max(17.0 * sx, 21.5 * sx), 15.5, -4.2), rock)
        # Gota de magma cayendo del puno
        cbox(m, bn, (min(25.0 * sx, 27.0 * sx), 5.6, -2.0), (max(25.0 * sx, 27.0 * sx), 9.8, 0.0), lava_mid)

    # --- Piernas volcanicas pesadas con rodilleras, dedos de piedra y suelas incandescentes
    for bn, lx, ang in (('leg_l', 9.2, 7), ('leg_r', -9.2, -7)):
        m.bone(bn, (lx, 23.0, 0), 'body', rotation=(0, 0, ang))
        rbox(m, bn, (lx - 5.0, 10.5, -5.8), (lx + 5.0, 24.0, 5.8), rock, r=1.1)
        # Rodillera sobresaliente con hendidura de lava
        cbox(m, bn, (lx - 4.4, 11.5, -7.2), (lx + 4.4, 16.8, -4.8), rock_d)
        cbox(m, bn, (lx - 3.6, 10.2, -6.4), (lx + 3.6, 12.2, -5.0), lava_mid)
        # Espinilla y pie pesado con 3 dedos de piedra y grietas de magma
        rbox(m, bn, (lx - 5.8, 0.8, -7.2), (lx + 5.8, 11.2, 6.4), rock_crk, r=1.1)
        cbox(m, bn, (lx - 5.0, 0.0, -7.6), (lx + 5.0, 2.2, 5.8), lava_deep)
        for dx in (-4.4, -1.2, 2.0):
            cbox(m, bn, (lx + dx, 0.0, -9.2), (lx + dx + 2.4, 3.6, -6.6), rock_d)
            cbox(m, bn, (lx + dx + 0.4, 0.0, -9.4), (lx + dx + 2.0, 1.4, -7.2), lava_mid)

    idle_ch = {
        'body': {'scale': (1, '1+math.sin(q.anim_time*120)*0.018', 1)},
        'head': {'rotation': (wave(2.5, 0.33), wave(5, 0.22), 0)},
        'arm_l': {'rotation': (wave(4, 0.33), 0, '15+' + wave(3, 0.33))},
        'arm_r': {'rotation': (wave(-4, 0.33), 0, '-15+' + wave(-3, 0.33))},
    }
    walk_ch = {
        'leg_l': {'rotation': (wave(24, 0.77), 0, 7)},
        'leg_r': {'rotation': (wave(-24, 0.77), 0, -7)},
        'arm_l': {'rotation': (wave(-22, 0.77), 0, 15)},
        'arm_r': {'rotation': (wave(22, 0.77), 0, -15)},
        'body': {'position': (0, bob(1.6, 0.77), 0), 'rotation': (-3, wave(5, 0.77), wave(3, 0.77))},
    }
    attack_ch = {
        'arm_r': {'rotation': kf((0, 0, 0, -15), (0.32, 145, 0, 10), (0.52, 28, 0, -16), (0.95, 0, 0, -15))},
        'arm_l': {'rotation': kf((0, 0, 0, 15), (0.32, -20, 0, 24), (0.52, 45, 0, 6), (0.95, 0, 0, 15))},
        'body': {'rotation': kf((0, 0, 0, 0), (0.32, 10, 18, 0), (0.52, -16, -20, 0), (0.95, 0, 0, 0))},
    }
    golpe_magma_ch = {
        'arm_l': {'rotation': kf((0, 0, 0, 15), (0.45, 172, 0, 8), (0.6, 178, 0, 8), (0.75, 40, 0, -6), (1.25, 0, 0, 15))},
        'arm_r': {'rotation': kf((0, 0, 0, -15), (0.45, 172, 0, -8), (0.6, 178, 0, -8), (0.75, 40, 0, 6), (1.25, 0, 0, -15))},
        'body': {'rotation': kf((0, 0, 0, 0), (0.45, 12, 0, 0), (0.75, -28, 0, 0), (1.25, 0, 0, 0)),
                 'position': kf((0, 0, 0, 0), (0.45, 0, 2, 0), (0.75, 0, -5, -2), (1.25, 0, 0, 0))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.45, -12, 0, 0), (0.75, 18, 0, 0), (1.25, 0, 0, 0))},
    }
    escudo_brasas_ch = {
        'arm_l': {'rotation': kf((0, 0, 0, 15), (0.35, 82, 34, -24), (0.8, 82, 34, -24), (1.0, 40, -35, 38), (1.3, 0, 0, 15))},
        'arm_r': {'rotation': kf((0, 0, 0, -15), (0.35, 82, -34, 24), (0.8, 82, -34, 24), (1.0, 40, 35, -38), (1.3, 0, 0, -15))},
        'body': {'rotation': kf((0, 0, 0, 0), (0.35, -8, 0, 0), (0.8, -8, 0, 0), (1.0, 14, 0, 0), (1.3, 0, 0, 0))},
    }
    death_ch = {
        'death_root': {'rotation': kf((0, 0, 0, 0), (0.5, -35, 0, 0), (1.0, -88, 0, 0), (1.2, -90, 0, 0)),
                       'position': kf((0, 0, 0, 0), (0.5, 0, -4, -6), (1.2, 0, 4, -14))},
        'arm_l': {'rotation': kf((0, 0, 0, 15), (1.2, 70, 0, 18))},
        'arm_r': {'rotation': kf((0, 0, 0, -15), (1.2, 70, 0, -18))},
    }

    m.anim('idle', 3.0, idle_ch)
    m.anim('walk', 1.3, walk_ch)
    m.anim('attack', 0.95, attack_ch, loop='once')
    m.anim('golpe_magma', 1.25, golpe_magma_ch, loop='once')
    m.anim('escudo_brasas', 1.3, escudo_brasas_ch, loop='once')
    m.anim('death', 1.2, death_ch, loop='once')
    return m


# ==============================================================================
# 4. COLOSO VACIO (~220+ cubos, gigante oscuro del End articulado, SIN piernas beige!)
# ==============================================================================
def coloso_vacio():
    m = PixelModel('astral_coloso_vacio', hitbox=((-18, 0, -12), (18, 84, 12)))
    obs = p_void_plate('#2f224b', '#1a122e', '#0b0716', '#543f82', rune=False)
    obs_rune = p_void_plate('#322452', '#1c1333', '#0c0818', '#5c4690', rune=True)
    obs_dark = p_void_plate('#201736', '#110b1f', '#07040e', '#3c2d63', rune=False)
    trim_v = p_grad('#7358a8', '#483473', '#241840', hi='#a88ce0')
    crys = p_crystal('#f8d8ff', '#be4aff', '#52109c', '#ffffff')
    crys_hi = p_glow('#d86eff', '#ffffff', '#6d16c2')
    vein = p_glow('#b844ff', '#f0b8ff', '#58129c')
    eye_m = p_glow('#f068ff', '#ffffff', '#8c16c9')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 44, 0), 'death_root')

    # --- Torso alto estilizado de obsidiana con caja toracica rodeando el cristal del pecho
    rbox(m, 'body', (-9.5, 49.0, -5.2), (9.5, 70.5, 5.8), obs_dark, r=1.2)
    # Costillas / placas de armadura enmarcando la cavidad del cristal
    rmirror(m, 'body', (4.6, 51.0, -6.8), (10.8, 69.5, 6.4), obs_rune, r=1.0)
    cbox(m, 'body', (-8.0, 67.0, -6.6), (8.0, 71.5, 6.2), obs)
    cbox(m, 'body', (-6.8, 48.0, -6.4), (6.8, 52.5, 5.8), obs)
    # Filos violetas sutiles y placa de cintura articulada
    cmirror(m, 'body', (4.2, 53.5, -7.1), (5.4, 67.5, -5.8), trim_v)
    rbox(m, 'body', (-6.2, 39.5, -4.4), (6.2, 49.2, 4.4), obs_dark, r=0.9)
    cbox(m, 'body', (-7.0, 42.5, -5.0), (7.0, 45.2, 5.0), trim_v)
    cbox(m, 'body', (-2.4, 39.2, -5.2), (2.4, 46.5, -4.0), obs)
    # Vertebras de obsidiana y vetas violetas en la espalda
    for y in (44, 49, 54, 59, 64, 68):
        cbox(m, 'body', (-2.6, y, 4.8), (2.6, y + 3.0, 7.6), obs)
        cbox(m, 'body', (-1.0, y + 0.8, 7.0), (1.0, y + 2.2, 8.2), vein)

    # Hombreras angulares flotantes de obsidiana + cristales incrustados
    rmirror(m, 'body', (9.5, 64.0, -7.2), (16.2, 72.8, 7.2), obs_rune, r=1.0)
    cmirror(m, 'body', (10.5, 71.5, -5.5), (17.5, 75.5, 5.5), obs, rotation=(0, 0, -18), origin=(13.5, 73.0, 0))
    cmirror(m, 'body', (14.5, 73.5, -2.0), (17.2, 78.8, 2.0), crys, rotation=(0, 0, -24), origin=(15.5, 74.5, 0))
    cmirror(m, 'body', (10.2, 62.0, -5.8), (15.4, 64.5, 5.8), vein)

    # --- Gran Cristal Estelar 3D multifacetado en el pecho
    m.bone('cristal', (0, 60.0, -6.8), 'body')
    cbox(m, 'cristal', (-2.2, 51.5, -8.4), (2.2, 68.5, -5.2), crys)
    cbox(m, 'cristal', (-5.6, 57.6, -8.4), (5.6, 62.4, -5.2), crys)
    cbox(m, 'cristal', (-3.4, 56.6, -9.2), (3.4, 63.4, -5.6), crys_hi, rotation=(0, 0, 45), origin=(0, 60.0, -7.4))
    cbox(m, 'cristal', (-1.6, 58.4, -9.8), (1.6, 61.6, -6.2), p_glow('#ffffff', '#ffffff', '#e896ff'),
         rotation=(0, 0, 45), origin=(0, 60.0, -8.0))
    # Rayos diagonales finos del cristal
    cmirror(m, 'cristal', (2.0, 61.8, -8.0), (4.6, 65.2, -6.0), crys, rotation=(0, 0, -45), origin=(3.2, 63.2, -7.0))
    cmirror(m, 'cristal', (2.0, 54.8, -8.0), (4.6, 58.2, -6.0), crys, rotation=(0, 0, 45), origin=(3.2, 56.8, -7.0))

    # --- Cabeza tipo Enderman regio con corona de obsidiana y ojos magenta
    m.bone('head', (0, 72.0, 0), 'body')
    cbox(m, 'head', (-2.8, 70.0, -2.8), (2.8, 73.2, 2.8), obs_dark)  # cuello esbelto
    rbox(m, 'head', (-5.8, 72.5, -5.8), (5.8, 84.2, 5.8), obs, r=0.9)
    # Ojos magenta brillantes en cuenca oscura + mejillas blindadas
    cbox(m, 'head', (-5.2, 76.2, -6.2), (5.2, 79.4, -5.2), obs_dark)
    cmirror(m, 'head', (1.2, 76.8, -6.6), (4.8, 78.8, -5.6), eye_m)
    cmirror(m, 'head', (4.6, 73.5, -5.2), (6.4, 82.0, 4.8), obs_dark)
    # Corona angular del Vacio + gema central flotante
    cmirror(m, 'head', (3.6, 83.2, -4.8), (6.4, 88.2, 3.8), obs, rotation=(-14, 0, -16), origin=(5.0, 84.0, -1.0))
    cbox(m, 'head', (-3.2, 83.8, -3.2), (3.2, 85.8, 3.2), trim_v)
    cbox(m, 'head', (-1.4, 86.2, -5.2), (1.4, 90.2, -2.4), crys_hi, rotation=(0, 0, 45), origin=(0, 88.2, -3.8))

    # --- Brazos largos oscuros articulados con vetas violetas, brazales y 4 garras
    for bn, sx in (('arm_l', 1), ('arm_r', -1)):
        m.bone(bn, (15.0 * sx, 68.0, 0), 'body', rotation=(0, 0, 13 * sx))
        # Brazo superior oscuro con veta violeta
        x0, x1 = sorted((12.8 * sx, 17.4 * sx))
        rbox(m, bn, (x0, 44.5, -2.8), (x1, 68.0, 2.8), obs_dark, r=0.6)
        cbox(m, bn, (min(16.6 * sx, 17.8 * sx), 47.0, -1.0), (max(16.6 * sx, 17.8 * sx), 64.5, 1.0), vein)
        # Codo articulado con aleta de obsidiana
        cbox(m, bn, (min(12.2 * sx, 18.0 * sx), 42.5, -3.4), (max(12.2 * sx, 18.0 * sx), 46.5, 3.4), trim_v)
        cbox(m, bn, (min(15.5 * sx, 19.2 * sx), 44.0, 1.8), (max(15.5 * sx, 19.2 * sx), 49.5, 5.2), obs,
             rotation=(-22, 0, 0), origin=(17.0 * sx, 46.0, 3.0))
        # Antebrazo largo oscuro con anillos runicos y vetas violetas (NADA de beige!)
        rbox(m, bn, (x0, 22.0, -3.1), (x1, 43.2, 3.1), obs_rune, r=0.6)
        cbox(m, bn, (min(12.2 * sx, 18.0 * sx), 32.5, -3.6), (max(12.2 * sx, 18.0 * sx), 35.5, 3.6), trim_v)
        cbox(m, bn, (min(12.2 * sx, 18.0 * sx), 22.8, -3.6), (max(12.2 * sx, 18.0 * sx), 25.4, 3.6), trim_v)
        cbox(m, bn, (min(16.8 * sx, 18.0 * sx), 25.0, -0.9), (max(16.8 * sx, 18.0 * sx), 41.0, 0.9), vein)
        # 3 garras largas + pulgar interior de obsidiana con puntas violetas
        for dz in (-2.4, 0.0, 2.4):
            cbox(m, bn, (min(13.6 * sx, 16.4 * sx), 14.5, dz - 0.8), (max(13.6 * sx, 16.4 * sx), 22.4, dz + 0.8), obs_dark)
            cbox(m, bn, (min(13.8 * sx, 16.0 * sx), 10.5, dz - 0.6), (max(13.8 * sx, 16.0 * sx), 15.0, dz + 0.6), trim_v,
                 rotation=(0, 0, -14 * sx), origin=(15.0 * sx, 15.0, dz))
        cbox(m, bn, (min(11.4 * sx, 13.8 * sx), 15.5, -3.4), (max(11.4 * sx, 13.8 * sx), 21.5, -1.6), obs)

    # --- Piernas largas OSCURAS articuladas con vetas violetas, rodilleras y garras (NADA de beige!)
    for bn, lx, ang in (('leg_l', 6.8, 5), ('leg_r', -6.8, -5)):
        sx = 1 if lx > 0 else -1
        m.bone(bn, (lx, 41.0, 0), 'body', rotation=(0, 0, ang))
        # Muslo oscuro blindado + veta violeta lateral
        rbox(m, bn, (lx - 3.2, 21.5, -3.4), (lx + 3.2, 41.8, 3.4), obs_dark, r=0.6)
        cbox(m, bn, (lx + (2.6 if sx > 0 else -3.6), 24.0, -0.9), (lx + (3.6 if sx > 0 else -2.6), 39.5, 0.9), vein)
        # Rodillera angular con cristal de amatista
        cbox(m, bn, (lx - 3.6, 19.2, -4.4), (lx + 3.6, 24.2, 3.6), obs)
        cbox(m, bn, (lx - 1.5, 20.5, -5.0), (lx + 1.5, 23.2, -3.6), crys_hi)
        # Espinilla larga oscura con bandas runicas + tobillera
        rbox(m, bn, (lx - 2.9, 3.5, -3.2), (lx + 2.9, 20.5, 3.2), obs_rune, r=0.6)
        cbox(m, bn, (lx - 3.4, 11.2, -3.6), (lx + 3.4, 13.6, 3.6), trim_v)
        cbox(m, bn, (lx - 3.4, 3.6, -3.8), (lx + 3.4, 6.2, 3.8), trim_v)
        cbox(m, bn, (lx + (2.4 if sx > 0 else -3.4), 6.0, -0.8), (lx + (3.4 if sx > 0 else -2.4), 19.0, 0.8), vein)
        # Pie oscuro con dedos acorazados
        rbox(m, bn, (lx - 3.6, 0.0, -5.2), (lx + 3.6, 4.0, 4.0), obs_dark, r=0.5)
        for dx in (-2.4, 0.8):
            cbox(m, bn, (lx + dx, 0.0, -6.6), (lx + dx + 1.6, 2.2, -4.6), obs)

    # --- 6 Cubos Runicos Orbitando detallados (nucleo de amatista + marco biselado de obsidiana)
    for bname, sx in (('cubos_l', 1), ('cubos_r', -1)):
        m.bone(bname, (26 * sx, 72, 0), 'body')
        for cx, cy, cz, s, rot in (
            (25.5 * sx, 79.0, -3.0, 3.8, (18, 28, 12)),
            (32.5 * sx, 69.5, 4.0, 3.2, (-14, 42, -16)),
            (24.5 * sx, 60.0, 8.0, 2.7, (24, -22, 18)),
        ):
            rrot = (rot[0] * sx, rot[1] * sx, rot[2] * sx)
            cbox(m, bname, (cx - s, cy - s, cz - s), (cx + s, cy + s, cz + s), obs_rune, rotation=rrot, origin=(cx, cy, cz))
            # Nucleo luminoso que asoma por las caras del cubo flotante
            cbox(m, bname, (cx - s * 1.06, cy - s * 0.42, cz - s * 0.42), (cx + s * 1.06, cy + s * 0.42, cz + s * 0.42),
                 crys_hi, rotation=rrot, origin=(cx, cy, cz))
            cbox(m, bname, (cx - s * 0.42, cy - s * 0.42, cz - s * 1.06), (cx + s * 0.42, cy + s * 0.42, cz + s * 1.06),
                 crys_hi, rotation=rrot, origin=(cx, cy, cz))
            cbox(m, bname, (cx - s * 0.42, cy - s * 1.06, cz - s * 0.42), (cx + s * 0.42, cy + s * 1.06, cz + s * 0.42),
                 trim_v, rotation=rrot, origin=(cx, cy, cz))

    idle_ch = {
        'body': {'position': (0, wave(1.0, 0.31), 0)},
        'head': {'rotation': (wave(3, 0.31), wave(7, 0.22), 0)},
        'cristal': {'scale': ('1+math.sin(q.anim_time*220)*0.12',) * 3},
        'cubos_l': {'position': (0, wave(2.4, 0.5), 0), 'rotation': (wave(12, 0.35), 'q.anim_time*50', 0)},
        'cubos_r': {'position': (0, wave(2.4, 0.5, 180), 0), 'rotation': (wave(-12, 0.35), 'q.anim_time*-50', 0)},
    }
    walk_ch = {
        'leg_l': {'rotation': (wave(24, 0.83), 0, 5)},
        'leg_r': {'rotation': (wave(-24, 0.83), 0, -5)},
        'arm_l': {'rotation': (wave(-18, 0.83), 0, 13)},
        'arm_r': {'rotation': (wave(18, 0.83), 0, -13)},
        'body': {'position': (0, bob(1.5, 0.83), 0), 'rotation': (-4, wave(4, 0.83), 0)},
        'cubos_l': {'position': (0, wave(2.0, 0.83), 2)},
        'cubos_r': {'position': (0, wave(-2.0, 0.83), 2)},
    }
    attack_ch = {
        'arm_r': {'rotation': kf((0, 0, 0, -13), (0.28, 125, 0, 24), (0.48, 25, 0, -18), (0.85, 0, 0, -13))},
        'arm_l': {'rotation': kf((0, 0, 0, 13), (0.28, -18, 0, 20), (0.48, 35, 0, 8), (0.85, 0, 0, 13))},
        'body': {'rotation': kf((0, 0, 0, 0), (0.28, 8, 20, 0), (0.48, -14, -22, 0), (0.85, 0, 0, 0))},
    }
    pulso_vacio_ch = {
        'arm_l': {'rotation': kf((0, 0, 0, 13), (0.4, 30, 0, 72), (0.75, 45, 0, 88), (1.3, 0, 0, 13))},
        'arm_r': {'rotation': kf((0, 0, 0, -13), (0.4, 30, 0, -72), (0.75, 45, 0, -88), (1.3, 0, 0, -13))},
        'body': {'rotation': kf((0, 0, 0, 0), (0.4, 14, 0, 0), (0.75, -12, 0, 0), (1.3, 0, 0, 0))},
        'cristal': {'scale': kf((0, 1, 1, 1), (0.4, 1.5, 1.5, 1.5), (0.75, 1.85, 1.85, 1.85), (1.3, 1, 1, 1))},
        'cubos_l': {'rotation': kf((0, 0, 0, 0), (0.75, 0, 360, 0), (1.3, 0, 720, 0))},
        'cubos_r': {'rotation': kf((0, 0, 0, 0), (0.75, 0, -360, 0), (1.3, 0, -720, 0))},
    }
    clones_vacio_ch = {
        'arm_l': {'rotation': kf((0, 0, 0, 13), (0.4, 155, 0, 24), (0.8, 165, 0, 18), (1.2, 0, 0, 13))},
        'arm_r': {'rotation': kf((0, 0, 0, -13), (0.4, 155, 0, -24), (0.8, 165, 0, -18), (1.2, 0, 0, -13))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.4, -22, 0, 0), (0.8, -22, 0, 0), (1.2, 0, 0, 0))},
        'cubos_l': {'position': kf((0, 0, 0, 0), (0.6, -4, 12, 0), (1.2, 0, 0, 0))},
        'cubos_r': {'position': kf((0, 0, 0, 0), (0.6, 4, 12, 0), (1.2, 0, 0, 0))},
    }
    death_ch = {
        'death_root': {'rotation': kf((0, 0, 0, 0), (0.5, 45, 0, 20), (1.1, 88, 0, 30)),
                       'position': kf((0, 0, 0, 0), (0.5, 0, -6, 8), (1.1, 0, 6, 16))},
        'cubos_l': {'position': kf((0, 0, 0, 0), (1.1, 8, -40, 0))},
        'cubos_r': {'position': kf((0, 0, 0, 0), (1.1, -8, -40, 0))},
    }

    m.anim('idle', 3.2, idle_ch)
    m.anim('walk', 1.2, walk_ch)
    m.anim('attack', 0.85, attack_ch, loop='once')
    m.anim('pulso_vacio', 1.3, pulso_vacio_ch, loop='once')
    m.anim('clones_vacio', 1.2, clones_vacio_ch, loop='once')
    m.anim('death', 1.1, death_ch, loop='once')
    return m


# ==============================================================================
# 5. MAESTRA DEL GREMIO (~95 cubos, SIN mechon blanco ni cicatriz, cara linda y abrigo en capas)
# ==============================================================================
def maestra_gremio():
    """Maestra del Gremio (NPC lobby): rig chibi-heroico npc_tanda3c (0.6x1.8b, idle + saludo)."""
    m = PixelModel('astral_npc_maestra_gremio', hitbox=((-4.8, 0, -4.8), (4.8, 28.8, 4.8)))
    skin = p_grad('#f7ccb0', '#ecb694', '#d69978', hi='#ffe2cc', rim='#c78464', jitter=0.008)
    hair = p_grad('#4a342a', '#30201a', '#1b110e', hi='#694c3e', rim='#120a08', jitter=0.01)
    coat = p_grad('#4e3426', '#38241b', '#22150f', hi='#6b4936', rim='#160d09', jitter=0.012)
    coat_d = p_grad('#36231a', '#261812', '#170e0a', hi='#4e3426', rim='#0f0906', jitter=0.012)
    leather = p_grad('#7a4c2e', '#59351f', '#382012', hi='#9c6540', rim='#26140a', jitter=0.012)
    glove = p_grad('#42291e', '#2d1b14', '#1a0f0b', hi='#5c3a2b')
    teal = p_grad('#2d9599', '#1e6e73', '#114449', hi='#4dc0c4', rim='#0a2c30', jitter=0.012)
    teal_d = p_grad('#21787d', '#155459', '#0c363a', hi='#3aa3a8')
    gold = p_grad('#ffe27a', '#e3ad36', '#9e6c14', hi='#fff7c2', rim='#6b460a', jitter=0.008)
    parch = p_grad('#f7e8c6', '#e6cf9c', '#bfa26b', hi='#fff7e0', rim='#8f7242', jitter=0.01)
    seal_r = p_glow('#d62b2b', '#ff6e6e', '#7c1212')
    wood = p_grad('#a67546', '#7d542e', '#4f3218')
    fletch = p_grad('#fff8ea', '#e6dac0', '#b8aa90')
    pants = p_grad('#332c3a', '#241e2a', '#16121b')

    m.bone('root', (0, 0, 0))
    m.bone('body', (0, 5, 0), 'root')
    m.bone('head', (0, 15, 0), 'body')
    m.bone('arm_r', (6.75, 14, 0), 'body', rotation=(26, 0, -6))
    m.bone('arm_l', (-6.75, 14, 0), 'body', rotation=(10, -8, 12))
    m.bone('leg_r', (2.5, 5, 0), 'root')
    m.bone('leg_l', (-2.5, 5, 0), 'root')

    # --- Piernas + Botas de cuero altas con doblez, suela y hebilla dorada
    for b, x in (('leg_r', 0.5), ('leg_l', -4.5)):
        cbox(m, b, (x + 0.1, 3.0, -2.0), (x + 3.9, 5.6, 2.0), pants)
        # Bota con puntera y suela oscura
        cbox(m, b, (x - 0.3, 0.6, -3.1), (x + 4.3, 3.4, 2.3), leather)
        cbox(m, b, (x - 0.4, 0.0, -3.3), (x + 4.4, 0.8, 2.4), coat_d)  # suela
        cbox(m, b, (x - 0.5, 2.8, -3.2), (x + 4.5, 3.9, 2.5), coat)    # doblez superior de bota
        cbox(m, b, (x + 1.1, 1.5, -3.5), (x + 2.9, 2.6, -2.9), gold)   # hebilla dorada

    # --- Torso: tunica turquesa interior + abrigo largo de cazadora en capas con solapas doradas
    tunic_front = p_seq(teal, p_on('north', lambda f: (
        f.rect(f.w // 2 - 1, 1, 2, f.h - 2, '#17575c'),
        f.set(f.w // 2, 2, '#ffe27a'),
        f.set(f.w // 2, 5, '#ffe27a'),
    )))
    cbox(m, 'body', (-4.8, 5.0, -2.8), (4.8, 15.0, 2.8), tunic_front)
    # Solapas y frentes del abrigo largo (izquierda y derecha abiertas sobre la tunica)
    cmirror(m, 'body', (1.8, 5.0, -3.4), (5.3, 14.8, 3.2), coat)
    cmirror(m, 'body', (1.4, 5.2, -3.6), (2.4, 14.6, -2.9), gold)  # ribete dorado del abrigo
    # Solapas dobladas en el pecho + capa corta sobre hombros (abrigo en capas!)
    cmirror(m, 'body', (2.0, 11.4, -3.8), (5.6, 14.8, -2.6), coat_d, rotation=(0, 0, -10), origin=(3.8, 13.0, -3.2))
    cbox(m, 'body', (-5.4, 5.2, 2.5), (5.4, 14.8, 3.5), coat)
    # Faldones largos del abrigo cayendo sobre las piernas (capa delantera izq/der, laterales y espalda)
    cmirror(m, 'body', (1.8, 1.6, -3.6), (5.6, 6.4, -2.2), coat, rotation=(-8, 0, -6), origin=(3.6, 6.2, -3.0))
    cmirror(m, 'body', (1.4, 1.5, -3.8), (2.3, 6.2, -2.5), gold, rotation=(-8, 0, -6), origin=(3.6, 6.2, -3.0))
    cmirror(m, 'body', (4.4, 1.8, -2.8), (5.8, 6.6, 3.0), coat_d, rotation=(0, 0, -8), origin=(4.8, 6.2, 0))
    cbox(m, 'body', (-5.6, 1.6, 2.6), (5.6, 6.6, 3.9), coat, rotation=(8, 0, 0), origin=(0, 6.4, 3.0))
    cbox(m, 'body', (-5.4, 1.3, 2.8), (5.4, 2.2, 4.0), gold, rotation=(8, 0, 0), origin=(0, 6.4, 3.0))
    # Tabardo central turquesa con brujula/estrella dorada
    tabard = p_seq(teal, p_on('north', lambda f: (
        f.rect(0, f.h - 1, f.w, 1, '#e3ad36'),
        f.set(f.w // 2, f.h // 2, '#fff5b8'),
        f.set(f.w // 2 - 1, f.h // 2, '#e3ad36'),
        f.set(f.w // 2 + 1, f.h // 2, '#e3ad36'),
        f.set(f.w // 2, f.h // 2 - 1, '#e3ad36'),
        f.set(f.w // 2, f.h // 2 + 1, '#e3ad36'),
    )))
    cbox(m, 'body', (-1.8, 2.0, -3.5), (1.8, 7.6, -2.7), tabard)

    # --- Panuelo / Capucha doblada de aventurera turquesa en cuello y espalda
    rbox(m, 'body', (-6.0, 12.8, -3.9), (6.0, 15.8, 4.1), teal, r=0.5)
    cbox(m, 'body', (-5.0, 12.0, -4.2), (5.0, 13.8, -3.2), teal_d)  # pliegue del panuelo adelante
    cbox(m, 'body', (-4.8, 10.6, 3.0), (4.8, 15.4, 5.2), teal_d, rotation=(14, 0, 0), origin=(0, 14.5, 3.6))  # capucha plegada atras
    cbox(m, 'body', (-5.4, 8.8, 2.8), (5.4, 13.8, 3.9), teal)  # esclavina de espalda

    # --- Cinturon de cuero + hebilla dorada + 2 bolsitas de cazadora + correa cruzada
    cbox(m, 'body', (-5.6, 6.8, -3.7), (5.6, 8.8, 3.7), leather)
    cbox(m, 'body', (-1.6, 6.4, -4.2), (1.6, 9.2, -3.4), gold)
    cbox(m, 'body', (-0.8, 7.2, -4.3), (0.8, 8.4, -3.9), leather)  # centro de la hebilla
    # Bolsita derecha (cuero con tapa y broche dorado)
    cbox(m, 'body', (3.0, 4.4, -4.4), (5.8, 7.4, -2.4), leather)
    cbox(m, 'body', (2.8, 6.2, -4.6), (6.0, 7.6, -2.2), coat_d)
    cbox(m, 'body', (4.0, 5.7, -4.8), (4.8, 6.5, -4.3), gold)
    # Bolsita izquierda + brujula/frasco pequeno en la cadera
    cbox(m, 'body', (-5.9, 4.6, -4.2), (-3.2, 7.4, -2.2), leather)
    cbox(m, 'body', (-6.0, 6.2, -4.4), (-3.1, 7.6, -2.0), coat_d)
    cbox(m, 'body', (-4.9, 5.7, -4.6), (-4.1, 6.5, -4.1), gold)
    # Correa diagonal del carcaj cruzando el pecho
    for step in range(5):
        sx = -3.8 + step * 1.8
        sy = 14.2 - step * 1.4
        cbox(m, 'body', (sx - 0.7, sy - 0.7, -3.9), (sx + 0.7, sy + 0.7, -3.3), leather)

    # --- Carcaj de cuero en la espalda con 5 flechas detalladas con plumas
    cbox(m, 'body', (-4.4, 7.8, 3.8), (-0.6, 16.4, 6.8), leather, rotation=(0, 0, 22), origin=(-2.5, 12.0, 5.2))
    cbox(m, 'body', (-4.7, 15.2, 3.5), (-0.3, 16.8, 7.1), gold, rotation=(0, 0, 22), origin=(-2.5, 12.0, 5.2))  # borde dorado
    cbox(m, 'body', (-4.6, 10.6, 3.6), (-0.4, 12.0, 7.0), coat_d, rotation=(0, 0, 22), origin=(-2.5, 12.0, 5.2))
    for dx, dz, ln in ((-3.8, 4.2, 3.8), (-2.8, 5.4, 4.4), (-2.0, 4.4, 4.0), (-1.2, 5.2, 3.6), (-3.1, 4.7, 4.8)):
        cbox(m, 'body', (dx, 15.8, dz), (dx + 0.7, 15.8 + ln, dz + 0.7), wood, rotation=(0, 0, 22), origin=(-2.5, 12.0, 5.2))
        cbox(m, 'body', (dx - 0.3, 15.0 + ln, dz - 0.3), (dx + 1.0, 16.6 + ln, dz + 1.0), fletch, rotation=(0, 0, 22), origin=(-2.5, 12.0, 5.2))

    # --- Brazos con hombreras de abrigo, mangas con punos dorados y guantes de cuero
    for b, sx in (('arm_r', 1), ('arm_l', -1)):
        x0, x1 = (5.0, 8.6) if sx > 0 else (-8.6, -5.0)
        # Hombrera de capa de abrigo
        cbox(m, b, (x0 - 0.4, 12.4, -2.5), (x1 + 0.4, 15.4, 2.5), coat_d)
        # Manga del abrigo
        cbox(m, b, (x0, 8.0, -2.1), (x1, 14.8, 2.1), coat)
        # Puno vuelto con ribete dorado
        cbox(m, b, (x0 - 0.4, 7.4, -2.4), (x1 + 0.4, 9.0, 2.4), leather)
        cbox(m, b, (x0 - 0.5, 8.6, -2.5), (x1 + 0.5, 9.3, 2.5), gold)
        # Guante ajustado de cuero + dedos visibles
        cbox(m, b, (x0 + 0.3, 5.6, -1.7), (x1 - 0.3, 7.6, 1.7), glove)
        cbox(m, b, (x0 + 0.6, 4.8, -1.3), (x1 - 0.6, 5.8, 1.3), skin)

    # Pergamino de caza enrollado en mano derecha con lazo y sello rojo
    cbox(m, 'arm_r', (5.4, 4.4, -5.0), (8.2, 7.2, 1.8), parch)
    cbox(m, 'arm_r', (5.2, 5.2, -2.2), (8.4, 6.4, -1.2), gold)
    cbox(m, 'arm_r', (6.1, 5.2, -5.3), (7.5, 6.6, -4.7), seal_r)

    # --- Cabeza con CARA SIMPLE Y LINDA (SIN mechon blanco, SIN cicatriz!) + cabello con volumen y rodete
    face = [
        "hhhhhhhhhh",
        "hShhhhhhSh",
        "hSSSSSSSSh",
        "SddSSSSddS",
        "SdpSSSSpdS",
        "SbwSSSSwbS",
        "SSkSSSSkSS",
        "SSSmmmmSSS",
        "SSSSSSSSSS",
        "ssssssssss",
    ]
    pal = {
        'S': '#f2c1a2', 's': '#d99e7e', 'k': '#f2a494',  # rubor suave en mejillas
        'w': '#ffffff', 'p': '#261b1e', 'd': '#3b2822', 'b': '#543c34',
        'm': '#b85a52', 'h': '#30201a',
    }
    cbox(m, 'head', (-5, 15, -5), (5, 25, 5), skin,
         north=p_seq(skin, p_rows('north', face, pal)),
         south=hair, east=hair, west=hair, up=hair)
    # Cabello castano oscuro en capas suaves (flequillo limpio + mechones laterales + nuca + rodete)
    rbox(m, 'head', (-5.5, 23.2, -5.5), (5.5, 25.8, 5.5), hair, r=0.6)
    cbox(m, 'head', (-5.4, 21.8, -5.6), (-3.0, 24.4, -4.4), hair)  # flequillo izq
    cbox(m, 'head', (3.0, 21.8, -5.6), (5.4, 24.4, -4.4), hair)    # flequillo der
    cbox(m, 'head', (-2.4, 23.0, -5.6), (2.4, 25.2, -4.6), hair)   # flequillo centro suave
    # Mechones laterales ordenados enmarcando la cara (mismo tono de pelo, CERO blanco!)
    cmirror(m, 'head', (4.8, 16.8, -5.1), (5.9, 24.4, 4.9), hair)
    cmirror(m, 'head', (4.6, 15.4, -3.2), (5.7, 17.6, 4.6), hair)
    cbox(m, 'head', (-5.4, 15.8, 4.6), (5.4, 24.6, 5.8), hair)     # volumen trasero del pelo
    # Rodete alto elegante con cinta dorada y horquilla
    rbox(m, 'head', (-3.0, 25.0, 1.2), (3.0, 29.4, 6.6), hair, r=0.7)
    cbox(m, 'head', (-3.3, 24.6, 1.0), (3.3, 25.9, 6.2), gold)
    cbox(m, 'head', (-4.4, 27.2, 3.4), (4.4, 28.0, 4.2), gold, rotation=(0, 0, 14), origin=(0, 27.6, 3.8))  # horquilla dorada

    m.anim('idle', 4.0, {
        'body': {'scale': (1, '1+math.sin(q.anim_time*90)*0.015', 1)},
        'head': {'rotation': (swing(1.5, 0.25), swing(5, 0.25, 30), 0)},
        'arm_l': {'rotation': (10, -8, '12+math.sin(q.anim_time*90)*4')},
        'arm_r': {'rotation': ('26+math.sin(q.anim_time*90)*2', 0, -6)},
    })
    m.anim('saludo', 1.5, {
        'arm_l': {'rotation': kf((0, 10, -8, 12), (0.35, 30, 0, 118), (0.65, 30, 0, 96), (0.95, 30, 0, 118), (1.5, 10, -8, 12))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.4, -4, 6, -6), (1.1, -4, 6, -6), (1.5, 0, 0, 0))},
    }, loop='once')
    return m


HUNT_BOSSES = [rey_colmena, lobo_eclipse, senor_brasas, coloso_vacio]
NPCS_NUEVOS = [maestra_gremio]


def model_metadata(m, sistema, tipo, notas=''):
    """Calcula dimensiones reales en bloques (a s=1.0) y lista de animaciones."""
    xs = [v for c in m.cubes for v in (c['from'][0], c['to'][0])]
    ys = [v for c in m.cubes for v in (c['from'][1], c['to'][1])]
    zs = [v for c in m.cubes for v in (c['from'][2], c['to'][2])]
    dims = [round((max(xs) - min(xs)) / 16, 2), round((max(ys) - min(ys)) / 16, 2), round((max(zs) - min(zs)) / 16, 2)]
    hb = None
    if getattr(m, 'hitbox', None):
        lo, hi = m.hitbox
        hb = [round((hi[k] - lo[k]) / 16, 2) for k in range(3)]
    return {
        'id': m.name,
        'sistema': sistema,
        'tipo': tipo,
        'ruta_bbmodel': f'build/models/{m.name}.bbmodel',
        'animaciones': list(m.anims.keys()),
        'dimensiones_bloques': {'ancho_x': dims[0], 'alto_y': dims[1], 'largo_z': dims[2]},
        'hitbox_bloques': {'ancho_x': hb[0], 'alto_y': hb[1], 'largo_z': hb[2]} if hb else None,
        'cubos': len(m.cubes),
        'huesos': len(m.bones),
        'notas': notas,
    }


def _font(size=18):
    for p in ('C:/Windows/Fonts/segoeuib.ttf', 'C:/Windows/Fonts/arialbd.ttf', 'C:/Windows/Fonts/arial.ttf'):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                pass
    return ImageFont.load_default()


def _fit(im, box_w, box_h, bg=(26, 28, 38, 255)):
    out = Image.new('RGBA', (box_w, box_h), bg)
    r = min((box_w - 16) / max(1, im.width), (box_h - 16) / max(1, im.height))
    nw, nh = max(1, int(im.width * r)), max(1, int(im.height * r))
    res = im.resize((nw, nh), Image.Resampling.NEAREST if r >= 1 else Image.Resampling.LANCZOS)
    out.alpha_composite(res, ((box_w - nw) // 2, (box_h - nh) // 2))
    return out


def render_model_card(m, img, label, sublabel, card_w=420, card_h=300, sc=4):
    v1 = preview3d(m, img, 34, 22, sc, background=(28, 30, 42, 255))
    v2 = preview3d(m, img, 215, 22, sc, background=(28, 30, 42, 255))
    card = Image.new('RGBA', (card_w, card_h), (24, 26, 36, 255))
    d = ImageDraw.Draw(card)
    d.rectangle((0, 0, card_w - 1, card_h - 1), outline=(92, 78, 128, 255), width=2)
    card.alpha_composite(_fit(v1, card_w // 2 - 4, card_h - 52), (4, 46))
    card.alpha_composite(_fit(v2, card_w // 2 - 4, card_h - 52), (card_w // 2, 46))
    d.text((12, 8), label, font=_font(17), fill=(255, 238, 185, 255))
    d.text((12, 28), sublabel, font=_font(12), fill=(170, 185, 215, 255))
    return card


def build_previews(out_dir=ROOT / 'build' / 'previews', ref_dir=ROOT / '.local' / 'coordination' / 'ref-items'):
    """Genera arte-jefes-caza.png y arte-maestra.png con conteo ANTES -> AHORA y comparaciones."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    import creatures as existing_creatures
    import npc_tanda3c as existing_npcs

    boss_models = [(fn(),) for fn in HUNT_BOSSES]
    boss_imgs = [(m, m.export()[1]) for (m,) in boss_models]
    cur_bosses = [existing_creatures.yeti(), existing_creatures.golem_forja(), existing_creatures.cangrejo()]
    cur_imgs = [(m, m.export()[1]) for m in cur_bosses]

    before_tot = sum(BEFORE_COUNTS_BOSSES[m.name] for m, _ in boss_imgs)
    after_tot = sum(len(m.cubes) for m, _ in boss_imgs)
    summary = ' | '.join(f"{m.name.replace('astral_', '')}: {BEFORE_COUNTS_BOSSES[m.name]}->{len(m.cubes)}c" for m, _ in boss_imgs)

    W, H = 1760, 1210
    sheet = Image.new('RGBA', (W, H), (16, 17, 25, 255))
    d = ImageDraw.Draw(sheet)
    d.text((24, 12), f'ASTRALRPG — JEFES DE CAZA (E4, 2da vuelta) | Cubos totales: {before_tot} -> {after_tot}',
           font=_font(23), fill=(255, 224, 130, 255))
    d.text((24, 42), f'ANTES -> AHORA: {summary}', font=_font(14), fill=(150, 235, 190, 255))

    for i, (m, img) in enumerate(boss_imgs):
        meta = model_metadata(m, 'E4', 'jefe_caza')
        dims = meta['dimensiones_bloques']
        old_c = BEFORE_COUNTS_BOSSES[m.name]
        sub = f"{dims['ancho_x']}x{dims['alto_y']}x{dims['largo_z']}b | {old_c}->{meta['cubos']} cubos | {', '.join(meta['animaciones'])}"
        card = render_model_card(m, img, m.name, sub, card_w=460, card_h=330, sc=3)
        sheet.alpha_composite(card, (24 + (i % 2) * 474, 74 + (i // 2) * 344))

    ref_path = Path(ref_dir) / 'jefes-de-caza.png'
    if ref_path.exists():
        ref_im = Image.open(ref_path).convert('RGBA')
        ref_box = _fit(ref_im, 760, 674, bg=(20, 22, 32, 255))
        sheet.alpha_composite(ref_box, (978, 74))
        d.rectangle((978, 74, 978 + 759, 74 + 673), outline=(140, 110, 60, 255), width=2)
        d.text((990, 82), 'REFERENCIA DEL DUENO (jefes-de-caza.png)', font=_font(15), fill=(255, 215, 120, 255))

    d.text((24, 772), 'COMPARACION CON JEFES ACTUALES DE ASTRALRPG (mismo motor BetterModel):', font=_font(18), fill=(155, 215, 240, 255))
    for i, (m, img) in enumerate(cur_imgs):
        card = render_model_card(m, img, f"ACTUAL: {m.name}", f"{len(m.cubes)} cubos | {len(m.anims)} anims", card_w=560, card_h=360, sc=4)
        sheet.alpha_composite(card, (24 + i * 576, 808))

    sheet.save(out_dir / 'arte-jefes-caza.png')

    # --- Preview 2: Maestra del Gremio vs Referencia y NPCs actuales
    mg = maestra_gremio()
    mg_img = mg.export()[1]
    npc_cur = [existing_npcs.mago(), existing_npcs.herrero()]
    npc_imgs = [(m, m.export()[1]) for m in npc_cur]

    MW, MH = 1520, 840
    msheet = Image.new('RGBA', (MW, MH), (16, 17, 25, 255))
    md = ImageDraw.Draw(msheet)
    old_mg = BEFORE_COUNTS_BOSSES['astral_npc_maestra_gremio']
    md.text((24, 12), f'ASTRALRPG — MAESTRA DEL GREMIO (2da vuelta) | Cubos: {old_mg} -> {len(mg.cubes)}',
            font=_font(22), fill=(255, 224, 130, 255))
    md.text((24, 40), 'Sin mechon blanco ni cicatriz | Cara limpia, abrigo largo en capas, panuelo/capucha, cinturon con bolsitas, guantes y carcaj',
            font=_font(13), fill=(150, 235, 190, 255))

    v_front = preview3d(mg, mg_img, 24, 18, 7, background=(28, 30, 42, 255))
    v_side = preview3d(mg, mg_img, -35, 18, 7, background=(28, 30, 42, 255))
    v_back = preview3d(mg, mg_img, 200, 18, 7, background=(28, 30, 42, 255))
    mg_panel = Image.new('RGBA', (1008, 400), (24, 26, 36, 255))
    mpd = ImageDraw.Draw(mg_panel)
    mpd.rectangle((0, 0, 1007, 399), outline=(120, 170, 160, 255), width=2)
    mpd.text((12, 10), 'NUEVO: astral_npc_maestra_gremio (frente / 3/4 / espalda)', font=_font(16), fill=(180, 245, 235, 255))
    mpd.text((12, 30), f'{old_mg} -> {len(mg.cubes)} cubos | hitbox jugador 0.6x1.8b | anims: idle, saludo', font=_font(13), fill=(175, 190, 215, 255))
    mg_panel.alpha_composite(_fit(v_front, 324, 336), (10, 54))
    mg_panel.alpha_composite(_fit(v_side, 324, 336), (342, 54))
    mg_panel.alpha_composite(_fit(v_back, 324, 336), (674, 54))
    msheet.alpha_composite(mg_panel, (24, 68))

    ref_mg = Path(ref_dir) / 'maestra-gremio-y-ruinas.png'
    if ref_mg.exists():
        rim = Image.open(ref_mg).convert('RGBA')
        rim_crop = rim.crop((0, int(rim.height * 0.08), int(rim.width * 0.31), int(rim.height * 0.92)))
        msheet.alpha_composite(_fit(rim_crop, 440, 720, bg=(20, 22, 32, 255)), (1056, 68))
        md.rectangle((1056, 68, 1495, 787), outline=(140, 110, 60, 255), width=2)
        md.text((1068, 76), 'REFERENCIA', font=_font(14), fill=(255, 215, 120, 255))

    md.text((24, 484), 'COMPARACION CON NPCs ACTUALES DEL LOBBY (npc_tanda3c):', font=_font(16), fill=(155, 215, 240, 255))
    for i, (nm, nimg) in enumerate(npc_imgs):
        card = render_model_card(nm, nimg, f'ACTUAL: {nm.name}', f'{len(nm.cubes)} cubos | idle, saludo', card_w=496, card_h=274, sc=5)
        msheet.alpha_composite(card, (24 + i * 512, 514))

    msheet.save(out_dir / 'arte-maestra.png')


def export_all(out_models=ROOT / 'build' / 'models'):
    out_models = Path(out_models)
    out_models.mkdir(parents=True, exist_ok=True)
    meta = []
    notes = {
        'astral_rey_colmena': 'Jefe E4 arañas; habilidades: telarana, salto_colmena; usar s=1.0 (ya a escala jugable ~3.2b alto x 5.6b ancho).',
        'astral_lobo_eclipse': 'Jefe E4 lobos/zombis; habilidades: aullido, zarpazo_eclipse; usar s=1.0 (~3.4b alto x 5.6b largo).',
        'astral_senor_brasas': 'Jefe E4 Nether; habilidades: golpe_magma (impacto 0.75s), escudo_brasas; usar s=1.0 (~4.8b alto).',
        'astral_coloso_vacio': 'Jefe E4 End; habilidades: pulso_vacio, clones_vacio; usar s=1.0 (~5.6b alto jugable, NO 40b).',
        'astral_npc_maestra_gremio': 'NPC lobby Gremio de Cazadores (VILLAGER NoAI + BetterModel model{m=astral_npc_maestra_gremio} + state{s=saludo} en ~onInteract).',
    }
    for fn in HUNT_BOSSES:
        m = fn()
        save(m, str(out_models / f'{m.name}.bbmodel'))
        meta.append(model_metadata(m, 'E4', 'jefe_caza', notes[m.name]))
    for fn in NPCS_NUEVOS:
        m = fn()
        save(m, str(out_models / f'{m.name}.bbmodel'))
        meta.append(model_metadata(m, 'E4', 'npc_lobby', notes[m.name]))
    return meta


if __name__ == '__main__':
    info = export_all()
    build_previews()
    print(f'Exportados {len(info)} modelos (jefes de caza + Maestra del Gremio).')
    for it in info:
        print(' -', it['id'], f"cubos={it['cubos']}", it['dimensiones_bloques'], it['animaciones'])
