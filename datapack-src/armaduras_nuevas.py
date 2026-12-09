# -*- coding: utf-8 -*-
"""Arte 3D original y horneado de las 12 armaduras nuevas (Plan E3e — cuarta vuelta).

Mejoras respecto a E3d:
1. Cascos abiertos con cara del jugador visible (8x8 de la skin libre) en Colmena, Vacio,
   Escarcha Eterna y Paladin Solar, enmarcando frente, costados y nuca con adornos unicos.
2. Diferenciacion radical de siluetas entre Vacio, Escarcha y Paladin Solar (cascos, hombreras
   y pecheras con arquitecturas completamente distintas, no solo color):
   - Escarcha Eterna: tiara de hielo + crecimiento asimetrico de cristales glaciales hacia atras
     y un costado + manto diagonal de pelaje nevado.
   - Set del Vacio: capucha abierta con diadema agrietada cian + anillo orbital inclinado de
     fragmentos/cubos sueltos rotados flotando + peto fracturado con grietas luminosas.
   - Paladin Solar: aureola/disco solar radiante en abanico detras de la cabeza + alas chicas
     en el casco + hombreras abovedadas de catedral y manto/tabardo real solar.
3. Dragon Estelar redisenado desde cero: se elimina el rostro/hocico de bicho; nuevo yelmo
   elegante de caballero dragon con escamas pulidas y cuernos largos curvados hacia atras,
   y cuerpo de placas grandes limpias con constelaciones finas + escamas refinadas selectivas.
4. Espectro con craneo 3D real esculpido (boveda redondeada en multiples cubos, cuencas
   hundidas oscuras con brillo tenue, nariz triangular, pomulos, mandibula separada con
   dientes individuales y sombreado suave continuo, conservando capucha y jirones).
5. Pulido adicional en las 8 armaduras aprobadas + nueva grilla dedicada de los 12 cascos
   de frente y perfil (build/previews/armaduras-nuevas-cascos.png).

Uso (desde raiz o datapack-src):
  python datapack-src/armaduras_nuevas.py [id ...]
"""
import hashlib
import io
import json
import math
import os
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT_SRC = HERE / "pack-source" / "armaduras_nuevas"
OUT_MOD = OUT_SRC / "modelos"
OUT_PREV = ROOT / "build" / "previews"
PRIV = Path(os.environ.get("ASTRAL_PRIVADO", ROOT / ".local" / "terceros" / "AstralRPG-privado"))
FINAL_ZIP = PRIV / "build" / "entregas" / "combinado-29-11" / "AstralRPG-Textures.zip"

sys.path.insert(0, str(HERE))
import armaduras_geo as G  # noqa: E402
import armaduras_t6_10 as T  # noqa: E402

PIECES = ("helmet", "chestplate", "leggings", "boots")
PIECE_ES = {"helmet": "Casco", "chestplate": "Pechera", "leggings": "Pantalones", "boots": "Botas"}

# 13 armaduras actuales de armaduras_t6_10.py (todas las pedidas en Plan E3d)
REF_ARMORS = [
    ("armadura_destroyer_armor", "Destructor (T10)"),
    ("armadura_deathmantle_armor", "Manto Mortal (T10)"),
    ("armadura_absolution_robe", "Absolucion (T10)"),
    ("armadura_redentor", "Redentor (T10)"),
    ("armadura_justicar_armor", "Justiciero (T9)"),
    ("armadura_onslaught_armor", "Embestida (T8)"),
    ("armadura_lightbringer_armor", "Portador de Luz (T7)"),
    ("armadura_nebula", "Nebulosa (T9)"),
    ("armadura_archievocador", "Archievocador (T9)"),
    ("armadura_cultist", "Cultista (T9)"),
    ("armadura_verdugo_dorado", "Verdugo Dorado (T7)"),
    ("armadura_kintsugi", "Kintsugi (T5)"),
    ("armadura_dark_lord", "Senor Oscuro (T5)"),
]

TEX_W, TEX_H = 256, 256
PPU_HERO = 4   # 4 texeles por unidad Blockbench (1:1 con K=4 en T.bake y cascos 3D super nitidos)
PPU_DET = 3    # piezas chicas/biseles


def h2rgb(hx):
    hx = hx.lstrip("#")
    return np.array([int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)], dtype=np.float32)


def ramp_rgb(hexes):
    return np.stack([h2rgb(x) for x in hexes], axis=0)


def sample_ramp(ramp, t):
    """Interpolacion suave continua sobre una rampa RGB (N, 3) para t en [0, 1]."""
    t = np.clip(t, 0.0, 1.0)
    n = len(ramp) - 1
    x = t * n
    i0 = np.clip(np.floor(x).astype(np.int32), 0, n - 1)
    f = (x - i0)[..., None]
    return ramp[i0] * (1.0 - f) + ramp[i0 + 1] * f


def make_rgba(rgb, alpha=None):
    h, w = rgb.shape[:2]
    out = np.zeros((h, w, 4), dtype=np.uint8)
    out[..., :3] = np.clip(np.round(rgb), 0, 255).astype(np.uint8)
    if alpha is None:
        out[..., 3] = 255
    else:
        out[..., 3] = np.clip(np.round(alpha * 255.0), 0, 255).astype(np.uint8)
    return out


def empty_glow(w, h):
    return np.zeros((h, w, 4), dtype=np.uint8)


def blend_over(dst, rgb, mask, alpha=1.0):
    """Mezcla suave rgb sobre dst[..., :3] donde mask > 0."""
    a = np.clip(mask * alpha, 0.0, 1.0)[..., None]
    dst[..., :3] = dst[..., :3] * (1.0 - a) + rgb * a


def add_glow_px(glow_arr, rgb, intensity):
    """Agrega glow fino y limpio en glow_arr (uint8 HxWx4)."""
    m = intensity > 0.25
    if not m.any():
        return
    c = np.clip(np.round(rgb), 0, 255).astype(np.uint8)
    glow_arr[m, :3] = c
    glow_arr[m, 3] = 255


def draw_aa_segment(canvas_mask, x0, y0, x1, y1, width=1.0):
    """Distancia suave a un segmento 2D sobre una grilla (h, w)."""
    h, w = canvas_mask.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    vx, vy = float(x1 - x0), float(y1 - y0)
    l2 = vx * vx + vy * vy
    if l2 < 1e-6:
        d = np.hypot(xx - x0, yy - y0)
    else:
        t = np.clip(((xx - x0) * vx + (yy - y0) * vy) / l2, 0.0, 1.0)
        px, py = x0 + t * vx, y0 + t * vy
        d = np.hypot(xx - px, yy - py)
    return np.clip(1.0 - (d - width * 0.45) / max(0.65, width * 0.65), 0.0, 1.0)


# ---------------------------------------------------------------------------
# Paletas profesionales con desplazamiento de matiz (frio en sombra, calido/vivo en luz)
# ---------------------------------------------------------------------------
SETS = [
    {
        "id": "colmena", "num": 1, "name": "Set de la Colmena", "origin": "Caza de aranas",
        "motif": "Casco abierto quitinoso, antenas curvas, ocelos rubi y patas",
        "helm_tag": "Casco abierto | Antenas curvas + ocelos en frente",
        "pri": ramp_rgb(["#0E0817", "#1B112E", "#2D1C4D", "#442B70", "#5F4094", "#8161B8", "#B296E0"]),
        "sec": ramp_rgb(["#090510", "#130B21", "#201338", "#311F52", "#463070", "#614791"]),
        "trim": ramp_rgb(["#36294A", "#574473", "#7F699E", "#AB96C9", "#D3C4EB", "#F2EBFC"]),
        "glow": ramp_rgb(["#4D0518", "#9E0B32", "#E6194B", "#FF5E88", "#FFD9E3"]),
        "outline": (14, 8, 23, 255),
    },
    {
        "id": "eclipse", "num": 2, "name": "Set del Eclipse", "origin": "Caza de lobos",
        "motif": "Capucha de lobo 3D (hocico, orejas, colmillos) y luna",
        "helm_tag": "Capucha lobo 3D | Hocico, orejas y colmillos",
        "pri": ramp_rgb(["#0D1320", "#182338", "#273857", "#3B527A", "#5571A0", "#7896C4", "#ACC4E6"]),
        "sec": ramp_rgb(["#090D17", "#121929", "#1E2840", "#2E3C5C", "#42537A", "#5E719B"]),
        "trim": ramp_rgb(["#383F4D", "#586275", "#7E8BA0", "#A8B4C7", "#CFD8E6", "#EFF4FA"]),
        "gold": ramp_rgb(["#4A2D06", "#82520C", "#C28318", "#EDB432", "#FFDF73", "#FFF7CC"]),
        "glow": ramp_rgb(["#693B04", "#BF720A", "#F5AA1C", "#FFDC59", "#FFF7C7"]),
        "outline": (13, 19, 32, 255),
    },
    {
        "id": "brasas", "num": 3, "name": "Set de las Brasas", "origin": "Caza del Nether",
        "motif": "Obsidiana biselada, cuernos 5 seg y magma fino",
        "helm_tag": "Yelmo volcanico | Cuernos curvos + magma",
        "pri": ramp_rgb(["#0E0910", "#1C1421", "#2D2133", "#403147", "#57455E", "#735F7A", "#9985A1"]),
        "sec": ramp_rgb(["#1C0B08", "#36140C", "#572011", "#7D3117", "#A6461D", "#CF642B"]),
        "trim": ramp_rgb(["#291612", "#47251D", "#6E3A2B", "#96513A", "#BD704F", "#E0966C"]),
        "glow": ramp_rgb(["#7A1303", "#CC3106", "#FA6A10", "#FFBC26", "#FFF5B8"]),
        "outline": (14, 9, 16, 255),
    },
    {
        "id": "vacio", "num": 4, "name": "Set del Vacio", "origin": "Caza del End",
        "motif": "Casco abierto, anillo orbital flotante y placas fracturadas",
        "helm_tag": "Casco abierto | Capucha + anillo flotante roto",
        "pri": ramp_rgb(["#090712", "#141024", "#21193B", "#312657", "#46377A", "#61509E", "#8775C7"]),
        "sec": ramp_rgb(["#0C0817", "#17102E", "#261A47", "#382766", "#4E388A", "#6A50B0"]),
        "trim": ramp_rgb(["#330E5C", "#591B96", "#832FD4", "#AB54F2", "#CF8EFF", "#EED6FF"]),
        "glow": ramp_rgb(["#05576E", "#0A96BA", "#22DEFA", "#94F5FF", "#FFFFFF"]),
        "outline": (9, 7, 18, 255),
    },
    {
        "id": "escarcha", "num": 5, "name": "Escarcha Eterna", "origin": "Cumbre Helada",
        "motif": "Casco abierto, cristales asimetricos y manto diagonal",
        "helm_tag": "Casco abierto | Tiara + escarcha asimetrica",
        "pri": ramp_rgb(["#0E1F38", "#19365C", "#275185", "#3B74B0", "#5697D4", "#82C0F0", "#C0E5FF"]),
        "sec": ramp_rgb(["#12233B", "#1E395E", "#2E5485", "#4372A8", "#5E93CC", "#87BCE8"]),
        "trim": ramp_rgb(["#537391", "#7EA3C2", "#AACBE3", "#CFE8F7", "#EBF6FF", "#FFFFFF"]),
        "glow": ramp_rgb(["#0A6E9E", "#14B2E8", "#59EBFF", "#BFFAFF", "#FFFFFF"]),
        "outline": (14, 31, 56, 255),
    },
    {
        "id": "tormenta", "num": 6, "name": "Tormenta", "origin": "Caza de tormenta",
        "motif": "Cobalto y oro, alas de 5 plumas y rayos finos",
        "helm_tag": "Yelmo valquiria | Alas 5 plumas + cresta",
        "pri": ramp_rgb(["#0C1838", "#162C63", "#21428F", "#305DC2", "#477CE8", "#70A1FA", "#A8C8FF"]),
        "sec": ramp_rgb(["#0B122B", "#142147", "#20346B", "#304B94", "#4565B8", "#6586D9"]),
        "trim": ramp_rgb(["#4A2C06", "#82510C", "#BF7F15", "#EBB228", "#FFDB63", "#FFF5BF"]),
        "glow": ramp_rgb(["#076BA3", "#12AEEB", "#5CEBFF", "#C2FAFF", "#FFFFFF"]),
        "outline": (12, 24, 56, 255),
    },
    {
        "id": "paladin_solar", "num": 7, "name": "Paladin Solar", "origin": "Santuario",
        "motif": "Casco abierto, aureola solar en abanico y alas chicas",
        "helm_tag": "Casco abierto | Aureola solar + alas chicas",
        "pri": ramp_rgb(["#4D4438", "#756A5A", "#A19684", "#C9C0AF", "#E3DDD0", "#F4F0E8", "#FFFFFF"]),
        "sec": ramp_rgb(["#2B1C12", "#472E1E", "#66432C", "#875B3D", "#A87654", "#C79673"]),
        "trim": ramp_rgb(["#4F3005", "#8A580B", "#C78716", "#F0B62B", "#FFDE66", "#FFF6C4"]),
        "sash": ramp_rgb(["#4A0E12", "#781820", "#A62630", "#CC3B42", "#E86464", "#FFB2A8"]),
        "glow": ramp_rgb(["#8F3D04", "#DC780A", "#FFB21A", "#FFE56B", "#FFFCE3"]),
        "outline": (54, 42, 26, 255),
    },
    {
        "id": "nigromante", "num": 8, "name": "Nigromante", "origin": "Tumba / Minas",
        "motif": "Capucha 3D, calaveras 3D reales, costillas y jirones",
        "helm_tag": "Capucha gotica | Ojos esmeralda en sombra",
        "pri": ramp_rgb(["#090B10", "#131721", "#1F2636", "#2E384D", "#414E66", "#5A6985", "#7C8CA8"]),
        "sec": ramp_rgb(["#0C1018", "#171D2B", "#252E42", "#36435E", "#4B5B7D", "#66789E"]),
        "trim": ramp_rgb(["#4A4338", "#736A5A", "#9E947F", "#C7BD9F", "#E6DEC6", "#FAF5E6"]),
        "glow": ramp_rgb(["#054A26", "#0D914A", "#22E078", "#7AFFB6", "#E3FFEF"]),
        "outline": (9, 11, 16, 255),
    },
    {
        "id": "reliquia_antigua", "num": 9, "name": "Reliquia Antigua", "origin": "Exploracion",
        "motif": "Piedra tallada agrietada, hilos de musgo 3D y runas",
        "helm_tag": "Templo escalonado | Piedra, runas y musgo 3D",
        "pri": ramp_rgb(["#1B201E", "#2F3633", "#46504B", "#616E67", "#7E8E85", "#9EAD9F", "#C2CFC6"]),
        "sec": ramp_rgb(["#141817", "#242A27", "#363F3B", "#4B5751", "#64736C", "#809088"]),
        "trim": ramp_rgb(["#123015", "#205224", "#337D36", "#4DA84B", "#78CF6D", "#B2F0A5"]),
        "glow": ramp_rgb(["#6B3F04", "#BD770A", "#F5B51E", "#FFE266", "#FFF8C9"]),
        "outline": (27, 32, 30, 255),
    },
    {
        "id": "golem_hierro", "num": 10, "name": "Golem de Hierro", "origin": "Coleccion Mineria",
        "motif": "Placas apiladas, remaches 3D reales y nucleo rojo",
        "helm_tag": "Yelmo horno | Visor rojo, pernos y remaches",
        "pri": ramp_rgb(["#181D26", "#2B3340", "#424E60", "#5E6D82", "#7E8FA6", "#A4B4C9", "#D4DFED"]),
        "sec": ramp_rgb(["#1D1512", "#33241F", "#4D372F", "#694D42", "#876659", "#A88475"]),
        "trim": ramp_rgb(["#252C38", "#3F4A5C", "#5E6E85", "#8697B0", "#B3C2D6", "#E6EEF8"]),
        "glow": ramp_rgb(["#5E040C", "#B00C1A", "#ED1F30", "#FF6E78", "#FFDCE0"]),
        "outline": (24, 29, 38, 255),
    },
    {
        "id": "espectro", "num": 11, "name": "Espectro", "origin": "Raro de noche",
        "motif": "Capucha curva, craneo 3D esculpido con mandibula y tiras",
        "helm_tag": "Craneo 3D esculpido | Capucha + mandibula",
        "pri": ramp_rgb(["#080A12", "#121624", "#1D243A", "#2C3654", "#3F4C73", "#586894", "#798AB8"]),
        "sec": ramp_rgb(["#0C101C", "#161D30", "#242E4A", "#36446B", "#4C5E8F", "#687CB0"]),
        "trim": ramp_rgb(["#3E4759", "#606E85", "#8897B0", "#B4C2D6", "#DCE6F2", "#F5F9FF"]),
        "glow": ramp_rgb(["#5E7C99", "#8BB3D6", "#BDE0FF", "#E6F4FF", "#FFFFFF"]),
        "outline": (8, 10, 18, 255),
    },
    {
        "id": "dragon_estelar", "num": 12, "name": "Dragon Estelar", "origin": "Jefe del End",
        "motif": "Yelmo dragon elegante con cuernos atras, placas y constelaciones",
        "helm_tag": "Yelmo dragon pulido | Cuernos largos hacia atras",
        "pri": ramp_rgb(["#0B081F", "#17113D", "#271E61", "#3B2E8A", "#5445B8", "#7465DE", "#A196FA"]),
        "sec": ramp_rgb(["#140929", "#26124A", "#3D1E73", "#5A2E9E", "#7B44CC", "#A36CF0"]),
        "trim": ramp_rgb(["#2E1154", "#501E8C", "#7732C4", "#9E52EB", "#C987FF", "#ECD0FF"]),
        "glow": ramp_rgb(["#076B94", "#14B2E8", "#61ECFF", "#C2FAFF", "#FFFFFF"]),
        "outline": (11, 8, 31, 255),
    },
]


# ---------------------------------------------------------------------------
# Pintores vectorizados de alta calidad (degradados suaves, biseles, cero ruido)
# ---------------------------------------------------------------------------
def _coords(w, h):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    fx = xx / max(1.0, w - 1.0)
    fy = yy / max(1.0, h - 1.0)
    return xx, yy, fx, fy


def paint_metal_plate(w, h, r, sheen=True, trim_r=None, trim_edges=(),
                      bevel=True, inset=False, wear=True, dark_seam=True):
    """Placa metalica forjada con degradado suave continuo (luz arriba-izq, sombra abajo-der),
    brillo especular diagonal, biseles limpios y desgaste sutil en bordes (sin ruido)."""
    xx, yy, fx, fy = _coords(w, h)
    # Iluminacion direccional suave (arriba-izq -> abajo-der) + suave curvatura cilindrica
    curve = 0.14 * np.cos((fx - 0.42) * math.pi)
    val = 0.78 - 0.44 * fy - 0.22 * fx + curve
    if sheen and w >= 6 and h >= 6:
        # Brillo especular diagonal ancho + nucleo fino
        diag = (fx * 0.82 + fy * 0.57) - 0.48
        spec = np.exp(-(diag * diag) / 0.018) * 0.22 + np.exp(-(diag * diag) / 0.0035) * 0.14
        val = val + spec
    rgb = sample_ramp(r, val)

    # Desgaste sutil y limpio a lo largo de aristas superiores (no manchas aleatorias)
    if wear and w >= 8 and h >= 8:
        top_wear = np.exp(-((yy - 1.0) ** 2) / 1.2) * (0.5 + 0.5 * np.sin(xx * 0.65)) * 0.14
        rgb = rgb * (1.0 - top_wear[..., None]) + r[-1] * top_wear[..., None]

    # Bisel luminoso arriba/izquierda + sombra oscura abajo/derecha (1px limpio)
    if bevel and w >= 4 and h >= 4:
        hi = sample_ramp(r, np.array(0.92))
        mid_hi = sample_ramp(r, np.array(0.76))
        sh = sample_ramp(r, np.array(0.18 if dark_seam else 0.26))
        sh_deep = sample_ramp(r, np.array(0.08 if dark_seam else 0.18))
        rgb[0, :] = rgb[0, :] * 0.35 + hi * 0.65
        rgb[:, 0] = rgb[:, 0] * 0.45 + mid_hi * 0.55
        rgb[-1, :] = rgb[-1, :] * 0.30 + sh_deep * 0.70
        rgb[:, -1] = rgb[:, -1] * 0.35 + sh * 0.65
        if w >= 8 and h >= 8:
            rgb[1, 1:-1] = rgb[1, 1:-1] * 0.65 + hi * 0.35
            rgb[-2, 1:-1] = rgb[-2, 1:-1] * 0.70 + sh * 0.30

    if inset and w >= 12 and h >= 12:
        m = 3
        sh = sample_ramp(r, np.array(0.10))
        hi = sample_ramp(r, np.array(0.86))
        rgb[m, m:-m] = sh
        rgb[m:-m, m] = sh * 0.8 + rgb[m:-m, m] * 0.2
        rgb[-m - 1, m:-m] = hi * 0.6 + rgb[-m - 1, m:-m] * 0.4
        rgb[m:-m, -m - 1] = hi * 0.45 + rgb[m:-m, -m - 1] * 0.55

    if trim_r is not None and trim_edges:
        t_val = 0.85 - 0.38 * fy - 0.18 * fx
        t_rgb = sample_ramp(trim_r, t_val)
        t_hi = sample_ramp(trim_r, np.array(0.96))
        t_dk = sample_ramp(trim_r, np.array(0.16))
        thk = 2 if min(w, h) >= 10 else 1
        if "top" in trim_edges and h >= 5:
            rgb[:thk, :] = t_rgb[:thk, :]
            rgb[0, :] = t_rgb[0, :] * 0.45 + t_hi * 0.55
            if h > thk + 1:
                rgb[thk, :] = rgb[thk, :] * 0.45 + r[0] * 0.55
        if "bottom" in trim_edges and h >= 5:
            rgb[-thk:, :] = t_rgb[-thk:, :]
            rgb[-1, :] = t_rgb[-1, :] * 0.45 + t_dk * 0.55
            if h > thk + 1:
                rgb[-thk - 1, :] = rgb[-thk - 1, :] * 0.5 + r[0] * 0.5
        if "frame" in trim_edges and w >= 8 and h >= 8:
            rgb[:thk, :] = t_rgb[:thk, :]
            rgb[-thk:, :] = t_rgb[-thk:, :]
            rgb[:, :thk] = t_rgb[:, :thk]
            rgb[:, -thk:] = t_rgb[:, -thk:]
            rgb[0, :] = t_rgb[0, :] * 0.4 + t_hi * 0.6
            rgb[:, 0] = t_rgb[:, 0] * 0.5 + t_hi * 0.5
            rgb[-1, :] = t_rgb[-1, :] * 0.4 + t_dk * 0.6
            rgb[:, -1] = t_rgb[:, -1] * 0.4 + t_dk * 0.6
            if w >= 12 and h >= 12:
                rgb[thk, thk:-thk] = rgb[thk, thk:-thk] * 0.4 + r[0] * 0.6
                rgb[thk:-thk, thk] = rgb[thk:-thk, thk] * 0.5 + r[0] * 0.5

    return make_rgba(rgb), empty_glow(w, h)


def paint_chainmail(w, h, r):
    """Cota de malla oscura sutil y limpia para capa interior bajo placas."""
    xx, yy, fx, fy = _coords(w, h)
    # Anillos suaves entrelazados de bajo contraste (no compiten con las placas 3D encima)
    ring = 0.5 + 0.5 * np.sin((xx + (yy % 2) * 1.2) * math.pi * 0.85) * np.cos(yy * math.pi * 0.85)
    val = 0.24 - 0.10 * fy - 0.05 * fx + 0.14 * ring
    rgb = sample_ramp(r, val)
    return make_rgba(rgb), empty_glow(w, h)


def paint_cloth(w, h, r, trim_r=None, folds=3, tattered=False, wisp_glow=None, v_taper=False):
    """Tela/capa/capucha con pliegues suaves continuos, hem opcional y jirones organicos."""
    xx, yy, fx, fy = _coords(w, h)
    # Pliegues suaves con ligera apertura hacia abajo
    phase = (fx - 0.5) * (1.0 - 0.18 * fy) * folds * math.pi * 2.0
    wave = np.sin(phase)
    crest = np.maximum(0.0, wave) ** 1.4
    trough = np.maximum(0.0, -wave) ** 1.3
    val = 0.48 + 0.24 * crest - 0.24 * trough - 0.20 * fy - 0.08 * fx
    rgb = sample_ramp(r, val)
    alpha = np.ones((h, w), dtype=np.float32)
    glow = empty_glow(w, h)

    # Sombra suave en el cuello/borde superior y costura
    if h >= 6:
        rgb[0, :] = rgb[0, :] * 0.65 + sample_ramp(r, np.array(0.75)) * 0.35

    if trim_r is not None and not tattered and h >= 8:
        thk = 2 if h >= 14 else 1
        t_val = 0.80 - 0.25 * fx + 0.14 * wave
        t_rgb = sample_ramp(trim_r, t_val)
        rgb[-thk - 1:-1, :] = t_rgb[-thk - 1:-1, :]
        rgb[-thk - 2, :] = rgb[-thk - 2, :] * 0.45 + r[0] * 0.55
        rgb[-1, :] = t_rgb[-1, :] * 0.45 + trim_r[0] * 0.55

    if v_taper and w >= 6 and h >= 8:
        # Caida elegante en V en el tercio inferior
        half_w = 1.0 - np.clip((fy - 0.58) / 0.42, 0.0, 1.0) * 0.85
        inside = np.abs(fx - 0.5) * 2.0 <= half_w
        alpha = np.where(inside, 1.0, 0.0)
        # Borde sutil en el contorno V
        edge = inside & (np.abs(fx - 0.5) * 2.0 > half_w - 0.16)
        if trim_r is not None:
            rgb[edge] = sample_ramp(trim_r, np.array(0.72))
        else:
            rgb[edge] = rgb[edge] * 0.55

    if tattered and h >= 8:
        # Jirones puntiagudos organicos (asimetricos, suaves, no rectangulares)
        edge_y = 0.72 + 0.22 * np.sin(fx * math.pi * 5.0 + 0.4) * np.cos(fx * math.pi * 2.5) + 0.06 * np.sin(fx * math.pi * 11.0)
        keep = fy <= edge_y
        alpha = np.where(keep, alpha, 0.0)
        fray = keep & (fy > edge_y - 0.08)
        rgb[fray] = rgb[fray] * 0.65

    if wisp_glow is not None and h >= 10 and w >= 6:
        # Bruma espectral FINA y suave solo en el borde inferior (cero puntos sueltos arriba)
        fade_y = np.clip((fy - 0.72) / 0.28, 0.0, 1.0) ** 1.8 * alpha
        wave_wisp = (0.50 + 0.50 * np.sin(fx * math.pi * 4.0 + fy * 3.0)) * fade_y
        blend_over(rgb, sample_ramp(wisp_glow, np.array(0.62)), wave_wisp, 0.42)
        add_glow_px(glow, sample_ramp(wisp_glow, np.array(0.74)), np.where(fade_y > 0.65, wave_wisp * 0.85, 0.0))

    return make_rgba(rgb, alpha), glow


def paint_fur(w, h, r):
    """Pelaje suave en mechones solapados organicos (cero rayas de codigo de barras)."""
    xx, yy, fx, fy = _coords(w, h)
    # Multi-capa de mechones suaves en ondas escalonadas (escala suave para PPU=4)
    sx = xx / max(3.0, w / 4.2)
    sy = yy / max(4.0, h / 3.0)
    row = np.floor(sy)
    lx = (sx + (row % 2) * 0.5) % 1.0
    ly = sy % 1.0
    # Forma de mechon suave (U redondeada apuntando abajo)
    tuft = 1.0 - ((lx - 0.5) * 1.9) ** 2 - (ly - 0.25) ** 2 * 0.85
    # Mecha secundaria mas fina para naturalidad organica
    fine = 0.10 * np.sin(xx * 0.95 + np.sin(yy * 0.35) * 1.4)
    val = 0.58 - 0.28 * fy - 0.10 * fx + 0.24 * np.clip(tuft, -0.6, 0.8) + fine
    rgb = sample_ramp(r, val)
    # Borde superior mullido iluminado
    if h >= 5:
        rgb[0, :] = rgb[0, :] * 0.45 + sample_ramp(r, np.array(0.90)) * 0.55
    return make_rgba(rgb), empty_glow(w, h)


def paint_chitin(w, h, r, trim_r=None):
    """Quitina de arana brillante con banda especular iridiscente curva y segmentos suaves."""
    xx, yy, fx, fy = _coords(w, h)
    # Curvatura abovedada brillante tipo caparazon
    dome = 1.0 - 0.75 * ((fx - 0.42) ** 2 + (fy - 0.38) ** 2)
    spec_band = np.exp(-((fx * 0.65 + fy * 0.75 - 0.42) ** 2) / 0.012) * 0.34
    val = 0.28 + 0.42 * np.clip(dome, 0.0, 1.0) + spec_band - 0.16 * fy
    rgb = sample_ramp(r, val)
    # Crestas suaves horizontales de quitina si es alto
    if h >= 14:
        for ry in (int(h * 0.36), int(h * 0.68)):
            rgb[ry, 1:-1] = rgb[ry, 1:-1] * 0.35 + r[0] * 0.65
            if ry + 1 < h:
                rgb[ry + 1, 1:-1] = rgb[ry + 1, 1:-1] * 0.55 + r[-1] * 0.45
    if trim_r is not None and w >= 6 and h >= 6:
        rgb[0, :] = rgb[0, :] * 0.35 + sample_ramp(trim_r, np.array(0.85)) * 0.65
        rgb[-1, :] = rgb[-1, :] * 0.35 + r[0] * 0.65
    return make_rgba(rgb), empty_glow(w, h)


def paint_obsidian_magma(w, h, obs_r, glow_r, veins=True, branches=True):
    """Obsidiana volcanica oscura con biseles limpios y fisuras de magma FINAS."""
    base_rgba, glow = paint_metal_plate(w, h, obs_r, sheen=True, bevel=True, wear=False)
    if not veins or w < 6 or h < 6:
        return base_rgba, glow
    rgb = base_rgba[..., :3].astype(np.float32)
    # Fisura sinuosa organica (no recta)
    pts = []
    steps = max(4, h // 5)
    for i in range(steps + 1):
        t = i / steps
        x = w * (0.5 + 0.18 * math.sin(t * math.pi * 2.1 + 0.5))
        y = 1.5 + t * (h - 3.0)
        pts.append((x, y))
    core_m = np.zeros((h, w), dtype=np.float32)
    halo_m = np.zeros((h, w), dtype=np.float32)
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        core_m = np.maximum(core_m, draw_aa_segment(core_m, x0, y0, x1, y1, width=0.65))
        halo_m = np.maximum(halo_m, draw_aa_segment(halo_m, x0, y0, x1, y1, width=1.8))
    if branches and w >= 12 and h >= 12:
        mid = pts[len(pts) // 2]
        for bx, by in ((w * 0.20, h * 0.34), (w * 0.80, h * 0.64)):
            core_m = np.maximum(core_m, draw_aa_segment(core_m, mid[0], mid[1], bx, by, width=0.50) * 0.80)
            halo_m = np.maximum(halo_m, draw_aa_segment(halo_m, mid[0], mid[1], bx, by, width=1.4) * 0.72)
    blend_over(rgb, sample_ramp(glow_r, np.array(0.14)), halo_m, 0.78)
    blend_over(rgb, sample_ramp(glow_r, np.array(0.62)), core_m, 0.92)
    hot = np.clip((core_m - 0.50) / 0.50, 0.0, 1.0)
    blend_over(rgb, sample_ramp(glow_r, np.array(0.95)), hot, 0.95)
    add_glow_px(glow, sample_ramp(glow_r, np.array(0.72)), core_m * 0.80)
    add_glow_px(glow, sample_ramp(glow_r, np.array(0.96)), hot)
    return make_rgba(rgb), glow


def paint_crystal(w, h, base_r, glow_r):
    """Cristal facetado con planos diagonales limpios y arista luminosa fina."""
    xx, yy, fx, fy = _coords(w, h)
    # Tres facetas geometricas limpias con degradado suave dentro de cada faceta
    diag = (fx - 0.5) * 1.15 - (fy - 0.45) * 0.7
    f1 = diag < -0.18
    f2 = (diag >= -0.18) & (diag < 0.22)
    val = np.where(f1, 0.24 + 0.18 * (1.0 - fy),
          np.where(f2, 0.58 + 0.22 * (1.0 - fy) - 0.10 * fx,
                       0.82 + 0.16 * (1.0 - fy)))
    rgb = sample_ramp(base_r, val)
    # Tinte cristalino luminoso en la faceta iluminada
    lit = np.clip((diag + 0.10) * 1.4, 0.0, 1.0) * (1.0 - 0.45 * fy)
    blend_over(rgb, sample_ramp(glow_r, np.array(0.70)), lit, 0.55)
    glow = empty_glow(w, h)
    # Arista central fina brillante + filo superior
    ridge = draw_aa_segment(np.zeros((h, w), np.float32), w * 0.18, 1.0, w * 0.82, h - 2.0, width=0.8)
    blend_over(rgb, sample_ramp(glow_r, np.array(0.96)), ridge, 0.85)
    add_glow_px(glow, sample_ramp(glow_r, np.array(0.85)), ridge * 0.75)
    if w >= 4 and h >= 4:
        rgb[0, :] = sample_ramp(glow_r, np.array(0.94))
        rgb[-1, :] = sample_ramp(base_r, np.array(0.14))
    return make_rgba(rgb), glow


def paint_stone_carved(w, h, stone_r, moss_r, glow_r, rune=False, moss=True):
    """Piedra tallada de templo: bloques limpios, grietas finas, musgo suave y runas doradas finas."""
    xx, yy, fx, fy = _coords(w, h)
    # Degradado mineral suave (sin manchas ruidosas)
    macro = 0.07 * np.sin(fx * math.pi * 2.2) * np.cos(fy * math.pi * 1.8)
    val = 0.68 - 0.34 * fy - 0.16 * fx + macro
    rgb = sample_ramp(stone_r, val)
    glow = empty_glow(w, h)

    # Juntas limpias de sillares tallados + bisel superior de cada hilada
    if h >= 12:
        step = max(8, h // 3)
        for sy in range(step, h - 3, step):
            rgb[sy, :] = sample_ramp(stone_r, np.array(0.10))
            if sy + 1 < h:
                rgb[sy + 1, :] = rgb[sy + 1, :] * 0.45 + sample_ramp(stone_r, np.array(0.82)) * 0.55
            # Junta vertical alternada
            vx = int(w * (0.33 if (sy // step) % 2 == 0 else 0.66))
            y_hi = min(h, sy + step)
            rgb[sy:y_hi, vx] = sample_ramp(stone_r, np.array(0.12))
            if vx + 1 < w:
                rgb[sy:y_hi, vx + 1] = rgb[sy:y_hi, vx + 1] * 0.55 + sample_ramp(stone_r, np.array(0.78)) * 0.45

    # Grieta tallada fina diagonal (1px oscura + 1px luz)
    if w >= 10 and h >= 10:
        cr = draw_aa_segment(np.zeros((h, w), np.float32), w * 0.18, h * 0.25, w * 0.44, h * 0.52, width=0.6)
        cr_hi = draw_aa_segment(np.zeros((h, w), np.float32), w * 0.18 + 1, h * 0.25 + 1, w * 0.44 + 1, h * 0.52 + 1, width=0.55)
        blend_over(rgb, sample_ramp(stone_r, np.array(0.84)), cr_hi, 0.55)
        blend_over(rgb, sample_ramp(stone_r, np.array(0.06)), cr, 0.85)

    # Biseles exteriores de la pieza de piedra
    if w >= 4 and h >= 4:
        rgb[0, :] = rgb[0, :] * 0.4 + sample_ramp(stone_r, np.array(0.88)) * 0.6
        rgb[-1, :] = rgb[-1, :] * 0.35 + sample_ramp(stone_r, np.array(0.10)) * 0.65
        rgb[:, 0] = rgb[:, 0] * 0.5 + sample_ramp(stone_r, np.array(0.75)) * 0.5
        rgb[:, -1] = rgb[:, -1] * 0.4 + sample_ramp(stone_r, np.array(0.14)) * 0.6

    # Musgo organico cayendo suavemente desde arriba (sin cuadros ni ruido)
    if moss and w >= 6 and h >= 8:
        drip = 0.16 + 0.14 * np.sin(fx * math.pi * 3.2 + 0.6) + 0.08 * np.cos(fx * math.pi * 6.4)
        drip = np.clip(drip, 0.04, 0.40)
        in_moss = fy < drip
        m_val = 0.82 - 0.55 * (fy / np.maximum(0.05, drip)) - 0.15 * fx
        m_rgb = sample_ramp(moss_r, m_val)
        # Sombra sutil bajo el borde del musgo
        under = (fy >= drip) & (fy < drip + 0.06)
        rgb[under] = rgb[under] * 0.72
        rgb[in_moss] = m_rgb[in_moss]

    # Runa dorada FINA grabada en hueco (1px oscuro alrededor + nucleo dorado fino)
    if rune and w >= 12 and h >= 14:
        cx, cy = w * 0.5, h * 0.56
        s = min(w, h) * 0.22
        segs = [
            (cx, cy - s * 1.15, cx, cy + s * 1.15),
            (cx - s * 0.75, cy - s * 0.75, cx + s * 0.75, cy - s * 0.75),
            (cx - s * 0.7, cy, cx, cy - s * 0.55),
            (cx + s * 0.7, cy, cx, cy - s * 0.55),
            (cx - s * 0.55, cy + s * 0.85, cx, cy + s * 0.35),
            (cx + s * 0.55, cy + s * 0.85, cx, cy + s * 0.35),
        ]
        rm = np.zeros((h, w), dtype=np.float32)
        rh = np.zeros((h, w), dtype=np.float32)
        for x0, y0, x1, y1 in segs:
            rm = np.maximum(rm, draw_aa_segment(rm, x0, y0, x1, y1, width=0.8))
            rh = np.maximum(rh, draw_aa_segment(rh, x0, y0, x1, y1, width=2.0))
        blend_over(rgb, sample_ramp(stone_r, np.array(0.06)), rh, 0.75)
        blend_over(rgb, sample_ramp(glow_r, np.array(0.76)), rm, 0.95)
        add_glow_px(glow, sample_ramp(glow_r, np.array(0.86)), rm)

    return make_rgba(rgb), glow


def paint_scales_smooth(w, h, scale_r, glow_r=None, constellations=False):
    """Escamas de dragon grandes, limpias y suavemente sombreadas (cero estatica 4x4)."""
    xx, yy, fx, fy = _coords(w, h)
    # Escamas limpias de ~6-7 pixeles (perfecto a PPU=4!)
    sw, sh = 6.5, 6.0
    row = np.floor(yy / sh)
    lx = ((xx + (row % 2) * (sw * 0.5)) % sw) / sw - 0.5   # -0.5..0.5
    ly = (yy % sh) / sh                                     # 0..1
    # Cada escama: escudo suavemente abovedado con borde inferior oscuro y centro luminoso arriba-izq
    dist = np.hypot(lx * 1.65, (ly - 0.32) * 1.25)
    scale_shade = np.clip(1.0 - dist * 0.85, 0.0, 1.0)
    rim = (dist > 0.76) & (ly > 0.35)
    hi = np.exp(-(((lx + 0.14) ** 2 + (ly - 0.22) ** 2) / 0.06)) * 0.25
    val = 0.22 + 0.54 * scale_shade + hi - 0.16 * fy - 0.08 * fx
    val = np.where(rim, val * 0.38, val)
    rgb = sample_ramp(scale_r, val)
    glow = empty_glow(w, h)

    if constellations and glow_r is not None and w >= 14 and h >= 14:
        pts = [(w * 0.26, h * 0.26), (w * 0.52, h * 0.42), (w * 0.76, h * 0.28), (w * 0.50, h * 0.70)]
        lm = np.zeros((h, w), dtype=np.float32)
        for i in range(len(pts) - 1):
            lm = np.maximum(lm, draw_aa_segment(lm, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], width=0.55))
        blend_over(rgb, sample_ramp(glow_r, np.array(0.45)), lm, 0.65)
        add_glow_px(glow, sample_ramp(glow_r, np.array(0.55)), lm * 0.65)
        for sx, sy in pts:
            d = np.hypot(xx - sx, yy - sy)
            star = np.exp(-(d * d) / 1.4)
            blend_over(rgb, sample_ramp(glow_r, np.array(0.95)), star, 0.95)
            add_glow_px(glow, sample_ramp(glow_r, np.array(0.98)), star)

    return make_rgba(rgb), glow


def paint_bone(w, h, bone_r, cracks=True):
    """Hueso antiguo esculpido con curvatura organica suave y grietas finas."""
    xx, yy, fx, fy = _coords(w, h)
    cyl = np.cos((fx - 0.45) * math.pi * 0.95)
    val = 0.36 + 0.44 * np.clip(cyl, 0.0, 1.0) - 0.22 * fy
    rgb = sample_ramp(bone_r, val)
    if w >= 4 and h >= 4:
        rgb[0, :] = rgb[0, :] * 0.45 + sample_ramp(bone_r, np.array(0.92)) * 0.55
        rgb[-1, :] = rgb[-1, :] * 0.4 + sample_ramp(bone_r, np.array(0.14)) * 0.6
    if cracks and w >= 10 and h >= 10:
        cr = draw_aa_segment(np.zeros((h, w), np.float32), w * 0.25, h * 0.15, w * 0.42, h * 0.48, width=0.55)
        blend_over(rgb, sample_ramp(bone_r, np.array(0.10)), cr, 0.75)
    return make_rgba(rgb), empty_glow(w, h)


def paint_feather(w, h, main_r, edge_r, glow_r=None):
    """Pluma esculpida con raquis luminoso y barbas diagonales suaves."""
    xx, yy, fx, fy = _coords(w, h)
    # Raquis central diagonal + barbas finas suaves
    barbs = 0.07 * np.sin((fx * 2.5 + fy * 4.5) * math.pi * 2.0)
    val = 0.84 - 0.38 * fy - 0.20 * fx + barbs
    rgb = sample_ramp(main_r, val)
    glow = empty_glow(w, h)
    # Raquis brillante
    quill = draw_aa_segment(np.zeros((h, w), np.float32), w * 0.20, h * 0.92, w * 0.78, h * 0.08, width=0.85)
    blend_over(rgb, sample_ramp(edge_r, np.array(0.92)), quill, 0.85)
    if glow_r is not None:
        add_glow_px(glow, sample_ramp(glow_r, np.array(0.85)), quill * 0.75)
    if w >= 4 and h >= 4:
        rgb[:, 0] = sample_ramp(edge_r, np.array(0.88))
        rgb[0, :] = sample_ramp(edge_r, np.array(0.96))
        rgb[:, -1] = sample_ramp(main_r, np.array(0.18))
    return make_rgba(rgb), glow


def paint_lightning_metal(w, h, pri_r, gold_r, glow_r):
    """Placa cobalto con marco dorado y rayo electrico FINO (glowmask delicado)."""
    base_rgba, glow = paint_metal_plate(w, h, pri_r, sheen=True, trim_r=gold_r, trim_edges=("frame",))
    if w < 10 or h < 12:
        return base_rgba, glow
    rgb = base_rgba[..., :3].astype(np.float32)
    pts = [
        (w * 0.56, h * 0.14),
        (w * 0.38, h * 0.38),
        (w * 0.58, h * 0.50),
        (w * 0.40, h * 0.74),
        (w * 0.52, h * 0.88),
    ]
    cm = np.zeros((h, w), dtype=np.float32)
    hm = np.zeros((h, w), dtype=np.float32)
    for i in range(len(pts) - 1):
        cm = np.maximum(cm, draw_aa_segment(cm, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], width=0.85))
        hm = np.maximum(hm, draw_aa_segment(hm, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], width=2.2))
    blend_over(rgb, sample_ramp(glow_r, np.array(0.45)), hm, 0.55)
    blend_over(rgb, sample_ramp(glow_r, np.array(0.95)), cm, 0.95)
    add_glow_px(glow, sample_ramp(glow_r, np.array(0.92)), cm)
    return make_rgba(rgb), glow


def paint_brushed_iron(w, h, iron_r, inset=False):
    """Acero forjado industrial limpio para Golem (cero ruido, degradado suave y biseles nitidos)."""
    base_rgba, glow = paint_metal_plate(w, h, iron_r, sheen=True, bevel=True, inset=inset, wear=True)
    if w >= 10 and h >= 10:
        rgb = base_rgba[..., :3].astype(np.float32)
        xx, yy, fx, fy = _coords(w, h)
        # Ligera direccion de cepillado horizontal muy sutil (no ruido!)
        brush = 0.025 * np.sin(yy * 1.4)
        rgb = np.clip(rgb + brush[..., None] * 255.0, 0, 255)
        base_rgba = make_rgba(rgb)
    return base_rgba, glow


def paint_gem_on_plate(base_rgba, glow, cx, cy, rx, ry, glow_r, bezel_r=None):
    """Agrega una gema/nucleo facetado limpio con bisel metalico y glowmask SOLO en el nucleo."""
    h, w = base_rgba.shape[:2]
    xx, yy = np.mgrid[0:h, 0:w].astype(np.float32)
    rgb = base_rgba[..., :3].astype(np.float32)
    dx = (xx - cx) / max(0.8, rx)
    dy = (yy - cy) / max(0.8, ry)
    d = np.hypot(dx, dy)
    if bezel_r is not None:
        bez = (d >= 0.95) & (d <= 1.48)
        bval = np.clip(0.75 - 0.35 * dy - 0.20 * dx, 0.1, 0.95)
        brgb = sample_ramp(bezel_r, bval)
        rgb[bez] = brgb[bez]
    inside = d <= 1.0
    gval = np.clip(0.95 - 0.65 * d - 0.18 * (dx + dy), 0.15, 1.0)
    grgb = sample_ramp(glow_r, gval)
    rgb[inside] = grgb[inside]
    # Brillo especular fino arriba-izq
    spec = np.exp(-(((dx + 0.32) ** 2 + (dy + 0.32) ** 2) / 0.12)) * inside
    blend_over(rgb, np.array([255.0, 255.0, 255.0]), spec, 0.9)
    # Glowmask solo en el centro brillante (no un bloque grande!)
    g_core = np.clip((0.72 - d) / 0.45, 0.0, 1.0)
    add_glow_px(glow, sample_ramp(glow_r, np.array(0.88)), g_core)
    return make_rgba(rgb, base_rgba[..., 3].astype(np.float32) / 255.0), glow


def paint_slit_eyes(base_rgba, glow, glow_r, ey_frac=0.52, sep_frac=0.22,
                    len_frac=0.20, tilt=0.28, dark_void=True, void_bounds=None):
    """Pinta ojos rasgados feroces y FINOS en sombra profunda (estilo Destructor / Manto Mortal)."""
    h, w = base_rgba.shape[:2]
    rgb = base_rgba[..., :3].astype(np.float32)
    xx, yy = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = w * 0.5, h * ey_frac
    if dark_void:
        if void_bounds is None:
            x0, y0, x1, y1 = int(w * 0.16), int(h * (ey_frac - 0.14)), int(w * 0.84), int(h * (ey_frac + 0.14))
        else:
            x0, y0, x1, y1 = void_bounds
        rgb[max(0, y0):min(h, y1), max(0, x0):min(w, x1)] = np.array([7.0, 7.0, 11.0])
    em = np.zeros((h, w), dtype=np.float32)
    hm = np.zeros((h, w), dtype=np.float32)
    for side in (-1.0, 1.0):
        ix = cx + side * w * (sep_frac - len_frac * 0.45)
        ox = cx + side * w * (sep_frac + len_frac * 0.55)
        iy = cy + h * 0.025
        oy = cy - h * (0.045 * tilt)
        em = np.maximum(em, draw_aa_segment(em, ix, iy, ox, oy, width=max(1.0, h * 0.048)))
        hm = np.maximum(hm, draw_aa_segment(hm, ix, iy, ox, oy, width=max(2.0, h * 0.10)))
    blend_over(rgb, sample_ramp(glow_r, np.array(0.28)), hm, 0.55)
    blend_over(rgb, sample_ramp(glow_r, np.array(0.88)), em, 0.98)
    hot = np.clip((em - 0.55) / 0.45, 0.0, 1.0)
    blend_over(rgb, sample_ramp(glow_r, np.array(0.98)), hot, 0.95)
    add_glow_px(glow, sample_ramp(glow_r, np.array(0.92)), em)
    return make_rgba(rgb, base_rgba[..., 3].astype(np.float32) / 255.0), glow


def paint_void_face(w, h, dark_col=(6, 7, 11)):
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    rgb[:] = np.array(dark_col, dtype=np.float32)
    return make_rgba(rgb), empty_glow(w, h)


def paint_skull_surface(w, h, ramp, shade_bias=0.0, cranium=False):
    """Superficie de craneo 3D con sombreado esferico suave (cero pixelado ni biseles duros)."""
    xx, yy, fx, fy = _coords(w, h)
    # Curvatura organica suave (luz arriba-izq, sombra fria abajo-der)
    dx = (fx - 0.42) * (1.25 if cranium else 1.05)
    dy = (fy - 0.34) * (1.25 if cranium else 1.05)
    dome = np.clip(1.0 - 0.62 * (dx * dx + dy * dy), 0.0, 1.0)
    val = 0.24 + 0.66 * dome - 0.16 * fy - 0.08 * fx + shade_bias
    rgb = sample_ramp(ramp, val)
    return make_rgba(rgb), empty_glow(w, h)


def paint_void_fractured(w, h, pri_r, trim_r, glow_r, cracks=True):
    """Placa oscura del Vacio con grietas finas luminosas cian/amatista (efecto fragmentado)."""
    base_rgba, glow = paint_metal_plate(w, h, pri_r, sheen=True, bevel=True,
                                        trim_r=trim_r[:5], trim_edges=("bottom",), wear=False)
    if not cracks or w < 8 or h < 8:
        return base_rgba, glow
    rgb = base_rgba[..., :3].astype(np.float32)
    # Grieta quebrada diagonal elegante (no ruido)
    pts = [
        (w * 0.18, h * 0.16),
        (w * 0.46, h * 0.36),
        (w * 0.38, h * 0.56),
        (w * 0.68, h * 0.78),
        (w * 0.84, h * 0.86),
    ]
    cm = np.zeros((h, w), dtype=np.float32)
    hm = np.zeros((h, w), dtype=np.float32)
    for i in range(len(pts) - 1):
        cm = np.maximum(cm, draw_aa_segment(cm, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], width=0.65))
        hm = np.maximum(hm, draw_aa_segment(hm, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], width=1.8))
    if w >= 14 and h >= 14:
        cm = np.maximum(cm, draw_aa_segment(cm, w * 0.46, h * 0.36, w * 0.74, h * 0.24, width=0.55) * 0.85)
        hm = np.maximum(hm, draw_aa_segment(hm, w * 0.46, h * 0.36, w * 0.74, h * 0.24, width=1.5) * 0.75)
    blend_over(rgb, sample_ramp(trim_r, np.array(0.55)), hm, 0.70)
    blend_over(rgb, sample_ramp(glow_r, np.array(0.92)), cm, 0.95)
    add_glow_px(glow, sample_ramp(glow_r, np.array(0.94)), cm)
    return make_rgba(rgb), glow


def paint_frost_etched(w, h, pri_r, trim_r, glow_r):
    """Acero glacial pulido con filo escarchado fino en aristas y brillo cristalino."""
    base_rgba, glow = paint_metal_plate(w, h, pri_r, sheen=True, bevel=True,
                                        trim_r=trim_r, trim_edges=("top",), wear=True)
    if w < 10 or h < 10:
        return base_rgba, glow
    rgb = base_rgba[..., :3].astype(np.float32)
    # Veta cristalina diagonal fina de escarcha en esquina superior
    fm = np.zeros((h, w), dtype=np.float32)
    fm = np.maximum(fm, draw_aa_segment(fm, w * 0.14, h * 0.18, w * 0.50, h * 0.44, width=0.65))
    fm = np.maximum(fm, draw_aa_segment(fm, w * 0.30, h * 0.29, w * 0.44, h * 0.16, width=0.55) * 0.85)
    fm = np.maximum(fm, draw_aa_segment(fm, w * 0.34, h * 0.32, w * 0.22, h * 0.48, width=0.55) * 0.80)
    blend_over(rgb, sample_ramp(glow_r, np.array(0.82)), fm, 0.72)
    add_glow_px(glow, sample_ramp(glow_r, np.array(0.88)), fm * 0.80)
    return make_rgba(rgb), glow


def paint_solar_plate(w, h, pri_r, gold_r, glow_r, sunburst=False):
    """Placa de catedral en marfil y oro bruñido con filigrana solar opcional."""
    base_rgba, glow = paint_metal_plate(w, h, pri_r, sheen=True, bevel=True,
                                        trim_r=gold_r, trim_edges=("frame",), wear=False)
    if not sunburst or w < 12 or h < 12:
        return base_rgba, glow
    rgb = base_rgba[..., :3].astype(np.float32)
    cx, cy = w * 0.5, h * 0.46
    rad = min(w, h) * 0.38
    rm = np.zeros((h, w), dtype=np.float32)
    for ang in range(0, 360, 45):
        ar = math.radians(ang)
        r_len = rad if ang % 90 == 0 else rad * 0.72
        rm = np.maximum(rm, draw_aa_segment(rm, cx, cy, cx + math.cos(ar) * r_len, cy + math.sin(ar) * r_len, width=0.75))
    blend_over(rgb, sample_ramp(gold_r, np.array(0.84)), rm, 0.90)
    add_glow_px(glow, sample_ramp(glow_r, np.array(0.80)), rm * 0.55)
    return make_rgba(rgb), glow


def paint_celestial_plate(w, h, pri_r, trim_r, glow_r, constellations=False):
    """Placa grande pulida de Dragon Estelar: metal indigo estelar limpio + bisel amatista + constelacion fina."""
    base_rgba, glow = paint_metal_plate(w, h, pri_r, sheen=True, bevel=True,
                                        trim_r=trim_r[:5], trim_edges=("bottom",), wear=True)
    if not constellations or w < 12 or h < 12:
        return base_rgba, glow
    rgb = base_rgba[..., :3].astype(np.float32)
    xx, yy = np.mgrid[0:h, 0:w].astype(np.float32)
    pts = [
        (w * 0.24, h * 0.28),
        (w * 0.50, h * 0.42),
        (w * 0.76, h * 0.26),
        (w * 0.54, h * 0.70),
    ]
    lm = np.zeros((h, w), dtype=np.float32)
    for i in range(len(pts) - 1):
        lm = np.maximum(lm, draw_aa_segment(lm, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], width=0.55))
    blend_over(rgb, sample_ramp(glow_r, np.array(0.50)), lm, 0.70)
    add_glow_px(glow, sample_ramp(glow_r, np.array(0.60)), lm * 0.65)
    for sx, sy in pts:
        d = np.hypot(xx - sx, yy - sy)
        star = np.exp(-(d * d) / 1.35)
        blend_over(rgb, sample_ramp(glow_r, np.array(0.95)), star, 0.95)
        add_glow_px(glow, sample_ramp(glow_r, np.array(0.98)), star)
    return make_rgba(rgb), glow


def paint_scales_refined(w, h, scale_r, trim_r=None):
    """Escamas grandes, limpias y de bajo contraste para zonas secundarias (cero efecto burbuja/ruido)."""
    xx, yy, fx, fy = _coords(w, h)
    # Escamas anchas de ~10-11 px con curvatura suave (lectura de placas escamadas elegantes!)
    sw, sh = max(8.5, w * 0.34), max(8.0, h * 0.34)
    row = np.floor(yy / sh)
    lx = ((xx + (row % 2) * (sw * 0.5)) % sw) / sw - 0.5
    ly = (yy % sh) / sh
    dist = np.hypot(lx * 1.55, (ly - 0.34) * 1.18)
    dome = np.clip(1.0 - dist * 0.70, 0.0, 1.0)
    rim = (dist > 0.80) & (ly > 0.38)
    hi = np.exp(-(((lx + 0.16) ** 2 + (ly - 0.24) ** 2) / 0.09)) * 0.18
    val = 0.28 + 0.44 * dome + hi - 0.18 * fy - 0.08 * fx
    val = np.where(rim, val * 0.55, val)
    rgb = sample_ramp(scale_r, val)
    if trim_r is not None and w >= 6 and h >= 6:
        rgb[0, :] = rgb[0, :] * 0.45 + sample_ramp(trim_r, np.array(0.80)) * 0.55
        rgb[-1, :] = rgb[-1, :] * 0.35 + scale_r[0] * 0.65
    return make_rgba(rgb), empty_glow(w, h)


# ---------------------------------------------------------------------------
# Constructor GeckoLib (.geo.json) con empaquetador diferido inteligente 256x256
# ---------------------------------------------------------------------------
class ArmorModelBuilder:
    def __init__(self, set_info):
        self.s = set_info
        self.bones = {}
        self.bone_order = []
        self.tiles = []          # lista de dicts: key, rgba, glow, hero
        self.tile_by_key = {}    # hash -> index en self.tiles
        self.uv_refs = []        # lista de (uv_dict_entry, tile_idx, flip_x)
        self.tex = None
        self.glow = None

        self.add_bone("bipedHead", None, [0, 24, 0])
        self.add_bone("armorHead", "bipedHead", [0, 24, 0])
        self.add_bone("bipedBody", None, [0, 24, 0])
        self.add_bone("armorBody", "bipedBody", [0, 24, 0])
        self.add_bone("bipedRightArm", None, [-5, 22, 0])
        self.add_bone("armorRightArm", "bipedRightArm", [-5, 22, 0])
        self.add_bone("bipedLeftArm", None, [5, 22, 0])
        self.add_bone("armorLeftArm", "bipedLeftArm", [5, 22, 0])
        self.add_bone("bipedRightLeg", None, [-2, 12, 0])
        self.add_bone("armorRightLeg", "bipedRightLeg", [-2, 12, 0])
        self.add_bone("armorRightBoot", "bipedRightLeg", [-2, 12, 0])
        self.add_bone("bipedLeftLeg", None, [2, 12, 0])
        self.add_bone("armorLeftLeg", "bipedLeftLeg", [2, 12, 0])
        self.add_bone("armorLeftBoot", "bipedLeftLeg", [2, 12, 0])
        self.add_bone("armorDecor", None, [0, 24, 0])

    def add_bone(self, name, parent, pivot, rotation=None):
        if name not in self.bones:
            b = {"name": name, "pivot": list(pivot), "cubes": []}
            if parent:
                b["parent"] = parent
            if rotation:
                b["rotation"] = list(rotation)
            self.bones[name] = b
            self.bone_order.append(name)

    def _register_tile(self, rgba, glow, hero=False):
        h, w = rgba.shape[:2]
        digest = hashlib.blake2b(
            f"{w}x{h}:".encode() + rgba.tobytes() + glow.tobytes(), digest_size=12
        ).digest()
        idx = self.tile_by_key.get(digest)
        if idx is not None:
            if hero:
                self.tiles[idx]["hero"] = True
            return idx
        idx = len(self.tiles)
        self.tiles.append({"rgba": rgba, "glow": glow, "w": w, "h": h, "hero": hero})
        self.tile_by_key[digest] = idx
        return idx

    def add_cube(self, bone, origin, size, painter, rot=None, pivot=None, inflate=0.0,
                 faces=("north", "south", "east", "west", "up", "down"),
                 share_sides=False, ppu=PPU_HERO, hero=None):
        if hero is None:
            hero = (bone == "armorHead")
        sx, sy, sz = size
        dims = {
            "north": (max(2, min(48, int(round(sx * ppu)))), max(2, min(56, int(round(sy * ppu))))),
            "south": (max(2, min(48, int(round(sx * ppu)))), max(2, min(56, int(round(sy * ppu))))),
            "east":  (max(2, min(48, int(round(sz * ppu)))), max(2, min(56, int(round(sy * ppu))))),
            "west":  (max(2, min(48, int(round(sz * ppu)))), max(2, min(56, int(round(sy * ppu))))),
            "up":    (max(2, min(48, int(round(sx * ppu)))), max(2, min(48, int(round(sz * ppu))))),
            "down":  (max(2, min(48, int(round(sx * ppu)))), max(2, min(48, int(round(sz * ppu))))),
        }
        uv = {}
        cached_idx = {}
        for f in faces:
            fw, fh = dims[f]
            if share_sides:
                if f in ("south", "east", "west") and "north" in cached_idx and dims["north"] == (fw, fh):
                    tidx = cached_idx["north"]
                elif f == "west" and "east" in cached_idx and dims["east"] == (fw, fh):
                    tidx = cached_idx["east"]
                elif f == "down" and "up" in cached_idx and dims["up"] == (fw, fh):
                    tidx = cached_idx["up"]
                else:
                    rgba, glow = painter(f, fw, fh)
                    tidx = self._register_tile(rgba, glow, hero=hero)
                    cached_idx[f] = tidx
            else:
                rgba, glow = painter(f, fw, fh)
                tidx = self._register_tile(rgba, glow, hero=hero)
                cached_idx[f] = tidx
            entry = {"uv": [0, 0], "uv_size": [fw, fh], "_tidx": tidx}
            uv[f] = entry
            self.uv_refs.append((entry, tidx, False))

        cube = {
            "origin": [round(float(x), 3) for x in origin],
            "size": [round(float(x), 3) for x in size],
            "uv": uv,
        }
        if inflate:
            cube["inflate"] = round(float(inflate), 3)
        if rot and any(abs(a) > 1e-4 for a in rot):
            cube["rotation"] = [round(float(a), 3) for a in rot]
            pv = pivot if pivot is not None else [origin[0] + sx / 2, origin[1] + sy / 2, origin[2] + sz / 2]
            cube["pivot"] = [round(float(x), 3) for x in pv]
        self.bones[bone]["cubes"].append(cube)
        return cube

    def add_sym_cube(self, bone_r, bone_l, origin_r, size, painter, rot=None, pivot=None,
                     inflate=0.0, faces=("north", "south", "east", "west", "up", "down"),
                     share_sides=False, ppu=PPU_HERO, hero=None):
        cr = self.add_cube(bone_r, origin_r, size, painter, rot=rot, pivot=pivot,
                           inflate=inflate, faces=faces, share_sides=share_sides, ppu=ppu, hero=hero)
        ox, oy, oz = origin_r
        sx, sy, sz = size
        origin_l = [-(ox + sx), oy, oz]
        uv_l = {}
        for f, fd in cr["uv"].items():
            tidx = fd["_tidx"]
            target_f = "west" if f == "east" else "east" if f == "west" else f
            entry = {"uv": [0, 0], "uv_size": [0, 0], "_tidx": tidx}
            uv_l[target_f] = entry
            self.uv_refs.append((entry, tidx, True))
        cl = {
            "origin": [round(float(x), 3) for x in origin_l],
            "size": [round(float(x), 3) for x in size],
            "uv": uv_l,
        }
        if inflate:
            cl["inflate"] = round(float(inflate), 3)
        if rot and any(abs(a) > 1e-4 for a in rot):
            rx, ry, rz = rot
            cl["rotation"] = [round(float(rx), 3), round(float(-ry), 3), round(float(-rz), 3)]
            pvr = pivot if pivot is not None else [ox + sx / 2, oy + sy / 2, oz + sz / 2]
            cl["pivot"] = [round(float(-pvr[0]), 3), round(float(pvr[1]), 3), round(float(pvr[2]), 3)]
        self.bones[bone_l]["cubes"].append(cl)
        return cr, cl

    def add_single_limb(self, bone, p0, p1, thickness, painter, ppu=PPU_DET, overlap=0.26):
        """Conecta dos puntos 3D exactos p0 -> p1 en un solo lado (para detalles asimetricos)."""
        v = np.array(p1, float) - np.array(p0, float)
        L = float(np.linalg.norm(v))
        if L < 1e-4:
            return
        vb = np.array([-v[0], v[1], v[2]], float) / L
        rx = -math.degrees(math.asin(max(-1.0, min(1.0, float(vb[2])))))
        rz = math.degrees(math.atan2(float(-vb[0]), float(vb[1])))
        t = thickness
        ext = t * overlap
        origin = [p0[0] - t / 2, p0[1] - ext * 0.5, p0[2] - t / 2]
        self.add_cube(bone, origin, [t, L + ext, t], painter,
                      rot=[rx, 0.0, rz], pivot=list(p0), share_sides=True, ppu=ppu)

    def add_sym_limb(self, bone_r, bone_l, p0, p1, thickness, painter, ppu=PPU_DET, overlap=0.22):
        """Conecta dos puntos 3D exactos p0 -> p1 con solape limpio (cero huecos)."""
        v = np.array(p1, float) - np.array(p0, float)
        L = float(np.linalg.norm(v))
        if L < 1e-4:
            return
        vb = np.array([-v[0], v[1], v[2]], float) / L
        rx = -math.degrees(math.asin(max(-1.0, min(1.0, float(vb[2])))))
        rz = math.degrees(math.atan2(float(-vb[0]), float(vb[1])))
        t = thickness
        ext = t * overlap
        origin = [p0[0] - t / 2, p0[1] - ext * 0.5, p0[2] - t / 2]
        self.add_sym_cube(bone_r, bone_l, origin, [t, L + ext, t], painter,
                          rot=[rx, 0.0, rz], pivot=list(p0), share_sides=True, ppu=ppu)

    def add_curved_horn(self, bone_r, bone_l, points, thicknesses, painters, ppu=PPU_DET):
        """Cuerno/antena/colmillo curvo continuo de N segmentos (sin escalones ni huecos)."""
        n = len(points) - 1
        for i in range(n):
            p = painters[i] if isinstance(painters, (list, tuple)) else painters
            self.add_sym_limb(bone_r, bone_l, points[i], points[i + 1], thicknesses[i], p, ppu=ppu, overlap=0.32)

    def _try_pack(self, tiles_scaled, pad):
        order = sorted(range(len(tiles_scaled)),
                       key=lambda i: (-tiles_scaled[i][1], -tiles_scaled[i][0]))
        cx, cy, row_h = pad, pad, 0
        pos = [None] * len(tiles_scaled)
        for i in order:
            w, h, _, _ = tiles_scaled[i]
            if cx + w + pad > TEX_W:
                cx = pad
                cy += row_h + pad
                row_h = 0
            if cy + h + pad > TEX_H:
                return None
            pos[i] = (cx, cy, w, h)
            cx += w + pad
            row_h = max(row_h, h)
        return pos

    def finalize(self):
        """Empaqueta todas las caras unicas con maxima resolucion dentro de 256x256."""
        def scale_tile(t, sc):
            if sc >= 0.999:
                return t["w"], t["h"], t["rgba"], t["glow"]
            nw = max(2, int(round(t["w"] * sc)))
            nh = max(2, int(round(t["h"] * sc)))
            im = Image.fromarray(t["rgba"], "RGBA").resize((nw, nh), Image.Resampling.LANCZOS)
            gm = Image.fromarray(t["glow"], "RGBA").resize((nw, nh), Image.Resampling.NEAREST)
            return nw, nh, np.array(im, dtype=np.uint8), np.array(gm, dtype=np.uint8)

        chosen = None
        chosen_tiles = None
        for pad in (1, 0):
            for non_hero_sc, hero_sc in (
                (1.0, 1.0), (0.85, 1.0), (0.75, 1.0), (0.65, 1.0),
                (0.65, 0.85), (0.55, 0.80), (0.50, 0.72),
            ):
                scaled = [scale_tile(t, hero_sc if t["hero"] else non_hero_sc) for t in self.tiles]
                pos = self._try_pack(scaled, pad)
                if pos is not None:
                    chosen = pos
                    chosen_tiles = scaled
                    break
            if chosen is not None:
                break

        if chosen is None:
            raise RuntimeError(f"Atlas 256x256 lleno en {self.s['id']} ({len(self.tiles)} tiles unicos)")

        tex_arr = np.zeros((TEX_H, TEX_W, 4), dtype=np.uint8)
        glow_arr = np.zeros((TEX_H, TEX_W, 4), dtype=np.uint8)
        for (u, v, w, h), (_, _, rgba, glow) in zip(chosen, chosen_tiles):
            tex_arr[v:v + h, u:u + w] = rgba
            glow_arr[v:v + h, u:u + w] = glow

        for entry, tidx, flip_x in self.uv_refs:
            u, v, w, h = chosen[tidx]
            if flip_x:
                entry["uv"] = [u + w, v]
                entry["uv_size"] = [-w, h]
            else:
                entry["uv"] = [u, v]
                entry["uv_size"] = [w, h]
            entry.pop("_tidx", None)

        self.tex = Image.fromarray(tex_arr, "RGBA")
        self.glow = Image.fromarray(glow_arr, "RGBA")
        geo = {
            "format_version": "1.12.0",
            "minecraft:geometry": [{
                "description": {
                    "identifier": f"geometry.astral_{self.s['id']}",
                    "texture_width": TEX_W,
                    "texture_height": TEX_H,
                    "visible_bounds_width": 4,
                    "visible_bounds_height": 4,
                    "visible_bounds_offset": [0, 1.5, 0],
                },
                "bones": [self.bones[name] for name in self.bone_order],
            }],
        }
        return geo, self.tex, self.glow


# ---------------------------------------------------------------------------
# Helpers de escultura 3D reutilizables (hombreras en capas, calaveras 3D, peto en V)
# ---------------------------------------------------------------------------
def _solid(r, sheen=True, bevel=True, trim_r=None, trim_edges=(), wear=True):
    return lambda f, w, h: paint_metal_plate(w, h, r, sheen=sheen, bevel=bevel,
                                             trim_r=trim_r, trim_edges=trim_edges, wear=wear)


def _trim_bevel(r):
    return lambda f, w, h: paint_metal_plate(w, h, r, sheen=True, bevel=False, wear=False)


def add_layered_pauldron(m, main_p, trim_p, top_crest_p=None, heavy=False, slope=16):
    """Hombrera en 3 placas solapadas inclinadas + ribete biselado (dentro del limite CAP=4.5)."""
    # Capa inferior (cubre deltoides con inclinacion suave)
    m.add_sym_cube("armorRightArm", "armorLeftArm", [-9.7, 19.0, -3.05], [5.8, 3.6, 6.1],
                   main_p, rot=[0, 0, -slope], pivot=[-6.4, 21.5, 0], share_sides=True, ppu=PPU_DET)
    # Capa media solapada
    w2 = 6.4 if heavy else 6.0
    m.add_sym_cube("armorRightArm", "armorLeftArm", [-10.3 if heavy else -10.1, 21.2, -3.25], [w2, 3.3, 6.5],
                   main_p, rot=[0, 0, -(slope + 8)], pivot=[-6.6, 22.8, 0], share_sides=True, ppu=PPU_HERO)
    # Bisel metalico fino en el borde inferior de la hombrera
    m.add_sym_cube("armorRightArm", "armorLeftArm", [-10.5 if heavy else -10.2, 20.6, -3.45], [w2 + 0.3, 0.7, 6.9],
                   trim_p, rot=[0, 0, -(slope + 8)], pivot=[-6.6, 22.8, 0], share_sides=True, ppu=PPU_DET)
    # Corona/cresta superior inclinada
    if top_crest_p is not None:
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-9.6, 23.8, -2.5], [4.6, 1.7, 5.0],
                       top_crest_p, rot=[0, 0, -(slope + 16)], pivot=[-7.0, 24.4, 0], share_sides=True, ppu=PPU_DET)


def add_sculpted_v_cuirass(m, under_p, plate_p, trim_p, belt_p, buckle_p, back_p=None,
                           tabard_p=None, has_gorget=True):
    """Peto RPG en capas: cota/tela interior + pectorales angulados en V + lames + cinturon en V."""
    # Capa base interior (cubre 100% piel sin huecos)
    m.add_cube("armorBody", [-4.65, 11.4, -2.55], [9.3, 12.9, 5.1], under_p, ppu=PPU_HERO)
    # Gorjal/cuello blindado en angulo
    if has_gorget:
        m.add_cube("armorBody", [-4.2, 22.5, -3.15], [8.4, 2.0, 6.3], plate_p, share_sides=True, ppu=PPU_DET)
        m.add_cube("armorBody", [-3.8, 22.2, -3.45], [7.6, 0.65, 1.0], trim_p, rot=[12, 0, 0], share_sides=True, ppu=PPU_DET)
    # Placas pectorales izquierda y derecha en angulo (formando pecho en V, no caja plana!)
    m.add_sym_cube("armorBody", "armorBody", [-4.65, 17.6, -3.55], [4.75, 5.1, 1.35], plate_p,
                   rot=[9, 10, -5], pivot=[0.0, 20.5, -2.8], share_sides=True, ppu=PPU_HERO)
    # Ribete biselado en V en el borde inferior del pectoral
    m.add_sym_cube("armorBody", "armorBody", [-4.55, 17.15, -3.80], [4.6, 0.65, 0.9], trim_p,
                   rot=[10, 10, -14], pivot=[0.0, 17.4, -3.3], share_sides=True, ppu=PPU_DET)
    # Lames abdominales escalonados (se estrechan hacia la cintura)
    m.add_cube("armorBody", [-3.85, 15.1, -3.30], [7.7, 2.5, 1.1], plate_p, rot=[5, 0, 0], share_sides=True, ppu=PPU_DET)
    m.add_cube("armorBody", [-3.35, 13.1, -3.15], [6.7, 2.1, 1.0], plate_p, rot=[3, 0, 0], share_sides=True, ppu=PPU_DET)
    # Espalda esculpida (omoplatos en angulo + columna)
    bp = back_p or plate_p
    m.add_sym_cube("armorBody", "armorBody", [-4.5, 17.5, 2.15], [4.4, 5.2, 1.15], bp,
                   rot=[-8, -10, -4], pivot=[0.0, 20.5, 2.6], share_sides=True, ppu=PPU_DET)
    m.add_cube("armorBody", [-1.2, 13.4, 2.35], [2.4, 9.6, 1.0], trim_p, share_sides=True, ppu=PPU_DET)
    # Cinturon en V (dos correas inclinadas que convergen en la hebilla central!)
    m.add_cube("armorBody", [-4.9, 11.6, -2.95], [9.8, 2.1, 5.9], belt_p, share_sides=True, ppu=PPU_DET)
    m.add_sym_cube("armorBody", "armorBody", [-4.8, 11.7, -3.40], [4.9, 1.5, 0.85], trim_p,
                   rot=[0, 6, -10], pivot=[0.0, 12.1, -3.1], share_sides=True, ppu=PPU_DET)
    m.add_cube("armorBody", [-1.5, 11.1, -3.75], [3.0, 2.7, 1.05], buckle_p, share_sides=True, ppu=PPU_HERO)
    # Tabardo / faldeta en V al frente
    if tabard_p is not None:
        m.add_cube("armorBody", [-2.9, 7.2, -3.25], [5.8, 4.6, 0.75], tabard_p,
                   rot=[-7, 0, 0], pivot=[0, 11.5, -2.9], share_sides=True, ppu=PPU_HERO)


def add_sculpted_arms_legs_boots(m, sleeve_p, gauntlet_p, trim_p, leg_p, knee_p, boot_p,
                                 tasset_p=None, fur_cuff_p=None, knee_gem_p=None):
    """Brazos, guanteletes, musleras en angulo, rodilleras facetadas y botas con puntera."""
    # Brazos interiores (0% piel visible hasta y=11.1)
    m.add_sym_cube("armorRightArm", "armorLeftArm", [-8.55, 11.1, -2.55], [5.0, 13.4, 5.1], sleeve_p, ppu=PPU_DET)
    # Codera angulada
    m.add_sym_cube("armorRightArm", "armorLeftArm", [-9.05, 16.4, -2.85], [5.7, 2.3, 5.7], trim_p,
                   rot=[6, 0, -8], pivot=[-6.2, 17.5, 0], share_sides=True, ppu=PPU_DET)
    # Guantelete acampanado con ribete superior
    m.add_sym_cube("armorRightArm", "armorLeftArm", [-8.95, 11.15, -2.95], [5.65, 4.7, 5.9], gauntlet_p,
                   share_sides=True, ppu=PPU_DET)
    m.add_sym_cube("armorRightArm", "armorLeftArm", [-9.15, 15.1, -3.15], [6.0, 0.9, 6.3],
                   fur_cuff_p or trim_p, rot=[0, 0, -6], pivot=[-6.2, 15.5, 0], share_sides=True, ppu=PPU_DET)

    # Piernas interiores (0% piel)
    m.add_sym_cube("armorRightLeg", "armorLeftLeg", [-4.45, 0.0, -2.45], [4.9, 12.2, 4.9], leg_p, ppu=PPU_DET)
    # Musleras/faldones laterales en angulo (silueta en V hacia afuera en la cadera!)
    if tasset_p is not None:
        m.add_sym_cube("armorRightLeg", "armorLeftLeg", [-4.95, 7.6, -2.95], [5.35, 4.7, 5.9], tasset_p,
                       rot=[0, 0, -10], pivot=[-2.2, 12.0, 0], share_sides=True, ppu=PPU_DET)
    # Rodillera 3D facetada (centro + aleta lateral en angulo)
    m.add_sym_cube("armorRightLeg", "armorLeftLeg", [-3.85, 4.9, -3.15], [3.5, 3.1, 1.05], knee_p,
                   rot=[12, 0, 0], pivot=[-2.1, 6.5, -2.6], share_sides=True, ppu=PPU_DET)
    m.add_sym_cube("armorRightLeg", "armorLeftLeg", [-4.75, 5.3, -2.45], [1.1, 2.4, 3.2], trim_p,
                   rot=[0, 12, -12], pivot=[-4.2, 6.5, -1.0], share_sides=True, ppu=PPU_DET)
    if knee_gem_p is not None:
        m.add_sym_cube("armorRightLeg", "armorLeftLeg", [-2.75, 5.7, -3.45], [1.3, 1.5, 0.65], knee_gem_p,
                       rot=[12, 0, 0], pivot=[-2.1, 6.5, -2.6], share_sides=True, ppu=PPU_DET)

    # Botas esculpidas: cana + cuello biselado + espinillera en angulo + puntera blindada
    m.add_sym_cube("armorRightBoot", "armorLeftBoot", [-4.75, -0.45, -2.75], [5.5, 5.6, 5.5], boot_p, ppu=PPU_DET)
    m.add_sym_cube("armorRightBoot", "armorLeftBoot", [-4.95, 4.35, -3.00], [5.9, 1.25, 6.0],
                   fur_cuff_p or trim_p, rot=[5, 0, -5], pivot=[-2.0, 5.0, 0], share_sides=True, ppu=PPU_DET)
    m.add_sym_cube("armorRightBoot", "armorLeftBoot", [-3.65, 1.3, -3.45], [3.3, 3.7, 1.05], trim_p,
                   rot=[14, 0, 0], pivot=[-2.0, 3.2, -2.9], share_sides=True, ppu=PPU_DET)
    m.add_sym_cube("armorRightBoot", "armorLeftBoot", [-4.55, -0.45, -3.85], [5.1, 2.0, 1.5], boot_p,
                   rot=[8, 0, 0], pivot=[-2.0, 0.6, -2.8], share_sides=True, ppu=PPU_DET)


def add_sculpted_skull_3d(m, bone_r, bone_l, cx, cy, cz, sc, bone_r_ramp, glow_r_ramp,
                          yaw_deg=14.0, pitch_deg=4.0, roll_deg=-6.0):
    """Calavera 3D REAL esculpida: craneo abovedado, arcos superciliares, cuencas profundas,
    pomulos, fosa nasal, mandibula separada y dientes individuales 3D!"""
    bone_p = lambda f, w, h: paint_bone(w, h, bone_r_ramp, cracks=True)
    bone_clean = lambda f, w, h: paint_bone(w, h, bone_r_ramp, cracks=False)
    bone_hi = lambda f, w, h: paint_bone(w, h, bone_r_ramp[1:], cracks=False)
    void_p = lambda f, w, h: paint_void_face(w, h, (4, 5, 8))

    def eye_pin_p(f, w, h):
        rgba, glow = paint_void_face(w, h, (4, 8, 7))
        return paint_gem_on_plate(rgba, glow, w * 0.5, h * 0.5, max(0.8, w * 0.24), max(0.8, h * 0.24), glow_r_ramp)

    def place(dx, dy, dz, sx, sy, sz, p, lrot=(0, 0, 0)):
        ox = cx + dx * sc - sx * sc / 2.0
        oy = cy + dy * sc - sy * sc / 2.0
        oz = cz + dz * sc - sz * sc / 2.0
        rot = [pitch_deg + lrot[0], yaw_deg + lrot[1], roll_deg + lrot[2]]
        m.add_sym_cube(bone_r, bone_l, [ox, oy, oz], [sx * sc, sy * sc, sz * sc], p,
                       rot=rot, pivot=[cx, cy, cz], share_sides=True, ppu=PPU_HERO)

    # 1. Craneo principal + boveda superior redondeada
    place(0.0, 0.70, 0.45, 4.3, 3.1, 3.8, bone_p)
    place(0.0, 2.35, 0.45, 3.4, 1.0, 3.2, bone_hi)
    # 2. Arco superciliar saliente en V feroz sobre las cuencas
    place(-1.00, 1.15, -1.65, 1.9, 0.85, 0.95, bone_hi, lrot=(8, 0, -10))
    place(1.00, 1.15, -1.65, 1.9, 0.85, 0.95, bone_hi, lrot=(8, 0, 10))
    # 3. Fondo negro profundo de cuencas oculares + ojos esmeralda finos adentro
    place(-1.00, 0.10, -1.45, 1.55, 1.35, 0.65, void_p)
    place(1.00, 0.10, -1.45, 1.55, 1.35, 0.65, void_p)
    place(-1.00, 0.12, -1.65, 0.65, 0.55, 0.40, eye_pin_p)
    place(1.00, 0.12, -1.65, 0.65, 0.55, 0.40, eye_pin_p)
    # 4. Puente nasal saliente + fosa nasal triangular negra
    place(0.0, 0.25, -1.80, 0.75, 1.35, 0.85, bone_hi)
    place(0.0, -0.70, -1.65, 0.85, 0.85, 0.60, void_p)
    # 5. Pomulos salientes (arcos cigomaticos esculpidos)
    place(-1.85, -0.55, -1.15, 1.25, 1.15, 1.7, bone_hi, lrot=(0, -12, 8))
    place(1.85, -0.55, -1.15, 1.25, 1.15, 1.7, bone_hi, lrot=(0, 12, -8))
    # 6. Maxilar superior + 4 dientes superiores 3D individuales
    place(0.0, -1.25, -1.45, 2.9, 0.60, 1.2, bone_clean)
    for tx in (-1.05, -0.35, 0.35, 1.05):
        place(tx, -1.78, -1.90, 0.46, 0.56, 0.46, bone_hi)
    # 7. Boca oscura entreabierta + mandibula inferior separada con 3 dientes
    place(0.0, -2.05, -1.25, 2.5, 0.72, 1.1, void_p)
    place(0.0, -2.65, -1.15, 2.9, 0.72, 2.0, bone_p, lrot=(10, 0, 0))
    for tx in (-0.82, 0.0, 0.82):
        place(tx, -2.28, -1.85, 0.44, 0.44, 0.44, bone_hi, lrot=(10, 0, 0))


def add_open_helm_shell(m, back_p, top_p, side_p, lining_p=None,
                        side_z0=-3.85, side_y0=24.3, side_h=7.7, top_y=31.65, top_z0=-4.55,
                        vol_back=0.0, vol_side=0.0):
    """Casco abierto hueco que deja libre la cara 8x8 del jugador (z=-4, x in [-3.8,3.8], y in [24,29.8]).
    Enmarca nuca, coronilla y costados; interior oscurecido para profundidad real en el icono 72px.
    vol_back y vol_side agregan volumen real hacia atras y los costados (E13)."""
    lin = lining_p or back_p

    def back_painter(f, w, h):
        return lin(f, w, h) if f == "north" else back_p(f, w, h)

    def side_painter(f, w, h):
        return lin(f, w, h) if f == "west" else side_p(f, w, h)

    def top_painter(f, w, h):
        return lin(f, w, h) if f == "down" else top_p(f, w, h)

    bx = 4.65 + vol_side
    bd = 1.25 + vol_back
    # Nuca / espalda del casco (detras de z=+4, con volumen real si vol_back > 0)
    m.add_cube("armorHead", [-bx, 23.8, 3.65], [bx * 2, 8.9, bd], back_painter, ppu=PPU_HERO)
    if vol_back > 0:
        # Placa occipital inclinada + cubrenuca escalonado para perfil trasero con volumen
        m.add_cube("armorHead", [-(bx - 0.35), 25.0, 3.65 + bd - 0.45], [(bx - 0.35) * 2, 6.8, 1.35],
                   back_p, rot=[-10, 0, 0], pivot=[0.0, 31.4, 3.65 + bd], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [-(bx - 0.75), 23.0, 3.85 + bd - 0.45], [(bx - 0.75) * 2, 3.2, 1.45],
                   back_p, rot=[-18, 0, 0], pivot=[0.0, 26.0, 3.85 + bd], share_sides=True, ppu=PPU_DET)
    # Coronilla superior (sobre y=32, deja la cara totalmente despejada)
    tx = 4.75 + vol_side
    tz_end = 4.75 + vol_back * 0.85
    m.add_cube("armorHead", [-tx, top_y, top_z0], [tx * 2, 1.55 + (0.35 if vol_back > 0 else 0.0), tz_end - top_z0],
               top_painter, ppu=PPU_HERO)
    # Costados/sienes que enmarcan la cara sin invadir [-3.85, +3.85]
    sw = 1.18 + vol_side
    sz_end = 4.65 + vol_back * 0.85
    m.add_sym_cube("armorHead", "armorHead", [-(3.87 + sw), side_y0, side_z0], [sw, side_h, sz_end - side_z0],
                   side_painter, ppu=PPU_HERO)


def add_face_skull_3d(m, skull_r, glow_r):
    """Craneo 3D REAL esculpido para el rostro de Espectro bajo la capucha:
    boveda redondeada multicubo, arcos superciliares, cuencas profundas oscuras con brillo tenue,
    puente y fosa nasal triangular, pomulos prominentes, maxilar y mandibula separada con dientes 3D."""
    sk_hi = lambda f, w, h: paint_skull_surface(w, h, skull_r, shade_bias=0.10, cranium=True)
    sk_mid = lambda f, w, h: paint_skull_surface(w, h, skull_r, shade_bias=0.0, cranium=False)
    sk_sh = lambda f, w, h: paint_skull_surface(w, h, skull_r, shade_bias=-0.16, cranium=False)
    sk_tooth = lambda f, w, h: paint_skull_surface(w, h, skull_r[1:], shade_bias=0.14, cranium=False)
    deep_void = lambda f, w, h: paint_void_face(w, h, (4, 5, 10))

    def faint_socket_glow(f, w, h):
        ba, gl = paint_void_face(w, h, (5, 7, 13))
        return paint_gem_on_plate(ba, gl, w * 0.5, h * 0.5, max(0.7, w * 0.24), max(0.7, h * 0.24), glow_r)

    # Fondo oscuro profundo dentro de la capucha (genera cuencas, nariz y boca realmente hundidas)
    m.add_cube("armorHead", [-3.6, 23.7, -4.65], [7.2, 8.2, 1.1], deep_void, share_sides=True, ppu=PPU_DET)

    # 1. Boveda craneal redondeada en multiples cubos (frente ancha curva, corona superior y sienes)
    m.add_cube("armorHead", [-2.45, 29.05, -5.65], [4.9, 2.05, 1.85], sk_hi, rot=[8, 0, 0], share_sides=True, ppu=PPU_HERO)
    m.add_cube("armorHead", [-2.00, 30.40, -5.20], [4.0, 1.25, 1.95], sk_hi, rot=[14, 0, 0], share_sides=True, ppu=PPU_HERO)
    m.add_sym_cube("armorHead", "armorHead", [-3.60, 28.85, -5.22], [1.55, 2.25, 2.25], sk_mid,
                   rot=[6, 26, -8], pivot=[-2.4, 29.8, -5.0], share_sides=True, ppu=PPU_HERO)
    # Arcos superciliares esculpidos en V suave sobre las cuencas
    m.add_sym_cube("armorHead", "armorHead", [-2.95, 28.58, -6.05], [2.55, 0.82, 1.15], sk_hi,
                   rot=[10, 12, -10], pivot=[-0.4, 28.9, -5.7], share_sides=True, ppu=PPU_HERO)

    # 2. Cuencas oculares hundidas oscuras + luz espectral tenue en el fondo
    m.add_sym_cube("armorHead", "armorHead", [-2.35, 26.85, -5.10], [1.75, 1.65, 0.55], deep_void,
                   share_sides=True, ppu=PPU_DET)
    m.add_sym_cube("armorHead", "armorHead", [-1.76, 27.45, -5.22], [0.60, 0.52, 0.35], faint_socket_glow,
                   share_sides=True, ppu=PPU_DET)
    # Borde orbital externo (envuelve la cuenca por el costado)
    m.add_sym_cube("armorHead", "armorHead", [-3.40, 26.90, -5.58], [1.02, 1.95, 1.35], sk_mid,
                   rot=[4, 24, -6], pivot=[-2.8, 27.8, -5.2], share_sides=True, ppu=PPU_DET)

    # 3. Puente nasal saliente + cavidad nasal triangular oscura bien definida
    m.add_cube("armorHead", [-0.48, 27.32, -5.95], [0.96, 1.68, 1.15], sk_hi, rot=[10, 0, 0], share_sides=True, ppu=PPU_DET)
    m.add_cube("armorHead", [-0.72, 26.05, -5.20], [1.44, 1.28, 0.55], deep_void, share_sides=True, ppu=PPU_DET)
    m.add_sym_cube("armorHead", "armorHead", [-1.22, 26.12, -5.78], [0.76, 1.22, 0.90], sk_mid,
                   rot=[6, 12, 24], pivot=[-0.80, 26.7, -5.5], share_sides=True, ppu=PPU_DET)

    # 4. Pomulos esculpidos (arcos cigomaticos prominentes y mejillas hundidas debajo)
    m.add_sym_cube("armorHead", "armorHead", [-3.42, 25.85, -5.82], [2.30, 1.25, 1.75], sk_hi,
                   rot=[8, 20, -10], pivot=[-2.2, 26.4, -5.3], share_sides=True, ppu=PPU_HERO)
    m.add_sym_cube("armorHead", "armorHead", [-3.60, 25.55, -4.75], [1.15, 1.05, 2.00], sk_sh,
                   rot=[0, 14, -6], share_sides=True, ppu=PPU_DET)

    # 5. Maxilar superior redondeado + 4 dientes superiores 3D individuales
    m.add_cube("armorHead", [-1.88, 25.30, -5.78], [3.76, 0.85, 1.35], sk_mid, rot=[4, 0, 0], share_sides=True, ppu=PPU_HERO)
    m.add_sym_cube("armorHead", "armorHead", [-2.38, 25.35, -5.45], [0.85, 0.85, 1.15], sk_sh,
                   rot=[4, 24, 0], share_sides=True, ppu=PPU_DET)
    for tx in (-1.34, -0.45, 0.45, 1.34):
        m.add_cube("armorHead", [tx - 0.24, 24.72, -5.92], [0.48, 0.62, 0.50], sk_tooth,
                   rot=[4, 0, 0], share_sides=True, ppu=PPU_DET)

    # 6. Boca oscura entreabierta + mandibula inferior separada con 3 dientes 3D individuales
    m.add_cube("armorHead", [-1.95, 23.92, -5.15], [3.90, 1.38, 0.85], deep_void, share_sides=True, ppu=PPU_DET)
    m.add_cube("armorHead", [-1.55, 23.28, -5.72], [3.10, 0.82, 1.32], sk_mid, rot=[-10, 0, 0], share_sides=True, ppu=PPU_HERO)
    m.add_sym_cube("armorHead", "armorHead", [-2.68, 23.72, -5.25], [1.12, 1.88, 1.55], sk_sh,
                   rot=[-16, 22, -12], pivot=[-2.1, 24.1, -4.8], share_sides=True, ppu=PPU_DET)
    for tx in (-0.92, 0.0, 0.92):
        m.add_cube("armorHead", [tx - 0.23, 23.98, -5.80], [0.46, 0.54, 0.48], sk_tooth,
                   rot=[-8, 0, 0], share_sides=True, ppu=PPU_DET)


# ---------------------------------------------------------------------------
# Construccion 3D completa y unica de cada uno de los 12 sets
# ---------------------------------------------------------------------------
def build_armor_3d(s):
    m = ArmorModelBuilder(s)
    sid = s["id"]
    pri, sec, trm, glw = s["pri"], s["sec"], s["trim"], s["glow"]
    gld = s.get("gold", trm)

    chain_p = lambda f, w, h: paint_chainmail(w, h, sec)
    pri_p = _solid(pri, sheen=True, bevel=True)
    sec_p = _solid(sec, sheen=True, bevel=True)
    trm_p = _solid(trm, sheen=True, bevel=True)
    gld_p = _solid(gld, sheen=True, bevel=True)
    bevel_trm = _trim_bevel(trm)
    bevel_gld = _trim_bevel(gld)
    void_p = lambda f, w, h: paint_void_face(w, h, (6, 7, 11))

    # =========================================================================
    # 1. SET DE LA COLMENA — Casco abierto quitinoso, antenas curvas, ocelos y patas
    # =========================================================================
    if sid == "colmena":
        chitin_p = lambda f, w, h: paint_chitin(w, h, pri, trm)
        chitin_dk = lambda f, w, h: paint_chitin(w, h, sec, pri)
        eye_p = lambda f, w, h: paint_gem_on_plate(paint_void_face(w, h, (16, 4, 10))[0],
                                                   empty_glow(w, h), w * 0.5, h * 0.5, w * 0.44, h * 0.44, glw, trm)
        # CASCO ABIERTO (cara 8x8 del jugador 100% libre y visible, sin pantalla negra!)
        add_open_helm_shell(m, chitin_dk, chitin_p, chitin_p, lining_p=void_p,
                            side_z0=-3.85, side_y0=24.6, side_h=7.4, top_y=31.65, top_z0=-4.55)
        # Boveda quitinosa escalonada sobre la coronilla (caparazon facetado)
        m.add_cube("armorHead", [-4.3, 32.3, -4.4], [8.6, 1.35, 9.0], chitin_p, rot=[5, 0, 0], share_sides=True)
        m.add_cube("armorHead", [-3.1, 33.3, -2.8], [6.2, 1.15, 7.2], chitin_p, rot=[9, 0, 0], share_sides=True)
        # Cresta frontal sobre la frente (y >= 30.0: ojos y cara del jugador totalmente libres!)
        m.add_sym_cube("armorHead", "armorHead", [-4.8, 30.15, -5.2], [4.95, 1.85, 1.8], chitin_p,
                       rot=[12, 10, -10], pivot=[0.0, 30.6, -4.7], share_sides=True)
        m.add_sym_cube("armorHead", "armorHead", [-4.75, 29.95, -5.45], [4.8, 0.50, 0.75], bevel_trm,
                       rot=[12, 10, -10], pivot=[0.0, 30.6, -4.7], share_sides=True, ppu=PPU_DET)
        # 6 ocelos rubi 3D montados ARRIBA en la frente quitinosa (motivo aracnido sin tapar la cara!)
        m.add_sym_cube("armorHead", "armorHead", [-1.95, 30.85, -5.65], [1.15, 0.95, 0.65], eye_p,
                       rot=[12, 6, -8], share_sides=True, ppu=PPU_DET)
        m.add_sym_cube("armorHead", "armorHead", [-3.35, 31.15, -5.45], [0.85, 0.75, 0.60], eye_p,
                       rot=[10, 14, -12], share_sides=True, ppu=PPU_DET)
        m.add_sym_cube("armorHead", "armorHead", [-4.40, 30.55, -4.85], [0.75, 0.70, 0.55], eye_p,
                       rot=[6, 24, -10], share_sides=True, ppu=PPU_DET)
        # Marcos laterales quitinosos + mandibulas articuladas en los costados de la quijada (cara abierta!)
        m.add_sym_cube("armorHead", "armorHead", [-5.25, 25.0, -4.15], [1.35, 5.4, 2.2], chitin_p,
                       rot=[0, 10, -7], pivot=[-4.5, 27.6, -3.2], share_sides=True, ppu=PPU_DET)
        m.add_curved_horn("armorHead", "armorHead",
                          [[-4.4, 25.2, -3.4], [-4.8, 23.6, -4.6], [-3.7, 22.7, -5.1]],
                          [1.20, 0.82], [chitin_p, bevel_trm])
        # Antenas/cuernos quitinosos curvos de 5 segmentos (silueta iconica de lejos!)
        m.add_curved_horn("armorHead", "armorHead",
                          [[-3.8, 32.0, -3.0], [-6.1, 34.4, -2.2], [-7.7, 37.2, -0.7],
                           [-7.5, 39.8, 1.5], [-5.9, 41.4, 3.6]],
                          [1.75, 1.45, 1.18, 0.88], [chitin_p, chitin_p, trm_p, bevel_trm])

        # Cuerpo: peto aracnido con nucleo rubi + anclajes dorsales
        def colmena_buckle(f, w, h):
            ba, gl = paint_chitin(w, h, pri, trm)
            return paint_gem_on_plate(ba, gl, w * 0.5, h * 0.5, w * 0.30, h * 0.30, glw, trm)

        add_sculpted_v_cuirass(m, chain_p, chitin_p, bevel_trm, chitin_dk, colmena_buckle,
                               back_p=chitin_dk, tabard_p=chitin_p)
        m.add_cube("armorBody", [-1.35, 18.2, -4.05], [2.7, 2.7, 0.85], colmena_buckle,
                   rot=[8, 0, 0], share_sides=True, ppu=PPU_HERO)
        for sy in (21.0, 18.2, 15.4):
            m.add_sym_cube("armorBody", "armorBody", [-3.4, sy, 2.65], [1.4, 1.4, 0.85], eye_p,
                           share_sides=True, ppu=PPU_DET)
        add_layered_pauldron(m, chitin_p, bevel_trm, top_crest_p=trm_p, slope=18)
        m.add_curved_horn("armorRightArm", "armorLeftArm",
                          [[-9.5, 23.6, -0.4], [-11.2, 25.8, 0.2], [-11.5, 27.4, 1.0]],
                          [1.4, 0.95], [chitin_p, trm_p])
        for idx, pts in enumerate([
            [[-3.4, 21.8, 2.6], [-8.4, 26.8, 4.2], [-13.4, 25.2, 4.4], [-15.8, 19.6, 2.8]],
            [[-3.6, 19.2, 2.8], [-9.4, 22.0, 4.8], [-14.2, 18.8, 4.5], [-15.6, 12.6, 2.6]],
            [[-3.4, 16.6, 2.6], [-8.6, 17.6, 4.6], [-12.8, 13.4, 4.2], [-14.0, 7.6, 2.2]],
        ]):
            m.add_curved_horn("armorDecor", "armorDecor", pts, [1.45, 1.15, 0.80],
                              [chitin_dk, chitin_p, trm_p])
        add_sculpted_arms_legs_boots(m, chain_p, chitin_p, bevel_trm, chitin_dk, chitin_p, chitin_p,
                                     tasset_p=chitin_p, knee_gem_p=eye_p)

    # =========================================================================
    # 2. SET DEL ECLIPSE — Capucha de lobo 3D esculpida, acero nocturno y luna
    # =========================================================================
    elif sid == "eclipse":
        fur_p = lambda f, w, h: paint_fur(w, h, trm)
        fur_dk = lambda f, w, h: paint_fur(w, h, sec)
        cloak_p = lambda f, w, h: paint_cloth(w, h, sec, trim_r=trm, folds=4, v_taper=True)
        steel_p = _solid(pri, sheen=True, bevel=True, trim_r=trm, trim_edges=("bottom",))

        def wolf_face_p(f, w, h):
            if f != "north":
                return paint_fur(w, h, trm)
            ba, gl = paint_void_face(w, h, (6, 8, 14))
            return paint_slit_eyes(ba, gl, glw, ey_frac=0.52, sep_frac=0.22, len_frac=0.22, tilt=0.35, dark_void=False)

        def wolf_eye_p(f, w, h):
            ba, gl = paint_void_face(w, h, (14, 10, 6))
            return paint_gem_on_plate(ba, gl, w * 0.5, h * 0.5, w * 0.42, h * 0.40, glw, sec)

        m.add_cube("armorHead", [-4.5, 23.6, -4.4], [9.0, 8.8, 8.8], wolf_face_p, ppu=PPU_HERO)
        m.add_sym_cube("armorHead", "armorHead", [-5.4, 23.8, -4.9], [1.8, 8.6, 9.6], fur_p,
                       rot=[0, 5, -7], pivot=[-4.5, 28.0, 0], share_sides=True)
        m.add_sym_cube("armorHead", "armorHead", [-4.9, 25.0, -6.2], [2.1, 4.6, 2.4], fur_p,
                       rot=[8, 22, -12], pivot=[-4.0, 27.2, -5.2], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [-4.8, 31.4, -4.8], [9.6, 1.8, 9.6], fur_p, rot=[5, 0, 0], share_sides=True)
        # Caida suave de pelaje hacia la nuca (perfil lupino mas fluido)
        m.add_cube("armorHead", [-4.5, 25.6, 3.8], [9.0, 7.0, 2.1], fur_p, rot=[-14, 0, 0],
                   pivot=[0, 31.8, 4.3], share_sides=True)
        m.add_cube("armorHead", [-3.6, 23.4, 4.8], [7.2, 4.0, 1.8], fur_dk, rot=[-22, 0, 0],
                   pivot=[0, 27.2, 5.1], share_sides=True, ppu=PPU_DET)
        # HOCICO DE LOBO 3D ESCULPIDO integrado suavemente con la frente
        m.add_cube("armorHead", [-3.3, 30.1, -7.0], [6.6, 2.8, 3.6], fur_p, rot=[12, 0, 0], share_sides=True)
        m.add_cube("armorHead", [-2.3, 29.8, -8.8], [4.6, 2.1, 2.5], fur_p, rot=[16, 0, 0], share_sides=True)
        m.add_cube("armorHead", [-1.3, 30.1, -9.45], [2.6, 1.3, 1.2], sec_p, rot=[16, 0, 0], share_sides=True)
        m.add_sym_cube("armorHead", "armorHead", [-3.7, 32.0, -6.0], [2.0, 1.1, 2.4], fur_p,
                       rot=[12, 10, -14], share_sides=True, ppu=PPU_DET)
        m.add_sym_cube("armorHead", "armorHead", [-3.2, 31.6, -6.35], [1.25, 0.85, 0.7], wolf_eye_p,
                       rot=[12, 16, -12], share_sides=True, ppu=PPU_DET)
        m.add_sym_cube("armorHead", "armorHead", [-2.75, 28.4, -6.6], [0.85, 2.0, 0.85], bevel_trm,
                       rot=[12, 0, -10], share_sides=True, ppu=PPU_DET)
        m.add_sym_cube("armorHead", "armorHead", [-1.50, 28.8, -7.3], [0.65, 1.35, 0.65], bevel_trm,
                       rot=[14, 0, -6], share_sides=True, ppu=PPU_DET)
        # OREJAS DE LOBO 3D MODELADAS + interior oscuro
        m.add_sym_cube("armorHead", "armorHead", [-4.6, 32.4, -2.5], [2.5, 3.2, 2.2], fur_p,
                       rot=[-8, -14, -14], pivot=[-3.5, 32.8, -1.5], share_sides=True, ppu=PPU_DET)
        m.add_sym_cube("armorHead", "armorHead", [-5.0, 34.9, -2.1], [1.7, 2.4, 1.6], fur_p,
                       rot=[-12, -14, -18], pivot=[-4.1, 35.2, -1.3], share_sides=True, ppu=PPU_DET)
        m.add_sym_cube("armorHead", "armorHead", [-5.2, 36.8, -1.8], [1.0, 1.6, 1.0], fur_dk,
                       rot=[-14, -14, -20], pivot=[-4.6, 37.0, -1.3], share_sides=True, ppu=PPU_DET)
        m.add_sym_cube("armorHead", "armorHead", [-4.15, 33.0, -2.95], [1.3, 2.6, 0.75], void_p,
                       rot=[-8, -14, -14], pivot=[-3.5, 32.8, -1.5], share_sides=True, ppu=PPU_DET)

        def moon_emblem(f, w, h):
            ba, gl = paint_metal_plate(w, h, sec, sheen=True, bevel=True)
            if f != "north":
                return ba, gl
            rgb = ba[..., :3].astype(np.float32)
            xx, yy = np.mgrid[0:h, 0:w].astype(np.float32)
            cx, cy = w * 0.5, h * 0.5
            rad = min(w, h) * 0.40
            d1 = np.hypot(xx - cx, yy - cy)
            d2 = np.hypot(xx - (cx + rad * 0.44), yy - (cy - rad * 0.06))
            cres = (d1 <= rad) & (d2 >= rad * 0.72)
            rgb[cres] = sample_ramp(gld, np.array(0.94))
            add_glow_px(gl, sample_ramp(glw, np.array(0.92)), cres.astype(np.float32))
            return make_rgba(rgb), gl

        add_sculpted_v_cuirass(m, chain_p, steel_p, bevel_gld, sec_p, moon_emblem,
                               back_p=cloak_p, tabard_p=cloak_p, has_gorget=False)
        m.add_cube("armorBody", [-5.5, 21.5, -3.7], [11.0, 3.2, 7.4], fur_p, share_sides=True, ppu=PPU_HERO)
        m.add_cube("armorBody", [-2.2, 17.6, -4.05], [4.4, 4.2, 0.8], moon_emblem,
                   rot=[8, 0, 0], share_sides=True, ppu=PPU_HERO)
        m.add_cube("armorBody", [-5.1, 11.4, 2.55], [10.2, 11.4, 1.0], cloak_p,
                   rot=[6, 0, 0], pivot=[0, 22.5, 2.7], ppu=PPU_HERO)
        m.add_cube("armorDecor", [-5.8, 3.2, 3.2], [11.6, 9.2, 0.85], cloak_p,
                   rot=[10, 0, 0], pivot=[0, 12.0, 3.2], ppu=PPU_DET)
        add_layered_pauldron(m, steel_p, bevel_gld, top_crest_p=fur_p, slope=16)
        add_sculpted_arms_legs_boots(m, chain_p, steel_p, bevel_trm, sec_p, steel_p, steel_p,
                                     tasset_p=steel_p, fur_cuff_p=fur_p)

    # =========================================================================
    # 3. SET DE LAS BRASAS — Obsidiana biselada, cuernos 5 seg, fisuras magma
    # =========================================================================
    elif sid == "brasas":
        obs_p = lambda f, w, h: paint_obsidian_magma(w, h, pri, glw, veins=True, branches=True)
        obs_sm = lambda f, w, h: paint_obsidian_magma(w, h, pri, glw, veins=True, branches=False)
        obs_clean = _solid(pri, sheen=True, bevel=True)
        ember_tip = lambda f, w, h: paint_obsidian_magma(w, h, sec, glw, veins=True, branches=False)

        def brasas_face(f, w, h):
            if f != "north":
                return paint_obsidian_magma(w, h, pri, glw, veins=(f != "down"), branches=False)
            ba, gl = paint_void_face(w, h, (10, 5, 6))
            return paint_slit_eyes(ba, gl, glw, ey_frac=0.50, sep_frac=0.22, len_frac=0.23, tilt=0.45, dark_void=False)

        m.add_cube("armorHead", [-4.3, 23.8, -4.3], [8.6, 8.6, 8.6], brasas_face, ppu=PPU_HERO)
        m.add_cube("armorHead", [-4.6, 31.4, -4.8], [9.2, 1.9, 9.6], obs_sm, rot=[5, 0, 0], share_sides=True)
        m.add_cube("armorHead", [-1.15, 32.0, -5.2], [2.3, 3.1, 9.4], obs_clean, rot=[8, 0, 0], share_sides=True)
        m.add_cube("armorHead", [-0.55, 34.4, -4.6], [1.1, 0.85, 7.2], ember_tip, rot=[8, 0, 0], share_sides=True, ppu=PPU_DET)
        m.add_sym_cube("armorHead", "armorHead", [-5.0, 29.4, -5.6], [5.2, 2.2, 2.2], obs_sm,
                       rot=[14, 10, -14], pivot=[0.0, 29.8, -5.0], share_sides=True)
        m.add_cube("armorHead", [-0.85, 25.8, -5.35], [1.7, 5.2, 1.2], trm_p, share_sides=True, ppu=PPU_DET)
        m.add_sym_cube("armorHead", "armorHead", [-5.1, 23.8, -5.1], [2.4, 5.4, 6.4], obs_sm,
                       rot=[0, 12, -8], pivot=[-4.0, 26.5, -2.5], share_sides=True)
        m.add_cube("armorHead", [-3.0, 23.4, -5.35], [6.0, 2.6, 1.8], obs_clean, rot=[10, 0, 0], share_sides=True)
        # Anillos de bronce volcanico en la raiz de cada cuerno
        m.add_sym_cube("armorHead", "armorHead", [-5.7, 28.5, -2.5], [1.6, 3.1, 3.1], trm_p,
                       rot=[0, 0, -16], pivot=[-4.8, 30.0, -1.0], share_sides=True, ppu=PPU_DET)
        # CUERNOS DEMONIACOS CURVOS DE 5 SEGMENTOS
        m.add_curved_horn("armorHead", "armorHead",
                          [[-4.2, 29.8, -1.2], [-7.4, 30.8, -0.6], [-9.8, 33.4, -0.8],
                           [-10.6, 36.8, -1.8], [-9.4, 39.8, -3.2], [-7.5, 41.2, -4.2]],
                          [2.6, 2.25, 1.85, 1.45, 1.0],
                          [obs_clean, obs_clean, sec_p, trm_p, ember_tip])

        def lava_core(f, w, h):
            ba, gl = paint_metal_plate(w, h, pri, sheen=True, bevel=True)
            return paint_gem_on_plate(ba, gl, w * 0.5, h * 0.5, w * 0.34, h * 0.34, glw, trm)

        add_sculpted_v_cuirass(m, chain_p, obs_p, trm_p, obs_clean, lava_core, back_p=obs_p, tabard_p=obs_sm)
        m.add_cube("armorBody", [-1.6, 18.2, -4.15], [3.2, 3.2, 0.9], lava_core,
                   rot=[8, 0, 0], share_sides=True, ppu=PPU_HERO)
        for sy in (21.5, 18.2, 14.9):
            m.add_cube("armorBody", [-1.1, sy, 2.55], [2.2, 2.3, 1.55], ember_tip,
                       rot=[-24, 0, 0], share_sides=True, ppu=PPU_DET)
        add_layered_pauldron(m, obs_p, trm_p, top_crest_p=sec_p, heavy=True, slope=18)
        m.add_curved_horn("armorRightArm", "armorLeftArm",
                          [[-9.2, 23.8, -0.2], [-11.0, 26.2, -0.2], [-11.4, 28.4, -0.6]],
                          [1.8, 1.15], [obs_clean, ember_tip])
        add_sculpted_arms_legs_boots(m, chain_p, obs_sm, trm_p, obs_sm, obs_clean, obs_sm,
                                     tasset_p=obs_sm, knee_gem_p=lava_core)

    # =========================================================================
    # 4. SET DEL VACIO — Casco abierto con capucha, anillo orbital flotante y placas rotas
    # =========================================================================
    elif sid == "vacio":
        crys_p = lambda f, w, h: paint_crystal(w, h, trm, glw)
        cowl_p = lambda f, w, h: paint_cloth(w, h, pri, trim_r=trm[:5], folds=3, tattered=False)
        coat_p = lambda f, w, h: paint_cloth(w, h, sec, trim_r=trm[:5], folds=4, v_taper=True)
        frac_p = lambda f, w, h: paint_void_fractured(w, h, pri, trm, glw, cracks=True)
        frac_clean = lambda f, w, h: paint_void_fractured(w, h, sec, trm, glw, cracks=False)
        rift_glow = lambda f, w, h: paint_crystal(w, h, glw, glw)

        # CASCO ABIERTO (cara 8x8 del jugador 100% libre y visible, SIN corona de pinchos!)
        add_open_helm_shell(m, cowl_p, cowl_p, cowl_p, lining_p=void_p,
                            side_z0=-4.25, side_y0=23.9, side_h=8.1, top_y=31.7, top_z0=-4.70)
        # Boveda arqueada de capucha (silueta gotica mistica, no tapa plana) + caida en nuca
        m.add_cube("armorHead", [-3.9, 32.5, -4.1], [7.8, 1.15, 8.6], cowl_p, rot=[-6, 0, 0], share_sides=True)
        m.add_cube("armorHead", [-4.3, 26.2, 3.6], [8.6, 6.2, 2.3], cowl_p,
                   rot=[-14, 0, 0], pivot=[0, 32.0, 4.0], share_sides=True)
        m.add_cube("armorHead", [-3.0, 24.4, 5.2], [6.0, 4.4, 2.0], cowl_p,
                   rot=[-26, 0, 0], pivot=[0, 28.4, 5.6], share_sides=True, ppu=PPU_DET)
        # Media diadema frontal FRACTURADA con grietas cian luminosas (y >= 30.1, cara libre!)
        m.add_cube("armorHead", [-1.5, 30.35, -5.05], [3.0, 1.55, 1.15], frac_p,
                   rot=[10, 0, -4], share_sides=True, ppu=PPU_HERO)
        m.add_sym_cube("armorHead", "armorHead", [-4.65, 30.15, -4.85], [2.75, 1.45, 1.15], frac_p,
                       rot=[8, 16, -12], pivot=[-3.3, 30.8, -4.4], share_sides=True, ppu=PPU_DET)
        # Finas esquirlas flotantes enmarcando las sienes (rotas, separadas de la mejilla)
        m.add_sym_cube("armorHead", "armorHead", [-5.85, 25.8, -3.55], [0.85, 2.5, 1.15], crys_p,
                       rot=[14, 18, -16], share_sides=True, ppu=PPU_DET)
        # DETALLE UNICO DE LEJOS: ANILLO ORBITAL ROTO INCLINADO (arcos quebrados + 9 cubos flotantes rotados!)
        ring_specs = [
            (-160, [1.65, 1.25, 1.45], frac_p,    [24, 32, -18]),
            (-120, [1.20, 1.75, 1.20], crys_p,    [-18, 26, 30]),
            (-80,  [1.80, 1.15, 1.35], frac_p,    [30, -22, 16]),
            (-40,  [1.10, 1.55, 1.10], rift_glow, [-22, 38, -28]),
            (0,    [1.95, 1.30, 1.40], crys_p,    [22, 14, -24]),
            (42,   [1.25, 1.65, 1.20], frac_p,    [-28, -34, 22]),
            (85,   [1.75, 1.15, 1.40], crys_p,    [18, 28, -32]),
            (128,  [1.10, 1.50, 1.10], rift_glow, [-24, -18, 26]),
            (168,  [1.60, 1.20, 1.35], frac_p,    [26, -26, -14]),
        ]
        for ang_deg, sz, r_p, rot in ring_specs:
            ar = math.radians(ang_deg)
            rx = 6.4 * math.sin(ar)
            rz = -5.6 * math.cos(ar) + 0.6
            ry = 35.6 + 1.65 * math.cos(ar - 0.55) - 0.90 * math.sin(ar)
            m.add_cube("armorHead", [rx - sz[0] / 2, ry - sz[1] / 2, rz - sz[2] / 2], sz, r_p,
                       rot=rot, share_sides=True, ppu=PPU_DET)
        # 3 arcos rotos finos flotando en la misma orbita inclinada (refuerzan lectura de anillo roto!)
        for a0_d, a1_d, ap in ((-108, -54, bevel_trm), (14, 68, bevel_trm), (136, 186, crys_p)):
            a0, a1 = math.radians(a0_d), math.radians(a1_d)
            p0 = [6.3 * math.sin(a0), 35.6 + 1.65 * math.cos(a0 - 0.55) - 0.90 * math.sin(a0), -5.6 * math.cos(a0) + 0.6]
            p1 = [6.3 * math.sin(a1), 35.6 + 1.65 * math.cos(a1 - 0.55) - 0.90 * math.sin(a1), -5.6 * math.cos(a1) + 0.6]
            m.add_single_limb("armorHead", p0, p1, 0.55, ap, ppu=PPU_DET, overlap=0.05)

        def void_rift_core(f, w, h):
            ba, gl = paint_void_face(w, h, (8, 5, 18))
            return paint_gem_on_plate(ba, gl, w * 0.5, h * 0.5, w * 0.28, h * 0.42, glw, trm)

        # PECHERA DISTINTA (arquitectura de manto mistico + placas fracturadas flotantes + grieta central)
        m.add_cube("armorBody", [-4.65, 11.4, -2.55], [9.3, 12.9, 5.1], cowl_p, ppu=PPU_HERO)
        # Cuello alto obsidiana levantado detras de la nuca (silueta mistica propia!)
        m.add_cube("armorBody", [-4.6, 22.0, 1.85], [9.2, 3.6, 1.4], frac_p,
                   rot=[-16, 0, 0], pivot=[0, 22.4, 2.4], share_sides=True, ppu=PPU_DET)
        m.add_sym_cube("armorBody", "armorBody", [-5.0, 21.8, -1.6], [1.2, 3.0, 4.2], frac_p,
                       rot=[-8, 12, -16], pivot=[-4.4, 22.2, 0.5], share_sides=True, ppu=PPU_DET)
        # Placas pectorales FRACTURADAS separadas por la fisura cian vertical del esternon
        m.add_sym_cube("armorBody", "armorBody", [-4.75, 17.8, -3.65], [3.65, 4.7, 1.25], frac_p,
                       rot=[8, 14, -10], pivot=[-2.8, 20.0, -3.0], share_sides=True, ppu=PPU_HERO)
        m.add_sym_cube("armorBody", "armorBody", [-4.10, 14.3, -3.45], [3.0, 3.0, 1.05], frac_p,
                       rot=[6, 10, 12], pivot=[-2.4, 15.8, -2.9], share_sides=True, ppu=PPU_DET)
        # Nucleo vertical en rombo (desgarro del Vacio en el pecho!)
        m.add_cube("armorBody", [-1.35, 16.4, -3.95], [2.7, 5.2, 0.85], void_rift_core,
                   rot=[6, 0, 0], share_sides=True, ppu=PPU_HERO)
        # Espalda fracturada con runas flotantes
        m.add_sym_cube("armorBody", "armorBody", [-4.5, 17.2, 2.25], [3.6, 5.4, 1.05], frac_p,
                       rot=[-8, -12, -8], pivot=[-2.5, 20.0, 2.6], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorBody", [-1.0, 14.2, 2.55], [2.0, 8.2, 0.9], crys_p, share_sides=True, ppu=PPU_DET)
        # Faja mistica + faldones divididos en V
        m.add_cube("armorBody", [-4.9, 11.5, -2.95], [9.8, 2.1, 5.9], frac_clean, share_sides=True, ppu=PPU_DET)
        m.add_cube("armorBody", [-1.35, 10.9, -3.75], [2.7, 3.0, 1.0], void_rift_core, share_sides=True, ppu=PPU_HERO)
        m.add_sym_cube("armorBody", "armorBody", [-3.8, 7.0, -3.25], [2.8, 4.8, 0.7], coat_p,
                       rot=[-7, 6, -6], pivot=[-2.4, 11.4, -2.9], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorBody", [-4.4, 11.2, 2.60], [8.8, 11.2, 0.85], coat_p,
                   rot=[6, 0, 0], pivot=[0, 22.0, 2.8], ppu=PPU_HERO)

        # HOMBRERAS DISTINTAS: placas fracturadas + esquirlas flotantes separadas en orbita!
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-9.9, 19.8, -3.15], [5.8, 3.2, 6.3], frac_p,
                       rot=[0, 0, -18], pivot=[-6.4, 21.8, 0], share_sides=True, ppu=PPU_HERO)
        # Esquirlas flotando SEPARADAS sobre el hombro (dentro de CAP para horneado nitido!)
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-10.8, 23.6, -2.4], [2.2, 2.6, 2.2], crys_p,
                       rot=[18, 24, -24], pivot=[-9.7, 24.8, -1.3], share_sides=True, ppu=PPU_DET)
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-9.4, 24.4, 0.6], [1.8, 2.3, 1.8], frac_p,
                       rot=[-16, -20, -18], pivot=[-8.5, 25.4, 1.5], share_sides=True, ppu=PPU_DET)
        # Fragmentos orbitales exteriores en armorDecor (modelo 3D + icono de pechera)
        m.add_sym_cube("armorDecor", "armorDecor", [-13.4, 25.0, -0.8], [2.1, 3.6, 2.0], crys_p,
                       rot=[18, 28, -32], pivot=[-12.4, 26.8, 0.2], share_sides=True, ppu=PPU_DET)
        m.add_sym_cube("armorDecor", "armorDecor", [-14.0, 20.4, 1.8], [1.6, 2.6, 1.6], rift_glow,
                       rot=[-20, 24, -40], pivot=[-13.2, 21.7, 2.6], share_sides=True, ppu=PPU_DET)
        add_sculpted_arms_legs_boots(m, cowl_p, frac_p, bevel_trm, sec_p, frac_p, pri_p,
                                     tasset_p=coat_p, knee_gem_p=void_rift_core)

    # =========================================================================
    # 5. ESCARCHA ETERNA — Casco abierto, tiara + escarcha asimetrica y manto diagonal
    # =========================================================================
    elif sid == "escarcha":
        ice_p = lambda f, w, h: paint_crystal(w, h, pri, glw)
        ice_hi = lambda f, w, h: paint_crystal(w, h, trm, glw)
        snow_fur_r = ramp_rgb(["#7A90A6", "#A4BBD1", "#C9DDF0", "#E5F2FC", "#F5FAFF", "#FFFFFF"])
        fur_p = lambda f, w, h: paint_fur(w, h, snow_fur_r)
        frost_p = lambda f, w, h: paint_frost_etched(w, h, pri, trm, glw)
        frost_dk = _solid(sec, sheen=True, bevel=True)

        # CASCO ABIERTO CON VOLUMEN (cara 8x8 del jugador 100% libre y visible, costados y nuca esculpidos)
        frost_lin = lambda f, w, h: paint_void_face(w, h, (10, 18, 32))
        add_open_helm_shell(m, frost_dk, frost_p, frost_p, lining_p=frost_lin,
                            side_z0=-3.85, side_y0=24.6, side_h=7.6, top_y=31.75, top_z0=-4.65,
                            vol_back=1.45, vol_side=0.85)
        # Diadema / tiara de hielo delicada en V sobre la frente (y >= 30.1, cara despejada!)
        m.add_sym_cube("armorHead", "armorHead", [-5.25, 30.35, -5.25], [5.35, 1.65, 1.35], bevel_trm,
                       rot=[10, 12, -10], pivot=[0.0, 30.7, -4.6], share_sides=True, ppu=PPU_HERO)
        # Gema de hielo central afilada en la tiara
        m.add_cube("armorHead", [-0.95, 30.9, -5.55], [1.9, 2.4, 1.15], ice_hi,
                   rot=[10, 0, 0], share_sides=True, ppu=PPU_HERO)
        m.add_cube("armorHead", [-0.55, 32.9, -5.30], [1.1, 1.4, 0.85], ice_hi,
                   rot=[10, 0, 0], share_sides=True, ppu=PPU_DET)
        # Placas laterales gruesas de escarcha y orejeras esculpidas en ambos costados
        m.add_sym_cube("armorHead", "armorHead", [-6.25, 25.0, -4.15], [1.65, 5.8, 7.6], frost_p,
                       rot=[0, 6, -6], pivot=[-5.0, 27.8, 0.0], share_sides=True, ppu=PPU_DET)
        m.add_sym_cube("armorHead", "armorHead", [-6.55, 26.2, -1.8], [1.15, 3.8, 4.4], bevel_trm,
                       rot=[0, 0, -8], pivot=[-5.6, 28.0, 0.4], share_sides=True, ppu=PPU_DET)
        # Cresta dorsal + cuello trasero de pelaje nevado y placas de hielo escalonadas
        m.add_cube("armorHead", [-4.6, 32.8, -2.4], [9.2, 1.35, 7.8], frost_p, rot=[-8, 0, 0], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [-4.9, 23.2, 5.0], [9.8, 2.5, 2.3], fur_p, rot=[-14, 0, 0], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [-1.35, 27.6, 5.4], [2.7, 5.6, 1.85], ice_p, rot=[-16, 0, 0], share_sides=True, ppu=PPU_DET)

        # DETALLE UNICO DE LEJOS: CRISTALES DE ESCARCHA ASIMETRICOS AFILADOS CRECIENDO A UN COSTADO Y ATRAS!
        m.add_single_limb("armorHead", [-5.0, 31.4, -1.2], [-8.0, 34.8, 2.4], 2.05, ice_p, ppu=PPU_HERO)
        m.add_single_limb("armorHead", [-7.8, 34.6,  2.2], [-10.2, 37.2, 5.2], 1.15, ice_hi, ppu=PPU_DET)
        m.add_single_limb("armorHead", [-3.5, 32.6, -0.4], [-5.8, 36.2, 2.0], 1.55, ice_hi, ppu=PPU_DET)
        m.add_single_limb("armorHead", [-5.6, 36.0,  1.8], [-7.4, 38.6, 4.0], 0.90, ice_hi, ppu=PPU_DET)
        m.add_single_limb("armorHead", [-5.4, 29.8, -1.4], [-8.4, 31.8, 1.2], 1.60, ice_p, ppu=PPU_DET)
        m.add_single_limb("armorHead", [-8.2, 31.6,  1.0], [-10.4, 33.4, 3.2], 0.90, ice_hi, ppu=PPU_DET)
        m.add_single_limb("armorHead", [-5.4, 27.6, -1.6], [-8.8, 29.5, 2.0], 1.15, ice_hi, ppu=PPU_DET)
        m.add_single_limb("armorHead", [-3.8, 31.2,  3.2], [-7.6, 34.8, 8.0], 1.25, ice_p, ppu=PPU_DET)
        # Base cristalizada de escarcha abrazando ese lado del casco
        m.add_cube("armorHead", [-6.55, 28.8, -2.5], [1.95, 3.8, 5.4], ice_p,
                   rot=[12, -10, -18], share_sides=True, ppu=PPU_DET)
        # En el lado opuesto (+x): arista glacial compacta y cristal trasero (volumen sin perder asimetria)
        m.add_single_limb("armorHead", [5.2, 31.4, 1.4], [7.2, 33.6, 4.4], 1.15, ice_hi, ppu=PPU_DET)
        m.add_single_limb("armorHead", [4.8, 28.6, 2.8], [6.6, 30.2, 5.6], 0.95, ice_p, ppu=PPU_DET)

        def frost_gem(f, w, h):
            ba, gl = paint_metal_plate(w, h, pri, sheen=True, bevel=True)
            return paint_gem_on_plate(ba, gl, w * 0.5, h * 0.5, w * 0.34, h * 0.38, glw, trm)

        # PECHERA DISTINTA (nordica asimetrica: manto de piel blanca en diagonal + broche glacial!)
        m.add_cube("armorBody", [-4.65, 11.4, -2.55], [9.3, 12.9, 5.1], chain_p, ppu=PPU_HERO)
        # Peto nordico en laminas horizontales limpias con bisel de hielo
        m.add_cube("armorBody", [-4.55, 18.0, -3.45], [9.1, 4.6, 1.25], frost_p, rot=[6, 0, 0], share_sides=True, ppu=PPU_HERO)
        m.add_cube("armorBody", [-4.15, 15.2, -3.30], [8.3, 2.9, 1.10], frost_p, rot=[4, 0, 0], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorBody", [-3.65, 13.0, -3.15], [7.3, 2.3, 1.00], frost_dk, rot=[2, 0, 0], share_sides=True, ppu=PPU_DET)
        # Cuello de pelaje nevado + BANDA DIAGONAL ASIMETRICA DE PIEL cruzando el pecho (hombro der -> cadera izq!)
        m.add_cube("armorBody", [-5.4, 21.8, -3.65], [10.8, 2.8, 7.3], fur_p, share_sides=True, ppu=PPU_HERO)
        m.add_cube("armorBody", [-4.6, 17.6, -4.10], [3.6, 5.4, 1.05], fur_p,
                   rot=[8, 6, -34], pivot=[-2.8, 20.6, -3.6], share_sides=True, ppu=PPU_HERO)
        m.add_cube("armorBody", [-1.6, 13.0, -3.90], [3.4, 5.6, 0.95], fur_p,
                   rot=[6, -4, -34], pivot=[0.2, 16.0, -3.4], share_sides=True, ppu=PPU_DET)
        # Broche de cristal glacial desplazado sobre la clavicula (sujeta el manto de piel!)
        m.add_cube("armorBody", [-3.8, 19.6, -4.45], [2.4, 2.8, 0.85], frost_gem,
                   rot=[8, 8, -12], share_sides=True, ppu=PPU_HERO)
        # Espalda: manto de piel superior + cresta de hielo diagonal
        m.add_cube("armorBody", [-4.5, 17.4, 2.25], [9.0, 5.4, 1.1], frost_p, share_sides=True, ppu=PPU_DET)
        m.add_single_limb("armorBody", [-2.6, 18.8, 2.8], [-5.2, 23.6, 4.4], 1.7, ice_p, ppu=PPU_DET)
        m.add_single_limb("armorBody", [-1.2, 17.2, 2.8], [-3.2, 21.2, 4.6], 1.35, ice_hi, ppu=PPU_DET)
        # Cinturon grueso nordico con borde de piel y falda partida
        m.add_cube("armorBody", [-4.95, 11.4, -3.05], [9.9, 2.2, 6.1], frost_dk, share_sides=True, ppu=PPU_DET)
        m.add_cube("armorBody", [-1.45, 11.2, -3.70], [2.9, 2.5, 0.95], frost_gem, share_sides=True, ppu=PPU_HERO)
        m.add_cube("armorBody", [-3.0, 7.6, -3.20], [6.0, 4.0, 0.75], fur_p, rot=[-6, 0, 0], share_sides=True, ppu=PPU_DET)

        # HOMBRERAS DISTINTAS: manto redondeado de piel blanca + placa glacial lisa + cristales barridos atras!
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-10.1, 19.4, -3.35], [6.2, 3.0, 6.7], fur_p,
                       rot=[0, 0, -10], pivot=[-6.4, 21.0, 0], share_sides=True, ppu=PPU_HERO)
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-9.9, 21.6, -3.15], [5.8, 3.1, 6.3], frost_p,
                       rot=[0, 0, -22], pivot=[-6.6, 23.0, 0], share_sides=True, ppu=PPU_HERO)
        m.add_sym_limb("armorRightArm", "armorLeftArm", [-8.8, 23.4, -0.4], [-11.4, 26.8, 2.4], 1.75, ice_p)
        m.add_sym_limb("armorRightArm", "armorLeftArm", [-8.2, 23.8, 1.4], [-10.2, 26.2, 3.6], 1.30, ice_hi)
        add_sculpted_arms_legs_boots(m, chain_p, frost_p, bevel_trm, frost_dk, frost_p, frost_p,
                                     tasset_p=frost_p, fur_cuff_p=fur_p, knee_gem_p=frost_gem)

    # =========================================================================
    # 6. TORMENTA — Cobalto y oro, alas de 5 plumas en casco, rayos finos
    # =========================================================================
    elif sid == "tormenta":
        bolt_p = lambda f, w, h: paint_lightning_metal(w, h, pri, trm, glw)
        cobalt_p = _solid(pri, sheen=True, bevel=True, trim_r=trm, trim_edges=("bottom",))
        wing_gold = lambda f, w, h: paint_feather(w, h, trm, trm, glw)
        wing_cyan = lambda f, w, h: paint_feather(w, h, glw, trm, glw)

        def storm_face(f, w, h):
            if f != "north":
                return paint_metal_plate(w, h, pri, sheen=True, bevel=True, trim_r=trm, trim_edges=("top", "bottom"))
            ba, gl = paint_void_face(w, h, (6, 11, 24))
            return paint_slit_eyes(ba, gl, glw, ey_frac=0.50, sep_frac=0.22, len_frac=0.22, tilt=0.42, dark_void=False)

        # Casco Tormenta con volumen exterior real (supera capa hat 9.0, laterales y nuca blindados)
        m.add_cube("armorHead", [-4.75, 23.6, -4.75], [9.5, 9.0, 9.5], storm_face, ppu=PPU_HERO)
        m.add_cube("armorHead", [-5.25, 31.6, -5.2], [10.5, 1.9, 10.8], cobalt_p, rot=[4, 0, 0], share_sides=True)
        m.add_sym_cube("armorHead", "armorHead", [-5.45, 29.4, -5.85], [5.55, 2.1, 2.2], trm_p,
                       rot=[12, 10, -14], pivot=[0.0, 29.8, -5.0], share_sides=True)
        m.add_cube("armorHead", [-0.85, 24.8, -5.75], [1.7, 6.0, 1.35], trm_p, share_sides=True, ppu=PPU_DET)
        # Carrilleras y flancos blindados envolviendo toda la cabeza hacia atras
        m.add_sym_cube("armorHead", "armorHead", [-5.85, 23.8, -5.2], [2.6, 6.4, 9.6], cobalt_p,
                       rot=[0, 8, -7], pivot=[-4.4, 26.8, -0.6], share_sides=True)
        m.add_sym_cube("armorHead", "armorHead", [-6.05, 24.0, -5.45], [0.85, 5.6, 1.35], bevel_trm,
                       rot=[0, 8, -7], pivot=[-4.4, 26.8, -0.6], share_sides=True, ppu=PPU_DET)
        # Placa trasera / occipital escalonada + cubrenuca valquiria con filo dorado
        m.add_cube("armorHead", [-5.15, 25.0, 4.1], [10.3, 7.2, 2.1], cobalt_p,
                   rot=[-10, 0, 0], pivot=[0.0, 31.6, 4.6], share_sides=True)
        m.add_cube("armorHead", [-4.55, 22.8, 4.8], [9.1, 3.4, 2.2], bolt_p,
                   rot=[-22, 0, 0], pivot=[0.0, 25.8, 5.2], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [-1.55, 25.4, 5.5], [3.1, 6.2, 1.5], bevel_trm,
                   rot=[-14, 0, 0], pivot=[0.0, 31.0, 5.6], share_sides=True, ppu=PPU_DET)
        # Cresta dorada curva en 4 segmentos (continua hasta atras de la nuca!)
        m.add_cube("armorHead", [-1.10, 32.6, -5.1], [2.2, 3.2, 4.2], trm_p, rot=[18, 0, 0], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [-1.05, 33.4, -1.6], [2.1, 3.8, 4.5], wing_gold, rot=[-8, 0, 0], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [-1.00, 31.8, 2.2], [2.0, 3.5, 4.2], wing_cyan, rot=[-28, 0, 0], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [-0.90, 29.2, 4.8], [1.8, 3.2, 3.4], wing_gold, rot=[-44, 0, 0], share_sides=True, ppu=PPU_DET)
        # ALAS DE TORMENTA DE 5 PLUMAS ESCALONADAS CON MAYOR GROSOR POR LADO
        m.add_sym_cube("armorHead", "armorHead", [-6.25, 27.4, -1.8], [1.65, 3.6, 4.2], trm_p, share_sides=True, ppu=PPU_DET)
        wing_specs = [
            (-6.5, 29.0, -1.4, 1.15, 5.8, 2.7, [-12, -14, -18], wing_gold),
            (-6.7, 30.4, -0.1, 1.15, 7.1, 2.9, [-22, -16, -24], wing_cyan),
            (-6.8, 30.8,  1.3, 1.15, 7.6, 2.9, [-32, -16, -26], wing_gold),
            (-6.6, 29.4,  2.5, 1.10, 6.2, 2.7, [-42, -14, -20], wing_cyan),
            (-6.4, 27.4,  3.1, 1.05, 4.8, 2.4, [-52, -12, -14], wing_gold),
        ]
        for wx, wy, wz, sx, sy, sz, rot, wp in wing_specs:
            m.add_sym_cube("armorHead", "armorHead", [wx, wy, wz], [sx, sy, sz], wp,
                           rot=rot, pivot=[-5.5, wy + 0.4, wz + 0.8], share_sides=True, ppu=PPU_DET)

        def storm_gem(f, w, h):
            ba, gl = paint_metal_plate(w, h, pri, sheen=True, bevel=True)
            return paint_gem_on_plate(ba, gl, w * 0.5, h * 0.5, w * 0.34, h * 0.34, glw, trm)

        add_sculpted_v_cuirass(m, chain_p, bolt_p, bevel_trm, sec_p, storm_gem,
                               back_p=bolt_p, tabard_p=cobalt_p)
        m.add_cube("armorBody", [-1.45, 18.2, -4.1], [2.9, 2.9, 0.85], storm_gem,
                   rot=[8, 0, 0], share_sides=True, ppu=PPU_HERO)
        add_layered_pauldron(m, bolt_p, bevel_trm, top_crest_p=wing_gold, slope=16)
        add_sculpted_arms_legs_boots(m, chain_p, cobalt_p, bevel_trm, sec_p, trm_p, cobalt_p,
                                     tasset_p=cobalt_p, knee_gem_p=storm_gem)

    # =========================================================================
    # 7. PALADIN SOLAR — Casco abierto, aureola solar en abanico, alas chicas y catedral
    # =========================================================================
    elif sid == "paladin_solar":
        sash_r = s["sash"]
        ivory_p = _solid(pri, sheen=True, bevel=True, trim_r=trm, trim_edges=("bottom",))
        solar_pl = lambda f, w, h: paint_solar_plate(w, h, pri, trm, glw, sunburst=False)
        solar_sun = lambda f, w, h: paint_solar_plate(w, h, pri, trm, glw, sunburst=True)
        wing_iv = lambda f, w, h: paint_feather(w, h, pri, trm)
        wing_gd = lambda f, w, h: paint_feather(w, h, trm, pri, glw)
        tab_cloth = lambda f, w, h: paint_cloth(w, h, pri, trim_r=trm, folds=3, v_taper=True)
        sash_cloth = lambda f, w, h: paint_cloth(w, h, sash_r, trim_r=trm, folds=2, v_taper=False)
        sun_ray_p = lambda f, w, h: paint_crystal(w, h, trm, glw)

        def sun_jewel_p(f, w, h):
            ba, gl = paint_metal_plate(w, h, trm, sheen=True, bevel=True)
            return paint_gem_on_plate(ba, gl, w * 0.5, h * 0.5, w * 0.36, h * 0.36, glw, trm)

        # CASCO ABIERTO CON VOLUMEN (cara 8x8 del jugador 100% libre y visible, laterales y nuca reales!)
        pal_lin = lambda f, w, h: paint_void_face(w, h, (26, 18, 12))
        add_open_helm_shell(m, solar_sun, ivory_p, ivory_p, lining_p=pal_lin,
                            side_z0=-3.85, side_y0=24.4, side_h=7.8, top_y=31.75, top_z0=-4.65,
                            vol_back=1.55, vol_side=0.85)
        # Diadema arqueada marfil/oro sobre la frente + boveda ceremonial superior
        m.add_sym_cube("armorHead", "armorHead", [-5.25, 30.25, -5.35], [5.35, 1.75, 1.45], trm_p,
                       rot=[10, 10, -8], pivot=[0.0, 30.6, -4.7], share_sides=True, ppu=PPU_HERO)
        m.add_cube("armorHead", [-1.15, 30.45, -5.65], [2.3, 2.2, 1.15], sun_jewel_p,
                   rot=[10, 0, 0], share_sides=True, ppu=PPU_HERO)
        m.add_cube("armorHead", [-1.35, 32.8, -3.4], [2.7, 1.7, 9.2], trm_p, rot=[-6, 0, 0], share_sides=True, ppu=PPU_DET)
        # Marcos laterales esculpidos y carrilleras de paladin envolviendo ambos costados
        m.add_sym_cube("armorHead", "armorHead", [-6.25, 24.6, -4.25], [1.65, 6.0, 8.2], ivory_p,
                       rot=[0, 8, -6], pivot=[-5.0, 27.6, -0.5], share_sides=True, ppu=PPU_DET)
        m.add_sym_cube("armorHead", "armorHead", [-6.45, 24.8, -4.45], [0.75, 5.4, 1.15], bevel_trm,
                       rot=[0, 8, -6], pivot=[-5.0, 27.6, -0.5], share_sides=True, ppu=PPU_DET)
        # Contrafuerte trasero dorado que sostiene la aureola y da volumen a la nuca
        m.add_cube("armorHead", [-2.2, 26.2, 5.2], [4.4, 5.8, 1.8], trm_p, rot=[-12, 0, 0], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [-4.6, 22.8, 5.0], [9.2, 3.0, 2.0], solar_pl, rot=[-20, 0, 0], share_sides=True, ppu=PPU_DET)

        # ALAS LATERALES DE PALADIN CON GROSOR 3D REAL
        m.add_sym_cube("armorHead", "armorHead", [-6.35, 27.6, -1.2], [1.35, 2.6, 2.8], trm_p,
                       share_sides=True, ppu=PPU_DET)
        for wx, wy, wz, sx, sy, sz, rot, wp in [
            (-6.55, 28.9, -0.8, 1.00, 4.1, 2.1, [-18, -14, -22], wing_gd),
            (-6.75, 29.5,  0.6, 1.00, 4.9, 2.2, [-32, -16, -28], wing_iv),
            (-6.50, 28.4,  1.8, 0.95, 3.8, 2.0, [-46, -14, -20], wing_gd),
        ]:
            m.add_sym_cube("armorHead", "armorHead", [wx, wy, wz], [sx, sy, sz], wp,
                           rot=rot, pivot=[-5.6, wy + 0.3, wz + 0.6], share_sides=True, ppu=PPU_DET)

        # DETALLE UNICO DE LEJOS: AUREOLA / DISCO SOLAR 3D DETRAS DE LA CABEZA (mas gruesa y con relieve real)
        halo_y, halo_z = 30.35, 6.45
        halo_r = 5.45
        for k in range(8):
            a0 = math.radians(k * 45.0 - 22.5)
            a1 = math.radians((k + 1) * 45.0 - 22.5)
            p0 = [halo_r * math.sin(a0), halo_y + halo_r * math.cos(a0), halo_z]
            p1 = [halo_r * math.sin(a1), halo_y + halo_r * math.cos(a1), halo_z]
            m.add_single_limb("armorHead", p0, p1, 1.15, trm_p, ppu=PPU_DET, overlap=0.40)
        for idx, ang_deg in enumerate((-80, -60, -40, -20, 0, 20, 40, 60, 80)):
            ar = math.radians(ang_deg)
            is_long = (idx % 2 == 0)
            r_in = halo_r - 0.15
            if is_long:
                r_mid = halo_r + 2.10
                r_out = halo_r + 3.70
                p0 = [r_in * math.sin(ar), halo_y + r_in * math.cos(ar), halo_z + 0.08]
                pm = [r_mid * math.sin(ar), halo_y + r_mid * math.cos(ar), halo_z + 0.14]
                p1 = [r_out * math.sin(ar), halo_y + r_out * math.cos(ar), halo_z + 0.20]
                m.add_single_limb("armorHead", p0, pm, 1.15, trm_p, ppu=PPU_DET, overlap=0.26)
                m.add_single_limb("armorHead", pm, p1, 0.72, sun_ray_p, ppu=PPU_DET, overlap=0.22)
            else:
                r_out = halo_r + 2.40
                p0 = [r_in * math.sin(ar), halo_y + r_in * math.cos(ar), halo_z + 0.08]
                p1 = [r_out * math.sin(ar), halo_y + r_out * math.cos(ar), halo_z + 0.14]
                m.add_single_limb("armorHead", p0, p1, 0.80, sun_ray_p, ppu=PPU_DET, overlap=0.22)

        def sun_medallion(f, w, h):
            ba, gl = paint_solar_plate(w, h, pri, trm, glw, sunburst=True)
            if f != "north":
                return ba, gl
            return paint_gem_on_plate(ba, gl, w * 0.5, h * 0.5, w * 0.24, h * 0.24, glw, trm)

        # PECHERA DISTINTA (catedral real: esclavina/manto dorado ancho + coraza solar + faja carmesi + tabardo real!)
        m.add_cube("armorBody", [-4.65, 11.4, -2.55], [9.3, 12.9, 5.1], sec_p, ppu=PPU_HERO)
        # Esclavina / manto dorado real rodeando los hombros y clavicula
        m.add_cube("armorBody", [-4.85, 21.8, -3.55], [9.7, 2.5, 7.1], trm_p, share_sides=True, ppu=PPU_HERO)
        m.add_cube("armorBody", [-4.35, 21.3, -3.85], [8.7, 0.75, 0.9], bevel_trm, rot=[10, 0, 0], share_sides=True, ppu=PPU_DET)
        # Coraza abovedada lisa de marfil con filigrana solar (una sola placa monumental, no dos mitades en V!)
        m.add_cube("armorBody", [-4.45, 16.4, -3.65], [8.9, 5.6, 1.35], solar_sun, rot=[7, 0, 0], share_sides=True, ppu=PPU_HERO)
        m.add_cube("armorBody", [-3.60, 13.4, -3.35], [7.2, 3.1, 1.10], solar_pl, rot=[4, 0, 0], share_sides=True, ppu=PPU_DET)
        # Medallon solar dorado prominente en el esternon
        m.add_cube("armorBody", [-2.05, 17.5, -4.25], [4.1, 4.1, 0.85], sun_medallion,
                   rot=[7, 0, 0], share_sides=True, ppu=PPU_HERO)
        # Espalda real con tabardo largo y cruz solar
        m.add_cube("armorBody", [-4.4, 16.5, 2.25], [8.8, 5.8, 1.1], solar_sun, share_sides=True, ppu=PPU_DET)
        m.add_cube("armorBody", [-3.6, 11.4, 2.65], [7.2, 11.2, 0.9], tab_cloth,
                   rot=[5, 0, 0], pivot=[0, 22.4, 2.8], ppu=PPU_HERO)
        m.add_cube("armorDecor", [-4.0, 4.2, 3.2], [8.0, 7.6, 0.8], tab_cloth,
                   rot=[8, 0, 0], pivot=[0, 12.0, 3.2], ppu=PPU_DET)
        # Faja real carmesi/oro en cintura + tabardo ceremonial frontal largo
        m.add_cube("armorBody", [-4.95, 11.5, -3.05], [9.9, 2.3, 6.1], sash_cloth, share_sides=True, ppu=PPU_HERO)
        m.add_cube("armorBody", [-1.55, 11.1, -3.85], [3.1, 2.9, 1.05], sun_jewel_p, share_sides=True, ppu=PPU_HERO)
        m.add_cube("armorBody", [-2.75, 6.8, -3.35], [5.5, 4.8, 0.75], tab_cloth,
                   rot=[-6, 0, 0], pivot=[0, 11.4, -3.0], ppu=PPU_HERO)
        m.add_cube("armorBody", [-1.05, 7.6, -3.55], [2.1, 3.8, 0.55], sash_cloth,
                   rot=[-6, 0, 0], pivot=[0, 11.4, -3.0], share_sides=True, ppu=PPU_DET)

        # HOMBRERAS DISTINTAS: hombreras abovedadas de catedral con arco dorado elevado y medallon solar!
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-10.0, 19.6, -3.25], [6.0, 4.4, 6.5], solar_pl,
                       rot=[0, 0, -10], pivot=[-6.4, 22.0, 0], share_sides=True, ppu=PPU_HERO)
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-9.6, 23.0, -3.45], [5.2, 2.1, 6.9], trm_p,
                       rot=[0, 0, -24], pivot=[-6.8, 23.8, 0], share_sides=True, ppu=PPU_HERO)
        # Borde arqueado alto hacia el cuello (guarda ceremonial de paladin)
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-6.4, 23.2, -3.25], [1.4, 2.9, 6.5], trm_p,
                       rot=[0, 0, 14], pivot=[-5.7, 23.4, 0], share_sides=True, ppu=PPU_DET)
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-10.45, 20.6, -1.4], [0.85, 2.6, 2.8], sun_jewel_p,
                       rot=[0, 0, -10], pivot=[-6.4, 22.0, 0], share_sides=True, ppu=PPU_DET)
        add_sculpted_arms_legs_boots(m, sec_p, ivory_p, bevel_trm, sec_p, trm_p, ivory_p,
                                     tasset_p=solar_pl, knee_gem_p=sun_jewel_p)

    # =========================================================================
    # 8. NIGROMANTE — Capucha 3D, CALAVERAS 3D REALES, costillas 3D y jirones
    # =========================================================================
    elif sid == "nigromante":
        robe_p = lambda f, w, h: paint_cloth(w, h, pri, folds=4, tattered=False)
        tat_p = lambda f, w, h: paint_cloth(w, h, pri, folds=4, tattered=True)
        bone_p = lambda f, w, h: paint_bone(w, h, trm, cracks=True)
        bone_sm = lambda f, w, h: paint_bone(w, h, trm, cracks=False)

        def necro_face(f, w, h):
            if f != "north":
                return paint_cloth(w, h, pri, folds=3)
            ba, gl = paint_void_face(w, h, (4, 6, 9))
            return paint_slit_eyes(ba, gl, glw, ey_frac=0.50, sep_frac=0.22, len_frac=0.18, tilt=0.30, dark_void=False)

        # Capucha gotica de Nigromante con amplio volumen lateral y cola trasera profunda
        m.add_cube("armorHead", [-4.75, 23.6, -4.75], [9.5, 9.0, 9.5], necro_face, ppu=PPU_HERO)
        m.add_sym_cube("armorHead", "armorHead", [-6.45, 23.6, -6.1], [2.75, 9.2, 12.2], robe_p,
                       rot=[0, 8, -9], pivot=[-4.8, 28.2, 0.0], share_sides=True)
        m.add_sym_cube("armorHead", "armorHead", [-6.85, 24.4, -2.6], [1.45, 7.6, 7.8], tat_p,
                       rot=[0, -6, -12], pivot=[-5.8, 28.0, 1.2], share_sides=True, ppu=PPU_DET)
        m.add_sym_cube("armorHead", "armorHead", [-5.4, 31.6, -6.7], [5.6, 2.5, 2.9], robe_p,
                       rot=[16, 8, -14], pivot=[0.0, 33.2, -5.8], share_sides=True)
        # Borde oseo fino + broches de hueso en la boca y laterales de la capucha
        m.add_sym_cube("armorHead", "armorHead", [-6.45, 24.0, -6.35], [0.75, 8.2, 0.90], bone_sm,
                       rot=[0, 8, -9], pivot=[-4.8, 28.2, 0.0], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [-5.4, 32.6, -5.2], [10.8, 2.4, 11.4], robe_p, rot=[-6, 0, 0], share_sides=True)
        m.add_cube("armorHead", [-4.0, 34.0, -2.0], [8.0, 2.0, 8.8], robe_p, rot=[-14, 0, 0], share_sides=True)
        # Cola trasera de capucha en 3 capas drapeadas + espina dorsal de hueso
        m.add_cube("armorHead", [-5.2, 26.2, 3.8], [10.4, 7.4, 3.4], robe_p,
                   rot=[-14, 0, 0], pivot=[0, 33.0, 4.4], share_sides=True)
        m.add_cube("armorHead", [-3.8, 24.2, 5.8], [7.6, 5.8, 3.0], robe_p,
                   rot=[-26, 0, 0], pivot=[0, 29.4, 6.2], share_sides=True)
        m.add_cube("armorHead", [-2.2, 22.8, 7.4], [4.4, 3.8, 2.6], tat_p,
                   rot=[-38, 0, 0], pivot=[0, 26.2, 7.6], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [-1.1, 26.0, 6.2], [2.2, 5.2, 1.3], bone_p,
                   rot=[-22, 0, 0], pivot=[0, 30.8, 6.4], share_sides=True, ppu=PPU_DET)

        m.add_cube("armorBody", [-4.65, 11.4, -2.55], [9.3, 12.9, 5.1], robe_p, ppu=PPU_HERO)
        m.add_sym_cube("armorBody", "armorBody", [-4.4, 22.4, -3.35], [4.5, 1.35, 1.1], bone_p,
                       rot=[10, 12, -16], pivot=[0.0, 22.2, -3.0], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorBody", [-0.75, 14.8, -3.65], [1.5, 7.6, 1.15], bone_p, rot=[5, 0, 0], share_sides=True, ppu=PPU_DET)
        for ry, rw, dz in ((20.6, 3.8, -3.55), (18.8, 4.0, -3.65), (17.0, 3.6, -3.50), (15.2, 2.9, -3.30)):
            m.add_sym_cube("armorBody", "armorBody", [-0.7 - rw, ry, dz], [rw, 1.05, 1.05], bone_sm,
                           rot=[6, 14, -8], pivot=[-0.7, ry + 0.5, dz + 0.4], share_sides=True, ppu=PPU_DET)

        def soul_core(f, w, h):
            ba, gl = paint_void_face(w, h, (5, 10, 8))
            return paint_gem_on_plate(ba, gl, w * 0.5, h * 0.5, w * 0.34, h * 0.36, glw, trm)

        m.add_cube("armorBody", [-1.35, 17.4, -3.95], [2.7, 2.9, 0.7], soul_core,
                   rot=[5, 0, 0], share_sides=True, ppu=PPU_HERO)
        for vy in (21.4, 19.2, 17.0, 14.8):
            m.add_cube("armorBody", [-1.15, vy, 2.35], [2.3, 1.35, 1.05], bone_sm, share_sides=True, ppu=PPU_DET)

        m.add_cube("armorBody", [-4.9, 11.5, -2.95], [9.8, 2.0, 5.9], sec_p, share_sides=True, ppu=PPU_DET)
        m.add_cube("armorBody", [-1.45, 11.6, -3.75], [2.9, 2.0, 1.1], bone_p, share_sides=True, ppu=PPU_DET)
        m.add_sym_cube("armorBody", "armorBody", [-0.95, 12.1, -3.95], [0.65, 0.65, 0.4], void_p, share_sides=True, ppu=PPU_DET)
        m.add_cube("armorBody", [-1.05, 10.7, -3.85], [2.1, 0.75, 1.0], bone_sm, share_sides=True, ppu=PPU_DET)
        m.add_cube("armorBody", [-5.0, 11.4, 2.55], [10.0, 12.2, 0.95], tat_p,
                   rot=[6, 0, 0], pivot=[0, 23.2, 2.7], ppu=PPU_HERO)
        m.add_cube("armorDecor", [-5.8, 2.4, 3.2], [11.6, 9.8, 0.85], tat_p,
                   rot=[11, 0, 0], pivot=[0, 12.0, 3.2], ppu=PPU_HERO)
        m.add_cube("armorBody", [-2.4, 6.2, -3.15], [4.8, 5.6, 0.7], tat_p,
                   rot=[-6, 0, 0], pivot=[0, 11.5, -2.8], ppu=PPU_HERO)
        m.add_sym_cube("armorDecor", "armorDecor", [-5.6, 4.2, 1.8], [1.6, 8.2, 0.75], tat_p,
                       rot=[10, 14, -12], pivot=[-4.8, 12.0, 2.2], share_sides=True, ppu=PPU_DET)

        m.add_sym_cube("armorRightArm", "armorLeftArm", [-9.5, 19.6, -1.6], [5.7, 4.6, 4.6], robe_p,
                       rot=[0, 0, -12], pivot=[-6.4, 22.0, 0.6], share_sides=True, ppu=PPU_DET)
        add_sculpted_skull_3d(m, "armorRightArm", "armorLeftArm",
                              cx=-7.5, cy=22.4, cz=-2.05, sc=0.98,
                              bone_r_ramp=trm, glow_r_ramp=glw,
                              yaw_deg=14.0, pitch_deg=4.0, roll_deg=-6.0)

        add_sculpted_arms_legs_boots(m, robe_p, sec_p, bone_sm, robe_p, bone_p, sec_p,
                                     tasset_p=tat_p, knee_gem_p=soul_core)

    # =========================================================================
    # 9. RELIQUIA ANTIGUA — Piedra tallada agrietada, runas doradas y musgo 3D
    # =========================================================================
    elif sid == "reliquia_antigua":
        stone_p = lambda f, w, h: paint_stone_carved(w, h, pri, trm, glw, rune=False, moss=True)
        stone_rune = lambda f, w, h: paint_stone_carved(w, h, pri, trm, glw, rune=True, moss=True)
        stone_clean = lambda f, w, h: paint_stone_carved(w, h, pri, trm, glw, rune=False, moss=False)
        moss_p = _solid(trm, sheen=False, bevel=True)
        moss_dk = _solid(trm[:4], sheen=False, bevel=False)

        def relic_face(f, w, h):
            if f != "north":
                return paint_stone_carved(w, h, pri, trm, glw, rune=(f == "south"), moss=True)
            ba, gl = paint_void_face(w, h, (11, 13, 12))
            return paint_slit_eyes(ba, gl, glw, ey_frac=0.50, sep_frac=0.22, len_frac=0.20, tilt=0.22, dark_void=False)

        def relic_keystone(f, w, h):
            ba, gl = paint_stone_carved(w, h, pri, trm, glw, rune=False, moss=False)
            return paint_gem_on_plate(ba, gl, w * 0.5, h * 0.5, w * 0.34, h * 0.34, glw, glw[:4])

        # Casco Reliquia Antigua con volumen monumental de templo tallado a los costados y atras
        m.add_cube("armorHead", [-4.75, 23.6, -4.75], [9.5, 9.0, 9.5], relic_face, ppu=PPU_HERO)
        m.add_sym_cube("armorHead", "armorHead", [-5.45, 29.4, -5.85], [5.55, 2.3, 2.3], stone_p,
                       rot=[10, 8, -8], pivot=[0.0, 29.8, -5.0], share_sides=True)
        # Contrafuertes laterales tallados + discos/orejeras ceremoniales de templo
        m.add_sym_cube("armorHead", "armorHead", [-5.95, 23.8, -5.2], [2.6, 6.6, 9.6], stone_p,
                       rot=[0, 8, -6], pivot=[-4.4, 26.8, -0.5], share_sides=True)
        m.add_sym_cube("armorHead", "armorHead", [-6.65, 25.8, -2.2], [1.45, 4.4, 4.6], stone_rune,
                       rot=[0, 0, -5], pivot=[-5.8, 28.0, 0.1], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [-0.95, 25.2, -5.75], [1.9, 5.8, 1.35], stone_clean, share_sides=True, ppu=PPU_DET)
        # Nuca escalonada de monolito con contrafuerte runico sobresaliente atras
        m.add_cube("armorHead", [-5.25, 25.0, 4.2], [10.5, 7.2, 2.3], stone_rune,
                   rot=[-8, 0, 0], pivot=[0, 31.8, 4.6], share_sides=True)
        m.add_cube("armorHead", [-4.2, 22.8, 5.2], [8.4, 4.0, 2.2], stone_p,
                   rot=[-16, 0, 0], pivot=[0, 26.4, 5.6], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [-2.2, 26.8, 5.8], [4.4, 4.8, 1.5], relic_keystone,
                   rot=[-10, 0, 0], share_sides=True, ppu=PPU_DET)
        # Templo escalonado superior con piedra angular dorada luminosa
        m.add_cube("armorHead", [-5.35, 31.8, -5.2], [10.7, 2.1, 11.0], stone_p, share_sides=True)
        m.add_cube("armorHead", [-4.0, 33.8, -3.9], [8.0, 2.0, 8.4], stone_rune, share_sides=True)
        m.add_cube("armorHead", [-2.35, 35.6, -2.35], [4.7, 1.65, 4.9], stone_clean, share_sides=True)
        m.add_cube("armorHead", [-1.25, 33.9, -4.35], [2.5, 2.3, 0.90], relic_keystone, share_sides=True, ppu=PPU_DET)
        # Racimos y lianas de musgo 3D con volumen en frente, costados y espalda
        m.add_cube("armorHead", [-5.75, 25.6, -5.65], [0.85, 6.4, 0.80], moss_p, rot=[5, 0, -4], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [-4.65, 29.0, -5.85], [0.70, 3.4, 0.70], moss_dk, rot=[6, 0, 2], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [4.95, 26.4, -5.65], [0.85, 5.6, 0.80], moss_p, rot=[4, 0, 5], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [5.75, 25.2, -1.4], [0.95, 6.4, 1.05], moss_p, rot=[0, 0, 6], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [-6.55, 25.6, 1.8], [0.95, 6.0, 1.05], moss_dk, rot=[-4, 0, -5], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [-3.4, 24.4, 6.6], [1.10, 5.8, 0.95], moss_p, rot=[-12, 0, 0], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [2.4, 25.2, 6.4], [1.05, 5.2, 0.95], moss_dk, rot=[-14, 0, 0], share_sides=True, ppu=PPU_DET)

        gold_relic = _trim_bevel(glw[:4])

        add_sculpted_v_cuirass(m, stone_clean, stone_rune, gold_relic, sec_p, relic_keystone,
                               back_p=stone_rune, tabard_p=stone_rune)
        add_layered_pauldron(m, stone_rune, stone_clean, top_crest_p=moss_p, heavy=True, slope=10)
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-10.5, 16.2, -2.2], [0.65, 4.8, 0.65], moss_p,
                       rot=[4, 0, -6], share_sides=True, ppu=PPU_DET)
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-10.1, 17.6, 1.4], [0.55, 3.8, 0.55], moss_dk,
                       rot=[-5, 0, -8], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorBody", [-3.4, 14.5, -3.75], [0.65, 4.4, 0.50], moss_p, rot=[6, 0, 3], share_sides=True, ppu=PPU_DET)
        add_sculpted_arms_legs_boots(m, stone_clean, stone_p, stone_clean, stone_clean, stone_p, stone_clean,
                                     tasset_p=stone_p)

    # =========================================================================
    # 10. GOLEM DE HIERRO — Acero limpio, placas apiladas y remaches 3D reales
    # =========================================================================
    elif sid == "golem_hierro":
        iron_p = lambda f, w, h: paint_brushed_iron(w, h, pri, inset=False)
        iron_in = lambda f, w, h: paint_brushed_iron(w, h, pri, inset=True)
        iron_trm = lambda f, w, h: paint_brushed_iron(w, h, trm, inset=False)
        brass_r = ramp_rgb(["#362412", "#614221", "#8F6535", "#BA8A4E", "#DEB478", "#F7DCB0"])
        brass_p = _trim_bevel(brass_r)
        rivet_p = _solid(trm[2:], sheen=True, bevel=True, wear=False)

        def golem_face(f, w, h):
            if f != "north":
                return paint_brushed_iron(w, h, pri)
            ba, gl = paint_void_face(w, h, (14, 9, 10))
            rgb = ba[..., :3].astype(np.float32)
            cy = h * 0.50
            slit = draw_aa_segment(np.zeros((h, w), np.float32), w * 0.16, cy, w * 0.84, cy, width=max(1.2, h * 0.055))
            halo = draw_aa_segment(np.zeros((h, w), np.float32), w * 0.16, cy, w * 0.84, cy, width=max(2.6, h * 0.13))
            blend_over(rgb, sample_ramp(glw, np.array(0.32)), halo, 0.6)
            blend_over(rgb, sample_ramp(glw, np.array(0.92)), slit, 0.98)
            add_glow_px(gl, sample_ramp(glw, np.array(0.94)), slit)
            return make_rgba(rgb), gl

        # Yelmo horno de Golem de Hierro con blindaje grueso lateral y bloque de escape trasero
        m.add_cube("armorHead", [-4.85, 23.6, -4.85], [9.7, 9.0, 9.7], golem_face, ppu=PPU_HERO)
        m.add_cube("armorHead", [-5.35, 31.6, -5.3], [10.7, 2.2, 11.2], iron_p, rot=[4, 0, 0], share_sides=True)
        m.add_cube("armorHead", [-2.6, 33.4, -4.8], [5.2, 1.8, 10.6], iron_trm, share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [-5.65, 29.4, -6.15], [11.3, 2.5, 2.6], iron_p, rot=[12, 0, 0], share_sides=True)
        # Filo de bronce industrial sobre la mandibula del horno
        m.add_cube("armorHead", [-3.8, 26.0, -5.90], [7.6, 0.65, 1.0], brass_p, rot=[6, 0, 0], share_sides=True, ppu=PPU_DET)
        # Placas laterales pesadas de acero cubriendo toda la sien y oreja hasta atras
        m.add_sym_cube("armorHead", "armorHead", [-6.05, 23.6, -5.3], [2.9, 6.4, 9.8], iron_p,
                       rot=[0, 6, -5], pivot=[-4.4, 26.6, -0.4], share_sides=True)
        m.add_cube("armorHead", [-3.5, 23.4, -5.80], [7.0, 2.8, 2.0], iron_trm, rot=[8, 0, 0], share_sides=True)
        # Pernos / pistones laterales prominentes en 2 niveles
        m.add_sym_cube("armorHead", "armorHead", [-6.85, 26.0, -1.8], [1.75, 3.8, 4.0], iron_trm, share_sides=True, ppu=PPU_DET)
        m.add_sym_cube("armorHead", "armorHead", [-7.35, 26.8, -1.0], [0.95, 2.2, 2.2], rivet_p, share_sides=True, ppu=PPU_DET)
        # Bloque trasero blindado del horno + cubrenuca de hierro + salidas de calor con bronce
        m.add_cube("armorHead", [-5.2, 25.0, 4.3], [10.4, 7.2, 2.4], iron_in, rot=[-8, 0, 0], pivot=[0, 31.8, 4.8], share_sides=True)
        m.add_cube("armorHead", [-4.6, 22.8, 5.2], [9.2, 3.2, 2.3], iron_trm, rot=[-18, 0, 0], pivot=[0, 26.0, 5.6], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [-2.9, 27.0, 6.2], [5.8, 4.2, 1.4], brass_p, rot=[-10, 0, 0], share_sides=True, ppu=PPU_DET)
        for rx in (-3.8, 0.0, 3.8):
            m.add_cube("armorHead", [rx - 0.40, 30.2, -6.4], [0.8, 0.8, 0.6], rivet_p, share_sides=True, ppu=PPU_DET)

        def golem_core(f, w, h):
            ba, gl = paint_brushed_iron(w, h, trm)
            return paint_gem_on_plate(ba, gl, w * 0.5, h * 0.5, w * 0.36, h * 0.36, glw, brass_r)

        add_sculpted_v_cuirass(m, sec_p, iron_in, brass_p, sec_p, brass_p, back_p=iron_in, has_gorget=True)
        m.add_cube("armorBody", [-3.9, 16.8, -3.9], [7.8, 5.4, 1.0], iron_p, rot=[7, 0, 0], share_sides=True, ppu=PPU_HERO)
        m.add_cube("armorBody", [-1.6, 17.9, -4.3], [3.2, 3.2, 0.85], golem_core, rot=[7, 0, 0], share_sides=True, ppu=PPU_HERO)
        for rx, ry in ((-3.2, 21.1), (3.2, 21.1), (-3.2, 17.4), (3.2, 17.4)):
            m.add_cube("armorBody", [rx - 0.35, ry - 0.35, -4.3], [0.7, 0.7, 0.5], rivet_p, share_sides=True, ppu=PPU_DET)

        def vent_p(f, w, h):
            ba, gl = paint_void_face(w, h, (16, 8, 8))
            rgb = ba[..., :3].astype(np.float32)
            sl = draw_aa_segment(np.zeros((h, w), np.float32), w * 0.12, h * 0.5, w * 0.88, h * 0.5, width=max(1.0, h * 0.28))
            blend_over(rgb, sample_ramp(glw, np.array(0.85)), sl, 0.95)
            add_glow_px(gl, sample_ramp(glw, np.array(0.88)), sl)
            return make_rgba(rgb), gl

        for vy in (20.6, 18.2, 15.8):
            m.add_cube("armorBody", [-2.6, vy, 2.55], [5.2, 1.15, 0.85], vent_p, share_sides=True, ppu=PPU_DET)

        add_layered_pauldron(m, iron_in, iron_trm, top_crest_p=iron_p, heavy=True, slope=10)
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-11.3, 21.6, -1.6], [1.1, 2.4, 3.2], brass_p, share_sides=True, ppu=PPU_DET)
        for ry, rz_off in ((22.4, -2.5), (22.4, 2.1), (20.0, -2.2), (20.0, 1.8)):
            m.add_sym_cube("armorRightArm", "armorLeftArm", [-10.9, ry, rz_off], [0.65, 0.65, 0.65], rivet_p,
                           share_sides=True, ppu=PPU_DET)
        add_sculpted_arms_legs_boots(m, sec_p, iron_p, iron_trm, sec_p, iron_trm, iron_p,
                                     tasset_p=iron_in)

    # =========================================================================
    # 11. ESPECTRO — Capucha curva, CRANEO 3D REAL esculpido con mandibula y tiras
    # =========================================================================
    elif sid == "espectro":
        shroud_p = lambda f, w, h: paint_cloth(w, h, pri, folds=4, tattered=False, wisp_glow=glw)
        strip_p = lambda f, w, h: paint_cloth(w, h, pri, folds=2, tattered=True, wisp_glow=glw)

        # Interior oscuro de capucha (amplio para rodear el craneo 3D sin pegarse a la cabeza)
        m.add_cube("armorHead", [-4.75, 23.6, -4.75], [9.5, 9.0, 9.5], void_p, ppu=PPU_DET)
        # CAPUCHA ESPECTRAL CURVA CON VOLUMEN GENEROSO LATERAL Y TRASERO
        m.add_sym_cube("armorHead", "armorHead", [-6.55, 23.4, -6.15], [2.75, 9.6, 12.0], shroud_p,
                       rot=[0, 9, -9], pivot=[-4.8, 28.2, -0.2], share_sides=True)
        m.add_sym_cube("armorHead", "armorHead", [-6.95, 24.4, -2.4], [1.45, 7.8, 8.2], strip_p,
                       rot=[0, -6, -12], pivot=[-5.8, 28.0, 1.6], share_sides=True, ppu=PPU_DET)
        m.add_sym_cube("armorHead", "armorHead", [-5.6, 31.8, -6.8], [5.8, 2.5, 2.9], shroud_p,
                       rot=[18, 8, -16], pivot=[0.0, 33.5, -5.9], share_sides=True)
        m.add_cube("armorHead", [-5.4, 32.7, -5.2], [10.8, 2.5, 11.2], shroud_p, rot=[-6, 0, 0], share_sides=True)
        m.add_cube("armorHead", [-4.0, 34.1, -2.2], [8.0, 1.9, 8.6], shroud_p, rot=[-14, 0, 0], share_sides=True)
        m.add_cube("armorHead", [-5.1, 26.4, 3.8], [10.2, 7.4, 3.6], shroud_p,
                   rot=[-16, 0, 0], pivot=[0, 33.2, 4.4], share_sides=True)
        m.add_cube("armorHead", [-3.7, 24.6, 6.0], [7.4, 5.8, 3.4], shroud_p,
                   rot=[-28, 0, 0], pivot=[0, 30.0, 6.4], share_sides=True)
        m.add_cube("armorHead", [-2.1, 23.4, 8.0], [4.2, 3.8, 3.2], strip_p,
                   rot=[-42, 0, 0], pivot=[0, 27.0, 8.2], share_sides=True)

        # CRANEO 3D REAL ESCULPIDO (frente redondeada multicubo, cuencas hundidas con brillo tenue,
        # nariz triangular, pomulos, mandibula separada y 7 dientes individuales 3D!)
        add_face_skull_3d(m, trm, glw)

        # Sudario con tiras colgantes 3D en V (conservado!)
        m.add_cube("armorBody", [-4.65, 11.4, -2.55], [9.3, 12.9, 5.1], shroud_p, ppu=PPU_HERO)
        m.add_sym_cube("armorBody", "armorBody", [-4.2, 15.6, -3.35], [2.1, 8.2, 0.75], shroud_p,
                       rot=[7, 6, -24], pivot=[-2.0, 19.6, -3.0], share_sides=True, ppu=PPU_DET)
        for tx, th, tz, rot in (
            (-1.2, 6.2, -3.25, [-8, 0, 0]),
            (-3.4, 5.2, -3.10, [-6, 8, -10]),
            (1.6, 5.0, -3.10, [-6, -8, 10]),
        ):
            m.add_cube("armorBody", [tx, 11.5 - th, tz], [1.9, th, 0.65], strip_p,
                       rot=rot, pivot=[tx + 0.9, 11.5, tz], ppu=PPU_DET)
        m.add_cube("armorBody", [-5.0, 11.4, 2.55], [10.0, 12.2, 0.95], strip_p,
                   rot=[7, 0, 0], pivot=[0, 23.2, 2.7], ppu=PPU_HERO)
        m.add_cube("armorDecor", [-5.6, 2.2, 3.2], [11.2, 9.8, 0.85], strip_p,
                   rot=[11, 0, 0], pivot=[0, 12.0, 3.2], ppu=PPU_HERO)
        add_layered_pauldron(m, shroud_p, sec_p, slope=20)
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-10.0, 14.0, -1.6], [1.3, 6.8, 1.1], strip_p,
                       rot=[8, 0, -12], pivot=[-9.4, 20.4, -1.0], share_sides=True, ppu=PPU_DET)
        m.add_sym_cube("armorDecor", "armorDecor", [-11.2, 8.6, 1.4], [1.5, 10.2, 0.9], strip_p,
                       rot=[12, 12, -16], pivot=[-10.2, 18.6, 1.8], share_sides=True, ppu=PPU_DET)
        add_sculpted_arms_legs_boots(m, shroud_p, sec_p, sec_p, shroud_p, sec_p, sec_p,
                                     tasset_p=strip_p)

    # =========================================================================
    # 12. DRAGON ESTELAR — Yelmo elegante de caballero dragon (SIN cara de bicho!),
    #     cuernos largos hacia atras, placas grandes limpias + constelaciones
    # =========================================================================
    elif sid == "dragon_estelar":
        cel_plate = lambda f, w, h: paint_celestial_plate(w, h, pri, trm, glw, constellations=False)
        cel_star = lambda f, w, h: paint_celestial_plate(w, h, pri, trm, glw, constellations=True)
        cel_dark = lambda f, w, h: paint_celestial_plate(w, h, sec, trm, glw, constellations=False)
        scale_ref = lambda f, w, h: paint_scales_refined(w, h, sec, trm[:5])
        scale_helm = lambda f, w, h: paint_scales_refined(w, h, pri, trm[:5])
        horn_tip = lambda f, w, h: paint_crystal(w, h, trm, glw)

        def dragoon_face(f, w, h):
            if f != "north":
                return paint_celestial_plate(w, h, pri, trm, glw, constellations=False)
            ba, gl = paint_void_face(w, h, (7, 5, 18))
            return paint_slit_eyes(ba, gl, glw, ey_frac=0.51, sep_frac=0.21, len_frac=0.20, tilt=0.42, dark_void=False)

        # YELMO ELEGANTE DE CABALLERO DRAGON CON VOLUMEN LATERAL Y ESCAMAS OCCIPITALES ATRAS
        m.add_cube("armorHead", [-4.75, 23.6, -4.75], [9.5, 9.0, 9.5], dragoon_face, ppu=PPU_HERO)
        # Boveda craneal estilizada con placas escamadas pulidas
        m.add_cube("armorHead", [-5.25, 31.6, -5.2], [10.5, 1.95, 11.0], scale_helm, rot=[5, 0, 0], share_sides=True)
        # Cresta aerodinamica de 4 laminas barridas hasta la nuca
        m.add_cube("armorHead", [-1.05, 32.4, -4.7], [2.1, 1.75, 4.0], cel_plate, rot=[10, 0, 0], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [-0.95, 32.8, -1.2], [1.9, 2.15, 4.5], trm_p, rot=[-16, 0, 0], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [-0.85, 31.4,  2.5], [1.7, 2.10, 4.2], horn_tip, rot=[-34, 0, 0], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [-0.75, 28.6,  5.2], [1.5, 2.40, 3.4], cel_plate, rot=[-46, 0, 0], share_sides=True, ppu=PPU_DET)
        # Visera frontal afilada en V + protector nasal + carrilleras escamadas envolviendo los costados
        m.add_sym_cube("armorHead", "armorHead", [-5.45, 29.4, -5.75], [5.55, 2.15, 2.15], cel_plate,
                       rot=[14, 14, -14], pivot=[0.0, 29.8, -5.0], share_sides=True)
        m.add_sym_cube("armorHead", "armorHead", [-5.35, 29.2, -5.95], [5.40, 0.55, 0.85], bevel_trm,
                       rot=[14, 14, -14], pivot=[0.0, 29.8, -5.0], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [-0.75, 25.2, -5.65], [1.5, 5.4, 1.25], bevel_trm, share_sides=True, ppu=PPU_DET)
        m.add_sym_cube("armorHead", "armorHead", [-5.95, 23.8, -5.2], [2.75, 6.2, 9.6], scale_helm,
                       rot=[0, 10, -8], pivot=[-4.4, 26.8, -0.4], share_sides=True)
        m.add_sym_cube("armorHead", "armorHead", [-6.55, 26.0, -1.6], [1.35, 3.6, 5.2], cel_plate,
                       rot=[-8, -10, -14], pivot=[-5.6, 27.8, 1.0], share_sides=True, ppu=PPU_DET)
        m.add_cube("armorHead", [-2.95, 23.5, -5.55], [5.9, 2.55, 1.85], cel_plate, rot=[12, 0, 0], share_sides=True)
        # Escamas occipitales / cubrenuca de dragon sobresaliendo atras
        m.add_cube("armorHead", [-5.1, 25.2, 4.2], [10.2, 7.0, 2.3], scale_helm,
                   rot=[-12, 0, 0], pivot=[0, 31.8, 4.6], share_sides=True)
        m.add_cube("armorHead", [-4.3, 22.8, 5.2], [8.6, 3.4, 2.4], cel_plate,
                   rot=[-24, 0, 0], pivot=[0, 26.0, 5.6], share_sides=True, ppu=PPU_DET)
        # CUERNOS ELEGANTES EN CURVA S LARGOS HACIA ATRAS + ALETAS LATERALES
        m.add_curved_horn("armorHead", "armorHead",
                          [[-4.0, 31.0, -1.6], [-5.8, 33.6, 0.6], [-6.9, 36.0, 3.4],
                           [-7.0, 37.6, 6.6], [-6.2, 39.8, 9.4], [-5.0, 41.2, 10.8]],
                          [2.15, 1.80, 1.48, 1.18, 0.88],
                          [cel_dark, cel_plate, cel_plate, trm_p, horn_tip])
        m.add_curved_horn("armorHead", "armorHead",
                          [[-5.3, 27.6, -0.6], [-7.1, 28.8, 2.2], [-8.0, 30.0, 5.0]],
                          [1.35, 0.88], [cel_plate, horn_tip])

        def star_core(f, w, h):
            ba, gl = paint_celestial_plate(w, h, pri, trm, glw, constellations=False)
            return paint_gem_on_plate(ba, gl, w * 0.5, h * 0.5, w * 0.32, h * 0.38, glw, trm)

        # CUERPO REFINADO: placas grandes pulidas con constelaciones finas + escamas grandes solo en capa base/faldones!
        add_sculpted_v_cuirass(m, scale_ref, cel_star, bevel_trm, cel_dark, star_core,
                               back_p=cel_star, tabard_p=scale_ref)
        m.add_cube("armorBody", [-1.4, 18.0, -4.1], [2.8, 3.4, 0.85], star_core,
                   rot=[8, 0, 0], share_sides=True, ppu=PPU_HERO)
        # Hombreras de pinones draconicos (placas grandes limpias + filo amatista barriendo atras)
        add_layered_pauldron(m, cel_star, bevel_trm, top_crest_p=horn_tip, slope=18)
        m.add_curved_horn("armorRightArm", "armorLeftArm",
                          [[-9.2, 23.6, 0.2], [-11.0, 26.0, 2.2], [-11.2, 27.6, 4.2]],
                          [1.45, 0.90], [cel_plate, horn_tip])
        # Alas chicas de dragon estelar refinadas (dorsal horneado + membrana estelar en armorDecor)
        m.add_sym_cube("armorBody", "armorBody", [-3.8, 16.4, 2.5], [2.8, 6.0, 0.9], cel_star,
                       rot=[8, -16, -12], pivot=[-1.4, 20.5, 2.8], share_sides=True, ppu=PPU_DET)
        m.add_curved_horn("armorDecor", "armorDecor",
                          [[-3.0, 21.8, 3.0], [-7.8, 25.0, 4.4], [-13.6, 24.4, 5.4]],
                          [1.3, 0.95], [trm_p, horn_tip])
        m.add_sym_cube("armorDecor", "armorDecor", [-12.8, 14.8, 3.8], [9.2, 9.2, 0.75], cel_star,
                       rot=[12, -26, -16], pivot=[-3.6, 21.6, 3.8], share_sides=True, ppu=PPU_HERO)
        add_sculpted_arms_legs_boots(m, scale_ref, cel_plate, bevel_trm, cel_dark, cel_plate, cel_plate,
                                     tasset_p=scale_ref, knee_gem_p=star_core)

    return m.finalize()


# ---------------------------------------------------------------------------
# Renderizado de iconos volumetricos 72x72 desde la geometria 3D original
# ---------------------------------------------------------------------------
def _piece_quads(geo, tex_size, piece):
    cubes = G.collect_cubes(geo)
    sel = []
    core = []
    for c in cubes:
        r = c["root"]
        bn = c["bone"].lower()
        if piece == "helmet":
            if r == "head":
                sel.append(c); core.append(c)
        elif piece == "chestplate":
            if r in ("body", "rarm", "larm"):
                if c["box"][4] > 9.5 or r in ("rarm", "larm"):
                    sel.append(c); core.append(c)
            elif bn == "armordecor" and c["box"][4] > 12.0:
                sel.append(c)
        elif piece == "leggings":
            if r in ("rleg", "lleg") and "boot" not in bn:
                sel.append(c); core.append(c)
            elif r == "body" and c["box"][4] <= 15.0:
                sel.append(c); core.append(c)
        elif piece == "boots":
            if "boot" in bn:
                sel.append(c); core.append(c)
    quads = []
    core_pts = []
    for c in sel:
        is_core = c in core
        for pts, uvs in G.cube_quads(c, tex_size):
            if piece == "boots":
                dx = -0.8 if pts[:, 0].mean() < 0 else 0.8
                pts = pts + np.array([dx, 0.0, 0.0])
            quads.append((pts, uvs))
            if is_core:
                core_pts.append(pts)
    return quads, core_pts


def render_volumetric_icon(geo, tex_arr, glow_arr, tex_size, piece, outline_col):
    """Icono 72x72 con volumen 3D real, iluminacion heroica, glow fino y contorno nitido."""
    quads, core_pts = _piece_quads(geo, tex_size, piece)
    if not quads:
        return Image.new("RGBA", (72, 72), (0, 0, 0, 0))

    comp = tex_arr.copy()
    if glow_arr is not None:
        gm = glow_arr[..., 3] > 0.5
        comp[gm, :3] = np.clip(glow_arr[gm, :3] * 1.18, 0, 1)
        comp[gm, 3] = 1.0

    pts_all = np.concatenate([q[0] for q in quads])
    pts_core = np.concatenate(core_pts) if core_pts else pts_all
    lo, hi = pts_all.min(0), pts_all.max(0)
    clo, chi = pts_core.min(0), pts_core.max(0)
    ctr = (clo + chi) / 2.0
    span_all = float(np.linalg.norm(hi - lo))
    span_core = float(np.linalg.norm(chi - clo))
    span = max(min(span_all, span_core * 1.25), 1.0)

    angles = {
        "helmet": (26, 12),
        "chestplate": (20, 10),
        "leggings": (18, 10),
        "boots": (30, -8),
    }
    yaw, pitch = angles[piece]
    sz = 216
    sc = sz * 0.86 / span
    raw = G.render_view([(quads, comp)], yaw, pitch=pitch, w=sz, h=sz, scale=sc,
                        center=ctr, y_shift=0.0, ambient=0.62, diffuse=0.45)
    bb = raw.getbbox()
    if not bb:
        return Image.new("RGBA", (72, 72), (0, 0, 0, 0))
    crop = raw.crop(bb)
    crop.thumbnail((64, 64), Image.Resampling.LANCZOS)
    a = np.array(crop)
    mask = a[..., 3] >= 90
    if mask.any():
        rgb = a[..., :3].astype(np.float32) / 255.0
        luma = rgb @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
        med = float(np.median(luma[mask]))
        if med < 0.26:
            rgb = np.clip(rgb ** 0.72, 0, 1)
        else:
            rgb = np.clip((rgb - 0.5) * 1.08 + 0.52, 0, 1)
        a[..., :3] = (rgb * 255).astype(np.uint8)
        a[..., 3] = np.where(mask, 255, 0).astype(np.uint8)
    clean = Image.fromarray(a, "RGBA")

    canvas = Image.new("RGBA", (72, 72), (0, 0, 0, 0))
    ox, oy = (72 - clean.width) // 2, (72 - clean.height) // 2
    canvas.alpha_composite(clean, (ox, oy))
    ca = np.array(canvas)
    solid = ca[..., 3] > 0
    dil = solid.copy()
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2),
                   (1, 1), (-1, 1), (1, -1), (-1, -1)):
        dil |= np.roll(np.roll(solid, dy, 0), dx, 1)
    border = dil & ~solid
    ca[border] = outline_col
    return Image.fromarray(ca, "RGBA")


# ---------------------------------------------------------------------------
# Escritura de fuentes originales y salidas horneadas
# ---------------------------------------------------------------------------
def write_all_sources(s, geo, raw_tex, raw_glow, hum_img, leg_img, helm_model, helm_tex_img, icons):
    sid = s["id"]
    for sub in (
        "modelos",
        "equipment",
        "textures/entity/equipment/humanoid",
        "textures/entity/equipment/humanoid_leggings",
        "textures/item",
        "models/item",
        "items",
    ):
        (OUT_SRC / sub).mkdir(parents=True, exist_ok=True)

    (OUT_MOD / f"{sid}.geo.json").write_text(json.dumps(geo, indent=2) + "\n", encoding="utf-8")
    raw_tex.save(OUT_MOD / f"{sid}.png")
    raw_glow.save(OUT_MOD / f"{sid}_glowmask.png")

    hum_img.save(OUT_SRC / f"textures/entity/equipment/humanoid/{sid}.png")
    leg_img.save(OUT_SRC / f"textures/entity/equipment/humanoid_leggings/{sid}.png")
    helm_tex_img.save(OUT_SRC / f"textures/item/{sid}_helmet_3d.png")

    eq_json = {
        "layers": {
            "humanoid": [{"texture": f"astral:{sid}"}],
            "humanoid_leggings": [{"texture": f"astral:{sid}"}],
        }
    }
    (OUT_SRC / f"equipment/{sid}.json").write_text(json.dumps(eq_json, indent=2) + "\n", encoding="utf-8")
    (OUT_SRC / f"models/item/{sid}_helmet_3d.json").write_text(json.dumps(helm_model, indent=1) + "\n", encoding="utf-8")

    for piece, icon_img in icons.items():
        iid = f"{sid}_{piece}"
        icon_img.save(OUT_SRC / f"textures/item/{iid}.png")
        m_2d = {"parent": "minecraft:item/generated", "textures": {"layer0": f"astral:item/{iid}"}}
        (OUT_SRC / f"models/item/{iid}.json").write_text(json.dumps(m_2d, indent=2) + "\n", encoding="utf-8")
        if piece == "helmet":
            item_def = {
                "model": {
                    "type": "minecraft:select",
                    "property": "minecraft:display_context",
                    "cases": [{"when": ["head"], "model": {"type": "minecraft:model", "model": f"astral:item/{sid}_helmet_3d"}}],
                    "fallback": {"type": "minecraft:model", "model": f"astral:item/{iid}"},
                }
            }
        else:
            item_def = {"model": {"type": "minecraft:model", "model": f"astral:item/{iid}"}}
        (OUT_SRC / f"items/{iid}.json").write_text(json.dumps(item_def, indent=2) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Vistas previas con el renderizador de armaduras_geo (G.render_view)
# ---------------------------------------------------------------------------
def load_font(size, bold=False):
    for p in (
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                pass
    return ImageFont.load_default()


def render_baked_views(mq, mt, hq, lq, hum_img, leg_img, helm_model, helm_tex_arr):
    ht = np.asarray(hum_img, np.float32) / 255.0
    lt = np.asarray(leg_img, np.float32) / 255.0
    hm_q = T.helmet_quads(helm_model, None)
    layers = [(mq, mt), (lq, lt), (hq, ht), (hm_q, helm_tex_arr)]
    return [
        G.render_view(layers, 24, pitch=10, w=250, h=400, scale=8.0, y_shift=2.4),
        G.render_view(layers, 86, pitch=8, w=210, h=400, scale=8.0, y_shift=2.4),
        G.render_view(layers, 202, pitch=10, w=250, h=400, scale=8.0, y_shift=2.4),
    ]


def load_server_ref_layers(mq, mt, hq, lq, sid):
    """Carga capas horneadas de una armadura actual (desde FINAL_ZIP o armaduras-t6-10)."""
    t6_dir = PRIV / "build" / "entregas" / "armaduras-t6-10" / "pack" / "assets" / "astral"
    if FINAL_ZIP.exists():
        with zipfile.ZipFile(FINAL_ZIP) as z:
            names = set(z.namelist())
            hp = f"assets/astral/textures/entity/equipment/humanoid/{sid}.png"
            lp = f"assets/astral/textures/entity/equipment/humanoid_leggings/{sid}.png"
            mp = f"assets/astral/models/item/{sid}_casco_3d.json"
            tp = f"assets/astral/textures/item/{sid}_casco.png"
            if hp in names and lp in names:
                ht = np.asarray(Image.open(io.BytesIO(z.read(hp))).convert("RGBA"), np.float32) / 255.0
                lt = np.asarray(Image.open(io.BytesIO(z.read(lp))).convert("RGBA"), np.float32) / 255.0
                layers = [(mq, mt), (lq, lt), (hq, ht)]
                if mp in names and tp in names:
                    hm = json.loads(z.read(mp))
                    if hm.get("elements"):
                        hm_q = T.helmet_quads(hm, None)
                        hm_t = np.asarray(Image.open(io.BytesIO(z.read(tp))).convert("RGBA"), np.float32) / 255.0
                        layers.append((hm_q, hm_t))
                return layers
    hp = t6_dir / f"textures/entity/equipment/humanoid/{sid}.png"
    lp = t6_dir / f"textures/entity/equipment/humanoid_leggings/{sid}.png"
    mp = t6_dir / f"models/item/{sid}_casco_3d.json"
    tp = t6_dir / f"textures/item/{sid}_casco.png"
    if hp.exists() and lp.exists():
        ht = np.asarray(Image.open(hp).convert("RGBA"), np.float32) / 255.0
        lt = np.asarray(Image.open(lp).convert("RGBA"), np.float32) / 255.0
        layers = [(mq, mt), (lq, lt), (hq, ht)]
        if mp.exists() and tp.exists():
            hm = json.loads(mp.read_text(encoding="utf-8"))
            if hm.get("elements"):
                hm_q = T.helmet_quads(hm, None)
                hm_t = np.asarray(Image.open(tp).convert("RGBA"), np.float32) / 255.0
                layers.append((hm_q, hm_t))
        return layers
    return None


def make_baked_sheet(items, mq, mt, hq, lq, title, out_path):
    cols, rows = 2, 3
    cw, ch = 820, 505
    pad = 24
    hdr_h = 68
    sheet = Image.new("RGBA", (cols * cw + (cols + 1) * pad, hdr_h + rows * ch + (rows + 1) * pad), (232, 235, 240, 255))
    d = ImageDraw.Draw(sheet)
    f_title = load_font(26, bold=True)
    f_card = load_font(21, bold=True)
    f_sub = load_font(14, bold=False)
    f_lbl = load_font(14, bold=True)

    d.rectangle((0, 0, sheet.width, hdr_h), fill=(24, 28, 38, 255))
    d.text((28, 18), title, fill=(242, 244, 248), font=f_title)

    for idx, it in enumerate(items):
        s = it["s"]
        c, r = idx % cols, idx // cols
        x0 = pad + c * (cw + pad)
        y0 = hdr_h + pad + r * (ch + pad)
        d.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=12, fill=(242, 244, 248, 255), outline=(194, 200, 212, 255), width=2)
        d.rectangle((x0 + 2, y0 + 2, x0 + cw - 2, y0 + 62), fill=(34, 39, 52, 255))
        d.text((x0 + 18, y0 + 10), f"{s['num']}. {s['name']}", fill=(248, 248, 252), font=f_card)
        d.text((x0 + 18, y0 + 38), f"{s['origin']}  -  {s['motif']}", fill=(182, 192, 212), font=f_sub)

        for pi, piece in enumerate(PIECES):
            ix = x0 + cw - 230 + pi * 54
            iy = y0 + 7
            d.rounded_rectangle((ix, iy, ix + 48, iy + 48), radius=6, fill=(20, 23, 32, 255), outline=(72, 80, 102, 255))
            sheet.alpha_composite(it["icons"][piece].resize((44, 44), Image.Resampling.LANCZOS), (ix + 2, iy + 2))

        views = render_baked_views(mq, mt, hq, lq, it["hum"], it["leg"], it["helm"], it["tex_comp"])
        vx_offsets = (28, 300, 535)
        for vi, (im, label) in enumerate(zip(views, ("Frente", "Costado", "Espalda"))):
            vx = x0 + vx_offsets[vi]
            vy = y0 + 68
            sheet.alpha_composite(im, (vx, vy))
            tw_lbl = d.textlength(label, font=f_lbl)
            d.text((vx + im.width / 2 - tw_lbl / 2, y0 + ch - 28), label, fill=(68, 76, 94), font=f_lbl)

    sheet.save(out_path)


def make_model_sheet(items, mq, mt, out_path):
    cols, rows = 3, 4
    cw, ch = 530, 445
    pad = 20
    hdr_h = 68
    sheet = Image.new("RGBA", (cols * cw + (cols + 1) * pad, hdr_h + rows * ch + (rows + 1) * pad), (232, 235, 240, 255))
    d = ImageDraw.Draw(sheet)
    f_title = load_font(26, bold=True)
    f_card = load_font(19, bold=True)
    f_lbl = load_font(13, bold=True)

    d.rectangle((0, 0, sheet.width, hdr_h), fill=(24, 28, 38, 255))
    d.text((26, 18), "AstralRPG — 12 Modelos 3D Originales sin Hornear (E3e, GeckoLib .geo.json)", fill=(242, 244, 248), font=f_title)

    for idx, it in enumerate(items):
        s = it["s"]
        c, r = idx % cols, idx // cols
        x0 = pad + c * (cw + pad)
        y0 = hdr_h + pad + r * (ch + pad)
        d.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=10, fill=(242, 244, 248, 255), outline=(192, 198, 210, 255), width=2)
        d.rectangle((x0 + 2, y0 + 2, x0 + cw - 2, y0 + 44), fill=(34, 39, 52, 255))
        d.text((x0 + 14, y0 + 11), f"{s['num']}. {s['name']} (Modelo 3D)", fill=(246, 248, 252), font=f_card)

        mod_q = G.geo_quads(it["geo"])
        layers = [(mq, mt), (mod_q, it["tex_comp"])]
        f_im = G.render_view(layers, 28, pitch=10, w=255, h=370, scale=7.2, y_shift=2.4)
        b_im = G.render_view(layers, 206, pitch=10, w=255, h=370, scale=7.2, y_shift=2.4)
        sheet.alpha_composite(f_im, (x0 + 8, y0 + 48))
        sheet.alpha_composite(b_im, (x0 + 266, y0 + 48))
        d.text((x0 + 108, y0 + ch - 24), "Frente 3D", fill=(72, 80, 98), font=f_lbl)
        d.text((x0 + 362, y0 + ch - 24), "Espalda 3D", fill=(72, 80, 98), font=f_lbl)

    sheet.save(out_path)


def make_comparison_sheet(items, mq, mt, hq, lq, out_path):
    """Comparativa directa (mismo render y tamano): 13 actuales vs 12 nuevas en grilla 5x5."""
    cards = []
    for sid, label in REF_ARMORS:
        layers = load_server_ref_layers(mq, mt, hq, lq, sid)
        if layers is not None:
            im = G.render_view(layers, 24, pitch=10, w=240, h=370, scale=7.6, y_shift=2.4)
            cards.append((label, im, True))

    for it in items:
        s = it["s"]
        ht = np.asarray(it["hum"], np.float32) / 255.0
        lt = np.asarray(it["leg"], np.float32) / 255.0
        hm_q = T.helmet_quads(it["helm"], None)
        layers = [(mq, mt), (lq, lt), (hq, ht), (hm_q, it["tex_comp"])]
        im = G.render_view(layers, 24, pitch=10, w=240, h=370, scale=7.6, y_shift=2.4)
        cards.append((f"{s['num']}. {s['name']}", im, False))

    cols = 5
    rows = (len(cards) + cols - 1) // cols
    cw, ch = 256, 425
    pad = 16
    hdr_h = 70
    sheet = Image.new("RGBA", (cols * cw + (cols + 1) * pad, hdr_h + rows * ch + (rows + 1) * pad), (232, 235, 240, 255))
    d = ImageDraw.Draw(sheet)
    f_title = load_font(25, bold=True)
    f_lbl = load_font(15, bold=True)

    d.rectangle((0, 0, sheet.width, hdr_h), fill=(24, 28, 38, 255))
    d.text((24, 19), "Comparativa directa (mismo render y tamano, K=4): 13 Armaduras Actuales vs 12 Nuevas (E3e)",
           fill=(242, 244, 248), font=f_title)

    for idx, (label, im, is_ref) in enumerate(cards):
        c, r = idx % cols, idx // cols
        x0 = pad + c * (cw + pad)
        y0 = hdr_h + pad + r * (ch + pad)
        outline = (212, 160, 45, 255) if is_ref else (142, 162, 196, 255)
        fill = (248, 245, 236, 255) if is_ref else (242, 245, 250, 255)
        d.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=10, fill=fill, outline=outline, width=3 if is_ref else 2)
        d.rectangle((x0 + 2, y0 + 2, x0 + cw - 2, y0 + 40), fill=(62, 46, 20, 255) if is_ref else (30, 38, 54, 255))
        d.text((x0 + 11, y0 + 11), label, fill=(250, 246, 230) if is_ref else (242, 245, 250), font=f_lbl)
        sheet.alpha_composite(im, (x0 + (cw - im.width) // 2, y0 + 46))

    sheet.save(out_path)


def make_detail_zoom_sheet(items, mq, mt, hq, lq, out_path):
    """Zoom cercano de casco y pechera de cada una de las 12 nuevas al lado de Destructor."""
    dest_layers = load_server_ref_layers(mq, mt, hq, lq, "armadura_destroyer_armor")
    zw, zh = 270, 320
    zoom_kw = dict(yaw=22, pitch=10, w=zw, h=zh, scale=12.6, center=(0.0, 26.2, 0.0), y_shift=0.2)
    dest_im = G.render_view(dest_layers, **zoom_kw) if dest_layers is not None else Image.new("RGBA", (zw, zh))

    # 4 filas x 4 columnas: columna 0 = Destructor (Ref. T10), columnas 1-3 = 3 sets nuevos por fila
    cols, rows = 4, 4
    cw, ch = 286, 372
    pad = 16
    hdr_h = 70
    sheet = Image.new("RGBA", (cols * cw + (cols + 1) * pad, hdr_h + rows * ch + (rows + 1) * pad), (232, 235, 240, 255))
    d = ImageDraw.Draw(sheet)
    f_title = load_font(24, bold=True)
    f_lbl = load_font(16, bold=True)
    f_sub = load_font(12, bold=False)

    d.rectangle((0, 0, sheet.width, hdr_h), fill=(24, 28, 38, 255))
    d.text((24, 19), "Zoom Casco y Pechera (E3e): Destructor (Ref. T10) al lado de las 12 Armaduras Nuevas",
           fill=(242, 244, 248), font=f_title)

    for r in range(rows):
        row_items = items[r * 3:(r + 1) * 3]
        entries = [("Destructor (Ref. T10)", "Referencia T10", dest_im, True)]
        for it in row_items:
            s = it["s"]
            ht = np.asarray(it["hum"], np.float32) / 255.0
            lt = np.asarray(it["leg"], np.float32) / 255.0
            hm_q = T.helmet_quads(it["helm"], None)
            layers = [(mq, mt), (lq, lt), (hq, ht), (hm_q, it["tex_comp"])]
            im = G.render_view(layers, **zoom_kw)
            entries.append((f"{s['num']}. {s['name']}", f"{it['cubes']} cubos | atlas {it['used']:.0f}%", im, False))

        for c, (label, sub, im, is_ref) in enumerate(entries):
            x0 = pad + c * (cw + pad)
            y0 = hdr_h + pad + r * (ch + pad)
            outline = (212, 160, 45, 255) if is_ref else (142, 162, 196, 255)
            fill = (248, 245, 236, 255) if is_ref else (242, 245, 250, 255)
            d.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=10, fill=fill, outline=outline, width=3 if is_ref else 2)
            d.rectangle((x0 + 2, y0 + 2, x0 + cw - 2, y0 + 48), fill=(62, 46, 20, 255) if is_ref else (30, 38, 54, 255))
            d.text((x0 + 12, y0 + 7), label, fill=(250, 246, 230) if is_ref else (242, 245, 250), font=f_lbl)
            d.text((x0 + 12, y0 + 28), sub, fill=(220, 200, 155) if is_ref else (170, 184, 208), font=f_sub)
            sheet.alpha_composite(im, (x0 + (cw - im.width) // 2, y0 + 50))

    sheet.save(out_path)


def make_icons_sheet(items, out_path):
    cols, rows = 4, 12
    cw, ch = 224, 128
    left_w = 290
    hdr_h = 90
    sheet = Image.new("RGBA", (left_w + cols * cw + 24, hdr_h + rows * ch + 24), (22, 25, 34, 255))
    d = ImageDraw.Draw(sheet)
    f_title = load_font(26, bold=True)
    f_set = load_font(19, bold=True)
    f_sub = load_font(13, bold=False)
    f_col = load_font(17, bold=True)

    d.rectangle((0, 0, sheet.width, hdr_h), fill=(15, 17, 24, 255))
    d.text((24, 14), "AstralRPG — 48 Iconos Volumetricos 72x72 de las 12 Armaduras Nuevas (E3e)", fill=(242, 245, 250), font=f_title)
    d.line([(16, 52), (sheet.width - 16, 52)], fill=(45, 52, 70, 255), width=2)
    for ci, piece in enumerate(PIECES):
        d.text((left_w + ci * cw + 58, 60), PIECE_ES[piece], fill=(180, 194, 220), font=f_col)

    for r, it in enumerate(items):
        s = it["s"]
        y0 = hdr_h + 12 + r * ch
        bg = (28, 32, 43, 255) if r % 2 == 0 else (33, 37, 50, 255)
        d.rounded_rectangle((12, y0 + 3, sheet.width - 12, y0 + ch - 3), radius=8, fill=bg, outline=(52, 58, 76, 255))
        d.text((26, y0 + 32), f"{s['num']}. {s['name']}", fill=(240, 244, 252), font=f_set)
        d.text((26, y0 + 60), s["origin"], fill=(155, 168, 194), font=f_sub)
        for ci, piece in enumerate(PIECES):
            x0 = left_w + ci * cw
            icon = it["icons"][piece]
            d.rounded_rectangle((x0 + 8, y0 + 12, x0 + 112, y0 + 116), radius=6, fill=(18, 20, 28, 255), outline=(66, 74, 98, 255))
            zoomed = icon.resize((94, 94), Image.Resampling.LANCZOS)
            sheet.alpha_composite(zoomed, (x0 + 13, y0 + 17))
            sheet.alpha_composite(icon, (x0 + 126, y0 + 27))
            d.text((x0 + 140, y0 + 102), "72px", fill=(115, 126, 152), font=f_sub)

    sheet.save(out_path)


def mannequin_head_only(mt):
    """Solo la cabeza 8x8 del jugador (sin cuerpo) para renderizar los 12 cascos aislados."""
    geo = {
        "description": {"texture_width": 64, "texture_height": 64},
        "bones": [{"name": "h", "cubes": [{"origin": [-4, 24, -4], "size": [8, 8, 8], "uv": [0, 0]}]}],
    }
    return G.geo_quads(geo), mt


def make_helmets_sheet(items, mt, out_path):
    """Grilla 3x4 dedicada: SOLO los 12 cascos 3D grandes de Frente y Perfil para verificar identidad unica."""
    hq_only, ht_only = mannequin_head_only(mt)
    cols, rows = 3, 4
    vw, vh = 290, 310
    cw, ch = vw * 2 + 28, vh + 84
    pad = 18
    hdr_h = 72
    sheet = Image.new("RGBA", (cols * cw + (cols + 1) * pad, hdr_h + rows * ch + (rows + 1) * pad), (232, 235, 240, 255))
    d = ImageDraw.Draw(sheet)
    f_title = load_font(26, bold=True)
    f_card = load_font(20, bold=True)
    f_sub = load_font(13, bold=False)
    f_lbl = load_font(14, bold=True)

    d.rectangle((0, 0, sheet.width, hdr_h), fill=(24, 28, 38, 255))
    d.text((24, 20), "AstralRPG — Comparativa de los 12 Cascos 3D: Frente y Perfil (E3e)",
           fill=(242, 244, 248), font=f_title)

    for idx, it in enumerate(items):
        s = it["s"]
        c, r = idx % cols, idx // cols
        x0 = pad + c * (cw + pad)
        y0 = hdr_h + pad + r * (ch + pad)
        d.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=10, fill=(242, 245, 250, 255), outline=(142, 162, 196, 255), width=2)
        d.rectangle((x0 + 2, y0 + 2, x0 + cw - 2, y0 + 54), fill=(30, 38, 54, 255))
        d.text((x0 + 14, y0 + 8), f"{s['num']}. {s['name']}", fill=(246, 248, 252), font=f_card)
        d.text((x0 + 14, y0 + 32), s.get("helm_tag", s["motif"]), fill=(176, 190, 214), font=f_sub)

        hm_q = T.helmet_quads(it["helm"], None)
        layers = [(hq_only, ht_only), (hm_q, it["tex_comp"])]
        front_im = G.render_view(layers, 0, pitch=6, w=vw, h=vh, scale=11.6, center=(0.0, 30.8, 0.0), y_shift=0.4)
        side_im = G.render_view(layers, 86, pitch=6, w=vw, h=vh, scale=11.6, center=(0.0, 30.8, 0.0), y_shift=0.4)

        sheet.alpha_composite(front_im, (x0 + 10, y0 + 56))
        sheet.alpha_composite(side_im, (x0 + vw + 18, y0 + 56))
        d.line([(x0 + vw + 14, y0 + 66), (x0 + vw + 14, y0 + ch - 28)], fill=(208, 214, 224, 255), width=1)
        d.text((x0 + 10 + vw // 2 - 22, y0 + ch - 24), "Frente", fill=(68, 76, 94), font=f_lbl)
        d.text((x0 + vw + 18 + vw // 2 - 18, y0 + ch - 24), "Perfil", fill=(68, 76, 94), font=f_lbl)

    sheet.save(out_path)


# ---------------------------------------------------------------------------
# Pipeline principal
# ---------------------------------------------------------------------------
def build_one(s):
    sid = s["id"]
    geo_full, raw_tex, raw_glow = build_armor_3d(s)
    OUT_MOD.mkdir(parents=True, exist_ok=True)
    geo_path = OUT_MOD / f"{sid}.geo.json"
    tex_path = OUT_MOD / f"{sid}.png"
    glow_path = OUT_MOD / f"{sid}_glowmask.png"
    geo_path.write_text(json.dumps(geo_full, indent=2) + "\n", encoding="utf-8")
    raw_tex.save(tex_path)
    raw_glow.save(glow_path)

    geo = G.load_geo(geo_path)
    desc = geo["description"]
    tex_size = (desc["texture_width"], desc["texture_height"])
    tex_comp = G.load_tex(tex_path, glow_path)
    tex_base = G.load_tex(tex_path)
    glow_arr = G.load_tex(glow_path)

    cubes = G.collect_cubes(geo)
    hum_arr, leg_arr = T.bake(cubes, tex_comp, tex_size, {})
    hum_img, leg_img = T.to_img(hum_arr), T.to_img(leg_arr)
    helm_model = T.helmet_model(cubes, f"astral:item/{sid}_helmet_3d", tex_size)
    helm_tex_img = Image.fromarray((np.clip(tex_comp, 0, 1) * 255).astype(np.uint8), "RGBA")

    outline_col = s["outline"]
    icons = {
        piece: render_volumetric_icon(geo, tex_base, glow_arr, tex_size, piece, outline_col)
        for piece in PIECES
    }

    write_all_sources(s, geo_full, raw_tex, raw_glow, hum_img, leg_img, helm_model, helm_tex_img, icons)
    used_pct = float((np.asarray(raw_tex)[..., 3] > 0).mean() * 100.0)
    return {
        "s": s, "geo": geo, "tex_comp": tex_comp,
        "hum": hum_img, "leg": leg_img, "helm": helm_model, "icons": icons,
        "cubes": len(cubes), "used": used_pct,
    }


def main(argv=None):
    only = set(argv or [])
    OUT_PREV.mkdir(parents=True, exist_ok=True)
    mq, mt = G.mannequin()
    hq, lq = T.vanilla_geo()

    items = []
    for s in SETS:
        if only and s["id"] not in only:
            continue
        it = build_one(s)
        items.append(it)
        print(f"ok {s['num']:02d} {s['id']:18s} hum={it['hum'].size} cubes={it['cubes']:3d} atlas={it['used']:4.1f}%")

    if not only:
        make_baked_sheet(items[:6], mq, mt, hq, lq,
                         "AstralRPG — 12 Armaduras Nuevas Horneadas (1-6, E3e, pipeline K=4)",
                         OUT_PREV / "armaduras-nuevas-1.png")
        make_baked_sheet(items[6:], mq, mt, hq, lq,
                         "AstralRPG — 12 Armaduras Nuevas Horneadas (7-12, E3e, pipeline K=4)",
                         OUT_PREV / "armaduras-nuevas-2.png")
        make_comparison_sheet(items, mq, mt, hq, lq,
                              OUT_PREV / "armaduras-nuevas-vs-actuales.png")
        make_detail_zoom_sheet(items, mq, mt, hq, lq,
                               OUT_PREV / "armaduras-nuevas-detalle.png")
        make_model_sheet(items, mq, mt,
                         OUT_PREV / "armaduras-nuevas-modelo.png")
        make_icons_sheet(items, OUT_PREV / "armaduras-nuevas-iconos.png")
        make_helmets_sheet(items, mt, OUT_PREV / "armaduras-nuevas-cascos.png")
        print(f"Listo: {len(items)} modelos 3D originales, {len(items) * 4} iconos 72px y 7 vistas previas.")


if __name__ == "__main__":
    main(sys.argv[1:])
