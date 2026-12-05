"""Cofre final de las mazmorras y la coleccion de Fragmentos Astrales.

Al tocar el cofre se abre una ventana con el marco de Mazmorras que muestra el botin:
fragmento del jefe (solo la primera vez), plata, un item Astral y materiales de elite.
Los fragmentos no se entregan como item: quedan guardados en /fragmentos (permiso
astral.fragmento.<id> de LuckPerms), asi nadie los pierde. Seran la llave del renacimiento.

Lo usan menus.py (ventanas de DeluxeMenus), build_pack.py (dibujos) y mobs/mazmorra.py.
"""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
from services_ui import png, SIZE, SPLIT, ornament, outlined, glyph_parts
from adventure_ui import START, END, label, star

ROOT = Path(__file__).resolve().parent.parent

# id, nombre, modelo encendido, de donde sale. En el orden de la historia.
FRAGMENTOS = [
    ("marea", "Fragmento de la Marea", "astral:fragmento_marea", "el cofre de la Fosa del Crustaceo"),
    ("pantano", "Fragmento del Pantano", "astral:fragmento_pantano", "el cofre del Bosque Sombrio"),
    ("arena", "Fragmento de la Arena", "astral:fragmento_arena", "el cofre de la Tumba del Rey de Arena"),
    ("lampara", "Lampara del Minero", "astral:cofre/lampara", "el cofre de las Minas Olvidadas"),
    ("hielo", "Fragmento de Hielo", "astral:fragmento_hielo", "el cofre de la Cumbre Helada"),
    ("fuego", "Fragmento de Fuego", "astral:fragmento_fuego", "el cofre del Corazon de la Forja"),
    ("corazon", "Corazon Astral", "astral:cofre/corazon", "el cofre del Santuario Celestial"),
]
NOMBRE = {f: n for f, n, _, _ in FRAGMENTOS}
MODELO = {f: m for f, _, m, _ in FRAGMENTOS}
# mazmorra -> (fragmento de la primera vez, item Astral de cada cobro)
PREMIOS = {
    "mina": ("lampara", ("cristal_refinado", 1)),
    "bosque": ("pantano", ("cristal_refinado", 1)),
    "tumba": ("arena", ("gema_luminica", 1)),
    "cumbre": ("hielo", ("gema_luminica", 2)),
    "forja": ("fuego", ("chispa_astral", 1)),
    "santuario": ("corazon", ("chispa_astral", 2)),
    # Fosa del Crustaceo (15/11/2026): el fragmento de la Marea es del Cangrejo.
    "fosa": ("marea", ("gema_luminica", 1)),
    # Nave del Vacio (nave.py, 22/11/2026): evento del End, sin fragmento propio (no cambia el Renacimiento).
    "nave": (None, ("chispa_astral", 2)),
}
ITEM_NOMBRE = {"cristal_refinado": "Cristal Arcano Refinado", "gema_luminica": "Gema Luminica",
               "chispa_astral": "Chispa Astral", "esencia_elite": "Esencia de Elite",
               "alma_corrupta": "Alma Corrupta", "cristal_arcano": "Cristal Arcano"}
COOLDOWN = "30m"

# Marco y colores de la ventana de Mazmorras (adventure_ui).
FILL, EDGE, ACCENT = '#1f1329', '#b28fd0', '#c88bdb'
GLYPHS = {'cofre': tuple(chr(0xe620 + j) for j in range(4)),
          'fragmentos': tuple(chr(0xe624 + j) for j in range(4)),
          # Renacimiento y deseos (renacimiento.py, 14/11/2026).
          'renacer': tuple(chr(0xe628 + j) for j in range(4)),
          'deseo': tuple(chr(0xe62c + j) for j in range(4))}
# El deseo lite usa la ventana del Cronista (cronista_ui.deseo_panel), pedido del dueno 14/11.
CAPTIONS = {'cofre': 'BOTIN DEL JEFE', 'fragmentos': 'FRAGMENTOS ASTRALES', 'renacer': 'RENACIMIENTO',
            'deseo': 'UN DESEO'}
# Botones dibujados de 5 casillas (fila 5): color de relleno, luz, sombra, texto.
BOTONES = {'cofre': ('#2f6b3a', '#7fd48a', '#173d1f', 'RECLAMAR'),
           'fragmentos': ('#5b2f7a', '#c79af0', '#2a133b', 'RENACER'),
           'renacer': ('#7a2f4f', '#f09ac0', '#3b1326', 'RENACER')}
# Casillas de las categorias del deseo (fila 3).
SLOTS_DESEO = (20, 21, 22, 23, 24)
SLOT_REGLAS = 40
SLOTS_RENACER = (20, 24)                   # lo que se pierde / lo que se conserva
SLOTS_PREMIO = (19, 21, 23, 25)            # fragmento, plata, item Astral, materiales
SLOTS_BOTON = tuple(range(38, 43))         # boton RECLAMAR dibujado
SLOTS_FRAG = tuple(range(19, 26))          # los 7 fragmentos
SLOTS_PIE = {'cofre': (45, 49, 53), 'fragmentos': (45, 49, 53), 'renacer': (45, 53),
             'deseo': (53,)}


def permiso(frag):
    return f"astral.fragmento.{frag}"


def espera(key):
    return f"astral.{key}.cd"


def lp_defaults():
    """Nodos en false para el grupo default: sin esto un OP tiene todo permiso no definido."""
    return [f"lp group default permission set {permiso(f)} false" for f, *_ in FRAGMENTOS]


def title(kind):
    return '&f' + START + ''.join(GLYPHS[kind]) + END


# ---------------------------------------------------------------- dibujos
def _xy(slot):
    return 31 + slot % 9 * 18, 57 + slot // 9 * 18


def _hueco(d, slot, marco=EDGE):
    x, y = _xy(slot)
    d.rectangle((x, y, x + 17, y + 17), outline=marco)
    d.rectangle((x + 1, y + 1, x + 16, y + 16), fill=(0, 0, 0, 0))


def _pedestal(d, slot, oro=True):
    x, y = _xy(slot)
    d.rectangle((x - 3, y - 3, x + 20, y + 20), fill='#2b1d38', outline='#d8b25a' if oro else '#7f7a84')
    d.rectangle((x - 2, y - 2, x + 19, y + 19), outline='#120b18')
    for px, py in ((x - 3, y - 3), (x + 20, y - 3), (x - 3, y + 20), (x + 20, y + 20)):
        d.point((px, py), fill='#f3dcab')


def panel(kind):
    im = ornament('mazmorras2', (278, 888, 1502, 2026))
    outlined(im, CAPTIONS[kind], (112, 39))
    d = ImageDraw.Draw(im)
    d.rectangle((24, 56, 199, 258), fill=FILL)       # tapa la ventana vanilla
    if kind == 'cofre':
        label(im, 'PRIMERA VEZ: FRAGMENTO', (112, 64), 150, '#f4e4be')
        for slot in SLOTS_PREMIO:
            _pedestal(d, slot)
            _hueco(d, slot, '#d8b25a')
        for x in (52, 172):
            star(d, x, 66, ACCENT, 2)
        _boton(im, d, kind)
    elif kind == 'fragmentos':
        label(im, 'TU COLECCION', (112, 64), 150, '#f4e4be')
        xa, ya = _xy(SLOTS_FRAG[0]); xb, _ = _xy(SLOTS_FRAG[-1])
        d.rectangle((xa - 4, ya - 4, xb + 21, ya + 21), fill='#2b1d38', outline='#d8b25a')
        d.rectangle((xa - 3, ya - 3, xb + 20, ya + 20), outline='#120b18')
        for slot in SLOTS_FRAG:
            _hueco(d, slot, '#5d4a6e')
        label(im, 'LLAVE DEL RENACIMIENTO', (112, 116), 160, '#8f7aa6')
        _boton(im, d, kind)
    elif kind == 'renacer':
        label(im, 'EMPEZAR DE NUEVO', (112, 64), 150, '#f4e4be')
        for slot, oro in zip(SLOTS_RENACER, (False, True)):
            _pedestal(d, slot, oro)
            _hueco(d, slot, '#d8b25a' if oro else '#7f7a84')
        label(im, 'PIERDES', (_xy(SLOTS_RENACER[0])[0] + 9, 116), 60, '#e3a0a0')
        label(im, 'CONSERVAS', (_xy(SLOTS_RENACER[1])[0] + 9, 116), 64, '#a8e3a0')
        star(d, 112, 102, ACCENT, 3)
        _boton(im, d, kind)
    else:   # deseo
        lite = False
        label(im, 'ELEGI LO QUE PEDIS', (112, 64), 150, '#f4e4be')
        xa, ya = _xy(SLOTS_DESEO[0]); xb, _ = _xy(SLOTS_DESEO[-1])
        d.rectangle((xa - 4, ya - 4, xb + 21, ya + 21), fill='#2b1d38', outline='#7fc9d8' if lite else '#d8b25a')
        d.rectangle((xa - 3, ya - 3, xb + 20, ya + 20), outline='#120b18')
        for slot in SLOTS_DESEO:
            _hueco(d, slot, '#5d4a6e')
        _pedestal(d, SLOT_REGLAS, not lite)
        _hueco(d, SLOT_REGLAS, '#d8b25a')
        label(im, 'LEE LAS REGLAS', (112, 117), 120, '#cbb8e0')
        for x in (52, 172):
            star(d, x, 66, '#7fc9d8' if lite else ACCENT, 2)
    for slot in SLOTS_PIE[kind]:
        _hueco(d, slot)
    # Inventario del jugador, igual que las demas ventanas de Mazmorras.
    from market_ui import band_color
    d.rectangle((31, 168, 192, 177), fill=band_color(EDGE))
    d.line((31, 167, 192, 167), fill=EDGE); d.line((31, 178, 192, 178), fill=EDGE)
    for row in (*range(3), 4):
        for col in range(9):
            x, y = 31 + col * 18, 179 + row * 18 if row < 3 else 237
            d.rectangle((x, y, x + 17, y + 17), outline=EDGE)
            d.rectangle((x + 1, y + 1, x + 16, y + 16), fill=(0, 0, 0, 0))
    return im


def _boton(im, d, kind):
    """Boton de 5 casillas en la fila 5: los clics los atrapan items invisibles encima."""
    fill, light, dark, text = BOTONES[kind]
    x0, y0 = _xy(SLOTS_BOTON[0]); x1, y1 = _xy(SLOTS_BOTON[-1])
    d.rectangle((x0, y0, x1 + 17, y1 + 17), fill=fill, outline='#0d0a12')
    d.line((x0 + 1, y0 + 1, x1 + 16, y0 + 1), fill=light)
    d.line((x0 + 1, y1 + 16, x1 + 16, y1 + 16), fill=dark)
    d.rectangle((x0 - 1, y0 - 1, x1 + 18, y1 + 18), outline='#d8b25a')
    label(im, text, ((x0 + x1 + 17) // 2, y0 + 5), 86, '#fff4e9')


def sprite_lampara():
    im = Image.new('RGBA', (32, 32)); d = ImageDraw.Draw(im)
    d.rectangle((14, 2, 17, 5), fill='#3b3b44')                     # gancho
    d.rectangle((9, 6, 22, 9), fill='#4a4a55', outline='#24242b')   # tapa
    d.rectangle((10, 10, 21, 25), fill='#ffcf5a', outline='#2c2c34')
    d.rectangle((13, 12, 18, 23), fill='#fff3b0')                   # llama
    d.line((15, 14, 15, 21), fill='#ffffff')
    d.line((10, 17, 21, 17), fill='#2c2c34')
    d.rectangle((9, 26, 22, 29), fill='#4a4a55', outline='#24242b')
    return im


def sprite_corazon():
    im = Image.new('RGBA', (32, 32)); d = ImageDraw.Draw(im)
    d.ellipse((2, 2, 29, 29), fill=(79, 209, 255, 60))              # halo
    d.polygon([(16, 28), (4, 15), (4, 9), (9, 5), (16, 9), (23, 5), (28, 9), (28, 15)],
              fill='#4fd1ff', outline='#123a5c')
    d.polygon([(16, 24), (8, 14), (8, 10), (11, 8), (16, 12)], fill='#9fe8ff')
    d.line((16, 7, 16, 23), fill='#fff2a0'); d.line((10, 15, 22, 15), fill='#fff2a0')
    d.point((16, 15), fill='#ffffff')
    return im


def _fuente(frag):
    if frag == 'lampara':
        return sprite_lampara()
    if frag == 'corazon':
        return sprite_corazon()
    from item_redesign import sprite
    return sprite(f'fragmento_{frag}')


def apagado(im):
    """Version gris y oscura con un candado: fragmento ya cobrado o sin conseguir."""
    alpha = im.getchannel('A')
    gris = ImageOps.grayscale(im).convert('RGBA'); gris.putalpha(alpha)
    gris = Image.blend(gris, Image.new('RGBA', im.size, (40, 36, 48, 0)), .25); gris.putalpha(alpha)
    s = im.width // 32 or 1
    d = ImageDraw.Draw(gris)
    d.rectangle((20 * s, 20 * s, 29 * s, 29 * s), fill='#342f3c', outline='#d4c9a8')
    d.arc((21 * s, 14 * s, 28 * s, 24 * s), 180, 360, fill='#d4c9a8', width=s)
    d.point((24 * s, 24 * s), fill='#d4c9a8')
    return gris


def _modelo(files, name, image):
    files[f'assets/astral/textures/item/cofre/{name}.png'] = png(image)
    files[f'assets/astral/models/cofre/{name}.json'] = json.dumps({
        'parent': 'minecraft:item/generated', 'textures': {'layer0': f'astral:item/cofre/{name}'}}).encode()
    files[f'assets/astral/items/cofre/{name}.json'] = json.dumps({
        'model': {'type': 'minecraft:model', 'model': f'astral:cofre/{name}'}}).encode()


def assets():
    files, providers, advances = {}, [], {}
    for kind, (a, b, c, d) in GLYPHS.items():
        im = panel(kind)
        for n, ((part, ascent), char, rewind) in enumerate(zip(glyph_parts(im, SPLIT), (a, c), (b, d))):
            resource = f'font/cofre/{kind}_{n}.png'
            files[f'assets/astral/textures/{resource}'] = png(part)
            providers.append({'type': 'bitmap', 'file': 'astral:' + resource, 'height': part.height,
                              'ascent': ascent, 'chars': [char]})
            advances[rewind] = -(part.getbbox()[2] + 1)
    providers.append({'type': 'space', 'advances': advances})
    _modelo(files, 'lampara', sprite_lampara())
    _modelo(files, 'corazon', sprite_corazon())
    for frag, *_ in FRAGMENTOS:
        _modelo(files, f'{frag}_apagado', apagado(_fuente(frag)))
    return files, providers


# ---------------------------------------------------------------- ventanas
def _req(tipo, perm):
    return {'requirements': {'r': {'type': tipo, 'permission': perm}}}


def _invisible(slot, entry):
    return dict(entry, material='PAPER', slot=slot, item_model='astral:viajes/blank', item_flags=['HIDE_ATTRIBUTES'])


def _pie(items):
    items['lobby'] = {'material': 'NETHER_STAR', 'slot': 45, 'display_name': '&a&lVolver al lobby',
                      'lore': ['&7Sales de la mazmorra.'], 'click_commands': ['[close]', '[player] spawn']}
    items['cerrar'] = {'material': 'BARRIER', 'slot': 53, 'display_name': '&cCerrar', 'click_commands': ['[close]']}


def cofre_menu(dungeon):
    from economia import texto
    key, nombre = dungeon['key'], dungeon['name']
    frag, (astral, n_astral) = PREMIOS[key]
    materiales = list(dungeon['reward'])
    items = {}
    if frag:
        items['fragmento'] = {
            'material': 'PAPER', 'item_model': MODELO[frag], 'slot': SLOTS_PREMIO[0], 'priority': 1,
            'display_name': f'&b&l{NOMBRE[frag]}',
            'lore': ['&aSe consigue la primera vez.', '&7Se guarda en tus &bFragmentos Astrales&7:',
                     '&7no ocupa lugar y no se puede perder.'],
            'view_requirement': _req('!has permission', permiso(frag)), 'enchantments': ['unbreaking;1'],
            'item_flags': ['HIDE_ATTRIBUTES', 'HIDE_ENCHANTS']}
        items['fragmento_apagado'] = {
            'material': 'PAPER', 'item_model': f'astral:cofre/{frag}_apagado', 'slot': SLOTS_PREMIO[0], 'priority': 2,
            'display_name': f'&8&l{NOMBRE[frag]}',
            'lore': ['&cYa reclamado.', '&7Solo se puede reclamar la primera vez.', '&7Lo tienes en &f/fragmentos&7.'],
            'item_flags': ['HIDE_ATTRIBUTES']}
    # Plan E2 (18/11): nota de la mazmorra, ruleta invisible de plata y tiradas de items (mazmorras_puntaje.py).
    import economia as E
    from mazmorras_puntaje import mazmorras
    tier = {k: t for k, _, t, _ in mazmorras()}[key]
    mult = E.ruleta_mult(key, tier)
    rango = [f'&7Nota {E.NOTA_COLOR[n]}&l{n}&7: &e{texto(E.RULETA_MIN * mult)} &7a &e{texto(E.RULETA_MAX[n] * mult)}'
             for n in reversed(E.NOTAS)]
    items['plata'] = {'material': 'GOLD_INGOT', 'slot': SLOTS_PREMIO[1], 'display_name': '&e&lRuleta de plata',
                      'lore': ['&7Al reclamar gira una ruleta invisible:', *rango, '&8Siempre puede tocar poco;',
                               '&8con mejor nota es mas facil lo alto.']}
    tir = ', '.join(f'{n} {E.ITEM_TIRADAS[n]}' for n in reversed(E.NOTAS))
    items['astral'] = {'material': 'PAPER', 'item_model': f'astral:{astral}', 'slot': SLOTS_PREMIO[2], 'amount': n_astral,
                       'display_name': '&d&lPremios del cofre',
                       'lore': [f'&7Tiradas segun la nota: &f{tir}', '&7Materiales Astral del tier, frascos,',
                                '&7y objetos valiosos. Mejor nota = mas raros.'],
                       'item_flags': ['HIDE_ATTRIBUTES']}
    items['materiales'] = {'material': 'PAPER', 'item_model': 'astral:alma_corrupta', 'slot': SLOTS_PREMIO[3],
                           'display_name': '&6&lPremio especial',
                           'lore': [f'&7Solo con nota &a&lA&7 o &6&lS&7: muy rara vez,',
                                    f'&7una pieza de equipo de tier &f{min(10, tier + 1)}&7.',
                                    f'&8(A {E.ESPECIAL_PROB["A"] * 100:g}% y S {E.ESPECIAL_PROB["S"] * 100:g}% por tirada)'],
                           'item_flags': ['HIDE_ATTRIBUTES']}
    nota_score = '%objective_score_{astral.nota}%'
    for n in E.NOTAS:
        i = E.NOTAS.index(n) + 1
        items[f'nota_{n}'] = {'material': 'NETHER_STAR' if n in 'SA' else 'PAPER', 'slot': 13, 'priority': 7 - i,
                              'display_name': f'{E.NOTA_COLOR[n]}&lNota {n}', 'update': True,
                              'lore': ['&7Tu nota en esta victoria.', '&7Decide la plata y los premios.'],
                              'view_requirement': {'requirements': {'n': {'type': '==', 'input': nota_score, 'output': str(i)}}},
                              'item_flags': ['HIDE_ATTRIBUTES']}
    items['nota_ninguna'] = {'material': 'GRAY_DYE', 'slot': 13, 'priority': 9, 'display_name': '&7Sin nota pendiente',
                             'lore': ['&7Gana la mazmorra para cobrar este cofre.', '&8Cada victoria trae un cofre nuevo.']}
    cobro = ['[close]', f'[console] astralcofre %player_name% {key}']
    espera_txt = ['[message] &7Ya cobraste este cofre hace poco. &8(se puede cobrar cada 30 minutos)',
                  '[sound] ENTITY_VILLAGER_NO']
    libre = {'type': '!has permission', 'permission': espera(key)}
    for n, slot in enumerate(SLOTS_BOTON):
        base = {'display_name': '&a&lRECLAMAR', 'update': True}
        # Primera vez: tambien guarda el fragmento (lo hace astral_puntaje.sk). Prioridad menor = se muestra primero.
        if frag: items[f'reclamar_{n}'] = _invisible(slot, dict(
            base, priority=1, lore=['&7Gira la ruleta y las tiradas de tu nota.', f'&bY guarda el {NOMBRE[frag]}.'],
            view_requirement=_req('!has permission', permiso(frag)),
            click_requirement={'requirements': {'libre': libre}, 'deny_commands': espera_txt},
            click_commands=cobro))
        items[f'reclamar_ya_{n}'] = _invisible(slot, dict(
            base, priority=2, lore=['&7Gira la ruleta y las tiradas de tu nota.', '&8Se puede cobrar cada 30 minutos.'],
            click_requirement={'requirements': {'libre': libre}, 'deny_commands': espera_txt},
            click_commands=cobro))
    items['coleccion'] = {'material': 'PAPER', 'item_model': 'astral:cofre/corazon', 'slot': 49,
                          'display_name': '&b&lFragmentos Astrales', 'lore': ['&7Mira los fragmentos que ya guardaste.'],
                          'click_commands': ['[openguimenu] fragmentos']}
    _pie(items)
    # La victoria guarda el tier real: el lore y el cobro usan el mismo snapshot,
    # incluso despues de salir o vaciarse la copia. Sin marca se conserva la ventana actual.
    from copy import deepcopy
    from renacer_mazmorras import tier_efectivo
    altos = list(range(tier + 1, 11)) if key in ('nave', 'fosa') else [tier_efectivo(tier, True)]
    for alto in altos:
        for key_item in ('plata', 'astral', 'materiales'):
            base = items[key_item]
            base['priority'] = 2
            entry = deepcopy(base)
            entry['priority'] = 1
            entry['view_requirement'] = {'requirements': {'tier': {
                'type': '==', 'input': '%objective_score_{astral.ctier}%', 'output': str(alto)}}}
            if key_item == 'plata':
                mult = E.ruleta_mult(key, alto)
                entry['lore'] = [f'&5Mazmorra renacida: &ftier {alto}', *[
                    f'&7Nota {E.NOTA_COLOR[n]}&l{n}&7: &e{texto(E.RULETA_MIN * mult)} &7a &e{texto(E.RULETA_MAX[n] * mult)}'
                    for n in reversed(E.NOTAS)]]
            elif key_item == 'materiales':
                entry['lore'] = [line.replace(f'tier &f{min(10, tier + 1)}', f'tier &f{min(10, alto + 1)}') for line in entry['lore']]
                entry['lore'].insert(0, f'&5Mazmorra renacida: &ftier {alto}')
            else:
                entry['lore'].insert(0, f'&5Mazmorra renacida: &ftier {alto}')
            items[key_item + ('_renacida' if alto == altos[-1] else f'_renacida_t{alto}')] = entry
    return {'menu_title': title('cofre'), 'size': 54, 'update_interval': 1, 'items': items}


def fragmentos_menu():
    items = {}
    for (frag, nombre, modelo, origen), slot in zip(FRAGMENTOS, SLOTS_FRAG):
        items[frag] = {'material': 'PAPER', 'item_model': modelo, 'slot': slot, 'priority': 1,
                       'display_name': f'&b&l{nombre}', 'lore': ['&aGuardado.', '&7No se puede perder.'],
                       'view_requirement': _req('has permission', permiso(frag)),
                       'enchantments': ['unbreaking;1'], 'item_flags': ['HIDE_ATTRIBUTES', 'HIDE_ENCHANTS']}
        items[frag + '_falta'] = {'material': 'PAPER', 'item_model': f'astral:cofre/{frag}_apagado', 'slot': slot,
                                  'priority': 2, 'display_name': f'&8&l{nombre}',
                                  'lore': ['&cTodavia no lo tienes.', f'&7Se consigue en {origen}.'],
                                  'item_flags': ['HIDE_ATTRIBUTES']}
    items['info'] = {'material': 'NETHER_STAR', 'slot': 49, 'display_name': '&b&lFragmentos Astrales',
                     'lore': ['&7Cada jefe da su fragmento la primera vez.', '&7Quedan guardados aca para siempre.',
                              '&7Con todos, y despues de vencer a &d&lTrainx&7,', '&7se puede &d&lrenacer&7.']}
    # Boton RENACER dibujado (renacimiento.py valida fragmentos y Trainx y abre la confirmacion).
    for n, slot in enumerate(SLOTS_BOTON):
        items[f'renacer_{n}'] = _invisible(slot, {
            'display_name': '&d&lRENACER',
            'lore': ['&7Necesitas los 7 fragmentos', '&7y haber vencido a &d&lTrainx&7.', '',
                     '&7Renacimientos: &f%luckperms_meta_astral_renacimiento%', '', '&eClic para ver que pasa.'],
            'click_commands': ['[close]', '[player] astralrenacer']})
    items['volver'] = {'material': 'ARROW', 'slot': 45, 'display_name': '&fVolver al menu',
                       'click_commands': ['[openguimenu] principal']}
    items['cerrar'] = {'material': 'BARRIER', 'slot': 53, 'display_name': '&cCerrar', 'click_commands': ['[close]']}
    return {'menu_title': title('fragmentos'), 'open_command': 'fragmentos', 'register_command': True,
            'size': 54, 'update_interval': 1, 'items': items}


def generate():
    """Escribe las ventanas en build/menus/DeluxeMenus/gui_menus y devuelve sus nombres."""
    from menu_ui import decorate
    from mobs.mazmorra import MINA
    from mobs.mazmorras_data import catalog
    out = ROOT / 'build/menus/DeluxeMenus/gui_menus'
    out.mkdir(parents=True, exist_ok=True)
    nombres = []
    from oceano_fosa import dungeon as fosa
    from nave import dungeon as nave
    for dungeon in [MINA] + catalog() + [fosa(), nave()]:
        name = f"cofre_{dungeon['key']}"
        (out / f'{name}.yml').write_text(json.dumps(decorate(cofre_menu(dungeon)), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        nombres.append(name)
    (out / 'fragmentos.yml').write_text(json.dumps(decorate(fragmentos_menu()), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    from renacimiento import menus as menus_renacimiento
    extra = menus_renacimiento()
    for name, data in extra.items():
        (out / f'{name}.yml').write_text(json.dumps(decorate(data), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return nombres + ['fragmentos'] + list(extra)


def previews(folder=ROOT / 'build/Servicios-preview'):
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    from escape_menu import text
    for kind in GLYPHS:
        im = Image.new('RGBA', SIZE, '#22242a'); im.alpha_composite(panel(kind))
        if kind == 'cofre':
            from item_redesign import sprite
            for slot, pic in zip(SLOTS_PREMIO, (_fuente('arena'), sprite('chispa_astral'), sprite('chispa_astral'), sprite('alma_corrupta'))):
                im.alpha_composite(pic.resize((16, 16)), (_xy(slot)[0] + 1, _xy(slot)[1] + 1))
        else:
            for n, (frag, *_ ) in enumerate(FRAGMENTOS):
                pic = _fuente(frag) if n < 3 else apagado(_fuente(frag))
                im.alpha_composite(pic.resize((16, 16)), (_xy(SLOTS_FRAG[n])[0] + 1, _xy(SLOTS_FRAG[n])[1] + 1))
        text(im, 'Inventario', (86, 169), color='#383c40')
        (folder / f'cofre-{kind}.png').write_bytes(png(im.resize((im.width * 3, im.height * 3), Image.Resampling.NEAREST)))


if __name__ == '__main__':
    previews()
