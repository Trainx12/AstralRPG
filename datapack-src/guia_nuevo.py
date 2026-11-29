# -*- coding: utf-8 -*-
"""Guia Astral, 28/11/2026 (pedido del dueno): indice nuevo y secciones nuevas, con el diseno de la Guia.

- Indice nuevo: "Mochilas" (con la de Ender) ocupa el lugar de "Terrenos"; Terrenos pasa a la 3ra pagina junto a
  "Gemas" (las 7 gemas, sus calidades, las Cavernas de Cristal y el Vacio Estelar con todos sus objetos) y
  "Novedades" (Nucleo de Venta Automatica, Alas del Vacio y Nucleo del Vacio).
- Materiales: pagina de los materiales Tier 6-10 (aunque todavia no se usen) y boton "Donde se consiguen" tambien
  dentro de las paginas de materiales.

REGLA DEL DUENO: mientras PUBLICO sea False, el indice nuevo y lo nuevo se ven SOLO para ByTrainx (los demas siguen
con el indice de siempre). Para abrirlo a todos: PUBLICO = True, regenerar menus y pack (los fondos del indice cambian).
"""
import cavernas as C
import economia as E
import gemas as G
import guia_cofre as g
import items_t6_10 as T
import vacio as V

PUBLICO = True
DUENO = 'ByTrainx'
MENU_NUEVO = 'guia_astral_n'                      # guia_astral_n, guia_astral_n_2, guia_astral_n_3
PAGE_CHARS = [g.bg_chars(9 + n) for n in range(3)]  # 0xE320..: libres en el pack FINAL (revisado 28/11)

GEMAS = 'g_guia_gemas'
CAVERNAS = 'g_guia_gemas_cavernas'
VACIO = 'g_guia_gemas_vacio'
NOVEDADES = 'g_guia_novedades'
MAT_ALTOS = 'g_guia_materiales_t6'
PRIVADOS = {GEMAS, CAVERNAS, VACIO, NOVEDADES, MAT_ALTOS} | {f'g_guia_gema_{t}' for t in G.TIPOS} | {
    'g_guia_novedad_autoventa', 'g_guia_novedad_alas'}


def sin_color(s):
    return g.re.sub(r'&(#[0-9a-fA-F]{6}|[0-9a-fk-or])', '', s)


def solo_dueno_ver(nave=False):
    """view_requirement (YAML ya indentado para un item) que muestra el item solo al dueno."""
    if PUBLICO and not (nave and NAVE_PRIVADA):
        return []
    return ['    view_requirement:', '      requirements:', '        dueno:', '          type: string equals',
            "          input: '%player_name%'", f"          output: '{DUENO}'"]


# 29/11: interruptor por si la parte de la Nave hay que ocultarla en la Guia publica (el dueno: los premios van abiertos; el evento sigue cerrado).
NAVE_PRIVADA = False


def solo_dueno_abrir(fallback, nave=False):
    if PUBLICO and not (nave and NAVE_PRIVADA):
        return []
    return ['open_requirement:', '  requirements:', '    dueno:', '      type: string equals',
            "      input: '%player_name%'", f"      output: '{DUENO}'", '  deny_commands:',
            f"  - '[openguimenu] {fallback}'"]


# ---------------------------------------------------------------- indice nuevo

def _icono(model, material='minecraft:paper'):
    return {'id': material, 'components': {'minecraft:item_model': model}}


def entradas(data):
    out = []
    terrenos = None
    for e in g.entries(data):
        if e['command'].endswith('g_atlas_seccion_proteccion'):
            terrenos = e
            out.append(dict(caption='Mochilas', short='Mochilas', command=f'[openguimenu] {g.MOCHILAS_MENU}',
                            icon=_icono('astral:mochila_ender', 'minecraft:player_head')))
        else:
            out.append(e)
    out.append(dict(terrenos, caption='Terrenos', short='Terrenos'))
    out.append(dict(caption='Gemas y sus mundos', short='Gemas', command=f'[openguimenu] {GEMAS}',
                    icon=_icono('astral:gemas/rubi_5')))
    out.append(dict(caption='Novedades', short='Novedades', command=f'[openguimenu] {NOVEDADES}',
                    icon=_icono('astral:autoventa')))
    return out


def grupos(data):
    return g.pages(entradas(data))


def menu_id(page):
    base = g.MENU if PUBLICO else MENU_NUEVO
    return base if page == 0 else f'{base}_{page + 1}'


def indice(data):
    """Menus del indice nuevo. Con PUBLICO=False tambien redirige al dueno desde el indice de siempre."""
    groups = grupos(data)
    if len(groups) > len(PAGE_CHARS):
        raise ValueError('Mas paginas del indice nuevo que fondos reservados')
    out = {}
    for page, chunk in enumerate(groups):
        mid = menu_id(page)
        lines = [f'menu_title: {g.q(g.title(PAGE_CHARS[page]))}', 'size: 54']
        if PUBLICO and page == 0:
            lines += [f'open_command: {g.COMMAND}', 'register_command: true']
        lines += solo_dueno_abrir(g.MENU)
        lines.append('items:')
        for n, entry in enumerate(chunk):
            cmds = ['[sound] UI_BUTTON_CLICK', entry['command']]
            icon = g.stack_item(entry['icon'])
            icon.update(name='&b' + entry['caption'], lore=['&7Clic para abrir'])
            dest = entry['command'].split('[openguimenu] ', 1)[-1].strip()
            if entry['command'].startswith('[openguimenu] ') and (page > 0 or dest in PRIVADOS):
                g.PAGINA_DE.setdefault(dest, mid)
            for k, slot in enumerate(g.button_slots(n)):
                it = icon if k == 0 else dict(name=icon['name'], lore=icon['lore'], model='astral:viajes/blank')
                lines += g.yaml_item(f'b{n}_{k}', slot, it, cmds)
        if page > 0:
            lines += g.yaml_item('anterior', 45, dict(name='&ePagina anterior', model='astral:viajes/blank'),
                                 ['[sound] UI_BUTTON_CLICK', f'[openguimenu] {menu_id(page - 1)}'])
        if page < len(groups) - 1:
            lines += g.yaml_item('siguiente', 53, dict(name='&eSiguiente pagina', model='astral:viajes/blank'),
                                 ['[sound] UI_BUTTON_CLICK', f'[openguimenu] {menu_id(page + 1)}'])
        for k, slot in enumerate((48, 49, 50)):
            lines += g.yaml_item(f'cerrar_{k}', slot, dict(name='&cCerrar', model='astral:viajes/blank'), ['[close]'])
        out[mid] = '\n'.join(lines) + '\n'
    return out


def redirigir_dueno(body):
    """Indice de siempre (guia_astral): el dueno salta al indice nuevo."""
    if PUBLICO:
        return body
    req = ['open_requirement:', '  requirements:', '    no_dueno:', '      type: \'!string equals\'',
           "      input: '%player_name%'", f"      output: '{DUENO}'", '  deny_commands:',
           f"  - '[openguimenu] {MENU_NUEVO}'"]
    head, sep, rest = body.partition('items:\n')
    return head + '\n'.join(req) + '\n' + sep + rest


def assets(files, providers):
    for page, chunk in enumerate(grupos(g.load())):
        g.tiles(g.index_panel(chunk, page, len(grupos(g.load()))), PAGE_CHARS[page], f'nueva{page}', files, providers)


# ---------------------------------------------------------------- ventanas

def card(name, lines, material='KNOWLEDGE_BOOK', model=g.INFO_MODEL):
    return dict(material=material, model=model, name='&6&l' + name, lore=g.wrap(['&7' + x for x in lines], 40))


def item(name, model, lines, material='PAPER', glow=False):
    it = dict(material=material, name=name, lore=g.wrap(['&7' + x if not x.startswith('&') else x for x in lines], 40))
    if model:
        it['model'] = model
    if glow:
        it['glow'] = True
    return it


def boton(it, dest):
    it = dict(it)
    it['lore'] = it.get('lore', []) + ['', '&e» Clic para abrir']
    return (it, ['[sound] UI_BUTTON_CLICK', f'[openguimenu] {dest}'])


def pagina(name, caption, content, back, prev=None, next_=None, fallback=None):
    lines = [f"menu_title: {g.q(g.title(g.BG_CHARS['general'], caption))}", 'size: 54']
    lines += solo_dueno_abrir(fallback or g.MENU)
    lines.append('items:')
    slots = g.content_slots(len(content), False)
    if len(slots) < len(content):
        raise ValueError(f'{name}: {len(content)} cosas no entran')
    for n, (entry, slot) in enumerate(zip(content, slots)):
        it, cmds = entry if isinstance(entry, tuple) else (entry, ())
        lines += g.yaml_item(f'c{n}', slot, it, cmds) + (solo_dueno_ver(True) if it.get('nave') else [])
    nav = {'back': [f'[openguimenu] {back}']}
    if prev:
        nav['prev'] = [f'[openguimenu] {prev}']
    if next_:
        nav['next'] = [f'[openguimenu] {next_}']
    lines += g.nav_items(nav, name)
    return '\n'.join(lines) + '\n'


# 29/11/2026: recetas de Forja abiertas (build.py las agrega AL FINAL de RECIPES: 367 y 368; test_guia_nuevo_forja lo verifica).
RID_FORJA = {'g_guia_novedad_autoventa': 367, 'g_guia_novedad_alas': 368}


def receta(name, caption, resultado, ingredientes, info, back, nave=False, rid=None):
    """Plantilla de receta de la Guia. Con rid: fondo FORJAR y boton Forjar real; sin rid: cinta METODO."""
    fondo = g.BG_CHARS['receta' if rid else 'receta_stellarity']
    lines = [f"menu_title: {g.q(g.title(fondo, caption))}", 'size: 54']
    lines += solo_dueno_abrir(g.MENU, nave)
    lines.append('items:')
    lines += g.yaml_item('resultado', g.OUTPUT, resultado)
    for n, (it, slot) in enumerate(zip(ingredientes, g.INGREDIENTS)):
        lines += g.yaml_item(f'material{n}', slot, it)
    tip = ['&7Sacas los materiales de tu inventario.', '&7Tenes que estar al lado de una', '&7Mesa de Herreria.']
    for k, slot in enumerate(g.FORGE):
        if rid:
            lines += g.yaml_item(f'forjar{k}', slot, dict(name='&6&lForjar', lore=tip, model='astral:viajes/blank'),
                                 ['[sound] UI_BUTTON_CLICK', '[close]', f'[player] trigger astral.forja set {rid}'])
        else:
            lines += g.yaml_item(f'metodo{k}', slot, info if slot == 40 else dict(name=' ', model='astral:viajes/blank'))
    lines += g.nav_items({'back': [f'[openguimenu] {back}']}, name)
    return '\n'.join(lines) + '\n'

def _stacks(data):
    """id astral -> stack de la Guia (de las recetas capturadas)."""
    out = {}
    for r in data['recetas'].values():
        for st in [r['out']] + [i['stack'] for i in r['ings'] if 'stack' in i]:
            cd = st.get('components', {}).get('minecraft:custom_data', '')
            if 'id:"' in cd:
                out.setdefault(cd.split('id:"', 1)[1].split('"', 1)[0], st)
    return out


VANILLA = {'netherite_block': 'Bloque de netherite', 'diamond_block': 'Bloque de diamante',
           'emerald_block': 'Bloque de esmeralda', 'ender_eye': 'Ojo de ender', 'elytra': 'Elitras',
           'phantom_membrane': 'Membrana de phantom', 'shulker_shell': 'Caparazon de shulker'}


def ingrediente(stacks, kind, iid, n):
    if kind == 'c' and iid in stacks:
        it = g.stack_item(stacks[iid])
        it['lore'] = []
    elif kind == 'c':
        nombres = {'nucleo_vacio': ('Nucleo del Vacio', 'ECHO_SHARD')}
        nombre, mat = nombres.get(iid, (iid.replace('_', ' ').title(), 'PAPER'))
        it = dict(material=mat, name='&d' + nombre)
    else:
        mat = iid.split(':')[-1]
        it = dict(material=mat.upper(), name='&f' + VANILLA.get(mat, mat.replace('_', ' ').capitalize()))
    it['amount'] = max(1, min(64, n))
    it['name'] = f'&f{n}x ' + g.re.sub(r'^(&(#[0-9a-fA-F]{6}|[0-9a-fk-or]))+', '', it['name'])
    return it


# ---------------------------------------------------------------- gemas

CALIDAD_COLOR = {1: '&7', 2: '&a', 3: '&9', 4: '&d', 5: '&b'}


def gema_item(tipo, q, extra=()):
    n, _, _, color = G.TIPOS[tipo]
    lore = [f'&7En arma: {G.texto_efectos("arma", tipo, q)}',
            f'&7En armadura (cada pieza): {G.texto_efectos("armadura", tipo, q)}',
            f'&8Calidad {CALIDAD_COLOR[q]}{G.CALIDAD_NOMBRE[q]}'] + list(extra)
    return item(color + G.nombre(tipo, q), f'astral:gemas/{tipo}_{q}', lore)


def zona_de(tipo):
    for z, (nombre, color, tipos) in C.ZONAS.items():
        if tipo in tipos:
            return color + nombre
    return ''


def jefe_de(tipo):
    for nombre, *_resto in C.JEFES.values():
        zona = _resto[3]
        if tipo in C.ZONAS[zona][2]:
            return nombre
    return ''


def gemas(data):
    out = {}
    pct = lambda p: f'{p * 100:g}%'.replace('.', ',')
    calidades = ', '.join(CALIDAD_COLOR[q] + G.CALIDAD_NOMBRE[q] + '&7' for q in G.CALIDADES)
    content = [card('Gemas', [
        'Se engarzan en armas y armaduras desde el Herrero Astral: boton Gemas (Reforja).',
        'Ranuras: tier 1-3 una, tier 4-7 dos, tier 8-10 tres.',
        'Cuesta plata engarzar y sacar una gema (mas cara cuanto mas tier y calidad).',
        'La misma gema da otra cosa en un arma que en una armadura.']),
        card('5 calidades', [f'De peor a mejor: {calidades}.', 'Cuanto mejor la calidad, mas fuerte el efecto. '
             'Perfecta y Estelar suman un segundo efecto chico.'])]
    content += [boton(gema_item(t, 3, ['', '&7' + zona_de(t)]), f'g_guia_gema_{t}') for t in G.TIPOS]
    content += [boton(item('&d&lCavernas de Cristal', 'astral:cavernas/cristal_caverna', [
                    'Primer mundo de gemas (tier 4 y 5).', 'Casi siempre Crudas y Pulidas.']), CAVERNAS),
                boton(item('&5&lVacio Estelar', 'astral:vacio/fragmento_estelar', [
                    'Segundo mundo de gemas (tier 6 a 8).', 'Impecables, Perfectas y Estelares.']), VACIO),
                card('Cofres de mazmorra', [
                    'Al ganar una mazmorra, el cofre puede traer una gema segun tu nota: ' +
                    ', '.join(f'{k} {pct(v)}' for k, v in G.DROP_COFRE.items() if v) + '.',
                    'Con nota A o S la calidad es como la de una mazmorra un tier mas alta.'])]
    out[GEMAS] = pagina(GEMAS, 'Gemas', content, g.MENU)
    tipos = list(G.TIPOS)
    for i, t in enumerate(tipos):
        n, _, _, color = G.TIPOS[t]
        name = f'g_guia_gema_{t}'
        donde = card('Donde se consigue', [
            f'Cavernas de Cristal: vetas en {sin_color(zona_de(t))}.',
            f'Su guardian ({sin_color(jefe_de(t))}) la suelta segura.',
            'Vacio Estelar: vetas en todas las islas (Impecable o mejor) y en los meteoritos.',
            'Tambien en cofres de mazmorra.'])
        cont = [donde] + [gema_item(t, q) for q in G.CALIDADES]
        out[name] = pagina(name, n, cont, GEMAS,
                           f'g_guia_gema_{tipos[i - 1]}' if i > 0 else None,
                           f'g_guia_gema_{tipos[i + 1]}' if i < len(tipos) - 1 else None)
    # Cavernas de Cristal
    def pesos(t):
        total = sum(t)
        return ', '.join(f'{G.CALIDAD_NOMBRE[q]} {t[q - 1] * 100 / total:.1f}%'.replace('.', ',')
                         for q in G.CALIDADES if t[q - 1])
    cav = [card('Cavernas de Cristal', [
        'Caverna enorme y cerrada de 1.000 x 1.000. Entrada: /menu > Portales.',
        'Requisito: equipo tier 4 o la Tumba ganada.',
        f'Las vetas de gema se pican con taladro de Rubi (tier {C.DRILL_TIER}) o mejor.',
        f'El mundo se regenera cada {C.REGENERAR_HORAS // 24} dias (avisa antes).']),
        card('Calidad de las vetas', [f'Normal: {pesos(C.CALIDAD["normal"])}.',
                                      f'Honda (debajo de Y {C.HONDA_Y}): {pesos(C.CALIDAD["honda"])}.'])]
    for z, (nombre, color, tipos_z) in C.ZONAS.items():
        tier = C.TIER_CORAZON if z == 'corazon' else C.TIER
        mat = {'amatista': 'AMETHYST_CLUSTER', 'jade': 'EMERALD', 'rubi': 'REDSTONE', 'zafiro': 'LAPIS_LAZULI',
               'corazon': 'OBSIDIAN'}[z]
        cav.append(item(color + '&l' + nombre, None, [
            'Gemas: ' + ', '.join(G.TIPOS[t][0] for t in tipos_z) + '.', f'Mobs tier {tier}.',
            'Centro de la caverna (lo mas hondo).' if z == 'corazon' else
            {'amatista': 'Al norte (ahi esta el campamento).', 'jade': 'Al este.', 'rubi': 'Al sur.',
             'zafiro': 'Al oeste.'}[z]], material=mat))
    for iid, (nombre, color, desc) in C.ITEMS.items():
        precio = E.CAVERNAS_PRECIO.get(iid)
        extra = [f'&6Se vende a {E.texto(precio)}'] if precio else []
        cav.append(item(f'&#{color[1:]}{nombre}', f'astral:cavernas/{iid}', [desc] + extra, glow=iid == 'geoda_estelar'))
    cav += [card('Mobs', ['Golems de Amatista, Jade, Rubi, Zafiro y Onix, y Aranas de Cristal.',
                          f'Tier {C.TIER} afuera y tier {C.TIER_CORAZON} en el Corazon.']),
            card('Guardianes', ['Cada zona tiene un mini jefe que aparece cada tanto y suelta gemas de su zona '
                                '(Pulida segura, a veces Impecable).',
                                f'Muy raro: Perfecta ({pct(C.PERFECTA_JEFE)}) o Estelar ({pct(C.ESTELAR_JEFE)}).']),
            card('Comisiones', ['3 misiones por dia (picar vetas, matar mobs o un guardian).',
                                'Dan Polvo de Cristal: mejora la calidad de las gemas por un rato.'])]
    out[CAVERNAS] = pagina(CAVERNAS, 'Cavernas de Cristal', cav, GEMAS, next_=VACIO)
    vac = [card('Vacio Estelar', [
        'Islas flotantes en el espacio, siempre de noche y con gravedad baja (saltas mas, caes lento).',
        'Entrada: /menu > Portales. Requisito: Santuario ganado o equipo tier 6.',
        f'Las vetas se pican con taladro tier {V.DRILL_TIER} o mejor.',
        f'Se regenera cada {V.REGENERAR_HORAS // 24} dias.']),
        card('Calidad de las vetas', [f'Normal: {pesos(V.CALIDAD["normal"])}.',
                                      f'Meteorito: {pesos(V.CALIDAD["meteoro"])}.',
                                      'Las 7 gemas aparecen en todo el mundo.'])]
    for iid, (nombre, color, desc) in V.ITEMS.items():
        vac.append(item(f'&#{color[1:]}{nombre}', f'astral:vacio/{iid}',
                        [desc, f'&6Se vende a {E.texto(E.VACIO_PRECIO[iid])}'], glow=iid == 'nucleo_meteorito'))
    vac += [card('Meteoritos', [f'Cada {V.METEORO_MIN}-{V.METEORO_MAX} min cae uno cerca de un jugador (avisa a todos).',
                                'Deja un crater con vetas de gemas Perfectas/Estelares y Nucleos de Meteorito.',
                                f'Trae {V.GUARDIANES} guardianes y desaparece a los {V.METEORO_DURA // 60} min.']),
            card('Coloso Estelar', [f'Jefe tier {V.JEFE_TIER}. Se despierta en el altar de la isla central '
                                    'con un Nucleo de Meteorito.',
                                    'Suelta una gema Perfecta segura (Estelar a veces) y equipo tier 7.']),
            card('Mobs', ['Golem de Meteorito, Acechador Estelar y Ojo del Vacio (vuela y tira rayos).',
                          f'Tier {V.TIER} en el centro, {V.TIER + 1} a mas de {V.TIER7_D} bloques y '
                          f'{V.TIER + 2} a mas de {V.TIER8_D}.'])]
    out[VACIO] = pagina(VACIO, 'Vacio Estelar', vac, GEMAS, prev=CAVERNAS)
    return out


# ---------------------------------------------------------------- novedades

def novedades(data):
    import autoventa
    import navepremios
    stacks = _stacks(data)
    out = {}
    nucleo = item('&6Nucleo de Venta Automatica', 'astral:autoventa', [
        'Cuando se te llena el inventario en las Minas Astrales, vende solo tus minerales al precio de la Venta rapida.',
        'Funciona llevandolo en el inventario.', '&eShift + clic derecho: prender / apagar.',
        'El equipo y los objetos con nombre no se venden.', '&cRequiere Mineria 100.'], material='HEART_OF_THE_SEA',
        glow=True)
    alas = item('&dAlas del Vacio', 'astral:alas_vacio', [
        'Planeas como con elitras y no se gastan.', 'Shift en el aire mientras planeas: impulso hacia adelante '
        '(4 s de recarga).', 'Solo en el Survival, Nether y End.',
        '&eSe pueden combinar con una pechera en la Forja (Shift + clic derecho en la mesa de herreria).'],
        material='ELYTRA', glow=True)
    nvac = item('&dNucleo del Vacio', 'astral:nucleo_vacio', ['Material de la Nave del Vacio.',
                                             'Sale al ganar la Nave del Vacio (con nota S, dos).',
                                             'Se usa para las Alas del Vacio y el Nucleo de Venta.'], material='ECHO_SHARD')
    out[NOVEDADES] = pagina(NOVEDADES, 'Novedades', [
        card('Novedades', ['Lo ultimo que se agrego a AstralRPG.', 'Clic en cada objeto para ver como se fabrica.']),
        boton(nucleo, 'g_guia_novedad_autoventa'), boton(dict(alas, nave=True), 'g_guia_novedad_alas'),
        dict(nvac, nave=True)], g.MENU)
    for name, caption, res, rec, info in [
            ('g_guia_novedad_autoventa', 'Nucleo de Venta', nucleo, autoventa.RECIPE,
             ['Forja Astral, al lado de una Mesa de Herreria.', 'Requiere Mineria 100.']),
            ('g_guia_novedad_alas', 'Alas del Vacio', alas, navepremios.RECIPE,
             ['Forja Astral, al lado de una Mesa de Herreria.'])]:
        ings = [ingrediente(stacks, k, i, n) for k, i, n in rec[2]]
        out[name] = receta(name, caption, res, ings, card('Como se fabrica', info), NOVEDADES,
                           nave=name == 'g_guia_novedad_alas', rid=RID_FORJA.get(name))
    return out


# ---------------------------------------------------------------- materiales

def materiales_altos():
    content = [card('Materiales Tier 6 a 10', [
        'Cada arma y armadura de tier 6 en adelante se forja con la del tier anterior + 4 del material de su tier '
        '(desde tier 8 tambien 2 del material anterior) + un material de clase.',
        f'Caen de mobs de ese tier o mas: comun {G.fmt(T.DROP_MATERIAL["comun"] * 100)}%, elite '
        f'{G.fmt(T.DROP_MATERIAL["elite"] * 100)}%, jefe del mundo seguro.',
        'Nunca salen en cofres.'])]
    for tier, iid in T.MATERIAL_TIER.items():
        nombre, color, model, glow, desc = T.MATERIALES[iid]
        content.append(item(f'&#{color[1:]}{nombre}', model, [
            f'&fMaterial de Tier {g.ROMAN[tier]}', desc, f'Se usa para el equipo Tier {g.ROMAN[tier]}.'], glow=glow))
    return {MAT_ALTOS: pagina(MAT_ALTOS, 'Materiales Tier 6-10', content, 'g_atlas_seccion_materiales')}


def agregar_botones(out):
    """Botones nuevos en ventanas que ya existen."""
    drops = dict(material='CHEST', name='&bDonde se consiguen', lore=['&7Consulta donde conseguir los materiales.',
                                                                     '&e» Clic para abrir'])
    for name in ('g_guia_materiales_1', 'g_guia_materiales_2'):
        if name in out and "'drops'" not in out[name]:
            out[name] += '\n'.join(g.yaml_item('drops', 40, drops, ['[sound] UI_BUTTON_CLICK', '[openguimenu] g_guia_drops'])) + '\n'
    sec = 'g_atlas_seccion_materiales'
    if sec in out:
        it = item('&bMateriales Tier 6-10', 'astral:fragmento_ocaso', ['Los materiales de los tiers altos.',
                                                                       '', '&e» Clic para abrir'], glow=True)
        out[sec] += '\n'.join(g.yaml_item('altos', 24, it, ['[sound] UI_BUTTON_CLICK', f'[openguimenu] {MAT_ALTOS}'])
                              + solo_dueno_ver()) + '\n'
    if g.MENU in out:
        out[g.MENU] = redirigir_dueno(out[g.MENU])


def menus(data):
    out = {}
    out.update(indice(data))
    out.update(gemas(data))
    out.update(novedades(data))
    out.update(materiales_altos())
    return out
