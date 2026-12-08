# -*- coding: utf-8 -*-
"""Guia Astral: integracion de los 11 sistemas de la Expansion 12/2026 directo en el indice de la Guia
(08/12/2026, regla del dueno: NO un apartado "Novedades / Lo nuevo"; cada sistema va en su seccion
del indice con su pagina ilustrada tipo 21-guia-sets-ascender y boton "Abrir sistema").

Mientras PUBLICA sea False:
- Los jugadores comunes ven el indice publico (guia_astral..3, 29 entradas, ya sin "Novedades").
- ByTrainx es redirigido automaticamente al indice expandido (guia_astral_exp..4, 40 entradas en 4 paginas
  con fondos propios en PUA libre 0xE380..0xE3FF) donde los 11 sistemas aparecen repartidos en sus secciones.
- Cada pagina g_guia_exp_<sid> usa su fondo ilustrado HD 2x estilo 21-guia-sets-ascender (PUA libre
  0xF500..0xF5FF) con "Solo ByTrainx", Que es, Como se consigue, Como se usa (sin depender de comandos)
  y el boton "Abrir sistema".
"""
import guia_cofre as g
import guia_nuevo as N
import rediseno_menus as R

PUBLICA = False
DUENO = 'ByTrainx'
EXP_INDEX = 'guia_astral_exp'
INDICE = 'g_guia_exp'
# 4 paginas del indice expandido: bg_chars(12..15) -> 0xE380, 0xE3A0, 0xE3C0, 0xE3E0 (libres en FINAL)
EXP_PAGE_CHARS = [g.bg_chars(12 + n) for n in range(4)]


def abrir_dueno():
    if PUBLICA:
        return []
    return [
        'open_requirement:',
        '  requirements:',
        '    dueno:',
        '      type: string equals',
        "      input: '%player_name%'",
        f"      output: '{DUENO}'",
        '  deny_commands:',
        f"  - '[openguimenu] {g.MENU}'",
    ]


def _icono(model, material='minecraft:paper'):
    return {'id': material, 'components': {'minecraft:item_model': model}}


# (id, titulo, short_indice, insertar_despues_de_short, material, item_model, comando, que_es, como_consigue, como_usa)
SISTEMAS = [
    (
        'sets', 'Sets y Ascender', 'Sets', 'Agua',
        'DIAMOND_CHESTPLATE', 'astral:menu/icon_equipo', 'sets',
        ['Usar 2 o 4 piezas del mismo set activa bonus extra.',
         'Los sets de clase piden mismo tier; los especiales se adaptan a tu tier (90%).'],
        ['Forja sets de clase en la Forja Astral o consigue sets especiales jugando.',
         'Ascender sube de tier una pieza especial con materiales y monedas.'],
        ['Abre Sets y Ascender desde Menu Astral -> Equipo o el boton de abajo.',
         'Desde la ventana puedes ver tu set activo, la Tabla de sets y abrir Ascender sin comandos.'],
    ),
    (
        'armaduras', 'Armaduras Especiales', 'Armaduras', 'Sets',
        'PAPER', 'astral:escarcha_helmet', 'armadurasnuevas',
        ['8 armaduras especiales unicas con bonus propios de 2 y 4 piezas:',
         'Escarcha, Tormenta, Paladin Solar, Nigromante, Reliquia, Golem, Espectro y Dragon.'],
        ['No se forjan: caen jugando (Yeti, Trainx, Momia, lluvia, noche, Dragon del End,',
         'coleccion de Hierro y paginas/ruinas del Cronista).'],
        ['Abre Armaduras Especiales desde Menu Astral o el boton de abajo para ver las 32 piezas,',
         'sus stats reales y donde sale cada una.'],
    ),
    (
        'cocina', 'Cocina y Alquimia', 'Cocina', 'Comida',
        'PAPER', 'astral:e6/olla', 'cocina',
        ['Comidas con bonus de 30 minutos y pociones de combate para mazmorras y jefes.',
         'Puedes ver todos tus bonus activos en la ventana de Efectos Activos.'],
        ['Fabrica la Olla o la Mesa de Alquimia y colocala en el suelo.',
         'Cada receta pide ingredientes y un nivel de coleccion.'],
        ['Clic derecho en la Olla o Mesa de Alquimia para cocinar/preparar con un clic.',
         'Abre recetas o Efectos Activos directo desde el Menu Astral sin comandos.'],
    ),
    (
        'accesorios', 'Accesorios y Raros', 'Accesor.', 'Talismanes',
        'PAPER', 'astral:e7/cronista_3', 'accesorios',
        ['42 accesorios (14 lineas x 3 etapas) que van en tu Bolsa y suman Poder Magico y stats.',
         'No ocupan tu inventario y no se pierden al morir.'],
        ['Caen de mobs, cofres, colecciones y drops raros.',
         'Combina 3 iguales en la ventana Mejorar Accesorio para subir de etapa.'],
        ['Abre tu Bolsa desde Menu Astral -> Accesorios: clic para guardar/sacar,',
         'botones interactivos para Ampliar, Afinacion, Mejorar, Catalogo y Drops Raros.'],
    ),
    (
        'arbol', 'Arbol Minero', 'Arbol Min', 'Oficios',
        'DIAMOND_PICKAXE', 'astral:menu/icon_arbol_minero', 'arbolminero',
        ['Arbol de 21 mejoras permanentes para minar mas rapido, ganar suerte y activar poderes.',
         'Tu Corazon Astral sube con tus minerales y tu XP de Mineria (retroactivo).'],
        ['Cada nivel del Corazon Astral te da 3 puntos para gastar en el arbol.',
         'Los puntos no se pierden al renacer.'],
        ['Abre el Arbol Minero desde el Menu Astral: clic en cada nodo para mejorarlo,',
         'clic derecho en una habilidad activa para elegirla y boton Reiniciar en la ventana.'],
    ),
    (
        'pesca', 'Pesca Astral', 'Pesca', 'Arbol Min',
        'FISHING_ROD', 'astral:items_expansion/cana_t1_t2', 'pesca',
        ['Canas por tier (incluye cana de lava), carnadas, arpon, 12 peces trofeo y 11 criaturas marinas.',
         'Incluye el Leviatan legendario en el Oceano Astral.'],
        ['Fabrica canas, carnadas y arpon en la pestana Fabricar de la ventana de Pesca.',
         'Pesca en agua o lava para sacar trofeos y pelear contra criaturas marinas.'],
        ['Abre Pesca desde Menu Astral -> Pesca: elige Canas, Carnadas, Arpon, Fabricar,',
         'Peces, Criaturas o Trofeos todo con clics, sin comandos.'],
    ),
    (
        'colecciones', 'Colecciones y Bestiario', 'Coleccion', 'Bestiario',
        'BOOK', 'astral:menu/icon_colecciones', 'colecciones',
        ['Todo lo que picas, talas, pescas, cosechas o cazas suma a tu coleccion (retroactivo).',
         'El Bestiario registra mobs hostiles y da hasta +15% dano y defensa contra ellos.'],
        ['Suben solas jugando; cada nivel desbloquea premios, titulos y recetas nuevas.'],
        ['Abre Colecciones o Bestiario desde Menu Astral: navega categorias y paginas,',
         'y haz clic en una coleccion completa para equipar su titulo.'],
    ),
    (
        'cazas', 'Gremio de Cazadores', 'Cazas', 'Coleccion',
        'PAPER', 'astral:items_expansion/contrato_caza', 'cazas',
        ['Contratos de caza nivel I a V contra 4 jefes: Rey de la Colmena, Lobo Eclipse,',
         'Senor de las Brasas y Coloso del Vacio.'],
        ['Elige un contrato en el Gremio o con la Maestra del Gremio, completa las bajas',
         'y derrota al jefe para ganar plata, materiales y piezas de armadura de caza.'],
        ['Todo desde ventanas: elige nivel con - / +, acepta el contrato, y en Contrato de Caza',
         'usa los botones Invocar jefe, Cobrar, Cancelar o Ranking sin comandos.'],
    ),
    (
        'mazmods', 'Mazmorras Semanales', 'Maz.Sem.', 'Misiones',
        'PAPER', 'astral:items_expansion/menu/nota_s_plus', 'mazmods',
        ['Cada lunes 05:00 cambia un desafio y una bendicion en todas las mazmorras (salvo Infinita).',
         'Al terminar recibes una nota (S+ a C) y entras al ranking semanal.'],
        ['Busca secretos (palancas, paredes falsas, parkour) y salas de acertijo en cada mazmorra',
         'para mejorar tu nota y ganar premios semanales.'],
        ['Abre Mazmorras de la Semana desde Menu Astral para ver los modificadores activos,',
         'tu reporte, secretos, acertijos y el ranking semanal en ventana.'],
    ),
    (
        'clanes', 'Clanes', 'Clanes', 'Terrenos',
        'PAPER', 'astral:items_expansion/menu/clan_estandarte', 'clan menu',
        ['Funda o unete a un clan: banco compartido, cofre compartido, misiones semanales y nivel 1 a 20.',
         'Subir nivel da mas cupo, cofre mas grande y bonus de plata.'],
        ['Crear un clan cuesta 25.000$ desde la ventana Crear Clan; los miembros aportan XP jugando.'],
        ['Todo en ventanas interactivas: Mi Clan, Banco del Clan (10k/100k/1M/Mitad/Todo/Otra),',
         'Cofre, Miembros, Crear Clan / Invitar con cabezas conectadas y Lista de Clanes.'],
    ),
    (
        'lore', 'Libro del Cronista', 'Cronista', 'Vacio',
        'PAPER', 'astral:items_expansion/libro_cronista', 'lore',
        ['40 paginas de la historia de AstralRPG escondidas por el mundo y 6 ruinas con acertijos.',
         'Incluye decisiones de historia y el duelo contra el Eco del Primer Guardian.'],
        ['Encuentra paginas explorando, resuelve las 6 ruinas marcadas en el Atlas',
         'y reclama premios cada 10 paginas (incluye el set Reliquia Antigua).'],
        ['Abre el Libro del Cronista desde Menu Astral: lee paginas, abre el Atlas de Ruinas,',
         'consulta tu Mision del Cronista y elige tu Decision (Conservar o Revelar) con clics.'],
    ),
]


def _exp_menu_id(page):
    base = g.MENU if PUBLICA else EXP_INDEX
    return base if page == 0 else f'{base}_{page + 1}'


def entradas_expansion(data):
    """Reparte los 11 sistemas de la Expansion dentro de las secciones del indice de la Guia."""
    base = list(N.entradas(data))
    for sid, titulo, short, after_short, material, model, _cmd, *_ in SISTEMAS:
        entry = dict(
            caption=titulo,
            short=short,
            command=f'[openguimenu] {INDICE}_{sid}',
            icon=_icono(model, 'minecraft:paper'),
        )
        idx = next((i for i, e in enumerate(base) if e['short'] == after_short), len(base) - 1)
        base.insert(idx + 1, entry)
    return base


def grupos_expansion(data):
    return g.pages(entradas_expansion(data))


def pagina_sistema(idx, entry_data, back_menu):
    sid, titulo, _short, _after, _mat, _model, comando, que_es, como_consigue, como_usa = entry_data
    name = f'{INDICE}_{sid}'
    total = len(SISTEMAS)
    prev_id = f'{INDICE}_{SISTEMAS[(idx - 1) % total][0]}'
    next_id = f'{INDICE}_{SISTEMAS[(idx + 1) % total][0]}'

    lines = [f'menu_title: {g.q(R.guia_sys_title(sid))}', 'size: 54']
    lines += abrir_dueno()
    lines.append('items:')

    # Tarjetas a la derecha (cols 5..7, filas 1..3 -> slots 14..16, 23..25, 32..34)
    tarjetas = [
        ('que_es', 'Que es', 'astral:ui_r/que_es', (14, 15, 16), que_es),
        ('consigue', 'Como se consigue', 'astral:ui_r/como_consigue', (23, 24, 25), como_consigue),
        ('usa', 'Como se usa', 'astral:ui_r/como_usa', (32, 33, 34), como_usa),
    ]
    for tid, tname, tmod, slots, ls in tarjetas:
        lore = g.wrap(['&7' + x if not x.startswith('&') else x for x in ls], 38)
        for k, slot in enumerate(slots):
            it = dict(
                material='PAPER',
                model=tmod if k == 0 else 'astral:viajes/blank',
                name='&6&l' + tname,
                lore=lore,
            )
            lines += g.yaml_item(f'{tid}_{k}', slot, it)

    # Botón central inferior: Abrir sistema (slot 40, fila 4 col 4)
    abrir = dict(
        material='PAPER',
        model='astral:ui_r/abrir_sistema',
        name='&a&lAbrir ' + titulo,
        lore=['&7Abre la ventana de este sistema ahora.', '', '&e» Clic para abrir'],
        glow=True,
    )
    lines += g.yaml_item('abrir_sistema', 40, abrir, ['[sound] UI_BUTTON_CLICK', '[close]', f'[player] {comando}<delay=3>'])

    # Navegación fila 5 (ref 21-guia-sets-ascender): Volver (45), Anterior (47), X/11 (49), Siguiente (51), Cerrar (53)
    lines += g.yaml_item(
        'volver', 45,
        dict(material='PAPER', model='astral:ui_r/volver', name='&e&lVolver', lore=['&7Vuelve al indice de la Guia.']),
        ['[sound] UI_BUTTON_CLICK', f'[openguimenu] {back_menu}'],
    )
    lines += g.yaml_item(
        'anterior', 47,
        dict(material='PAPER', model='astral:ui_r/anterior', name='&b&lAnterior',
             lore=[f'&7Ver: &f{SISTEMAS[(idx - 1) % total][1]}']),
        ['[sound] UI_BUTTON_CLICK', f'[openguimenu] {prev_id}'],
    )
    lines += g.yaml_item(
        'pagina', 49,
        dict(material='NETHER_STAR', name=f'&d&l{idx + 1}/{total} · {titulo}',
             lore=['&7Usa Anterior / Siguiente para recorrer', '&7los 11 sistemas de la Expansion.']),
    )
    lines += g.yaml_item(
        'siguiente', 51,
        dict(material='PAPER', model='astral:ui_r/siguiente', name='&b&lSiguiente',
             lore=[f'&7Ver: &f{SISTEMAS[(idx + 1) % total][1]}']),
        ['[sound] UI_BUTTON_CLICK', f'[openguimenu] {next_id}'],
    )
    lines += g.yaml_item(
        'cerrar', 53,
        dict(material='PAPER', model='astral:ui_r/cerrar', name='&c&lCerrar'),
        ['[sound] UI_BUTTON_CLICK', '[close]'],
    )
    return name, '\n'.join(lines) + '\n'


def menus(data=None):
    """Genera las 4 paginas del indice expandido (guia_astral_exp..4) y las 11 paginas ilustradas de sistemas."""
    data = g.load() if data is None else data
    groups = grupos_expansion(data)
    if len(groups) > len(EXP_PAGE_CHARS):
        raise ValueError(f'Mas paginas de indice expandido ({len(groups)}) que fondos reservados ({len(EXP_PAGE_CHARS)})')

    out = {}
    back_of = {}
    for page, chunk in enumerate(groups):
        mid = _exp_menu_id(page)
        lines = [f'menu_title: {g.q(g.title(EXP_PAGE_CHARS[page]))}', 'size: 54']
        if PUBLICA and page == 0:
            lines += [f'open_command: {g.COMMAND}', 'register_command: true']
        lines += abrir_dueno()
        lines.append('items:')
        for n, entry in enumerate(chunk):
            cmds = ['[sound] UI_BUTTON_CLICK', entry['command']]
            icon = g.stack_item(entry['icon'])
            icon.update(name='&b' + entry['caption'], lore=['&7Clic para abrir'])
            dest = entry['command'].split('[openguimenu] ', 1)[-1].strip()
            if dest.startswith(INDICE + '_'):
                back_of[dest] = mid
            for k, slot in enumerate(g.button_slots(n)):
                it = icon if k == 0 else dict(name=icon['name'], lore=icon['lore'], model='astral:viajes/blank')
                lines += g.yaml_item(f'b{n}_{k}', slot, it, cmds)
        if page > 0:
            lines += g.yaml_item('anterior', 45, dict(name='&ePagina anterior', model='astral:viajes/blank'),
                                 ['[sound] UI_BUTTON_CLICK', f'[openguimenu] {_exp_menu_id(page - 1)}'])
        if page < len(groups) - 1:
            lines += g.yaml_item('siguiente', 53, dict(name='&eSiguiente pagina', model='astral:viajes/blank'),
                                 ['[sound] UI_BUTTON_CLICK', f'[openguimenu] {_exp_menu_id(page + 1)}'])
        for k, slot in enumerate((48, 49, 50)):
            lines += g.yaml_item(f'cerrar_{k}', slot, dict(name='&cCerrar', model='astral:viajes/blank'), ['[close]'])
        out[mid] = '\n'.join(lines) + '\n'

    for idx, entry_data in enumerate(SISTEMAS):
        sid = entry_data[0]
        dest = f'{INDICE}_{sid}'
        name, body = pagina_sistema(idx, entry_data, back_of.get(dest, _exp_menu_id(0)))
        out[name] = body

    return out


def redirigir_dueno(out):
    """Mientras PUBLICA sea False, ByTrainx salta directo de guia_astral al indice expandido (4 paginas)."""
    if PUBLICA or g.MENU not in out:
        return
    body = out[g.MENU]
    if f'[openguimenu] {EXP_INDEX}' in body:
        return
    req = [
        'open_requirement:',
        '  requirements:',
        '    no_dueno:',
        "      type: '!string equals'",
        "      input: '%player_name%'",
        f"      output: '{DUENO}'",
        '  deny_commands:',
        f"  - '[openguimenu] {EXP_INDEX}'",
    ]
    head, sep, rest = body.partition('items:\n')
    if sep:
        out[g.MENU] = head + '\n'.join(req) + '\n' + sep + rest


def assets(files, providers, source=None):
    """Genera los 4 fondos del indice expandido (0xE380..0xE3FF) con los nombres dibujados."""
    data = g.load() if source is None else source
    from guia_ampliacion import extend_source
    data = extend_source(data)
    groups = grupos_expansion(data)
    for page, chunk in enumerate(groups):
        g.tiles(g.index_panel(chunk, page, len(groups)), EXP_PAGE_CHARS[page], f'exp{page}', files, providers)
