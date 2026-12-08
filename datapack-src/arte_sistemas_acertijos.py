# -*- coding: utf-8 -*-
"""Modelos de display animados para piezas de Acertijos (E8 Mazmorras y E10 Ruinas).

Genera DOS formatos complementarios con los mismos IDs `acertijo_*`:
1) 6 modelos `.bbmodel` chicos con animaciones BetterModel (`build/models/acertijo_*.bbmodel`):
   - `acertijo_pedestal`   (Observatorio Astral E10): pedestal estelar que gira 90° (`idle`, `girar_90`, `alineado`)
   - `acertijo_cristal`    (Umbral del Vacio E10): cristal de amatista que rota (`idle`, `rotar_90`, `alineado`)
   - `acertijo_compuerta`  (Pozo de Mareas E10): compuerta de prismarina que sube (`idle`, `subir`, `abierta`, `bajar`)
   - `acertijo_brasa`      (Santuario de Brasas E10): brasero que se enciende (`idle`, `encender`, `encendida`, `apagar`)
   - `acertijo_campana`    (Jardin del Eco E10): campana astral que oscila (`idle`, `oscilar`, `resonando`)
   - `acertijo_memoria`    (Mazmorras E8 - memoria_bloques): losa runica que brilla (`idle`, `brillar`, `acierto`, `error`)
2) 8 modelos 3D `item_model` (`astral:items_expansion/acertijo_*`, con texturas animadas `.mcmeta`)
   para `ItemDisplay` individuales por jugador (`player.showEntity`/`hideEntity` + `Transformation`):
   - `acertijo_pedestal`, `acertijo_cristal`, `acertijo_compuerta`,
     `acertijo_brasa`, `acertijo_brasa_encendida`,
     `acertijo_campana`,
     `acertijo_memoria`, `acertijo_memoria_activa`.

Uso: python datapack-src/arte_sistemas_acertijos.py
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for _p in (str(HERE), str(HERE / 'mobs')):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bbmodel import save  # noqa: E402
from animaciones import kf, wave  # noqa: E402
from creatures_tanda3c import PixelModel  # noqa: E402
from arte_sistemas_mobs import (  # noqa: E402
    p_grad, p_glow, p_crystal, p_volcanic_plate, cbox, rbox, cmirror, _font, _fit,
)
from arte_sistemas_marinos import p_prismarine_clean  # noqa: E402
from arte_sistemas_animaciones import preview3d_pose  # noqa: E402
from varitas3d import Wand, hx  # noqa: E402


# ==============================================================================
# 1. SEIS .BBMODEL CHICOS ANIMADOS (1 bloque = 16 unidades, sin mtag_nombre)
# ==============================================================================
def _prop_model(name, hitbox):
    m = PixelModel(name, hitbox=hitbox)
    m.nametag = False
    return m


def bb_acertijo_pedestal():
    """Pedestal estelar con anillo giratorio y puntero de constelacion (Observatorio Astral E10)."""
    m = _prop_model('acertijo_pedestal', hitbox=((-7, 0, -7), (7, 20, 7)))
    stone = p_grad('#9ea4b2', '#6e7382', '#3d414d', hi='#ccd2e0')
    stone_d = p_grad('#666b7a', '#434754', '#24262e', hi='#8a90a2')
    gold = p_grad('#ffe37d', '#dca632', '#8f6012', hi='#fff8c9')
    crys = p_crystal('#e4c4ff', '#b248ff', '#521094', '#ffffff')
    cyan = p_glow('#4af4ff', '#ebffff', '#0e90b8')

    m.bone('base', (0, 0, 0))
    m.bone('rotor', (0, 12.0, 0), 'base')
    m.bone('puntero', (0, 14.5, 0), 'rotor')

    # Base fija tallada (y=0..11)
    rbox(m, 'base', (-6.5, 0.0, -6.5), (6.5, 3.0, 6.5), stone_d, r=0.5)
    rbox(m, 'base', (-5.0, 2.8, -5.0), (5.0, 10.2, 5.0), stone, r=0.6)
    cbox(m, 'base', (-5.8, 9.6, -5.8), (5.8, 11.4, 5.8), gold)

    # Anillo giratorio superior + aguja/puntero mirando a -Z (y=11.4..19)
    rbox(m, 'rotor', (-5.4, 11.4, -5.4), (5.4, 13.8, 5.4), stone_d, r=0.5)
    cbox(m, 'rotor', (-6.0, 12.0, -1.2), (6.0, 13.4, 1.2), gold)
    cbox(m, 'rotor', (-1.2, 12.0, -6.0), (1.2, 13.4, 6.0), gold)
    # Puntero direccional hacia -Z (indica claramente hacia donde apunta)
    cbox(m, 'puntero', (-1.4, 13.8, -7.8), (1.4, 15.6, -2.0), gold)
    cbox(m, 'puntero', (-0.9, 14.2, -9.4), (0.9, 15.4, -7.2), cyan)
    cbox(m, 'puntero', (-2.4, 14.0, -2.4), (2.4, 19.6, 2.4), crys, rotation=(0, 45, 0), origin=(0, 16.8, 0))
    cbox(m, 'puntero', (-1.2, 19.2, -1.2), (1.2, 21.4, 1.2), cyan, rotation=(0, 45, 0), origin=(0, 20.0, 0))

    m.anim('idle', 2.4, {
        'puntero': {'position': (0, wave(0.7, 0.42), 0)},
    })
    m.anim('girar_90', 0.60, {
        'rotor': {'rotation': kf((0, 0, 0, 0), (0.15, 0, -10, 0), (0.45, 0, 96, 0), (0.60, 0, 90, 0))},
        'puntero': {'position': kf((0, 0, 0, 0), (0.30, 0, 2.2, 0), (0.60, 0, 0, 0)),
                    'scale': kf((0, 1, 1, 1), (0.45, 1.18, 1.18, 1.18), (0.60, 1, 1, 1))},
    }, loop='once')
    m.anim('alineado', 2.0, {
        'rotor': {'position': (0, wave(0.5, 0.5), 0)},
        'puntero': {'position': (0, '2.0+' + wave(0.8, 1.0), 0), 'scale': ('1.12+math.sin(q.anim_time*360)*0.08',) * 3},
    })
    return m


def bb_acertijo_cristal():
    """Cristal de amatista rotable con emisor de haz direccional (Umbral del Vacio E10)."""
    m = _prop_model('acertijo_cristal', hitbox=((-6, 0, -6), (6, 22, 6)))
    obs = p_grad('#2d1f44', '#181026', '#0a0612', hi='#4d3673')
    gold = p_grad('#ffe27a', '#d9a230', '#875c12', hi='#fff7c2')
    crys = p_crystal('#f8d4ff', '#c646ff', '#5810a0', '#ffffff')
    beam = p_glow('#ee6eff', '#ffffff', '#8c1ad4')

    m.bone('base', (0, 0, 0))
    m.bone('cristal', (0, 12.0, 0), 'base')
    m.bone('aro', (0, 12.0, 0), 'cristal')

    # Zocalo de obsidiana y oro
    rbox(m, 'base', (-5.6, 0.0, -5.6), (5.6, 3.6, 5.6), obs, r=0.5)
    cbox(m, 'base', (-4.2, 3.4, -4.2), (4.2, 5.0, 4.2), gold)

    # Prisma cristalino principal + flecha emisora mirando -Z
    cbox(m, 'cristal', (-3.2, 6.2, -3.2), (3.2, 18.2, 3.2), crys, rotation=(0, 45, 0), origin=(0, 12.2, 0))
    cbox(m, 'cristal', (-2.0, 17.6, -2.0), (2.0, 21.6, 2.0), crys, rotation=(0, 45, 0), origin=(0, 19.6, 0))
    cbox(m, 'cristal', (-1.2, 10.6, -7.2), (1.2, 13.8, -2.4), beam)  # lente frontal emisora (-Z)
    cbox(m, 'cristal', (-1.8, 10.2, -3.8), (1.8, 14.2, -2.4), gold)
    # Aro flotante inclinado alrededor del cristal
    for sx, sz in ((-5.2, 0), (5.2, 0), (0, -5.2), (0, 5.2)):
        cbox(m, 'aro', (sx - 0.9, 11.1, sz - 0.9), (sx + 0.9, 12.9, sz + 0.9), gold, rotation=(0, 45, 0), origin=(sx, 12.0, sz))

    m.anim('idle', 2.4, {
        'cristal': {'position': (0, wave(1.0, 0.42), 0)},
        'aro': {'rotation': (wave(8, 0.42), 'q.anim_time*60', wave(8, 0.42, 90))},
    })
    m.anim('rotar_90', 0.55, {
        'cristal': {'rotation': kf((0, 0, 0, 0), (0.12, 0, -12, 0), (0.42, 0, 96, 0), (0.55, 0, 90, 0)),
                    'position': kf((0, 0, 0, 0), (0.28, 0, 2.4, 0), (0.55, 0, 0, 0)),
                    'scale': kf((0, 1, 1, 1), (0.42, 1.22, 1.22, 1.22), (0.55, 1, 1, 1))},
        'aro': {'rotation': kf((0, 0, 0, 0), (0.55, 0, -180, 0))},
    }, loop='once')
    m.anim('alineado', 2.0, {
        'cristal': {'position': (0, '1.8+' + wave(0.8, 1.0), 0), 'scale': ('1.16+math.sin(q.anim_time*360)*0.08',) * 3},
        'aro': {'rotation': (16, 'q.anim_time*180', 0)},
    })
    return m


def bb_acertijo_compuerta():
    """Compuerta de prismarina y bronce que sube abriendo paso al agua (Pozo de Mareas E10)."""
    m = _prop_model('acertijo_compuerta', hitbox=((-8, 0, -3), (8, 16, 3)))
    pris = p_prismarine_clean('#4abdb0', '#29837e', '#144c4d', moss='#55a838')
    pris_d = p_grad('#328f88', '#1d5c5c', '#0e3336', hi='#5cd6cc')
    bronze = p_grad('#d4ab62', '#997132', '#523813', hi='#ffe29c')
    cyan = p_glow('#48f8ff', '#edffff', '#0e92ba')

    m.bone('marco', (0, 0, 0))
    m.bone('hoja', (0, 0, 0), 'marco')

    # Marco fijo de acueducto (pilares laterales + dintel superior)
    cmirror(m, 'marco', (6.4, 0.0, -2.6), (8.4, 16.5, 2.6), pris_d)
    cbox(m, 'marco', (-8.4, 15.0, -2.8), (8.4, 17.6, 2.8), bronze)
    # Hoja movil de compuerta (sube +14u al abrir!)
    rbox(m, 'hoja', (-6.4, 0.2, -1.6), (6.4, 14.8, 1.6), pris, r=0.4)
    for y in (3.0, 7.5, 12.0):
        cbox(m, 'hoja', (-6.5, y - 0.7, -2.0), (6.5, y + 0.7, 2.0), bronze)
    cbox(m, 'hoja', (-2.4, 6.2, -2.2), (2.4, 8.8, 2.2), cyan)  # sello luminoso central

    m.anim('idle', 2.0, {
        'hoja': {'position': (0, 0, 0)},
    })
    m.anim('subir', 0.85, {
        'hoja': {'position': kf((0, 0, 0, 0), (0.14, 0, 0.6, 0), (0.24, 0, 0.3, 0), (0.72, 0, 14.6, 0), (0.85, 0, 14.0, 0))},
    }, loop='once')
    m.anim('abierta', 2.0, {
        'hoja': {'position': (0, 14.0, 0)},
    })
    m.anim('bajar', 0.65, {
        'hoja': {'position': kf((0, 0, 14.0, 0), (0.50, 0, -0.4, 0), (0.65, 0, 0, 0))},
    }, loop='once')
    return m


def bb_acertijo_brasa():
    """Brasero volcanico cuya llama brota y pulsa al encenderse (Santuario de Brasas E10)."""
    m = _prop_model('acertijo_brasa', hitbox=((-7, 0, -7), (7, 18, 7)))
    rock = p_volcanic_plate('#3e3542', '#26202a', '#130f16', '#5d5064', cracks=1)
    gold = p_grad('#f0c248', '#b88022', '#6b440c', hi='#fff2a8')
    ember = p_glow('#ff6400', '#ffe866', '#9e1c00')
    flame_hi = p_glow('#ffdf38', '#ffffff', '#ff7400')

    m.bone('cuenco', (0, 0, 0))
    m.bone('llama', (0, 7.5, 0), 'cuenco')

    # Cuenco / brasero tallado de blackstone y oro
    rbox(m, 'cuenco', (-6.0, 0.0, -6.0), (6.0, 2.8, 6.0), rock, r=0.5)
    rbox(m, 'cuenco', (-7.2, 2.6, -7.2), (7.2, 7.8, 7.2), rock, r=0.8)
    cbox(m, 'cuenco', (-7.6, 6.8, -7.6), (7.6, 8.4, 7.6), gold)
    cbox(m, 'cuenco', (-5.4, 6.8, -5.4), (5.4, 8.2, 5.4), ember)

    # Llama volumetrica en 3 capas (en idle queda escondida/diminuta; al encender brota!)
    cbox(m, 'llama', (-3.8, 7.6, -3.8), (3.8, 13.8, 3.8), ember, rotation=(0, 45, 0), origin=(0, 10.5, 0))
    cbox(m, 'llama', (-2.4, 11.8, -2.4), (2.4, 17.6, 2.4), flame_hi, rotation=(0, 22.5, 0), origin=(0, 14.5, 0))
    cbox(m, 'llama', (-1.2, 16.5, -1.2), (1.2, 20.0, 1.2), flame_hi)

    m.anim('idle', 2.0, {
        'llama': {'scale': (0.05, 0.05, 0.05), 'position': (0, -2.0, 0)},
    })
    m.anim('encender', 0.70, {
        'llama': {'scale': kf((0, 0.05, 0.05, 0.05), (0.20, 0.75, 0.45, 0.75), (0.42, 1.28, 1.38, 1.28), (0.58, 0.94, 0.96, 0.94), (0.70, 1, 1, 1)),
                  'position': kf((0, 0, -2.0, 0), (0.42, 0, 1.2, 0), (0.70, 0, 0, 0)),
                  'rotation': kf((0, 0, 0, 0), (0.42, 0, 90, 0), (0.70, 0, 180, 0))},
    }, loop='once')
    m.anim('encendida', 1.4, {
        'llama': {'scale': ('1+math.sin(q.anim_time*514)*0.10', '1+math.sin(q.anim_time*771)*0.14', '1+math.sin(q.anim_time*514)*0.10'),
                  'rotation': (0, 'q.anim_time*90', 0)},
    })
    m.anim('apagar', 0.45, {
        'llama': {'scale': kf((0, 1, 1, 1), (0.45, 0.05, 0.05, 0.05)),
                  'position': kf((0, 0, 0, 0), (0.45, 0, -2.0, 0))},
    }, loop='once')
    return m


def bb_acertijo_campana():
    """Campana astral colgante que oscila al sonar (Jardin del Eco E10)."""
    m = _prop_model('acertijo_campana', hitbox=((-6, 2, -6), (6, 16, 6)))
    gold = p_grad('#ffe480', '#d9a432', '#825610', hi='#fff9cc')
    bronze = p_grad('#b88842', '#805a24', '#473010', hi='#e6be78')
    cyan = p_glow('#56f6ff', '#ebffff', '#1292b8')

    m.bone('soporte', (0, 16.0, 0))
    m.bone('campana', (0, 14.5, 0), 'soporte')
    m.bone('badajo', (0, 11.0, 0), 'campana')

    # Anilla / soporte superior fijo en el techo (y=14.5..16.5)
    cbox(m, 'soporte', (-1.8, 14.4, -1.8), (1.8, 16.5, 1.8), bronze)
    # Cuerpo acampanado colgando desde y=14.5
    rbox(m, 'campana', (-3.4, 9.4, -3.4), (3.4, 14.4, 3.4), gold, r=0.6)
    rbox(m, 'campana', (-4.8, 4.6, -4.8), (4.8, 9.8, 4.8), gold, r=0.7)
    cbox(m, 'campana', (-5.4, 3.4, -5.4), (5.4, 5.2, 5.4), bronze)
    cbox(m, 'campana', (-5.0, 6.4, -5.0), (5.0, 7.6, 5.0), cyan)  # banda runica resonante
    # Badajo interior con desfase
    cbox(m, 'badajo', (-1.1, 2.0, -1.1), (1.1, 7.0, 1.1), bronze)
    cbox(m, 'badajo', (-1.5, 1.2, -1.5), (1.5, 3.2, 1.5), cyan)

    m.anim('idle', 3.0, {
        'campana': {'rotation': (0, 0, wave(2.5, 0.33))},
        'badajo': {'rotation': (0, 0, wave(3.5, 0.33, 45))},
    })
    m.anim('oscilar', 1.20, {
        'campana': {'rotation': kf((0, 0, 0, 0), (0.18, 0, 0, 38), (0.42, 0, 0, -34), (0.66, 0, 0, 24), (0.88, 0, 0, -14), (1.06, 0, 0, 6), (1.20, 0, 0, 0))},
        'badajo': {'rotation': kf((0, 0, 0, 0), (0.22, 0, 0, -24), (0.46, 0, 0, 22), (0.70, 0, 0, -16), (0.94, 0, 0, 10), (1.20, 0, 0, 0))},
    }, loop='once')
    m.anim('resonando', 1.0, {
        'campana': {'rotation': (0, 0, wave(16, 1.0)), 'scale': ('1+math.sin(q.anim_time*720)*0.04',) * 3},
        'badajo': {'rotation': (0, 0, wave(-20, 1.0, 35))},
    })
    return m


def bb_acertijo_memoria():
    """Bloque/losa de memoria runica que se eleva y brilla al iluminarse (Mazmorras E8)."""
    m = _prop_model('acertijo_memoria', hitbox=((-8, 0, -8), (8, 5, 8)))
    slate = p_grad('#5a5f75', '#383b4d', '#1c1e29', hi='#8389a6')
    gold = p_grad('#f5cc58', '#c48c24', '#704a0c', hi='#fff5b8')
    cyan = p_glow('#4ef6ff', '#ffffff', '#1294ba')

    m.bone('marco', (0, 0, 0))
    m.bone('runa', (0, 2.0, 0), 'marco')

    # Marco de pizarra tallada a ras de piso (16x2.6x16u)
    rbox(m, 'marco', (-7.8, 0.0, -7.8), (7.8, 2.4, 7.8), slate, r=0.4)
    cbox(m, 'marco', (-7.2, 2.0, -7.2), (7.2, 2.9, 7.2), gold)
    # Placa central runica luminosa (sobresale y pulsa al brillar!)
    cbox(m, 'runa', (-5.4, 1.8, -5.4), (5.4, 3.2, 5.4), cyan)
    cbox(m, 'runa', (-3.0, 2.6, -3.0), (3.0, 4.0, 3.0), cyan, rotation=(0, 45, 0), origin=(0, 3.3, 0))

    m.anim('idle', 2.0, {
        'runa': {'position': (0, -0.9, 0), 'scale': (0.85, 0.5, 0.85)},
    })
    m.anim('brillar', 0.90, {
        'runa': {'position': kf((0, 0, -0.9, 0), (0.18, 0, 2.2, 0), (0.62, 0, 1.8, 0), (0.90, 0, -0.9, 0)),
                 'scale': kf((0, 0.85, 0.5, 0.85), (0.18, 1.15, 1.35, 1.15), (0.62, 1.08, 1.20, 1.08), (0.90, 0.85, 0.5, 0.85))},
    }, loop='once')
    m.anim('acierto', 1.6, {
        'runa': {'position': (0, '1.4+' + wave(0.6, 1.25), 0),
                 'scale': ('1.08+math.sin(q.anim_time*450)*0.08', 1.2, '1.08+math.sin(q.anim_time*450)*0.08')},
    })
    m.anim('error', 0.55, {
        'marco': {'position': kf((0, 0, 0, 0), (0.10, 1.2, 0, 0), (0.22, -1.2, 0, 0), (0.34, 0.8, 0, 0), (0.45, -0.6, 0, 0), (0.55, 0, 0, 0))},
        'runa': {'position': kf((0, 0, 0, 0), (0.55, 0, -1.0, 0)), 'scale': kf((0, 1, 1, 1), (0.55, 0.7, 0.4, 0.7))},
    }, loop='once')
    return m


BB_ACERTIJOS = [
    bb_acertijo_pedestal,
    bb_acertijo_cristal,
    bb_acertijo_compuerta,
    bb_acertijo_brasa,
    bb_acertijo_campana,
    bb_acertijo_memoria,
]


# ==============================================================================
# 2. OCHO MODELOS 3D `item_model` (Wand) PARA ItemDisplay INDIVIDUAL POR JUGADOR
# ==============================================================================
def _disp_wand(iid, name, colors):
    w = Wand(iid, name, {k: (hx(c), anim) for k, c, anim in colors},
             tilt=-28, tex_dir='item/items_expansion', tex_name=iid)
    w.refined_materials = True
    return w


def build_acertijo_item_models():
    """Devuelve lista de 8 Wand 3D para `astral:items_expansion/acertijo_*`."""
    out = []

    # 1) acertijo_pedestal (rotar con Transformation.leftRotation Y en pasos de 90°)
    w = _disp_wand('acertijo_pedestal', 'Acertijo: Pedestal Estelar (3D)', [
        ('stone', '7e8496', 's'), ('stone2', '4c5161', 's'),
        ('gold', 'f0c248', 's'), ('gold2', 'a8741e', 's'),
        ('crys', 'b84eff', 'pulse'), ('cyan', '4ef6ff', 'flow'), ('star', 'ffffff', 'spark'),
    ])
    w.box((2.0, 0.0, 2.0), (14.0, 2.4, 14.0), 'stone2')
    w.box((3.2, 2.4, 3.2), (12.8, 9.8, 12.8), 'stone')
    w.box((2.4, 9.6, 2.4), (13.6, 11.2, 13.6), 'gold')
    w.box((3.0, 11.2, 3.0), (13.0, 13.0, 13.0), 'stone2')
    w.box((6.8, 12.4, 0.4), (9.2, 14.0, 6.2), 'gold')      # puntero direccional hacia -Z
    w.box((7.2, 12.8, -0.8), (8.8, 13.8, 1.2), 'cyan', None, 15)
    w.cen((8.0, 15.8, 8.0), (3.8, 5.0, 3.8), 'crys', ('y', 45), 14)
    w.cen((8.0, 19.0, 8.0), (1.8, 2.0, 1.8), 'star', ('y', 45), 15)
    out.append(w)

    # 2) acertijo_cristal (rotar en Y para apuntar al nucleo)
    w = _disp_wand('acertijo_cristal', 'Acertijo: Cristal Rotable (3D)', [
        ('obs', '211636', 's'), ('gold', 'f0c248', 's'),
        ('crys', 'c448ff', 'pulse'), ('crys2', 'f5c2ff', 'flow'), ('star', 'ffffff', 'spark'),
    ])
    w.box((2.8, 0.0, 2.8), (13.2, 3.2, 13.2), 'obs')
    w.box((4.0, 3.2, 4.0), (12.0, 4.6, 12.0), 'gold')
    w.cen((8.0, 11.4, 8.0), (5.2, 11.2, 5.2), 'crys', ('y', 45), 14)
    w.cen((8.0, 18.2, 8.0), (3.0, 3.4, 3.0), 'crys2', ('y', 45), 15)
    w.box((6.4, 9.6, 4.4), (9.6, 13.2, 6.0), 'gold')
    w.box((7.0, 10.2, 1.2), (9.0, 12.6, 5.2), 'star', None, 15)  # emisor haz -Z
    out.append(w)

    # 3) acertijo_compuerta (trasladar Y +0.9 bloques al abrir)
    w = _disp_wand('acertijo_compuerta', 'Acertijo: Compuerta de Mareas (3D)', [
        ('pris', '3ea8a0', 's'), ('pris2', '1e5e5e', 's'),
        ('bronze', 'b8883e', 's'), ('cyan', '4ef6ff', 'flow'),
    ])
    w.box((1.2, 0.2, 6.6), (14.8, 15.8, 9.4), 'pris')
    w.box((0.8, 0.0, 6.2), (2.4, 16.0, 9.8), 'pris2')
    w.box((13.6, 0.0, 6.2), (15.2, 16.0, 9.8), 'pris2')
    for y in (2.8, 7.6, 12.4):
        w.box((1.4, y - 0.7, 6.1), (14.6, y + 0.7, 9.9), 'bronze')
    w.box((5.6, 6.4, 5.9), (10.4, 9.0, 10.1), 'cyan', None, 15)
    out.append(w)

    # 4) acertijo_brasa (apagada) y 5) acertijo_brasa_encendida (llama animada!)
    for lit, iid, label in (
        (False, 'acertijo_brasa', 'Acertijo: Brasero Apagado (3D)'),
        (True, 'acertijo_brasa_encendida', 'Acertijo: Brasero Encendido (3D)'),
    ):
        w = _disp_wand(iid, label, [
            ('rock', '2a2430', 's'), ('rock2', '18141c', 's'), ('gold', 'e6b038', 's'),
            ('ash', '4a3834', 's'), ('ember', 'ff6200', 'flicker'), ('flame', 'ffe042', 'spark'),
        ])
        w.box((2.4, 0.0, 2.4), (13.6, 2.6, 13.6), 'rock2')
        w.box((1.2, 2.6, 1.2), (14.8, 7.6, 14.8), 'rock')
        w.box((0.8, 6.8, 0.8), (15.2, 8.2, 15.2), 'gold')
        if not lit:
            w.box((2.8, 7.0, 2.8), (13.2, 8.4, 13.2), 'ash')
            w.cen((8.0, 8.4, 8.0), (3.0, 0.8, 3.0), 'ember', ('y', 45), 9)
        else:
            w.box((2.6, 7.0, 2.6), (13.4, 8.6, 13.4), 'ember', None, 15)
            w.cen((8.0, 11.4, 8.0), (6.4, 6.2, 6.4), 'ember', ('y', 45), 15)
            w.cen((8.0, 14.8, 8.0), (4.0, 5.6, 4.0), 'flame', ('y', 22.5), 15)
            w.cen((8.0, 18.2, 8.0), (1.8, 2.8, 1.8), 'flame', None, 15)
        out.append(w)

    # 6) acertijo_campana (oscilar rotando Z alrededor del tope!)
    w = _disp_wand('acertijo_campana', 'Acertijo: Campana del Eco (3D)', [
        ('gold', 'f2c444', 's'), ('bronze', '9e6f28', 's'), ('cyan', '54f6ff', 'pulse'),
    ])
    w.box((6.4, 14.0, 6.4), (9.6, 16.0, 9.6), 'bronze')
    w.box((4.8, 9.2, 4.8), (11.2, 14.2, 11.2), 'gold')
    w.box((3.4, 4.6, 3.4), (12.6, 9.4, 12.6), 'gold')
    w.box((2.8, 3.4, 2.8), (13.2, 5.0, 13.2), 'bronze')
    w.box((3.2, 6.4, 3.2), (12.8, 7.6, 12.8), 'cyan', None, 14)
    w.box((6.8, 1.6, 6.8), (9.2, 5.4, 9.2), 'cyan', None, 15)
    out.append(w)

    # 7) acertijo_memoria (apagado) y 8) acertijo_memoria_activa (brillante!)
    for active, iid, label in (
        (False, 'acertijo_memoria', 'Acertijo: Bloque de Memoria (3D)'),
        (True, 'acertijo_memoria_activa', 'Acertijo: Bloque de Memoria Activo (3D)'),
    ):
        w = _disp_wand(iid, label, [
            ('slate', '3e4254', 's'), ('slate2', '242736', 's'), ('gold', 'e8b63c', 's'),
            ('dim', '2a5468', 's'), ('cyan', '4ef6ff', 'flow'), ('star', 'ffffff', 'spark'),
        ])
        w.box((0.4, 0.0, 0.4), (15.6, 2.2, 15.6), 'slate2')
        w.box((1.0, 1.8, 1.0), (15.0, 2.8, 15.0), 'gold')
        if not active:
            w.box((2.6, 2.2, 2.6), (13.4, 3.1, 13.4), 'slate')
            w.cen((8.0, 3.2, 8.0), (5.0, 0.6, 5.0), 'dim', ('y', 45), 6)
        else:
            w.box((2.4, 2.2, 2.4), (13.6, 3.6, 13.6), 'cyan', None, 15)
            w.cen((8.0, 4.0, 8.0), (5.8, 1.4, 5.8), 'star', ('y', 45), 15)
        out.append(w)

    return out


ACERTIJOS_SPEC = [
    dict(
        id='acertijo_pedestal',
        nombre='Pedestal Estelar Giratorio',
        origen='E10 — Observatorio Astral',
        item_models=['astral:items_expansion/acertijo_pedestal'],
        uso_item_display='Rotar `leftRotation` alrededor de Y en pasos de 90° (interpolación 8–12 ticks) según el estado individual del jugador.',
        pico_map={'girar_90': 9},
    ),
    dict(
        id='acertijo_cristal',
        nombre='Cristal de Amatista Rotable',
        origen='E10 — Umbral del Vacío',
        item_models=['astral:items_expansion/acertijo_cristal'],
        uso_item_display='Rotar `leftRotation` en Y cada 90° apuntando la lente emisora hacia el núcleo (interpolación 8–10 ticks).',
        pico_map={'rotar_90': 8},
    ),
    dict(
        id='acertijo_compuerta',
        nombre='Compuerta de Prismarina Elevable',
        origen='E10 — Pozo de Mareas',
        item_models=['astral:items_expansion/acertijo_compuerta'],
        uso_item_display='Interpolar `translation.y` de `0.0` a `+0.88` en 14–16 ticks al abrir la compuerta del jugador.',
        pico_map={'subir': 14, 'bajar': 10},
    ),
    dict(
        id='acertijo_brasa',
        nombre='Brasero Volcánico Encendible',
        origen='E10 — Santuario de Brasas',
        item_models=['astral:items_expansion/acertijo_brasa', 'astral:items_expansion/acertijo_brasa_encendida'],
        uso_item_display='Alternar `item_model` de `acertijo_brasa` a `acertijo_brasa_encendida` (con llama animada `.mcmeta` + escala pop 1.15→1.0).',
        pico_map={'encender': 8},
    ),
    dict(
        id='acertijo_campana',
        nombre='Campana del Eco Oscilante',
        origen='E10 — Jardín del Eco',
        item_models=['astral:items_expansion/acertijo_campana'],
        uso_item_display='Aplicar oscilación amortiguada en `leftRotation` eje Z (+35° → -28° → +16° → 0°) al sonar la nota del jugador.',
        pico_map={'oscilar': 4},
    ),
    dict(
        id='acertijo_memoria',
        nombre='Bloque de Memoria Rúnico',
        origen='E8 — Mazmorras (memoria_bloques)',
        item_models=['astral:items_expansion/acertijo_memoria', 'astral:items_expansion/acertijo_memoria_activa'],
        uso_item_display='Alternar a `acertijo_memoria_activa` con `translation.y = +0.12` durante la secuencia luminosa o acierto.',
        pico_map={'brillar': 4},
    ),
]


def export_all(out_models=ROOT / 'build' / 'models'):
    out_models = Path(out_models)
    out_models.mkdir(parents=True, exist_ok=True)
    meta = []
    for fn, spec in zip(BB_ACERTIJOS, ACERTIJOS_SPEC):
        m = fn()
        save(m, str(out_models / f'{m.name}.bbmodel'))
        anims_det = []
        for aname, (length, loop, _) in m.anims.items():
            anims_det.append({
                'nombre': aname,
                'loop': loop,
                'duracion_s': round(length, 3),
                'duracion_ticks': round(length * 20),
                'tick_pico': spec['pico_map'].get(aname),
            })
        meta.append({
            'id': m.name,
            'nombre': spec['nombre'],
            'origen': spec['origen'],
            'ruta_bbmodel': f'build/models/{m.name}.bbmodel',
            'item_models': spec['item_models'],
            'uso_item_display': spec['uso_item_display'],
            'animaciones': list(m.anims.keys()),
            'animaciones_detalle': anims_det,
            'cubos': len(m.cubes),
            'huesos': len(m.bones),
        })
    return meta


def build_preview(out_path=ROOT / 'build' / 'previews' / 'arte-acertijos.png'):
    """Genera hoja comparativa de los 6 acertijos en reposo vs estado animado/activo."""
    poses = [
        (bb_acertijo_pedestal, 'Pedestal Estelar (E10)', [('idle', 0.0, 'Reposo'), ('girar_90', 0.30, 'Girando'), ('girar_90', 0.60, 'Rotado 90°')]),
        (bb_acertijo_cristal, 'Cristal Rotable (E10)', [('idle', 0.0, 'Reposo'), ('rotar_90', 0.28, 'Rotando'), ('alineado', 0.50, 'Alineado')]),
        (bb_acertijo_compuerta, 'Compuerta Mareas (E10)', [('idle', 0.0, 'Cerrada'), ('subir', 0.45, 'Subiendo'), ('abierta', 0.0, 'Abierta')]),
        (bb_acertijo_brasa, 'Brasero Brasas (E10)', [('idle', 0.0, 'Apagado'), ('encender', 0.42, 'Ignicion'), ('encendida', 0.35, 'Encendido')]),
        (bb_acertijo_campana, 'Campana del Eco (E10)', [('idle', 0.0, 'Reposo'), ('oscilar', 0.18, 'Impulso +38°'), ('oscilar', 0.42, 'Rebote -34°')]),
        (bb_acertijo_memoria, 'Bloque Memoria (E8)', [('idle', 0.0, 'Apagado'), ('brillar', 0.18, 'Brillando'), ('acierto', 0.40, 'Acierto')]),
    ]
    cw, ch = 540, 210
    fw, fh = 166, 152
    cols = 2
    W = 24 * 2 + cols * cw + 16
    H = 74 + 3 * (ch + 14) + 12
    sheet = Image.new('RGBA', (W, H), (14, 16, 24, 255))
    d = ImageDraw.Draw(sheet)
    d.text((24, 14), 'ASTRALRPG — MODELOS DE DISPLAY PARA ACERTIJOS (E8 y E10 RUINAS)',
           font=_font(20), fill=(255, 226, 140, 255))
    d.text((24, 42), '6 piezas animadas (.bbmodel + 3D item_model para ItemDisplay individual por jugador)',
           font=_font(13), fill=(154, 230, 242, 255))

    for idx, (fn, title, steps) in enumerate(poses):
        m = fn()
        img = m.export()[1]
        r, c = divmod(idx, cols)
        x0 = 24 + c * (cw + 16)
        y0 = 72 + r * (ch + 14)
        card = Image.new('RGBA', (cw, ch), (22, 24, 34, 255))
        cd = ImageDraw.Draw(card)
        cd.rectangle((0, 0, cw - 1, ch - 1), outline=(92, 86, 134, 255), width=2)
        cd.text((12, 8), f'{title}  —  {m.name}', font=_font(14), fill=(255, 238, 184, 255))
        for si, (an, ft, lbl) in enumerate(steps):
            fx = 10 + si * (fw + 10)
            fy = 32
            ren = preview3d_pose(m, img, an, ft, yaw=32, pitch=20, scale=6, background=(26, 29, 42, 255))
            card.alpha_composite(_fit(ren, fw, fh, bg=(26, 29, 42, 255)), (fx, fy))
            cd.rectangle((fx, fy, fx + fw - 1, fy + fh - 1), outline=(120, 170, 210, 255) if si > 0 else (66, 72, 94, 255), width=1)
            cd.text((fx + 6, fy + fh + 4), lbl, font=_font(11), fill=(200, 232, 250, 255) if si > 0 else (175, 186, 205, 255))
        sheet.alpha_composite(card, (x0, y0))

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert('RGB').save(out_path)
    return out_path


if __name__ == '__main__':
    info = export_all()
    p = build_preview()
    print(f'Acertijos exportados: {len(info)} .bbmodel | preview: {p}')
