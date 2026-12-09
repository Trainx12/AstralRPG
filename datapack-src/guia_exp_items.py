# -*- coding: utf-8 -*-
"""Guia Astral: paginas de los 11 sistemas de la Expansion con TODOS sus objetos (09/12/2026).

Pedido del dueno: "en la guia astral quedo muy simple tirando a inutil, que muestre crafteos y esas cosas, como en
todas las demas categorias, todas las armaduras y esas cosas, eso asi pero ya en la primer pestana, si no entra todo
agregale paginas, como craftear brujula astral, los talismanes como se consiguen o craftean cada uno".

Cada sistema abre directo en una grilla con sus objetos reales (diseno clasico de la Guia, fondo general):
- arriba: tarjeta "Que es y como se usa" + boton "Abrir <sistema>";
- despues cada objeto con su modelo real y en la descripcion como se consigue / que hace;
- los que se fabrican (canas, carnadas, comidas, pociones, Brujula Astral, armaduras de caza, sets de clase...)
  abren su receta con los ingredientes en la grilla 3x3;
- si no entra en una pagina (35 objetos), Anterior / Siguiente recorren las paginas del mismo sistema.
Los datos salen de los mismos generadores que arman los plugins (pesca.py, cocina.py, accesorios.py, ...).
"""
import re

import guia_cofre as g
import guia_nuevo as N

INDICE = 'g_guia_exp'
POR_PAGINA = 35

VANILLA = {
    'IRON_INGOT': 'Lingote de hierro', 'STRING': 'Hilo', 'FISHING_ROD': 'Caña de pescar', 'COPPER_INGOT': 'Lingote de cobre',
    'GOLD_INGOT': 'Lingote de oro', 'DIAMOND': 'Diamante', 'NETHERITE_INGOT': 'Lingote de netherita', 'BLAZE_ROD': 'Vara de blaze',
    'ROTTEN_FLESH': 'Carne podrida', 'SPIDER_EYE': 'Ojo de araña', 'COD': 'Bacalao', 'GOLD_NUGGET': 'Pepita de oro',
    'WHEAT': 'Trigo', 'SUGAR': 'Azúcar', 'AMETHYST_SHARD': 'Fragmento de amatista', 'COMPASS': 'Brújula',
    'CAULDRON': 'Caldero', 'CAMPFIRE': 'Fogata', 'OAK_PLANKS': 'Tablones de roble', 'BREWING_STAND': 'Soporte para pociones',
}


def _txt(s):
    return re.sub(r'§', '&', str(s))


def lore(lines, width=40):
    return g.wrap([_txt(x) if _txt(x).startswith('&') else '&7' + _txt(x) for x in lines if x is not None], width)


def item(name, material='PAPER', model=None, lines=(), amount=1, glow=False, rgb=None):
    it = dict(material=material, name=_txt(name), lore=lore(lines))
    if model:
        it['model'] = model
    if amount and amount != 1:
        it['amount'] = max(1, min(64, int(amount)))
    if glow:
        it['glow'] = True
    if rgb:
        it['rgb'] = rgb
    return it


def van(mat, n=1, nombres=None):
    nom = (nombres or {}).get(mat) or VANILLA.get(mat) or mat.replace('_', ' ').capitalize()
    return item(f'&f{n}x {nom}', mat, amount=n)


def entry(it, key=None, receta=None, info=None, caption=None, cmds=None):
    """receta: lista de hasta 9 ingredientes (None = hueco) -> pagina de receta propia."""
    return dict(it=it, key=key, receta=receta, info=info or [], caption=caption, cmds=cmds)


def receta_page(name, caption, resultado, ingredientes, info, back, prev=None, next_=None):
    lines = [f"menu_title: {g.q(g.title(g.BG_CHARS['receta_stellarity'], caption))}", 'size: 54', 'items:']
    lines += g.yaml_item('resultado', g.OUTPUT, resultado)
    for n, (ing, slot) in enumerate(zip(ingredientes, g.INGREDIENTS)):
        if ing:
            lines += g.yaml_item(f'material{n}', slot, ing)
    card = dict(material='KNOWLEDGE_BOOK', model=g.INFO_MODEL, name='&6&lComo se consigue', lore=lore(info, 38))
    for k, slot in enumerate(g.FORGE):
        lines += g.yaml_item(f'metodo{k}', slot, card if slot == 40 else dict(name=card['name'], lore=card['lore'],
                                                                            model='astral:viajes/blank'))
    lines += g.nav_items({'back': [f'[openguimenu] {back}']}, name)
    return '\n'.join(lines) + '\n'


def emitir(sid, titulo, entries, back, sys_prev=None, sys_next=None):
    """sys_prev / sys_next: primera pagina del sistema anterior / siguiente (Anterior en la 1ra, Siguiente en la ultima)."""
    out = {}
    chunks = [entries[i:i + POR_PAGINA] for i in range(0, len(entries), POR_PAGINA)] or [[]]
    names = [f'{INDICE}_{sid}' if i == 0 else f'{INDICE}_{sid}_{i + 1}' for i in range(len(chunks))]
    recetas = []  # (did, entry, pagina)
    for i, chunk in enumerate(chunks):
        content = []
        for n, e in enumerate(chunk):
            it = dict(e['it'])
            if e['receta'] is not None:
                did = f'{INDICE}_d_{sid}_{e["key"] or f"{i}_{n}"}'
                it['lore'] = list(it.get('lore', [])) + ['', '&e» Clic para ver la receta']
                recetas.append((did, e, names[i]))
                content.append((it, ['[sound] UI_BUTTON_CLICK', f'[openguimenu] {did}']))
            elif e['cmds']:
                content.append((it, e['cmds']))
            else:
                content.append(it)
        cap = titulo if len(chunks) == 1 else f'{titulo} {i + 1}/{len(chunks)}'
        prev = names[i - 1] if i else sys_prev
        nxt = names[i + 1] if i < len(chunks) - 1 else sys_next
        out[names[i]] = N.pagina(names[i], cap, content, back, prev, nxt)
    for k, (did, e, pag) in enumerate(recetas):
        multi = len(recetas) > 1
        out[did] = receta_page(did, e['caption'] or re.sub(r'&.', '', e['it']['name'])[:24], dict(e['it']), e['receta'],
                               e['info'], pag, recetas[k - 1][0] if multi else None,
                               recetas[(k + 1) % len(recetas)][0] if multi else None)
    return out


def cabecera(sistema):
    """Tarjeta 'Que es y como se usa' + boton Abrir, con los textos de guia_expansion.SISTEMAS."""
    sid, titulo, _short, _after, _mat, _model, comando, que_es, como_consigue, como_usa = sistema
    info = item('&6&lQue es y como se usa', 'KNOWLEDGE_BOOK', 'astral:ui_r/que_es',
                list(que_es) + [''] + list(como_consigue) + [''] + list(como_usa))
    out = [entry(info)]
    if sid == 'clanes':
        for nm, mod, cmd, ls in [('&a&lCrear Clan', 'astral:ui_r/crear_clan', 'clan crear', ['Fundá tu clan (25.000$).']),
                                 ('&6&lMi Clan', 'astral:items_expansion/menu/clan_estandarte', 'clan menu',
                                  ['Banco, cofre, misiones y miembros.']),
                                 ('&b&lVer Clanes', 'astral:ui_r/ranking', 'clan lista', ['Lista y ranking semanal.'])]:
            out.append(entry(item(nm, 'PAPER', mod, ls + ['', '&e» Clic para abrir']),
                             cmds=['[sound] UI_BUTTON_CLICK', '[close]', f'[player] {cmd}<delay=3>']))
    else:
        out.append(entry(item('&a&lAbrir ' + titulo, 'PAPER', 'astral:ui_r/abrir_sistema',
                              ['Abre la ventana de este sistema ahora.', '', '&e» Clic para abrir'], glow=True),
                         cmds=['[sound] UI_BUTTON_CLICK', '[close]', f'[player] {comando}<delay=3>']))
    return out


def separador(nombre, lineas, model='astral:menu/icon_guia', material='KNOWLEDGE_BOOK'):
    return entry(item('&b&l' + nombre, material, model, lineas))


# ------------------------------------------------------------------ Sets de armadura

PIEZAS = ('helmet', 'chestplate', 'leggings', 'boots')
PIEZA_ES = {'helmet': 'Casco', 'chestplate': 'Pechera', 'leggings': 'Pantalones', 'boots': 'Botas'}


def _recetas_por_id(data):
    """id astral -> (rid, menu de la Guia que muestra su receta de Forja)."""
    menus = {}
    for key, d in data['dialogs'].items():
        rid = g.recipe_id(d)
        if rid:
            menus.setdefault(rid, g.menu_name(key))
    out = {}
    for rid, r in data['recetas'].items():
        cd = r['out'].get('components', {}).get('minecraft:custom_data', '')
        m = re.search(r'id:"([^"]+)"', cd)
        if m:
            out[m.group(1)] = (rid, menus.get(rid), r)
    return out


def sets(data):
    import sets_armadura as S
    por_id = _recetas_por_id(data)
    ents = []
    for key, (nombre, dos, cuatro) in S.SETS.items():
        tiers = sorted({int(m.group(1)) for i in por_id for m in [re.match(rf'{key}_(\d+)_helmet$', i)] if m})
        base = f'{key}_{tiers[0]}' if tiers else key
        rango = f'Tiers {tiers[0]} a {tiers[-1]}' if len(tiers) > 1 else ('Tier ' + str(tiers[0]) if tiers else 'Set especial')
        for pieza in PIEZAS:
            iid = f'{base}_{pieza}'
            if iid not in por_id:
                continue
            rid, menu, r = por_id[iid]
            it = g.stack_item(r['out'])
            it['lore'] = lore([f'&6Set {nombre} &8({rango})', '&e' + dos, '&e' + cuatro,
                               'Se forja en la Forja Astral, al lado de una Mesa de Herrería.',
                               'Las versiones de cada tier están en Guía → Armaduras.'])
            if menu:
                it['lore'] += ['', '&e» Clic para ver la receta de Forja']
                ents.append(entry(it, cmds=['[sound] UI_BUTTON_CLICK', f'[openguimenu] {menu}']))
            else:
                ents.append(entry(it))
    return ents


# ------------------------------------------------------------------ Armaduras especiales (E13)

def armaduras():
    import armaduras_nuevas_runtime as A
    c = A.config()
    ents = []
    for sk, s in c['sets'].items():
        den = s.get('denominator') or 0
        prob = f' (1/{den} por pieza)' if den else ''
        for pieza in PIEZAS:
            raw = c['items'][f'{sk}_{pieza}']
            stats = re.search(r'"text":"(Defensa: [^"]+)"', raw)
            ents.append(entry(item(f'&d{PIEZA_ES[pieza]} · {s["name"]}', f'LEATHER_{pieza.upper()}', f'astral:{sk}_{pieza}', [
                stats.group(1) if stats else None, 'Se adapta a tu tier (90%). Requiere Combate 4.',
                '', '&6Dónde sale: &f' + s['origin'] + prob, '&e' + s['two'], '&e' + s['four'],
                'No se forja: cae jugando (ver arriba).'])))
    return ents


# ------------------------------------------------------------------ Cocina y Alquimia

def cocina():
    import cocina as C
    c = C.config()
    nombres = dict(c['ingredients'])
    nombres.update({k.upper(): v for k, v in c['ingredients'].items()})
    lab = c['labels']
    ents = []
    for sid_, nombre, centro, base, metal, txt in [
            ('olla', 'Olla de Cocina', 'CAULDRON', 'CAMPFIRE', 'IRON_INGOT', 'Colocala en el suelo y hacé clic derecho para cocinar.'),
            ('alquimia', 'Mesa de Alquimia', 'BREWING_STAND', 'AMETHYST_SHARD', 'COPPER_INGOT', 'Colocala y hacé clic derecho para preparar pociones.')]:
        res = item('&6&l' + nombre, 'PAPER', f'astral:e6/{sid_}', [txt], glow=True)
        grid = [None, van(metal), None, van(metal), van(centro), van(metal), van('OAK_PLANKS'), van(base), van('OAK_PLANKS')]
        ents.append(entry(res, sid_, grid, ['Mesa de crafteo normal (3x3).', txt], nombre))
    for rid, r in c['recipes'].items():
        bon = []
        for k, v in r['bonuses'].items():
            if k in ('breathing', 'vision'):
                bon.append('&a' + lab.get(k, k))
            elif k == 'regen':
                bon.append(f'&a+{v:g}% {lab.get(k, k)}')
            else:
                bon.append(f'&a+{v:g}% {lab.get(k, k)}')
        estacion = 'Olla de Cocina' if r['station'] == 'olla' else 'Mesa de Alquimia'
        mins = r['seconds'] // 60
        col = nombres.get(r['collection'], r['collection'])
        res = item(('&6' if r['station'] == 'olla' else '&d') + r['name'], 'PAPER', f'astral:e6/{rid}',
                   bon + [f'Dura {mins} min.', f'Se prepara en la {estacion}.', f'Requiere Colección {col} Nv {r["level"]}.'])
        ings = [van(m, n, nombres) for m, n in r['ingredients'].items()]
        ents.append(entry(res, rid, ings, [f'{estacion}: clic derecho y elegí la receta.',
                                           f'Necesitás Colección {col} nivel {r["level"]}.',
                                           'Los ingredientes se sacan de tu inventario.'], r['name']))
    return ents


# ------------------------------------------------------------------ Accesorios y talismanes

RARO_TXT = {'estrella': 'zombis 1/1000', 'cripta': 'esqueletos 1/1500 · Momia 1/1000 (Anillo)', 'colmena': 'arañas 1/1000',
            'vacio': 'endermans 1/2500', 'brasas': 'blazes 1/1500',
            'perla': 'guardianes 1/2000 · Guardián anciano 1/500 (Anillo)', 'dragon': 'Wither 1/5000 · Dragón 1/10000 (Reliquia)'}
COLECCION_NOMBRE = {'oak': 'Roble', 'iron': 'Hierro', 'amethyst': 'Amatista', 'wheat': 'Trigo', 'cod': 'Bacalao',
                    'vanilla_zombie': 'Zombi (Bestiario)'}
STAT = {'health': 'Vida', 'defense': 'Defensa', 'mana': 'Maná', 'fortune': 'Fortuna minera', 'fishing': 'Velocidad de pesca',
        'luck': 'Suerte mágica', 'vs_arthropod': 'Daño a artrópodos', 'damage': 'Daño', 'vs_nether': 'Daño en el Nether',
        'speed': 'Velocidad', 'vs_undead': 'Daño a no-muertos'}
RAREZA = {'comun': '&fComún', 'raro': '&9Raro', 'epico': '&5Épico', 'legendario': '&6Legendario', 'mitico': '&dMítico'}


def como_consigue(a):
    src = a['source']
    if ':' not in src:
        return f'Colección {COLECCION_NOMBRE.get(src, src)} Nv {[0, 3, 6, 10][a["stage"]]} → reclamalo gratis en el Catálogo (1 vez).'
    kind, k = src.split(':', 1)
    return {'caza': 'Botín de los contratos de caza ' + {'colmena': 'Colmena', 'eclipse': 'Eclipse', 'brasas': 'Brasas'}.get(k, 'Coloso Vacío') + ' (Gremio).',
            'pesca': 'Pesca: hitos de criaturas marinas y canje de trofeo de oro.',
            'raro': 'Al matar al Dragón del End (todos los que estén cerca).',
            'mazmorra': 'Al vencer a la Momia de la Tumba (mazmorra).',
            'exploracion': 'Cronista: premios de 10/20/30/40 páginas y cofres de ruinas.'}.get(kind, src)


def brujula_entry(sid):
    res = item('&d&lBrújula Astral', 'CARROT_ON_A_STICK', 'astral:e7/brujula_astral', [
        'Herramienta de exploración (no pega).', '&eClic derecho: &7marca el secreto o la ruina más cercana.',
        '&eAgachado + clic derecho: &73 secretos cercanos.', 'Apunta a las ruinas del Cronista sin resolver.'], glow=True)
    grid = [None, van('DIAMOND'), None, van('AMETHYST_SHARD'), van('COMPASS'), van('AMETHYST_SHARD'), None, van('GOLD_INGOT'), None]
    return entry(res, 'brujula', grid, ['Mesa de crafteo normal (3x3).', '1 Diamante arriba, Brújula al centro,',
                                        '2 Fragmentos de amatista a los costados', 'y 1 Lingote de oro abajo.',
                                        'Crafteala de a una (sin Shift).'], 'Brujula Astral')


def accesorios():
    import accesorios as A
    c = A.config()
    ents = [brujula_entry('accesorios'),
            separador('Como mejorar un accesorio', ['Juntá 3 copias iguales de la etapa I para hacer la II,',
                                                    'y 3 de la II para hacer la III.', 'Menú Astral → Accesorios → Mejorar.',
                                                    'Solo cuenta el mejor de cada línea en tu Bolsa.'], 'astral:ui_r/mejorar', 'PAPER')]
    items = c['items']
    for iid, a in items.items():
        bon = ', '.join(f'+{v:g}% {STAT.get(k, k)}' for k, v in a['bonuses'].items())
        lineas = [f'{RAREZA.get(a["rarity"], a["rarity"])} &8· &7Poder Mágico {a["power"]}', '&a' + bon,
                  '', '&6Cómo se consigue: &f' + como_consigue(a)]
        raro = RARO_TXT.get(a['line'])
        if raro:
            lineas.append('&dDrop raro: &f' + raro)
        it = item('&d' + a['name'], 'PAPER', f'astral:e7/{iid}', lineas)
        if a['stage'] > 1:
            prev = f'{a["line"]}_{a["stage"] - 1}'
            p = items.get(prev)
            ing = item('&d' + (p['name'] if p else prev), 'PAPER', f'astral:e7/{prev}')
            ents.append(entry(it, iid, [ing, ing, ing], [
                'Menú Astral → Accesorios → Mejorar.', f'Combiná 3 × {p["name"] if p else prev}.',
                'También: ' + como_consigue(a)], a['name']))
        else:
            ents.append(entry(it))
    return ents


# ------------------------------------------------------------------ Arbol minero

RAMA_ICONO = {'Velocidad': 'GOLDEN_PICKAXE', 'Fortuna': 'EMERALD', 'Taladros': 'PISTON', 'Plata': 'GOLD_INGOT',
              'Polvo': 'GLOWSTONE_DUST', 'Reserva': 'CHEST', 'Activas': 'NETHER_STAR'}


def arbol():
    import arbol_minero as A
    c = A.config()
    ents = [separador('Corazon Astral', ['Sube con los minerales que picás y tu XP de Minería (cuenta lo que ya picaste).',
                                         'Cada nivel da 3 puntos para el árbol. No se pierden al renacer.',
                                         'Picar en Survival, Nether, End y Minas Astrales suma.'], 'astral:ui_r/corazon', 'PAPER')]
    for nid, n in c['nodes'].items():
        padre = c['nodes'].get(n['parent'], {}).get('name') if n['parent'] else None
        ents.append(entry(item(f'&e{n["name"]}', RAMA_ICONO.get(n['branch'], 'STONE'), None, [
            f'&6Rama: &f{n["branch"]}', '&a' + n['effect'], f'Rangos: {n["max"]} · se abre con Corazón Nv {n["unlock"]}',
            f'Antes necesitás: {padre}' if padre else None,
            'Habilidad activa: clic derecho en el árbol para elegirla.' if n['branch'] == 'Activas' else None])))
    return ents


# ------------------------------------------------------------------ Pesca

def pesca():
    import pesca as P
    c = P.config()
    items = c['items']
    nombres = {}
    for k, v in items.items():
        nombres['e5_' + k] = v['name']

    def ing(k, n):
        if k.startswith('e5_'):
            iid = k[3:]
            v = items.get(iid, {})
            return item(f'&b{n}x {v.get("name", iid)}', v.get('material', 'PAPER'), v.get('model'), amount=n)
        return van(k, n)

    creador = {cr['drop']: cr for cr in c['creatures'].values()}
    ents = []
    for rid, rec in c['recipes'].items():
        if rid in items:
            v = items[rid]
            res = item('&b&l' + v['name'], v['material'], v['model'], v.get('lore', []))
        else:
            nombre = 'Arpón Abisal' if rid == 'arpon_abisal' else 'Caña de Batalla'
            res = item('&d&l' + nombre, 'TRIDENT' if rid == 'arpon_abisal' else 'FISHING_ROD', f'astral:e7/{rid}',
                       ['Arma especial de Pesca Astral.'])
        ings = [ing(k, n) for k, n in rec.items()]
        ents.append(entry(res, rid, ings, ['Menú Astral → Pesca → Fabricar.', 'Elegí la categoría y tocá Fabricar.',
                                           'Los materiales se sacan de tu inventario.'], re.sub(r'&.', '', res['name'])[:24]))
    for iid in c['ingredients']:
        v = items.get(iid)
        if not v or iid.startswith('calidad_'):
            continue
        cr = creador.get(iid)
        precio = c['sell-prices']['materials'].get(iid)
        ents.append(entry(item('&3' + v['name'], v['material'], v['model'], list(v.get('lore', [])) + [
            f'&6Sale de: &f{cr["name"]} &8({cr["rarity"]})' if cr else None,
            f'&6Se vende a: &f{precio:,}$'.replace(',', '.') if precio else None])))
    zonas = {}
    for z, lst in c['fish-tables'].items():
        for f in lst:
            zonas.setdefault(f, []).append({'survival': 'ríos del Survival', 'oceano': 'Océano Astral', 'lava': 'lava del Nether'}[z])
    for fid, v in c['fish'].items():
        ents.append(entry(item('&e' + v['name'], v['material'], v['model'], list(v.get('lore', [])) + [
            '&6Dónde: &f' + ', '.join(zonas.get(fid, [])), 'Calidad Bronce / Plata / Oro / Diamante al pescarlo.'])))
    return ents


# ------------------------------------------------------------------ Colecciones y Bestiario

CAT_NOMBRE = {'mineria': 'Minería', 'bosque': 'Bosque', 'cultivos': 'Cultivos', 'pesca': 'Pesca', 'caceria': 'Cacería'}


def colecciones():
    import colecciones as K
    import accesorios as A
    import cocina as C
    cols = K.catalog()[0]
    desbloquea = {}
    for iid, a in A.config()['items'].items():
        if ':' not in a['source']:
            desbloquea.setdefault(a['source'], []).append(f'Nv {[0, 3, 6, 10][a["stage"]]}: {a["name"]}')
    for rid, r in C.config()['recipes'].items():
        desbloquea.setdefault(r['collection'], []).append(f'Nv {r["level"]}: receta {r["name"]}')
    desbloquea.setdefault('iron', []).append('Nv 3/5/7/10: piezas del set Gólem de Hierro')
    ents = [separador('Como suben', ['Suben solas jugando: picar, talar, cosechar, pescar y cazar.',
                                     'Cuenta lo que ya hiciste antes (retroactivo).',
                                     'Cada nivel da plata; al máximo ganás el título «Coleccionista de ...».',
                                     'El Bestiario (mobs hostiles) da hasta +15% daño y defensa contra ese mob.'])]
    for cid, col in cols.items():
        mats = col.get('materials') or []
        mat, model = (mats[0] if mats else 'PAPER'), None
        if not mats and cid.startswith('astral_'):  # materiales Astral (Caceria): su modelo propio
            base = cid[len('astral_'):]
            model = {'fragmento_estelar': 'astral:vacio/fragmento_estelar',
                     'nucleo_meteorito': 'astral:vacio/nucleo_meteorito'}.get(base, f'astral:{base}')
        if mat.endswith('_ORE') and mat.startswith('DEEPSLATE_'):
            mat = mat[len('DEEPSLATE_'):]
        th = col['thresholds']
        lineas = [f'&6Categoría: &f{CAT_NOMBRE.get(col["category"], col["category"])}',
                  'Niveles: ' + ' · '.join(f'{x:,}'.replace(',', '.') for x in th[:5]),
                  '… ' + ' · '.join(f'{x:,}'.replace(',', '.') for x in th[5:]) if len(th) > 5 else None]
        extra = desbloquea.get(cid)
        if extra:
            lineas += ['', '&aDesbloquea:'] + ['&f' + x for x in extra[:5]]
        ents.append(entry(item('&a' + col['name'], mat, model, lineas)))
    return ents


# ------------------------------------------------------------------ Gremio de Cazadores

def cazas():
    import cazas as Z
    c = Z.config()
    ents = []
    niveles = c['levels']
    for k, h in c['hunts'].items():
        mundo = {'world': 'Survival', 'world_nether': 'Nether', 'world_the_end': 'End'}.get(h['worlds'][0], h['worlds'][0])
        objetivos = ', '.join(t.lower().replace('_', ' ') for t in h['targets'])
        ents.append(entry(item('&6&l' + h['name'], 'PAPER', f'astral:items_expansion/{h["rare"]}', [
            f'Contrato de caza en el {mundo}: matá {objetivos}', 'y después invocá y vencé al jefe.',
            '&6Niveles:'] + [f'&f{n}: &6{v["price"]:,}$ &7· {v["kills"]} bajas · Cazador {v["hunter"]} · Tier {v["tier"]}'.replace(',', '.')
                              for n, v in niveles.items()] + [
            '&e' + h['two'], '&e' + h['four']])))
        mat = item(f'&f{h["material-name"]}', 'PAPER', f'astral:items_expansion/{h["material"]}',
                   [f'Cae del {h["name"]} al ganar el contrato.', 'Se usa para forjar su set (32 por pieza).'])
        ents.append(entry(mat))
        for pieza in PIEZAS:
            raw = c['armor'][k][pieza]
            model = re.search(r'item_model="([^"]+)"', raw)
            nombre = re.search(r'custom_name=\{"text":"([^"]+)"', raw)
            res = item('&d' + (nombre.group(1) if nombre else f'{PIEZA_ES[pieza]} de {h["set-name"]}'),
                       f'LEATHER_{pieza.upper()}', model.group(1) if model else None,
                       [f'Set {h["set-name"]}: ' + h['two'], h['four'], 'Se adapta a tu tier.'])
            ents.append(entry(res, f'{k}_{pieza}', [dict(mat, name=f'&f32x {h["material-name"]}', amount=32, lore=[])],
                              ['Gremio de Cazadores → Contrato → Forjar armadura.', f'Cada pieza cuesta 32 {h["material-name"]}.'],
                              re.sub(r'&.', '', res['name'])[:24]))
        ents.append(entry(item('&5' + h['weapon-name'], 'PAPER', f'astral:e7/{h["weapon"]}', [
            'Arma rara del contrato.', 'Sale en el botín al ganar: 5% + 1% por nivel del contrato.'])))
        ents.append(entry(item('&d' + h['rare-name'], 'PAPER', f'astral:items_expansion/{h["rare"]}', [
            'Material legendario del jefe: 0,1% por nivel del contrato.'])))
    return ents


# ------------------------------------------------------------------ Mazmorras de la Semana

def mazmods():
    import mazmods as M
    c = M.config()
    desc = {'botin_doble': ('Raros x2', 'Doble chance de objetos raros.'),
            'curacion_matar': ('Curación al matar', 'Cada mob que matás te cura 3% de tu vida.'),
            'prisa': ('Prisa', 'Pegás y picás más rápido.'),
            'explosivos': ('Explosivos', 'Los mobs explotan al morir: alejate de la marca.'),
            'sangrientos': ('Sangrientos', 'Los mobs dejan un charco que daña 5 s.'),
            'enjambre': ('Enjambre', '30% más mobs, pero con 20% menos de vida.'),
            'escudados': ('Escudados', 'Los mobs casi no reciben daño hasta 3 golpes seguidos.'),
            'tormenta': ('Tormenta', 'Cada 10 s cae una marca donde estás: movete.'),
            'furia_jefe': ('Furia del Jefe', 'El jefe corre 25% más rápido.')}
    ents = []
    for k in ('botin_doble', 'curacion_matar', 'prisa'):
        ents.append(entry(item(f'&a&lBendición: {desc[k][0]}', 'PAPER', f'astral:items_expansion/menu/mod_{k}',
                               [desc[k][1], 'Ayuda: una por semana en todas las mazmorras (salvo Infinita).'])))
    for k in ('explosivos', 'sangrientos', 'enjambre', 'escudados', 'tormenta', 'furia_jefe'):
        ents.append(entry(item(f'&c&lAfijo: {desc[k][0]}', 'PAPER', f'astral:items_expansion/menu/mod_{k}',
                               [desc[k][1], 'Desafío: uno por semana, cambia los lunes 05:00.'])))
    for nota, pts, model in [('S+', '95 o más', 'nota_s_plus'), ('S', '85 a 94', 'nota_s'), ('A', '70 a 84', 'nota_a'),
                             ('B', '50 a 69', 'nota_b'), ('C', 'menos de 50', 'nota_c')]:
        ents.append(entry(item(f'&e&lNota {nota}', 'PAPER', f'astral:items_expansion/menu/{model}', [
            f'Puntaje: {pts}.', 'Base 70 + 8 por secreto (hasta 3) + mobs.',
            'Restan: tardar más que el tiempo objetivo, caídas y daño recibido.'])))
    premios = c['rewards']
    for pos in ('1', '2', '3'):
        plata = next((x.split()[-1] for x in premios[pos] if x.startswith('eco give')), '0')
        ents.append(entry(item(f'&6&lPremio semanal #{pos}', 'GOLD_BLOCK' if pos == '1' else 'GOLD_INGOT', None, [
            f'&6{int(plata):,}$'.replace(',', '.'), f'+ {sum(1 for x in premios[pos] if "crates" in x)} cajas y materiales.',
            'Para el mejor puntaje de cada mazmorra en la semana.'])))
    for dk, d in c['dungeons'].items():
        ents.append(entry(item('&b' + d['name'], 'PAPER', 'astral:ui_r/secretos', [
            f'Tiempo objetivo: {d["target"] // 60} min.', f'Secretos: {len(d.get("secrets", {}))} · Acertijos: {len(d.get("puzzles", {}))}',
            'Pistas: palancas escondidas, paredes falsas y cofres de parkour.'])))
    return ents


# ------------------------------------------------------------------ Clanes

def clanes():
    import clanes as K
    c = K.config()
    f = lambda n: f'{int(n):,}$'.replace(',', '.')
    return [
        entry(item('&6&lCrear un clan', 'PAPER', 'astral:items_expansion/menu/clan_estandarte', [
            f'Cuesta {f(c["creation-cost"])}.', 'Elegís nombre y etiqueta desde la ventana (sin comandos).'])),
        entry(item('&6&lBanco del clan', 'PAPER', 'astral:items_expansion/menu/clan_banco', [
            'Plata compartida: depositar, retirar (líder/oficiales) y registro.'])),
        entry(item('&6&lCofre del clan', 'PAPER', 'astral:items_expansion/menu/clan_cofre', [
            'Cofre compartido que crece con el nivel del clan.'])),
        entry(item('&6&lMisiones semanales', 'PAPER', 'astral:items_expansion/menu/clan_misiones', [
            f'Cada misión da {f(c["mission-prize"])} al banco y XP de clan.', 'Se renuevan cada semana.'])),
        entry(item('&6&lNivel del clan (1 a 20)', 'PAPER', 'astral:items_expansion/menu/clan_nivel', [
            'Los miembros suman XP jugando.', 'Más nivel: más cupo, cofre más grande y bonus de plata.'])),
        entry(item('&6&lRanking semanal', 'PAPER', 'astral:items_expansion/menu/clan_ranking', [
            f'El mejor clan de la semana gana {f(c["weekly-prize"])} para su banco.'])),
    ]


# ------------------------------------------------------------------ Cronista y ruinas

def lore_cronista():
    import lore_exploracion as L
    c = L.config()
    misiones = [('1 · Tinta dispersa', 'Juntá 3 páginas perdidas (atriles del Survival).', '500.000$ + 2 Gemas Lumínicas + 1 Cristal Refinado'),
                ('2 · La voz de las piedras', 'Resolvé el acertijo de 1 ruina.', '1.000.000$ + 1 Alma Corrupta + 2 Cristales Refinados'),
                ('3 · Metal con memoria', 'Hablá con el Herrero (Forja) del lobby.', '1.500.000$ + 1 Chispa Astral + 2 Fragmentos del Ocaso'),
                ('4 · El primer Guardián', 'Vencé al Eco del primer Guardián (fuera del lobby).', '3.000.000$ + 2 Chispas + 1 Llave de Armas'),
                ('5 · La página que sigue', 'Elegí el destino de la página original.', '5.000.000$ + 3 Chispas + 2 Llaves de Armas + 1 Llave de Monturas')]
    zonas = {}
    for p in c['pages'].values():
        zonas[p['zona']] = zonas.get(p['zona'], 0) + 1
    zn = {'lobby': 'Refugio (lobby)', 'world': 'Survival', 'world_nether': 'Nether', 'world_the_end': 'End'}
    ents = [entry(item('&e&lLibro del Cronista', 'PAPER', 'astral:items_expansion/libro_cronista', [
                '40 páginas perdidas con la historia nueva.', 'Clic derecho en un atril del Cronista para leer y guardar la página.',
                '&6Dónde hay páginas:'] + [f'&f{zn.get(z, z)}: {n}' for z, n in zonas.items()])),
            brujula_entry('lore'),
            entry(item('&e&lPáginas perdidas', 'PAPER', 'astral:items_expansion/pagina_cronista', [
                'Cada página faltante del Libro dice su pista y la zona aproximada.',
                '&6Premios: &f10 / 20 / 30 páginas: Talismán, Anillo y Reliquia del Cronista.',
                '&f40 páginas: premio legendario. Además 10/20/30/40 dan piezas Reliquia Antigua.']))]
    for nom, obj, prem in misiones:
        ents.append(entry(item('&6&lMisión ' + nom, 'PAPER', 'astral:ui_r/mision', [obj, '&6Premio: &f' + prem])))
    for rk, r in c['ruins'].items():
        ents.append(entry(item('&b&lRuina: ' + r['name'], 'PAPER', 'astral:items_expansion/menu/lore_atlas', [
            '&6Acertijo: &f' + r['hint'], 'El Atlas te da la zona aproximada (1 gratis + 1 cada 5 páginas).',
            'Al resolverla se abre su cofre: 1/8 de pieza Reliquia Antigua y premios.'])))
    return ents


BUILDERS = {'sets': None, 'armaduras': armaduras, 'cocina': cocina, 'accesorios': accesorios, 'arbol': arbol,
            'pesca': pesca, 'colecciones': colecciones, 'cazas': cazas, 'mazmods': mazmods, 'clanes': clanes,
            'lore': lore_cronista}


def paginas(sistema, data, back, sys_prev=None, sys_next=None):
    sid, titulo = sistema[0], sistema[1]
    cuerpo = sets(data) if sid == 'sets' else BUILDERS[sid]()
    return emitir(sid, titulo, cabecera(sistema) + cuerpo, back, sys_prev, sys_next)
