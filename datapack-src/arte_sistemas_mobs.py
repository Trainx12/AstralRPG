# -*- coding: utf-8 -*-
"""Modelos 3D BetterModel (.bbmodel) de los 4 Jefes de Caza (E4) y la Maestra del Gremio (NPC lobby).

Tamanos jugables (3 a 5.3 bloques a s=1.0, 16 unidades = 1 bloque). Frente al norte (-Z).
Cada jefe incluye: idle, walk, attack, 2 habilidades nombradas y death, mas caja b_astral_hitbox
y mtag_nombre. La Maestra del Gremio sigue el rig 3D de npc_tanda3c.py (idle + saludo).
"""
import math
import os
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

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
FK = {'up': 1.08, 'down': 0.72, 'north': 1.0, 'south': 0.92, 'east': 0.88, 'west': 0.88}


def swing(amp, speed=1.0, phase=0):
    return f"math.sin(q.anim_time * 360 * {round(speed, 4)} + {phase}) * {amp}"


# ------------------------------------------------------------------ pintores de textura ricos
def p_noise(base, hi=None, lo=None, seed=0, grad=0.14, blobs=12, edge=0.86):
    """Pintura pixel-art rica: sombreado direccional, degradado suave, bordes y manchas organicas."""
    def fn(f):
        rng = random.Random(f'{seed}/{f.cube["from"]}/{f.cube["to"]}/{f.face}')
        k0 = FK[f.face]
        for y in range(f.h):
            for x in range(f.w):
                g = (1.06 - grad * y / max(1, f.h - 1)) if f.face in SIDES and f.h > 2 else 1.0
                e = edge if (f.w > 2 and f.h > 2 and (x == 0 or y == 0 or x == f.w - 1 or y == f.h - 1)) else 1.0
                f.set(x, y, shade(base, k0 * g * e + rng.uniform(-0.03, 0.03)))
        tones = [t for t in (hi, lo) if t]
        if tones:
            for _ in range(max(1, f.w * f.h // max(4, blobs))):
                t = rng.choice(tones)
                x, y = rng.randrange(f.w), rng.randrange(f.h)
                for _ in range(rng.randint(2, 4)):
                    f.set(x, y, shade(t, k0 + rng.uniform(-0.02, 0.02)))
                    x = max(0, min(f.w - 1, x + rng.choice((-1, 0, 1))))
                    y = max(0, min(f.h - 1, y + rng.choice((-1, 0, 1))))
    return fn


def p_glow(col, core=None, edge=None):
    """Emisivo brillante con nucleo claro y borde opcional."""
    def fn(f):
        f.fill(col)
        if edge and f.w >= 3 and f.h >= 3:
            for x in range(f.w):
                f.set(x, 0, edge); f.set(x, f.h - 1, edge)
            for y in range(f.h):
                f.set(0, y, edge); f.set(f.w - 1, y, edge)
        if core and f.w >= 3 and f.h >= 3:
            f.rect(1, 1, f.w - 2, f.h - 2, core)
    return fn


def p_honeycomb(base='#e89310', bright='#ffe255', core='#fff8b8', dark='#6b3405'):
    """Patron de celdas de panal doradas con gotas de miel luminosa."""
    def fn(f):
        rng = random.Random(f'hc/{f.cube["from"]}/{f.face}')
        for y in range(f.h):
            for x in range(f.w):
                ox = (y // 3) % 2 * 2
                cx = (x + ox) % 4
                cy = y % 3
                if cx == 0 or cy == 0:
                    c = dark
                elif cx == 2 and cy == 1:
                    c = core if rng.random() < 0.45 else bright
                else:
                    c = bright if rng.random() < 0.5 else base
                f.set(x, y, shade(c, FK[f.face] * rng.uniform(0.95, 1.05)))
    return fn


def p_chitin(base='#2b1f1c', hi='#4a352b', lo='#181110', drip=None):
    """Placas de quitina con surcos horizontales y miel goteando opcional desde arriba."""
    def fn(f):
        rng = random.Random(f'ch/{f.cube["from"]}/{f.face}')
        k0 = FK[f.face]
        for y in range(f.h):
            band = 1.14 if y % 4 == 0 else (0.78 if y % 4 == 3 else 1.0)
            for x in range(f.w):
                e = 0.85 if (f.w > 2 and (x == 0 or x == f.w - 1)) else 1.0
                c = hi if (y % 4 == 0 and rng.random() < 0.35) else (lo if y % 4 == 3 else base)
                f.set(x, y, shade(c, k0 * band * e + rng.uniform(-0.02, 0.02)))
        if drip and f.face in SIDES and f.h >= 4:
            for x in range(0, f.w, 2):
                if rng.random() < 0.45:
                    ln = rng.randint(1, max(2, f.h // 2))
                    for yy in range(ln):
                        f.set(x, yy, '#ffe255' if yy == ln - 1 else drip)
    return fn


def p_magma_rock(rock='#221e25', rock_hi='#38313d', rock_lo='#131016', veins=0.22,
                 lava1='#ff5200', lava2='#ffaa18', lava3='#fff3a0'):
    """Roca volcanica negra surcada por grietas de magma brillante."""
    def fn(f):
        rng = random.Random(f'mg/{f.cube["from"]}/{f.face}')
        k0 = FK[f.face]
        for y in range(f.h):
            for x in range(f.w):
                e = 0.84 if (f.w > 2 and f.h > 2 and (x == 0 or y == 0 or x == f.w - 1 or y == f.h - 1)) else 1.0
                c = rock_hi if rng.random() < 0.22 else (rock_lo if rng.random() < 0.25 else rock)
                f.set(x, y, shade(c, k0 * e + rng.uniform(-0.03, 0.03)))
        # Grietas conectadas
        n_cracks = max(1, int(f.w * f.h * veins / 14))
        for _ in range(n_cracks):
            x, y = rng.randrange(f.w), rng.randrange(f.h)
            steps = rng.randint(3, max(4, (f.w + f.h) // 2))
            for s in range(steps):
                f.set(x, y, lava3 if s == steps // 2 else (lava2 if s % 2 == 0 else lava1))
                if x + 1 < f.w and rng.random() < 0.45:
                    f.set(x + 1, y, lava1)
                x = max(0, min(f.w - 1, x + rng.choice((-1, 0, 1))))
                y = max(0, min(f.h - 1, y + rng.choice((-1, 0, 1))))
    return fn


def p_rune_stone(base='#1d152a', hi='#33264a', lo='#100b19', rune='#c552ff', core='#f6c2ff', density=1):
    """Obsidiana/pelaje oscuro con runas violetas luminosas."""
    def fn(f):
        p_noise(base, hi, lo, seed='rn', blobs=10)(f)
        if f.w < 4 or f.h < 4 or f.face == 'down':
            return
        rng = random.Random(f'rune/{f.cube["from"]}/{f.face}')
        for _ in range(density):
            cx = rng.randint(1, max(1, f.w - 2))
            cy = rng.randint(1, max(1, f.h - 2))
            # Glifo runico vertical con ramas
            for dy in range(-2, 3):
                if 0 <= cy + dy < f.h:
                    f.set(cx, cy + dy, core if dy == 0 else rune)
            for dx in (-1, 1):
                if 0 <= cx + dx < f.w and 0 <= cy - 1 < f.h:
                    f.set(cx + dx, cy - 1, rune)
                if 0 <= cx + dx < f.w and 0 <= cy + 1 < f.h and rng.random() < 0.7:
                    f.set(cx + dx, cy + 1, rune)
    return fn


def p_fur(base='#2b243c', hi='#463b60', lo='#191424', tip=None):
    """Pelaje en mechones verticales."""
    def fn(f):
        rng = random.Random(f'fur/{f.cube["from"]}/{f.face}')
        k0 = FK[f.face]
        cols = [rng.uniform(-0.08, 0.08) for _ in range(f.w)]
        for y in range(f.h):
            for x in range(f.w):
                t = y / max(1, f.h - 1)
                c = tip if (tip and f.face in SIDES and y >= f.h - 2 and (x + y) % 2 == 0) else (
                    hi if (x + y * 2) % 5 == 0 else (lo if (x * 3 + y) % 4 == 0 else base))
                f.set(x, y, shade(c, k0 * (1.06 - 0.14 * t + cols[x])))
    return fn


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
    """Atajo PixelModel.cube con pintura por cara."""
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
    rot = (-rotation[0], -rotation[1], -rotation[2]) if rotation else None
    if rotation:
        rot = (rotation[0], -rotation[1], -rotation[2])
    org = (-origin[0], origin[1], origin[2]) if origin else None
    cbox(m, bone, ra, rb, paint, rotation=rot, origin=org, **faces)


# ==============================================================================
# 1. REY DE LA COLMENA (Arana gigante de panal y miel, ~3.1b alto x 5.4b ancho)
# ==============================================================================
def rey_colmena():
    m = PixelModel('astral_rey_colmena', hitbox=((-26, 0, -24), (26, 44, 24)))
    chitin = p_chitin('#2e211b', '#4e382c', '#18100d', drip='#f09c14')
    chitin_d = p_chitin('#1d1411', '#34241d', '#0f0a08')
    honey = p_honeycomb()
    glow_h = p_glow('#ffad1a', '#ffe868', '#b85b04')
    eye_g = p_glow('#3dff33', '#d8ff9e', '#116310')
    venom = p_glow('#5eff42', '#ccff88', '#1a7514')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 17, 0), 'death_root')
    # Cefalotorax acorazado con cintura estrecha hacia el abdomen
    cbox(m, 'body', (-9.5, 14, -12), (9.5, 24, 5), chitin)
    cbox(m, 'body', (-7.5, 23, -10), (7.5, 27, 4), chitin_d)
    cbox(m, 'body', (-5.0, 26.5, -7), (5.0, 29.5, 2), honey)
    cbox(m, 'body', (-5.5, 16, 4), (5.5, 22, 9), chitin_d)  # cintura pedicelo
    for z in (-7, -2, 2):
        cmirror(m, 'body', (6.5, 22, z - 1.2), (10.5, 26.5, z + 1.2), chitin_d, rotation=(0, 0, -24), origin=(7.5, 23, z))

    # Abdomen gigante escalonado de panal brillante con costillas de quitina
    m.bone('abdomen', (0, 21, 9), 'body', rotation=(10, 0, 0))
    cbox(m, 'abdomen', (-12, 16, 8), (12, 33, 30), honey)
    cbox(m, 'abdomen', (-10, 31, 11), (10, 38, 28), honey)
    cbox(m, 'abdomen', (-7.5, 37, 14), (7.5, 42, 26), glow_h)
    cbox(m, 'abdomen', (-8, 18, 29), (8, 30, 36), honey)
    for z in (11, 18, 25):
        cbox(m, 'abdomen', (-13.2, 19.5, z), (13.2, 23.2, z + 2.6), chitin_d)
        cbox(m, 'abdomen', (-11.2, 30.5, z + 0.5), (11.2, 33.8, z + 2.4), chitin)
    for x, y, z, h in ((-7, 40, 16, 5), (4, 41, 19, 6), (-1.5, 41, 23, 5), (8, 35, 25, 4), (-9, 34, 13, 4)):
        cbox(m, 'abdomen', (x, y, z), (x + 3.5, y + h, z + 3.5), glow_h)
    for x, z, ln in ((-8, 14, 5), (6, 17, 6), (-2, 23, 7), (5, 28, 5)):
        cbox(m, 'abdomen', (x, 16 - ln, z), (x + 1.8, 16.5, z + 1.8), glow_h)

    # Cabeza feroz con 6 ojos verde neon y mandibulas venenosas
    m.bone('head', (0, 18, -12), 'body')
    cbox(m, 'head', (-8.5, 13, -22), (8.5, 24, -11), chitin)
    cbox(m, 'head', (-6.5, 23, -20), (6.5, 26.5, -13), chitin_d)
    cbox(m, 'head', (-4.0, 26.0, -18.5), (4.0, 28.5, -14.5), glow_h)
    cmirror(m, 'head', (2.0, 18.0, -23.3), (5.6, 21.6, -21.8), eye_g)
    cmirror(m, 'head', (6.0, 19.0, -22.7), (8.2, 21.2, -21.5), eye_g)
    cmirror(m, 'head', (1.2, 22.0, -22.8), (3.2, 23.9, -21.6), eye_g)
    for b, sx in (('mand_l', 1), ('mand_r', -1)):
        m.bone(b, (4.2 * sx, 14, -21), 'head')
        x0, x1 = sorted((1.8 * sx, 5.8 * sx))
        cbox(m, b, (x0, 9.5, -27.0), (x1, 15.0, -20.8), chitin_d)
        cbox(m, b, (min(2.4 * sx, 4.4 * sx), 6.2, -28.2), (max(2.4 * sx, 4.4 * sx), 10.5, -25.2), venom)
    cbox(m, 'head', (-1.0, 7.2, -24.0), (1.0, 12.8, -22.5), venom)

    # 8 patas aracnidas altas y arqueadas con rodillas sobre el lomo (geometria exactamente conectada)
    leg_specs = [
        (1, -9, -36, 17, 29, 32),
        (2, -3, -14, 19, 31, 35),
        (3, 3, 14, 19, 30, 34),
        (4, 9, 34, 17, 28, 31),
    ]
    walk_ch = {}
    idle_ch = {'body': {'position': (0, wave(0.8, 0.38), 0)},
               'abdomen': {'rotation': ('10+' + wave(3.5, 0.38, 40), 0, 0), 'scale': (1, '1+math.sin(q.anim_time*140)*0.025', 1)},
               'head': {'rotation': (wave(3, 0.38, 90), wave(4, 0.25), 0)},
               'mand_l': {'rotation': (wave(7, 0.75), 0, wave(5, 0.75))},
               'mand_r': {'rotation': (wave(7, 0.75, 180), 0, wave(-5, 0.75))}}
    for idx, z0, yaw_deg, k_dx, ky, f_dx in leg_specs:
        for side, sx in (('l', 1), ('r', -1)):
            bn = f'leg_{side}{idx}'
            hx, hy = 8.5 * sx, 19.0
            m.bone(bn, (hx, hy, z0), 'body', rotation=(0, yaw_deg * sx, 0))
            kx = (8.5 + k_dx) * sx
            # Femur diagonal desde cadera (hx,hy) hasta rodilla (kx,ky)
            fem_len = math.hypot(k_dx, ky - hy)
            fem_ang = math.degrees(math.atan2(ky - hy, k_dx)) * sx
            cbox(m, bn, (min(hx, hx + fem_len * sx), hy - 2.1, z0 - 2.1),
                 (max(hx, hx + fem_len * sx), hy + 2.1, z0 + 2.1), chitin,
                 rotation=(0, 0, fem_ang), origin=(hx, hy, z0))
            # Rodilla brillante de miel dorada en (kx, ky)
            cbox(m, bn, (kx - 2.5, ky - 2.5, z0 - 2.5), (kx + 2.5, ky + 2.5, z0 + 2.5), glow_h)
            # Tibia larga bajando desde (kx, ky) hasta la punta en suelo (fx, 0)
            low = f'{bn}_low'
            m.bone(low, (kx, ky, z0), bn)
            fx = (8.5 + f_dx) * sx
            tib_dx = f_dx - k_dx
            tib_len = math.hypot(tib_dx, ky)
            # En preview3d/BB: rotar un cilindro que cuelga hacia -Y por +theta*sx lleva el pie hacia +X*sx!
            tib_ang = math.degrees(math.atan2(tib_dx, ky)) * sx
            cbox(m, low, (kx - 2.0, ky - tib_len, z0 - 2.0), (kx + 2.0, ky, z0 + 2.0), chitin,
                 rotation=(0, 0, tib_ang), origin=(kx, ky, z0))
            # Garra inferior en el pie (fx, 0) + gota de miel colgando de la rodilla
            cbox(m, low, (fx - 2.0, 0, z0 - 2.0), (fx + 2.0, 4.5, z0 + 2.0), chitin_d)
            cbox(m, low, (kx - 1.0, ky - 7.0, z0 - 1.0), (kx + 1.0, ky - 2.0, z0 + 1.0), glow_h)
            ph = 0 if (idx + (sx > 0)) % 2 == 0 else 180
            walk_ch[bn] = {'rotation': (0, f"{yaw_deg * sx}+" + wave(14 * sx, 1.0, ph), wave(10 * sx, 1.0, ph + 90))}
            walk_ch[low] = {'rotation': (0, 0, wave(-8 * sx, 1.0, ph))}

    walk_ch['body'] = {'position': (0, bob(1.4, 1.0), 0), 'rotation': (-2, 0, wave(3, 1.0))}
    walk_ch['abdomen'] = {'rotation': ('10+' + wave(4, 2.0), wave(4, 1.0), 0)}

    attack_ch = {
        'body': {'rotation': kf((0, 0, 0, 0), (0.28, 16, 0, 0), (0.48, -14, 0, 0), (0.85, 0, 0, 0)),
                 'position': kf((0, 0, 0, 0), (0.28, 0, 2.5, 1.5), (0.48, 0, -1.5, -4.5), (0.85, 0, 0, 0))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.28, -14, 0, 0), (0.48, 16, 0, 0), (0.85, 0, 0, 0))},
        'mand_l': {'rotation': kf((0, 0, 0, 0), (0.28, -20, -28, 0), (0.48, 22, 16, 0), (0.85, 0, 0, 0))},
        'mand_r': {'rotation': kf((0, 0, 0, 0), (0.28, -20, 28, 0), (0.48, 22, -16, 0), (0.85, 0, 0, 0))},
        'leg_l1': {'rotation': kf((0, 0, -40, 0), (0.28, 0, -20, -38), (0.48, 0, -44, 12), (0.85, 0, -40, 0))},
        'leg_r1': {'rotation': kf((0, 0, 40, 0), (0.28, 0, 20, 38), (0.48, 0, 44, -12), (0.85, 0, 40, 0))},
    }
    telarana_ch = {
        'body': {'rotation': kf((0, 0, 0, 0), (0.35, -18, 0, 0), (0.65, 10, 0, 0), (1.2, 0, 0, 0)),
                 'position': kf((0, 0, 0, 0), (0.35, 0, 1.5, 2), (0.65, 0, 0, -3), (1.2, 0, 0, 0))},
        'abdomen': {'rotation': kf((0, 10, 0, 0), (0.35, 32, 0, 0), (0.65, -8, 0, 0), (1.2, 10, 0, 0)),
                    'scale': kf((0, 1, 1, 1), (0.35, 1.15, 1.15, 1.15), (0.65, 0.94, 0.94, 1.05), (1.2, 1, 1, 1))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.35, 15, 0, 0), (0.65, -20, 0, 0), (1.2, 0, 0, 0))},
    }
    salto_ch = {
        'body': {'position': kf((0, 0, 0, 0), (0.32, 0, -5, 1), (0.62, 0, 14, -3), (0.85, 0, -4, -5), (1.3, 0, 0, 0)),
                 'rotation': kf((0, 0, 0, 0), (0.32, -12, 0, 0), (0.62, 18, 0, 0), (0.85, -16, 0, 0), (1.3, 0, 0, 0))},
        'abdomen': {'rotation': kf((0, 10, 0, 0), (0.32, 22, 0, 0), (0.62, -15, 0, 0), (0.85, 15, 0, 0), (1.3, 10, 0, 0))},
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
# 2. LOBO ECLIPSE (Lobo gigante violeta/plateado con runas, ~3.2b alto x 5.4b largo)
# ==============================================================================
def lobo_eclipse():
    m = PixelModel('astral_lobo_eclipse', hitbox=((-18, 0, -28), (18, 48, 28)))
    fur_dark = p_fur('#221b33', '#382c52', '#130e1f')
    fur_rune = p_rune_stone('#221a35', '#362a52', '#120d1d', '#c152ff', '#f7c8ff', density=2)
    fur_silv = p_fur('#bfc9df', '#edf3ff', '#818ea8', tip='#ffffff')
    claw_c = p_noise('#211c2b', '#443b56', '#100c16', seed='clw')
    eye_v = p_glow('#cc52ff', '#ffffff', '#6a12b8')
    maw_v = p_glow('#9a2ae8', '#f0b2ff', '#4b0d80')
    lunar_g = p_glow('#ffe07a', '#ffffff', '#c28b22')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 24, 0), 'death_root')
    # Pecho atletico alto y cintura delgada de lobo (claro espacio bajo el vientre!)
    cbox(m, 'body', (-9.5, 22, -18), (9.5, 39, 1), fur_rune)
    cbox(m, 'body', (-7.8, 24, 0), (7.8, 36, 17), fur_dark)
    cbox(m, 'body', (-6.5, 20.5, -16), (6.5, 24, -1), fur_silv)  # pecho plateado
    # Melena plateada en espinas/mechones puntiagudos alrededor del cuello
    for dy, dz, w, h, rot in (
        (36, -18, 10.5, 9, -28),
        (39, -12, 11.2, 9.5, -22),
        (38, -6, 9.8, 8.5, -18),
        (35, 0, 8.5, 7, -14),
    ):
        cbox(m, 'body', (-w, dy - 2, dz - 2.2), (w, dy + h - 2, dz + 2.6), fur_silv, rotation=(rot, 0, 0), origin=(0, dy, dz))
    # Mechones laterales afilados de la melena (3 picos por lado)
    for y, z, ln, rz in ((33, -15, 7.5, -32), (28, -12, 7.0, -38), (34, -8, 6.5, -28), (27, -6, 6.0, -34)):
        cmirror(m, 'body', (8.5, y - 2.0, z - 1.8), (8.5 + ln, y + 2.2, z + 1.8), fur_silv, rotation=(0, -24, rz), origin=(9, y, z))

    # Cabeza lupina feroz, hocico largo y boca gruñendo abierta
    m.bone('head', (0, 35, -17), 'body')
    cbox(m, 'head', (-7.5, 31, -30), (7.5, 43.5, -16), fur_dark)
    cbox(m, 'head', (-6.5, 42, -28), (6.5, 46, -17), fur_silv)
    # Hocico alargado + trufa + colmillos
    cbox(m, 'head', (-4.6, 34.5, -42), (4.6, 40.5, -29), fur_dark)
    cbox(m, 'head', (-2.2, 38.0, -43.6), (2.2, 40.8, -41.4), claw_c)
    cmirror(m, 'head', (2.6, 32.0, -41.0), (4.1, 35.0, -39.4), p_glow('#f2f6ff', '#ffffff'))
    cmirror(m, 'head', (1.0, 32.8, -40.5), (2.2, 34.6, -39.3), p_glow('#f2f6ff', '#ffffff'))
    # Ojos violetas rasgados + media luna dorada
    cmirror(m, 'head', (2.8, 38.2, -31.0), (6.8, 40.4, -29.6), eye_v)
    cbox(m, 'head', (-1.4, 41.2, -30.8), (1.4, 43.6, -29.8), lunar_g)
    # Orejas largas de lobo echadas hacia atras
    cmirror(m, 'head', (4.2, 43, -24), (8.2, 54, -19.5), fur_silv, rotation=(-16, 0, -14), origin=(6.0, 44, -22))
    cmirror(m, 'head', (5.0, 44.5, -24.4), (7.4, 51, -23.3), maw_v, rotation=(-16, 0, -14), origin=(6.0, 44, -22))
    # Mandibula abierta mostrando fauces violetas
    m.bone('jaw', (0, 33, -29), 'head', rotation=(14, 0, 0))
    cbox(m, 'jaw', (-4.0, 29.0, -41), (4.0, 33.0, -29), fur_dark)
    cbox(m, 'jaw', (-2.8, 32.2, -39.5), (2.8, 33.5, -30), maw_v)
    cmirror(m, 'jaw', (2.2, 32.6, -40.4), (3.5, 34.6, -39.0), p_glow('#f2f6ff', '#ffffff'))

    # 4 patas musculosas en postura ancha depredadora con runas violetas
    legs = [('leg_fl', 9.2, -13, -10), ('leg_fr', -9.2, -13, -10), ('leg_bl', 8.8, 13, 12), ('leg_br', -8.8, 13, 12)]
    for bn, lx, lz, tilt in legs:
        m.bone(bn, (lx, 24, lz), 'body')
        cbox(m, bn, (lx - 3.8, 11, lz - 3.8), (lx + 3.8, 25, lz + 3.8), fur_rune, rotation=(tilt, 0, 0), origin=(lx, 22, lz))
        cbox(m, bn, (lx - 3.2, 3.5, lz - 3.2), (lx + 3.2, 13, lz + 3.2), fur_silv)
        cbox(m, bn, (lx - 4.0, 0, lz - 6.2), (lx + 4.0, 4.4, lz + 3.8), fur_silv)
        for dx in (-2.9, -0.5, 1.9):
            cbox(m, bn, (lx + dx, 0, lz - 7.8), (lx + dx + 1.3, 2.2, lz - 6.0), claw_c)

    # Cola feroz en abanico con destello violeta
    m.bone('tail', (0, 32, 17), 'body', rotation=(-28, 0, 0))
    cbox(m, 'tail', (-4.2, 27, 16), (4.2, 36, 30), fur_rune)
    cbox(m, 'tail', (-3.2, 31, 18), (3.2, 38, 29), fur_silv)
    m.bone('tail_tip', (0, 32, 30), 'tail', rotation=(22, 0, 0))
    cbox(m, 'tail_tip', (-3.2, 28, 29), (3.2, 36, 43), fur_silv)
    cbox(m, 'tail_tip', (-1.4, 30.5, 31), (1.4, 34.0, 45), eye_v)

    idle_ch = {
        'body': {'scale': (1, '1+math.sin(q.anim_time*128)*0.02', 1)},
        'head': {'rotation': (wave(3, 0.36), wave(5, 0.25, 40), 0)},
        'jaw': {'rotation': ('14+' + wave(6, 0.72), 0, 0)},
        'tail': {'rotation': (-28, wave(14, 0.45), 0)},
        'tail_tip': {'rotation': (22, wave(18, 0.45, 50), 0)},
    }
    walk_ch = {
        'leg_fl': {'rotation': (wave(32, 1.05), 0, 0)},
        'leg_br': {'rotation': (wave(32, 1.05), 0, 0)},
        'leg_fr': {'rotation': (wave(-32, 1.05), 0, 0)},
        'leg_bl': {'rotation': (wave(-32, 1.05), 0, 0)},
        'body': {'position': (0, bob(1.8, 1.05), 0), 'rotation': (wave(4, 1.05), 0, wave(3, 1.05))},
        'head': {'rotation': (wave(-4, 1.05), 0, 0)},
        'tail': {'rotation': (-22, wave(20, 1.05), 0)},
    }
    attack_ch = {
        'body': {'rotation': kf((0, 0, 0, 0), (0.25, 14, 0, 0), (0.45, -16, 0, 0), (0.8, 0, 0, 0)),
                 'position': kf((0, 0, 0, 0), (0.25, 0, 2, 2), (0.45, 0, -1, -6), (0.8, 0, 0, 0))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.25, -12, 0, 0), (0.45, 12, 0, 0), (0.8, 0, 0, 0))},
        'jaw': {'rotation': kf((0, 14, 0, 0), (0.25, 44, 0, 0), (0.45, 4, 0, 0), (0.8, 14, 0, 0))},
        'leg_fl': {'rotation': kf((0, 0, 0, 0), (0.25, 45, 0, 0), (0.45, -24, 0, 0), (0.8, 0, 0, 0))},
    }
    aullido_ch = {
        'body': {'rotation': kf((0, 0, 0, 0), (0.35, 22, 0, 0), (1.1, 24, 0, 0), (1.5, 0, 0, 0)),
                 'position': kf((0, 0, 0, 0), (0.35, 0, 2.5, 1), (1.1, 0, 2.5, 1), (1.5, 0, 0, 0))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.35, -48, 0, 0), (1.1, -52, 0, 0), (1.5, 0, 0, 0))},
        'jaw': {'rotation': kf((0, 14, 0, 0), (0.35, 46, 0, 0), (1.1, 50, 0, 0), (1.5, 14, 0, 0))},
        'tail': {'rotation': kf((0, -28, 0, 0), (0.35, -42, 0, 0), (1.5, -28, 0, 0))},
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
        'jaw': {'rotation': kf((0, 14, 0, 0), (1.0, 30, 0, 0))},
    }

    m.anim('idle', 2.8, idle_ch)
    m.anim('walk', 0.95, walk_ch)
    m.anim('attack', 0.8, attack_ch, loop='once')
    m.anim('aullido', 1.5, aullido_ch, loop='once')
    m.anim('zarpazo_eclipse', 1.1, zarpazo_ch, loop='once')
    m.anim('death', 1.0, death_ch, loop='once')
    return m


# ==============================================================================
# 3. SENOR DE LAS BRASAS (Golem volcanico V-taper con punos abiertos y cuernos curvos, ~4.2b)
# ==============================================================================
def senor_brasas():
    m = PixelModel('astral_senor_brasas', hitbox=((-24, 0, -16), (24, 66, 16)))
    rock = p_magma_rock('#231e25', '#362e3a', '#131016', veins=0.14)
    rock_heavy = p_magma_rock('#1b171e', '#2d2632', '#0f0c11', veins=0.22)
    lava = p_glow('#ff5e00', '#ffe45e', '#b02400')
    horn_lo = p_glow('#ff5400', '#ffa418', '#8a2000')
    horn_hi = p_glow('#ffbe26', '#fff6b0', '#dc5400')
    eye_o = p_glow('#ff8a00', '#fff8b0', '#c42e00')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 26, 0), 'death_root')
    # Silueta en V: pecho ancho, cintura angosta, espacio libre entre torso y brazos
    cbox(m, 'body', (-12.5, 32, -9.5), (12.5, 52, 9.5), rock)
    cbox(m, 'body', (-8.5, 22, -7.2), (8.5, 33, 7.2), rock_heavy)  # cintura estrecha
    # Grieta de magma en T limpia en el pecho + grieta dorsal
    cbox(m, 'body', (-8.8, 42.5, -10.3), (8.8, 46.5, -9.0), lava)
    cbox(m, 'body', (-2.8, 28.0, -10.4), (2.8, 44.5, -9.0), lava)
    cbox(m, 'body', (-1.5, 36.0, -10.8), (1.5, 43.0, -9.8), p_glow('#fff6b0', '#ffffff'))
    cbox(m, 'body', (-2.2, 32.0, 9.1), (2.2, 47.0, 10.1), lava)
    # Hombreras sobresalientes separadas
    cmirror(m, 'body', (12.0, 44, -10.5), (21.5, 55.5, 10.5), rock_heavy)
    cmirror(m, 'body', (14.0, 54.5, -6.5), (20.0, 58.5, 6.5), rock)

    # Cabeza volcanica hundida + cuernos largos curvos hacia afuera y arriba
    m.bone('head', (0, 52, -2), 'body')
    cbox(m, 'head', (-7.2, 51, -9.0), (7.2, 62.5, 6.0), rock)
    cbox(m, 'head', (-6.2, 61, -8.0), (6.2, 64.5, 5.0), rock_heavy)
    cmirror(m, 'head', (1.8, 55.5, -9.8), (5.4, 58.0, -8.8), eye_o)
    cbox(m, 'head', (-6.6, 58.0, -10.2), (6.6, 60.0, -8.6), rock_heavy)
    cbox(m, 'head', (-3.2, 52.0, -9.6), (3.2, 53.8, -8.8), lava)
    for sx in (1, -1):
        for (x0, x1, y0, y1, z0, z1, pnt) in (
            (7.0, 13.5, 58.0, 62.5, -4.0, 1.0, horn_lo),
            (12.5, 17.5, 60.5, 66.5, -5.0, 0.0, horn_lo),
            (12.0, 16.5, 66.0, 70.5, -6.0, -1.5, horn_hi),
            (9.5, 13.5, 69.5, 72.5, -6.5, -2.5, horn_hi),
        ):
            a0, a1 = sorted((x0 * sx, x1 * sx))
            cbox(m, 'head', (a0, y0, z0), (a1, y1, z1), pnt)

    # Brazos separados hacia afuera en angulo heroico con punos colosales incandescentes
    for bn, sx in (('arm_l', 1), ('arm_r', -1)):
        m.bone(bn, (21 * sx, 48, 0), 'body', rotation=(0, 0, 16 * sx))
        x0, x1 = sorted((17.5 * sx, 26.5 * sx))
        cbox(m, bn, (x0, 31, -6.0), (x1, 48, 6.0), rock)
        fx0, fx1 = sorted((17.5 * sx, 31.0 * sx))
        cbox(m, bn, (fx0, 12, -7.8), (fx1, 32, 7.8), rock_heavy)
        kx0, kx1 = sorted((19.5 * sx, 29.0 * sx))
        cbox(m, bn, (kx0, 13.5, -8.4), (kx1, 20.5, -7.2), lava)
        cbox(m, bn, (kx0, 22.0, -8.3), (kx1, 26.0, -7.3), horn_lo)
        for z in (-5.2, -0.5, 4.2):
            cbox(m, bn, (min(20 * sx, 28.5 * sx), 10.2, z - 1.8), (max(20 * sx, 28.5 * sx), 13.2, z + 1.8), rock)

    # Piernas abiertas en postura estable (clara luz entre piernas)
    for bn, lx, ang in (('leg_l', 9.2, 8), ('leg_r', -9.2, -8)):
        m.bone(bn, (lx, 23, 0), 'body', rotation=(0, 0, ang))
        cbox(m, bn, (lx - 4.8, 9.5, -5.5), (lx + 4.8, 24, 5.5), rock)
        cbox(m, bn, (lx - 5.6, 0, -7.2), (lx + 5.6, 10.5, 6.2), rock_heavy)
        cbox(m, bn, (lx - 4.6, 2.5, -7.7), (lx + 4.6, 5.2, -6.6), lava)

    idle_ch = {
        'body': {'scale': (1, '1+math.sin(q.anim_time*120)*0.018', 1)},
        'head': {'rotation': (wave(2.5, 0.33), wave(5, 0.22), 0)},
        'arm_l': {'rotation': (wave(4, 0.33), 0, '16+' + wave(3, 0.33))},
        'arm_r': {'rotation': (wave(-4, 0.33), 0, '-16+' + wave(-3, 0.33))},
    }
    walk_ch = {
        'leg_l': {'rotation': (wave(24, 0.77), 0, 8)},
        'leg_r': {'rotation': (wave(-24, 0.77), 0, -8)},
        'arm_l': {'rotation': (wave(-22, 0.77), 0, 16)},
        'arm_r': {'rotation': (wave(22, 0.77), 0, -16)},
        'body': {'position': (0, bob(1.6, 0.77), 0), 'rotation': (-3, wave(5, 0.77), wave(3, 0.77))},
    }
    attack_ch = {
        'arm_r': {'rotation': kf((0, 0, 0, 14), (0.32, 145, 0, -10), (0.52, 28, 0, 16), (0.95, 0, 0, 14))},
        'arm_l': {'rotation': kf((0, 0, 0, -14), (0.32, -20, 0, -24), (0.52, 45, 0, -6), (0.95, 0, 0, -14))},
        'body': {'rotation': kf((0, 0, 0, 0), (0.32, 10, 18, 0), (0.52, -16, -20, 0), (0.95, 0, 0, 0))},
    }
    golpe_magma_ch = {
        'arm_l': {'rotation': kf((0, 0, 0, -14), (0.45, 172, 0, -8), (0.6, 178, 0, -8), (0.75, 40, 0, 6), (1.25, 0, 0, -14))},
        'arm_r': {'rotation': kf((0, 0, 0, 14), (0.45, 172, 0, 8), (0.6, 178, 0, 8), (0.75, 40, 0, -6), (1.25, 0, 0, 14))},
        'body': {'rotation': kf((0, 0, 0, 0), (0.45, 12, 0, 0), (0.75, -28, 0, 0), (1.25, 0, 0, 0)),
                 'position': kf((0, 0, 0, 0), (0.45, 0, 2, 0), (0.75, 0, -5, -2), (1.25, 0, 0, 0))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.45, -12, 0, 0), (0.75, 18, 0, 0), (1.25, 0, 0, 0))},
    }
    escudo_brasas_ch = {
        'arm_l': {'rotation': kf((0, 0, 0, -14), (0.35, 82, 34, 24), (0.8, 82, 34, 24), (1.0, 40, -35, -38), (1.3, 0, 0, -14))},
        'arm_r': {'rotation': kf((0, 0, 0, 14), (0.35, 82, -34, -24), (0.8, 82, -34, -24), (1.0, 40, 35, 38), (1.3, 0, 0, 14))},
        'body': {'rotation': kf((0, 0, 0, 0), (0.35, -8, 0, 0), (0.8, -8, 0, 0), (1.0, 14, 0, 0), (1.3, 0, 0, 0))},
    }
    death_ch = {
        'death_root': {'rotation': kf((0, 0, 0, 0), (0.5, -35, 0, 0), (1.0, -88, 0, 0), (1.2, -90, 0, 0)),
                       'position': kf((0, 0, 0, 0), (0.5, 0, -4, -6), (1.2, 0, 4, -14))},
        'arm_l': {'rotation': kf((0, 0, 0, -14), (1.2, 70, 0, -18))},
        'arm_r': {'rotation': kf((0, 0, 0, 14), (1.2, 70, 0, 18))},
    }

    m.anim('idle', 3.0, idle_ch)
    m.anim('walk', 1.3, walk_ch)
    m.anim('attack', 0.95, attack_ch, loop='once')
    m.anim('golpe_magma', 1.25, golpe_magma_ch, loop='once')
    m.anim('escudo_brasas', 1.3, escudo_brasas_ch, loop='once')
    m.anim('death', 1.2, death_ch, loop='once')
    return m


# ==============================================================================
# 4. COLOSO VACIO (Gigante del End jugable ~5.3b alto, extremidades abiertas y cubos orbitando)
# ==============================================================================
def coloso_vacio():
    m = PixelModel('astral_coloso_vacio', hitbox=((-18, 0, -12), (18, 84, 12)))
    obs = p_rune_stone('#150f21', '#281d3d', '#0b0713', '#b84eff', '#f2bdff', density=2)
    obs_plain = p_noise('#181124', '#2a1f40', '#0c0815', seed='cv', blobs=10)
    endst = p_noise('#d8d2a6', '#f0ebc4', '#aea77d', seed='es', blobs=9)
    crys = p_glow('#bc48ff', '#ffffff', '#6312b5')
    crys_d = p_glow('#902ce4', '#e8a8ff', '#450d82')
    eye_m = p_glow('#e670ff', '#ffffff', '#7a14bd')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 44, 0), 'death_root')
    # Torso estilizado en T con cintura delgada
    cbox(m, 'body', (-10.0, 48, -5.8), (10.0, 71, 5.8), obs)
    cbox(m, 'body', (-6.5, 40, -4.5), (6.5, 49, 4.5), obs_plain)
    cmirror(m, 'body', (9.5, 64, -6.5), (15.5, 72.5, 6.5), obs)

    # Gran cristal estelar 3D incrustado en el pecho
    m.bone('cristal', (0, 60, -6.6), 'body')
    cbox(m, 'cristal', (-2.4, 52.5, -8.2), (2.4, 67.5, -5.2), crys_d)
    cbox(m, 'cristal', (-5.5, 57.5, -8.2), (5.5, 62.5, -5.2), crys_d)
    cbox(m, 'cristal', (-3.4, 56.5, -9.0), (3.4, 63.5, -5.6), crys, rotation=(0, 0, 45), origin=(0, 60, -7.2))

    # Cabeza del End con ojos magenta luminosos
    m.bone('head', (0, 72, 0), 'body')
    cbox(m, 'head', (-5.8, 72, -5.8), (5.8, 83.5, 5.8), obs)
    cmirror(m, 'head', (1.4, 76.5, -6.5), (5.0, 78.6, -5.5), eye_m)
    cbox(m, 'head', (-3.6, 83.5, -3.2), (3.6, 85.2, 3.2), crys_d)

    # Brazos larguisimos abiertos hacia afuera con garras de endstone
    for bn, sx in (('arm_l', 1), ('arm_r', -1)):
        m.bone(bn, (15.0 * sx, 68, 0), 'body', rotation=(0, 0, 14 * sx))
        x0, x1 = sorted((12.8 * sx, 17.6 * sx))
        cbox(m, bn, (x0, 44, -3.0), (x1, 68, 3.0), obs_plain)
        cbox(m, bn, (x0, 22, -3.2), (x1, 45, 3.2), endst)
        cbox(m, bn, (x0 - 0.3, 33, -3.5), (x1 + 0.3, 36, 3.5), obs)
        for dz in (-2.6, 0.0, 2.6):
            cbox(m, bn, (min(13.8 * sx, 16.4 * sx), 12, dz - 0.8), (max(13.8 * sx, 16.4 * sx), 22.5, dz + 0.8), endst)

    # Piernas largas separadas en postura firme (luz clara entre piernas)
    for bn, lx, ang in (('leg_l', 6.8, 6), ('leg_r', -6.8, -6)):
        m.bone(bn, (lx, 41, 0), 'body', rotation=(0, 0, ang))
        cbox(m, bn, (lx - 3.0, 20, -3.2), (lx + 3.0, 42, 3.2), obs_plain)
        cbox(m, bn, (lx - 2.9, 0, -3.5), (lx + 2.9, 21, 3.5), endst)
        cbox(m, bn, (lx - 3.3, 0, -4.5), (lx + 3.3, 4.2, 3.8), obs)

    # 6 cubos runicos flotando claramente en el aire a los costados de los hombros
    m.bone('cubos_l', (25, 72, 0), 'body')
    for (cx, cy, cz, s) in ((25, 78, -3, 3.8), (32, 69, 4, 3.3), (24, 61, 8, 2.8)):
        cbox(m, 'cubos_l', (cx - s, cy - s, cz - s), (cx + s, cy + s, cz + s), obs,
             rotation=(18, 28, 12), origin=(cx, cy, cz))
    m.bone('cubos_r', (-25, 72, 0), 'body')
    for (cx, cy, cz, s) in ((-25, 78, -3, 3.8), (-32, 69, 4, 3.3), (-24, 61, 8, 2.8)):
        cbox(m, 'cubos_r', (cx - s, cy - s, cz - s), (cx + s, cy + s, cz + s), obs,
             rotation=(-18, -28, -12), origin=(cx, cy, cz))

    idle_ch = {
        'body': {'position': (0, wave(1.0, 0.31), 0)},
        'head': {'rotation': (wave(3, 0.31), wave(7, 0.22), 0)},
        'cristal': {'scale': ('1+math.sin(q.anim_time*220)*0.12',) * 3},
        'cubos_l': {'position': (0, wave(2.4, 0.5), 0), 'rotation': (wave(12, 0.35), 'q.anim_time*50', 0)},
        'cubos_r': {'position': (0, wave(2.4, 0.5, 180), 0), 'rotation': (wave(-12, 0.35), 'q.anim_time*-50', 0)},
    }
    walk_ch = {
        'leg_l': {'rotation': (wave(24, 0.83), 0, 6)},
        'leg_r': {'rotation': (wave(-24, 0.83), 0, -6)},
        'arm_l': {'rotation': (wave(-18, 0.83), 0, 14)},
        'arm_r': {'rotation': (wave(18, 0.83), 0, -14)},
        'body': {'position': (0, bob(1.5, 0.83), 0), 'rotation': (-4, wave(4, 0.83), 0)},
        'cubos_l': {'position': (0, wave(2.0, 0.83), 2)},
        'cubos_r': {'position': (0, wave(-2.0, 0.83), 2)},
    }
    attack_ch = {
        'arm_r': {'rotation': kf((0, 0, 0, 14), (0.28, 125, 0, -24), (0.48, 25, 0, 18), (0.85, 0, 0, 14))},
        'arm_l': {'rotation': kf((0, 0, 0, -14), (0.28, -18, 0, -20), (0.48, 35, 0, -8), (0.85, 0, 0, -14))},
        'body': {'rotation': kf((0, 0, 0, 0), (0.28, 8, 20, 0), (0.48, -14, -22, 0), (0.85, 0, 0, 0))},
    }
    pulso_vacio_ch = {
        'arm_l': {'rotation': kf((0, 0, 0, -14), (0.4, 30, 0, -72), (0.75, 45, 0, -88), (1.3, 0, 0, -14))},
        'arm_r': {'rotation': kf((0, 0, 0, 14), (0.4, 30, 0, 72), (0.75, 45, 0, 88), (1.3, 0, 0, 14))},
        'body': {'rotation': kf((0, 0, 0, 0), (0.4, 14, 0, 0), (0.75, -12, 0, 0), (1.3, 0, 0, 0))},
        'cristal': {'scale': kf((0, 1, 1, 1), (0.4, 1.5, 1.5, 1.5), (0.75, 1.85, 1.85, 1.85), (1.3, 1, 1, 1))},
        'cubos_l': {'rotation': kf((0, 0, 0, 0), (0.75, 0, 360, 0), (1.3, 0, 720, 0))},
        'cubos_r': {'rotation': kf((0, 0, 0, 0), (0.75, 0, -360, 0), (1.3, 0, -720, 0))},
    }
    clones_vacio_ch = {
        'arm_l': {'rotation': kf((0, 0, 0, -14), (0.4, 155, 0, -24), (0.8, 165, 0, -18), (1.2, 0, 0, -14))},
        'arm_r': {'rotation': kf((0, 0, 0, 14), (0.4, 155, 0, 24), (0.8, 165, 0, 18), (1.2, 0, 0, 14))},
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
# 5. MAESTRA DEL GREMIO (NPC del lobby, rig npc_tanda3c, ref maestra-gremio-y-ruinas)
# ==============================================================================
def maestra_gremio():
    """Maestra del Gremio de Cazadores: rig 3D chibi-heroico de npc_tanda3c (1.8b caja jugador)."""
    m = PixelModel('astral_npc_maestra_gremio', hitbox=((-4.8, 0, -4.8), (4.8, 28.8, 4.8)))
    skin = p_noise('#ebb898', '#f6ceb2', '#cf9374', seed='mg_sk', blobs=24)
    hair = p_noise('#2a2020', '#423232', '#181111', seed='mg_hr', blobs=10)
    streak = p_noise('#e4e8f2', '#ffffff', '#b8c0d4', seed='mg_st', blobs=12)
    coat = p_noise('#2a2632', '#3f394a', '#191620', seed='mg_ct', blobs=10)
    leather = p_noise('#5a3824', '#7a4d32', '#3d2416', seed='mg_lt', blobs=10)
    teal = p_noise('#1d6d72', '#2f989e', '#124a4e', seed='mg_tl', blobs=10)
    gold = p_noise('#e8b23a', '#ffe078', '#b07b1a', seed='mg_gd', blobs=14)
    parch = p_noise('#ead4a2', '#f7e8c4', '#c7aa72', seed='mg_pc', blobs=14)
    seal_r = p_glow('#c92a2a', '#ff5a5a', '#7c1212')
    ivory = p_noise('#ece7d6', '#ffffff', '#bfb8a2', seed='mg_iv', blobs=14)

    m.bone('root', (0, 0, 0))
    m.bone('body', (0, 5, 0), 'root')
    m.bone('head', (0, 15, 0), 'body')
    m.bone('arm_r', (6.75, 14, 0), 'body', rotation=(28, 0, -6))
    m.bone('arm_l', (-6.75, 14, 0), 'body', rotation=(12, -10, 14))
    m.bone('leg_r', (2.5, 5, 0), 'root')
    m.bone('leg_l', (-2.5, 5, 0), 'root')

    # Piernas y botas de cuero con hebillas doradas
    for b, x in (('leg_r', 0.5), ('leg_l', -4.5)):
        cbox(m, b, (x, 2.5, -2.1), (x + 4, 5.5, 2.1), coat)
        cbox(m, b, (x - 0.3, 0, -3.1), (x + 4.3, 3.0, 2.3), leather)
        cbox(m, b, (x + 1.0, 1.4, -3.4), (x + 3.0, 2.6, -2.8), gold)

    # Torso: abrigo oscuro con bordes dorados, bufanda turquesa y estandarte con brujula
    coat_front = p_seq(coat, p_on('north', lambda f: (
        f.rect(0, 0, 1, f.h, '#e8b23a'),
        f.rect(f.w - 1, 0, 1, f.h, '#e8b23a'),
        f.rect(f.w // 2 - 1, 1, 2, f.h - 2, '#1d6d72'),
        f.set(f.w // 2, 3, '#ffe078'),
        f.set(f.w // 2, 6, '#ffe078'),
    )))
    cbox(m, 'body', (-5, 5, -3), (5, 15, 3), coat_front)
    # Capa/bufanda turquesa en los hombros
    cbox(m, 'body', (-5.8, 12.6, -3.6), (5.8, 15.6, 3.8), teal)
    cbox(m, 'body', (-5.4, 5.5, 2.9), (5.4, 14.5, 3.8), teal)  # capa corta atras
    # Faldilla frontal turquesa con estrella dorada del Gremio
    tabard = p_seq(teal, p_on('north', lambda f: (
        f.rect(0, f.h - 1, f.w, 1, '#e8b23a'),
        f.set(f.w // 2, f.h // 2, '#ffe078'),
        f.set(f.w // 2 - 1, f.h // 2, '#e8b23a'),
        f.set(f.w // 2 + 1, f.h // 2, '#e8b23a'),
        f.set(f.w // 2, f.h // 2 - 1, '#e8b23a'),
        f.set(f.w // 2, f.h // 2 + 1, '#e8b23a'),
    )))
    cbox(m, 'body', (-2.4, 2.2, -3.5), (2.4, 7.6, -2.8), tabard)
    # Cinturon de cuero + hebilla dorada + trofeo de craneo en la cadera derecha
    cbox(m, 'body', (-5.4, 7.2, -3.4), (5.4, 9.0, 3.4), leather)
    cbox(m, 'body', (-1.6, 6.8, -3.9), (1.6, 9.4, -3.2), gold)
    cbox(m, 'body', (2.6, 4.0, -4.1), (5.2, 6.8, -2.9), ivory)  # craneo trofeo
    cbox(m, 'body', (2.1, 6.4, -3.8), (3.0, 7.6, -3.1), ivory)  # cuernito izq
    cbox(m, 'body', (4.8, 6.4, -3.8), (5.7, 7.6, -3.1), ivory)  # cuernito der

    # Carcaj de flechas en la espalda
    cbox(m, 'body', (-4.2, 8.2, 3.6), (-0.8, 16.2, 6.4), leather, rotation=(0, 0, 22), origin=(-2.5, 12, 5))
    for dx, dz in ((-3.5, 4.2), (-2.3, 5.1), (-1.4, 4.4)):
        cbox(m, 'body', (dx, 15.5, dz), (dx + 0.9, 19.2, dz + 0.9), ivory, rotation=(0, 0, 22), origin=(-2.5, 12, 5))
        cbox(m, 'body', (dx - 0.3, 18.2, dz - 0.3), (dx + 1.2, 19.6, dz + 1.2), gold, rotation=(0, 0, 22), origin=(-2.5, 12, 5))

    # Brazos con mangas oscuras, punos dorados y pergamino sellado en la mano derecha
    for b, sx in (('arm_r', 1), ('arm_l', -1)):
        x0, x1 = (5.0, 8.5) if sx > 0 else (-8.5, -5.0)
        cbox(m, b, (x0, 7.2, -2.0), (x1, 15.0, 2.0), coat)
        cbox(m, b, (x0 - 0.5, 6.8, -2.5), (x1 + 0.5, 8.6, 2.5), gold)
        cbox(m, b, (x0 + 0.5, 5.4, -1.5), (x1 - 0.5, 7.2, 1.5), skin)
    # Pergamino en mano derecha con sello rojo
    cbox(m, 'arm_r', (5.4, 4.6, -4.8), (8.2, 7.4, 1.6), parch)
    cbox(m, 'arm_r', (6.2, 5.4, -5.1), (7.4, 6.6, -4.5), seal_r)
    cbox(m, 'arm_r', (5.2, 5.5, -2.2), (8.4, 6.5, -1.2), seal_r)

    # Cabeza con cicatriz en mejilla, sonrisa calida y rodete con mechon blanco
    face = [
        "hhHHhhhhhh",
        "hSSHHSSSSh",
        "hSSSSSSSSh",
        "SddSSSSddS",
        "SwpSSSSpwS",
        "SScSSSSSSS",
        "SScSnnSSSS",
        "SSSmmmmSSS",
        "SSSSSSSSSS",
        "ssssssssss",
    ]
    pal = {
        'S': '#ebb898', 's': '#cf9374', 'w': '#ffffff', 'p': '#2e2226', 'd': '#2a2020',
        'n': '#dc9678', 'm': '#9c4b42', 'c': '#b85048', 'h': '#2a2020', 'H': '#e4e8f2',
    }
    cbox(m, 'head', (-5, 15, -5), (5, 25, 5), skin,
         north=p_seq(skin, p_rows('north', face, pal)),
         south=hair, east=hair, west=hair, up=hair)
    # Flequillo con volumen + mechon blanco lateral derecho (sin tapar los ojos)
    cbox(m, 'head', (-5.4, 23.0, -5.6), (5.4, 25.8, 5.4), hair)
    cbox(m, 'head', (3.4, 20.8, -5.7), (5.4, 25.9, -4.4), streak)
    cbox(m, 'head', (4.8, 17.5, -5.2), (5.8, 24.5, 4.8), hair)
    cbox(m, 'head', (-5.8, 17.5, -5.2), (-4.8, 24.5, 4.8), hair)
    cbox(m, 'head', (-0.9, 18.2, -5.7), (0.9, 19.8, -4.9), p_noise('#dc9678', '#ebb898', '#c47e62', seed='mg_ns'))
    # Rodete alto atras con banda dorada
    cbox(m, 'head', (-2.8, 24.8, 1.5), (2.8, 29.4, 6.8), hair)
    cbox(m, 'head', (-3.2, 24.4, 1.2), (3.2, 25.8, 6.2), gold)
    cbox(m, 'head', (0.4, 26.2, 1.4), (2.4, 29.0, 4.8), streak)

    m.anim('idle', 4.0, {
        'body': {'scale': (1, '1+math.sin(q.anim_time*90)*0.015', 1)},
        'head': {'rotation': (swing(1.5, 0.25), swing(5, 0.25, 30), 0)},
        'arm_l': {'rotation': (12, -10, '14+math.sin(q.anim_time*90)*4')},
        'arm_r': {'rotation': ('28+math.sin(q.anim_time*90)*2', 0, -6)},
    })
    m.anim('saludo', 1.5, {
        'arm_l': {'rotation': kf((0, 12, -10, 14), (0.35, 30, 0, 118), (0.65, 30, 0, 96), (0.95, 30, 0, 118), (1.5, 12, -10, 14))},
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
    """Genera arte-jefes-caza.png y arte-maestra.png junto a referencias y modelos actuales."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    import creatures as existing_creatures
    import npc_tanda3c as existing_npcs

    # --- Preview 1: Jefes de Caza vs Referencia y Jefes actuales (Yeti, Golem Forja, Cangrejo)
    boss_models = [(fn(),) for fn in HUNT_BOSSES]
    boss_imgs = [(m, m.export()[1]) for (m,) in boss_models]
    cur_bosses = [existing_creatures.yeti(), existing_creatures.golem_forja(), existing_creatures.cangrejo()]
    cur_imgs = [(m, m.export()[1]) for m in cur_bosses]

    W, H = 1760, 1180
    sheet = Image.new('RGBA', (W, H), (16, 17, 25, 255))
    d = ImageDraw.Draw(sheet)
    d.text((24, 14), 'ASTRALRPG — JEFES DE CAZA (E4): Modelos 3D nuevos vs Referencia y Jefes actuales', font=_font(24), fill=(255, 224, 130, 255))

    # Fila superior (2x2 nuevos a la izquierda, referencia a la derecha)
    for i, (m, img) in enumerate(boss_imgs):
        meta = model_metadata(m, 'E4', 'jefe_caza')
        dims = meta['dimensiones_bloques']
        sub = f"{dims['ancho_x']}x{dims['alto_y']}x{dims['largo_z']}b | {meta['cubos']} cubos | anims: {', '.join(meta['animaciones'])}"
        card = render_model_card(m, img, m.name, sub, card_w=460, card_h=330, sc=3)
        sheet.alpha_composite(card, (24 + (i % 2) * 474, 58 + (i // 2) * 344))

    ref_path = Path(ref_dir) / 'jefes-de-caza.png'
    if ref_path.exists():
        ref_im = Image.open(ref_path).convert('RGBA')
        ref_box = _fit(ref_im, 760, 674, bg=(20, 22, 32, 255))
        sheet.alpha_composite(ref_box, (978, 58))
        d.rectangle((978, 58, 978 + 759, 58 + 673), outline=(140, 110, 60, 255), width=2)
        d.text((990, 66), 'REFERENCIA DEL DUENO (jefes-de-caza.png)', font=_font(15), fill=(255, 215, 120, 255))

    # Fila inferior: comparacion con 3 jefes actuales
    d.text((24, 754), 'COMPARACION CON JEFES ACTUALES DE ASTRALRPG (mismo motor BetterModel):', font=_font(18), fill=(155, 215, 240, 255))
    for i, (m, img) in enumerate(cur_imgs):
        card = render_model_card(m, img, f"ACTUAL: {m.name}", f"{len(m.cubes)} cubos | {len(m.anims)} anims", card_w=560, card_h=360, sc=4)
        sheet.alpha_composite(card, (24 + i * 576, 790))

    sheet.save(out_dir / 'arte-jefes-caza.png')

    # --- Preview 2: Maestra del Gremio vs Referencia y NPCs actuales (Mago, Herrero)
    mg = maestra_gremio()
    mg_img = mg.export()[1]
    npc_cur = [existing_npcs.mago(), existing_npcs.herrero()]
    npc_imgs = [(m, m.export()[1]) for m in npc_cur]

    MW, MH = 1520, 820
    msheet = Image.new('RGBA', (MW, MH), (16, 17, 25, 255))
    md = ImageDraw.Draw(msheet)
    md.text((24, 14), 'ASTRALRPG — MAESTRA DEL GREMIO (E4 NPC Lobby) vs Referencia y NPCs actuales', font=_font(22), fill=(255, 224, 130, 255))

    v_front = preview3d(mg, mg_img, 24, 18, 7, background=(28, 30, 42, 255))
    v_back = preview3d(mg, mg_img, 200, 18, 7, background=(28, 30, 42, 255))
    v_side = preview3d(mg, mg_img, -35, 18, 7, background=(28, 30, 42, 255))
    mg_panel = Image.new('RGBA', (620, 400), (24, 26, 36, 255))
    mpd = ImageDraw.Draw(mg_panel)
    mpd.rectangle((0, 0, 619, 399), outline=(120, 170, 160, 255), width=2)
    mpd.text((12, 10), 'NUEVO: astral_npc_maestra_gremio (frente / 3/4 / espalda)', font=_font(16), fill=(180, 245, 235, 255))
    mpd.text((12, 30), f'{len(mg.cubes)} cubos | hitbox jugador 0.6x1.8b | anims: idle, saludo', font=_font(13), fill=(175, 190, 215, 255))
    mg_panel.alpha_composite(_fit(v_front, 198, 336), (8, 54))
    mg_panel.alpha_composite(_fit(v_side, 198, 336), (210, 54))
    mg_panel.alpha_composite(_fit(v_back, 198, 336), (412, 54))
    msheet.alpha_composite(mg_panel, (24, 58))

    # Recorte de la referencia (solo la mitad izquierda: Maestra del Gremio)
    ref_mg = Path(ref_dir) / 'maestra-gremio-y-ruinas.png'
    if ref_mg.exists():
        rim = Image.open(ref_mg).convert('RGBA')
        rim_crop = rim.crop((0, int(rim.height * 0.08), int(rim.width * 0.31), int(rim.height * 0.92)))
        msheet.alpha_composite(_fit(rim_crop, 440, 720, bg=(20, 22, 32, 255)), (1056, 58))
        md.rectangle((1056, 58, 1495, 777), outline=(140, 110, 60, 255), width=2)
        md.text((1068, 66), 'REFERENCIA', font=_font(14), fill=(255, 215, 120, 255))

    # Comparacion con Mago y Herrero actuales
    md.text((24, 474), 'COMPARACION CON NPCs ACTUALES DEL LOBBY (npc_tanda3c):', font=_font(16), fill=(155, 215, 240, 255))
    for i, (nm, nimg) in enumerate(npc_imgs):
        card = render_model_card(nm, nimg, f'ACTUAL: {nm.name}', f'{len(nm.cubes)} cubos | idle, saludo', card_w=490, card_h=274, sc=5)
        msheet.alpha_composite(card, (24 + i * 504, 504))

    msheet.save(out_dir / 'arte-maestra.png')


def export_all(out_models=ROOT / 'build' / 'models'):
    out_models = Path(out_models)
    out_models.mkdir(parents=True, exist_ok=True)
    meta = []
    notes = {
        'astral_rey_colmena': 'Jefe E4 arañas; habilidades: telarana, salto_colmena; usar s=1.0 (ya a escala jugable ~2.8b alto x 4.6b ancho).',
        'astral_lobo_eclipse': 'Jefe E4 lobos/zombis; habilidades: aullido, zarpazo_eclipse; usar s=1.0 (~3.1b alto x 4.5b largo).',
        'astral_senor_brasas': 'Jefe E4 Nether; habilidades: golpe_magma (impacto 0.75s), escudo_brasas; usar s=1.0 (~4.1b alto).',
        'astral_coloso_vacio': 'Jefe E4 End; habilidades: pulso_vacio, clones_vacio; usar s=1.0 (~5.25b alto jugable, NO 40b).',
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
        print(' -', it['id'], it['dimensiones_bloques'], it['animaciones'])
