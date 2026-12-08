# -*- coding: utf-8 -*-
"""Modelos 3D BetterModel (.bbmodel) de las 10 Criaturas Marinas (E5 Pesca), incluido el Leviatan Astral.

Todas incluyen animaciones: idle, walk, swim, attack, death (+ rugido_astral en el Leviatan),
caja b_astral_hitbox jugable y mtag_nombre. El Leviatan mide ~6.5b de largo en S con hitbox compacta
(~2.4x2.6x4.5b) para nadar sin trabarse en el agua del Oceano Astral.
"""
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for _p in (str(HERE), str(HERE / 'mobs')):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bbmodel import save  # noqa: E402
from animaciones import kf, wave, bob  # noqa: E402
from creatures_tanda3c import PixelModel, shade  # noqa: E402
from build_models import preview3d  # noqa: E402
from arte_sistemas_mobs import (  # noqa: E402
    FK, SIDES, p_noise, p_glow, p_magma_rock, p_seq, p_on, cbox, cmirror,
    model_metadata, _font, _fit, render_model_card,
)


def p_constellation(base='#161e4a', hi='#273678', lo='#0d1230', star='#a8f4ff', line='#48a6ff'):
    """Piel azul/violeta cosmica con puntos de estrellas y lineas de constelacion."""
    def fn(f):
        p_noise(base, hi, lo, seed='cst', blobs=10)(f)
        if f.w < 5 or f.h < 4 or f.face == 'down':
            return
        rng = random.Random(f'star/{f.cube["from"]}/{f.face}')
        pts = [(rng.randint(1, f.w - 2), rng.randint(1, f.h - 2)) for _ in range(max(2, min(5, f.w * f.h // 22)))]
        pts.sort()
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            steps = max(abs(x1 - x0), abs(y1 - y0), 1)
            for s in range(1, steps):
                xx = round(x0 + (x1 - x0) * s / steps)
                yy = round(y0 + (y1 - y0) * s / steps)
                f.set(xx, yy, line)
        for sx, sy in pts:
            f.set(sx, sy, '#ffffff')
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                if 0 <= sx + dx < f.w and 0 <= sy + dy < f.h:
                    f.set(sx + dx, sy + dy, star)
    return fn


def p_scales(base='#1c8899', hi='#3ad0d6', lo='#0e5363'):
    """Escamas marinas en rombo con brillo dorsal."""
    def fn(f):
        rng = random.Random(f'sc/{f.cube["from"]}/{f.face}')
        k0 = FK[f.face]
        for y in range(f.h):
            for x in range(f.w):
                if (x + y) % 4 == 0 or (x - y) % 4 == 0:
                    c = lo
                elif (x + y) % 4 == 2:
                    c = hi
                else:
                    c = base
                f.set(x, y, shade(c, k0 + rng.uniform(-0.03, 0.03)))
    return fn


def p_biolum(base='#3a1c5c', hi='#5c2f8a', lo='#210f38', spot='#3ef6ff'):
    """Cuerpo abisal morado con puntos bioluminiscentes cian."""
    def fn(f):
        p_noise(base, hi, lo, seed='bio', blobs=10)(f)
        if f.w < 4 or f.h < 4:
            return
        rng = random.Random(f'bio/{f.cube["from"]}/{f.face}')
        for _ in range(max(1, f.w * f.h // 24)):
            x, y = rng.randint(1, f.w - 2), rng.randint(1, f.h - 2)
            f.set(x, y, '#c8ffff')
            if x + 1 < f.w:
                f.set(x + 1, y, spot)
    return fn


def p_armor_blue(base='#2e548a', hi='#4b7ec2', lo='#1a3358', trim='#c8d8ec'):
    """Caparazon blindado azul acero con remaches y bordes plateados."""
    def fn(f):
        p_noise(base, hi, lo, seed='ab', blobs=12)(f)
        if f.w >= 4 and f.h >= 4:
            for x in range(f.w):
                f.set(x, 0, trim)
            f.set(1, 1, '#ffffff')
            f.set(f.w - 2, 1, '#ffffff')
    return fn


def p_prismarine_moss(base='#2b8a82', hi='#48b8aa', lo='#175452', moss='#5da83b', coral='#eb5c84'):
    """Piedra marina de prismarina con vetas de musgo y coral."""
    def fn(f):
        p_noise(base, hi, lo, seed='pm', blobs=9)(f)
        rng = random.Random(f'pm/{f.cube["from"]}/{f.face}')
        for _ in range(max(1, f.w * f.h // 20)):
            c = moss if rng.random() < 0.72 else coral
            x, y = rng.randrange(f.w), rng.randrange(f.h)
            for _ in range(rng.randint(2, 3)):
                f.set(x, y, shade(c, FK[f.face]))
                x = max(0, min(f.w - 1, x + rng.choice((-1, 0, 1))))
                y = max(0, min(f.h - 1, y + rng.choice((0, 1))))
    return fn


def _add_swim_and_walk(m, length, channels):
    m.anim('walk', length, channels)
    m.anim('swim', length, channels)


# ==============================================================================
# 1. CALAMAR ABISAL
# ==============================================================================
def calamar_abisal():
    m = PixelModel('astral_calamar_abisal', hitbox=((-11, 2, -16), (11, 22, 18)))
    body_p = p_biolum('#3b1f63', '#5f3596', '#220f3d', '#3ef6ff')
    tent_p = p_noise('#4c267a', '#6d3ba8', '#2a1348', seed='ca')
    cyan = p_glow('#38f4ff', '#d8ffff', '#0e9ab8')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 13, 0), 'death_root')
    # Manto abisal alargado inclinado hacia atras + aletas laterales
    cbox(m, 'body', (-7, 9, -6), (7, 21, 14), body_p)
    cbox(m, 'body', (-5.5, 11, 13), (5.5, 19.5, 20), body_p)
    cmirror(m, 'body', (6.5, 13, 9), (12.5, 16, 18), tent_p, rotation=(0, -18, 0), origin=(7, 14.5, 13))
    # Ojos luminosos cian
    cmirror(m, 'body', (6.2, 12.5, -5.0), (7.6, 16.0, -1.5), cyan)
    cbox(m, 'body', (-3.5, 11.5, -7.0), (3.5, 14.5, -5.5), cyan)  # farol frontal

    # 8 tentaculos arqueados con puntas luminosas cian
    swim_ch = {'body': {'position': (0, wave(1.6, 0.8), 0), 'rotation': (wave(5, 0.8), 0, 0)}}
    idle_ch = {'body': {'position': (0, wave(1.1, 0.45), 0)}}
    atk_ch = {'body': {'position': kf((0, 0, 0, 0), (0.3, 0, 1, 3), (0.5, 0, 0, -5), (0.85, 0, 0, 0))}}
    for i in range(8):
        ang = (i - 3.5) * 18
        rx = math.sin(math.radians(ang)) * 5.2
        ry = 11.5 + math.cos(math.radians(ang * 2)) * 2.4
        bn = f'tent_{i}'
        m.bone(bn, (rx, ry, -6), 'body', rotation=(0, -ang * 0.7, 0))
        cbox(m, bn, (rx - 1.5, ry - 1.5, -16), (rx + 1.5, ry + 1.5, -5.5), tent_p)
        cbox(m, bn, (rx - 1.3, ry - 3.0, -23), (rx + 1.3, ry - 0.3, -15), tent_p, rotation=(14, 0, 0), origin=(rx, ry - 1, -15))
        cbox(m, bn, (rx - 1.4, ry - 4.2, -26.5), (rx + 1.4, ry - 1.6, -22.5), cyan)
        ph = i * 45
        idle_ch[bn] = {'rotation': (wave(10, 0.5, ph), -ang * 0.7, 0)}
        swim_ch[bn] = {'rotation': (wave(24, 1.0, ph), -ang * 0.7, 0)}
        atk_ch[bn] = {'rotation': kf((0, 0, -ang * 0.7, 0), (0.3, -24, -ang * 0.4, 0), (0.5, 28, -ang * 0.2, 0), (0.85, 0, -ang * 0.7, 0))}

    m.anim('idle', 2.2, idle_ch)
    _add_swim_and_walk(m, 1.25, swim_ch)
    m.anim('attack', 0.85, atk_ch, loop='once')
    m.anim('death', 0.9, {'death_root': {'rotation': kf((0, 0, 0, 0), (0.9, 0, 0, 170)), 'position': kf((0, 0, 0, 0), (0.9, 0, 14, 0))}}, loop='once')
    return m


# ==============================================================================
# 2. ANGUILA ELECTRICA
# ==============================================================================
def anguila_electrica():
    m = PixelModel('astral_anguila_electrica', hitbox=((-7, 2, -20), (7, 13, 24)))
    skin = p_noise('#1f2c3f', '#344966', '#111926', seed='ae', blobs=10)
    belly = p_noise('#32445e', '#4c6588', '#1d2838', seed='aeb', blobs=12)
    volt = p_glow('#ffd426', '#fff9b0', '#c47b00')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 8, -10), 'death_root')
    # Cabeza con mandibula dentada y brillo electrico
    m.bone('head', (0, 8, -12), 'body')
    cbox(m, 'head', (-4.2, 5.2, -22), (4.2, 11.2, -11), skin)
    cbox(m, 'head', (-3.6, 4.0, -21), (3.6, 5.6, -12), belly)
    cmirror(m, 'head', (3.5, 8.2, -20.5), (4.7, 10.2, -18.0), volt)
    cbox(m, 'head', (-3.2, 5.2, -22.5), (3.2, 6.2, -21.5), p_glow('#fff4c8', '#ffffff'))  # dientes

    # 5 segmentos sinuosos con cresta dorsal electrica amarilla (pose natural en S)
    segs = [('seg1', -11, -1, 4.0, 6.0, 8), ('seg2', -1, 9, 3.6, 5.6, -16), ('seg3', 9, 19, 3.0, 4.8, 18),
            ('seg4', 19, 28, 2.3, 4.0, -14), ('seg5', 28, 36, 1.5, 3.0, 10)]
    parent = 'body'
    idle_ch = {'body': {'position': (0, wave(0.8, 0.5), 0)}}
    swim_ch = {'body': {'position': (0, wave(1.0, 1.2), 0), 'rotation': (0, wave(10, 1.2), 0)}}
    atk_ch = {'body': {'position': kf((0, 0, 0, 0), (0.25, 0, 0, 3), (0.45, 0, 0, -6), (0.8, 0, 0, 0))},
              'head': {'rotation': kf((0, 0, 0, 0), (0.25, -16, 0, 0), (0.45, 14, 0, 0), (0.8, 0, 0, 0))}}
    for idx, (bn, z0, z1, hw, hh, yrest) in enumerate(segs):
        m.bone(bn, (0, 8, z0), parent, rotation=(0, yrest, 0))
        cbox(m, bn, (-hw, 8 - hh / 2, z0), (hw, 8 + hh / 2, z1), skin)
        # Franja amarilla lateral + aleta dorsal electrica
        cbox(m, bn, (-hw - 0.4, 7.2, z0 + 1), (hw + 0.4, 8.6, z1 - 1), volt)
        cbox(m, bn, (-0.8, 8 + hh / 2, z0 + 1), (0.8, 8 + hh / 2 + (3.6 if idx < 4 else 2.4), z1 - 1), volt)
        idle_ch[bn] = {'rotation': (0, f"{yrest}+" + wave(10 + idx * 3, 0.6, idx * 55), 0)}
        swim_ch[bn] = {'rotation': (0, f"{yrest * 0.4:.1f}+" + wave(22 + idx * 4, 1.4, idx * 60), 0)}
        parent = bn

    m.anim('idle', 2.0, idle_ch)
    _add_swim_and_walk(m, 0.8, swim_ch)
    m.anim('attack', 0.8, atk_ch, loop='once')
    m.anim('death', 0.9, {'death_root': {'rotation': kf((0, 0, 0, 0), (0.9, 0, 0, 165)), 'position': kf((0, 0, 0, 0), (0.9, 0, 8, 0))}}, loop='once')
    return m


# ==============================================================================
# 3. CANGREJO ACORAZADO
# ==============================================================================
def cangrejo_acorazado():
    m = PixelModel('astral_cangrejo_acorazado', hitbox=((-16, 0, -14), (16, 18, 14)))
    shell = p_armor_blue('#2d548c', '#4a7ec7', '#1a345c', '#d0e0f5')
    shell_d = p_armor_blue('#1e3a63', '#335d99', '#11223d', '#9fb6d4')
    silver = p_noise('#b8c8dc', '#e6f0ff', '#7d8fa8', seed='cas')
    cyan = p_glow('#48f4ff', '#e0ffff', '#1298b8')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 7, 0), 'death_root')
    # Caparazon hexagonal acorazado azul y plata
    cbox(m, 'body', (-11, 5, -8), (11, 14, 9), shell)
    cbox(m, 'body', (-9, 13.5, -6), (9, 17, 7), shell_d)
    cbox(m, 'body', (-12.5, 9, -5), (12.5, 13, 6), silver)  # placas laterales
    # Frente blindada + ojos cian luminosos
    cbox(m, 'body', (-7, 6, -10.5), (7, 12.5, -7.5), shell_d)
    cmirror(m, 'body', (2.0, 8.2, -11.2), (5.2, 10.6, -10.2), cyan)

    # 2 pinzas gigantes blindadas articuladas
    for bn, sx in (('claw_l', 1), ('claw_r', -1)):
        m.bone(bn, (9 * sx, 7, -7), 'body', rotation=(0, -24 * sx, 0))
        cbox(m, bn, (min(8 * sx, 13 * sx), 5, -13), (max(8 * sx, 13 * sx), 10, -6.5), shell_d)
        cbox(m, bn, (min(7 * sx, 15 * sx), 3.5, -21), (max(7 * sx, 15 * sx), 12.0, -12), shell)
        # Dedos de la pinza con filo plateado
        cbox(m, bn, (min(6.5 * sx, 11.5 * sx), 4.0, -26), (max(6.5 * sx, 11.5 * sx), 7.2, -20.5), silver)
        cbox(m, bn, (min(10.5 * sx, 15.0 * sx), 7.8, -26), (max(10.5 * sx, 15.0 * sx), 11.5, -20.5), silver)

    # 6 patas articuladas blindadas
    walk_ch = {'body': {'position': (0, bob(1.0, 1.2), 0)},
               'claw_l': {'rotation': (wave(10, 1.2), -24, 0)},
               'claw_r': {'rotation': (wave(-10, 1.2), 24, 0)}}
    for i, z in enumerate((-4, 1, 6)):
        for side, sx in (('l', 1), ('r', -1)):
            bn = f'leg_{side}{i}'
            m.bone(bn, (10.5 * sx, 6, z), 'body')
            cbox(m, bn, (min(10 * sx, 16.5 * sx), 5.5, z - 1.4), (max(10 * sx, 16.5 * sx), 8.2, z + 1.4), shell,
                 rotation=(0, 0, 18 * sx), origin=(10.5 * sx, 6.8, z))
            cbox(m, bn, (min(15.5 * sx, 19.0 * sx), 0, z - 1.3), (max(15.5 * sx, 19.0 * sx), 8.0, z + 1.3), shell_d)
            ph = 0 if (i + (sx > 0)) % 2 == 0 else 180
            walk_ch[bn] = {'rotation': (0, 0, wave(16 * sx, 1.6, ph))}

    m.anim('idle', 2.4, {'body': {'position': (0, wave(0.5, 0.42), 0)},
                         'claw_l': {'rotation': (wave(7, 0.42), -24, 0)},
                         'claw_r': {'rotation': (wave(-7, 0.42), 24, 0)}})
    _add_swim_and_walk(m, 0.85, walk_ch)
    m.anim('attack', 0.75, {
        'claw_l': {'rotation': kf((0, 0, -24, 0), (0.28, 48, -10, 0), (0.48, -18, -32, 0), (0.75, 0, -24, 0))},
        'claw_r': {'rotation': kf((0, 0, 24, 0), (0.28, 48, 10, 0), (0.48, -18, 32, 0), (0.75, 0, 24, 0))},
        'body': {'position': kf((0, 0, 0, 0), (0.28, 0, 1.2, 1), (0.48, 0, -0.5, -3), (0.75, 0, 0, 0))},
    }, loop='once')
    m.anim('death', 0.9, {'death_root': {'rotation': kf((0, 0, 0, 0), (0.9, 0, 0, 175)), 'position': kf((0, 0, 0, 0), (0.9, 0, 15, 0))}}, loop='once')
    return m


# ==============================================================================
# 4. SERPIENTE MARINA
# ==============================================================================
def serpiente_marina():
    m = PixelModel('astral_serpiente_marina', hitbox=((-11, 0, -20), (11, 30, 24)))
    teal = p_scales('#148596', '#33d2db', '#0b4e5c')
    fin = p_glow('#2ad8e0', '#a8ffff', '#0e7885')
    belly = p_noise('#d8cca2', '#f2e8c4', '#a89c74', seed='smb')
    eye_c = p_glow('#60ffff', '#ffffff', '#0b8ba0')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 14, 0), 'death_root')
    # Cuello alzado + cabeza draconica de serpiente marina
    m.bone('neck', (0, 15, -6), 'body', rotation=(-28, 0, 0))
    cbox(m, 'neck', (-4.2, 14, -10), (4.2, 27, -2), teal)
    cbox(m, 'neck', (-3.0, 15, -10.6), (3.0, 26, -9.2), belly)
    cbox(m, 'neck', (-0.9, 16, -2.5), (0.9, 27, 2.2), fin)  # cresta dorsal
    m.bone('head', (0, 27, -7), 'neck', rotation=(28, 0, 0))
    cbox(m, 'head', (-5.0, 24, -18), (5.0, 31.5, -6), teal)
    cbox(m, 'head', (-4.0, 25.5, -24), (4.0, 30.0, -17), teal)
    cbox(m, 'head', (-3.4, 22.8, -22.5), (3.4, 25.2, -11), belly)
    cmirror(m, 'head', (4.4, 27.6, -16.5), (5.5, 29.8, -13.5), eye_c)
    cmirror(m, 'head', (2.0, 23.6, -23.6), (3.1, 25.8, -22.4), p_glow('#ffffff', '#ffffff'))  # colmillos
    cmirror(m, 'head', (3.5, 29.5, -10), (5.5, 34.5, -3), fin, rotation=(-25, 0, 16), origin=(4.5, 30, -8))

    # 4 segmentos en curva S elegante
    idle_ch = {'neck': {'rotation': ('-28+' + wave(5, 0.45), wave(6, 0.35), 0)}}
    swim_ch = {'body': {'position': (0, wave(1.4, 1.0), 0)},
               'neck': {'rotation': ('-28+' + wave(8, 1.0), wave(14, 1.0), 0)}}
    parent = 'body'
    cbox(m, 'body', (-4.8, 10, -7), (4.8, 18.5, 5), teal)
    cbox(m, 'body', (-3.4, 9.2, -6), (3.4, 11.2, 4), belly)
    cbox(m, 'body', (-0.9, 18, -5), (0.9, 22, 4), fin)
    for idx, (z0, z1, y0, hw, hh) in enumerate(((5, 16, 8, 4.4, 7.6), (16, 26, 6, 3.6, 6.4), (26, 35, 7, 2.6, 5.0), (35, 44, 8, 1.5, 3.6))):
        bn = f'seg_{idx}'
        m.bone(bn, (0, y0 + hh / 2, z0), parent)
        cbox(m, bn, (-hw, y0, z0), (hw, y0 + hh, z1), teal)
        cbox(m, bn, (-hw * 0.72, y0 - 0.6, z0 + 0.5), (hw * 0.72, y0 + 1.4, z1 - 0.5), belly)
        cbox(m, bn, (-0.8, y0 + hh, z0 + 1), (0.8, y0 + hh + 3.2, z1 - 1), fin)
        idle_ch[bn] = {'rotation': (0, wave(10 + idx * 3, 0.5, idx * 60), 0)}
        swim_ch[bn] = {'rotation': (0, wave(22 + idx * 4, 1.1, idx * 65), 0)}
        parent = bn

    m.anim('idle', 2.4, idle_ch)
    _add_swim_and_walk(m, 1.0, swim_ch)
    m.anim('attack', 0.8, {
        'neck': {'rotation': kf((0, -28, 0, 0), (0.28, -48, 0, 0), (0.48, 10, 0, 0), (0.8, -28, 0, 0))},
        'head': {'rotation': kf((0, 28, 0, 0), (0.28, 18, 0, 0), (0.48, -6, 0, 0), (0.8, 28, 0, 0))},
    }, loop='once')
    m.anim('death', 0.9, {'death_root': {'rotation': kf((0, 0, 0, 0), (0.9, 0, 0, 90)), 'position': kf((0, 0, 0, 0), (0.9, 0, 8, 0))}}, loop='once')
    return m


# ==============================================================================
# 5. MEDUSA TORMENTA
# ==============================================================================
def medusa_tormenta():
    m = PixelModel('astral_medusa_tormenta', hitbox=((-12, 4, -12), (12, 38, 12)))
    bell = p_glow('#8e36e8', '#c87cff', '#55179e')
    bell_top = p_constellation('#6d24c4', '#a85cff', '#421082', '#ffe0ff', '#d682ff')
    bolt = p_glow('#d46bff', '#ffffff', '#7a1fe0')
    rim = p_glow('#c85aff', '#ffd6ff', '#6a18b8')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 26, 0), 'death_root')
    # Campana abovedada brillante con estrella cosmica arriba
    cbox(m, 'body', (-11, 24, -11), (11, 31, 11), bell)
    cbox(m, 'body', (-9.5, 30, -9.5), (9.5, 35.5, 9.5), bell_top)
    cbox(m, 'body', (-6.5, 35, -6.5), (6.5, 38.5, 6.5), rim)
    cbox(m, 'body', (-12.0, 22.5, -12.0), (12.0, 25.0, 12.0), rim)  # borde ondulado

    # 8 tentaculos de rayo en zigzag colgando
    idle_ch = {'body': {'position': (0, wave(2.5, 0.5), 0), 'scale': ('1+math.sin(q.anim_time*180)*0.06', '1-math.sin(q.anim_time*180)*0.06', '1+math.sin(q.anim_time*180)*0.06')}}
    swim_ch = {'body': {'position': (0, wave(3.5, 0.9), 0), 'scale': ('1+math.sin(q.anim_time*320)*0.1', '1-math.sin(q.anim_time*320)*0.1', '1+math.sin(q.anim_time*320)*0.1')}}
    atk_ch = {'body': {'scale': kf((0, 1, 1, 1), (0.3, 1.2, 0.85, 1.2), (0.5, 0.9, 1.15, 0.9), (0.85, 1, 1, 1))}}
    for i in range(8):
        ang = i * 45
        tx = math.cos(math.radians(ang)) * (6.5 if i % 2 == 0 else 4.2)
        tz = math.sin(math.radians(ang)) * (6.5 if i % 2 == 0 else 4.2)
        bn = f'rayo_{i}'
        m.bone(bn, (tx, 23, tz), 'body')
        cbox(m, bn, (tx - 1.0, 15, tz - 1.0), (tx + 1.0, 23.5, tz + 1.0), bolt, rotation=(8, 0, 10), origin=(tx, 23, tz))
        cbox(m, bn, (tx - 0.9, 8, tz - 0.9), (tx + 0.9, 16, tz + 0.9), bolt, rotation=(-12, 0, -12), origin=(tx, 15, tz))
        cbox(m, bn, (tx - 0.8, 2, tz - 0.8), (tx + 0.8, 9, tz + 0.8), bolt, rotation=(10, 0, 8), origin=(tx, 8, tz))
        ph = i * 45
        idle_ch[bn] = {'rotation': (wave(12, 0.6, ph), 0, wave(10, 0.6, ph + 90))}
        swim_ch[bn] = {'rotation': (wave(24, 1.1, ph), 0, wave(18, 1.1, ph + 90))}
        atk_ch[bn] = {'rotation': kf((0, 0, 0, 0), (0.3, 35, 0, 25), (0.5, -25, 0, -18), (0.85, 0, 0, 0))}

    m.anim('idle', 2.0, idle_ch)
    _add_swim_and_walk(m, 1.1, swim_ch)
    m.anim('attack', 0.85, atk_ch, loop='once')
    m.anim('death', 0.9, {'death_root': {'scale': kf((0, 1, 1, 1), (0.9, 1.2, 0.2, 1.2)), 'position': kf((0, 0, 0, 0), (0.9, 0, -12, 0))}}, loop='once')
    return m


# ==============================================================================
# 6. AHOGADO ANCESTRAL (Guerrero marino con corona de coral y tridente cian)
# ==============================================================================
def ahogado_ancestral():
    m = PixelModel('astral_ahogado_ancestral', hitbox=((-9, 0, -7), (9, 36, 7)))
    skin = p_prismarine_moss('#2e8c84', '#4ec2b6', '#1a5754', moss='#478c34', coral='#e85c84')
    armor = p_noise('#3d5a60', '#5c828a', '#24363a', seed='aa_ar')
    coral_p = p_noise('#e85c84', '#ff94b2', '#9e2e52', seed='aa_cr')
    crown = p_noise('#c8c4a6', '#ebe6cc', '#8f8a6e', seed='aa_cw')
    cyan = p_glow('#42f6ff', '#e4ffff', '#0e9ab8')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 13, 0), 'death_root')
    cbox(m, 'body', (-5.5, 13, -3.2), (5.5, 27, 3.2), skin)
    cbox(m, 'body', (-5.8, 12.5, -3.6), (5.8, 16.5, 3.6), armor)  # cinturon antiguo
    cbox(m, 'body', (-4.2, 7.5, -3.7), (4.2, 13.0, -2.9), armor)  # faldilla desgarrada
    cmirror(m, 'body', (5.0, 23, -3.8), (9.0, 28, 3.8), armor)    # hombreras con coral
    cmirror(m, 'body', (6.5, 27.5, -1.5), (9.5, 31.5, 1.5), coral_p)

    # Cabeza con corona de coral antiguo y ojos cian
    m.bone('head', (0, 27, 0), 'body')
    cbox(m, 'head', (-4.6, 27, -4.6), (4.6, 36, 4.6), skin)
    cmirror(m, 'head', (1.2, 30.8, -5.0), (3.6, 32.6, -4.4), cyan)
    cbox(m, 'head', (-2.4, 28.4, -4.9), (2.4, 29.6, -4.4), p_noise('#153636', '#214d4d', '#0b1e1e'))
    # Corona de coral
    cbox(m, 'head', (-5.2, 35.0, -5.2), (5.2, 37.5, 5.2), crown)
    for x in (-4.2, -1.5, 1.2, 3.5):
        cbox(m, 'head', (x, 37.0, -5.0), (x + 1.4, 40.2, -3.6), crown)

    # Brazos + Tridente ancestral brillante destacado en mano derecha (+X)
    m.bone('arm_r', (7.5, 25, 0), 'body', rotation=(22, 0, 14))
    cbox(m, 'arm_r', (5.5, 13, -2.2), (9.5, 26, 2.2), skin)
    # Tridente de prismarina y puntas cian brillantes claramente visibles
    cbox(m, 'arm_r', (9.2, 2, -6.5), (10.8, 37, -4.9), armor)
    cbox(m, 'arm_r', (5.6, 35, -6.9), (14.4, 37.6, -4.5), cyan)
    for dx, top_y in ((5.6, 43.0), (9.3, 45.5), (13.0, 43.0)):
        cbox(m, 'arm_r', (dx, 37, -6.7), (dx + 1.5, top_y, -4.7), cyan)

    m.bone('arm_l', (-7.5, 25, 0), 'body', rotation=(0, 0, -10))
    cbox(m, 'arm_l', (-9.5, 13, -2.2), (-5.5, 26, 2.2), skin)

    for bn, lx in (('leg_r', 2.8), ('leg_l', -2.8)):
        m.bone(bn, (lx, 13, 0), 'body')
        cbox(m, bn, (lx - 2.2, 0, -2.3), (lx + 2.2, 13.5, 2.3), skin)

    m.anim('idle', 2.8, {
        'body': {'position': (0, wave(0.6, 0.36), 0)},
        'head': {'rotation': (wave(3, 0.36), wave(6, 0.25), 0)},
        'arm_r': {'rotation': ('25+' + wave(4, 0.36), 0, 8)},
        'arm_l': {'rotation': (wave(-4, 0.36), 0, -10)},
    })
    _add_swim_and_walk(m, 1.0, {
        'leg_l': {'rotation': (wave(28, 1.0), 0, 0)},
        'leg_r': {'rotation': (wave(-28, 1.0), 0, 0)},
        'arm_l': {'rotation': (wave(22, 1.0), 0, -10)},
        'arm_r': {'rotation': ('25+' + wave(-14, 1.0), 0, 8)},
        'body': {'position': (0, bob(1.0, 1.0), 0)},
    })
    m.anim('attack', 0.85, {
        'arm_r': {'rotation': kf((0, 25, 0, 8), (0.3, 135, 0, 4), (0.5, 40, 0, 12), (0.85, 25, 0, 8))},
        'body': {'rotation': kf((0, 0, 0, 0), (0.3, 10, 14, 0), (0.5, -14, -14, 0), (0.85, 0, 0, 0))},
    }, loop='once')
    m.anim('death', 0.9, {'death_root': {'rotation': kf((0, 0, 0, 0), (0.9, 0, 0, 90)), 'position': kf((0, 0, 0, 0), (0.9, 0, 4, 0))}}, loop='once')
    return m


# ==============================================================================
# 7. TIBURON ASTRAL (Tiburon azul noche con constelaciones brillantes)
# ==============================================================================
def tiburon_astral():
    m = PixelModel('astral_tiburon_astral', hitbox=((-12, 2, -24), (12, 20, 28)))
    body_c = p_constellation('#14204c', '#253c82', '#0a112b', '#8cf0ff', '#3a9eff')
    belly = p_noise('#d8e4f5', '#ffffff', '#9eb2cc', seed='ta_b')
    fin_c = p_constellation('#1d306e', '#385eb8', '#101b42', '#a8f8ff', '#52b4ff')
    eye_c = p_glow('#5cf4ff', '#ffffff', '#1088b8')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 11, 0), 'death_root')
    # Cuerpo hidrodinamico de tiburon con vientre blanco y constelaciones en flancos
    cbox(m, 'body', (-7.5, 6.5, -14), (7.5, 17.5, 10), body_c)
    cbox(m, 'body', (-6.0, 5.0, -12), (6.0, 8.2, 8), belly)
    # Hocico afilado + mandibula con dientes
    cbox(m, 'body', (-6.0, 9.2, -25), (6.0, 16.0, -13), body_c)
    cbox(m, 'body', (-4.6, 10.2, -29), (4.6, 14.5, -24), body_c)
    cmirror(m, 'body', (5.4, 12.2, -21.5), (6.6, 14.2, -18.5), eye_c)
    m.bone('jaw', (0, 8.5, -14), 'body', rotation=(10, 0, 0))
    cbox(m, 'jaw', (-4.8, 6.2, -24), (4.8, 9.0, -13), belly)
    cbox(m, 'jaw', (-4.2, 8.5, -23.5), (4.2, 9.6, -22.2), p_glow('#ffffff', '#ffffff'))  # hilera dientes
    # Aleta dorsal alta + aletas pectorales amplias
    cbox(m, 'body', (-1.0, 17.0, -4), (1.0, 26.5, 7), fin_c, rotation=(-20, 0, 0), origin=(0, 17, 0))
    cmirror(m, 'body', (7.0, 7.0, -9), (19.5, 9.5, 2), fin_c, rotation=(0, -24, 14), origin=(7.5, 8.5, -5))

    # Cola en 2 segmentos con aleta caudal semilunar
    m.bone('tail1', (0, 11, 10), 'body')
    cbox(m, 'tail1', (-5.5, 7.5, 9.5), (5.5, 16.0, 22), body_c)
    cbox(m, 'tail1', (-4.2, 6.2, 10), (4.2, 8.2, 20), belly)
    m.bone('tail2', (0, 11.5, 22), 'tail1')
    cbox(m, 'tail2', (-3.2, 8.5, 21.5), (3.2, 14.5, 32), body_c)
    cbox(m, 'tail2', (-1.0, 11.5, 30), (1.0, 23.0, 38), fin_c, rotation=(-28, 0, 0), origin=(0, 12, 31))
    cbox(m, 'tail2', (-1.0, 3.5, 30), (1.0, 12.0, 36.5), fin_c, rotation=(24, 0, 0), origin=(0, 11, 31))

    m.anim('idle', 2.2, {
        'body': {'position': (0, wave(1.0, 0.45), 0)},
        'tail1': {'rotation': (0, wave(10, 0.65), 0)},
        'tail2': {'rotation': (0, wave(16, 0.65, 50), 0)},
    })
    _add_swim_and_walk(m, 0.9, {
        'body': {'position': (0, wave(1.2, 1.1), 0), 'rotation': (0, wave(6, 1.1), 0)},
        'tail1': {'rotation': (0, wave(20, 1.1, 40), 0)},
        'tail2': {'rotation': (0, wave(28, 1.1, 90), 0)},
    })
    m.anim('attack', 0.75, {
        'body': {'position': kf((0, 0, 0, 0), (0.25, 0, 0, 3), (0.45, 0, 0, -6), (0.75, 0, 0, 0))},
        'jaw': {'rotation': kf((0, 10, 0, 0), (0.25, 42, 0, 0), (0.45, 2, 0, 0), (0.75, 10, 0, 0))},
    }, loop='once')
    m.anim('death', 0.9, {'death_root': {'rotation': kf((0, 0, 0, 0), (0.9, 0, 0, 175)), 'position': kf((0, 0, 0, 0), (0.9, 0, 14, 0))}}, loop='once')
    return m


# ==============================================================================
# 8. SALAMANDRA DE MAGMA (Nether lava fishing creature)
# ==============================================================================
def salamandra_magma():
    m = PixelModel('astral_salamandra_magma', hitbox=((-11, 0, -18), (11, 15, 24)))
    rock = p_magma_rock('#241c1f', '#3b2e33', '#130e10', veins=0.25)
    fin = p_glow('#ff6a00', '#ffe458', '#b02800')
    eye = p_glow('#ff9a00', '#fff7a8', '#b83200')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 6.5, 0), 'death_root')
    cbox(m, 'body', (-5.8, 3.5, -11), (5.8, 10.5, 11), rock)
    # Cresta dorsal flameante
    for z, h in ((-7, 4.5), (-2, 5.8), (3, 5.2), (8, 4.0)):
        cbox(m, 'body', (-1.0, 10.2, z - 2.0), (1.0, 10.2 + h, z + 2.0), fin)

    m.bone('head', (0, 7, -11), 'body')
    cbox(m, 'head', (-6.0, 4.0, -21), (6.0, 10.2, -10.5), rock)
    cbox(m, 'head', (-5.0, 4.2, -25), (5.0, 8.6, -20), rock)
    cmirror(m, 'head', (4.8, 6.8, -22.5), (6.2, 9.2, -19.5), eye)
    cmirror(m, 'head', (5.5, 6.5, -15), (9.0, 10.5, -11.5), fin, rotation=(0, -22, 15), origin=(6, 8, -13))  # branquias de fuego

    for bn, lx, lz in (('leg_fl', 7.2, -7), ('leg_fr', -7.2, -7), ('leg_bl', 7.2, 7), ('leg_br', -7.2, 7)):
        sx = 1 if lx > 0 else -1
        m.bone(bn, (5.5 * sx, 5.5, lz), 'body')
        cbox(m, bn, (min(5 * sx, 10.5 * sx), 3.0, lz - 2.0), (max(5 * sx, 10.5 * sx), 6.8, lz + 2.0), rock)
        cbox(m, bn, (min(8.5 * sx, 12.2 * sx), 0, lz - 2.4), (max(8.5 * sx, 12.2 * sx), 4.0, lz + 2.4), rock)
        cbox(m, bn, (min(9.5 * sx, 12.6 * sx), 0.3, lz - 2.8), (max(9.5 * sx, 12.6 * sx), 1.6, lz - 2.0), fin)

    m.bone('tail1', (0, 6.5, 11), 'body')
    cbox(m, 'tail1', (-4.2, 4.0, 10.5), (4.2, 9.2, 21), rock)
    cbox(m, 'tail1', (-0.9, 9.0, 12), (0.9, 13.0, 20), fin)
    m.bone('tail2', (0, 6.5, 21), 'tail1', rotation=(10, 0, 0))
    cbox(m, 'tail2', (-2.5, 4.8, 20.5), (2.5, 8.6, 30), rock)
    cbox(m, 'tail2', (-0.8, 8.4, 22), (0.8, 12.2, 31), fin)

    m.anim('idle', 2.2, {
        'body': {'scale': (1, '1+math.sin(q.anim_time*160)*0.03', 1)},
        'tail1': {'rotation': (0, wave(12, 0.5), 0)},
        'tail2': {'rotation': (10, wave(18, 0.5, 50), 0)},
    })
    _add_swim_and_walk(m, 0.85, {
        'leg_fl': {'rotation': (wave(28, 1.2), 0, 0)},
        'leg_br': {'rotation': (wave(28, 1.2), 0, 0)},
        'leg_fr': {'rotation': (wave(-28, 1.2), 0, 0)},
        'leg_bl': {'rotation': (wave(-28, 1.2), 0, 0)},
        'body': {'rotation': (0, wave(7, 1.2), 0)},
        'tail1': {'rotation': (0, wave(22, 1.2, 40), 0)},
        'tail2': {'rotation': (10, wave(30, 1.2, 90), 0)},
    })
    m.anim('attack', 0.75, {
        'head': {'rotation': kf((0, 0, 0, 0), (0.25, -18, 0, 0), (0.45, 14, 0, 0), (0.75, 0, 0, 0))},
        'body': {'position': kf((0, 0, 0, 0), (0.25, 0, 1, 2), (0.45, 0, 0, -4), (0.75, 0, 0, 0))},
    }, loop='once')
    m.anim('death', 0.9, {'death_root': {'rotation': kf((0, 0, 0, 0), (0.9, 0, 0, 175)), 'position': kf((0, 0, 0, 0), (0.9, 0, 8, 0))}}, loop='once')
    return m


# ==============================================================================
# 9. GOLEM DE MAGMA MARINO
# ==============================================================================
def golem_magma_marino():
    m = PixelModel('astral_golem_magma_marino', hitbox=((-18, 0, -12), (18, 44, 12)))
    stone = p_prismarine_moss('#2a8580', '#48bab0', '#164f4e', moss='#55a336', coral='#ec5c84')
    obs = p_magma_rock('#1d1b24', '#302c3b', '#100e14', veins=0.22)
    lava = p_glow('#ff6400', '#ffe45e', '#b52a00')
    coral_p = p_noise('#ec5c84', '#ff9ab6', '#9e2c4e', seed='gmm_c')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 18, 0), 'death_root')
    cbox(m, 'body', (-11, 20, -7.5), (11, 37, 7.5), stone)
    cbox(m, 'body', (-7.5, 14, -5.5), (7.5, 21, 5.5), obs)
    # Nucleo runico de magma en el pecho
    cbox(m, 'body', (-4.2, 24.5, -8.3), (4.2, 33.0, -7.0), obs)
    cbox(m, 'body', (-2.6, 26.0, -8.7), (2.6, 31.5, -7.6), lava)
    # Hombreras de prismarina con coral
    cmirror(m, 'body', (10, 31, -8.5), (17.5, 40, 8.5), stone)
    cmirror(m, 'body', (12, 39.5, -3.5), (16.5, 43.5, 2.5), coral_p)

    m.bone('head', (0, 36, -2), 'body')
    cbox(m, 'head', (-5.8, 35, -7.2), (5.8, 43.5, 4.5), obs)
    cbox(m, 'head', (-5.5, 42.5, -6.8), (5.5, 44.8, 4.2), stone)
    cmirror(m, 'head', (1.5, 38.2, -7.8), (4.5, 40.4, -7.0), lava)

    for bn, sx in (('arm_l', 1), ('arm_r', -1)):
        m.bone(bn, (17 * sx, 34, 0), 'body', rotation=(0, 0, 14 * sx))
        cbox(m, bn, (min(13.5 * sx, 20.5 * sx), 21, -4.5), (max(13.5 * sx, 20.5 * sx), 34, 4.5), obs)
        cbox(m, bn, (min(13.0 * sx, 23.0 * sx), 8, -5.8), (max(13.0 * sx, 23.0 * sx), 22, 5.8), stone)
        cbox(m, bn, (min(14.5 * sx, 21.5 * sx), 9.5, -6.3), (max(14.5 * sx, 21.5 * sx), 14.5, -5.3), lava)

    for bn, lx, ang in (('leg_l', 6.8, 5), ('leg_r', -6.8, -5)):
        m.bone(bn, (lx, 15, 0), 'body', rotation=(0, 0, ang))
        cbox(m, bn, (lx - 4.0, 0, -4.8), (lx + 4.0, 16, 4.8), stone)
        cbox(m, bn, (lx - 3.6, 5.5, -5.2), (lx + 3.6, 8.5, 5.2), obs)

    m.anim('idle', 2.8, {
        'body': {'scale': (1, '1+math.sin(q.anim_time*128)*0.02', 1)},
        'head': {'rotation': (wave(3, 0.35), wave(5, 0.25), 0)},
        'arm_l': {'rotation': (wave(4, 0.35), 0, 14)},
        'arm_r': {'rotation': (wave(-4, 0.35), 0, -14)},
    })
    _add_swim_and_walk(m, 1.2, {
        'leg_l': {'rotation': (wave(22, 0.83), 0, 5)},
        'leg_r': {'rotation': (wave(-22, 0.83), 0, -5)},
        'arm_l': {'rotation': (wave(-20, 0.83), 0, 14)},
        'arm_r': {'rotation': (wave(20, 0.83), 0, -14)},
        'body': {'position': (0, bob(1.2, 0.83), 0)},
    })
    m.anim('attack', 0.9, {
        'arm_r': {'rotation': kf((0, 0, 0, -14), (0.32, 145, 0, 6), (0.52, 30, 0, -16), (0.9, 0, 0, -14))},
        'body': {'rotation': kf((0, 0, 0, 0), (0.32, 10, 16, 0), (0.52, -16, -18, 0), (0.9, 0, 0, 0))},
    }, loop='once')
    m.anim('death', 1.0, {'death_root': {'rotation': kf((0, 0, 0, 0), (1.0, -88, 0, 0)), 'position': kf((0, 0, 0, 0), (1.0, 0, 4, -10))}}, loop='once')
    return m


# ==============================================================================
# 10. LEVIATAN ASTRAL (LEGENDARIO! Dragon marino cosmico en S, jugable en Oceano Astral)
# ==============================================================================
def leviatan_astral():
    """Leviatan Astral legendario: ~6.5b de largo ondulado con hitbox compacta (2.4x2.6x4.5b) para no trabarse."""
    m = PixelModel('astral_leviatan_astral', hitbox=((-19, 4, -34), (19, 46, 38)))
    cosmic = p_constellation('#2a1d68', '#5034b8', '#170f42', '#d2a8ff', '#7462ff')
    belly = p_noise('#8f9be8', '#c6d0ff', '#5864ad', seed='lv_b')
    fin_c = p_glow('#48d2ff', '#d6faff', '#5226c4')
    gold = p_noise('#e8bc58', '#fff0a6', '#a87824', seed='lv_g')
    star_v = p_glow('#d866ff', '#ffffff', '#7218c4')
    maw_c = p_glow('#38f4ff', '#e4ffff', '#0e9ab8')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 26, -8), 'death_root')

    # Cabeza majestuosa de dragon oriental astral con cuernos dorados y estrella frontal
    m.bone('head', (0, 30, -16), 'body')
    cbox(m, 'head', (-7.2, 24, -30), (7.2, 36.5, -14), cosmic)
    cbox(m, 'head', (-5.5, 27, -42), (5.5, 34.5, -29), cosmic)  # hocico largo
    cbox(m, 'head', (-5.2, 34.0, -34), (5.2, 36.8, -16), gold)   # cresta/placa dorada
    # Estrella cosmica en la frente
    cbox(m, 'head', (-2.4, 34.8, -32.0), (2.4, 39.6, -28.0), star_v, rotation=(0, 0, 45), origin=(0, 37.2, -30))
    # Ojos luminosos violeta-blanco
    cmirror(m, 'head', (5.4, 30.8, -31.5), (7.6, 33.4, -27.5), star_v)
    # Cuernos dorados ramificados hacia atras (estilo dragon oriental de la referencia)
    for sx in (1, -1):
        cbox(m, 'head', (min(4.5 * sx, 9.0 * sx), 35, -22), (max(4.5 * sx, 9.0 * sx), 44, -14), gold,
             rotation=(-38, 0, 18 * sx), origin=(6.5 * sx, 36, -19))
        cbox(m, 'head', (min(7.5 * sx, 11.5 * sx), 41, -15), (max(7.5 * sx, 11.5 * sx), 50, -9), gold,
             rotation=(-48, 0, 22 * sx), origin=(9.5 * sx, 42, -13))
        cbox(m, 'head', (min(3.5 * sx, 6.0 * sx), 40, -19), (max(3.5 * sx, 6.0 * sx), 47, -15), gold,
             rotation=(-18, 0, 8 * sx), origin=(5.0 * sx, 40, -17))
    # Melena luminosa cian-violeta en mejillas y cuello
    cmirror(m, 'head', (6.8, 24, -22), (12.5, 34, -13), fin_c, rotation=(0, -28, 12), origin=(7.5, 29, -18))
    # Mandibula inferior con aliento cian y colmillos
    m.bone('jaw', (0, 26, -27), 'head', rotation=(18, 0, 0))
    cbox(m, 'jaw', (-4.6, 22.0, -40.5), (4.6, 26.2, -26), cosmic)
    cbox(m, 'jaw', (-3.4, 25.4, -39.0), (3.4, 27.0, -28), maw_c)
    for z in (-39.5, -36.0, -32.5):
        cmirror(m, 'jaw', (3.0, 25.8, z), (4.2, 28.0, z + 1.2), p_glow('#ffffff', '#ffffff'))
        cmirror(m, 'head', (3.6, 25.0, z), (4.8, 27.6, z + 1.2), p_glow('#ffffff', '#ffffff'))

    # Cuerpo principal + 5 segmentos sinuosos con constelaciones y grandes aletas dorsales luminosas
    cbox(m, 'body', (-7.2, 20, -15), (7.2, 34, 2), cosmic)
    cbox(m, 'body', (-5.4, 18.5, -14), (5.4, 21.5, 1), belly)
    cbox(m, 'body', (-1.2, 33.5, -12), (1.2, 43.5, 0), fin_c, rotation=(-18, 0, 0), origin=(0, 34, -6))
    cmirror(m, 'body', (6.8, 21, -11), (18.5, 24, 0), fin_c, rotation=(0, -28, 16), origin=(7.5, 22.5, -6))

    idle_ch = {
        'body': {'position': (0, wave(1.8, 0.4), 0), 'rotation': (wave(4, 0.4), 0, 0)},
        'head': {'rotation': (wave(4, 0.4, 30), wave(6, 0.3), 0)},
        'jaw': {'rotation': ('18+' + wave(6, 0.7), 0, 0)},
    }
    swim_ch = {
        'body': {'position': (0, wave(2.4, 0.85), 0), 'rotation': (wave(6, 0.85), wave(10, 0.85), 0)},
        'head': {'rotation': (wave(-5, 0.85), wave(-10, 0.85), 0)},
    }
    rugido_ch = {
        'body': {'rotation': kf((0, 0, 0, 0), (0.35, -18, 0, 0), (1.05, -20, 0, 0), (1.5, 0, 0, 0)),
                 'position': kf((0, 0, 0, 0), (0.35, 0, 6, 0), (1.05, 0, 6, 0), (1.5, 0, 0, 0))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.35, -36, 0, 0), (1.05, -38, 0, 0), (1.5, 0, 0, 0))},
        'jaw': {'rotation': kf((0, 18, 0, 0), (0.35, 52, 0, 0), (1.05, 56, 0, 0), (1.5, 18, 0, 0))},
    }
    seg_defs = [
        ('seg1', 2, 18, 20, 6.6, 12.5, 9.5, 22),
        ('seg2', 18, 34, 16, 5.8, 11.2, 9.0, -28),
        ('seg3', 34, 49, 14, 4.8, 9.6, 8.0, -20),
        ('seg4', 49, 63, 17, 3.6, 7.8, 7.0, 24),
        ('seg5', 63, 76, 20, 2.2, 5.4, 6.0, 18),
    ]
    parent = 'body'
    for idx, (bn, z0, z1, y0, hw, hh, fh, yaw_rest) in enumerate(seg_defs):
        m.bone(bn, (0, y0 + hh / 2, z0), parent, rotation=(0, yaw_rest, 0))
        cbox(m, bn, (-hw, y0, z0), (hw, y0 + hh, z1), cosmic)
        cbox(m, bn, (-hw * 0.72, y0 - 1.2, z0 + 1), (hw * 0.72, y0 + 1.8, z1 - 1), belly)
        cbox(m, bn, (-1.0, y0 + hh - 0.5, z0 + 1.5), (1.0, y0 + hh + fh, z1 - 1.5), fin_c,
             rotation=(-22, 0, 0), origin=(0, y0 + hh, (z0 + z1) / 2))
        if idx == 4:
            # Gran aleta caudal cosmica
            cbox(m, bn, (-1.0, y0 - 4, z1 - 2), (1.0, y0 + hh + 8, z1 + 12), fin_c, rotation=(-12, 0, 0), origin=(0, y0 + 2, z1))
        idle_ch[bn] = {'rotation': (0, f"{yaw_rest}+" + wave(8 + idx * 2, 0.45, idx * 55), 0)}
        swim_ch[bn] = {'rotation': (0, f"{yaw_rest * 0.4:.1f}+" + wave(18 + idx * 3, 0.9, idx * 60), 0)}
        rugido_ch[bn] = {'rotation': kf((0, 0, yaw_rest, 0), (0.5, 12, yaw_rest * 1.4, 0), (1.5, 0, yaw_rest, 0))}
        parent = bn

    m.anim('idle', 2.6, idle_ch)
    _add_swim_and_walk(m, 1.15, swim_ch)
    m.anim('attack', 0.95, {
        'body': {'position': kf((0, 0, 0, 0), (0.3, 0, 3, 5), (0.52, 0, -2, -9), (0.95, 0, 0, 0))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.3, -20, 0, 0), (0.52, 16, 0, 0), (0.95, 0, 0, 0))},
        'jaw': {'rotation': kf((0, 18, 0, 0), (0.3, 48, 0, 0), (0.52, 4, 0, 0), (0.95, 18, 0, 0))},
    }, loop='once')
    m.anim('rugido_astral', 1.5, rugido_ch, loop='once')
    m.anim('death', 1.2, {'death_root': {'rotation': kf((0, 0, 0, 0), (1.2, 0, 0, 170)), 'position': kf((0, 0, 0, 0), (1.2, 0, 18, 0))}}, loop='once')
    return m


MARINE_CREATURES = [
    calamar_abisal, anguila_electrica, cangrejo_acorazado, serpiente_marina, medusa_tormenta,
    ahogado_ancestral, tiburon_astral, salamandra_magma, golem_magma_marino, leviatan_astral,
]


def export_all(out_models=ROOT / 'build' / 'models'):
    out_models = Path(out_models)
    out_models.mkdir(parents=True, exist_ok=True)
    meta = []
    notes = {
        'astral_calamar_abisal': 'Criatura marina normal (Survival/Oceano). Anims: idle, walk, swim, attack, death.',
        'astral_anguila_electrica': 'Criatura marina normal (Survival/Oceano). Nado sinuoso 5 segmentos.',
        'astral_cangrejo_acorazado': 'Criatura marina normal (Survival/Oceano). Pinzas y 6 patas acorazadas.',
        'astral_serpiente_marina': 'Criatura marina normal (Oceano Astral). Cuello alzado y cuerpo en S.',
        'astral_medusa_tormenta': 'Criatura marina normal (lluvia/Oceano). Campana brillante y 8 rayos.',
        'astral_ahogado_ancestral': 'Criatura marina normal (Oceano). Guerrero con corona de coral y tridente.',
        'astral_tiburon_astral': 'Criatura marina rara (Oceano). Constelaciones brillantes en el cuerpo.',
        'astral_salamandra_magma': 'Criatura de lava (Nether, cana de lava). Cresta flameante.',
        'astral_golem_magma_marino': 'Criatura marina rara (Oceano/Nether). Prismarina, coral y nucleo de magma.',
        'astral_leviatan_astral': 'LEGENDARIA (1/3000 Oceano). Largo en S ~6.5b, hitbox compacta ~2.4x2.6x4.5b para no trabarse; especial: rugido_astral.',
    }
    for fn in MARINE_CREATURES:
        m = fn()
        save(m, str(out_models / f'{m.name}.bbmodel'))
        tipo = 'criatura_marina_legendaria' if m.name == 'astral_leviatan_astral' else 'criatura_marina'
        meta.append(model_metadata(m, 'E5', tipo, notes[m.name]))
    return meta


def build_previews(out_dir=ROOT / 'build' / 'previews', ref_dir=ROOT / '.local' / 'coordination' / 'ref-items'):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    import creatures as existing_creatures

    models = [(fn(),) for fn in MARINE_CREATURES]
    imgs = [(m, m.export()[1]) for (m,) in models]

    W, H = 1920, 1260
    sheet = Image.new('RGBA', (W, H), (14, 18, 28, 255))
    d = ImageDraw.Draw(sheet)
    d.text((24, 14), 'ASTRALRPG — BESTIARIO MARINO (E5): 10 Criaturas BetterModel + Leviatan Astral vs Referencia y Actuales',
           font=_font(22), fill=(150, 238, 255, 255))

    # 9 criaturas normales/raras en grilla 3x3 a la izquierda (370x265 cada una)
    for i in range(9):
        m, img = imgs[i]
        meta = model_metadata(m, 'E5', 'criatura_marina')
        dm = meta['dimensiones_bloques']
        sub = f"{dm['ancho_x']}x{dm['alto_y']}x{dm['largo_z']}b | {meta['cubos']}c | {', '.join(meta['animaciones'])}"
        card = render_model_card(m, img, m.name.replace('astral_', ''), sub, card_w=375, card_h=270, sc=3)
        sheet.alpha_composite(card, (24 + (i % 3) * 385, 54 + (i // 3) * 280))

    # Leviatan Astral destacado a la derecha arriba
    lm, limg = imgs[9]
    lmeta = model_metadata(lm, 'E5', 'criatura_marina_legendaria')
    ldm = lmeta['dimensiones_bloques']
    lhb = lmeta['hitbox_bloques']
    lsub = f"Modelo {ldm['ancho_x']}x{ldm['alto_y']}x{ldm['largo_z']}b | Hitbox {lhb['ancho_x']}x{lhb['alto_y']}x{lhb['largo_z']}b | +rugido_astral"
    lcard = render_model_card(lm, limg, 'LEGENDARIO: astral_leviatan_astral', lsub, card_w=710, card_h=410, sc=3)
    sheet.alpha_composite(lcard, (1186, 54))

    # Referencia debajo del Leviatan
    ref_p = Path(ref_dir) / 'bestiario-marino.png'
    if ref_p.exists():
        rim = Image.open(ref_p).convert('RGBA')
        rbox = _fit(rim, 710, 416, bg=(18, 22, 34, 255))
        sheet.alpha_composite(rbox, (1186, 476))
        d.rectangle((1186, 476, 1895, 891), outline=(140, 110, 60, 255), width=2)
        d.text((1198, 484), 'REFERENCIA DEL DUENO (bestiario-marino.png)', font=_font(14), fill=(255, 215, 120, 255))

    # Fila inferior: comparacion con 3 criaturas actuales
    d.text((24, 912), 'COMPARACION CON CRIATURAS ACTUALES DE ASTRALRPG:', font=_font(17), fill=(155, 215, 240, 255))
    cur = [existing_creatures.cangrejo(), existing_creatures.lagarto(), existing_creatures.pinguino()]
    for i, cm in enumerate(cur):
        cimg = cm.export()[1]
        card = render_model_card(cm, cimg, f'ACTUAL: {cm.name}', f'{len(cm.cubes)} cubos | {len(cm.anims)} anims', card_w=612, card_h=300, sc=4)
        sheet.alpha_composite(card, (24 + i * 624, 944))

    sheet.save(out_dir / 'arte-criaturas-marinas.png')


if __name__ == '__main__':
    info = export_all()
    build_previews()
    print(f'Exportadas {len(info)} criaturas marinas.')
    for it in info:
        print(' -', it['id'], it['dimensiones_bloques'], it['animaciones'])
