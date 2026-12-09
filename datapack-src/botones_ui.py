# -*- coding: utf-8 -*-
"""Botones de las ventanas nuevas (astral:ui_r/<clave>) con el mismo estilo del Menu Astral (09/12/2026).

Pedido del dueno: "los botones siguen viendose descentrados y algunos hasta mal".
Los 76 iconos ui_r eran recortes de las referencias (con pedazos de marco, texto cortado y el dibujo corrido).
Ahora cada boton es una placa violeta con borde dorado (como astral:menu/icon_*) y el dibujo CENTRADO:
- 'crop': recorte del icono viejo (ui_icons_origen) con el fondo quitado por relleno desde el borde.
- 'sprite': objeto ya dibujado y transparente (items_expansion, lore_*, mod_*).
- 'draw': dibujado aca (flechas de volver/reiniciar).

Uso: python botones_ui.py            -> pack-source/rediseno_menus/ui_icons/*.png + preview
     python botones_ui.py --final BASE.zip --out NUEVO.zip   -> copia del pack FINAL con los botones nuevos
"""
import argparse
import io
import math
import sys
import zipfile
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SRC = HERE / 'pack-source' / 'rediseno_menus' / 'ui_icons_origen'
SPR = SRC / 'sprites'
OUT = HERE / 'pack-source' / 'rediseno_menus' / 'ui_icons'
PREVIEW = ROOT / 'build' / 'previews' / 'botones-ui-09-12.png'

N = 72
RIM = (201, 161, 79)
RIM_DARK = (120, 84, 34)
IN_EDGE = (26, 15, 46)
IN_MID = (48, 33, 66)
INNER = 52  # lado maximo del dibujo dentro de la placa

# clave -> (tipo, dato, opciones)
SPECS = {
    'abrir_sistema': ('sprite', 'icon_portales', {}),
    'aceptar': ('crop', (4, 4, 68, 68), {'src': 'confirmar'}),
    'acertijos': ('crop', (6, 2, 70, 66), {'notrim': True}),
    'anterior': ('sprite', 'lore_anterior', {}),
    'arpon': ('crop', (4, 2, 72, 70), {}),
    'ascender': ('crop', (4, 8, 70, 68), {}),
    'atlas': ('sprite', 'lore_atlas', {}),
    'bajas': ('crop', (10, 8, 64, 64), {}),
    'banco': ('crop', (6, 14, 72, 70), {}),
    'bestiario': ('crop', (4, 2, 70, 70), {}),
    'botin_doble': ('sprite', 'mod_botin_doble', {}),
    'brasas': ('sprite', 'cuerno_brasa', {}),
    'canas': ('crop', (2, 4, 70, 70), {}),
    'cancelar': ('crop', (6, 4, 66, 66), {}),
    'cancelar_sello': ('crop', (10, 2, 66, 64), {}),
    'candado': ('crop', (22, 12, 64, 68), {'notrim': True}),
    'carnadas': ('sprite', 'carnada_trofeos', {}),
    'catalogo': ('crop', (0, 12, 72, 68), {}),
    'cerrar': ('sprite', 'lore_cerrar', {}),
    'cobrar': ('crop', (4, 2, 72, 72), {}),
    'cocinar': ('crop', (0, 2, 66, 72), {}),
    'cofre_clan': ('crop', (2, 4, 72, 70), {}),
    'colmena': ('sprite', 'corona_reina_arana', {}),
    'coloso': ('sprite', 'corazon_vacio', {}),
    'como_consigue': ('crop', (4, 2, 72, 64), {}),
    'como_usa': ('crop', (4, 2, 70, 70), {}),
    'confirmar': ('crop', (4, 4, 68, 68), {}),
    'conservar': ('crop', (0, 8, 72, 68), {}),
    'corazon': ('crop', (0, 2, 72, 68), {}),
    'crear_clan': ('crop', (12, 2, 72, 70), {'mode': 'ref'}),
    'criaturas': ('crop', (0, 4, 72, 72), {}),
    'depositar': ('crop', (2, 4, 72, 68), {'mode': 'ref'}),
    'eclipse': ('sprite', 'ojo_eclipse', {}),
    'efectos': ('crop', (6, 2, 68, 68), {}),
    'enjambre': ('sprite', 'mod_enjambre', {}),
    'entregar': ('crop', (2, 6, 72, 64), {}),
    'fabricar': ('crop', (8, 8, 72, 68), {}),
    'filtros': ('crop', (16, 12, 56, 68), {}),
    'formulas': ('crop', (8, 2, 68, 72), {}),
    'furia_jefe': ('sprite', 'mod_furia_jefe', {}),
    'gacha': ('crop', (0, 6, 72, 66), {}),
    'guardar': ('crop', (2, 2, 72, 70), {}),
    'invitar': ('crop', (2, 4, 72, 70), {}),
    'invocar': ('crop', (0, 4, 56, 56), {'notrim': True}),
    'mas': ('crop', (4, 2, 68, 68), {}),
    'mejorar': ('crop', (4, 8, 70, 68), {}),
    'menos': ('crop', (4, 2, 68, 68), {}),
    'miembros': ('crop', (0, 4, 72, 70), {}),
    'mision': ('crop', (12, 2, 70, 62), {'mode': 'ref'}),
    'misiones_clan': ('crop', (2, 2, 72, 70), {}),
    'mitad': ('crop', (0, 6, 72, 70), {'mode': 'ref'}),
    'nivel_clan': ('crop', (8, 6, 66, 66), {}),
    'nombre': ('crop', (4, 6, 72, 66), {}),
    'otra': ('crop', (4, 6, 72, 66), {}),
    'paginas': ('sprite', 'pagina_cronista', {}),
    'peces': ('crop', (0, 6, 72, 70), {}),
    'premio_a': ('crop', (0, 12, 72, 68), {}),
    'premio_b': ('sprite', 'lore_hito', {}),
    'premios': ('crop', (2, 2, 72, 68), {}),
    'preparar': ('crop', (12, 2, 70, 72), {'mode': 'ref'}),
    'que_es': ('crop', (2, 2, 72, 66), {}),
    'ranking': ('crop', (2, 2, 70, 70), {}),
    'recetas': ('crop', (2, 2, 72, 72), {}),
    'rechazar': ('crop', (8, 6, 66, 66), {}),
    'registro': ('crop', (2, 2, 72, 66), {}),
    'reiniciar': ('draw', 'reiniciar', {}),
    'retirar': ('crop', (4, 2, 72, 66), {}),
    'revelar': ('sprite', 'libro_cronista', {}),
    'secretos': ('crop', (0, 2, 72, 72), {}),
    'siguiente': ('sprite', 'lore_siguiente', {}),
    'tabla_sets': ('crop', (0, 12, 72, 70), {}),
    'tag': ('crop', (4, 0, 70, 72), {}),
    'todo': ('crop', (0, 6, 72, 72), {'mode': 'ref'}),
    'tormenta': ('sprite', 'mod_tormenta', {}),
    'trofeos': ('crop', (0, 2, 72, 72), {}),
    'volver': ('draw', 'volver', {}),
}


def plate():
    yy, xx = np.mgrid[0:N, 0:N].astype(float)
    d = np.sqrt((xx - 35.5) ** 2 + (yy - 35.5) ** 2) / 46.0
    t = np.clip(1.0 - d, 0, 1)[..., None]
    rgb = np.array(IN_EDGE, float) * (1 - t) + np.array(IN_MID, float) * t
    a = np.zeros((N, N, 4), np.uint8)
    a[..., :3] = rgb.astype(np.uint8)
    a[..., 3] = 255
    a[:4, :, :3] = RIM
    a[-4:, :, :3] = RIM
    a[:, :4, :3] = RIM
    a[:, -4:, :3] = RIM
    # linea oscura interna y brillo arriba/izquierda del borde
    a[4, 4:-4, :3] = RIM_DARK
    a[-5, 4:-4, :3] = RIM_DARK
    a[4:-4, 4, :3] = RIM_DARK
    a[4:-4, -5, :3] = RIM_DARK
    a[0, :, :3] = (233, 200, 120)
    a[:, 0, :3] = (233, 200, 120)
    a[-1, :, :3] = (92, 62, 24)
    a[:, -1, :3] = (92, 62, 24)
    return Image.fromarray(a, 'RGBA')


def remove_bg(im, tol=52, mode='dark', trim=True):
    """Quita el fondo conectado al borde (colores parecidos a los del borde del recorte)."""
    a = np.array(im.convert('RGBA')).astype(int)
    h, w = a.shape[:2]
    rgb = a[..., :3]
    lum = rgb @ np.array([0.299, 0.587, 0.114])
    if mode == 'ref':  # fondo de color (verde, pergamino): colores de las 4 esquinas
        ref = np.array([rgb[y, x] for y in (0, 1, h - 2, h - 1) for x in (0, 1, w - 2, w - 1)])
        dist = np.min(np.sqrt(((rgb[:, :, None, :] - ref[None, None, :, :]) ** 2).sum(-1)), axis=2)
        cand = (dist < tol) | (lum < 40)
    else:  # fondo oscuro: marron/violeta muy oscuro
        sat = rgb.max(-1) - rgb.min(-1)
        cand = (lum < tol) & (sat < 70)
    bg = np.zeros((h, w), bool)
    q = deque()
    for y in range(h):
        for x in (0, w - 1):
            if cand[y, x] and not bg[y, x]:
                bg[y, x] = True
                q.append((y, x))
    for x in range(w):
        for y in (0, h - 1):
            if cand[y, x] and not bg[y, x]:
                bg[y, x] = True
                q.append((y, x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and not bg[ny, nx] and cand[ny, nx]:
                bg[ny, nx] = True
                q.append((ny, nx))
    fg = ~bg
    # restos de marcos: lineas rectas largas pegadas al borde del recorte
    for _ in range(2 if trim else 0):
        for y in list(range(min(9, h))) + list(range(max(0, h - 9), h)):
            if fg[y].mean() > 0.5:
                fg[y] = False
        for x in list(range(min(9, w))) + list(range(max(0, w - 9), w)):
            if fg[:, x].mean() > 0.5:
                fg[:, x] = False
    # quitar motas sueltas: quedarse con componentes de tamano razonable
    lab = np.zeros((h, w), int)
    sizes = [0]
    for y in range(h):
        for x in range(w):
            if fg[y, x] and not lab[y, x]:
                n = len(sizes)
                lab[y, x] = n
                st = [(y, x)]
                c = 0
                while st:
                    cy, cx = st.pop()
                    c += 1
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < h and 0 <= nx < w and fg[ny, nx] and not lab[ny, nx]:
                            lab[ny, nx] = n
                            st.append((ny, nx))
                sizes.append(c)
    big = max(sizes) if len(sizes) > 1 else 0
    keep = np.zeros(len(sizes), bool)
    for i, s in enumerate(sizes):
        if i and s >= max(12, big * 0.06):
            keep[i] = True
    fg = keep[lab]
    out = np.array(im.convert('RGBA'))
    out[..., 3] = np.where(fg, out[..., 3], 0)
    return Image.fromarray(out, 'RGBA')


def outline(sub):
    """Contorno oscuro de 1 px y sombra suave."""
    al = sub.split()[3]
    grow = al.filter(ImageFilter.MaxFilter(3))
    edge = Image.new('RGBA', sub.size, (14, 7, 22, 255))
    edge.putalpha(grow)
    base = Image.new('RGBA', sub.size, (0, 0, 0, 0))
    base.alpha_composite(edge)
    base.alpha_composite(sub)
    return base


def fit(sub, inner=INNER):
    bb = sub.split()[3].point(lambda v: 255 if v > 40 else 0).getbbox()
    if bb:
        sub = sub.crop(bb)
    w, h = sub.size
    k = inner / max(w, h)
    sub = sub.resize((max(1, round(w * k)), max(1, round(h * k))), Image.LANCZOS)
    return sub


def place(sub):
    pl = plate()
    w, h = sub.size
    sh = Image.new('RGBA', sub.size, (0, 0, 0, 0))
    sh.putalpha(sub.split()[3].point(lambda v: v * 0.45))
    sh = sh.filter(ImageFilter.GaussianBlur(1.5))
    ox, oy = (N - w) // 2, (N - h) // 2
    pl.alpha_composite(sh, (ox + 1, oy + 2))
    pl.alpha_composite(sub, (ox, oy))
    return pl


def _ss_draw(fn, color, out_color=(30, 14, 8)):
    S = 8
    big = Image.new('L', (N * S, N * S), 0)
    d = ImageDraw.Draw(big)
    fn(d, S)
    mask = big.resize((N, N), Image.LANCZOS)
    body = Image.new('RGBA', (N, N), color + (255,))
    body.putalpha(mask)
    # degrade claro arriba
    arr = np.array(body).astype(float)
    yy = np.arange(N)[:, None] / N
    arr[..., :3] = np.clip(arr[..., :3] * (1.18 - 0.36 * yy[..., None]), 0, 255)
    body = Image.fromarray(arr.astype(np.uint8), 'RGBA')
    return outline(body)


def draw_volver(d, S):
    # flecha en U (volver): arco + punta hacia la izquierda
    cx, cy, r, wdt = 40 * S, 38 * S, 15 * S, 9 * S
    d.arc([cx - r, cy - r, cx + r, cy + r], -90, 90, fill=255, width=wdt)
    d.line([16 * S, cy + r - wdt // 2, cx, cy + r - wdt // 2], fill=255, width=wdt)
    d.line([24 * S, cy - r + wdt // 2, cx + 1 * S, cy - r + wdt // 2], fill=255, width=wdt)
    tip = [(10 * S, cy - r + wdt // 2), (27 * S, cy - r - 9 * S), (27 * S, cy - r + wdt + 9 * S - wdt // 2)]
    d.polygon(tip, fill=255)


def draw_reiniciar(d, S):
    cx, cy, r, wdt = 36 * S, 37 * S, 18 * S, 8 * S
    d.arc([cx - r, cy - r, cx + r, cy + r], 40, 330, fill=255, width=wdt)
    ang = math.radians(330)
    px, py = cx + r * math.cos(ang) - wdt / 2 * math.cos(ang), cy + r * math.sin(ang)
    d.polygon([(px - 13 * S, py - 6 * S), (px + 9 * S, py - 12 * S), (px + 5 * S, py + 12 * S)], fill=255)


def build_icon(key):
    kind, data, opt = SPECS[key]
    if kind == 'crop':
        im = Image.open(SRC / f"{opt.get('src', key)}.png").convert('RGBA').crop(data)
        if opt.get('mode') == 'none':
            sub = im
        else:
            sub = outline(remove_bg(im, opt.get('tol', 52 if opt.get('mode', 'dark') == 'dark' else 46), opt.get('mode', 'dark'), not opt.get('notrim')))
        return place(fit(sub))
    if kind == 'sprite':
        im = Image.open(SPR / f'{data}.png').convert('RGBA')
        a = np.array(im)
        if a[..., 3].min() == 255:  # icono con fondo propio (icon_*): solo su interior
            im = im.crop((5, 5, im.width - 5, im.height - 5))
            return place(fit(im, 58))
        return place(fit(outline(im) if im.width <= 32 else im))
    if kind == 'draw':
        fn = {'volver': draw_volver, 'reiniciar': draw_reiniciar}[data]
        color = (245, 178, 52) if data == 'volver' else (72, 214, 236)
        return place(fit(_ss_draw(fn, color)))
    raise ValueError(key)


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    keys = sorted(SPECS)
    icons = {}
    for k in keys:
        icons[k] = build_icon(k)
        icons[k].save(OUT / f'{k}.png')
    # preview: tamano real del juego (18 px x4) + grande
    cols, C = 10, 132
    rows = (len(keys) + cols - 1) // cols
    sheet = Image.new('RGBA', (cols * C, rows * (C + 16)), (52, 48, 60, 255))
    d = ImageDraw.Draw(sheet)
    for i, k in enumerate(keys):
        x, y = (i % cols) * C + 4, (i // cols) * (C + 16) + 14
        sheet.alpha_composite(icons[k].resize((72, 72), Image.NEAREST), (x, y))
        small = icons[k].resize((18, 18), Image.LANCZOS).resize((54, 54), Image.NEAREST)
        sheet.alpha_composite(small, (x + 76, y + 9))
        d.text((x, y - 12), k, fill=(255, 255, 255))
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(PREVIEW)
    return icons


def patch_final(base, out, icons):
    """Copia el pack FINAL reemplazando solo las texturas astral:item/ui_r/*."""
    with zipfile.ZipFile(base) as zin, zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as zout:
        done = set()
        for info in zin.infolist():
            data = zin.read(info.filename)
            n = info.filename
            if n.startswith('assets/astral/textures/item/ui_r/') and n.endswith('.png'):
                k = n.rsplit('/', 1)[1][:-4]
                if k in icons:
                    b = io.BytesIO()
                    icons[k].save(b, 'PNG')
                    data = b.getvalue()
                    done.add(k)
            zout.writestr(info, data)
    falt = set(icons) - done
    if falt:
        print('ATENCION: ui_r sin textura en el FINAL:', sorted(falt))
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--final')
    ap.add_argument('--out')
    a = ap.parse_args()
    ic = build()
    print(f'{len(ic)} botones -> {OUT}\npreview: {PREVIEW}')
    if a.final and a.out:
        patch_final(a.final, a.out, ic)
        print('pack:', a.out)
