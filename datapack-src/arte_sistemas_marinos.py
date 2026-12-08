# -*- coding: utf-8 -*-
"""Modelos 3D BetterModel (.bbmodel) de las 10 Criaturas Marinas (E5 Pesca), incluido el Leviatan Astral.

Segunda vuelta de calidad (08/12/2026):
- Texturas pixel-art limpias con degradados suaves, escamas esculpidas, constelaciones nitidas
  (sin ruido moteado), ojos expresivos y detalles brillantes.
- Geometria detallada (90-150 cubos en criaturas marinas y ~240+ en Leviatan Astral, al nivel de
  cangrejo/lagarto/pinguino), conservando 100% IDs, animaciones (idle, walk, swim, attack, death +
  rugido_astral), b_astral_hitbox y mtag_nombre.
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
    FK, SIDES, _rgb, lerp_rgb, ramp3, p_grad, p_glow, p_crystal, p_volcanic_plate,
    p_seq, p_on, cbox, cmirror, rbox, rmirror, model_metadata, _font, _fit, render_model_card,
)

BEFORE_COUNTS_SEA = {
    'astral_calamar_abisal': 31,
    'astral_anguila_electrica': 20,
    'astral_cangrejo_acorazado': 26,
    'astral_serpiente_marina': 27,
    'astral_medusa_tormenta': 28,
    'astral_ahogado_ancestral': 25,
    'astral_tiburon_astral': 16,
    'astral_salamandra_magma': 27,
    'astral_golem_magma_marino': 22,
    'astral_leviatan_astral': 49,
    'astral_tentaculo_errante': 0,
}


# ==============================================================================
# SHADERS MARINOS LIMPIOS (degradados suaves, escamas, constelaciones, coral)
# ==============================================================================
def p_scales_clean(top='#30d4d8', mid='#168899', bot='#0a4959', hi='#7cf5f5'):
    """Escamas marinas suaves en rombo con degradado vertical y brillo dorsal."""
    def fn(f):
        k0 = FK[f.face]
        for y in range(f.h):
            t = y / max(1, f.h - 1) if f.face in SIDES else (0.15 if f.face == 'up' else 0.9)
            base_c = ramp3(top, mid, bot, t)
            for x in range(f.w):
                c = base_c
                if f.w >= 4 and f.h >= 4:
                    pat = (x + y) % 4
                    pat2 = (x - y) % 4
                    if pat == 0 or pat2 == 0:
                        c = lerp_rgb(c, bot, 0.28)
                    elif pat == 2 and y < f.h * 0.65:
                        c = lerp_rgb(c, hi, 0.26)
                if f.face in SIDES and y == 0 and f.h >= 3:
                    c = lerp_rgb(c, hi, 0.35)
                f.set(x, y, shade(c, k0))
    return fn


def p_constellation_clean(top='#253a7a', mid='#15214d', bot='#0a1029', star='#b4f6ff', line='#4288e0', draw_stars=True):
    """Piel azul/violeta cosmica con degradado suave y constelaciones limpias (solo donde lucen bien)."""
    def fn(f):
        p_grad(top, mid, bot, hi=lerp_rgb(top, '#84b8ff', 0.35), rim=bot, jitter=0.012, seed='cs')(f)
        if not draw_stars or f.face in ('down',) or f.w < 6 or f.h < 5:
            return
        rng = random.Random(f'cst2/{f.cube["from"]}/{f.face}')
        n_pts = max(2, min(4, (f.w * f.h) // 42))
        pts = sorted((rng.randint(2, f.w - 3), rng.randint(1, f.h - 2)) for _ in range(n_pts))
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            steps = max(abs(x1 - x0), abs(y1 - y0), 1)
            for s in range(1, steps):
                xx = round(x0 + (x1 - x0) * s / steps)
                yy = round(y0 + (y1 - y0) * s / steps)
                if s % 2 == 0 or steps <= 6:
                    f.set(xx, yy, line)
        for idx, (sx, sy) in enumerate(pts):
            f.set(sx, sy, '#ffffff')
            if idx == 0 or f.w >= 10:
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    if 0 <= sx + dx < f.w and 0 <= sy + dy < f.h:
                        f.set(sx + dx, sy + dy, star)
    return fn


def p_biolum_clean(top='#62349e', mid='#3c1d69', bot='#1c0c36', spot='#48f5ff'):
    """Piel abisal suave purpura con puntos bioluminiscentes ordenados en los costados."""
    def fn(f):
        p_grad(top, mid, bot, hi='#8f5cd4', rim=bot, jitter=0.012, seed='bio')(f)
        if f.face in ('east', 'west') and f.w >= 6 and f.h >= 5:
            for sx in range(2, f.w - 1, 4):
                sy = f.h // 2 + ((sx // 4) % 2 - 1)
                if 1 <= sy < f.h - 1:
                    f.set(sx, sy, '#e0ffff')
                    f.set(sx - 1, sy, spot)
                    if sx + 1 < f.w:
                        f.set(sx + 1, sy, spot)
    return fn


def p_armor_blue(top='#4a7dc4', mid='#2c5087', bot='#162b4d', trim='#d8e6f8'):
    """Placas blindadas azul acero con bisel metalico plateado y remaches limpios."""
    def fn(f):
        p_grad(top, mid, bot, hi='#80b0ed', rim='#0d1b33', jitter=0.012, seed='ab')(f)
        if f.w >= 5 and f.h >= 4:
            if f.face in SIDES:
                for x in range(1, f.w - 1):
                    f.set(x, 0, trim)
                f.set(1, 1, '#ffffff')
                f.set(f.w - 2, 1, '#ffffff')
            elif f.face == 'up':
                for x in range(f.w):
                    f.set(x, 0, trim)
                    f.set(x, f.h - 1, trim)
    return fn


def p_prismarine_clean(top='#49baa8', mid='#29827b', bot='#14494a', moss='#54a83b'):
    """Piedra marina de prismarina tallada con degradado limpio y vetas suaves de musgo."""
    def fn(f):
        p_grad(top, mid, bot, hi='#7ce3d4', rim='#0c2e30', jitter=0.015, seed='pr')(f)
        if f.face in SIDES and f.w >= 4 and f.h >= 5:
            # Sutil junta de bloque de prismarina + musgo colgando desde arriba
            for x in range(f.w):
                if f.h >= 6:
                    f.set(x, f.h // 2, shade(bot, 0.85))
            rng = random.Random(f'prm/{f.cube["from"]}/{f.face}')
            for x in range(0, f.w, 2):
                if rng.random() < 0.5:
                    ln = rng.randint(1, max(2, f.h // 3))
                    for y in range(ln):
                        c = '#78cc50' if y == 0 else moss
                        f.set(x, y, shade(c, FK[f.face]))
    return fn


def p_jelly_bell(top='#d882ff', mid='#8c34e6', bot='#4b1496', rim='#74f0ff', alpha=220):
    """Campana de medusa translucida con degradado cosmico violeta->magenta y borde bioluminiscente."""
    def fn(f):
        cx = (f.w - 1) / 2.0
        for y in range(f.h):
            t = y / max(1, f.h - 1) if f.face in SIDES else (0.15 if f.face == 'up' else 0.85)
            for x in range(f.w):
                c = ramp3(top, mid, bot, t)
                if f.face in SIDES and y >= f.h - 2:
                    c = lerp_rgb(c, rim, 0.65 if y == f.h - 1 else 0.3)
                elif f.face == 'up':
                    d = math.hypot(x - cx, y - (f.h - 1) / 2.0) / max(1.0, cx)
                    c = lerp_rgb('#ffffff', top, min(1.0, d))
                elif f.w >= 5 and abs(x - cx) < 1.2 and y < f.h - 2:
                    c = lerp_rgb(c, '#ffd8ff', 0.45)
                f.set(x, y, c, alpha)
    return fn


def _add_swim_and_walk(m, length, channels):
    m.anim('walk', length, channels)
    m.anim('swim', length, channels)


# ==============================================================================
# 1. CALAMAR ABISAL (~110+ cubos, manto aerodinamico + 8 tentaculos 4 tramos + ventosas)
# ==============================================================================
def calamar_abisal():
    m = PixelModel('astral_calamar_abisal', hitbox=((-11, 2, -16), (11, 22, 18)))
    body_p = p_biolum_clean('#6435a3', '#3b1d68', '#1b0b34', '#40f4ff')
    body_d = p_grad('#4a257d', '#2b134d', '#140826', hi='#7a4ac0')
    tent_p = p_grad('#6f3ab0', '#48227a', '#240f42', hi='#9a62e0')
    cyan = p_glow('#40f4ff', '#e4ffff', '#0e90b2')
    eye_s = p_grad('#1d1030', '#0e071a', '#06030d')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 13, 0), 'death_root')

    # Manto abisal esculpido en 4 tramos con biseles y crestas bioluminiscentes
    rbox(m, 'body', (-7.2, 8.6, -5.5), (7.2, 20.8, 12.5), body_p, r=1.5)
    rbox(m, 'body', (-6.0, 9.8, 11.0), (6.0, 19.6, 19.5), body_p, r=1.3)
    rbox(m, 'body', (-4.2, 11.4, 18.0), (4.2, 18.2, 24.5), body_d, r=1.0)
    cbox(m, 'body', (-2.4, 13.0, 23.5), (2.4, 16.6, 27.5), body_d)
    # Cresta dorsal + franjas luminosas laterales en el manto
    cbox(m, 'body', (-1.8, 20.2, -3.0), (1.8, 22.0, 17.5), body_d)
    cbox(m, 'body', (-0.8, 21.4, 0.0), (0.8, 22.4, 15.0), cyan)
    cmirror(m, 'body', (6.8, 14.0, 2.0), (7.9, 16.4, 10.5), cyan)
    # Aletas laterales de calamar en capas (2 planos por lado con borde brillante)
    cmirror(m, 'body', (5.5, 13.5, 11.5), (14.2, 16.0, 21.5), tent_p, rotation=(0, -24, 6), origin=(6.2, 14.8, 15.0))
    cmirror(m, 'body', (10.5, 13.8, 16.0), (15.5, 15.6, 23.0), cyan, rotation=(0, -32, 8), origin=(11.0, 14.8, 18.0))
    # Cabeza frontal con cuencas oculares expresivas, cejas y farol abisal
    rbox(m, 'body', (-6.2, 9.5, -9.8), (6.2, 18.2, -4.5), body_d, r=1.0)
    cmirror(m, 'body', (5.6, 12.4, -8.8), (7.2, 16.4, -4.6), eye_s)
    cmirror(m, 'body', (6.2, 13.0, -8.2), (7.6, 15.8, -5.2), cyan)
    cmirror(m, 'body', (5.2, 16.0, -9.0), (7.4, 17.4, -4.4), body_d, rotation=(0, 0, -14), origin=(6.2, 16.5, -6.8))
    cbox(m, 'body', (-3.2, 11.0, -10.5), (3.2, 14.2, -8.8), cyan)
    cbox(m, 'body', (-1.6, 9.6, -11.2), (1.6, 11.4, -9.4), eye_s)  # pico abisal

    # 8 tentaculos largos articulados en 4 tramos con ventosas luminosas y puntas cian
    swim_ch = {'body': {'position': (0, wave(1.6, 0.8), 0), 'rotation': (wave(6, 0.8), 0, wave(3, 0.8))}}
    idle_ch = {'body': {'position': (0, wave(1.2, 0.45), 0), 'rotation': (wave(3, 0.45), 0, 0)}}
    atk_ch = {'body': {'position': kf((0, 0, 0, 0), (0.30, 0, 1.5, 4.0), (0.50, 0, -0.5, -7.0), (0.85, 0, 0, 0)),
                       'rotation': kf((0, 0, 0, 0), (0.30, 10, 0, 0), (0.50, -12, 0, 0), (0.85, 0, 0, 0))}}
    hurt_ch = {'body': {'position': kf((0, 0, 0, 0), (0.12, 0, 1.5, 4.0), (0.40, 0, 0, 0)),
                        'scale': kf((0, 1, 1, 1), (0.12, 1.12, 0.88, 0.92), (0.40, 1, 1, 1))}}
    spawn_ch = {'body': {'position': kf((0, 0, -24, 0), (0.75, 0, 4, 0), (1.20, 0, 0, 0)),
                         'rotation': kf((0, 22, 0, 0), (0.75, -10, 0, 0), (1.20, 0, 0, 0))}}
    # Tinta (1.15s / 23t, impacto t11 / 0.55s): infla manto abriendo tentaculos y dispara chorro atras
    tinta_ch = {
        'body': {'scale': kf((0, 1, 1, 1), (0.35, 1.22, 1.18, 0.86), (0.55, 0.86, 0.90, 1.18), (0.82, 0.95, 0.95, 1.05), (1.15, 1, 1, 1)),
                 'position': kf((0, 0, 0, 0), (0.35, 0, 1.0, -2.0), (0.55, 0, 3.5, 9.0), (0.85, 0, 2.0, 5.0), (1.15, 0, 0, 0)),
                 'rotation': kf((0, 0, 0, 0), (0.35, -10, 0, 0), (0.55, 14, 0, 0), (1.15, 0, 0, 0))},
    }
    for i in range(8):
        ang = (i - 3.5) * 19
        rx = math.sin(math.radians(ang)) * 5.0
        ry = 11.2 + math.cos(math.radians(ang * 1.8)) * 2.4
        bn = f'tent_{i}'
        m.bone(bn, (rx, ry, -8.5), 'body', rotation=(0, -ang * 0.65, 0))
        # Tramo 1 (grueso)
        cbox(m, bn, (rx - 1.5, ry - 1.5, -16.5), (rx + 1.5, ry + 1.5, -8.0), tent_p)
        cbox(m, bn, (rx - 0.8, ry - 2.0, -14.5), (rx + 0.8, ry - 1.1, -12.5), cyan)  # ventosa 1
        # Tramo 2 (arqueado hacia abajo)
        cbox(m, bn, (rx - 1.3, ry - 2.8, -23.5), (rx + 1.3, ry - 0.2, -15.8), tent_p,
             rotation=(14, 0, 0), origin=(rx, ry - 1.0, -16.0))
        cbox(m, bn, (rx - 0.7, ry - 3.6, -21.0), (rx + 0.7, ry - 2.4, -19.2), cyan)  # ventosa 2
        # Tramo 3 (afinamiento)
        cbox(m, bn, (rx - 1.0, ry - 4.4, -29.2), (rx + 1.0, ry - 2.0, -22.5), body_d,
             rotation=(22, 0, 0), origin=(rx, ry - 2.6, -23.0))
        # Tramo 4 (punta bioluminiscente cian brillante!)
        cbox(m, bn, (rx - 1.2, ry - 5.6, -33.2), (rx + 1.2, ry - 3.2, -28.5), cyan,
             rotation=(10, 0, 0), origin=(rx, ry - 4.2, -29.0))
        ph = i * 45
        spread = (i - 3.5) * 6
        idle_ch[bn] = {'rotation': (wave(10, 0.5, ph), wave(5, 0.5, ph + 90), 0)}
        swim_ch[bn] = {'rotation': (wave(24, 1.0, ph), wave(8, 1.0, ph + 90), 0)}
        atk_ch[bn] = {'rotation': kf((0, 0, 0, 0), (0.30, -26, -spread, 0), (0.50, 26, spread * 0.7, 0), (0.85, 0, 0, 0))}
        hurt_ch[bn] = {'rotation': kf((0, 0, 0, 0), (0.12, -20, -spread, 0), (0.40, 0, 0, 0))}
        spawn_ch[bn] = {'rotation': kf((0, 30, spread, 0), (0.70, -22, -spread, 0), (1.20, 0, 0, 0))}
        tinta_ch[bn] = {'rotation': kf((0, 0, 0, 0), (0.35, -34, -spread * 1.4, 0), (0.55, 22, spread * 0.8, 0), (1.15, 0, 0, 0))}

    m.anim('idle', 2.2, idle_ch)
    _add_swim_and_walk(m, 1.25, swim_ch)
    m.anim('attack', 0.85, atk_ch, loop='once')
    m.anim('hurt', 0.40, hurt_ch, loop='once')
    m.anim('spawn', 1.20, spawn_ch, loop='once')
    m.anim('tinta', 1.15, tinta_ch, loop='once')
    m.anim('death', 0.90, {'death_root': {'rotation': kf((0, 0, 0, 0), (0.90, 0, 0, 170)),
                                          'position': kf((0, 0, 0, 0), (0.90, 0, 14, 0))}}, loop='once')
    return m


# ==============================================================================
# 2. ANGUILA ELECTRICA (~100+ cubos, mandibula dentada + aletas dorsales serradas + rayos)
# ==============================================================================
def anguila_electrica():
    m = PixelModel('astral_anguila_electrica', hitbox=((-7, 2, -20), (7, 13, 24)))
    skin = p_scales_clean('#364d70', '#1e2c42', '#0f1726', '#6182b3')
    skin_d = p_grad('#283a54', '#162133', '#0b111c', hi='#4a648c')
    belly = p_grad('#5a7496', '#3d526e', '#243245', hi='#8aa8cf')
    volt = p_glow('#ffd82e', '#fffbe0', '#c47400')
    volt_d = p_grad('#ffb81c', '#d97e08', '#8a4600', hi='#fff099')
    tooth = p_grad('#ffffff', '#e6ecf5', '#b8c2d4')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 8, -10), 'death_root')

    # Cabeza depredadora articulada con mandibula dentada, branquias y ojos electricos
    m.bone('head', (0, 8.2, -12), 'body')
    rbox(m, 'head', (-4.4, 6.2, -22.5), (4.4, 11.4, -10.5), skin, r=0.9)
    cbox(m, 'head', (-3.4, 7.6, -26.5), (3.4, 10.6, -21.5), skin_d)  # hocico
    cmirror(m, 'head', (3.6, 8.8, -22.0), (5.0, 10.8, -18.8), volt)  # ojos brillantes
    cmirror(m, 'head', (3.2, 10.6, -22.4), (5.2, 11.8, -18.4), skin_d, rotation=(0, 0, -14), origin=(4.2, 11.0, -20.5))
    # Bigotes electricos laterales + aletas pectorales
    cmirror(m, 'head', (4.2, 6.6, -21.5), (7.6, 7.6, -15.5), volt, rotation=(0, -32, -8), origin=(4.4, 7.0, -20.5))
    cmirror(m, 'head', (4.2, 5.8, -14.5), (8.2, 7.4, -9.5), volt_d, rotation=(0, -28, 12), origin=(4.5, 6.5, -13.0))
    # Mandibula inferior + hilera de colmillos afilados
    cbox(m, 'head', (-3.6, 4.2, -25.0), (3.6, 6.2, -11.5), belly, rotation=(10, 0, 0), origin=(0, 5.5, -12.0))
    for z in (-25.2, -23.0, -20.8):
        cmirror(m, 'head', (2.2, 5.8, z), (3.1, 7.2, z + 0.9), tooth)
        cmirror(m, 'head', (2.0, 5.2, z + 0.5), (2.9, 6.5, z + 1.4), tooth)

    # 5 segmentos sinuosos con biseles, panza clara, linea lateral electrica y cresta dorsal serrada!
    segs = [
        ('seg1', -11, -1, 4.2, 6.4, 10),
        ('seg2', -1, 9, 3.8, 5.8, -18),
        ('seg3', 9, 19, 3.2, 5.0, 20),
        ('seg4', 19, 28, 2.4, 4.2, -16),
        ('seg5', 28, 37, 1.5, 3.0, 12),
    ]
    parent = 'body'
    idle_ch = {'body': {'position': (0, wave(0.9, 0.5), 0)}}
    swim_ch = {'body': {'position': (0, wave(1.1, 1.2), 0), 'rotation': (0, wave(10, 1.2), 0)},
               'head': {'rotation': (0, wave(-8, 1.2), 0)}}
    atk_ch = {'body': {'position': kf((0, 0, 0, 0), (0.25, 0, 0.8, 3.5), (0.45, 0, -0.5, -7.5), (0.80, 0, 0, 0)),
                       'rotation': kf((0, 0, 0, 0), (0.25, 0, 18, 0), (0.45, 0, -16, 0), (0.80, 0, 0, 0))},
              'head': {'rotation': kf((0, 0, 0, 0), (0.25, 16, -12, 0), (0.45, -14, 10, 0), (0.80, 0, 0, 0))}}
    hurt_ch = {'body': {'rotation': kf((0, 0, 0, 0), (0.12, 0, -24, 14), (0.40, 0, 0, 0)),
                        'position': kf((0, 0, 0, 0), (0.12, 0, 1.0, 3.0), (0.40, 0, 0, 0))},
               'head': {'rotation': kf((0, 0, 0, 0), (0.12, 14, 18, 0), (0.40, 0, 0, 0))}}
    spawn_ch = {'body': {'position': kf((0, 0, -20, 0), (0.65, 0, 3.5, 0), (1.15, 0, 0, 0)),
                         'rotation': kf((0, 32, 0, 0), (0.65, -10, 0, 0), (1.15, 0, 0, 0))}}
    # Descarga (1.20s / 24t, impacto t12 / 0.60s): enrolla cargando voltaje y vibra rapido descargando
    descarga_ch = {
        'body': {'scale': kf((0, 1, 1, 1), (0.40, 1.08, 1.08, 0.92), (0.60, 1.18, 1.18, 1.12), (0.75, 0.94, 0.94, 1.02), (0.90, 1.12, 1.12, 1.08), (1.20, 1, 1, 1)),
                 'rotation': kf((0, 0, 0, 0), (0.40, 0, 26, 0), (0.55, 0, -22, 10), (0.60, 0, 18, -12), (0.70, 0, -16, 10), (0.82, 0, 12, -8), (1.20, 0, 0, 0))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.40, 16, -20, 0), (0.60, -10, 14, 0), (1.20, 0, 0, 0))},
    }
    for idx, (bn, z0, z1, hw, hh, yrest) in enumerate(segs):
        m.bone(bn, (0, 8, z0), parent, rotation=(0, yrest, 0))
        rbox(m, bn, (-hw, 8 - hh / 2, z0 - 0.5), (hw, 8 + hh / 2, z1 + 0.5), skin, r=min(0.8, hw * 0.25))
        cbox(m, bn, (-hw * 0.72, 8 - hh / 2 - 0.6, z0 + 0.5), (hw * 0.72, 8 - hh / 2 + 1.2, z1 - 0.5), belly)
        # Linea lateral luminosa electrica
        cmirror(m, bn, (hw - 0.2, 7.3, z0 + 0.8), (hw + 0.6, 8.7, z1 - 0.8), volt)
        # 2 espinas dorsales electricas inclinadas por segmento (cresta serrada real!)
        for sub in (0.28, 0.72):
            sz = z0 + (z1 - z0) * sub
            sh = (4.8 if idx < 3 else 3.4) - sub * 0.6
            cbox(m, bn, (-0.7, 8 + hh / 2 - 0.4, sz - 1.5), (0.7, 8 + hh / 2 + sh, sz + 1.5), volt,
                 rotation=(-22, 0, 0), origin=(0, 8 + hh / 2, sz))
        # Aleta ventral sutil
        if idx >= 2:
            cbox(m, bn, (-0.5, 8 - hh / 2 - 2.2, z0 + 1.0), (0.5, 8 - hh / 2, z1 - 1.0), volt_d)
        if idx == 4:
            # Cola electrica en abanico
            cbox(m, bn, (-0.6, 5.5, z1 - 1.0), (0.6, 12.2, z1 + 6.5), volt, rotation=(-12, 0, 0), origin=(0, 8, z1))
        sgn = 1 if idx % 2 == 0 else -1
        idle_ch[bn] = {'rotation': (0, wave(10 + idx * 3, 0.6, idx * 55), 0)}
        swim_ch[bn] = {'rotation': (0, wave(22 + idx * 4, 1.4, idx * 60), 0)}
        atk_ch[bn] = {'rotation': kf((0, 0, 0, 0), (0.25, 0, 20 * sgn, 0), (0.45, 0, -14 * sgn, 0), (0.80, 0, 0, 0))}
        hurt_ch[bn] = {'rotation': kf((0, 0, 0, 0), (0.14, 0, 22 * sgn, 0), (0.40, 0, 0, 0))}
        spawn_ch[bn] = {'rotation': kf((0, 0, 26 * sgn, 0), (0.65, 0, -18 * sgn, 0), (1.15, 0, 0, 0))}
        descarga_ch[bn] = {'rotation': kf((0, 0, 0, 0), (0.40, 0, 34, 0), (0.60, 0, -28 * sgn, 14 * sgn),
                                          (0.72, 0, 24 * sgn, -14 * sgn), (0.86, 0, -18 * sgn, 10 * sgn), (1.20, 0, 0, 0))}
        parent = bn

    m.anim('idle', 2.0, idle_ch)
    _add_swim_and_walk(m, 0.8, swim_ch)
    m.anim('attack', 0.80, atk_ch, loop='once')
    m.anim('hurt', 0.40, hurt_ch, loop='once')
    m.anim('spawn', 1.15, spawn_ch, loop='once')
    m.anim('descarga', 1.20, descarga_ch, loop='once')
    m.anim('death', 0.90, {'death_root': {'rotation': kf((0, 0, 0, 0), (0.90, 0, 0, 165)),
                                          'position': kf((0, 0, 0, 0), (0.90, 0, 8, 0))}}, loop='once')
    return m


# ==============================================================================
# 3. CANGREJO ACORAZADO (~130+ cubos, caparazon multicapa, pinzas dentadas, 6 patas 3 tramos)
# ==============================================================================
def cangrejo_acorazado():
    m = PixelModel('astral_cangrejo_acorazado', hitbox=((-16, 0, -14), (16, 18, 14)))
    shell = p_armor_blue('#4a7ec4', '#2c518a', '#152b4f', '#d6e6fa')
    shell_d = p_armor_blue('#335b96', '#1d3763', '#0e1d38', '#a6bedb')
    silver = p_grad('#eef5ff', '#bdcee3', '#778ba6', hi='#ffffff', rim='#4d5d73')
    joint = p_grad('#2c3c54', '#1a2436', '#0d131f')
    cyan = p_glow('#4af4ff', '#e8ffff', '#0e92b8')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 7, 0), 'death_root')

    # Caparazon acorazado esculpido en placas superpuestas + espinas laterales + remaches
    rbox(m, 'body', (-11.2, 5.2, -8.2), (11.2, 13.8, 9.2), shell, r=1.5)
    rbox(m, 'body', (-9.2, 13.0, -6.5), (9.2, 17.2, 7.2), shell_d, r=1.2)
    cbox(m, 'body', (-5.5, 16.4, -4.5), (5.5, 18.6, 5.0), silver)  # cresta blindada dorsal
    # Placas laterales escalonadas con filos plateados
    for z in (-4.5, 0.5, 5.2):
        cmirror(m, 'body', (9.5, 9.0, z - 2.0), (13.4, 13.2, z + 2.0), silver, rotation=(0, 0, -18), origin=(10.5, 11.0, z))
        cmirror(m, 'body', (6.0, 14.5, z - 1.5), (9.8, 16.6, z + 1.5), shell, rotation=(0, 0, -24), origin=(7.5, 15.2, z))
    # Visera frontal blindada + ojos cian luminosos hundidos + antenas
    rbox(m, 'body', (-7.4, 5.8, -10.8), (7.4, 12.6, -7.6), shell_d, r=0.9)
    cbox(m, 'body', (-7.8, 11.0, -11.8), (7.8, 13.0, -9.2), silver)  # ceja metalica
    cbox(m, 'body', (-6.2, 7.6, -11.0), (6.2, 10.8, -9.8), joint)
    cmirror(m, 'body', (1.8, 8.2, -11.5), (5.0, 10.6, -10.4), cyan)
    cmirror(m, 'body', (1.0, 12.2, -13.5), (2.0, 14.4, -10.4), silver, rotation=(-24, -12, 0), origin=(1.5, 12.5, -10.8))

    # 2 Pinzas gigantes acorazadas de 3 partes con dientes plateados
    for bn, sx in (('claw_l', 1), ('claw_r', -1)):
        m.bone(bn, (9.5 * sx, 7.5, -7.0), 'body', rotation=(0, -24 * sx, 0))
        # Brazo + codo blindado
        cbox(m, bn, (min(8.0 * sx, 13.5 * sx), 5.2, -12.8), (max(8.0 * sx, 13.5 * sx), 10.2, -6.5), joint)
        cbox(m, bn, (min(9.5 * sx, 14.6 * sx), 6.0, -13.6), (max(9.5 * sx, 14.6 * sx), 11.0, -9.0), shell_d)
        # Palma colosal biselada de la pinza + cresta plateada
        rbox(m, bn, (min(6.8 * sx, 16.2 * sx), 3.4, -21.8), (max(6.8 * sx, 16.2 * sx), 12.4, -12.0), shell, r=1.1)
        cbox(m, bn, (min(13.8 * sx, 17.0 * sx), 5.2, -20.5), (max(13.8 * sx, 17.0 * sx), 10.6, -13.5), silver)
        # Tenaza superior + tenaza inferior + dientes de sierra!
        cbox(m, bn, (min(10.6 * sx, 15.4 * sx), 8.2, -27.5), (max(10.6 * sx, 15.4 * sx), 11.8, -20.8), silver,
             rotation=(0, 10 * sx, 0), origin=(13.0 * sx, 10.0, -21.5))
        cbox(m, bn, (min(6.4 * sx, 11.4 * sx), 3.8, -26.8), (max(6.4 * sx, 11.4 * sx), 7.2, -20.8), silver,
             rotation=(0, -10 * sx, 0), origin=(9.0 * sx, 5.5, -21.5))
        for z in (-25.2, -23.0):
            cbox(m, bn, (min(9.8 * sx, 11.8 * sx), 7.0, z), (max(9.8 * sx, 11.8 * sx), 8.4, z + 1.2), cyan)

    # 6 Patas articuladas acorazadas en 3 tramos (cadera -> femur blindado -> rodilla -> tibia con garra)
    walk_ch = {'body': {'position': (0, bob(1.1, 1.2), 0), 'rotation': (0, 0, wave(3.5, 1.2))},
               'claw_l': {'rotation': (wave(10, 1.2), 0, 0)},
               'claw_r': {'rotation': (wave(-10, 1.2), 0, 0)}}
    for i, z in enumerate((-4.5, 0.8, 6.0)):
        for side, sx in (('l', 1), ('r', -1)):
            bn = f'leg_{side}{i}'
            m.bone(bn, (10.5 * sx, 6.2, z), 'body')
            cbox(m, bn, (min(9.5 * sx, 12.2 * sx), 4.8, z - 1.7), (max(9.5 * sx, 12.2 * sx), 8.0, z + 1.7), joint)
            # Femur inclinado con placa plateada superior
            cbox(m, bn, (min(10.8 * sx, 17.4 * sx), 5.6, z - 1.6), (max(10.8 * sx, 17.4 * sx), 8.8, z + 1.6), shell,
                 rotation=(0, 0, 22 * sx), origin=(11.0 * sx, 7.0, z))
            cbox(m, bn, (min(12.2 * sx, 16.6 * sx), 8.2, z - 1.2), (max(12.2 * sx, 16.6 * sx), 9.6, z + 1.2), silver,
                 rotation=(0, 0, 22 * sx), origin=(11.0 * sx, 7.0, z))
            # Rodilla + tibia bajando + punta blindada
            cbox(m, bn, (min(16.0 * sx, 19.2 * sx), 7.4, z - 1.7), (max(16.0 * sx, 19.2 * sx), 10.4, z + 1.7), shell_d)
            cbox(m, bn, (min(16.6 * sx, 19.6 * sx), 2.0, z - 1.4), (max(16.6 * sx, 19.6 * sx), 8.6, z + 1.4), shell_d,
                 rotation=(0, 0, -10 * sx), origin=(18.0 * sx, 8.2, z))
            cbox(m, bn, (min(17.4 * sx, 20.6 * sx), 0.0, z - 1.2), (max(17.4 * sx, 20.6 * sx), 2.8, z + 1.2), silver)
            ph = 0 if (i + (sx > 0)) % 2 == 0 else 180
            walk_ch[bn] = {'rotation': (0, 0, wave(16 * sx, 1.6, ph))}

    m.anim('idle', 2.4, {'body': {'position': (0, wave(0.6, 0.42), 0)},
                         'claw_l': {'rotation': (wave(7, 0.42), wave(4, 0.42), 0)},
                         'claw_r': {'rotation': (wave(-7, 0.42), wave(-4, 0.42), 0)}})
    _add_swim_and_walk(m, 0.85, walk_ch)
    m.anim('attack', 0.80, {
        'claw_l': {'rotation': kf((0, 0, 0, 0), (0.28, 48, 14, 0), (0.50, -18, -12, 0), (0.80, 0, 0, 0))},
        'claw_r': {'rotation': kf((0, 0, 0, 0), (0.28, 48, -14, 0), (0.50, -18, 12, 0), (0.80, 0, 0, 0))},
        'body': {'position': kf((0, 0, 0, 0), (0.28, 0, 1.5, 1.5), (0.50, 0, -0.8, -3.5), (0.80, 0, 0, 0)),
                 'rotation': kf((0, 0, 0, 0), (0.28, 10, 0, 0), (0.50, -10, 0, 0), (0.80, 0, 0, 0))},
    }, loop='once')
    m.anim('hurt', 0.40, {
        'body': {'position': kf((0, 0, 0, 0), (0.12, 0, -1.8, 2.5), (0.40, 0, 0, 0))},
        'claw_l': {'rotation': kf((0, 0, 0, 0), (0.12, 24, -18, 0), (0.40, 0, 0, 0))},
        'claw_r': {'rotation': kf((0, 0, 0, 0), (0.12, 24, 18, 0), (0.40, 0, 0, 0))},
    }, loop='once')
    m.anim('spawn', 1.25, {
        'body': {'position': kf((0, 0, -14, 0), (0.60, 0, 3.0, 0), (0.95, 0, -0.8, 0), (1.25, 0, 0, 0)),
                 'rotation': kf((0, 0, 0, 0), (0.60, 14, 0, 0), (1.25, 0, 0, 0))},
        'claw_l': {'rotation': kf((0, -20, 0, 0), (0.65, 58, 14, 0), (0.95, -10, -8, 0), (1.25, 0, 0, 0))},
        'claw_r': {'rotation': kf((0, -20, 0, 0), (0.65, 58, -14, 0), (0.95, -10, 8, 0), (1.25, 0, 0, 0))},
    }, loop='once')
    # Pinza (1.10s / 22t, impacto t11 / 0.55s): alza caparazon y pinzas alto y aplasta el suelo
    m.anim('pinza', 1.10, {
        'body': {'rotation': kf((0, 0, 0, 0), (0.36, 18, 0, 0), (0.55, -14, 0, 0), (0.75, -10, 0, 0), (1.10, 0, 0, 0)),
                 'position': kf((0, 0, 0, 0), (0.36, 0, 3.5, 1.5), (0.55, 0, -2.5, -4.0), (0.75, 0, -1.5, -2.5), (1.10, 0, 0, 0))},
        'claw_l': {'rotation': kf((0, 0, 0, 0), (0.36, 72, 16, 12), (0.55, -30, -16, -6), (0.75, -22, -10, 0), (1.10, 0, 0, 0))},
        'claw_r': {'rotation': kf((0, 0, 0, 0), (0.36, 72, -16, -12), (0.55, -30, 16, 6), (0.75, -22, 10, 0), (1.10, 0, 0, 0))},
    }, loop='once')
    m.anim('death', 0.90, {'death_root': {'rotation': kf((0, 0, 0, 0), (0.90, 0, 0, 175)),
                                          'position': kf((0, 0, 0, 0), (0.90, 0, 15, 0))}}, loop='once')
    return m


# ==============================================================================
# 4. SERPIENTE MARINA (~110+ cubos, cabeza draconica con aletas, vientre segmentado y cola abanico)
# ==============================================================================
def serpiente_marina():
    m = PixelModel('astral_serpiente_marina', hitbox=((-11, 0, -20), (11, 30, 24)))
    teal = p_scales_clean('#34d2d9', '#148494', '#094554', '#84f7fa')
    teal_d = p_grad('#2299a6', '#106270', '#073540', hi='#5ae2eb')
    fin = p_glow('#32e8f0', '#d8ffff', '#0c7c8c')
    belly = p_grad('#f2e8c4', '#d6c89e', '#9e8f66', hi='#fff9e2')
    eye_c = p_glow('#68ffff', '#ffffff', '#0b869e')
    tooth = p_grad('#ffffff', '#e8f0f8', '#b8c8d8')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 14, 0), 'death_root')

    # Cuello alzado con placas ventrales en escalones y cresta de aletas
    m.bone('neck', (0, 15, -6), 'body', rotation=(-28, 0, 0))
    rbox(m, 'neck', (-4.4, 13.8, -10.2), (4.4, 27.2, -1.8), teal, r=0.9)
    for y in (15.5, 19.0, 22.5, 25.5):
        cbox(m, 'neck', (-3.2, y, -11.0), (3.2, y + 2.4, -9.2), belly)
        cbox(m, 'neck', (-0.8, y, -2.5), (0.8, y + 3.2, 2.8), fin, rotation=(-18, 0, 0), origin=(0, y + 1.5, -1.0))

    # Cabeza draconica marina con hocico esculpido, cejas, colmillos y aletas de mejilla
    m.bone('head', (0, 27.0, -7.0), 'neck', rotation=(28, 0, 0))
    rbox(m, 'head', (-5.0, 24.2, -18.2), (5.0, 31.6, -5.8), teal, r=1.0)
    rbox(m, 'head', (-3.9, 25.8, -24.8), (3.9, 30.2, -17.2), teal_d, r=0.8)
    cbox(m, 'head', (-2.4, 29.2, -23.5), (2.4, 31.0, -14.0), teal)
    # Ojos luminosos + cejas acorazadas
    cmirror(m, 'head', (4.4, 27.6, -17.2), (5.6, 29.8, -14.0), eye_c)
    cmirror(m, 'head', (3.8, 29.8, -18.0), (5.8, 31.4, -13.2), teal_d, rotation=(0, 0, -12), origin=(4.8, 30.5, -15.5))
    # Mandibula inferior abierta + colmillos
    cbox(m, 'head', (-3.4, 22.4, -23.5), (3.4, 24.8, -10.5), belly, rotation=(12, 0, 0), origin=(0, 24.2, -11.5))
    for z in (-23.8, -21.2, -18.8):
        cmirror(m, 'head', (2.3, 24.0, z), (3.3, 26.2, z + 1.1), tooth)
    # Aletas laterales tipo branquia/cresta en 2 pares por lado + cresta craneal
    cmirror(m, 'head', (3.6, 29.5, -11.0), (6.6, 36.2, -2.5), fin, rotation=(-28, -12, 22), origin=(4.8, 30.5, -8.0))
    cmirror(m, 'head', (4.4, 25.5, -12.0), (7.8, 30.0, -5.0), fin, rotation=(-16, -24, 14), origin=(5.0, 27.5, -9.5))
    cbox(m, 'head', (-0.8, 31.0, -14.0), (0.8, 36.0, -5.5), fin, rotation=(-24, 0, 0), origin=(0, 31.5, -10.0))

    # Cuerpo principal + 4 segmentos en curva S con vientre segmentado y aletas dorsales serradas
    idle_ch = {'body': {'position': (0, wave(0.8, 0.45), 0)},
               'neck': {'rotation': (wave(5, 0.45), wave(6, 0.35), 0)},
               'head': {'rotation': (wave(-4, 0.45), wave(5, 0.35, 30), 0)}}
    swim_ch = {'body': {'position': (0, wave(1.4, 1.0), 0), 'rotation': (0, wave(8, 1.0), 0)},
               'neck': {'rotation': (wave(8, 1.0), wave(14, 1.0), 0)},
               'head': {'rotation': (wave(-6, 1.0), wave(-10, 1.0), 0)}}
    enroscar_ch = {
        'body': {'rotation': kf((0, 0, 0, 0), (0.42, 0, 48, 0), (0.70, 0, -32, 0), (1.00, 0, -12, 0), (1.35, 0, 0, 0)),
                 'position': kf((0, 0, 0, 0), (0.42, 0, 3.0, 2.0), (0.70, 0, -1.0, -6.5), (1.35, 0, 0, 0))},
        'neck': {'rotation': kf((0, 0, 0, 0), (0.42, 26, -24, 0), (0.70, -44, 18, 0), (1.35, 0, 0, 0))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.42, 18, 0, 0), (0.70, -24, 0, 0), (1.35, 0, 0, 0))},
    }
    parent = 'body'
    rbox(m, 'body', (-4.9, 10.0, -7.2), (4.9, 18.6, 5.2), teal, r=1.0)
    cbox(m, 'body', (-3.5, 9.2, -6.2), (3.5, 11.4, 4.2), belly)
    cmirror(m, 'body', (4.4, 11.5, -4.5), (10.2, 13.8, 3.0), fin, rotation=(0, -24, 16), origin=(5.0, 12.5, -2.0))
    for z in (-5.0, 0.0):
        cbox(m, 'body', (-0.8, 18.0, z), (0.8, 23.0, z + 3.6), fin, rotation=(-18, 0, 0), origin=(0, 18.5, z + 1.8))

    seg_specs = [
        (5, 16, 8, 4.5, 7.8, 16),
        (16, 26, 6, 3.7, 6.6, -22),
        (26, 35, 7, 2.7, 5.2, 18),
        (35, 44, 8, 1.6, 3.8, -12),
    ]
    for idx, (z0, z1, y0, hw, hh, yrest) in enumerate(seg_specs):
        bn = f'seg_{idx}'
        m.bone(bn, (0, y0 + hh / 2, z0), parent, rotation=(0, yrest, 0))
        rbox(m, bn, (-hw, y0, z0 - 0.5), (hw, y0 + hh, z1 + 0.5), teal, r=min(0.9, hw * 0.25))
        cbox(m, bn, (-hw * 0.72, y0 - 0.7, z0 + 0.5), (hw * 0.72, y0 + 1.5, z1 - 0.5), belly)
        for sub in (0.28, 0.72):
            sz = z0 + (z1 - z0) * sub
            cbox(m, bn, (-0.7, y0 + hh - 0.5, sz - 1.6), (0.7, y0 + hh + 3.6 - idx * 0.4, sz + 1.6), fin,
                 rotation=(-22, 0, 0), origin=(0, y0 + hh, sz))
        if idx == 3:
            # Gran aleta caudal en abanico
            cbox(m, bn, (-0.7, y0 - 2.0, z1 - 1.5), (0.7, y0 + hh + 5.5, z1 + 8.5), fin, rotation=(-10, 0, 0), origin=(0, y0 + 2, z1))
        idle_ch[bn] = {'rotation': (0, wave(10 + idx * 3, 0.5, idx * 60), 0)}
        swim_ch[bn] = {'rotation': (0, wave(22 + idx * 4, 1.1, idx * 65), 0)}
        enroscar_ch[bn] = {'rotation': kf((0, 0, 0, 0), (0.42, 0, 44 + idx * 8, 0), (0.70, 0, -28 - idx * 5, 0), (1.35, 0, 0, 0))}
        parent = bn

    m.anim('idle', 2.4, idle_ch)
    _add_swim_and_walk(m, 1.0, swim_ch)
    m.anim('attack', 0.85, {
        'body': {'position': kf((0, 0, 0, 0), (0.30, 0, 1.0, 2.5), (0.50, 0, -0.5, -5.5), (0.85, 0, 0, 0))},
        'neck': {'rotation': kf((0, 0, 0, 0), (0.30, 24, 0, 0), (0.50, -38, 0, 0), (0.85, 0, 0, 0))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.30, -14, 0, 0), (0.50, 22, 0, 0), (0.85, 0, 0, 0))},
    }, loop='once')
    m.anim('hurt', 0.40, {
        'neck': {'rotation': kf((0, 0, 0, 0), (0.14, 24, -14, 0), (0.40, 0, 0, 0))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.14, -12, 16, 0), (0.40, 0, 0, 0))},
    }, loop='once')
    m.anim('spawn', 1.35, {
        'body': {'position': kf((0, 0, -26, 0), (0.70, 0, 5.0, 0), (1.35, 0, 0, 0))},
        'neck': {'rotation': kf((0, -34, 0, 0), (0.75, 22, 0, 0), (1.35, 0, 0, 0))},
        'head': {'rotation': kf((0, 20, 0, 0), (0.75, -16, 0, 0), (1.35, 0, 0, 0))},
    }, loop='once')
    m.anim('enroscar', 1.35, enroscar_ch, loop='once')
    m.anim('death', 0.90, {'death_root': {'rotation': kf((0, 0, 0, 0), (0.90, 0, 0, 90)),
                                          'position': kf((0, 0, 0, 0), (0.90, 0, 8, 0))}}, loop='once')
    return m


# ==============================================================================
# 5. MEDUSA TORMENTA (~115+ cubos, campana organica abovedada translucida + 8 rayos + brazos orales)
# ==============================================================================
def medusa_tormenta():
    m = PixelModel('astral_medusa_tormenta', hitbox=((-12, 4, -12), (12, 38, 12)))
    bell_outer = p_jelly_bell('#da85ff', '#8b30e6', '#4a1296', '#7ef2ff', alpha=215)
    bell_top = p_jelly_bell('#f4c4ff', '#aa4cff', '#5c18b8', '#ffffff', alpha=230)
    core_star = p_glow('#ffffff', '#ffffff', '#c870ff')
    rim_c = p_glow('#c85aff', '#ffe4ff', '#6a18b8')
    bolt = p_glow('#c968ff', '#ffffff', '#6a18d6')
    bolt_c = p_glow('#60e8ff', '#ffffff', '#3e28c4')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 26, 0), 'death_root')

    # Campana organica abovedada en 5 anillos concentricos suaves (NO una caja cuadrada!)
    rbox(m, 'body', (-10.8, 25.0, -10.8), (10.8, 31.2, 10.8), bell_outer, r=2.6)
    rbox(m, 'body', (-9.4, 30.0, -9.4), (9.4, 34.8, 9.4), bell_outer, r=2.2)
    rbox(m, 'body', (-7.2, 34.0, -7.2), (7.2, 37.8, 7.2), bell_top, r=1.8)
    rbox(m, 'body', (-4.4, 37.2, -4.4), (4.4, 39.4, 4.4), bell_top, r=1.0)
    # Nucleo brillante de estrella de tormenta visible en el centro y cima
    cbox(m, 'body', (-3.2, 27.5, -3.2), (3.2, 34.5, 3.2), core_star)
    cbox(m, 'body', (-1.2, 37.8, -5.2), (1.2, 39.8, 5.2), core_star)
    cbox(m, 'body', (-5.2, 37.8, -1.2), (5.2, 39.8, 1.2), core_star)
    # Borde festoneado ondulado alrededor de la campana (12 lobulos perimetrales!)
    for i in range(12):
        ang = i * 30
        rad = math.radians(ang)
        lx = math.cos(rad) * 10.6
        lz = math.sin(rad) * 10.6
        ly = 23.4 + (0.8 if i % 2 == 0 else 0.0)
        cbox(m, 'body', (lx - 2.2, ly, lz - 2.2), (lx + 2.2, ly + 2.6, lz + 2.2),
             rim_c if i % 2 == 0 else bell_outer, rotation=(0, -ang, 0), origin=(lx, ly + 1.2, lz))
    # 4 brazos orales centrales ondulados bajo el nucleo
    for i in range(4):
        ang = i * 90 + 45
        ox = math.cos(math.radians(ang)) * 2.6
        oz = math.sin(math.radians(ang)) * 2.6
        cbox(m, 'body', (ox - 1.2, 16.0, oz - 1.2), (ox + 1.2, 25.0, oz + 1.2), rim_c,
             rotation=(8, 0, -8), origin=(ox, 25.0, oz))
        cbox(m, 'body', (ox - 0.9, 10.0, oz - 0.9), (ox + 0.9, 17.0, oz + 0.9), bolt_c,
             rotation=(-10, 0, 10), origin=(ox, 16.5, oz))

    # 8 tentaculos de rayo largos en 4 tramos zigzag ondulados
    idle_ch = {'body': {'position': (0, wave(2.5, 0.5), 0),
                        'scale': ('1+math.sin(q.anim_time*180)*0.06', '1-math.sin(q.anim_time*180)*0.06', '1+math.sin(q.anim_time*180)*0.06')}}
    swim_ch = {'body': {'position': (0, wave(3.5, 0.9), 0),
                        'scale': ('1+math.sin(q.anim_time*320)*0.1', '1-math.sin(q.anim_time*320)*0.1', '1+math.sin(q.anim_time*320)*0.1')}}
    atk_ch = {'body': {'scale': kf((0, 1, 1, 1), (0.30, 1.22, 0.84, 1.22), (0.50, 0.88, 1.18, 0.88), (0.85, 1, 1, 1)),
                       'position': kf((0, 0, 0, 0), (0.30, 0, 2.5, 2.0), (0.50, 0, -1.0, -4.5), (0.85, 0, 0, 0))}}
    hurt_ch = {'body': {'scale': kf((0, 1, 1, 1), (0.14, 0.82, 1.16, 0.82), (0.40, 1, 1, 1)),
                        'position': kf((0, 0, 0, 0), (0.14, 0, 2.5, 3.0), (0.40, 0, 0, 0))}}
    spawn_ch = {'body': {'position': kf((0, 0, 26, 0), (0.75, 0, -2.0, 0), (1.20, 0, 0, 0)),
                         'scale': kf((0, 0.4, 0.4, 0.4), (0.75, 1.16, 0.88, 1.16), (1.20, 1, 1, 1))}}
    # Pulso (1.25s / 25t, impacto t12 / 0.60s): comprime campana absorbiendo rayos y estalla en anillo
    pulso_ch = {'body': {'scale': kf((0, 1, 1, 1), (0.40, 1.30, 0.72, 1.30), (0.60, 0.86, 1.28, 0.86), (0.88, 1.14, 0.92, 1.14), (1.25, 1, 1, 1)),
                         'position': kf((0, 0, 0, 0), (0.40, 0, -2.0, 0), (0.60, 0, 6.0, 0), (1.25, 0, 0, 0))}}
    for i in range(8):
        ang = i * 45
        r_ring = 7.4 if i % 2 == 0 else 5.2
        tx = math.cos(math.radians(ang)) * r_ring
        tz = math.sin(math.radians(ang)) * r_ring
        bn = f'rayo_{i}'
        m.bone(bn, (tx, 23.5, tz), 'body')
        pnt = bolt if i % 2 == 0 else bolt_c
        s1 = 1 if i % 2 == 0 else -1
        cbox(m, bn, (tx - 1.0, 17.5, tz - 1.0), (tx + 1.0, 24.0, tz + 1.0), pnt, rotation=(12 * s1, 0, 14 * s1), origin=(tx, 23.5, tz))
        cbox(m, bn, (tx - 0.9, 11.5, tz - 0.9), (tx + 0.9, 18.2, tz + 0.9), pnt, rotation=(-16 * s1, 0, -14 * s1), origin=(tx, 17.8, tz))
        cbox(m, bn, (tx - 0.8, 5.5, tz - 0.8), (tx + 0.8, 12.2, tz + 0.8), pnt, rotation=(14 * s1, 0, 12 * s1), origin=(tx, 11.8, tz))
        cbox(m, bn, (tx - 0.6, 1.0, tz - 0.6), (tx + 0.6, 6.2, tz + 0.6), core_star, rotation=(-10 * s1, 0, -8 * s1), origin=(tx, 5.8, tz))
        ph = i * 45
        cx_out = math.cos(math.radians(ang))
        cz_out = math.sin(math.radians(ang))
        idle_ch[bn] = {'rotation': (wave(12, 0.6, ph), 0, wave(10, 0.6, ph + 90))}
        swim_ch[bn] = {'rotation': (wave(24, 1.1, ph), 0, wave(18, 1.1, ph + 90))}
        atk_ch[bn] = {'rotation': kf((0, 0, 0, 0), (0.30, -32, 0, 22 * s1), (0.50, 38, 0, -18 * s1), (0.85, 0, 0, 0))}
        hurt_ch[bn] = {'rotation': kf((0, 0, 0, 0), (0.14, 24 * cz_out, 0, -24 * cx_out), (0.40, 0, 0, 0))}
        spawn_ch[bn] = {'rotation': kf((0, -25 * cz_out, 0, 25 * cx_out), (0.75, 30 * cz_out, 0, -30 * cx_out), (1.20, 0, 0, 0))}
        pulso_ch[bn] = {'rotation': kf((0, 0, 0, 0), (0.40, 28 * cz_out, 0, -28 * cx_out),
                                       (0.60, -56 * cz_out, 0, 56 * cx_out), (0.95, -24 * cz_out, 0, 24 * cx_out), (1.25, 0, 0, 0))}

    m.anim('idle', 2.0, idle_ch)
    _add_swim_and_walk(m, 1.1, swim_ch)
    m.anim('attack', 0.85, atk_ch, loop='once')
    m.anim('hurt', 0.40, hurt_ch, loop='once')
    m.anim('spawn', 1.20, spawn_ch, loop='once')
    m.anim('pulso', 1.25, pulso_ch, loop='once')
    m.anim('death', 0.90, {'death_root': {'scale': kf((0, 1, 1, 1), (0.90, 1.2, 0.2, 1.2)),
                                          'position': kf((0, 0, 0, 0), (0.90, 0, -12, 0))}}, loop='once')
    return m


# ==============================================================================
# 6. AHOGADO ANCESTRAL (3ra vuelta: corona de coral ramificada, piel verde-azulada degradada,
#    ropa rasgada, algas colgando, percebes/conchas, tridente detallado con punta cian)
# ==============================================================================
def p_drowned_skin(top='#4ecbc0', mid='#248784', bot='#0e434b', hi='#8af2e8', rib='#155961'):
    """Piel de ahogado verde-azulada con degradado organico, manchas marinas y sombras de costillas."""
    def fn(f):
        p_grad(top, mid, bot, hi=hi, rim='#07252b', jitter=0.018, seed='drw')(f)
        if f.face in SIDES and f.w >= 5 and f.h >= 6:
            # Sutiles vetas marinas/costillas oscuras y manchas de piel gastada
            rng = random.Random(f'drws/{f.cube["from"]}/{f.face}')
            for y in range(2, f.h - 2, 3):
                if f.face == 'north' and f.w >= 8:
                    for x in range(1, f.w - 1):
                        if x != f.w // 2 and rng.random() < 0.72:
                            f.set(x, y, shade(rib, FK[f.face]))
            for _ in range(max(1, (f.w * f.h) // 26)):
                bx, by = rng.randint(1, f.w - 2), rng.randint(1, f.h - 2)
                c_b = '#63d9cc' if rng.random() < 0.45 else '#17545c'
                f.set(bx, by, shade(c_b, FK[f.face]))
    return fn


def ahogado_ancestral():
    m = PixelModel('astral_ahogado_ancestral', hitbox=((-9, 0, -7), (9, 36, 7)))
    skin = p_drowned_skin('#50cfc2', '#268987', '#0f444d', hi='#8df5ea', rib='#13525b')
    skin_d = p_grad('#349e96', '#1b6366', '#0b2e36', hi='#64d4cb', rim='#061b21')
    robe = p_grad('#5a4b6e', '#382d4a', '#1b1426', hi='#816f9c', rim='#100b17', jitter=0.018)
    robe_d = p_grad('#413752', '#261f33', '#120e1a', hi='#615478', rim='#09070e', jitter=0.018)
    strap = p_grad('#705a46', '#4a3a2c', '#261d16', hi='#997e64', rim='#17110d')
    armor = p_prismarine_clean('#47a89f', '#276d6d', '#123b3e', moss='#4fa83c')
    armor_d = p_grad('#3a6168', '#223c42', '#102024', hi='#5c8d96')
    kelp = p_grad('#6bc449', '#3f8a2e', '#1c4a17', hi='#9cf075', rim='#112e0e')
    kelp_d = p_grad('#4c9e35', '#2c6920', '#143811', hi='#78cc5c')
    coral_p = p_grad('#ff92b8', '#e3487f', '#871a44', hi='#ffcbe0')
    coral_v = p_grad('#ca7eff', '#8738cc', '#491578', hi='#ecc2ff')
    coral_o = p_grad('#ffb06e', '#e36a2d', '#8c3110', hi='#ffd8b0')
    crown = p_grad('#f5eed6', '#cfc4a2', '#82775b', hi='#ffffff', rim='#574e38')
    barnacle = p_grad('#e6dec8', '#b5aa8e', '#6e6652', hi='#fff9eb')
    shell_p = p_grad('#ffd6e4', '#d98ca8', '#8a4661', hi='#ffffff')
    bronze = p_grad('#d4ab62', '#997132', '#523813', hi='#ffe29c')
    cyan = p_glow('#48f8ff', '#edffff', '#0e92ba')
    cyan_hot = p_glow('#ffffff', '#ffffff', '#4af4ff')
    socket = p_grad('#142429', '#091217', '#04080a')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 13, 0), 'death_root')

    # --- Torso guerrero ancestral (ligeramente encorvado, correas cruzadas, percebes, algas y ropa rasgada)
    rbox(m, 'body', (-5.8, 13.0, -3.5), (5.8, 27.6, 3.5), skin, r=0.7)
    # Pecho superior con placas de coral/prismarina y correas cruzadas en X con medallon cian
    for step in range(5):
        sx = -4.2 + step * 2.1
        sy = 25.4 - step * 2.1
        cbox(m, 'body', (sx - 0.9, sy - 0.9, -4.1), (sx + 0.9, sy + 0.9, -3.1), strap)
        cbox(m, 'body', (-sx - 0.9, sy - 0.9, -4.1), (-sx + 0.9, sy + 0.9, -3.1), strap)
    cbox(m, 'body', (-2.1, 19.8, -4.4), (2.1, 23.6, -3.3), bronze)
    cbox(m, 'body', (-1.3, 20.6, -4.7), (1.3, 22.8, -3.6), cyan)
    # Percebes y concha incrustados en pecho y espalda
    cbox(m, 'body', (-4.6, 22.2, -4.3), (-3.0, 23.8, -3.2), barnacle)
    cbox(m, 'body', (3.0, 17.6, -4.2), (4.6, 19.2, -3.2), barnacle)
    cbox(m, 'body', (-3.8, 20.5, 3.2), (-1.4, 22.8, 4.4), shell_p, rotation=(10, 0, -14), origin=(-2.6, 21.6, 3.8))
    cbox(m, 'body', (2.0, 22.0, 3.2), (3.8, 23.8, 4.3), barnacle)

    # Cinturon marino + tunica/faldilla rasgada en multiples tiras asimetricas (estilo bestiario-marino.png)
    cbox(m, 'body', (-6.3, 12.2, -4.0), (6.3, 16.0, 4.0), strap)
    cbox(m, 'body', (-2.0, 12.0, -4.5), (2.0, 15.8, -3.5), bronze)
    cbox(m, 'body', (-1.0, 12.9, -4.7), (1.0, 14.9, -3.9), cyan)
    # Panos rasgados delanteros (desiguales y con capas!)
    cbox(m, 'body', (-3.4, 5.2, -4.2), (3.4, 12.6, -3.1), robe, rotation=(-4, 0, 0), origin=(0, 12.4, -3.6))
    cbox(m, 'body', (-2.2, 3.0, -4.1), (0.8, 6.4, -3.2), robe_d, rotation=(-6, 0, -4), origin=(-0.7, 6.0, -3.6))
    cbox(m, 'body', (1.2, 4.2, -4.1), (3.0, 7.6, -3.2), robe_d, rotation=(-5, 0, 6), origin=(2.1, 7.2, -3.6))
    # Tiras laterales rasgadas y capa trasera desgarrada con algas
    cmirror(m, 'body', (3.6, 6.2, -3.6), (6.2, 12.8, 3.6), robe_d, rotation=(0, 0, -8), origin=(4.8, 12.6, 0))
    cmirror(m, 'body', (4.4, 3.6, -2.0), (6.4, 7.4, 1.8), robe, rotation=(0, 0, -12), origin=(5.4, 7.0, 0))
    cbox(m, 'body', (-4.8, 5.4, 3.1), (4.8, 13.0, 4.2), robe, rotation=(10, 0, 0), origin=(0, 12.6, 3.6))
    cbox(m, 'body', (-3.6, 2.8, 3.5), (-1.2, 6.4, 4.5), robe_d, rotation=(14, 0, 0), origin=(-2.4, 6.0, 4.0))
    cbox(m, 'body', (0.8, 3.6, 3.5), (3.8, 6.8, 4.5), robe_d, rotation=(12, 0, 0), origin=(2.3, 6.4, 4.0))

    # --- Hombreras asimetricas con corales ramificados vibrantes, conchas, percebes y algas cayendo!
    rmirror(m, 'body', (5.0, 23.0, -4.4), (10.2, 28.8, 4.4), armor, r=0.7)
    cmirror(m, 'body', (5.8, 22.0, -4.7), (9.6, 24.0, 4.7), armor_d)
    # Coral rosa ramificado abundante en hombro izquierdo y derecho (asimetrico!)
    cbox(m, 'body', (6.4, 28.2, -2.2), (8.6, 33.8, 0.2), coral_p, rotation=(-10, 0, -14), origin=(7.5, 28.5, -1.0))
    cbox(m, 'body', (8.2, 27.8, -0.4), (11.0, 32.4, 2.0), coral_p, rotation=(12, 0, -28), origin=(9.2, 28.2, 0.8))
    cbox(m, 'body', (5.6, 28.2, 1.0), (7.8, 31.8, 3.2), coral_v, rotation=(18, 0, -8), origin=(6.7, 28.5, 2.0))
    cbox(m, 'body', (-8.8, 28.2, -1.6), (-6.4, 33.2, 0.8), coral_p, rotation=(-8, 0, 16), origin=(-7.6, 28.5, -0.4))
    cbox(m, 'body', (-10.8, 27.6, 0.2), (-8.2, 31.6, 2.4), coral_o, rotation=(14, 0, 28), origin=(-9.2, 28.0, 1.2))
    cbox(m, 'body', (-7.4, 27.8, -3.4), (-5.2, 30.2, -1.2), shell_p, rotation=(-16, 0, 12), origin=(-6.3, 28.6, -2.2))
    # Percebes en hombreras
    cmirror(m, 'body', (8.6, 24.4, -4.9), (10.2, 26.2, -3.6), barnacle)
    cmirror(m, 'body', (9.2, 25.6, 1.0), (10.8, 27.4, 2.8), barnacle)
    # Cortina de algas largas colgando por hombros, pecho y espalda
    for kx, ky0, ky1, kz, pnt in (
        (6.6, 13.0, 25.5, 3.6, kelp), (-7.8, 14.5, 26.0, 3.6, kelp),
        (-3.2, 13.5, 26.5, 3.7, kelp_d), (1.2, 11.5, 25.0, 3.7, kelp),
        (5.6, 15.5, 24.0, -4.4, kelp_d), (-6.4, 17.0, 25.2, -4.3, kelp),
    ):
        cbox(m, 'body', (kx - 0.8, ky0, kz - 0.6), (kx + 0.8, ky1, kz + 0.6), pnt)
        cbox(m, 'body', (kx - 0.6, ky0 - 3.2, kz - 0.5), (kx + 0.6, ky0 + 0.5, kz + 0.5), kelp_d,
             rotation=(8 if kz > 0 else -8, 0, 0), origin=(kx, ky0, kz))

    # --- Cabeza de ahogado ancestral: ojos cian luminosos en cuencas, algas y CORONA DE CORAL esculpida
    m.bone('head', (0, 27.4, 0), 'body')
    rbox(m, 'head', (-4.8, 27.0, -4.8), (4.8, 36.4, 4.8), skin, r=0.7)
    # Cuencas oculares profundas + ojos cian brillantes con nucleo blanco
    cbox(m, 'head', (-4.3, 30.6, -5.2), (4.3, 33.4, -4.3), socket)
    cmirror(m, 'head', (1.1, 31.1, -5.5), (3.7, 32.9, -4.7), cyan)
    cmirror(m, 'head', (1.8, 31.6, -5.7), (2.9, 32.4, -5.0), cyan_hot)
    # Cejas hundidas de coral/piel oscura + boca abierta ahogada con brillo tenues
    cbox(m, 'head', (-4.6, 33.2, -5.4), (4.6, 34.4, -4.2), skin_d)
    cbox(m, 'head', (-2.4, 28.0, -5.2), (2.4, 29.8, -4.4), socket)
    cbox(m, 'head', (-1.4, 28.4, -5.3), (1.4, 29.2, -4.6), cyan)
    # Mechones de algas colgando desde las sienes y barbilla (en vez de un ladrillo plano)
    cmirror(m, 'head', (3.8, 24.2, -4.6), (5.2, 32.0, -2.6), kelp)
    cbox(m, 'head', (-1.8, 24.4, -5.1), (-0.4, 27.8, -4.1), kelp_d)
    cbox(m, 'head', (0.6, 25.0, -5.1), (2.0, 27.8, -4.1), kelp)

    # Corona / tocado de coral antiguo de hueso marino (7 puntas organicas irregulares + ramas + gema!)
    cbox(m, 'head', (-5.5, 34.8, -5.5), (5.5, 37.4, 5.5), crown)
    cbox(m, 'head', (-5.8, 35.4, -5.8), (5.8, 36.6, 5.8), barnacle)
    for x, z, h, rz, rx in (
        (-5.0, -4.4, 4.6, 16, -10),
        (-2.6, -4.8, 5.8, 8, -14),
        (0.0, -5.0, 7.2, 0, -12),
        (2.6, -4.8, 5.6, -8, -14),
        (5.0, -4.4, 4.4, -16, -10),
        (-4.8, 1.8, 4.8, 18, 12),
        (4.8, 1.8, 5.0, -18, 12),
        (0.0, 4.4, 4.6, 0, 18),
    ):
        cbox(m, 'head', (x - 0.85, 36.8, z - 0.85), (x + 0.85, 36.8 + h, z + 0.85), crown,
             rotation=(rx, 0, rz), origin=(x, 37.0, z))
        # Pequeno brote lateral en las puntas altas de coral
        if h >= 5.5:
            cbox(m, 'head', (x + 0.4, 36.8 + h * 0.55, z - 0.55), (x + 1.8, 36.8 + h * 0.88, z + 0.55), crown,
                 rotation=(rx, 0, rz - 28), origin=(x + 0.6, 36.8 + h * 0.6, z))
    cbox(m, 'head', (-1.2, 35.6, -6.1), (1.2, 38.0, -5.1), cyan)
    cbox(m, 'head', (-0.6, 36.2, -6.3), (0.6, 37.4, -5.4), cyan_hot)
    cmirror(m, 'head', (4.6, 36.0, -1.6), (7.0, 40.2, 1.6), coral_p, rotation=(0, 0, -22), origin=(5.2, 36.8, 0))

    # --- Brazo derecho + TRIDENTE ANCESTRAL DETALLADO CON PUNTA CIAN Y ALGAS COLGANDO
    m.bone('arm_r', (7.8, 25.2, 0), 'body', rotation=(24, 0, 12))
    rbox(m, 'arm_r', (5.4, 13.0, -2.5), (10.0, 26.2, 2.5), skin, r=0.6)
    cbox(m, 'arm_r', (5.0, 14.4, -2.9), (10.4, 19.0, 2.9), armor)   # brazal de prismarina
    cbox(m, 'arm_r', (5.2, 18.2, -3.1), (10.2, 19.6, 3.1), bronze)
    cbox(m, 'arm_r', (9.2, 19.8, -1.2), (10.8, 21.8, 0.8), barnacle)
    # Asta tallada del tridente firmemente sujeta en la mano + anillos de bronce + cortina de algas colgando
    cbox(m, 'arm_r', (6.4, 12.2, -4.4), (9.8, 15.2, -1.2), skin_d)   # puno agarrando el asta
    cbox(m, 'arm_r', (8.4, -1.5, -5.0), (10.2, 36.8, -3.2), armor_d)
    cbox(m, 'arm_r', (8.0, 11.5, -5.4), (10.6, 13.8, -2.8), bronze)  # anilla de empunadura
    cbox(m, 'arm_r', (8.0, 29.0, -5.4), (10.6, 31.2, -2.8), bronze)  # cuello del tridente
    cbox(m, 'arm_r', (8.6, -3.5, -4.8), (10.0, -1.0, -3.4), bronze)  # regaton inferior
    # Algas largas colgando del asta del tridente (como bestiario-marino.png!)
    cbox(m, 'arm_r', (7.6, 18.0, -5.6), (9.4, 31.0, -2.6), kelp)
    cbox(m, 'arm_r', (9.6, 13.5, -5.4), (11.2, 27.5, -3.0), kelp_d, rotation=(0, 0, -6), origin=(10.2, 27.0, -4.2))
    cbox(m, 'arm_r', (6.6, 21.5, -5.2), (8.0, 29.5, -3.6), kelp, rotation=(0, 0, 8), origin=(7.4, 29.0, -4.2))
    # Cruceta ornamentada de bronce + nucleo cian + 3 puas cristalinas afiladas!
    cbox(m, 'arm_r', (3.4, 35.6, -5.3), (15.2, 38.4, -2.9), bronze)
    cbox(m, 'arm_r', (4.2, 36.2, -5.5), (14.4, 38.0, -2.7), cyan)
    cbox(m, 'arm_r', (7.8, 34.2, -5.7), (10.8, 39.2, -2.5), bronze)
    cbox(m, 'arm_r', (8.4, 35.4, -6.0), (10.2, 38.2, -2.2), cyan_hot)
    # Pua central larga con doble filo cristalino
    cbox(m, 'arm_r', (8.1, 38.0, -5.2), (10.5, 46.8, -3.0), cyan)
    cbox(m, 'arm_r', (8.6, 46.2, -4.8), (10.0, 50.2, -3.4), cyan_hot)
    cbox(m, 'arm_r', (7.2, 41.2, -4.9), (11.4, 43.2, -3.3), cyan)  # barba central
    # 2 puas laterales curvas con barbas y puntas brillantes
    for sx_p, px0 in ((-1, 3.4), (1, 13.4)):
        cbox(m, 'arm_r', (px0, 37.8, -5.1), (px0 + 1.8, 45.2, -3.1), cyan,
             rotation=(0, 0, -8 * sx_p), origin=(px0 + 0.9, 38.0, -4.1))
        cbox(m, 'arm_r', (px0 + 0.3, 44.6, -4.8), (px0 + 1.5, 47.6, -3.4), cyan_hot,
             rotation=(0, 0, -12 * sx_p), origin=(px0 + 0.9, 44.8, -4.1))
        cbox(m, 'arm_r', (px0 + (0.8 if sx_p > 0 else -1.0), 40.6, -4.8),
             (px0 + (2.6 if sx_p > 0 else 0.8), 42.2, -3.4), cyan)

    # --- Brazo izquierdo (pose de guerrero marino, brazal, coral, percebes y garras)
    m.bone('arm_l', (-7.8, 25.2, 0), 'body', rotation=(14, 0, -12))
    rbox(m, 'arm_l', (-10.0, 13.0, -2.5), (-5.4, 26.2, 2.5), skin, r=0.6)
    cbox(m, 'arm_l', (-10.4, 14.4, -2.9), (-5.0, 19.0, 2.9), armor)
    cbox(m, 'arm_l', (-10.2, 18.2, -3.1), (-5.2, 19.6, 3.1), bronze)
    cbox(m, 'arm_l', (-11.2, 18.0, -1.6), (-9.2, 22.8, 1.4), coral_p, rotation=(0, 0, 18), origin=(-9.8, 19.0, 0))
    cbox(m, 'arm_l', (-11.0, 12.2, 0.2), (-9.2, 17.5, 1.8), kelp)
    cbox(m, 'arm_l', (-10.6, 15.2, -3.2), (-8.8, 17.0, -1.6), barnacle)
    # Dedos con garras en la mano izquierda
    for dz in (-1.8, 0.0, 1.8):
        cbox(m, 'arm_l', (-8.8, 10.6, dz - 0.6), (-6.4, 13.4, dz + 0.6), skin_d)

    # --- Piernas con grebas marinas, vendas rasgadas, conchas y percebes
    for bn, lx, is_r in (('leg_r', 3.0, True), ('leg_l', -3.0, False)):
        m.bone(bn, (lx, 13, 0), 'body')
        rbox(m, bn, (lx - 2.4, 0.0, -2.6), (lx + 2.4, 13.6, 2.6), skin, r=0.5)
        cbox(m, bn, (lx - 2.8, 1.4, -3.0), (lx + 2.8, 6.8, 3.0), armor_d)
        cbox(m, bn, (lx - 2.9, 6.2, -3.2), (lx + 2.9, 7.6, 3.2), strap)
        cbox(m, bn, (lx - 2.8, 0.0, -3.5), (lx + 2.8, 2.2, 2.8), armor)
        if is_r:
            cbox(m, bn, (lx + 1.8, 3.2, -3.2), (lx + 3.4, 5.0, -1.6), barnacle)
            cbox(m, bn, (lx + 1.6, 8.2, -2.8), (lx + 3.4, 10.2, -1.0), shell_p)
        else:
            cbox(m, bn, (lx - 3.4, 4.4, -2.8), (lx - 1.8, 6.2, -1.2), barnacle)
            cbox(m, bn, (lx - 3.4, 2.2, 0.6), (lx - 1.8, 7.2, 2.2), kelp_d)

    m.anim('idle', 2.8, {
        'body': {'position': (0, wave(0.6, 0.36), 0), 'rotation': (wave(1.5, 0.36), 0, wave(1.5, 0.25))},
        'head': {'rotation': (wave(3, 0.36), wave(7, 0.25), 0)},
        'arm_r': {'rotation': (wave(4.5, 0.36), 0, wave(2, 0.36))},
        'arm_l': {'rotation': (wave(-4.5, 0.36), 0, wave(-2, 0.36))},
    })
    _add_swim_and_walk(m, 1.0, {
        'leg_l': {'rotation': (wave(28, 1.0), 0, 0)},
        'leg_r': {'rotation': (wave(-28, 1.0), 0, 0)},
        'arm_l': {'rotation': (wave(22, 1.0), 0, 0)},
        'arm_r': {'rotation': (wave(-14, 1.0), 0, 0)},
        'body': {'position': (0, bob(1.1, 1.0), 0), 'rotation': (-5, wave(5, 1.0), 0)},
        'head': {'rotation': (4, wave(-4, 1.0), 0)},
    })
    m.anim('attack', 0.85, {
        'arm_r': {'rotation': kf((0, 0, 0, 0), (0.30, 118, 0, 12), (0.50, 18, 0, -14), (0.85, 0, 0, 0))},
        'arm_l': {'rotation': kf((0, 0, 0, 0), (0.30, -20, 0, -14), (0.50, 38, 0, -6), (0.85, 0, 0, 0))},
        'body': {'rotation': kf((0, 0, 0, 0), (0.30, 12, -16, 0), (0.50, -16, 16, 0), (0.85, 0, 0, 0)),
                 'position': kf((0, 0, 0, 0), (0.30, 0, 0.8, 1.5), (0.50, 0, -1.0, -3.0), (0.85, 0, 0, 0))},
    }, loop='once')
    m.anim('hurt', 0.40, {
        'body': {'rotation': kf((0, 0, 0, 0), (0.12, 12, 10, 0), (0.40, 0, 0, 0)),
                 'position': kf((0, 0, 0, 0), (0.12, 0, -0.8, 2.5), (0.40, 0, 0, 0))},
        'arm_l': {'rotation': kf((0, 0, 0, 0), (0.12, 36, 0, 16), (0.40, 0, 0, 0))},
    }, loop='once')
    m.anim('spawn', 1.30, {
        'body': {'position': kf((0, 0, -22, 0), (0.70, 0, 2.0, 0), (1.30, 0, 0, 0)),
                 'rotation': kf((0, -22, 0, 0), (0.80, 12, 0, 0), (1.30, 0, 0, 0))},
        'arm_r': {'rotation': kf((0, 70, 0, 20), (0.85, 118, 0, 18), (1.30, 0, 0, 0))},
        'head': {'rotation': kf((0, -20, 0, 0), (0.85, 16, 0, 0), (1.30, 0, 0, 0))},
    }, loop='once')
    # Tridente (1.15s / 23t, impacto t11 / 0.55s): carga de lanzamiento y estocada/tiro de tridente
    m.anim('tridente', 1.15, {
        'arm_r': {'rotation': kf((0, 0, 0, 0), (0.35, 152, -16, 22), (0.44, 162, -18, 24), (0.55, 58, 12, -12), (0.76, 46, 8, -8), (1.15, 0, 0, 0))},
        'arm_l': {'rotation': kf((0, 0, 0, 0), (0.35, 76, 12, -16), (0.55, -24, -10, -24), (1.15, 0, 0, 0))},
        'body': {'rotation': kf((0, 0, 0, 0), (0.35, 12, -26, 0), (0.55, -18, 24, 0), (0.76, -10, 12, 0), (1.15, 0, 0, 0)),
                 'position': kf((0, 0, 0, 0), (0.35, 0, 1.0, 2.5), (0.55, 0, -1.2, -4.5), (1.15, 0, 0, 0))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.35, 6, 18, 0), (0.55, -8, -16, 0), (1.15, 0, 0, 0))},
        'leg_r': {'rotation': kf((0, 0, 0, 0), (0.35, 18, 0, 0), (0.55, -24, 0, 0), (1.15, 0, 0, 0))},
        'leg_l': {'rotation': kf((0, 0, 0, 0), (0.35, -14, 0, 0), (0.55, 22, 0, 0), (1.15, 0, 0, 0))},
    }, loop='once')
    m.anim('death', 0.90, {'death_root': {'rotation': kf((0, 0, 0, 0), (0.90, 0, 0, 90)),
                                          'position': kf((0, 0, 0, 0), (0.90, 0, 4, 0))}}, loop='once')
    return m


# ==============================================================================
# 7. TIBURON ASTRAL (~105+ cubos, cuerpo hidrodinamico, boca dentada, branquias, aletas y constelaciones limpias)
# ==============================================================================
def tiburon_astral():
    m = PixelModel('astral_tiburon_astral', hitbox=((-12, 2, -24), (12, 20, 28)))
    body_c = p_constellation_clean('#233c82', '#13214f', '#09102b', '#a4f4ff', '#4aa8ff', draw_stars=True)
    body_s = p_grad('#26428c', '#152557', '#0b1330', hi='#5280d4')
    belly = p_grad('#f0f6ff', '#d0def2', '#94a9c7', hi='#ffffff')
    fin_c = p_constellation_clean('#2d4fa6', '#182d6b', '#0d1940', '#b8f8ff', '#58bcff', draw_stars=True)
    fin_edge = p_glow('#60e8ff', '#ebffff', '#1a7ec4')
    eye_c = p_glow('#5cf4ff', '#ffffff', '#1088b8')
    gill = p_grad('#0a122e', '#060a1c', '#03050f')
    tooth = p_grad('#ffffff', '#eaf2fc', '#b8c8dc')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 11, 0), 'death_root')

    # Torso hidrodinamico esculpido con vientre blanco limpio y hendiduras branquiales
    rbox(m, 'body', (-7.6, 6.8, -14.5), (7.6, 17.8, 10.5), body_c, r=2.0)
    rbox(m, 'body', (-6.0, 4.6, -12.5), (6.0, 8.6, 9.5), belly, r=1.0)
    # 3 hendiduras branquiales esculpidas por lado
    for z in (-11.5, -9.2, -6.9):
        cmirror(m, 'body', (7.2, 9.2, z), (8.0, 13.6, z + 0.9), gill)
    # Hocico afilado de tiburon en 3 tramos + cresta nasal + ojos luminosos con ceja feroz
    rbox(m, 'body', (-6.2, 9.4, -24.5), (6.2, 16.4, -13.0), body_s, r=1.4)
    rbox(m, 'body', (-4.6, 10.6, -30.5), (4.6, 15.0, -23.5), body_s, r=1.0)
    cbox(m, 'body', (-2.8, 11.4, -33.5), (2.8, 13.8, -29.8), body_s)
    cmirror(m, 'body', (5.4, 12.2, -22.0), (6.8, 14.4, -18.8), eye_c)
    cmirror(m, 'body', (4.8, 14.2, -22.8), (6.9, 15.4, -18.2), body_s, rotation=(0, 0, -14), origin=(5.8, 14.6, -20.5))
    # Dientes superiores triangulares visibles bajo el hocico
    for x in (-3.6, -2.0, -0.4, 1.2, 2.8):
        cbox(m, 'body', (x, 8.8, -26.5), (x + 0.9, 10.4, -25.4), tooth)
    for z in (-25.0, -22.2, -19.4):
        cmirror(m, 'body', (3.8, 8.6, z), (4.8, 10.2, z + 1.0), tooth)

    # Mandibula articulada con hilera de dientes inferiores (X negativo abre hacia abajo)
    m.bone('jaw', (0, 8.5, -14.0), 'body', rotation=(-8, 0, 0))
    rbox(m, 'jaw', (-4.8, 5.8, -25.0), (4.8, 8.8, -13.0), belly, r=0.7)
    for x in (-3.2, -1.6, 0.0, 1.6, 3.2):
        cbox(m, 'jaw', (x - 0.4, 8.4, -24.6), (x + 0.4, 9.8, -23.6), tooth)
    for z in (-23.2, -20.6, -18.0):
        cmirror(m, 'jaw', (3.4, 8.4, z), (4.3, 9.6, z + 0.9), tooth)

    # Aleta dorsal alta esculpida en 3 tramos con borde brillante astral
    cbox(m, 'body', (-1.2, 17.0, -4.5), (1.2, 23.5, 5.5), fin_c, rotation=(-18, 0, 0), origin=(0, 17.5, 0))
    cbox(m, 'body', (-0.9, 22.5, -1.5), (0.9, 27.8, 6.2), fin_c, rotation=(-26, 0, 0), origin=(0, 23.0, 2.0))
    cbox(m, 'body', (-0.6, 26.5, 1.5), (0.6, 29.8, 6.6), fin_edge, rotation=(-32, 0, 0), origin=(0, 27.0, 3.5))
    # Aletas pectorales amplias en 2 tramos + aletas pelvicas
    cmirror(m, 'body', (6.8, 6.6, -10.0), (16.5, 9.2, 1.5), fin_c, rotation=(0, -20, 14), origin=(7.5, 8.0, -5.0))
    cmirror(m, 'body', (14.5, 4.8, -5.0), (22.5, 7.2, 3.5), fin_c, rotation=(0, -32, 22), origin=(15.5, 6.2, -1.5))
    cmirror(m, 'body', (19.5, 3.6, -1.5), (23.6, 5.4, 4.0), fin_edge, rotation=(0, -35, 24), origin=(20.5, 4.6, 1.0))
    cmirror(m, 'body', (4.5, 5.4, 4.5), (10.5, 7.2, 10.5), fin_c, rotation=(0, -24, 18), origin=(5.0, 6.4, 7.0))

    # Cola en 2 segmentos hidrodinamicos + aleta dorsal secundaria + aleta caudal semilunar
    m.bone('tail1', (0, 11.2, 10.0), 'body')
    rbox(m, 'tail1', (-5.6, 7.4, 9.5), (5.6, 16.2, 22.5), body_c, r=1.4)
    rbox(m, 'tail1', (-4.2, 5.8, 10.0), (4.2, 8.4, 21.5), belly, r=0.8)
    cbox(m, 'tail1', (-0.8, 15.8, 14.5), (0.8, 19.6, 20.5), fin_c, rotation=(-22, 0, 0), origin=(0, 16.0, 17.0))

    m.bone('tail2', (0, 11.5, 22.0), 'tail1')
    rbox(m, 'tail2', (-3.4, 8.4, 21.5), (3.4, 14.6, 32.5), body_s, r=0.9)
    cbox(m, 'tail2', (-1.8, 9.4, 31.5), (1.8, 13.4, 35.5), body_s)
    # Lobulo superior + inferior de la aleta caudal en media luna
    cbox(m, 'tail2', (-1.0, 12.0, 31.5), (1.0, 21.5, 38.5), fin_c, rotation=(-28, 0, 0), origin=(0, 12.5, 33.0))
    cbox(m, 'tail2', (-0.7, 20.5, 35.5), (0.7, 26.8, 41.0), fin_edge, rotation=(-36, 0, 0), origin=(0, 21.0, 37.5))
    cbox(m, 'tail2', (-0.9, 4.2, 31.5), (0.9, 11.8, 37.5), fin_c, rotation=(28, 0, 0), origin=(0, 11.0, 33.0))
    cbox(m, 'tail2', (-0.6, 0.8, 34.5), (0.6, 5.5, 39.0), fin_edge, rotation=(36, 0, 0), origin=(0, 5.0, 36.0))

    m.anim('idle', 2.2, {
        'body': {'position': (0, wave(1.0, 0.45), 0), 'rotation': (wave(2, 0.45), 0, wave(2, 0.45))},
        'jaw': {'rotation': (wave(4, 0.45), 0, 0)},
        'tail1': {'rotation': (0, wave(11, 0.65), 0)},
        'tail2': {'rotation': (0, wave(18, 0.65, 50), 0)},
    })
    _add_swim_and_walk(m, 0.9, {
        'body': {'position': (0, wave(1.2, 1.1), 0), 'rotation': (0, wave(7, 1.1), wave(4, 1.1))},
        'tail1': {'rotation': (0, wave(22, 1.1, 40), 0)},
        'tail2': {'rotation': (0, wave(30, 1.1, 90), 0)},
    })
    m.anim('attack', 0.80, {
        'body': {'position': kf((0, 0, 0, 0), (0.26, 0, 1.0, 3.5), (0.45, 0, -0.5, -7.5), (0.80, 0, 0, 0)),
                 'rotation': kf((0, 0, 0, 0), (0.26, 8, 8, 0), (0.45, -8, -8, 0), (0.80, 0, 0, 0))},
        'jaw': {'rotation': kf((0, 0, 0, 0), (0.26, -38, 0, 0), (0.45, 8, 0, 0), (0.80, 0, 0, 0))},
        'tail1': {'rotation': kf((0, 0, 0, 0), (0.26, 0, -24, 0), (0.45, 0, 26, 0), (0.80, 0, 0, 0))},
        'tail2': {'rotation': kf((0, 0, 0, 0), (0.26, 0, -32, 0), (0.45, 0, 34, 0), (0.80, 0, 0, 0))},
    }, loop='once')
    m.anim('hurt', 0.40, {
        'body': {'rotation': kf((0, 0, 0, 0), (0.12, 8, -16, 18), (0.40, 0, 0, 0))},
        'tail1': {'rotation': kf((0, 0, 0, 0), (0.14, 0, 28, 0), (0.40, 0, 0, 0))},
    }, loop='once')
    m.anim('spawn', 1.25, {
        'body': {'position': kf((0, 0, -22, 8), (0.65, 0, 5.0, -4), (1.25, 0, 0, 0)),
                 'rotation': kf((0, 28, 0, 0), (0.65, -14, 0, 0), (1.25, 0, 0, 0))},
        'jaw': {'rotation': kf((0, -32, 0, 0), (0.70, -36, 0, 0), (1.25, 0, 0, 0))},
        'tail1': {'rotation': kf((0, 0, 22, 0), (0.65, 0, -24, 0), (1.25, 0, 0, 0))},
    }, loop='once')
    # Mordida (1.05s / 21t, impacto t10 / 0.50s): fauces 52° + embestida + sacudida lateral feroz
    m.anim('mordida', 1.05, {
        'body': {'position': kf((0, 0, 0, 0), (0.30, 0, 2.0, 5.0), (0.50, 0, -1.0, -10.5), (0.74, 0, -0.5, -7.0), (1.05, 0, 0, 0)),
                 'rotation': kf((0, 0, 0, 0), (0.30, 14, 12, 0), (0.50, -6, -16, -12), (0.64, -4, 18, 12), (0.78, -2, -14, -8), (1.05, 0, 0, 0))},
        'jaw': {'rotation': kf((0, 0, 0, 0), (0.30, -46, 0, 0), (0.50, 10, 0, 0), (0.78, 8, 0, 0), (1.05, 0, 0, 0))},
        'tail1': {'rotation': kf((0, 0, 0, 0), (0.30, 0, -30, 0), (0.50, 0, 32, 0), (0.70, 0, -26, 0), (1.05, 0, 0, 0))},
        'tail2': {'rotation': kf((0, 0, 0, 0), (0.30, 0, -38, 0), (0.50, 0, 40, 0), (0.70, 0, -34, 0), (1.05, 0, 0, 0))},
    }, loop='once')
    m.anim('death', 0.90, {'death_root': {'rotation': kf((0, 0, 0, 0), (0.90, 0, 0, 175)),
                                          'position': kf((0, 0, 0, 0), (0.90, 0, 14, 0))},
                           'jaw': {'rotation': kf((0, 0, 0, 0), (0.90, -28, 0, 0))}}, loop='once')
    return m


# ==============================================================================
# 8. SALAMANDRA DE MAGMA (~105+ cubos, placas volcanicas, branquias flameantes, dedos con lava)
# ==============================================================================
def salamandra_magma():
    m = PixelModel('astral_salamandra_magma', hitbox=((-11, 0, -18), (11, 15, 24)))
    rock = p_volcanic_plate('#3e3136', '#241c1f', '#120d0f', '#5e4a52', cracks=1)
    rock_d = p_volcanic_plate('#2e2428', '#1a1417', '#0d090b', '#48383f', cracks=0)
    belly = p_glow('#ff6400', '#ffd84a', '#9c2000')
    fin = p_glow('#ff7800', '#ffea64', '#b82800')
    fin_hi = p_glow('#ffcc28', '#fffce0', '#dc5400')
    eye = p_glow('#ffa200', '#fffad0', '#b83200')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 6.5, 0), 'death_root')

    # Cuerpo anfibio bajo y robusto con vientre de magma brillando bajo placas dorsales
    rbox(m, 'body', (-6.0, 3.6, -11.2), (6.0, 10.6, 11.2), rock, r=1.1)
    cbox(m, 'body', (-4.4, 2.8, -10.0), (4.4, 4.6, 10.0), belly)
    # Placas basalticas escalonadas + franja lateral incandescente
    for z in (-8.0, -3.5, 1.0, 5.5, 9.2):
        cbox(m, 'body', (-4.8, 9.6, z - 1.6), (4.8, 11.4, z + 1.6), rock_d)
        cmirror(m, 'body', (5.4, 5.2, z - 1.0), (6.6, 7.6, z + 1.0), belly)
    # Cresta dorsal de fuego en 5 llamas escalonadas
    for z, h in ((-8.0, 4.2), (-3.5, 6.0), (1.0, 5.6), (5.5, 4.8), (9.2, 3.8)):
        cbox(m, 'body', (-0.9, 10.8, z - 1.8), (0.9, 10.8 + h, z + 1.8), fin, rotation=(-16, 0, 0), origin=(0, 11.0, z))
        cbox(m, 'body', (-0.5, 10.8 + h * 0.55, z - 1.0), (0.5, 11.5 + h, z + 1.0), fin_hi, rotation=(-20, 0, 0), origin=(0, 11.0, z))

    # Cabeza ancha de salamandra con branquias de fuego triples y ojos brillantes
    m.bone('head', (0, 7.0, -11.0), 'body')
    rbox(m, 'head', (-6.2, 3.8, -21.2), (6.2, 10.4, -10.5), rock, r=1.0)
    rbox(m, 'head', (-5.0, 4.0, -26.0), (5.0, 8.8, -20.0), rock_d, r=0.8)
    cbox(m, 'head', (-3.8, 3.4, -24.8), (3.8, 4.8, -13.0), belly)
    cmirror(m, 'head', (4.8, 6.8, -22.8), (6.4, 9.4, -19.5), eye)
    cmirror(m, 'head', (4.4, 9.2, -23.0), (6.5, 10.4, -19.0), rock_d, rotation=(0, 0, -14), origin=(5.4, 9.6, -21.0))
    # 3 branquias de fuego abanicadas por lado (estilo ajolote volcanico!)
    for idx, (y, z, rz, pnt) in enumerate(((8.8, -13.5, 28, fin_hi), (7.2, -13.0, 6, fin), (5.6, -12.5, -16, belly))):
        cmirror(m, 'head', (5.6, y - 1.0, z - 1.0), (10.8 - idx * 0.6, y + 1.2, z + 1.2), pnt,
                rotation=(0, -24, rz), origin=(6.0, y, z))

    # 4 Patas de lagarto con dedos abiertos con puntas de magma
    for bn, lx, lz in (('leg_fl', 7.2, -7.2), ('leg_fr', -7.2, -7.2), ('leg_bl', 7.2, 7.2), ('leg_br', -7.2, 7.2)):
        sx = 1 if lx > 0 else -1
        m.bone(bn, (5.5 * sx, 5.5, lz), 'body')
        rbox(m, bn, (min(5.0 * sx, 10.8 * sx), 3.2, lz - 2.2), (max(5.0 * sx, 10.8 * sx), 7.2, lz + 2.2), rock, r=0.5)
        rbox(m, bn, (min(8.6 * sx, 12.6 * sx), 0.2, lz - 2.4), (max(8.6 * sx, 12.6 * sx), 4.4, lz + 2.4), rock_d, r=0.4)
        # 3 dedos de lava abiertos
        for dz in (-1.6, 0.0, 1.6):
            cbox(m, bn, (min(10.0 * sx, 13.6 * sx), 0.0, lz + dz - 0.5), (max(10.0 * sx, 13.6 * sx), 1.6, lz + dz + 0.5), fin)

    # Cola larga en 2 segmentos con aleta flameante
    m.bone('tail1', (0, 6.5, 11.0), 'body')
    rbox(m, 'tail1', (-4.4, 3.8, 10.5), (4.4, 9.4, 21.5), rock, r=0.9)
    cbox(m, 'tail1', (-2.8, 3.2, 11.5), (2.8, 4.6, 20.5), belly)
    for z in (13.5, 18.0):
        cbox(m, 'tail1', (-0.8, 9.0, z - 1.8), (0.8, 13.8, z + 1.8), fin, rotation=(-18, 0, 0), origin=(0, 9.2, z))
    m.bone('tail2', (0, 6.5, 21.0), 'tail1', rotation=(10, 0, 0))
    rbox(m, 'tail2', (-2.6, 4.6, 20.5), (2.6, 8.6, 30.5), rock_d, r=0.6)
    cbox(m, 'tail2', (-0.7, 8.0, 21.5), (0.7, 13.0, 32.5), fin_hi, rotation=(-14, 0, 0), origin=(0, 8.5, 26.0))
    cbox(m, 'tail2', (-0.5, 5.2, 29.5), (0.5, 10.6, 35.5), fin, rotation=(-8, 0, 0), origin=(0, 7.0, 31.0))

    m.anim('idle', 2.2, {
        'body': {'scale': (1, '1+math.sin(q.anim_time*160)*0.035', 1)},
        'head': {'rotation': (wave(3, 0.45), wave(5, 0.35), 0)},
        'tail1': {'rotation': (0, wave(12, 0.5), 0)},
        'tail2': {'rotation': (0, wave(18, 0.5, 50), 0)},
    })
    _add_swim_and_walk(m, 0.85, {
        'leg_fl': {'rotation': (wave(28, 1.2), 0, 0)},
        'leg_br': {'rotation': (wave(28, 1.2), 0, 0)},
        'leg_fr': {'rotation': (wave(-28, 1.2), 0, 0)},
        'leg_bl': {'rotation': (wave(-28, 1.2), 0, 0)},
        'body': {'rotation': (0, wave(8, 1.2), 0), 'position': (0, bob(0.8, 1.2), 0)},
        'tail1': {'rotation': (0, wave(22, 1.2, 40), 0)},
        'tail2': {'rotation': (0, wave(30, 1.2, 90), 0)},
    })
    m.anim('attack', 0.80, {
        'head': {'rotation': kf((0, 0, 0, 0), (0.25, 20, 0, 0), (0.45, -18, 0, 0), (0.80, 0, 0, 0))},
        'body': {'position': kf((0, 0, 0, 0), (0.25, 0, 1.5, 2.5), (0.45, 0, -0.5, -5.5), (0.80, 0, 0, 0))},
        'tail1': {'rotation': kf((0, 0, 0, 0), (0.25, 0, 16, 0), (0.45, 0, -18, 0), (0.80, 0, 0, 0))},
    }, loop='once')
    m.anim('hurt', 0.40, {
        'body': {'position': kf((0, 0, 0, 0), (0.12, 0, -1.0, 2.5), (0.40, 0, 0, 0)),
                 'rotation': kf((0, 0, 0, 0), (0.12, 10, -10, 0), (0.40, 0, 0, 0))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.12, 18, 12, 0), (0.40, 0, 0, 0))},
    }, loop='once')
    m.anim('spawn', 1.20, {
        'body': {'position': kf((0, 0, -16, 0), (0.45, 0, 8.0, -2), (0.80, 0, -2.0, -2), (1.20, 0, 0, 0)),
                 'rotation': kf((0, 22, 0, 0), (0.45, -12, 0, 0), (0.80, 8, 0, 0), (1.20, 0, 0, 0))},
        'tail1': {'rotation': kf((0, 0, -20, 0), (0.60, 0, 24, 0), (1.20, 0, 0, 0))},
    }, loop='once')
    # Fuego (1.25s / 25t, impacto t12 / 0.60s): inhala inflando pecho y exhala chorro de fuego
    m.anim('fuego', 1.25, {
        'body': {'scale': kf((0, 1, 1, 1), (0.40, 1.22, 1.18, 1.10), (0.60, 0.94, 0.96, 1.10), (0.95, 1.04, 1.04, 1.04), (1.25, 1, 1, 1)),
                 'rotation': kf((0, 0, 0, 0), (0.40, 14, 0, 0), (0.60, -12, 0, 0), (0.95, -8, 0, 0), (1.25, 0, 0, 0)),
                 'position': kf((0, 0, 0, 0), (0.40, 0, 1.5, 2.0), (0.60, 0, 0, -4.5), (1.25, 0, 0, 0))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.40, 28, 0, 0), (0.60, -18, 6, 0), (0.80, -16, -6, 0), (0.98, -14, 4, 0), (1.25, 0, 0, 0))},
        'tail1': {'rotation': kf((0, 0, 0, 0), (0.40, -14, 18, 0), (0.60, 10, -24, 0), (0.95, 8, 20, 0), (1.25, 0, 0, 0))},
    }, loop='once')
    m.anim('death', 0.90, {'death_root': {'rotation': kf((0, 0, 0, 0), (0.90, 0, 0, 175)),
                                          'position': kf((0, 0, 0, 0), (0.90, 0, 8, 0))}}, loop='once')
    return m


# ==============================================================================
# 9. GOLEM DE MAGMA MARINO (~125+ cubos, prismarina esculpida, corales ramificados, algas, nucleo magma)
# ==============================================================================
def golem_magma_marino():
    m = PixelModel('astral_golem_magma_marino', hitbox=((-18, 0, -12), (18, 44, 12)))
    stone = p_prismarine_clean('#4abdb0', '#29837e', '#144c4d', moss='#55a838')
    stone_d = p_grad('#328f88', '#1d5c5c', '#0e3336', hi='#5cd6cc')
    obs = p_volcanic_plate('#342f3e', '#1e1b26', '#0f0d14', '#504960', cracks=1)
    lava = p_glow('#ff6c00', '#ffe868', '#b02400')
    lava_hi = p_glow('#ffc828', '#fffce0', '#d44800')
    kelp = p_grad('#68bd46', '#3f872e', '#1f4d18', hi='#92e66c')
    coral_p = p_grad('#ff92b6', '#e64e82', '#8f1f48', hi='#ffc6da')
    coral_b = p_grad('#74b8ff', '#3a7ce0', '#1c428c', hi='#b8dcff')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 18, 0), 'death_root')

    # Torso ancho de prismarina con cavidad de basalto y nucleo de magma ardiente
    rbox(m, 'body', (-11.4, 20.0, -7.6), (11.4, 37.5, 7.6), stone, r=1.4)
    rbox(m, 'body', (-7.8, 13.8, -5.8), (7.8, 21.2, 5.8), obs, r=1.0)
    # Placa basaltica + nucleo de magma con marco de piedras
    cbox(m, 'body', (-5.0, 23.8, -8.5), (5.0, 33.8, -6.8), obs)
    cbox(m, 'body', (-3.0, 25.6, -9.0), (3.0, 32.0, -7.5), lava)
    cbox(m, 'body', (-1.6, 27.0, -9.3), (1.6, 30.6, -8.2), lava_hi)
    # Grieta inferior de magma hacia el abdomen
    cbox(m, 'body', (-1.5, 19.5, -8.2), (1.5, 25.0, -6.8), lava)
    # Algas colgando desde hombros y pecho + corales en espalda
    cbox(m, 'body', (-7.2, 23.0, -8.6), (-5.2, 35.5, -7.2), kelp)
    cbox(m, 'body', (5.4, 26.0, -8.4), (7.2, 36.0, -7.2), kelp)
    cbox(m, 'body', (-4.2, 22.0, 7.4), (-2.0, 35.0, 8.8), kelp)
    cbox(m, 'body', (2.2, 24.5, 7.4), (4.2, 34.5, 8.8), kelp)
    # Hombreras masivas de prismarina con corales ramificados (rosa + azul) y musgo
    rmirror(m, 'body', (10.0, 30.8, -8.8), (18.2, 40.4, 8.8), stone, r=1.2)
    cmirror(m, 'body', (11.2, 39.6, -6.5), (17.2, 42.2, 6.5), stone_d)
    cmirror(m, 'body', (12.0, 41.2, -3.5), (14.4, 46.8, -1.0), coral_p, rotation=(-12, 0, -14), origin=(13.2, 41.8, -2.2))
    cmirror(m, 'body', (14.6, 41.0, -1.5), (17.2, 45.6, 1.2), coral_p, rotation=(10, 0, -26), origin=(15.6, 41.6, 0.0))
    cmirror(m, 'body', (12.4, 41.0, 2.2), (15.0, 45.2, 4.8), coral_b, rotation=(18, 0, -12), origin=(13.6, 41.5, 3.5))
    cmirror(m, 'body', (16.4, 28.0, -3.5), (18.8, 37.0, -1.5), kelp)

    # Cabeza basaltica con casco de prismarina y ojos de horno
    m.bone('head', (0, 36.5, -2.0), 'body')
    rbox(m, 'head', (-5.8, 35.2, -7.4), (5.8, 43.8, 4.8), obs, r=0.9)
    rbox(m, 'head', (-6.2, 42.2, -7.8), (6.2, 45.4, 5.0), stone, r=0.7)
    cbox(m, 'head', (-5.6, 40.4, -8.2), (5.6, 42.2, -6.8), stone_d)  # visera
    cmirror(m, 'head', (1.5, 38.0, -8.0), (4.6, 40.4, -7.0), lava_hi)
    cbox(m, 'head', (-2.6, 36.2, -7.8), (2.6, 37.4, -7.0), lava)
    cbox(m, 'head', (-1.8, 44.8, -1.5), (1.8, 48.2, 1.5), coral_p)

    # Brazos pesados de prismarina + basalto con punos de lava y dedos de roca
    for bn, sx in (('arm_l', 1), ('arm_r', -1)):
        m.bone(bn, (17.5 * sx, 34.0, 0), 'body', rotation=(0, 0, 14 * sx))
        rbox(m, bn, (min(13.8 * sx, 20.8 * sx), 21.0, -4.6), (max(13.8 * sx, 20.8 * sx), 34.2, 4.6), obs, r=0.8)
        rbox(m, bn, (min(13.0 * sx, 23.6 * sx), 8.2, -6.0), (max(13.0 * sx, 23.6 * sx), 22.4, 6.0), stone, r=1.1)
        # Borde de basalto y nudillos de magma brillante
        cbox(m, bn, (min(14.0 * sx, 22.6 * sx), 18.8, -6.5), (max(14.0 * sx, 22.6 * sx), 21.8, 6.5), stone_d)
        cbox(m, bn, (min(14.8 * sx, 22.0 * sx), 10.0, -6.6), (max(14.8 * sx, 22.0 * sx), 15.2, -5.2), lava)
        cbox(m, bn, (min(16.2 * sx, 20.6 * sx), 11.2, -6.9), (max(16.2 * sx, 20.6 * sx), 14.0, -6.0), lava_hi)
        # Dedos de piedra + coral en el antebrazo
        for z in (-3.8, -0.4, 3.0):
            cbox(m, bn, (min(15.2 * sx, 21.8 * sx), 5.6, z - 1.2), (max(15.2 * sx, 21.8 * sx), 8.6, z + 1.2), obs)
        cbox(m, bn, (min(22.4 * sx, 24.8 * sx), 14.0, -1.5), (max(22.4 * sx, 24.8 * sx), 18.5, 1.5), coral_b)

    # Piernas pilar de prismarina con rodilleras de basalto y musgo
    for bn, lx, ang in (('leg_l', 7.0, 5), ('leg_r', -7.0, -5)):
        m.bone(bn, (lx, 15.0, 0), 'body', rotation=(0, 0, ang))
        rbox(m, bn, (lx - 4.2, 0.4, -5.0), (lx + 4.2, 16.0, 5.0), stone, r=0.8)
        cbox(m, bn, (lx - 4.0, 7.0, -5.8), (lx + 4.0, 10.8, 5.4), obs)
        cbox(m, bn, (lx - 3.0, 8.0, -6.1), (lx + 3.0, 9.6, -5.2), lava)
        cbox(m, bn, (lx - 4.6, 0.0, -6.2), (lx + 4.6, 3.2, 5.2), stone_d)

    m.anim('idle', 2.8, {
        'body': {'scale': (1, '1+math.sin(q.anim_time*128)*0.024', 1), 'position': (0, wave(0.5, 0.35), 0)},
        'head': {'rotation': (wave(3, 0.35), wave(6, 0.25), 0)},
        'arm_l': {'rotation': (wave(4.5, 0.35), 0, wave(2.5, 0.35))},
        'arm_r': {'rotation': (wave(-4.5, 0.35), 0, wave(-2.5, 0.35))},
    })
    _add_swim_and_walk(m, 1.2, {
        'leg_l': {'rotation': (wave(24, 0.83), 0, 0)},
        'leg_r': {'rotation': (wave(-24, 0.83), 0, 0)},
        'arm_l': {'rotation': (wave(-22, 0.83), 0, 0)},
        'arm_r': {'rotation': (wave(22, 0.83), 0, 0)},
        'body': {'position': (0, bob(1.4, 0.83), 0), 'rotation': (-3.5, wave(5, 0.83), wave(3, 0.83))},
    })
    m.anim('attack', 0.90, {
        'arm_r': {'rotation': kf((0, 0, 0, 0), (0.32, 148, 0, -12), (0.50, 28, 0, 16), (0.90, 0, 0, 0))},
        'arm_l': {'rotation': kf((0, 0, 0, 0), (0.32, -18, 0, 12), (0.50, 38, 0, -6), (0.90, 0, 0, 0))},
        'body': {'rotation': kf((0, 0, 0, 0), (0.32, 10, 18, 0), (0.50, -16, -20, 0), (0.90, 0, 0, 0)),
                 'position': kf((0, 0, 0, 0), (0.32, 0, 1.0, 1.5), (0.50, 0, -1.6, -3.0), (0.90, 0, 0, 0))},
    }, loop='once')
    m.anim('hurt', 0.45, {
        'body': {'rotation': kf((0, 0, 0, 0), (0.14, 12, -8, 0), (0.45, 0, 0, 0)),
                 'position': kf((0, 0, 0, 0), (0.14, 0, -1.0, 2.5), (0.45, 0, 0, 0))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.14, 14, 10, 0), (0.45, 0, 0, 0))},
    }, loop='once')
    m.anim('spawn', 1.40, {
        'body': {'position': kf((0, 0, -28, 0), (0.75, 0, 2.0, 0), (1.10, 0, -1.5, 0), (1.40, 0, 0, 0)),
                 'rotation': kf((0, -20, 0, 0), (0.80, 14, 0, 0), (1.40, 0, 0, 0))},
        'arm_l': {'rotation': kf((0, 45, 0, 10), (0.80, 95, 0, 26), (1.40, 0, 0, 0))},
        'arm_r': {'rotation': kf((0, 45, 0, -10), (0.80, 95, 0, -26), (1.40, 0, 0, 0))},
    }, loop='once')
    # Golpe (1.25s / 25t, impacto t15 / 0.75s): slam pesado con ambos punos de lava al suelo
    m.anim('golpe', 1.25, {
        'arm_l': {'rotation': kf((0, 0, 0, 0), (0.45, 166, 0, 10), (0.60, 176, 0, 12), (0.75, 38, 0, -8), (0.95, 32, 0, -6), (1.25, 0, 0, 0))},
        'arm_r': {'rotation': kf((0, 0, 0, 0), (0.45, 166, 0, -10), (0.60, 176, 0, -12), (0.75, 38, 0, 8), (0.95, 32, 0, 6), (1.25, 0, 0, 0))},
        'body': {'rotation': kf((0, 0, 0, 0), (0.45, 14, 0, 0), (0.75, -28, 0, 0), (0.95, -22, 0, 0), (1.25, 0, 0, 0)),
                 'position': kf((0, 0, 0, 0), (0.45, 0, 2.0, 1.0), (0.75, 0, -4.5, -2.5), (0.95, 0, -3.5, -2.0), (1.25, 0, 0, 0))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.45, 14, 0, 0), (0.75, -18, 0, 0), (1.25, 0, 0, 0))},
    }, loop='once')
    m.anim('death', 1.00, {'death_root': {'rotation': kf((0, 0, 0, 0), (1.00, -88, 0, 0)),
                                          'position': kf((0, 0, 0, 0), (1.00, 0, 4, -10))}}, loop='once')
    return m


# ==============================================================================
# 10. LEVIATAN ASTRAL (LEGENDARIO! ~240+ cubos, dragon marino serpentino cosmico, misma hitbox jugable)
# ==============================================================================
def leviatan_astral():
    """Leviatan Astral legendario: dragon serpentino en S con cabeza de dragon, cuernos dorados, aletas tipo ala y escamas cosmicas."""
    m = PixelModel('astral_leviatan_astral', hitbox=((-19, 4, -34), (19, 46, 38)))
    cosmic = p_constellation_clean('#4a2fa6', '#281966', '#130b38', '#e6c4ff', '#8678ff', draw_stars=True)
    cosmic_s = p_scales_clean('#5d3ec4', '#311f7a', '#170d42', '#9b7dff')
    belly = p_grad('#d4dcff', '#92a0eb', '#535fa8', hi='#ffffff')
    fin_lo = p_grad('#7d48e6', '#4626ad', '#231066', hi='#b48aff')
    fin_hi = p_glow('#4ce4ff', '#e4ffff', '#4432cc')
    gold = p_grad('#fff0a8', '#e6b84c', '#996a1c', hi='#ffffff', rim='#5c3d0c')
    star_v = p_crystal('#ffffff', '#d86eff', '#6816c4', '#ffffff')
    maw_c = p_glow('#40f6ff', '#ebffff', '#0e92b8')
    tooth = p_grad('#ffffff', '#e6f4ff', '#b4ccdf')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 26, -8), 'death_root')

    # --- CABEZA DE DRAGON MARINO COSMICO (cuernos dorados ramificados, bigotes, estrella, colmillos)
    m.bone('head', (0, 30, -16), 'body')
    rbox(m, 'head', (-7.4, 24.2, -30.5), (7.4, 36.6, -13.5), cosmic_s, r=1.4)
    # Hocico largo esculpido con puente nasal dorado y fosas nasales
    rbox(m, 'head', (-5.6, 27.2, -43.5), (5.6, 34.4, -29.0), cosmic_s, r=1.1)
    rbox(m, 'head', (-4.2, 28.0, -47.2), (4.2, 32.6, -42.2), cosmic_s, r=0.7)
    cbox(m, 'head', (-4.8, 34.0, -39.5), (4.8, 36.8, -16.0), gold)   # cresta/diadema dorada dorsal
    cbox(m, 'head', (-3.2, 33.4, -45.0), (3.2, 35.6, -38.5), gold)
    # Estrella cosmica multifacetada en la frente
    cbox(m, 'head', (-2.4, 35.0, -34.0), (2.4, 39.8, -30.0), star_v, rotation=(0, 0, 45), origin=(0, 37.4, -32.0))
    cbox(m, 'head', (-1.2, 36.2, -34.8), (1.2, 38.6, -29.4), p_glow('#ffffff', '#ffffff', '#e496ff'))
    # Cejas draconicas + ojos luminosos violeta-blanco
    cmirror(m, 'head', (4.8, 33.2, -33.0), (7.8, 35.4, -26.5), gold, rotation=(8, 0, -14), origin=(6.2, 34.0, -30.0))
    cmirror(m, 'head', (5.6, 30.6, -32.2), (7.8, 33.4, -27.8), star_v)
    # Bigotes cosmicos largos estilo dragon oriental
    cmirror(m, 'head', (4.8, 28.5, -44.0), (11.5, 29.8, -39.5), fin_hi, rotation=(0, -34, -10), origin=(5.2, 29.0, -43.0))
    cmirror(m, 'head', (9.8, 26.8, -40.5), (15.0, 28.0, -35.5), fin_hi, rotation=(0, -48, -18), origin=(10.5, 27.5, -39.5))

    # Cuernos dorados majestuosos estilizados (astas finas ramificadas estilo dragon oriental)
    for sx in (1, -1):
        cbox(m, 'head', (min(4.6 * sx, 7.0 * sx), 35.0, -22.5), (max(4.6 * sx, 7.0 * sx), 44.5, -18.5), gold,
             rotation=(-38, 0, 16 * sx), origin=(5.8 * sx, 36.0, -20.5))
        cbox(m, 'head', (min(7.2 * sx, 9.4 * sx), 42.0, -16.0), (max(7.2 * sx, 9.4 * sx), 52.5, -12.6), gold,
             rotation=(-48, 0, 22 * sx), origin=(8.3 * sx, 43.0, -14.2))
        cbox(m, 'head', (min(9.6 * sx, 11.4 * sx), 49.0, -9.8), (max(9.6 * sx, 11.4 * sx), 57.5, -7.2), gold,
             rotation=(-56, 0, 26 * sx), origin=(10.5 * sx, 50.0, -8.5))
        # Rama secundaria superior del asta dorada + punta fina luminosa
        cbox(m, 'head', (min(4.8 * sx, 6.6 * sx), 41.0, -19.2), (max(4.8 * sx, 6.6 * sx), 49.5, -16.8), gold,
             rotation=(-14, 0, 8 * sx), origin=(5.7 * sx, 41.5, -18.0))
        cbox(m, 'head', (min(7.6 * sx, 9.2 * sx), 47.0, -13.5), (max(7.6 * sx, 9.2 * sx), 54.5, -11.5), gold,
             rotation=(-22, 0, 12 * sx), origin=(8.4 * sx, 47.5, -12.5))

    # Melena / aletas de mejilla en abanico (degradado violeta -> cian brillante!)
    for dy, dz, rz, w in ((29.5, -21.0, 24, 9.5), (26.0, -20.0, 4, 8.5), (23.0, -19.5, -16, 7.0)):
        cmirror(m, 'head', (6.8, dy - 1.5, dz - 2.5), (6.8 + w, dy + 1.8, dz + 5.5), fin_lo,
                rotation=(0, -32, rz), origin=(7.2, dy, dz))
        cmirror(m, 'head', (6.8 + w * 0.65, dy - 1.2, dz - 1.0), (6.8 + w * 1.25, dy + 1.4, dz + 6.5), fin_hi,
                rotation=(0, -36, rz), origin=(7.2, dy, dz))

    # Mandibula inferior articulada con aliento cian, barba y colmillos (X negativo abre hacia abajo)
    m.bone('jaw', (0, 26.0, -27.5), 'head', rotation=(-12, 0, 0))
    rbox(m, 'jaw', (-4.6, 21.8, -42.5), (4.6, 26.2, -26.5), cosmic_s, r=0.8)
    cbox(m, 'jaw', (-3.4, 25.4, -41.0), (3.4, 27.2, -28.0), maw_c)
    cbox(m, 'jaw', (-2.4, 19.6, -40.5), (2.4, 22.4, -33.0), fin_hi, rotation=(22, 0, 0), origin=(0, 22.0, -37.0))  # barbilla luminosa
    for z in (-42.0, -38.6, -35.2, -32.0):
        cmirror(m, 'jaw', (2.9, 25.8, z), (4.0, 28.4, z + 1.1), tooth)
        cmirror(m, 'head', (3.6, 24.8, z - 0.5), (4.8, 27.8, z + 0.7), tooth)

    # --- CUERPO PRINCIPAL + GRANDES ALETAS TIPO ALA COSMICA + 5 SEGMENTOS ESCAMOSOS EN S
    rbox(m, 'body', (-7.4, 19.8, -15.5), (7.4, 34.2, 2.5), cosmic, r=1.6)
    rbox(m, 'body', (-5.4, 18.2, -14.5), (5.4, 21.6, 1.5), belly, r=0.8)
    # Placas de escamas dorsales + gran aleta dorsal bipartita (base violeta, punta cian luminosa)
    cbox(m, 'body', (-3.2, 33.4, -14.0), (3.2, 35.6, 1.0), cosmic_s)
    cbox(m, 'body', (-1.2, 34.0, -13.0), (1.2, 41.5, 0.5), fin_lo, rotation=(-20, 0, 0), origin=(0, 34.5, -6.5))
    cbox(m, 'body', (-0.8, 40.0, -10.5), (0.8, 46.2, 1.5), fin_hi, rotation=(-26, 0, 0), origin=(0, 40.5, -5.0))
    # GRANDES ALETAS PECTORALES TIPO ALA (3 radios escalonados por lado!)
    for idx, (z_off, span, rz) in enumerate(((-12.0, 17.5, 16), (-7.0, 15.0, 24), (-2.0, 11.5, 32))):
        cmirror(m, 'body', (6.8, 21.0, z_off), (6.8 + span, 23.6, z_off + 5.5), fin_lo,
                rotation=(0, -24 - idx * 6, rz), origin=(7.2, 22.0, z_off + 2.0))
        cmirror(m, 'body', (6.8 + span * 0.65, 20.4, z_off + 1.5), (6.8 + span * 1.25, 22.8, z_off + 6.5), fin_hi,
                rotation=(0, -30 - idx * 6, rz + 4), origin=(7.2, 22.0, z_off + 2.0))

    idle_ch = {
        'body': {'position': (0, wave(2.0, 0.4), 0), 'rotation': (wave(4.5, 0.4), wave(4, 0.25), 0)},
        'head': {'rotation': (wave(4, 0.4, 30), wave(7, 0.3), 0)},
        'jaw': {'rotation': (wave(6, 0.7), 0, 0)},
    }
    swim_ch = {
        'body': {'position': (0, wave(2.6, 0.85), 0), 'rotation': (wave(6, 0.85), wave(11, 0.85), wave(4, 0.85))},
        'head': {'rotation': (wave(-5, 0.85), wave(-11, 0.85), 0)},
        'jaw': {'rotation': (wave(5, 1.7), 0, 0)},
    }
    # Attack (0.95s / 19t, impacto t10 / 0.50s): repliega en S y lanza mordida rapida
    atk_ch = {
        'body': {'position': kf((0, 0, 0, 0), (0.30, 0, 3.5, 5.5), (0.50, 0, -2.0, -10.5), (0.68, 0, -1.0, -5.0), (0.95, 0, 0, 0)),
                 'rotation': kf((0, 0, 0, 0), (0.30, 14, 10, 0), (0.50, -14, -10, 0), (0.95, 0, 0, 0))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.30, 20, -8, 0), (0.50, -14, 8, 0), (0.95, 0, 0, 0))},
        'jaw': {'rotation': kf((0, 0, 0, 0), (0.30, -38, 0, 0), (0.50, 12, 0, 0), (0.95, 0, 0, 0))},
    }
    # Hurt (0.45s / 9t): sacudida brusca de cabeza propagada por el lomo
    hurt_ch = {
        'body': {'rotation': kf((0, 0, 0, 0), (0.14, 12, -16, 10), (0.45, 0, 0, 0)),
                 'position': kf((0, 0, 0, 0), (0.14, 0, 2.0, 4.0), (0.45, 0, 0, 0))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.14, 18, 22, -12), (0.45, 0, 0, 0))},
        'jaw': {'rotation': kf((0, 0, 0, 0), (0.14, -26, 0, 0), (0.45, 0, 0, 0))},
    }
    # Spawn (1.80s / 36t): emerge del abismo arqueado y ruge desplegando la cola
    spawn_ch = {
        'body': {'position': kf((0, 0, -40, 10), (0.75, 0, 11.0, -2), (1.20, 0, 6.0, 0), (1.80, 0, 0, 0)),
                 'rotation': kf((0, 38, 0, 0), (0.75, 22, 0, 0), (1.20, -10, 0, 0), (1.80, 0, 0, 0))},
        'head': {'rotation': kf((0, 24, 0, 0), (0.85, 36, 0, 0), (1.25, 24, 0, 0), (1.80, 0, 0, 0))},
        'jaw': {'rotation': kf((0, -10, 0, 0), (0.85, -48, 0, 0), (1.30, -42, 0, 0), (1.80, 0, 0, 0))},
    }
    # Rugido astral (1.50s / 30t, impacto t12 / 0.60s): alza cuello cosmico y ruge a 58°
    rugido_ch = {
        'body': {'rotation': kf((0, 0, 0, 0), (0.35, 18, 0, 0), (0.60, 24, 0, 0), (1.10, 20, 0, 0), (1.50, 0, 0, 0)),
                 'position': kf((0, 0, 0, 0), (0.35, 0, 7.0, 2.0), (0.60, 0, 9.5, 2.0), (1.10, 0, 8.0, 2.0), (1.50, 0, 0, 0))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.35, 32, 0, 0), (0.60, 42, 3, 0), (0.85, 40, -3, 0), (1.10, 36, 0, 0), (1.50, 0, 0, 0))},
        'jaw': {'rotation': kf((0, 0, 0, 0), (0.35, -36, 0, 0), (0.60, -46, 0, 0), (1.10, -44, 0, 0), (1.50, 0, 0, 0))},
    }
    # Mordida (1.10s / 22t, impacto t11 / 0.55s): mordida abisal gigante con embestida y sacudida
    mordida_ch = {
        'body': {'position': kf((0, 0, 0, 0), (0.36, 0, 5.5, 9.0), (0.55, 0, -3.0, -15.0), (0.76, 0, -1.5, -10.0), (1.10, 0, 0, 0)),
                 'rotation': kf((0, 0, 0, 0), (0.36, 22, 0, 0), (0.55, -18, -14, -8), (0.72, -12, 16, 8), (1.10, 0, 0, 0))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.36, 28, 0, 0), (0.55, -16, -12, 0), (0.72, -12, 14, 0), (1.10, 0, 0, 0))},
        'jaw': {'rotation': kf((0, 0, 0, 0), (0.36, -50, 0, 0), (0.55, 14, 0, 0), (0.80, 12, 0, 0), (1.10, 0, 0, 0))},
    }
    # Coletazo (1.20s / 24t, impacto t13 / 0.65s): enrolla los 5 segmentos y azota 180° en barrido
    coletazo_ch = {
        'body': {'rotation': kf((0, 0, 0, 0), (0.42, 0, 52, 12), (0.65, 0, -110, -16), (0.90, 0, -75, -8), (1.20, 0, 0, 0)),
                 'position': kf((0, 0, 0, 0), (0.42, 4, 2.0, 2.0), (0.65, -6, 0, -4.0), (1.20, 0, 0, 0))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.42, 8, -32, 0), (0.65, -6, 48, 0), (1.20, 0, 0, 0))},
    }
    # Torbellino (1.50s / 30t, impacto t14 / 0.70s): espiral cosmica girando 720° en remolino
    torbellino_ch = {
        'death_root': {'rotation': kf((0, 0, 0, 0), (0.30, 0, -35, 0), (0.70, 0, 360, 0), (1.15, 0, 720, 0), (1.50, 0, 720, 0)),
                       'position': kf((0, 0, 0, 0), (0.30, 0, -4, 0), (0.70, 0, 14, 0), (1.15, 0, 8, 0), (1.50, 0, 0, 0))},
        'body': {'rotation': kf((0, 0, 0, 0), (0.40, 14, 0, 20), (0.70, 18, 0, 28), (1.15, 10, 0, 16), (1.50, 0, 0, 0))},
        'jaw': {'rotation': kf((0, 0, 0, 0), (0.40, -34, 0, 0), (1.15, -34, 0, 0), (1.50, 0, 0, 0))},
    }
    # Enrage (1.65s / 33t, impacto t16 / 0.80s): fase 2 furia abisal en espiral draconica
    enrage_ch = {
        'body': {'position': kf((0, 0, 0, 0), (0.40, 0, -8.0, 4.0), (0.80, 0, 16.0, -2.0), (1.25, 0, 14.0, -2.0), (1.65, 0, 0, 0)),
                 'rotation': kf((0, 0, 0, 0), (0.40, -18, 0, 0), (0.80, 30, 0, 0), (1.25, 26, 0, 0), (1.65, 0, 0, 0)),
                 'scale': kf((0, 1, 1, 1), (0.80, 1.12, 1.12, 1.12), (1.25, 1.08, 1.08, 1.08), (1.65, 1, 1, 1))},
        'head': {'rotation': kf((0, 0, 0, 0), (0.40, -24, 0, 0), (0.80, 46, 0, 0), (1.25, 42, 0, 0), (1.65, 0, 0, 0))},
        'jaw': {'rotation': kf((0, 0, 0, 0), (0.40, -14, 0, 0), (0.80, -52, 0, 0), (1.25, -48, 0, 0), (1.65, 0, 0, 0))},
    }
    seg_defs = [
        ('seg1', 2, 18, 20, 6.8, 12.8, 10.5, 22),
        ('seg2', 18, 34, 16, 6.0, 11.4, 9.8, -28),
        ('seg3', 34, 49, 14, 5.0, 9.8, 8.8, -20),
        ('seg4', 49, 63, 17, 3.8, 8.0, 7.6, 24),
        ('seg5', 63, 77, 20, 2.4, 5.6, 6.4, 18),
    ]
    parent = 'body'
    for idx, (bn, z0, z1, y0, hw, hh, fh, yaw_rest) in enumerate(seg_defs):
        m.bone(bn, (0, y0 + hh / 2, z0), parent, rotation=(0, yaw_rest, 0))
        rbox(m, bn, (-hw, y0, z0 - 0.8), (hw, y0 + hh, z1 + 0.8), cosmic, r=min(1.4, hw * 0.28))
        rbox(m, bn, (-hw * 0.74, y0 - 1.2, z0 + 0.6), (hw * 0.74, y0 + 2.0, z1 - 0.6), belly, r=0.5)
        # Escamas acorazadas dorsales + aletas dorsales en 2 capas degradadas (violeta -> cian!)
        cbox(m, bn, (-hw * 0.55, y0 + hh - 0.6, z0 + 1.2), (hw * 0.55, y0 + hh + 1.4, z1 - 1.2), cosmic_s)
        for sub in (0.30, 0.72):
            sz = z0 + (z1 - z0) * sub
            cbox(m, bn, (-1.0, y0 + hh, sz - 2.6), (1.0, y0 + hh + fh * 0.65, sz + 2.6), fin_lo,
                 rotation=(-22, 0, 0), origin=(0, y0 + hh, sz))
            cbox(m, bn, (-0.7, y0 + hh + fh * 0.45, sz - 1.8), (0.7, y0 + hh + fh, sz + 2.2), fin_hi,
                 rotation=(-28, 0, 0), origin=(0, y0 + hh + fh * 0.5, sz))
        # Aletas pelvicas/laterales en seg2 y seg3
        if idx in (1, 2):
            sp = 9.0 if idx == 1 else 6.8
            cmirror(m, bn, (hw - 0.5, y0 + 1.5, z0 + 3.0), (hw + sp, y0 + 3.8, z1 - 2.0), fin_hi,
                    rotation=(0, -28, 18), origin=(hw, y0 + 2.5, (z0 + z1) / 2))
        if idx == 4:
            # Gran aleta caudal cosmica en 3 radios desplegados
            cbox(m, bn, (-0.9, y0 - 3.0, z1 - 2.0), (0.9, y0 + hh + 8.0, z1 + 10.0), fin_lo, rotation=(-14, 0, 0), origin=(0, y0 + 2, z1))
            cbox(m, bn, (-0.6, y0 + 2.0, z1 + 4.0), (0.6, y0 + hh + 12.0, z1 + 16.5), fin_hi, rotation=(-22, 0, 0), origin=(0, y0 + 4, z1 + 5))
            cbox(m, bn, (-0.6, y0 - 7.0, z1 + 3.0), (0.6, y0 + 3.0, z1 + 14.0), fin_hi, rotation=(20, 0, 0), origin=(0, y0 + 1, z1 + 4))
        sgn = 1 if idx % 2 == 0 else -1
        idle_ch[bn] = {'rotation': (0, wave(9 + idx * 2, 0.45, idx * 55), 0)}
        swim_ch[bn] = {'rotation': (0, wave(19 + idx * 3, 0.9, idx * 60), 0)}
        atk_ch[bn] = {'rotation': kf((0, 0, 0, 0), (0.30, 0, 20 * sgn, 0), (0.50, 0, -14 * sgn, 0), (0.95, 0, 0, 0))}
        hurt_ch[bn] = {'rotation': kf((0, 0, 0, 0), (0.16, 0, 22 * sgn, 0), (0.45, 0, 0, 0))}
        spawn_ch[bn] = {'rotation': kf((0, 14, 20 * sgn, 0), (0.85, -10, -18 * sgn, 0), (1.80, 0, 0, 0))}
        rugido_ch[bn] = {'rotation': kf((0, 0, 0, 0), (0.60, 14, 14 * sgn, 0), (1.10, 12, -12 * sgn, 0), (1.50, 0, 0, 0))}
        mordida_ch[bn] = {'rotation': kf((0, 0, 0, 0), (0.36, 12, 26 * sgn, 0), (0.55, -10, -18 * sgn, 0), (1.10, 0, 0, 0))}
        coletazo_ch[bn] = {'rotation': kf((0, 0, 0, 0), (0.42, 0, 34 + idx * 7, 0), (0.65, 0, -42 - idx * 8, 0), (0.95, 0, -20, 0), (1.20, 0, 0, 0))}
        torbellino_ch[bn] = {'rotation': kf((0, 0, 0, 0), (0.40, 8, 42 + idx * 6, 0), (1.15, 8, 42 + idx * 6, 0), (1.50, 0, 0, 0))}
        enrage_ch[bn] = {'rotation': kf((0, 0, 0, 0), (0.40, 16, 22 * sgn, 0), (0.80, -18, -32 * sgn, 0), (1.10, -14, 30 * sgn, 0), (1.65, 0, 0, 0))}
        parent = bn

    m.anim('idle', 2.6, idle_ch)
    _add_swim_and_walk(m, 1.15, swim_ch)
    m.anim('attack', 0.95, atk_ch, loop='once')
    m.anim('hurt', 0.45, hurt_ch, loop='once')
    m.anim('spawn', 1.80, spawn_ch, loop='once')
    m.anim('rugido_astral', 1.50, rugido_ch, loop='once')
    m.anim('mordida', 1.10, mordida_ch, loop='once')
    m.anim('coletazo', 1.20, coletazo_ch, loop='once')
    m.anim('torbellino', 1.50, torbellino_ch, loop='once')
    m.anim('enrage', 1.65, enrage_ch, loop='once')
    m.anim('death', 1.30, {'death_root': {'rotation': kf((0, 0, 0, 0), (0.45, 18, 0, 45), (1.30, 0, 0, 170)),
                                          'position': kf((0, 0, 0, 0), (0.45, 0, 8, 0), (1.30, 0, 18, 0))},
                           'jaw': {'rotation': kf((0, 0, 0, 0), (1.30, -34, 0, 0))}}, loop='once')
    return m


# ==============================================================================
# 11. TENTACULO ERRANTE (E5 Pesca — criatura normal faltante, nivel 2da vuelta!)
# ==============================================================================
def tentaculo_errante():
    """Tentaculo Errante abisal: tallo sinuoso en S con ventosas bioluminiscentes, ojo abisal y zarcillos."""
    m = PixelModel('astral_tentaculo_errante', hitbox=((-10, 0, -10), (10, 38, 10)))
    flesh = p_biolum_clean('#66349e', '#3c1b69', '#1a0a33', '#42f4ff')
    flesh_d = p_grad('#4a2278', '#2a114a', '#120624', hi='#7d4ab8')
    belly = p_grad('#965ad6', '#6733a3', '#36165e', hi='#ca9cff')
    plate = p_grad('#31244d', '#1c1330', '#0c0817', hi='#574285')
    sucker = p_glow('#40f4ff', '#ebffff', '#0e8cb2')
    lure = p_glow('#ff5ce0', '#fff0ff', '#991480')
    barnacle = p_grad('#e0d8c0', '#aca288', '#68604d', hi='#fff9eb')
    kelp = p_grad('#5bb542', '#347826', '#174012', hi='#8ee068')

    m.bone('death_root', (0, 0, 0))
    m.bone('body', (0, 6, 0), 'death_root')

    # Base musculosa enroscada + 6 zarcillos serpenteantes de apoyo + percebes/algas
    rbox(m, 'body', (-7.8, 0.0, -7.8), (7.8, 6.4, 7.8), flesh_d, r=1.5)
    rbox(m, 'body', (-6.0, 5.2, -5.0), (6.0, 10.6, 6.8), flesh, r=1.2)
    # 6 zarcillos basales serpenteando hacia afuera con puntas alzadas y ventosas cian
    for ang in (25, 85, 145, 205, 265, 325):
        rad = math.radians(ang)
        dx, dz = math.cos(rad), math.sin(rad)
        for step, (r_dist, y0, h, w) in enumerate(((7.6, 0.0, 4.4, 2.2), (11.8, 0.2, 3.6, 1.7), (15.4, 1.4, 3.2, 1.2))):
            tx, tz = dx * r_dist, dz * r_dist
            cbox(m, 'body', (tx - w, y0, tz - w), (tx + w, y0 + h, tz + w), flesh if step < 2 else flesh_d,
                 rotation=(14 * dz if step == 2 else 0, -ang, -14 * dx if step == 2 else 0), origin=(tx, y0 + h / 2, tz))
            if step == 1:
                cbox(m, 'body', (tx - 0.8, y0 + h - 0.2, tz - 0.8), (tx + 0.8, y0 + h + 1.0, tz + 0.8), sucker)
    # Percebes y algas en la base abisal
    cbox(m, 'body', (5.4, 3.2, -4.2), (7.6, 5.6, -2.0), barnacle)
    cbox(m, 'body', (-7.4, 2.4, 2.2), (-5.2, 4.8, 4.4), barnacle)
    cbox(m, 'body', (-6.8, 4.8, -2.2), (-5.0, 10.4, -0.4), kelp)
    cbox(m, 'body', (5.2, 4.4, 1.4), (7.0, 9.8, 3.2), kelp)

    # Tramo 1: tallo inferior grueso arqueado atras (+Z) con ventosas cian al frente y placas dorsales
    m.bone('seg1', (0, 9.8, 1.5), 'body', rotation=(-28, 0, -8))
    rbox(m, 'seg1', (-4.8, 9.0, -2.4), (4.8, 21.0, 6.8), flesh, r=1.1)
    cbox(m, 'seg1', (-3.2, 9.8, -3.1), (3.2, 20.4, -1.6), belly)
    for y in (11.6, 15.2, 18.8):
        cmirror(m, 'seg1', (0.9, y - 0.8, -3.8), (2.7, y + 0.8, -2.4), sucker)
        cbox(m, 'seg1', (-2.4, y - 0.8, 6.0), (2.4, y + 1.4, 7.8), plate)
    cmirror(m, 'seg1', (4.2, 11.8, 0.5), (7.4, 18.4, 4.4), flesh_d, rotation=(0, -22, 14), origin=(4.6, 15.0, 2.4))

    # Tramo 2: gran curva en S hacia adelante (-Z) con OJO ABISAL luminoso, aletas y espinas dorsales
    m.bone('seg2', (0, 20.4, 3.2), 'seg1', rotation=(38, 0, 12))
    rbox(m, 'seg2', (-4.2, 19.6, -2.0), (4.2, 31.2, 6.4), flesh, r=1.0)
    cbox(m, 'seg2', (-2.8, 20.4, -2.7), (2.8, 30.2, -1.2), belly)
    # Ojo abisal frontal en cuenca carnosa acorazada (punto focal dramatico!)
    cbox(m, 'seg2', (-3.4, 23.0, -3.3), (3.4, 28.4, -1.8), plate)
    cbox(m, 'seg2', (-2.4, 23.8, -3.7), (2.4, 27.6, -2.4), lure)
    cbox(m, 'seg2', (-1.0, 24.4, -4.0), (1.0, 26.8, -2.8), p_glow('#ffffff', '#ffffff', '#ff70ea'))
    cmirror(m, 'seg2', (1.0, 20.6, -3.3), (2.4, 22.0, -2.1), sucker)
    cmirror(m, 'seg2', (1.0, 28.8, -3.3), (2.4, 30.2, -2.1), sucker)
    for y in (22.0, 25.5, 29.0):
        cbox(m, 'seg2', (-1.6, y - 0.6, 5.6), (1.6, y + 1.6, 8.8), plate, rotation=(-22, 0, 0), origin=(0, y, 6.2))
    cmirror(m, 'seg2', (3.6, 22.0, 0.8), (8.2, 28.2, 4.4), sucker, rotation=(0, -28, 22), origin=(4.0, 25.0, 2.2))

    # Tramo 3: cuello superior fuertemente arqueado hacia el frente (-Z) como latigo de kraken!
    m.bone('seg3', (0, 30.4, 1.4), 'seg2', rotation=(44, 0, -10))
    rbox(m, 'seg3', (-3.0, 29.8, -2.4), (3.0, 39.2, 4.0), flesh, r=0.8)
    cbox(m, 'seg3', (-2.0, 30.4, -3.0), (2.0, 38.6, -1.8), belly)
    for y in (32.0, 35.8):
        cmirror(m, 'seg3', (0.6, y - 0.7, -3.6), (1.9, y + 0.7, -2.5), sucker)
        cbox(m, 'seg3', (-1.1, y - 0.5, 3.4), (1.1, y + 1.5, 6.4), plate, rotation=(-26, 0, 0), origin=(0, y, 4.0))
    cmirror(m, 'seg3', (2.6, 32.5, -1.0), (7.2, 34.4, 1.4), lure, rotation=(0, -32, -16), origin=(3.0, 33.4, 0.2))

    # Punta latigo enrollada hacia adelante con puas bioluminiscentes y farolillo senuelo colgante
    m.bone('tip', (0, 38.6, 0.4), 'seg3', rotation=(52, 0, 8))
    rbox(m, 'tip', (-2.0, 38.0, -1.8), (2.0, 44.8, 2.4), flesh_d, r=0.5)
    cbox(m, 'tip', (-1.2, 44.0, -1.2), (1.2, 48.6, 1.4), lure)
    cbox(m, 'tip', (-0.7, 47.8, -0.8), (0.7, 50.8, 0.9), p_glow('#ffffff', '#ffffff', '#60f4ff'))
    cmirror(m, 'tip', (1.4, 41.2, -1.0), (3.8, 44.6, 1.0), sucker, rotation=(0, 0, -32), origin=(1.8, 42.0, 0.0))
    cbox(m, 'tip', (-0.9, 41.8, -4.0), (0.9, 44.2, -1.2), sucker, rotation=(28, 0, 0), origin=(0, 42.8, -1.6))

    idle_ch = {
        'seg1': {'rotation': (wave(6, 0.45), wave(8, 0.35), wave(6, 0.45, 45))},
        'seg2': {'rotation': (wave(8, 0.45, 55), wave(10, 0.35, 55), wave(8, 0.45, 100))},
        'seg3': {'rotation': (wave(10, 0.45, 110), 0, wave(10, 0.45, 155))},
        'tip': {'rotation': (wave(14, 0.55, 165), 0, wave(12, 0.55, 210))},
    }
    swim_ch = {
        'body': {'position': (0, wave(1.4, 0.9), 0), 'rotation': (0, wave(10, 0.9), 0)},
        'seg1': {'rotation': (wave(14, 1.0), wave(14, 1.0), wave(12, 1.0, 45))},
        'seg2': {'rotation': (wave(18, 1.0, 60), wave(16, 1.0, 60), wave(14, 1.0, 105))},
        'seg3': {'rotation': (wave(22, 1.0, 120), 0, wave(16, 1.0, 165))},
        'tip': {'rotation': (wave(26, 1.0, 180), 0, wave(20, 1.0, 225))},
    }
    atk_ch = {
        'seg1': {'rotation': kf((0, 0, 0, 0), (0.30, 26, 0, 0), (0.50, -34, 0, 0), (0.85, 0, 0, 0))},
        'seg2': {'rotation': kf((0, 0, 0, 0), (0.30, 30, 0, 0), (0.50, -28, 0, 0), (0.85, 0, 0, 0))},
        'seg3': {'rotation': kf((0, 0, 0, 0), (0.30, 34, 0, 0), (0.50, -26, 0, 0), (0.85, 0, 0, 0))},
        'tip': {'rotation': kf((0, 0, 0, 0), (0.30, 32, 0, 0), (0.50, -30, 0, 0), (0.85, 0, 0, 0))},
    }
    hurt_ch = {
        'seg1': {'rotation': kf((0, 0, 0, 0), (0.14, 24, -14, 10), (0.40, 0, 0, 0))},
        'seg2': {'rotation': kf((0, 0, 0, 0), (0.14, 22, 16, -12), (0.40, 0, 0, 0))},
        'tip': {'rotation': kf((0, 0, 0, 0), (0.14, 28, 0, 18), (0.40, 0, 0, 0))},
    }
    spawn_ch = {
        'body': {'position': kf((0, 0, -26, 0), (0.70, 0, 2.0, 0), (1.30, 0, 0, 0))},
        'seg1': {'rotation': kf((0, 35, 0, 0), (0.80, -14, 0, 0), (1.30, 0, 0, 0))},
        'seg2': {'rotation': kf((0, -35, 0, 0), (0.80, 12, 0, 0), (1.30, 0, 0, 0))},
        'seg3': {'rotation': kf((0, -35, 0, 0), (0.80, 14, 0, 0), (1.30, 0, 0, 0))},
        'tip': {'rotation': kf((0, -40, 0, 0), (0.85, 16, 0, 0), (1.30, 0, 0, 0))},
    }
    # Latigo (1.15s / 23t, impacto t11 / 0.55s): enrolla todo el tallo atras y descarga latigazo secuencial
    latigo_ch = {
        'seg1': {'rotation': kf((0, 0, 0, 0), (0.36, 46, 0, 12), (0.55, -52, 0, -8), (0.76, -34, 0, -4), (1.15, 0, 0, 0))},
        'seg2': {'rotation': kf((0, 0, 0, 0), (0.38, 42, 0, -14), (0.55, -42, 0, 10), (0.78, -26, 0, 4), (1.15, 0, 0, 0))},
        'seg3': {'rotation': kf((0, 0, 0, 0), (0.40, 44, 0, 14), (0.55, -38, 0, -10), (0.80, -20, 0, 0), (1.15, 0, 0, 0))},
        'tip': {'rotation': kf((0, 0, 0, 0), (0.42, 48, 0, -16), (0.55, -46, 0, 12), (0.82, -22, 0, 0), (1.15, 0, 0, 0))},
    }
    m.anim('idle', 2.2, idle_ch)
    _add_swim_and_walk(m, 1.0, swim_ch)
    m.anim('attack', 0.85, atk_ch, loop='once')
    m.anim('hurt', 0.40, hurt_ch, loop='once')
    m.anim('spawn', 1.30, spawn_ch, loop='once')
    m.anim('latigo', 1.15, latigo_ch, loop='once')
    m.anim('death', 0.90, {'death_root': {'rotation': kf((0, 0, 0, 0), (0.90, -86, 0, 0)),
                                          'position': kf((0, 0, 0, 0), (0.90, 0, -4, 0))}}, loop='once')
    return m


MARINE_CREATURES = [
    calamar_abisal, anguila_electrica, cangrejo_acorazado, serpiente_marina, medusa_tormenta,
    ahogado_ancestral, tiburon_astral, salamandra_magma, golem_magma_marino, leviatan_astral,
    tentaculo_errante,
]


def export_all(out_models=ROOT / 'build' / 'models'):
    out_models = Path(out_models)
    out_models.mkdir(parents=True, exist_ok=True)
    meta = []
    notes = {
        'astral_calamar_abisal': 'Criatura marina normal (Survival/Oceano); especial: tinta (t11).',
        'astral_anguila_electrica': 'Criatura marina normal (Survival/Oceano); especial: descarga (t12).',
        'astral_cangrejo_acorazado': 'Criatura marina normal (Survival/Oceano); especial: pinza (t11).',
        'astral_serpiente_marina': 'Criatura marina normal (Oceano Astral); especial: enroscar (t14).',
        'astral_medusa_tormenta': 'Criatura marina normal (lluvia/Oceano); especial: pulso (t12).',
        'astral_ahogado_ancestral': 'Criatura marina normal (Oceano); especial: tridente (t11).',
        'astral_tiburon_astral': 'Criatura marina rara (Oceano); especial: mordida (t10).',
        'astral_salamandra_magma': 'Criatura de lava (Nether, cana de lava); especial: fuego (t12).',
        'astral_golem_magma_marino': 'Criatura marina rara (Oceano/Nether); especial: golpe (t15).',
        'astral_leviatan_astral': 'LEGENDARIA (1/3000 Oceano); especiales: rugido_astral (t12), mordida (t11), coletazo (t13), torbellino (t14), enrage (t16).',
        'astral_tentaculo_errante': 'Criatura marina normal (E5 Pesca); especial: latigo (t11).',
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

    before_tot = sum(BEFORE_COUNTS_SEA[m.name] for m, _ in imgs)
    after_tot = sum(len(m.cubes) for m, _ in imgs)
    summary = ' | '.join(f"{m.name.replace('astral_', '').split('_')[0]}: {BEFORE_COUNTS_SEA[m.name]}->{len(m.cubes)}" for m, _ in imgs)

    W, H = 1920, 1580
    sheet = Image.new('RGBA', (W, H), (14, 18, 28, 255))
    d = ImageDraw.Draw(sheet)
    d.text((24, 10), f'ASTRALRPG — BESTIARIO MARINO (E5, 3ra vuelta) | 11 criaturas | Cubos totales: {before_tot} -> {after_tot}',
           font=_font(22), fill=(150, 238, 255, 255))
    d.text((24, 38), f'Ahogado Ancestral mejorado + NUEVO astral_tentaculo_errante | {summary}', font=_font(12), fill=(150, 240, 195, 255))

    for i in range(9):
        m, img = imgs[i]
        meta = model_metadata(m, 'E5', 'criatura_marina')
        dm = meta['dimensiones_bloques']
        old_c = BEFORE_COUNTS_SEA[m.name]
        sub = f"{dm['ancho_x']}x{dm['alto_y']}x{dm['largo_z']}b | {old_c}->{meta['cubos']}c | {', '.join(meta['animaciones'])}"
        card = render_model_card(m, img, m.name.replace('astral_', ''), sub, card_w=375, card_h=270, sc=3)
        sheet.alpha_composite(card, (24 + (i % 3) * 385, 68 + (i // 3) * 280))

    lm, limg = imgs[9]
    lmeta = model_metadata(lm, 'E5', 'criatura_marina_legendaria')
    ldm = lmeta['dimensiones_bloques']
    lhb = lmeta['hitbox_bloques']
    old_l = BEFORE_COUNTS_SEA[lm.name]
    lsub = f"Modelo {ldm['ancho_x']}x{ldm['alto_y']}x{ldm['largo_z']}b | {old_l}->{lmeta['cubos']}c | Hitbox {lhb['ancho_x']}x{lhb['alto_y']}x{lhb['largo_z']}b | +rugido_astral"
    lcard = render_model_card(lm, limg, 'LEGENDARIO: astral_leviatan_astral', lsub, card_w=710, card_h=410, sc=3)
    sheet.alpha_composite(lcard, (1186, 68))

    ref_p = Path(ref_dir) / 'bestiario-marino.png'
    if ref_p.exists():
        rim = Image.open(ref_p).convert('RGBA')
        d.rectangle((1186, 490, 1895, 905), fill=(18, 22, 34, 255), outline=(140, 110, 60, 255), width=2)
        d.text((1198, 496), 'REFERENCIA DEL DUENO (bestiario-marino.png)', font=_font(14), fill=(255, 215, 120, 255))
        rbox_im = _fit(rim, 706, 386, bg=(18, 22, 34, 255))
        sheet.alpha_composite(rbox_im, (1188, 516))

    # --- Banda dedicada 3ra vuelta: Ahogado Ancestral (frente/3-4/espalda) + NUEVO Tentaculo Errante
    ah_m, ah_img = imgs[5]
    ah_meta = model_metadata(ah_m, 'E5', 'criatura_marina')
    ah_dm = ah_meta['dimensiones_bloques']
    ah_card = Image.new('RGBA', (920, 310), (20, 24, 36, 255))
    ahd = ImageDraw.Draw(ah_card)
    ahd.rectangle((0, 0, 919, 309), outline=(88, 210, 215, 255), width=2)
    ahd.text((12, 8), f"3RA VUELTA — astral_ahogado_ancestral (frente / 3/4 / espalda) | {ah_dm['ancho_x']}x{ah_dm['alto_y']}x{ah_dm['largo_z']}b | {ah_meta['cubos']} cubos",
             font=_font(15), fill=(150, 245, 240, 255))
    for k_idx, (yy, pp) in enumerate(((0, 8), (34, 18), (200, 18))):
        vv = preview3d(ah_m, ah_img, yy, pp, 5, background=(24, 28, 42, 255))
        ah_card.alpha_composite(_fit(vv, 294, 266, bg=(24, 28, 42, 255)), (10 + k_idx * 302, 36))
    sheet.alpha_composite(ah_card, (24, 920))

    te_m, te_img = imgs[10]
    te_meta = model_metadata(te_m, 'E5', 'criatura_marina')
    te_dm = te_meta['dimensiones_bloques']
    te_card = Image.new('RGBA', (932, 310), (22, 20, 38, 255))
    ted = ImageDraw.Draw(te_card)
    ted.rectangle((0, 0, 931, 309), outline=(170, 115, 245, 255), width=2)
    ted.text((12, 8), f"NUEVO E5 — astral_tentaculo_errante (frente / 3/4 / espalda) | {te_dm['ancho_x']}x{te_dm['alto_y']}x{te_dm['largo_z']}b | {te_meta['cubos']} cubos",
             font=_font(15), fill=(225, 175, 255, 255))
    for k_idx, (yy, pp) in enumerate(((0, 10), (38, 20), (205, 18))):
        vv = preview3d(te_m, te_img, yy, pp, 5, background=(26, 22, 42, 255))
        te_card.alpha_composite(_fit(vv, 298, 266, bg=(26, 22, 42, 255)), (10 + k_idx * 306, 36))
    sheet.alpha_composite(te_card, (964, 920))

    d.text((24, 1244), 'COMPARACION CON CRIATURAS ACTUALES DE ASTRALRPG:', font=_font(17), fill=(155, 215, 240, 255))
    cur = [existing_creatures.cangrejo(), existing_creatures.lagarto(), existing_creatures.pinguino()]
    for i, cm in enumerate(cur):
        cimg = cm.export()[1]
        card = render_model_card(cm, cimg, f'ACTUAL: {cm.name}', f'{len(cm.cubes)} cubos | {len(cm.anims)} anims', card_w=612, card_h=296, sc=4)
        sheet.alpha_composite(card, (24 + i * 624, 1272))

    sheet.save(out_dir / 'arte-criaturas-marinas.png')


if __name__ == '__main__':
    info = export_all()
    build_previews()
    print(f'Exportadas {len(info)} criaturas marinas.')
    for it in info:
        print(' -', it['id'], f"cubos={it['cubos']}", it['dimensiones_bloques'], it['animaciones'])
