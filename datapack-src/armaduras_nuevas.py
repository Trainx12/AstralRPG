# -*- coding: utf-8 -*-
"""Arte 3D original y horneado de las 12 armaduras nuevas (Plan E3c — segunda vuelta).

Construye 12 modelos 3D GeckoLib originales (`.geo.json` con huesos bipedHead/bipedBody/
bipedRightArm/bipedLeftArm/bipedRightLeg/bipedLeftLeg + piezas 3D propias) y sus texturas
256x256 sombreadas + glowmask en `datapack-src/pack-source/armaduras_nuevas/modelos/`.

Luego hornea cada set con el MISMO pipeline de `armaduras_t6_10.py` (`bake`, `helmet_model`,
`to_img`, `K=4` -> texturas equipment 256x128 + casco 3D completo), genera 48 iconos 72x72
volumetricos renderizados desde la geometria 3D y produce las 5 hojas de vista previa en
`build/previews/`:
  - `armaduras-nuevas-1.png` (sets 1-6 horneados: frente, costado, espalda)
  - `armaduras-nuevas-2.png` (sets 7-12 horneados: frente, costado, espalda)
  - `armaduras-nuevas-vs-actuales.png` (los 12 sets al lado de Destructor, Manto Mortal y Absolucion)
  - `armaduras-nuevas-modelo.png` (los 12 modelos 3D originales sin hornear: frente y espalda)
  - `armaduras-nuevas-iconos.png` (48 iconos 72px con volumen)

Uso (desde raiz o datapack-src):
  python datapack-src/armaduras_nuevas.py [id ...]
"""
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

REF_ARMORS = [
    ("armadura_destroyer_armor", "Destructor (Ref. T10)"),
    ("armadura_deathmantle_armor", "Manto Mortal (Ref. T10)"),
    ("armadura_absolution_robe", "Absolucion (Ref. T10)"),
]

TEX_W, TEX_H = 256, 256
PPU = 2  # 2 pixeles de textura por unidad Blockbench -> nitido con K=4


def h2c(hx, a=255):
    hx = hx.lstrip("#")
    return (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16), a)


def ramp(hexes):
    return [h2c(x) for x in hexes]


# ---------------------------------------------------------------------------
# Paletas acotadas (6-7 tonos hue-shifted por material, sin ruido)
# ---------------------------------------------------------------------------
SETS = [
    {
        "id": "colmena", "num": 1, "name": "Set de la Colmena", "origin": "Caza de aranas",
        "motif": "Quitina violacea, 6 ojos rubi, patas de arana en espalda",
        "pri": ramp(["#110B1A", "#1E1430", "#2E1F4A", "#432E6B", "#5B418C", "#785CAE", "#9E84CF"]),
        "sec": ramp(["#0B0712", "#160F24", "#24193B", "#352654", "#4A3673", "#624B91"]),
        "trim": ramp(["#3D304F", "#614E7A", "#8A74A6", "#B6A1D1", "#DBCFF0", "#F5EFFC"]),
        "glow": ramp(["#59061B", "#A80E35", "#EB1E50", "#FF6E92", "#FFE0E8"]),
    },
    {
        "id": "eclipse", "num": 2, "name": "Set del Eclipse", "origin": "Caza de lobos",
        "motif": "Capucha de lobo con orejas/colmillos, acero nocturno, capa y luna",
        "pri": ramp(["#111724", "#1D283D", "#2C3C59", "#40567D", "#5772A1", "#7692BF", "#A1B9DB"]),
        "sec": ramp(["#0D101A", "#181E2E", "#262F45", "#37435E", "#4C5A7A", "#667699"]),
        "trim": ramp(["#495261", "#6C778A", "#93A0B5", "#BAC5D6", "#DBE3EE", "#F5F8FC"]),
        "gold": ramp(["#543408", "#8F5D10", "#CC8F1C", "#F2BD38", "#FFE27A", "#FFF8CC"]),
        "glow": ramp(["#6E3F05", "#BF740B", "#F7AE1E", "#FFDF5C", "#FFF9CC"]),
    },
    {
        "id": "brasas", "num": 3, "name": "Set de las Brasas", "origin": "Caza del Nether",
        "motif": "Obsidiana volcanica, cuernos curvos gigantes, hombreras de magma",
        "pri": ramp(["#110B12", "#1F1724", "#2F2436", "#42344A", "#574761", "#705E7A", "#8F7C99"]),
        "sec": ramp(["#1F0D09", "#38160E", "#592211", "#803216", "#A6461B", "#CC6025"]),
        "trim": ramp(["#2E1813", "#4F291E", "#753C2A", "#9E5338", "#C2704B", "#E39468"]),
        "glow": ramp(["#851704", "#D43808", "#FA6E12", "#FFBE29", "#FFF5B8"]),
    },
    {
        "id": "vacio", "num": 4, "name": "Set del Vacio", "origin": "Caza del End",
        "motif": "Obsidiana negra, corona de cristales, placas flotantes y runas",
        "pri": ramp(["#0B0914", "#161226", "#231C3D", "#332859", "#47387A", "#604E9E", "#7E6BC2"]),
        "sec": ramp(["#0E0A1A", "#1A1230", "#291C4A", "#3B2869", "#50378A", "#684CAD"]),
        "trim": ramp(["#3A1263", "#611FA1", "#8B32DB", "#B25AF7", "#D494FF", "#F0D9FF"]),
        "glow": ramp(["#065D75", "#0B9EC2", "#22E4FF", "#94F6FF", "#FFFFFF"]),
    },
    {
        "id": "escarcha", "num": 5, "name": "Escarcha Eterna", "origin": "Cumbre Helada",
        "motif": "Acero glacial, picos de hielo en casco/hombros, pelaje helado",
        "pri": ramp(["#10233D", "#1C3B61", "#2A578A", "#3D7AB5", "#579AD6", "#82C0F0", "#B8E1FC"]),
        "sec": ramp(["#142842", "#204066", "#305B8A", "#4377AB", "#5E97CC", "#84BAE6"]),
        "trim": ramp(["#5E7E9C", "#88ABC7", "#B2D0E6", "#D4EAF9", "#EDF7FF", "#FFFFFF"]),
        "glow": ramp(["#0C75A6", "#14B5EB", "#54EBFF", "#BAFAFF", "#FFFFFF"]),
    },
    {
        "id": "tormenta", "num": 6, "name": "Tormenta", "origin": "Caza de tormenta",
        "motif": "Cobalto y oro bruñido, cresta alada, hombreras con rayos",
        "pri": ramp(["#0E1C40", "#18306B", "#234696", "#3260C4", "#477EE8", "#6C9EF7", "#9EC1FF"]),
        "sec": ramp(["#0D1530", "#17254F", "#243973", "#345099", "#4868BA", "#6384D6"]),
        "trim": ramp(["#4F3007", "#87550E", "#C28217", "#EDB42B", "#FFDC66", "#FFF5BF"]),
        "glow": ramp(["#076EA8", "#10B0F0", "#54EBFF", "#BDFAFF", "#FFFFFF"]),
    },
    {
        "id": "paladin_solar", "num": 7, "name": "Paladin Solar", "origin": "Santuario",
        "motif": "Marfil y oro solar, alas en casco, sol en pecho y tabardo",
        "pri": ramp(["#544B3E", "#7D7261", "#A89D8B", "#CFC6B6", "#E6E0D4", "#F4F0E8", "#FFFFFF"]),
        "sec": ramp(["#302015", "#4D3221", "#6B4730", "#8A5E40", "#A87755", "#C49370"]),
        "trim": ramp(["#543406", "#8F5C0D", "#CC8B19", "#F2B82E", "#FFDF6B", "#FFF6C4"]),
        "glow": ramp(["#944005", "#E07B0C", "#FFB31C", "#FFE670", "#FFFCE3"]),
    },
    {
        "id": "nigromante", "num": 8, "name": "Nigromante", "origin": "Tumba / Minas",
        "motif": "Capucha oscura, hombreras calavera, costillas de hueso, capa rota",
        "pri": ramp(["#0B0D12", "#161A24", "#232A38", "#333D4F", "#465269", "#5D6B85", "#7A89A6"]),
        "sec": ramp(["#0F131C", "#1B2130", "#2A3347", "#3B4761", "#4F5E7D", "#67789C"]),
        "trim": ramp(["#4F483C", "#786F5E", "#A39984", "#CCC2A7", "#E8DFC8", "#FAF5E8"]),
        "glow": ramp(["#054F29", "#0E964D", "#22E37B", "#7AFFB8", "#E3FFEF"]),
    },
    {
        "id": "reliquia_antigua", "num": 9, "name": "Reliquia Antigua", "origin": "Exploracion",
        "motif": "Piedra tallada de templo, musgo colgando, runas doradas",
        "pri": ramp(["#1F2422", "#353C38", "#4D5751", "#68756D", "#84948A", "#A4B3A9", "#C5D1C9"]),
        "sec": ramp(["#181C1B", "#2A302D", "#3D4541", "#525E58", "#6B7871", "#85948B"]),
        "trim": ramp(["#153618", "#245928", "#37853A", "#50B04E", "#7AD470", "#B0F0A3"]),
        "glow": ramp(["#704305", "#C27B0C", "#F7B720", "#FFE369", "#FFF9CC"]),
    },
    {
        "id": "golem_hierro", "num": 10, "name": "Golem de Hierro", "origin": "Coleccion Mineria",
        "motif": "Placas gruesas remachadas, visor de acero, nucleo rojo",
        "pri": ramp(["#1D222B", "#323A47", "#4B5666", "#68768C", "#8A99B0", "#AFBDCE", "#D6E0ED"]),
        "sec": ramp(["#211815", "#382822", "#523B33", "#6E5146", "#8A685B", "#A68274"]),
        "trim": ramp(["#2C3340", "#495366", "#6B7991", "#93A2BA", "#BCC9DB", "#E8EFFA"]),
        "glow": ramp(["#61050E", "#B30E1C", "#F02232", "#FF707A", "#FFDCE0"]),
    },
    {
        "id": "espectro", "num": 11, "name": "Espectro", "origin": "Raro de noche",
        "motif": "Capucha picuda, mascara blanca de porcelana, jirones y humo",
        "pri": ramp(["#090B12", "#141826", "#21273D", "#313A57", "#445075", "#5C6A94", "#7988B5"]),
        "sec": ramp(["#0D101C", "#181E30", "#26304A", "#384569", "#4E5E8A", "#6879AB"]),
        "trim": ramp(["#566478", "#7E90A8", "#A7B8CF", "#CEDAE8", "#EAEFF5", "#FFFFFF"]),
        "glow": ramp(["#768699", "#A6B6C9", "#D4DFEB", "#EFF3F8", "#FFFFFF"]),
    },
    {
        "id": "dragon_estelar", "num": 12, "name": "Dragon Estelar", "origin": "Jefe del End",
        "motif": "Cabeza de dragon con cuernos, escamas estelares, alas chicas",
        "pri": ramp(["#0E0A24", "#1C1545", "#2D236B", "#423496", "#5A4AC2", "#7869E3", "#9E92FA"]),
        "sec": ramp(["#180B2E", "#2C1552", "#45227D", "#6332AB", "#8448D6", "#A76EF2"]),
        "trim": ramp(["#34145E", "#572296", "#7E36CC", "#A657F2", "#CC8CFF", "#EDD1FF"]),
        "glow": ramp(["#087099", "#14B5EB", "#63EDFF", "#C2FAFF", "#FFFFFF"]),
    },
]


# ---------------------------------------------------------------------------
# Pintura pixel-art limpia (sin contornos negros duros en cada caja!)
# ---------------------------------------------------------------------------
def new_tile(w, h, col=(0, 0, 0, 0)):
    return Image.new("RGBA", (w, h), col)


def fill_rect(im, x0, y0, x1, y1, col):
    px = im.load()
    w, h = im.size
    for y in range(max(0, y0), min(h, y1)):
        for x in range(max(0, x0), min(w, x1)):
            px[x, y] = col


def put_px(im, x, y, col):
    w, h = im.size
    if 0 <= x < w and 0 <= y < h:
        im.putpixel((x, y), col)


def draw_line(im, x0, y0, x1, y1, col):
    dx = abs(x1 - x0)
    dy = abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy
    x, y = x0, y0
    while True:
        put_px(im, x, y, col)
        if x == x1 and y == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x += sx
        if e2 < dx:
            err += dx
            y += sy


def paint_beveled_plate(im, r, border=True, sheen=True, trim_r=None, trim_edges=(),
                        rivets=False, inset_panel=False):
    """Placa forjada estilo T10: bordes sombreados armoniosos (r[1]/r[2], no negro puro),
    bisel luminoso superior, brillo diagonal sutil y desgaste limpio."""
    w, h = im.size
    px = im.load()
    n = len(r)
    c_out = r[0]
    c_edge = r[1]  # borde suave armonioso (evita efecto cuadricula negra!)
    c_dk = r[min(2, n - 1)]
    c_base = r[min(3, n - 1)]
    c_mid = r[min(4, n - 1)]
    c_hi = r[min(5, n - 1)]
    c_spec = r[-1]

    for y in range(h):
        fy = y / max(1, h - 1)
        for x in range(w):
            fx = x / max(1, w - 1)
            v = 0.98 - 0.56 * fy - 0.20 * abs(fx - 0.45)
            if sheen and w >= 6 and h >= 6:
                d = abs((x * 0.78 + y * 0.48) - (w * 0.36 + h * 0.22))
                if d < 1.15:
                    v += 0.20
                elif d < 2.1:
                    v += 0.08
            if v > 0.78:
                col = c_hi
            elif v > 0.56:
                col = c_mid
            elif v > 0.36:
                col = c_base
            elif v > 0.20:
                col = c_dk
            else:
                col = c_edge
            px[x, y] = col

    if border and w >= 3 and h >= 3:
        for x in range(w):
            px[x, 0] = c_hi if h <= 4 else c_mid
            px[x, h - 1] = c_edge
        for y in range(h):
            px[0, y] = c_dk
            px[w - 1, y] = c_edge
        if w >= 5 and h >= 5:
            for x in range(1, w - 1):
                px[x, 0] = c_spec if x < w * 0.6 else c_hi
                px[x, h - 1] = c_edge
            for y in range(1, h - 1):
                px[0, y] = c_hi if y < h * 0.45 else c_dk
                px[w - 1, y] = c_edge

    if inset_panel and w >= 8 and h >= 8:
        fill_rect(im, 2, 2, w - 2, 3, c_out)
        fill_rect(im, 2, h - 3, w - 2, h - 2, c_hi)
        fill_rect(im, 2, 2, 3, h - 2, c_edge)
        fill_rect(im, w - 3, 2, w - 2, h - 2, c_mid)

    if trim_r and trim_edges:
        td, tm, th, ts = trim_r[1], trim_r[min(3, len(trim_r) - 1)], trim_r[min(4, len(trim_r) - 1)], trim_r[-1]
        if "top" in trim_edges and h >= 4:
            fill_rect(im, 0, 0, w, 1, ts)
            fill_rect(im, 0, 1, w, 2, tm)
            if h >= 6:
                fill_rect(im, 1, 2, w - 1, 3, td)
        if "bottom" in trim_edges and h >= 4:
            fill_rect(im, 0, h - 2, w, h - 1, th)
            fill_rect(im, 0, h - 1, w, h, td)
            if h >= 6:
                fill_rect(im, 1, h - 3, w - 1, h - 2, c_out)
        if "frame" in trim_edges and w >= 6 and h >= 6:
            fill_rect(im, 0, 0, w, 1, ts)
            fill_rect(im, 0, 1, w, 2, tm)
            fill_rect(im, 0, h - 2, w, h - 1, tm)
            fill_rect(im, 0, h - 1, w, h, td)
            fill_rect(im, 0, 0, 1, h, th)
            fill_rect(im, 1, 1, 2, h - 1, tm)
            fill_rect(im, w - 2, 1, w - 1, h - 1, tm)
            fill_rect(im, w - 1, 0, w, h, td)
            if w >= 8 and h >= 8:
                fill_rect(im, 2, 2, w - 2, 3, c_out)
                fill_rect(im, 2, 2, 3, h - 2, c_edge)

    if rivets and w >= 6 and h >= 6:
        pts = [(2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3)]
        if h >= 14:
            pts += [(2, h // 2), (w - 3, h // 2)]
        for rx, ry in pts:
            put_px(im, rx, ry, c_spec)
            put_px(im, rx, ry + 1 if ry < h - 2 else ry, c_out)


def paint_cloth(im, r, trim_r=None, tattered=False, folds=3, smoke_r=None):
    """Tela/capa/capucha con pliegues verticales profundos y legibles."""
    w, h = im.size
    px = im.load()
    for y in range(h):
        fy = y / max(1, h - 1)
        for x in range(w):
            wave = math.sin((x + 0.5) / max(1, w) * math.pi * folds * 2.0 + 0.35 * fy)
            shade = 0.55 + 0.32 * wave - 0.22 * fy
            idx = max(0, min(len(r) - 1, int(shade * (len(r) - 1))))
            px[x, y] = r[idx]
    if w >= 4 and h >= 4:
        for x in range(w):
            px[x, 0] = r[min(len(r) - 1, 4)]
    if smoke_r and w >= 6 and h >= 8:
        # Neblina espectral sutil y vertical en el borde inferior (sin rayas horizontales tipo tejido)
        for x in range(1, w - 1):
            mist_h = 2 + int(round(1.5 + 1.4 * math.sin(x * 0.85)))
            for k in range(mist_h):
                yy = h - 1 - k
                if 0 <= yy < h:
                    px[x, yy] = smoke_r[2] if k == 0 else smoke_r[1] if k == 1 else r[min(len(r) - 1, 4)]
    if trim_r and not tattered and h >= 5:
        fill_rect(im, 0, h - 3, w, h - 2, trim_r[1])
        fill_rect(im, 0, h - 2, w, h - 1, trim_r[-2])
        fill_rect(im, 0, h - 1, w, h, trim_r[0])
    if tattered and h >= 6:
        for x in range(w):
            cut = int(round(1.6 + 1.5 * math.sin(x * 1.15) + 0.8 * math.cos(x * 2.3)))
            cut = max(0, min(h // 3, cut))
            for y in range(h - cut, h):
                px[x, y] = (0, 0, 0, 0)
            if h - cut - 1 >= 0:
                px[x, h - cut - 1] = r[1]


def paint_fur(im, r):
    """Pelaje suave en mechones verticales organicos (sin efecto ladrillo)."""
    w, h = im.size
    px = im.load()
    for x in range(w):
        # Cada columna tiene su fase y largo de mechon vertical
        phase = (x * 7 + (x // 2) * 3) % 5
        for y in range(h):
            fy = y / max(1, h - 1)
            streak = math.sin(x * 1.45 + y * 0.25) * 0.32 + math.cos(x * 2.7 - phase) * 0.18
            val = 0.72 - 0.34 * fy + streak
            # Puntas suaves de mechones cada ~5px en vertical sin linea recta horizontal
            if (y + phase) % 5 == 4:
                val -= 0.24
            elif (y + phase) % 5 == 0:
                val += 0.18
            idx = max(0, min(len(r) - 1, int(val * (len(r) - 1))))
            px[x, y] = r[idx]
    if h >= 4:
        for x in range(w):
            px[x, 0] = r[-1] if x % 2 == 0 else r[-2]


def paint_scales(im, r, glow_im=None, glow_r=None, stars=False):
    """Escamas de dragon elegantes y limpias; constelaciones selectivas (sin saturar)."""
    w, h = im.size
    px = im.load()
    for y in range(h):
        row = y // 4
        ly = y % 4
        off = (row % 2) * 2
        fy = y / max(1, h - 1)
        for x in range(w):
            lx = (x + off) % 4
            if ly == 3 and lx in (1, 2):
                col = r[0]
            elif ly == 0 and lx in (1, 2):
                col = r[5] if fy < 0.6 else r[4]
            elif ly == 1 and lx == 1:
                col = r[4]
            elif lx == 0:
                col = r[1]
            else:
                col = r[2] if fy > 0.5 else r[3]
            px[x, y] = col
    if stars and glow_im is not None and glow_r is not None and w >= 8 and h >= 8:
        # Constelacion discreta y elegante de 3-4 estrellas conectadas
        pts = [(w // 4, h // 4), (w // 2, h // 3), (3 * w // 4, h // 4), (w // 2, 2 * h // 3)]
        for i in range(len(pts) - 1):
            draw_line(im, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], glow_r[0])
        for sx, sy in pts:
            put_px(im, sx, sy, glow_r[-1])
            put_px(glow_im, sx, sy, glow_r[-1])
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if 1 <= sx + dx < w - 1 and 1 <= sy + dy < h - 1:
                    put_px(im, sx + dx, sy + dy, glow_r[1])
                    put_px(glow_im, sx + dx, sy + dy, glow_r[2])


def paint_magma_cracks(im, glow_im, pri_r, glow_r, branches=True):
    """Obsidiana biselada con venas de magma incandescentes limpias."""
    paint_beveled_plate(im, pri_r, border=True, sheen=False)
    w, h = im.size
    if w < 4 or h < 4:
        return
    cx = w // 2
    pts = [(cx, 1)]
    y = 1
    x = cx
    step = 0
    while y < h - 2:
        y += 2
        x = max(2, min(w - 3, x + (-1 if step % 2 == 0 else 1)))
        pts.append((x, min(h - 2, y)))
        step += 1

    def paint_vein(x0, y0, x1, y1, hot=True):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx - dy
        px_x, px_y = x0, y0
        while True:
            for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if 1 <= px_x + ox < w - 1 and 1 <= px_y + oy < h - 1:
                    put_px(im, px_x + ox, px_y + oy, glow_r[0])
            put_px(im, px_x, px_y, glow_r[3 if hot else 2])
            put_px(glow_im, px_x, px_y, glow_r[4 if hot else 2])
            if px_x == x1 and px_y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                px_x += sx
            if e2 < dx:
                err += dx
                px_y += sy

    for i in range(len(pts) - 1):
        paint_vein(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], hot=True)
    if branches and w >= 8 and h >= 8:
        mid = pts[len(pts) // 2]
        paint_vein(mid[0], mid[1], 2, max(2, mid[1] - 2), hot=False)
        paint_vein(mid[0], mid[1], w - 3, min(h - 3, mid[1] + 2), hot=False)


def paint_ice_crystal(im, glow_im, pri_r, glow_r):
    """Cristal de hielo facetado con aristas blancas y nucleo cian luminoso."""
    w, h = im.size
    px = im.load()
    for y in range(h):
        for x in range(w):
            fx = x / max(1, w - 1)
            fy = y / max(1, h - 1)
            facet = fx - fy * 0.72
            if facet < -0.25:
                col = pri_r[1]
            elif facet < 0.08:
                col = pri_r[3]
            elif facet < 0.36:
                col = glow_r[2]
            else:
                col = glow_r[3]
            px[x, y] = col
    for x in range(w):
        put_px(im, x, 0, glow_r[-1])
        put_px(glow_im, x, 0, glow_r[-1])
        put_px(im, x, h - 1, pri_r[1])
    for y in range(h):
        put_px(im, 0, y, glow_r[3])
        put_px(im, w - 1, y, pri_r[2])
    if w >= 4 and h >= 4:
        draw_line(im, 1, 1, w - 2, h - 2, glow_r[-1])
        draw_line(glow_im, 1, 1, w - 2, h - 2, glow_r[3])


def paint_carved_stone(im, glow_im, stone_r, moss_r, glow_r, rune=False, moss=True):
    """Bloques de piedra tallada con juntas, musgo colgante y runas doradas."""
    paint_beveled_plate(im, stone_r, border=True, sheen=False)
    w, h = im.size
    for y in range(5, h - 2, 5):
        fill_rect(im, 1, y, w - 1, y + 1, stone_r[0])
        fill_rect(im, 1, y + 1, w - 1, y + 2, stone_r[5])
    if moss and w >= 4 and h >= 5:
        for x in range(1, w - 1):
            drop = int(round(2.0 + 1.8 * math.sin(x * 0.9) + 0.9 * math.cos(x * 1.7)))
            drop = max(0, min(h // 2, drop))
            for y in range(0, drop):
                c = moss_r[-2] if y == 0 else moss_r[3] if y < drop - 1 else moss_r[1]
                put_px(im, x, y, c)
    if rune and w >= 6 and h >= 8:
        cx, cy = w // 2, h // 2
        for rx, ry in ((cx - 2, cy - 2), (cx - 1, cy - 2), (cx, cy - 2), (cx + 1, cy - 2),
                       (cx, cy - 1), (cx, cy), (cx, cy + 1), (cx - 1, cy + 2), (cx + 1, cy + 2),
                       (cx - 2, cy), (cx + 2, cy)):
            if 1 <= rx < w - 1 and 1 <= ry < h - 1:
                put_px(im, rx, ry, glow_r[3])
                put_px(glow_im, rx, ry, glow_r[4])


def paint_lightning_plate(im, glow_im, pri_r, gold_r, glow_r):
    """Placa azul cobalto con marco dorado y rayo electrico nitido."""
    paint_beveled_plate(im, pri_r, border=True, sheen=True, trim_r=gold_r, trim_edges=("frame",))
    w, h = im.size
    if w >= 6 and h >= 8:
        cx = w // 2
        bolt = [(cx + 1, 2), (cx - 1, h // 3), (cx + 1, h // 2), (cx - 1, 2 * h // 3), (cx, h - 3)]
        for i in range(len(bolt) - 1):
            x0, y0 = bolt[i]
            x1, y1 = bolt[i + 1]
            draw_line(im, x0 + 1, y0, x1 + 1, y1, glow_r[1])
            draw_line(im, x0, y0, x1, y1, glow_r[3])
            draw_line(glow_im, x0, y0, x1, y1, glow_r[4])


def paint_glow_gem(im, glow_im, cx, cy, rx, ry, glow_r, frame_r=None):
    w, h = im.size
    for y in range(max(0, cy - ry - 1), min(h, cy + ry + 2)):
        for x in range(max(0, cx - rx - 1), min(w, cx + rx + 2)):
            d = ((x - cx) / max(0.5, rx)) ** 2 + ((y - cy) / max(0.5, ry)) ** 2
            if d <= 0.25:
                put_px(im, x, y, glow_r[4])
                put_px(glow_im, x, y, glow_r[4])
            elif d <= 0.65:
                put_px(im, x, y, glow_r[3])
                put_px(glow_im, x, y, glow_r[3])
            elif d <= 1.05:
                put_px(im, x, y, glow_r[2])
                put_px(glow_im, x, y, glow_r[2])
            elif frame_r and d <= 1.65:
                put_px(im, x, y, frame_r[3] if y < cy else frame_r[1])


def paint_fierce_visor(im, gim, pri_r, trim_r, glow_r, brow_h=7, narrow=True):
    """Visera de caballero RPG agresiva (estilo Destructor/Manto Mortal):
    ceja pesada baja, ojos estrechos inclinados, carrilleras blindadas y mentonera."""
    w, h = im.size
    cx = w // 2
    ey = max(brow_h + 1, h // 2)
    # Ceja pesada angular en V
    fill_rect(im, 1, 1, w - 1, brow_h, pri_r[3])
    fill_rect(im, 1, brow_h - 1, w - 1, brow_h + 1, trim_r[4])
    fill_rect(im, cx - 2, brow_h, cx + 2, brow_h + 2, trim_r[3])
    # Abertura de visera estrecha y feroz (no un cuadrado enorme!)
    fill_rect(im, 3, ey, w - 3, ey + 3, (8, 8, 12, 255))
    # Carrilleras diagonales + mentonera blindada abajo
    fill_rect(im, 2, ey + 3, w - 2, h - 1, pri_r[2])
    fill_rect(im, 3, ey + 3, cx - 1, ey + 4, pri_r[4])
    fill_rect(im, cx + 1, ey + 3, w - 3, ey + 4, pri_r[4])
    # Rejilla de respiracion en mentonera
    fill_rect(im, cx - 2, ey + 4, cx + 2, h - 2, pri_r[0])
    fill_rect(im, cx - 1, ey + 3, cx + 1, h - 2, trim_r[4])
    # Puente nasal central
    fill_rect(im, cx - 1, brow_h - 1, cx + 1, ey + 4, trim_r[4])
    fill_rect(im, cx, brow_h, cx + 1, ey + 3, trim_r[5])
    # Ojos feroces inclinados (3x1 + esquina interior brillante)
    for side in (-1, 1):
        ex0 = cx + side * 2 if side > 0 else cx - 5
        fill_rect(im, ex0, ey + 1, ex0 + 3, ey + 2, glow_r[3])
        fill_rect(gim, ex0, ey + 1, ex0 + 3, ey + 2, glow_r[4])
        # Inclinacion agresiva en esquina exterior
        outer_x = ex0 + 2 if side > 0 else ex0
        put_px(im, outer_x, ey, glow_r[2])
        put_px(gim, outer_x, ey, glow_r[3])
        inner_x = ex0 if side > 0 else ex0 + 2
        put_px(im, inner_x, ey + 1, glow_r[4])
        put_px(gim, inner_x, ey + 1, glow_r[4])


def paint_wing_feather(im, main_r, edge_r, glow_r=None):
    """Pluma de ala esculpida con borde frontal brillante y barbas en diagonal."""
    w, h = im.size
    px = im.load()
    for y in range(h):
        fy = y / max(1, h - 1)
        for x in range(w):
            fx = x / max(1, w - 1)
            barb = ((x + y) % 3 == 0)
            v = 0.85 - 0.45 * fy - 0.2 * fx + (0.12 if barb else -0.06)
            idx = max(1, min(len(main_r) - 1, int(v * (len(main_r) - 1))))
            px[x, y] = main_r[idx]
    for y in range(h):
        put_px(im, 0, y, edge_r[-1] if y < h // 2 else edge_r[3])
        put_px(im, w - 1, y, main_r[1])
    for x in range(w):
        put_px(im, x, 0, glow_r[3] if glow_r else edge_r[-1])


# ---------------------------------------------------------------------------
# Constructor GeckoLib (.geo.json) + empacador de atlas 256x256 + glowmask
# ---------------------------------------------------------------------------
class ArmorModelBuilder:
    def __init__(self, set_info):
        self.s = set_info
        self.tex = Image.new("RGBA", (TEX_W, TEX_H), (0, 0, 0, 0))
        self.glow = Image.new("RGBA", (TEX_W, TEX_H), (0, 0, 0, 0))
        self.cx = 1
        self.cy = 1
        self.row_h = 0
        self.bones = {}
        self.bone_order = []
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

    def _alloc(self, w, h):
        w = max(1, min(64, int(w)))
        h = max(1, min(64, int(h)))
        if self.cx + w + 1 > TEX_W:
            self.cx = 1
            self.cy += self.row_h + 1
            self.row_h = 0
        if self.cy + h + 1 > TEX_H:
            raise RuntimeError(f"Atlas 256x256 lleno en {self.s['id']} ({w}x{h} en y={self.cy})")
        u, v = self.cx, self.cy
        self.cx += w + 1
        self.row_h = max(self.row_h, h)
        return u, v

    def _put_face(self, tile, glow_tile=None):
        w, h = tile.size
        u, v = self._alloc(w, h)
        self.tex.paste(tile, (u, v))
        if glow_tile is not None:
            self.glow.paste(glow_tile, (u, v))
        return {"uv": [u, v], "uv_size": [w, h]}

    def add_cube(self, bone, origin, size, painter, rot=None, pivot=None, inflate=0.0,
                 faces=("north", "south", "east", "west", "up", "down"), share_sides=False, ppu=PPU):
        sx, sy, sz = size
        dims = {
            "north": (max(2, int(round(sx * ppu))), max(2, int(round(sy * ppu)))),
            "south": (max(2, int(round(sx * ppu))), max(2, int(round(sy * ppu)))),
            "east":  (max(2, int(round(sz * ppu))), max(2, int(round(sy * ppu)))),
            "west":  (max(2, int(round(sz * ppu))), max(2, int(round(sy * ppu)))),
            "up":    (max(2, int(round(sx * ppu))), max(2, int(round(sz * ppu)))),
            "down":  (max(2, int(round(sx * ppu))), max(2, int(round(sz * ppu)))),
        }
        uv = {}
        cached = {}
        for f in faces:
            fw, fh = dims[f]
            if share_sides and f in ("west", "south") and "north" in cached and dims["north"] == (fw, fh):
                uv[f] = cached["north"]
                continue
            if share_sides and f == "west" and "east" in cached and dims["east"] == (fw, fh):
                uv[f] = cached["east"]
                continue
            if share_sides and f == "down" and "up" in cached and dims["up"] == (fw, fh):
                uv[f] = cached["up"]
                continue
            tile = new_tile(fw, fh)
            gtile = new_tile(fw, fh)
            painter(f, tile, gtile)
            uv[f] = self._put_face(tile, gtile)
            cached[f] = uv[f]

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
                     share_sides=False, ppu=PPU):
        cr = self.add_cube(bone_r, origin_r, size, painter, rot=rot, pivot=pivot,
                           inflate=inflate, faces=faces, share_sides=share_sides, ppu=ppu)
        ox, oy, oz = origin_r
        sx, sy, sz = size
        origin_l = [-(ox + sx), oy, oz]
        uv_l = {}
        for f, fd in cr["uv"].items():
            u, v = fd["uv"]
            uw, uh = fd["uv_size"]
            if f == "east":
                uv_l["west"] = {"uv": [u + uw, v], "uv_size": [-uw, uh]}
            elif f == "west":
                uv_l["east"] = {"uv": [u + uw, v], "uv_size": [-uw, uh]}
            elif f in ("north", "south", "up", "down"):
                uv_l[f] = {"uv": [u + uw, v], "uv_size": [-uw, uh]}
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

    def add_sym_limb(self, bone_r, bone_l, p0, p1, thickness, painter):
        """Conecta dos puntos 3D exactos p0 -> p1 en espacio geo sin separaciones ni huecos."""
        v = np.array(p1, float) - np.array(p0, float)
        L = float(np.linalg.norm(v))
        if L < 1e-4:
            return
        # Construir cubo alineado con +Y desde p0 hacia p1 y rotar exactamente
        # Direccion en espacio bb (donde _to_bb niega X):
        vb = np.array([-v[0], v[1], v[2]], float) / L
        # Queremos R @ [0,1,0] = vb. En armaduras_geo: _rot_of([rx,ry,rz]) = rot_matrix(-rx,-ry,rz) = Rz(rz) Ry(-ry) Rx(-rx)
        # Si ry=0: Rz(rz) Rx(-rx) [0,1,0] = [-sin(rz)*cos(-rx), cos(rz)*cos(-rx), sin(-rx)]
        # => -rx = asin(vb[2]) => rx = -deg(asin(vb[2]))
        # => rz = atan2(-vb[0], vb[1])
        rx = -math.degrees(math.asin(max(-1.0, min(1.0, float(vb[2])))))
        rz = math.degrees(math.atan2(float(-vb[0]), float(vb[1])))
        t = thickness
        origin = [p0[0] - t / 2, p0[1], p0[2] - t / 2]
        self.add_sym_cube(bone_r, bone_l, origin, [t, L + t * 0.25, t], painter,
                          rot=[rx, 0.0, rz], pivot=list(p0), share_sides=True)

    def to_geo(self):
        return {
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


# ---------------------------------------------------------------------------
# Pintores especializados por parte (torso, casco, hombreras, piernas, botas)
# ---------------------------------------------------------------------------
def _visor_painter(s):
    sid = s["id"]
    pri, sec, trm, glw = s["pri"], s["sec"], s["trim"], s["glow"]
    gld = s.get("gold", trm)

    def paint(face, im, gim):
        w, h = im.size
        if sid in ("nigromante", "espectro"):
            paint_cloth(im, pri, folds=3, smoke_r=(trm if sid == "espectro" else None))
        elif sid == "reliquia_antigua":
            paint_carved_stone(im, gim, pri, trm, glw, rune=(face != "north"), moss=True)
        elif sid == "brasas":
            paint_magma_cracks(im, gim, pri, glw, branches=(face != "north"))
        elif sid == "dragon_estelar":
            paint_scales(im, pri, gim, glw, stars=False)
        elif sid == "eclipse":
            paint_fur(im, trm)
        elif sid == "golem_hierro":
            paint_beveled_plate(im, pri, rivets=True, sheen=True)
        elif sid in ("tormenta", "paladin_solar"):
            paint_beveled_plate(im, pri, sheen=True, trim_r=trm, trim_edges=("top", "bottom"))
        elif sid == "escarcha":
            paint_beveled_plate(im, pri, sheen=True, trim_r=trm, trim_edges=("top",))
        else:
            paint_beveled_plate(im, pri, sheen=True, trim_r=trm, trim_edges=("bottom",))

        if face != "north":
            return

        cx, cy = w // 2, h // 2
        if sid == "colmena":
            paint_beveled_plate(im, pri, border=True, sheen=True)
            fill_rect(im, 2, cy - 3, w - 2, h - 3, sec[0])
            # 6 ojos rubi facetados brillantes
            eyes = [(cx - 4, cy, 3, 2), (cx + 1, cy, 3, 2),
                    (cx - 7, cy - 2, 2, 2), (cx + 5, cy - 2, 2, 2),
                    (cx - 3, cy - 4, 2, 1), (cx + 1, cy - 4, 2, 1)]
            for ex, ey, ew, eh in eyes:
                fill_rect(im, ex, ey, ex + ew, ey + eh, glw[2])
                fill_rect(gim, ex, ey, ex + ew, ey + eh, glw[3])
                put_px(im, ex, ey, glw[4])
                put_px(gim, ex, ey, glw[4])
            fill_rect(im, 2, 2, w - 2, 4, trm[3])
            fill_rect(im, 2, 4, w - 2, 5, pri[0])
        elif sid == "eclipse":
            # Abertura profunda de capucha de lobo + ojos ambar feroces rasgados
            fill_rect(im, 3, 5, w - 3, h - 2, (7, 8, 13, 255))
            # Colmillos blancos en borde superior
            for fx in (4, w - 6):
                fill_rect(im, fx, 5, fx + 2, 8, trm[-1])
                put_px(im, fx, 8, trm[-2])
            # Ojos ambar rasgados (agresivos, estrechos!)
            for side in (-1, 1):
                ex = cx + 2 if side > 0 else cx - 5
                fill_rect(im, ex, cy + 1, ex + 3, cy + 2, glw[3])
                fill_rect(gim, ex, cy + 1, ex + 3, cy + 2, glw[4])
                put_px(im, ex + (2 if side > 0 else 0), cy, glw[2])
                put_px(gim, ex + (2 if side > 0 else 0), cy, glw[3])
            fill_rect(im, 2, 3, w - 2, 5, trm[-1])
        elif sid == "brasas":
            paint_fierce_visor(im, gim, pri, sec, glw, brow_h=7)
            # Grieta volcanica en puente nasal y frente
            fill_rect(im, cx - 1, 2, cx + 1, 7, glw[2])
            fill_rect(gim, cx - 1, 2, cx + 1, 7, glw[3])
            fill_rect(im, cx - 1, cy + 4, cx + 1, h - 2, glw[2])
            fill_rect(gim, cx - 1, cy + 4, cx + 1, h - 2, glw[3])
        elif sid == "vacio":
            paint_beveled_plate(im, pri, trim_r=trm, trim_edges=("frame",))
            paint_fierce_visor(im, gim, pri, trm, glw, brow_h=7)
            paint_glow_gem(im, gim, cx, 4, 2, 2, glw, trm)
        elif sid == "escarcha":
            paint_beveled_plate(im, pri, trim_r=trm, trim_edges=("frame",))
            paint_fierce_visor(im, gim, pri, trm, glw, brow_h=7)
            paint_glow_gem(im, gim, cx, 4, 2, 2, glw, trm)
        elif sid == "tormenta":
            paint_beveled_plate(im, pri, trim_r=trm, trim_edges=("frame",))
            paint_fierce_visor(im, gim, pri, trm, glw, brow_h=7)
            paint_glow_gem(im, gim, cx, 4, 2, 2, glw, trm)
        elif sid == "paladin_solar":
            paint_beveled_plate(im, pri, trim_r=trm, trim_edges=("frame",))
            paint_fierce_visor(im, gim, pri, trm, glw, brow_h=7)
            # Cruz templaria dorada sobre frente y nariz
            fill_rect(im, cx - 1, 2, cx + 1, h - 2, trm[4])
            fill_rect(im, cx - 1, 2, cx, h - 2, trm[5])
        elif sid == "nigromante":
            # Abertura ojival de capucha negra (no un cuadrado!) + ojos esmeralda feroces
            for y in range(4, h - 1):
                inset = max(2, 6 - (y - 4) // 2) if y < 10 else 3
                fill_rect(im, inset, y, w - inset, y + 1, (5, 7, 10, 255))
                put_px(im, inset - 1, y, pri[4])
                put_px(im, w - inset, y, pri[3])
            for side in (-1, 1):
                ex = cx + 2 if side > 0 else cx - 5
                fill_rect(im, ex - 1, cy - 1, ex + 4, cy + 3, glw[0])
                fill_rect(im, ex, cy, ex + 3, cy + 2, glw[3])
                fill_rect(gim, ex, cy, ex + 3, cy + 2, glw[4])
                put_px(im, ex + (0 if side > 0 else 2), cy, glw[4])
        elif sid == "reliquia_antigua":
            paint_fierce_visor(im, gim, pri, pri, glw, brow_h=7)
            # Runa dorada en la frente + musgo cayendo sobre la visera
            fill_rect(im, cx - 1, 2, cx + 1, 6, glw[3])
            fill_rect(gim, cx - 1, 2, cx + 1, 6, glw[4])
            fill_rect(im, 2, 1, 5, 7, trm[3])
            fill_rect(im, 3, 2, 5, 9, trm[4])
        elif sid == "golem_hierro":
            fill_rect(im, 2, cy - 2, w - 2, cy + 2, (16, 10, 12, 255))
            fill_rect(im, 3, cy - 1, w - 3, cy + 1, glw[3])
            fill_rect(gim, 3, cy - 1, w - 3, cy + 1, glw[4])
            fill_rect(im, cx - 1, cy + 1, cx + 1, h - 1, pri[5])
            fill_rect(im, cx - 2, cy + 1, cx - 1, h - 1, pri[1])
            fill_rect(im, cx + 1, cy + 1, cx + 2, h - 1, pri[1])
        elif sid == "espectro":
            fill_rect(im, 2, 3, w - 2, h - 1, (5, 5, 9, 255))
        elif sid == "dragon_estelar":
            fill_rect(im, 2, cy - 2, w - 2, cy + 2, pri[0])
            for side in (-1, 1):
                ex = cx + 2 if side > 0 else cx - 5
                fill_rect(im, ex, cy - 1, ex + 3, cy + 1, glw[3])
                fill_rect(gim, ex, cy - 1, ex + 3, cy + 1, glw[4])
                put_px(im, ex + (2 if side > 0 else 0), cy - 2, glw[2])
                put_px(gim, ex + (2 if side > 0 else 0), cy - 2, glw[3])
    return paint


def _body_painter(s):
    sid = s["id"]
    pri, sec, trm, glw = s["pri"], s["sec"], s["trim"], s["glow"]
    gld = s.get("gold", trm)

    def paint(face, im, gim):
        w, h = im.size
        cx = w // 2
        if sid == "colmena":
            paint_beveled_plate(im, pri, sheen=True, trim_r=trm, trim_edges=("top", "bottom"))
            if face == "north":
                fill_rect(im, 1, 2, w - 1, 4, trm[3])
                draw_line(im, 2, 4, cx, 10, pri[0])
                draw_line(im, w - 3, 4, cx, 10, pri[0])
                draw_line(im, 2, 3, cx, 9, trm[4])
                draw_line(im, w - 3, 3, cx, 9, trm[4])
                paint_glow_gem(im, gim, cx, 9, 2, 2, glw, trm)
                for ay in (14, 17):
                    fill_rect(im, 3, ay, w - 3, ay + 1, pri[0])
                    fill_rect(im, 4, ay + 1, w - 4, ay + 2, pri[5])
            elif face == "south":
                fill_rect(im, cx - 2, 3, cx + 2, h - 5, pri[4])
                fill_rect(im, cx - 1, 4, cx + 1, h - 6, trm[3])
                for sy in (6, 11, 16):
                    paint_glow_gem(im, gim, cx - 4, sy, 1, 1, glw, trm)
                    paint_glow_gem(im, gim, cx + 4, sy, 1, 1, glw, trm)
        elif sid == "eclipse":
            paint_beveled_plate(im, pri, sheen=True, trim_r=trm, trim_edges=("bottom",))
            if face == "north":
                fur = new_tile(w, 6)
                paint_fur(fur, trm)
                im.paste(fur, (0, 0))
                fill_rect(im, 0, 6, w, 7, pri[0])
                fill_rect(im, cx - 1, 7, cx + 1, 18, pri[0])
                for y in range(8, 16):
                    for x in range(cx - 4, cx + 4):
                        d1 = (x - cx) ** 2 + (y - 12) ** 2
                        d2 = (x - (cx + 1.8)) ** 2 + (y - 12) ** 2
                        if d1 <= 10.5 and d2 >= 6.5:
                            put_px(im, x, y, gld[4])
                            put_px(gim, x, y, glw[3])
                        elif d1 <= 12.5:
                            put_px(im, x, y, pri[0])
            elif face == "south":
                paint_cloth(im, sec, trim_r=trm, folds=4)
                fur = new_tile(w, 5)
                paint_fur(fur, trm)
                im.paste(fur, (0, 0))
        elif sid == "brasas":
            paint_magma_cracks(im, gim, pri, glw, branches=True)
            if face == "north":
                paint_glow_gem(im, gim, cx, 9, 3, 3, glw, pri)
                for ay in (14, 17):
                    fill_rect(im, 2, ay, w - 2, ay + 1, glw[2])
                    fill_rect(gim, 2, ay, w - 2, ay + 1, glw[3])
        elif sid == "vacio":
            paint_beveled_plate(im, pri, sheen=True, trim_r=trm, trim_edges=("frame",))
            if face in ("north", "south"):
                draw_line(im, 2, 2, w - 3, 16, trm[4])
                draw_line(im, w - 3, 2, 2, 16, trm[4])
                draw_line(im, 2, 3, w - 3, 17, trm[1])
                draw_line(im, w - 3, 3, 2, 17, trm[1])
                paint_glow_gem(im, gim, cx, 9, 2, 3, glw, trm)
                for rx in (4, w - 5):
                    fill_rect(im, rx, 7, rx + 1, 12, glw[3])
                    fill_rect(gim, rx, 7, rx + 1, 12, glw[4])
                    put_px(im, rx + (1 if rx < cx else -1), 9, glw[3])
                    put_px(gim, rx + (1 if rx < cx else -1), 9, glw[4])
        elif sid == "escarcha":
            paint_beveled_plate(im, pri, sheen=True, trim_r=trm, trim_edges=("frame",))
            if face == "north":
                fur = new_tile(w, 5)
                paint_fur(fur, trm)
                im.paste(fur, (0, 0))
                paint_glow_gem(im, gim, cx, 10, 3, 3, glw, trm)
                fill_rect(im, 2, 15, w - 2, 16, trm[4])
            elif face == "south":
                fur = new_tile(w, 5)
                paint_fur(fur, trm)
                im.paste(fur, (0, 0))
                paint_glow_gem(im, gim, cx, 11, 2, 4, glw, trm)
        elif sid == "tormenta":
            paint_lightning_plate(im, gim, pri, trm, glw)
            if face == "north":
                draw_line(im, 2, 3, cx, 11, trm[4])
                draw_line(im, w - 3, 3, cx, 11, trm[4])
                draw_line(im, 2, 4, cx, 12, trm[1])
                draw_line(im, w - 3, 4, cx, 12, trm[1])
                paint_glow_gem(im, gim, cx, 8, 2, 2, glw, trm)
        elif sid == "paladin_solar":
            paint_beveled_plate(im, pri, sheen=True, trim_r=trm, trim_edges=("frame",))
            if face == "north":
                paint_glow_gem(im, gim, cx, 10, 3, 3, glw, trm)
                for dx, dy in ((0, -5), (0, 5), (-5, 0), (5, 0), (-4, -4), (4, -4), (-4, 4), (4, 4)):
                    draw_line(im, cx + dx // 2, 10 + dy // 2, cx + dx, 10 + dy, trm[4])
                    put_px(gim, cx + dx, 10 + dy, glw[3])
            elif face == "south":
                fill_rect(im, cx - 1, 4, cx + 1, 18, trm[4])
                fill_rect(im, 4, 8, w - 4, 10, trm[4])
                paint_glow_gem(im, gim, cx, 9, 2, 2, glw, trm)
        elif sid == "nigromante":
            paint_cloth(im, pri, folds=3)
            if face == "north":
                fill_rect(im, cx - 1, 3, cx + 1, 19, trm[4])
                fill_rect(im, cx, 3, cx + 1, 19, trm[2])
                for ry in (5, 8, 11, 14):
                    rw = 7 if ry < 14 else 5
                    fill_rect(im, cx - rw, ry, cx - 1, ry + 2, trm[4])
                    fill_rect(im, cx + 1, ry, cx + rw, ry + 2, trm[4])
                    fill_rect(im, cx - rw, ry + 1, cx - 1, ry + 2, trm[2])
                    fill_rect(im, cx + 1, ry + 1, cx + rw, ry + 2, trm[2])
                    put_px(im, cx - rw, ry, trm[5])
                    put_px(im, cx + rw - 1, ry, trm[5])
                paint_glow_gem(im, gim, cx, 10, 2, 2, glw, None)
            elif face == "south":
                for vy in range(4, 19, 3):
                    fill_rect(im, cx - 2, vy, cx + 2, vy + 2, trm[4])
                    fill_rect(im, cx - 1, vy + 1, cx + 1, vy + 2, trm[1])
                paint_glow_gem(im, gim, cx, 10, 1, 2, glw, None)
        elif sid == "reliquia_antigua":
            paint_carved_stone(im, gim, pri, trm, glw, rune=False, moss=True)
            if face in ("north", "south"):
                fill_rect(im, 2, 6, w - 2, 13, pri[1])
                fill_rect(im, 3, 7, w - 3, 12, pri[2])
                for gx in (5, cx - 2, cx + 1, w - 6):
                    fill_rect(im, gx, 8, gx + 1, 11, glw[3])
                    fill_rect(gim, gx, 8, gx + 1, 11, glw[4])
                    put_px(im, gx + 1, 8, glw[2])
                    put_px(gim, gx + 1, 8, glw[3])
        elif sid == "golem_hierro":
            paint_beveled_plate(im, pri, rivets=True, sheen=True, inset_panel=True)
            if face == "north":
                paint_glow_gem(im, gim, cx, 10, 3, 3, glw, trm)
                for rx, ry in ((cx - 4, 6), (cx + 4, 6), (cx - 4, 14), (cx + 4, 14)):
                    put_px(im, rx, ry, trm[-1])
                    put_px(im, rx, ry + 1, pri[0])
            elif face == "south":
                for vy in (6, 10, 14):
                    fill_rect(im, 4, vy, w - 4, vy + 2, pri[0])
                    fill_rect(im, 5, vy, w - 5, vy + 1, glw[2])
                    fill_rect(gim, 5, vy, w - 5, vy + 1, glw[3])
        elif sid == "espectro":
            paint_cloth(im, pri, folds=4, smoke_r=trm)
            if face in ("north", "south"):
                # Bandas cruzadas de sudario gris-azulado + brillo espectral tenue
                draw_line(im, 2, 2, w - 3, 15, sec[5])
                draw_line(im, w - 3, 2, 2, 15, sec[5])
                draw_line(im, 2, 3, w - 3, 16, pri[0])
                draw_line(im, w - 3, 3, 2, 16, pri[0])
        elif sid == "dragon_estelar":
            paint_scales(im, pri, gim, glw, stars=(face in ("north", "south")))
            if face == "north":
                draw_line(im, 2, 3, cx, 11, trm[4])
                draw_line(im, w - 3, 3, cx, 11, trm[4])
                paint_glow_gem(im, gim, cx, 9, 2, 3, glw, trm)

        # Cinturon continuo en la base del torso
        if face in ("north", "south", "east", "west") and h >= 20:
            by = h - 5
            belt_r = sec if sid == "paladin_solar" else pri
            fill_rect(im, 0, by, w, by + 4, belt_r[1])
            fill_rect(im, 0, by, w, by + 1, pri[0])
            fill_rect(im, 0, by + 1, w, by + 2, gld[3] if sid in ("tormenta", "paladin_solar", "vacio") else trm[2])
            fill_rect(im, 0, by + 3, w, by + 4, pri[0])
            if face == "north":
                fill_rect(im, cx - 3, by - 1, cx + 3, by + 4, gld[1])
                fill_rect(im, cx - 2, by, cx + 2, by + 3, gld[4])
                put_px(im, cx - 1, by + 1, glw[3])
                put_px(gim, cx - 1, by + 1, glw[4])
                put_px(im, cx, by + 1, glw[4])
                put_px(gim, cx, by + 1, glw[4])
    return paint


def _arm_painter(s):
    sid = s["id"]
    pri, sec, trm, glw = s["pri"], s["sec"], s["trim"], s["glow"]
    gld = s.get("gold", trm)

    def paint(face, im, gim):
        w, h = im.size
        if sid == "brasas":
            paint_magma_cracks(im, gim, pri, glw, branches=False)
        elif sid == "reliquia_antigua":
            paint_carved_stone(im, gim, pri, trm, glw, rune=(h >= 12), moss=True)
        elif sid == "dragon_estelar":
            paint_scales(im, pri, gim, glw, stars=False)
        elif sid == "tormenta":
            paint_lightning_plate(im, gim, pri, trm, glw)
        elif sid == "golem_hierro":
            paint_beveled_plate(im, pri, rivets=True, sheen=True)
        elif sid in ("nigromante", "espectro"):
            paint_cloth(im, pri, folds=2, smoke_r=(trm if sid == "espectro" else None))
        else:
            paint_beveled_plate(im, pri, sheen=True, trim_r=trm, trim_edges=("top", "bottom"))

        if face in ("north", "south", "east", "west") and h >= 18:
            elbow = h // 2
            fill_rect(im, 0, elbow - 1, w, elbow + 1, pri[0])
            fill_rect(im, 1, elbow + 1, w - 1, elbow + 3, trm[3])
            gy = h - 7
            fill_rect(im, 0, gy, w, gy + 1, pri[0])
            fill_rect(im, 1, gy + 1, w - 1, gy + 2, gld[4] if sid in ("tormenta", "paladin_solar") else trm[4])
            fill_rect(im, 1, gy + 2, w - 1, h - 1, sec[3] if sid == "paladin_solar" else pri[2])
            fill_rect(im, 0, h - 1, w, h, pri[1])
            if sid == "escarcha":
                fur = new_tile(w, 3)
                paint_fur(fur, trm)
                im.paste(fur, (0, gy - 1))
            elif sid == "nigromante":
                fill_rect(im, w // 2 - 1, elbow + 2, w // 2 + 1, h - 2, trm[4])
            elif sid == "vacio":
                fill_rect(im, w // 2, elbow + 2, w // 2 + 1, h - 3, glw[3])
                fill_rect(gim, w // 2, elbow + 2, w // 2 + 1, h - 3, glw[4])
            elif sid == "dragon_estelar":
                put_px(im, w // 2, gy + 3, glw[3])
                put_px(gim, w // 2, gy + 3, glw[4])
    return paint


def _pauldron_painter(s):
    sid = s["id"]
    pri, sec, trm, glw = s["pri"], s["sec"], s["trim"], s["glow"]

    def paint(face, im, gim):
        w, h = im.size
        if sid == "brasas":
            paint_magma_cracks(im, gim, pri, glw, branches=True)
        elif sid == "reliquia_antigua":
            paint_carved_stone(im, gim, pri, trm, glw, rune=True, moss=True)
        elif sid == "tormenta":
            paint_lightning_plate(im, gim, pri, trm, glw)
        elif sid == "dragon_estelar":
            paint_scales(im, pri, gim, glw, stars=(face in ("north", "east", "west")))
        elif sid == "golem_hierro":
            paint_beveled_plate(im, pri, rivets=True, sheen=True, inset_panel=True)
        elif sid == "nigromante":
            paint_beveled_plate(im, trm, sheen=True)
            if face in ("east", "west", "north") and w >= 6 and h >= 6:
                cx, cy = w // 2, h // 2
                fill_rect(im, cx - 2, cy - 1, cx, cy + 1, pri[0])
                fill_rect(im, cx + 1, cy - 1, cx + 3, cy + 1, pri[0])
                put_px(im, cx - 1, cy, glw[3])
                put_px(gim, cx - 1, cy, glw[4])
                put_px(im, cx + 1, cy, glw[3])
                put_px(gim, cx + 1, cy, glw[4])
                fill_rect(im, cx - 1, cy + 2, cx + 2, h - 1, trm[1])
        elif sid == "espectro":
            paint_cloth(im, pri, tattered=True, folds=3, smoke_r=trm)
        elif sid == "eclipse":
            paint_beveled_plate(im, pri, sheen=True, trim_r=trm, trim_edges=("top", "bottom"))
            if face in ("north", "east", "west") and h >= 6:
                fur = new_tile(w, 3)
                paint_fur(fur, trm)
                im.paste(fur, (0, 0))
        elif sid == "escarcha":
            paint_beveled_plate(im, pri, sheen=True, trim_r=trm, trim_edges=("frame",))
            if w >= 6 and h >= 6:
                paint_glow_gem(im, gim, w // 2, h // 2, 1, 2, glw, trm)
        else:
            paint_beveled_plate(im, pri, sheen=True, trim_r=trm, trim_edges=("frame",))
            if sid == "vacio" and w >= 6 and h >= 6:
                paint_glow_gem(im, gim, w // 2, h // 2, 1, 1, glw, trm)
    return paint


def _leg_painter(s):
    sid = s["id"]
    pri, sec, trm, glw = s["pri"], s["sec"], s["trim"], s["glow"]
    gld = s.get("gold", trm)

    def paint(face, im, gim):
        w, h = im.size
        if sid == "brasas":
            paint_magma_cracks(im, gim, pri, glw, branches=False)
        elif sid == "reliquia_antigua":
            paint_carved_stone(im, gim, pri, trm, glw, rune=(face == "north"), moss=True)
        elif sid == "dragon_estelar":
            paint_scales(im, pri, gim, glw, stars=False)
        elif sid == "golem_hierro":
            paint_beveled_plate(im, pri, rivets=True, sheen=True)
        elif sid in ("nigromante", "espectro"):
            paint_cloth(im, pri, tattered=(sid == "espectro" and h >= 18), folds=2,
                        smoke_r=(trm if sid == "espectro" else None))
        else:
            paint_beveled_plate(im, pri, sheen=True, trim_r=trm, trim_edges=("top", "bottom"))

        if face in ("north", "south", "east", "west") and h >= 16:
            ky = h // 2 - 2
            fill_rect(im, 1, ky, w - 1, ky + 4, pri[4] if sid != "nigromante" else trm[4])
            fill_rect(im, 1, ky, w - 1, ky + 1, gld[4] if sid in ("tormenta", "paladin_solar") else trm[4])
            fill_rect(im, 0, ky + 4, w, ky + 5, pri[0])
            if face == "north":
                if sid in ("vacio", "escarcha", "tormenta", "brasas", "colmena", "dragon_estelar"):
                    paint_glow_gem(im, gim, w // 2, ky + 2, 1, 1, glw, trm)
                elif sid == "nigromante":
                    put_px(im, w // 2 - 1, ky + 2, pri[0])
                    put_px(im, w // 2 + 1, ky + 2, pri[0])
                elif sid == "paladin_solar":
                    fill_rect(im, w // 2 - 1, ky + 1, w // 2 + 1, ky + 3, trm[4])
    return paint


def _boot_painter(s):
    sid = s["id"]
    pri, sec, trm, glw = s["pri"], s["sec"], s["trim"], s["glow"]
    gld = s.get("gold", trm)

    def paint(face, im, gim):
        w, h = im.size
        if sid == "brasas":
            paint_magma_cracks(im, gim, pri, glw, branches=False)
        elif sid == "reliquia_antigua":
            paint_carved_stone(im, gim, pri, trm, glw, rune=False, moss=False)
        elif sid == "dragon_estelar":
            paint_scales(im, pri, gim, glw, stars=False)
        elif sid == "golem_hierro":
            paint_beveled_plate(im, pri, rivets=True, sheen=True)
        else:
            paint_beveled_plate(im, pri, sheen=True, trim_r=trm, trim_edges=("top",))
        if face in ("north", "south", "east", "west") and h >= 6:
            if sid == "escarcha":
                fur = new_tile(w, 3)
                paint_fur(fur, trm)
                im.paste(fur, (0, 0))
            else:
                fill_rect(im, 0, 0, w, 2, gld[4] if sid in ("tormenta", "paladin_solar") else trm[3])
            fill_rect(im, 0, h - 2, w, h, pri[0])
            if face == "north" and sid in ("brasas", "vacio", "escarcha", "tormenta", "golem_hierro", "colmena"):
                fill_rect(im, w // 2 - 1, h // 2, w // 2 + 1, h // 2 + 2, glw[3])
                fill_rect(gim, w // 2 - 1, h // 2, w // 2 + 1, h // 2 + 2, glw[4])
    return paint


def _solid_painter(ramp_col, border=True, glow_ramp=None, glow_tip=False):
    def paint(face, im, gim):
        paint_beveled_plate(im, ramp_col, border=border, sheen=True)
        w, h = im.size
        if glow_ramp is not None:
            if glow_tip:
                fill_rect(im, 0, 0, w, max(1, h // 3), glow_ramp[3])
                fill_rect(gim, 0, 0, w, max(1, h // 3), glow_ramp[4])
            else:
                fill_rect(im, 1, 1, max(2, w - 1), max(2, h - 1), glow_ramp[3])
                fill_rect(gim, 1, 1, max(2, w - 1), max(2, h - 1), glow_ramp[4])
    return paint


def _mask_painter(s):
    trm, pri = s["trim"], s["pri"]

    def paint(face, im, gim):
        w, h = im.size
        if face != "north":
            paint_beveled_plate(im, trm, border=True, sheen=False)
            return
        px = im.load()
        cx = w // 2
        for y in range(h):
            for x in range(w):
                dx = (x - cx + 0.5) / max(1, w * 0.48)
                dy = (y - h * 0.44) / max(1, h * 0.52)
                # Forma ovalada mas afilada hacia el menton (mascara de porcelana dramatica)
                taper = 1.0 + max(0.0, dy) * 0.35
                d = (dx * taper) ** 2 + dy * dy
                if d > 1.02:
                    px[x, y] = (0, 0, 0, 0)
                elif d > 0.84:
                    px[x, y] = trm[1]
                elif y > h * 0.66 or abs(dx) > 0.62:
                    px[x, y] = trm[3]
                elif abs(dx) < 0.22 and y < h * 0.55:
                    px[x, y] = trm[5]
                else:
                    px[x, y] = trm[4]
        # Ojos almendrados huecos + sombra nasal + boca fina solemne
        ey = int(h * 0.36)
        for side in (-1, 1):
            ex = cx + 2 if side > 0 else cx - 5
            fill_rect(im, ex, ey, ex + 3, ey + 2, pri[0])
            put_px(im, ex + (1 if side > 0 else 1), ey + 2, pri[0])
            put_px(im, ex + (2 if side > 0 else 0), ey - 1, trm[1])
        fill_rect(im, cx - 1, ey + 2, cx + 1, ey + 5, trm[2])
        fill_rect(im, cx - 2, int(h * 0.72), cx + 2, int(h * 0.72) + 1, pri[1])
    return paint


# ---------------------------------------------------------------------------
# Construccion 3D completa de cada uno de los 12 sets (.geo.json + 256x256)
# ---------------------------------------------------------------------------
def build_armor_3d(s):
    m = ArmorModelBuilder(s)
    sid = s["id"]
    pri, sec, trm, glw = s["pri"], s["sec"], s["trim"], s["glow"]
    gld = s.get("gold", trm)

    # ===== 1. BASE ANATOMICA BLINDADA (0% piel visible en munecas, torso, piernas ni pies) =====
    m.add_cube("armorHead", [-4.8, 23.4, -4.8], [9.6, 9.6, 9.6], _visor_painter(s))
    m.add_cube("armorBody", [-4.8, 11.4, -2.7], [9.6, 13.0, 5.4], _body_painter(s))
    m.add_cube("armorBody", [-4.5, 16.0, -3.55], [9.0, 7.6, 1.4], _body_painter(s),
               rot=[10, 0, 0], pivot=[0, 20.0, -2.7], share_sides=True)
    m.add_cube("armorBody", [-5.0, 11.5, -3.15], [10.0, 2.4, 6.3],
               _solid_painter(gld if sid in ("tormenta", "paladin_solar", "vacio") else pri),
               share_sides=True)
    m.add_cube("armorBody", [-1.6, 11.2, -3.6], [3.2, 2.9, 1.0],
               _solid_painter(gld, glow_ramp=glw if sid in ("brasas", "vacio", "golem_hierro", "escarcha", "eclipse") else None, glow_tip=False),
               share_sides=True)

    m.add_sym_cube("armorRightArm", "armorLeftArm", [-8.65, 11.1, -2.65], [5.2, 13.5, 5.3], _arm_painter(s))
    m.add_sym_cube("armorRightArm", "armorLeftArm", [-8.95, 11.15, -2.95], [5.6, 4.4, 5.9],
                   _solid_painter(pri, border=True), share_sides=True)

    m.add_sym_cube("armorRightLeg", "armorLeftLeg", [-4.45, 0.0, -2.5], [4.9, 12.2, 5.0], _leg_painter(s))
    m.add_sym_cube("armorRightLeg", "armorLeftLeg", [-3.9, 5.1, -3.1], [3.4, 3.0, 1.0],
                   _solid_painter(gld if sid in ("tormenta", "paladin_solar") else trm if sid == "nigromante" else pri),
                   rot=[8, 0, 0], share_sides=True)

    m.add_sym_cube("armorRightBoot", "armorLeftBoot", [-4.75, -0.5, -2.75], [5.5, 5.8, 5.5], _boot_painter(s))
    m.add_sym_cube("armorRightBoot", "armorLeftBoot", [-4.65, -0.5, -3.75], [5.3, 2.2, 1.4],
                   _solid_painter(pri), share_sides=True)
    m.add_sym_cube("armorRightBoot", "armorLeftBoot", [-3.6, 1.4, -3.55], [3.2, 3.8, 1.0],
                   _solid_painter(gld if sid in ("tormenta", "paladin_solar") else trm),
                   rot=[12, 0, 0], share_sides=True)

    # ===== 2. PIEZAS 3D ESCULPIDAS Y UNICAS POR SET =====
    pauld_p = _pauldron_painter(s)
    cloth_p = lambda f, im, gim: paint_cloth(im, pri,
                                             trim_r=gld if sid in ("paladin_solar", "tormenta", "eclipse") else trm,
                                             tattered=(sid in ("nigromante", "espectro")), folds=3,
                                             smoke_r=(trm if sid == "espectro" else None))

    if sid == "colmena":
        # Casco 3D: mandibulas/colmillos curvos + cejas quitinosas + 2 antenas/cuernos de quitina arqueados + ojos salientes
        m.add_sym_cube("armorHead", "armorHead", [-3.6, 22.4, -6.1], [1.7, 3.8, 1.8],
                       _solid_painter(trm), rot=[16, 0, -14], share_sides=True)
        m.add_sym_cube("armorHead", "armorHead", [-2.9, 21.0, -6.4], [1.1, 2.2, 1.2],
                       _solid_painter(trm), rot=[28, 0, -24], share_sides=True)
        m.add_cube("armorHead", [-4.6, 31.4, -5.5], [9.2, 2.2, 2.4], _solid_painter(pri), share_sides=True)
        # Antenas/crestas de quitina conectadas saliendo de la frente hacia arriba y atras
        m.add_sym_limb("armorHead", "armorHead", [-4.2, 32.2, -3.2], [-7.2, 36.2, -1.2], 1.8, _solid_painter(pri))
        m.add_sym_limb("armorHead", "armorHead", [-7.2, 36.2, -1.2], [-6.2, 39.2, 1.8], 1.3, _solid_painter(trm, glow_ramp=glw, glow_tip=True))
        # Ojos rubi salientes en relieve 3D
        m.add_sym_cube("armorHead", "armorHead", [-3.2, 27.4, -5.35], [2.0, 1.8, 0.8],
                       _solid_painter(glw, glow_ramp=glw), share_sides=True)
        m.add_sym_cube("armorHead", "armorHead", [-4.7, 29.2, -5.15], [1.2, 1.2, 0.7],
                       _solid_painter(glw, glow_ramp=glw), share_sides=True)
        # Hombreras de quitina escalonadas + aristas lavanda
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-10.2, 19.6, -3.3], [6.4, 5.4, 6.6],
                       pauld_p, rot=[0, 0, -16], pivot=[-6.5, 22.0, 0])
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-10.8, 23.6, -2.5], [4.2, 2.2, 5.0],
                       _solid_painter(trm), rot=[0, 0, -28], pivot=[-8.5, 24.0, 0], share_sides=True)
        m.add_cube("armorBody", [-3.2, 7.2, -3.2], [6.4, 4.8, 1.0],
                   _solid_painter(pri), rot=[-8, 0, 0], pivot=[0, 11.5, -2.8], share_sides=True)
        # 6 patas de arana CONTINUAS y articuladas (add_sym_limb une cada segmento al exacto punto final!)
        leg_specs = [
            ([-3.6, 22.4, 2.6], [-10.8, 28.0, 4.2], [-15.2, 22.0, 3.0]),
            ([-3.8, 19.8, 2.8], [-11.8, 22.4, 4.6], [-15.6, 14.8, 3.2]),
            ([-3.6, 17.2, 2.6], [-10.6, 17.2, 4.4], [-14.2, 9.6, 2.8]),
        ]
        for idx, (p0, p1, p2) in enumerate(leg_specs):
            m.add_sym_limb("armorDecor", "armorDecor", p0, p1, 1.6, _solid_painter(pri))
            m.add_sym_limb("armorDecor", "armorDecor", p1, p2, 1.25,
                           _solid_painter(trm, glow_ramp=glw if idx == 0 else None, glow_tip=True))

    elif sid == "eclipse":
        fur_p = lambda f, im, gim: paint_fur(im, trm)
        # Hocico de lobo esculpido + nariz oscura + cejas de lobo con ojos dorados en la capucha
        m.add_cube("armorHead", [-3.2, 31.0, -7.8], [6.4, 3.2, 4.4], fur_p, share_sides=True)
        m.add_cube("armorHead", [-1.5, 31.8, -8.5], [3.0, 1.7, 1.2], _solid_painter(sec), share_sides=True)
        m.add_sym_cube("armorHead", "armorHead", [-3.3, 32.8, -5.6], [1.4, 1.0, 0.8],
                       _solid_painter(glw, glow_ramp=glw), share_sides=True)  # ojos de la piel de lobo
        m.add_cube("armorHead", [-5.2, 23.0, -5.1], [10.4, 10.2, 10.4], fur_p, faces=("up", "south", "east", "west"))
        # Orejas puntiagudas conectadas limpiamente
        m.add_sym_limb("armorHead", "armorHead", [-3.8, 32.4, -1.2], [-4.8, 36.2, -1.2], 2.2, fur_p)
        m.add_sym_limb("armorHead", "armorHead", [-4.6, 35.6, -1.2], [-5.2, 38.4, -1.2], 1.3, _solid_painter(trm))
        # Colmillos blancos sobre la abertura
        m.add_sym_cube("armorHead", "armorHead", [-3.1, 29.0, -6.2], [1.0, 2.4, 1.0],
                       _solid_painter(trm), share_sides=True)
        m.add_cube("armorBody", [-5.6, 21.6, -3.8], [11.2, 3.4, 7.6], fur_p)
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-10.0, 19.8, -3.2], [6.2, 5.2, 6.4],
                       pauld_p, rot=[0, 0, -14], pivot=[-6.5, 22.0, 0])
        m.add_cube("armorBody", [-5.2, 11.4, 2.6], [10.4, 12.6, 1.2], cloth_p, rot=[6, 0, 0], pivot=[0, 23.5, 2.8])
        m.add_cube("armorDecor", [-6.2, 3.0, 3.3], [12.4, 9.2, 1.0], cloth_p, rot=[10, 0, 0], pivot=[0, 12.0, 3.3])
        m.add_cube("armorBody", [-2.8, 6.8, -3.1], [5.6, 5.0, 0.9], cloth_p, rot=[-6, 0, 0], pivot=[0, 11.5, -2.8])

    elif sid == "brasas":
        # Cuernos curvos gigantes CONTINUOS de 3 segmentos (sin huecos! estilo Destructor!)
        m.add_sym_limb("armorHead", "armorHead", [-4.4, 29.6, -1.0], [-8.6, 31.6, -0.8], 2.9, _solid_painter(pri))
        m.add_sym_limb("armorHead", "armorHead", [-8.4, 31.4, -0.8], [-10.2, 36.2, -1.8], 2.3, _solid_painter(sec))
        m.add_sym_limb("armorHead", "armorHead", [-10.0, 35.8, -1.8], [-8.0, 39.8, -3.0], 1.6,
                       _solid_painter(glw, glow_ramp=glw, glow_tip=True))
        # Cresta volcanica central + ceja pesada
        m.add_cube("armorHead", [-1.3, 31.0, -5.5], [2.6, 4.0, 3.4], _solid_painter(pri), share_sides=True)
        m.add_cube("armorHead", [-5.2, 30.2, -5.3], [10.4, 2.2, 1.8], _solid_painter(pri), share_sides=True)
        # Hombreras volcanicas con picos de obsidiana y magma
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-10.5, 19.5, -3.5], [6.8, 5.8, 7.0],
                       pauld_p, rot=[0, 0, -18], pivot=[-6.8, 22.0, 0])
        m.add_sym_limb("armorRightArm", "armorLeftArm", [-9.6, 24.0, 0.0], [-12.2, 28.4, 0.0], 2.2,
                       _solid_painter(sec, glow_ramp=glw, glow_tip=True))
        for sy in (21.0, 17.5, 14.0):
            m.add_cube("armorBody", [-1.4, sy, 2.6], [2.8, 2.6, 1.6],
                       _solid_painter(pri, glow_ramp=glw, glow_tip=True), rot=[-18, 0, 0], share_sides=True)

    elif sid == "vacio":
        # Corona amatista almenada + cristal central cian brillante + puntas laterales
        m.add_cube("armorHead", [-5.2, 31.6, -5.2], [10.4, 2.6, 10.4], _solid_painter(trm), share_sides=True)
        m.add_cube("armorHead", [-1.4, 33.4, -4.2], [2.8, 5.8, 2.8],
                   _solid_painter(glw, glow_ramp=glw), share_sides=True)
        for ax in (-4.8, 3.2):
            m.add_cube("armorHead", [ax, 33.6, -5.0], [1.6, 3.4, 1.6], _solid_painter(trm), share_sides=True)
            m.add_cube("armorHead", [ax, 33.4, 3.4], [1.6, 3.0, 1.6], _solid_painter(trm), share_sides=True)
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-10.2, 19.6, -3.3], [6.4, 5.4, 6.6],
                       pauld_p, rot=[0, 0, -14], pivot=[-6.6, 22.0, 0])
        crys_p = lambda f, im, gim: paint_ice_crystal(im, gim, trm, glw)
        m.add_sym_cube("armorDecor", "armorDecor", [-13.2, 24.4, -0.8], [2.4, 4.4, 2.2],
                       crys_p, rot=[10, 15, -26], pivot=[-12.0, 26.6, 0.3], share_sides=True)
        m.add_sym_cube("armorDecor", "armorDecor", [-13.8, 20.8, 1.8], [1.8, 3.2, 1.8],
                       crys_p, rot=[-12, 20, -40], pivot=[-12.9, 22.4, 2.7], share_sides=True)
        m.add_cube("armorBody", [-2.8, 6.8, -3.1], [5.6, 4.8, 0.9],
                   _solid_painter(pri), rot=[-6, 0, 0], pivot=[0, 11.5, -2.8])

    elif sid == "escarcha":
        ice_p = lambda f, im, gim: paint_ice_crystal(im, gim, pri, glw)
        fur_p = lambda f, im, gim: paint_fur(im, trm)
        m.add_cube("armorHead", [-5.2, 31.6, -5.2], [10.4, 2.2, 10.4], _solid_painter(pri), share_sides=True)
        m.add_cube("armorHead", [-1.5, 33.2, -4.8], [3.0, 5.8, 2.4], ice_p, share_sides=True)
        m.add_sym_limb("armorHead", "armorHead", [-3.8, 32.8, -2.4], [-5.2, 37.6, -2.4], 2.0, ice_p)
        m.add_sym_limb("armorHead", "armorHead", [-3.6, 32.8, 2.0], [-4.6, 36.8, 2.6], 1.8, ice_p)
        m.add_cube("armorBody", [-5.5, 22.0, -3.5], [11.0, 2.8, 7.0], fur_p)
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-10.2, 19.6, -3.3], [6.4, 5.4, 6.6],
                       pauld_p, rot=[0, 0, -15], pivot=[-6.6, 22.0, 0])
        m.add_sym_limb("armorRightArm", "armorLeftArm", [-9.4, 23.6, -0.4], [-13.2, 28.8, -0.4], 2.2, ice_p)
        m.add_sym_limb("armorRightArm", "armorLeftArm", [-9.0, 24.0, 1.8], [-11.4, 27.6, 2.8], 1.7, ice_p)
        m.add_cube("armorBody", [-1.6, 17.5, 2.6], [3.2, 5.2, 1.8], ice_p, rot=[-16, 0, 0], share_sides=True)

    elif sid == "tormenta":
        wing_gold = lambda f, im, gim: paint_wing_feather(im, trm, trm, glw)
        wing_cyan = lambda f, im, gim: paint_wing_feather(im, glw, trm, glw)
        # Cresta central dorada + alas de rayo planas anchas y solapadas (silueta de ala real!)
        m.add_cube("armorHead", [-1.1, 32.2, -4.6], [2.2, 4.4, 8.8],
                   _solid_painter(trm, glow_ramp=glw, glow_tip=True), share_sides=True)
        m.add_sym_cube("armorHead", "armorHead", [-5.4, 27.6, -2.0], [1.2, 4.0, 4.2],
                       _solid_painter(trm), share_sides=True)
        m.add_sym_cube("armorHead", "armorHead", [-5.6, 28.4, -1.6], [1.0, 6.2, 3.6],
                       wing_gold, rot=[-18, -14, -18], pivot=[-4.8, 28.6, 0.2], share_sides=True)
        m.add_sym_cube("armorHead", "armorHead", [-5.8, 30.2, 0.2], [0.9, 7.2, 3.8],
                       wing_cyan, rot=[-28, -16, -24], pivot=[-4.9, 30.4, 1.8], share_sides=True)
        m.add_sym_cube("armorHead", "armorHead", [-5.5, 27.2, 0.8], [0.9, 5.2, 3.4],
                       wing_gold, rot=[-38, -12, -14], pivot=[-4.8, 27.6, 2.2], share_sides=True)
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-10.3, 19.6, -3.4], [6.6, 5.6, 6.8],
                       pauld_p, rot=[0, 0, -15], pivot=[-6.6, 22.0, 0])
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-10.6, 24.2, -2.8], [3.2, 1.8, 5.6],
                       _solid_painter(trm), rot=[0, 0, -28], pivot=[-9.0, 24.6, 0], share_sides=True)
        m.add_cube("armorBody", [-3.0, 6.6, -3.15], [6.0, 5.2, 0.9],
                   lambda f, im, gim: paint_beveled_plate(im, pri, trim_r=trm, trim_edges=("frame",)),
                   rot=[-6, 0, 0], pivot=[0, 11.5, -2.8])

    elif sid == "paladin_solar":
        wing_iv = lambda f, im, gim: paint_wing_feather(im, pri, trm)
        wing_gd = lambda f, im, gim: paint_wing_feather(im, trm, pri, glw)
        # Corona solar frontal + alas de Valquiria planas anchas y solapadas!
        m.add_cube("armorHead", [-1.2, 31.8, -5.5], [2.4, 3.6, 2.2],
                   _solid_painter(trm, glow_ramp=glw, glow_tip=True), share_sides=True)
        m.add_sym_cube("armorHead", "armorHead", [-5.4, 27.8, -1.8], [1.2, 3.8, 4.0],
                       _solid_painter(trm), share_sides=True)
        m.add_sym_cube("armorHead", "armorHead", [-5.6, 28.6, -1.4], [1.0, 6.2, 3.6],
                       wing_gd, rot=[-18, -14, -18], pivot=[-4.8, 28.8, 0.4], share_sides=True)
        m.add_sym_cube("armorHead", "armorHead", [-5.8, 30.4, 0.4], [0.9, 7.2, 3.8],
                       wing_iv, rot=[-28, -16, -24], pivot=[-4.9, 30.6, 2.0], share_sides=True)
        m.add_sym_cube("armorHead", "armorHead", [-5.5, 27.4, 1.0], [0.9, 5.2, 3.4],
                       wing_iv, rot=[-38, -12, -14], pivot=[-4.8, 27.8, 2.4], share_sides=True)
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-10.2, 19.6, -3.4], [6.4, 5.4, 6.8],
                       pauld_p, rot=[0, 0, -14], pivot=[-6.6, 22.0, 0])
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-9.6, 24.0, -3.0], [4.6, 1.8, 6.0],
                       _solid_painter(trm), rot=[0, 0, -18], pivot=[-7.3, 24.6, 0], share_sides=True)
        tab_p = lambda f, im, gim: paint_beveled_plate(im, pri, sheen=True, trim_r=trm, trim_edges=("frame",))
        m.add_cube("armorBody", [-3.0, 6.4, -3.15], [6.0, 5.4, 0.9], tab_p, rot=[-6, 0, 0], pivot=[0, 11.5, -2.8])
        m.add_cube("armorBody", [-3.8, 6.4, 2.6], [7.6, 16.5, 1.0], tab_p, rot=[6, 0, 0], pivot=[0, 23.0, 2.8])

    elif sid == "nigromante":
        # Capucha oscura 3D con copa suave y caida trasera pegada a la nuca (sin hueco!)
        m.add_cube("armorHead", [-5.4, 23.2, -5.6], [10.8, 10.4, 11.0], cloth_p, faces=("up", "south", "east", "west"))
        m.add_cube("armorHead", [-4.6, 33.0, -4.6], [9.2, 1.6, 9.6], cloth_p, share_sides=True)
        m.add_cube("armorHead", [-5.4, 31.2, -6.2], [10.8, 2.2, 2.0], cloth_p, share_sides=True)
        m.add_cube("armorHead", [-4.6, 26.2, 4.2], [9.2, 6.8, 2.8], cloth_p, rot=[-18, 0, 0], pivot=[0, 32.8, 4.6], share_sides=True)
        m.add_cube("armorHead", [-3.2, 24.2, 5.8], [6.4, 4.4, 2.4], cloth_p, rot=[-32, 0, 0], pivot=[0, 28.4, 6.0], share_sides=True)
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-10.2, 20.0, -3.2], [6.2, 5.6, 6.4],
                       pauld_p, rot=[0, 0, -12], pivot=[-6.6, 22.0, 0])
        m.add_cube("armorBody", [-5.0, 11.4, 2.6], [10.0, 12.6, 1.1], cloth_p, rot=[6, 0, 0], pivot=[0, 23.5, 2.8])
        m.add_cube("armorDecor", [-6.2, 2.6, 3.3], [12.4, 9.6, 0.9], cloth_p, rot=[11, 0, 0], pivot=[0, 12.0, 3.3])
        m.add_cube("armorBody", [-2.8, 6.6, -3.1], [5.6, 5.2, 0.8], cloth_p, rot=[-5, 0, 0], pivot=[0, 11.5, -2.8])

    elif sid == "reliquia_antigua":
        stone_p = lambda f, im, gim: paint_carved_stone(im, gim, pri, trm, glw, rune=True, moss=True)
        moss_p = _solid_painter(trm, border=True)
        m.add_cube("armorHead", [-4.4, 32.8, -4.4], [8.8, 2.4, 8.8], stone_p, share_sides=True)
        m.add_cube("armorHead", [-2.6, 35.0, -2.6], [5.2, 2.6, 5.2], stone_p, share_sides=True)
        m.add_cube("armorHead", [-4.9, 25.0, -5.2], [1.6, 7.6, 0.8], moss_p, share_sides=True)
        m.add_cube("armorHead", [3.0, 27.0, -5.2], [1.4, 5.8, 0.8], moss_p, share_sides=True)
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-10.5, 19.6, -3.5], [6.8, 5.8, 7.0],
                       pauld_p, rot=[0, 0, -8], pivot=[-6.8, 22.0, 0])
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-10.7, 15.6, -2.0], [1.2, 5.0, 1.4],
                       moss_p, share_sides=True)
        m.add_cube("armorBody", [-2.6, 6.4, -3.2], [5.2, 5.4, 1.0], stone_p, rot=[-5, 0, 0], pivot=[0, 11.5, -2.8])

    elif sid == "golem_hierro":
        m.add_cube("armorHead", [-5.4, 29.8, -5.8], [10.8, 3.0, 2.8], _solid_painter(pri), share_sides=True)
        m.add_cube("armorHead", [-2.6, 32.6, -4.6], [5.2, 1.8, 9.2], _solid_painter(trm), share_sides=True)
        m.add_sym_cube("armorHead", "armorHead", [-6.0, 26.2, -1.8], [1.4, 3.6, 3.6],
                       _solid_painter(trm), share_sides=True)
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-11.0, 19.0, -3.8], [7.4, 6.4, 7.6],
                       pauld_p, rot=[0, 0, -6], pivot=[-7.0, 22.0, 0])
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-11.9, 21.0, -1.5], [1.2, 2.6, 3.0],
                       _solid_painter(trm), share_sides=True)
        m.add_cube("armorBody", [-4.2, 16.5, -3.8], [8.4, 6.6, 1.2], _body_painter(s), share_sides=True)

    elif sid == "espectro":
        # Capucha picuda profunda pegada a la nuca + mascara blanca de porcelana
        m.add_cube("armorHead", [-5.4, 23.0, -5.6], [10.8, 10.6, 11.0], cloth_p, faces=("up", "south", "east", "west"))
        m.add_cube("armorHead", [-4.6, 33.0, -4.6], [9.2, 1.6, 9.6], cloth_p, share_sides=True)
        m.add_cube("armorHead", [-5.4, 31.4, -6.3], [10.8, 2.2, 2.2], cloth_p, share_sides=True)
        m.add_cube("armorHead", [-4.4, 26.0, 4.2], [8.8, 7.0, 2.8], cloth_p, rot=[-18, 0, 0], pivot=[0, 32.8, 4.6], share_sides=True)
        m.add_cube("armorHead", [-2.8, 24.0, 5.8], [5.6, 4.6, 2.4], cloth_p, rot=[-32, 0, 0], pivot=[0, 28.4, 6.0], share_sides=True)
        m.add_cube("armorHead", [-3.8, 24.0, -5.45], [7.6, 7.6, 1.1], _mask_painter(s))
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-9.8, 19.2, -3.2], [6.0, 5.6, 6.4],
                       pauld_p, rot=[0, 0, -14], pivot=[-6.4, 22.0, 0])
        m.add_cube("armorBody", [-5.2, 11.4, 2.6], [10.4, 12.6, 1.1], cloth_p, rot=[6, 0, 0], pivot=[0, 23.5, 2.8])
        m.add_cube("armorDecor", [-6.0, 2.2, 3.2], [12.0, 10.0, 0.9], cloth_p, rot=[10, 0, 0], pivot=[0, 12.0, 3.2])
        # Tiras de humo espectral flotando a los lados
        m.add_sym_cube("armorDecor", "armorDecor", [-10.8, 9.0, 1.0], [1.4, 9.5, 1.4],
                       _solid_painter(trm), rot=[12, 0, -16], pivot=[-9.8, 18.0, 1.7], share_sides=True)
        m.add_cube("armorBody", [-3.2, 6.0, -3.1], [6.4, 5.8, 0.8], cloth_p, rot=[-5, 0, 0], pivot=[0, 11.5, -2.8])

    elif sid == "dragon_estelar":
        scale_clean = lambda f, im, gim: paint_scales(im, pri, gim, glw, stars=False)
        scale_star = lambda f, im, gim: paint_scales(im, pri, gim, glw, stars=True)
        # Cabeza de dragon 3D esculpida: hocico elegante + mandibula + cuernos curvos continuos
        m.add_cube("armorHead", [-3.4, 26.8, -8.8], [6.8, 3.0, 4.4], scale_clean, share_sides=True)
        m.add_cube("armorHead", [-2.8, 25.2, -8.0], [5.6, 1.6, 3.4], _solid_painter(sec), share_sides=True)
        m.add_sym_cube("armorHead", "armorHead", [-2.5, 29.4, -8.5], [1.1, 0.9, 1.2],
                       _solid_painter(trm), share_sides=True)
        # Cuernos curvos de dragon continuos (add_sym_limb)
        m.add_sym_limb("armorHead", "armorHead", [-3.4, 32.0, -0.6], [-5.2, 35.8, 2.6], 2.1, _solid_painter(sec))
        m.add_sym_limb("armorHead", "armorHead", [-5.1, 35.6, 2.5], [-6.0, 38.8, 6.0], 1.4,
                       _solid_painter(trm, glow_ramp=glw, glow_tip=True))
        m.add_sym_limb("armorHead", "armorHead", [-4.6, 28.8, 0.4], [-6.6, 30.8, 3.6], 1.4, _solid_painter(trm))
        # Hombreras de escamas en capas
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-10.4, 19.6, -3.4], [6.6, 5.4, 6.8],
                       pauld_p, rot=[0, 0, -18], pivot=[-6.8, 22.0, 0])
        m.add_sym_cube("armorRightArm", "armorLeftArm", [-11.2, 23.6, -2.4], [4.2, 2.2, 4.8],
                       _solid_painter(trm), rot=[0, 0, -30], pivot=[-8.8, 24.2, 0], share_sides=True)
        # Alas chicas de dragon estelar en la espalda (base en armorBody + membrana estrellada en armorDecor)
        m.add_sym_cube("armorBody", "armorBody", [-4.2, 16.0, 2.6], [3.2, 6.6, 1.0],
                       scale_star, rot=[8, -16, -12], pivot=[-1.5, 20.5, 3.0], share_sides=True)
        m.add_sym_cube("armorDecor", "armorDecor", [-12.6, 14.5, 3.6], [8.8, 9.2, 0.9],
                       scale_star, rot=[12, -26, -18], pivot=[-4.0, 21.0, 3.6], share_sides=True)
        m.add_sym_cube("armorDecor", "armorDecor", [-13.4, 22.4, 3.8], [9.6, 1.6, 1.4],
                       _solid_painter(trm), rot=[12, -26, -18], pivot=[-4.0, 22.8, 3.8], share_sides=True)
        m.add_cube("armorBody", [-2.8, 6.8, -3.15], [5.6, 4.8, 0.9], scale_clean, rot=[-6, 0, 0], pivot=[0, 11.5, -2.8])

    return m.to_geo(), m.tex, m.glow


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
    """Icono 72x72 con volumen 3D real, iluminacion heroica, brillo y contorno nitido."""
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
    # Usar span intermedio entre core y total para que pecheras con alas/patas no se encojan demasiado
    span_all = float(np.linalg.norm(hi - lo))
    span_core = float(np.linalg.norm(chi - clo))
    span = max(min(span_all, span_core * 1.25), 1.0)

    angles = {
        "helmet": (26, 12),
        "chestplate": (20, 10),
        "leggings": (18, 10),
        "boots": (28, -22),  # pitch negativo inclina la camara mirando desde ARRIBA hacia las punteras!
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
    d.text((26, 18), "AstralRPG — 12 Modelos 3D Originales sin Hornear (GeckoLib .geo.json)", fill=(242, 244, 248), font=f_title)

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


def render_server_refs(mq, mt, hq, lq):
    refs = []
    if FINAL_ZIP.exists():
        with zipfile.ZipFile(FINAL_ZIP) as z:
            for sid, label in REF_ARMORS:
                hp = f"assets/astral/textures/entity/equipment/humanoid/{sid}.png"
                lp = f"assets/astral/textures/entity/equipment/humanoid_leggings/{sid}.png"
                mp = f"assets/astral/models/item/{sid}_casco_3d.json"
                tp = f"assets/astral/textures/item/{sid}_casco.png"
                ht = np.asarray(Image.open(io.BytesIO(z.read(hp))).convert("RGBA"), np.float32) / 255.0
                lt = np.asarray(Image.open(io.BytesIO(z.read(lp))).convert("RGBA"), np.float32) / 255.0
                hm = json.loads(z.read(mp))
                hm_q = T.helmet_quads(hm, None)
                hm_t = np.asarray(Image.open(io.BytesIO(z.read(tp))).convert("RGBA"), np.float32) / 255.0
                layers = [(mq, mt), (lq, lt), (hq, ht), (hm_q, hm_t)]
                refs.append((label, G.render_view(layers, 24, pitch=10, w=240, h=370, scale=7.6, y_shift=2.4)))
    return refs


def make_comparison_sheet(items, mq, mt, hq, lq, out_path):
    refs = render_server_refs(mq, mt, hq, lq)
    cards = [(label, im, True) for label, im in refs]
    for it in items:
        s = it["s"]
        ht = np.asarray(it["hum"], np.float32) / 255.0
        lt = np.asarray(it["leg"], np.float32) / 255.0
        hm_q = T.helmet_quads(it["helm"], None)
        layers = [(mq, mt), (lq, lt), (hq, ht), (hm_q, it["tex_comp"])]
        im = G.render_view(layers, 24, pitch=10, w=240, h=370, scale=7.6, y_shift=2.4)
        cards.append((f"{s['num']}. {s['name']}", im, False))

    cols, rows = 5, 3
    cw, ch = 256, 425
    pad = 18
    hdr_h = 68
    sheet = Image.new("RGBA", (cols * cw + (cols + 1) * pad, hdr_h + rows * ch + (rows + 1) * pad), (232, 235, 240, 255))
    d = ImageDraw.Draw(sheet)
    f_title = load_font(26, bold=True)
    f_lbl = load_font(16, bold=True)

    d.rectangle((0, 0, sheet.width, hdr_h), fill=(24, 28, 38, 255))
    d.text((24, 18), "Comparativa directa (mismo pipeline K=4): T10 Actuales vs 12 Sets Nuevos (E3c)", fill=(242, 244, 248), font=f_title)

    for idx, (label, im, is_ref) in enumerate(cards):
        c, r = idx % cols, idx // cols
        x0 = pad + c * (cw + pad)
        y0 = hdr_h + pad + r * (ch + pad)
        outline = (212, 160, 45, 255) if is_ref else (192, 198, 212, 255)
        fill = (248, 245, 236, 255) if is_ref else (242, 244, 248, 255)
        d.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=10, fill=fill, outline=outline, width=3 if is_ref else 2)
        d.rectangle((x0 + 2, y0 + 2, x0 + cw - 2, y0 + 42), fill=(62, 46, 20, 255) if is_ref else (34, 39, 52, 255))
        d.text((x0 + 12, y0 + 11), label, fill=(250, 246, 230) if is_ref else (242, 244, 248), font=f_lbl)
        sheet.alpha_composite(im, (x0 + (cw - im.width) // 2, y0 + 48))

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
    d.text((24, 14), "AstralRPG — 48 Iconos Volumetricos 72x72 de las 12 Armaduras Nuevas (E3c)", fill=(242, 245, 250), font=f_title)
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

    outline_col = s["pri"][0]
    icons = {
        piece: render_volumetric_icon(geo, tex_base, glow_arr, tex_size, piece, outline_col)
        for piece in PIECES
    }

    write_all_sources(s, geo_full, raw_tex, raw_glow, hum_img, leg_img, helm_model, helm_tex_img, icons)
    return {
        "s": s, "geo": geo, "tex_comp": tex_comp,
        "hum": hum_img, "leg": leg_img, "helm": helm_model, "icons": icons,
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
        print(f"ok {s['num']:02d} {s['id']} (hum={it['hum'].size}, cubes={len(G.collect_cubes(it['geo']))})")

    if not only:
        make_baked_sheet(items[:6], mq, mt, hq, lq,
                         "AstralRPG — 12 Armaduras Nuevas Horneadas (1-6, pipeline K=4)",
                         OUT_PREV / "armaduras-nuevas-1.png")
        make_baked_sheet(items[6:], mq, mt, hq, lq,
                         "AstralRPG — 12 Armaduras Nuevas Horneadas (7-12, pipeline K=4)",
                         OUT_PREV / "armaduras-nuevas-2.png")
        make_comparison_sheet(items, mq, mt, hq, lq,
                              OUT_PREV / "armaduras-nuevas-vs-actuales.png")
        make_model_sheet(items, mq, mt,
                         OUT_PREV / "armaduras-nuevas-modelo.png")
        make_icons_sheet(items, OUT_PREV / "armaduras-nuevas-iconos.png")
        print(f"Listo: {len(items)} modelos 3D originales, {len(items) * 4} iconos 72px y 5 vistas previas.")


if __name__ == "__main__":
    main(sys.argv[1:])
