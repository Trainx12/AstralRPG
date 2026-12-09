# -*- coding: utf-8 -*-
"""Guia Astral: integracion de los 11 sistemas de la Expansion 12/2026 directo en el indice de la Guia
(08/12/2026, regla del dueno: NO un apartado "Novedades / Lo nuevo"; cada sistema va en su seccion
del indice con su pagina ilustrada, crafteos/recetas con items reales y boton "Abrir sistema").

Mientras PUBLICA sea False:
- Los jugadores comunes ven el indice publico (guia_astral..3) exactamente igual que en vivo.
- ByTrainx es redirigido automaticamente al indice expandido (guia_astral_exp..4, 40 entradas en 4 paginas
  con fondos propios en PUA libre 0xE380..0xE3FF) donde no existe "Novedades" (pasa a "Vacio y Alas") y
  los 11 sistemas aparecen como categorias propias.
- Cada pagina g_guia_exp_<sid> usa su fondo ilustrado HD 2x (PUA libre 0xF500..0xF5FF),
  Que es, Como se consigue, Como se usa, acceso a Crafteos y Recetas con items reales (cuando aplica) y
  boton "Abrir sistema" (en Clanes: Crear clan, Mi clan y Ver clanes sin comandos).
"""
from pathlib import Path
from PIL import Image
import guia_cofre as g
import guia_nuevo as N
import rediseno_menus as R

PUBLICA = True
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


def _it(name, material, model=None, lore=(), amount=1, glow=False):
    out = dict(material=material, name=name, lore=list(lore))
    if model:
        out['model'] = model
    if amount and amount != 1:
        out['amount'] = min(int(amount), 64)
    if glow:
        out['glow'] = True
    return out


# (id, titulo, short_indice, insertar_despues_de_short, material, item_model, comando, que_es, como_consigue, como_usa)
SISTEMAS = [
    (
        'sets', 'Sets de Armadura', 'Sets', 'Agua',
        'DIAMOND_CHESTPLATE', 'astral:menu/icon_equipo', 'sets',
        ['Usar 2 o 4 piezas del mismo set activa bonus extra de combate, magia o recoleccion.',
         'Los sets de clase piden mismo tier; los especiales se adaptan automaticamente a tu tier (90%).'],
        ['Forja sets de clase en la Forja Astral (que sube de tier conservando mejoras).',
         'Consigue sets especiales jugando en bosses, eventos, colecciones y ruinas.'],
        ['Abre Sets de Armadura desde Menu Astral o el boton de abajo.',
         'Consulta tus 4 piezas equipadas, los bonus activos de 2p/4p y la Tabla completa de sets.'],
    ),
    (
        'armaduras', 'Armaduras Especiales', 'Arm.Esp.', 'Sets',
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
         'Revisa los crafteos con items reales en el boton Recetas o abre Cocina directo.'],
    ),
    (
        'accesorios', 'Accesorios y Raros', 'Accesor.', 'Talismanes',
        'PAPER', 'astral:e7/cronista_3', 'accesorios',
        ['42 accesorios (14 lineas x 3 etapas) que van en tu Bolsa y suman Poder Magico y stats.',
         'No ocupan tu inventario y no se pierden al morir.'],
        ['Caen de mobs, cofres, colecciones y drops raros.',
         'Combina 3 copias iguales en Mejorar Accesorio para subir de etapa (I -> II -> III).'],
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
        ['Canas por tier (y cana de lava), carnadas, 12 peces trofeo y 11 criaturas marinas.',
         'Cada item pescado tiene uso real indicado en su ficha ("Sirve para:...").'],
        ['Materiales marinos: fabrican canas, carnadas, Arpon Abisal, Cana de Batalla y accesorios.',
         'Trofeos por calidad (Bronce/Plata/Oro/Diamante): coleccion + venta por plata o canje de premios.'],
        ['Abre Pesca desde Menu Astral -> Pesca: fabrica equipo, vende trofeos por plata acorde a la',
         'economia (hasta millones en Diamante/Leviatan) o consulta tus colecciones marinas.'],
    ),
    (
        'colecciones', 'Colecciones y Bestiario', 'Coleccion', 'Bestiario',
        'BOOK', 'astral:menu/icon_colecciones', 'colecciones',
        ['Todo lo que picas, talas, pescas, cosechas o cazas suma a tu coleccion (retroactivo).',
         'El Bestiario registra mobs hostiles (unificando variantes de mazmorra) hasta +15% dano/defensa.'],
        ['Suben solas jugando; cada nivel desbloquea premios, titulos y recetas nuevas.'],
        ['Abre Colecciones o Bestiario desde Menu Astral: navega categorias y paginas,',
         'y haz clic en una coleccion completa para equipar su titulo.'],
    ),
    (
        'cazas', 'Gremio de Cazadores', 'Cazas', 'Coleccion',
        'PAPER', 'astral:items_expansion/contrato_caza', 'cazas',
        ['Contratos de caza nivel I a V contra 4 jefes: Rey de la Colmena, Lobo Eclipse,',
         'Senor de las Brasas y Coloso del Vacio.'],
        ['Elige un contrato en el Gremio, completa las bajas y derrota al jefe para ganar',
         'plata, materiales de caza (32 por pieza de armadura), armas raras y trofeos.'],
        ['Todo desde ventanas: elige nivel con - / +, acepta el contrato, y en Contrato de Caza',
         'usa Invocar jefe, Cobrar, Cancelar, Forjar armadura o Ranking sin comandos.'],
    ),
    (
        'mazmods', 'Mazmorras de la Semana', 'Maz.Sem.', 'Misiones',
        'PAPER', 'astral:items_expansion/menu/nota_s_plus', 'mazmods',
        ['Cada lunes 05:00 cambia un desafio y una bendicion en todas las mazmorras (salvo Infinita).',
         'Al terminar recibes una nota (S+ a C) y entras al ranking semanal.'],
        ['Busca secretos con pistas cercanas (palancas, paredes falsas, parkour) y salas de acertijo',
         'en cada mazmorra para mejorar tu nota y ganar premios semanales.'],
        ['Abre Mazmorras de la Semana desde Menu Astral para ver los modificadores activos,',
         'tu reporte, secretos, acertijos y el ranking semanal en ventana.'],
    ),
    (
        'clanes', 'Clanes', 'Clanes', 'Terrenos',
        'PAPER', 'astral:items_expansion/menu/clan_estandarte', 'clan menu',
        ['Funda o unete a un clan: banco compartido, cofre compartido, misiones semanales y nivel 1 a 20.',
         'Subir nivel da mas cupo, cofre mas grande y bonus de plata.'],
        ['Crear un clan cuesta 25.000$ desde la ventana Crear Clan; los miembros aportan XP jugando.'],
        ['Usa los botones de abajo sin comandos: Crear clan, Mi clan (banco, cofre, miembros,',
         'invitar jugadores conectados) o Ver clanes del servidor.'],
    ),
    (
        'lore', 'Cronista y Ruinas', 'Cronista', 'Vacio',
        'PAPER', 'astral:items_expansion/libro_cronista', 'lore',
        ['&e&lPARA QUE SIRVE:',
         '&7es la historia nueva del Cronista y una de las formas que mas plata da:',
         '&65 misiones = 11.000.000$ &7+ gemas, cristales, Alma Corrupta, fragmentos, 6 Chispas y llaves.',
         'Ademas: titulos &fExplorador &7y &fCartografo Astral&7, y los accesorios &fCronista I/II/III&7.',
         '&e&lLAS 5 MISIONES:',
         '&71) junta 3 paginas (500k)  2) resuelve 1 ruina (1M)',
         '3) habla con el Herrero del lobby (1,5M)  4) vence al Eco del primer Guardian (3M)',
         '5) elige el destino de la pagina original (5M).'],
        ['&e&lPAGINAS (40):',
         '&7estan en atriles escondidos: 7 en el lobby, 8 en el Survival, 4 en el Oceano,',
         'y el resto en mazmorras (Bosque, Tumba, Minas, Cumbre, Santuario, Forja), Nether y End.',
         'Clic derecho al atril para guardarla. Con 10, 20, 30 y 40 paginas cobras un accesorio Cronista en el Libro.',
         '&e&lRUINAS (6):',
         '&7estan en el Survival. El Atlas te da la zona de una ruina gratis y',
         '&7una mas cada 5 paginas. La Brujula Astral apunta a la ruina sin resolver mas cercana.',
         'Al llegar te dice el acertijo; resolverlo abre el cofre del sello (premio + Cronista I).'],
        ['&e&lPASO A PASO:',
         '&71) Abre el Libro del Cronista (boton de abajo) y elige tu camino.',
         '2) Busca paginas: usa la Brujula Astral (clic derecho) en mazmorras y el lobby.',
         '3) Mira el Atlas: ahi ves zona, estado (Sin descubrir / Descubierta / Sello resuelto) y pista.',
         '4) Ve a la ruina, resuelve el acertijo y abre el cofre.',
         '5) Vuelve al Libro y toca &aEntregar &7en cada mision para cobrar el premio.'],
    ),
]


# Crafteos y recetas reales por sistema (items con item_model real -> paginas g_guia_exp_rec_<sid>[_<n>])
# Formato de cada receta: (rid, titulo, metodo_lore, result_item, [9 slots 3x3: None o item_dict])
RECETAS_EXP = {
    'cocina': [
        ('olla', 'Olla de Cocina', ['Mesa de crafteo (3x3)', 'Colocala en el suelo y haz clic derecho para cocinar.'],
         _it('&6&lOlla de Cocina', 'PAPER', 'astral:e6/olla', ['&7Estacion para cocinar comidas de 30 min.'], glow=True),
         [None, None, None,
          _it('&fLingote de hierro', 'IRON_INGOT'), _it('&fCaldero', 'CAULDRON'), _it('&fLingote de hierro', 'IRON_INGOT'),
          _it('&fLingote de hierro', 'IRON_INGOT'), _it('&fFogata', 'CAMPFIRE'), _it('&fLingote de hierro', 'IRON_INGOT')]),
        ('alquimia', 'Mesa de Alquimia', ['Mesa de crafteo (3x3)', 'Colocala en el suelo y haz clic derecho para preparar pociones.'],
         _it('&d&lMesa de Alquimia', 'PAPER', 'astral:e6/alquimia', ['&7Estacion para elixires y pociones de combate.'], glow=True),
         [None, _it('&fSoporte de pociones', 'BREWING_STAND'), None,
          _it('&fLingote de oro', 'GOLD_INGOT'), _it('&fCaldero', 'CAULDRON'), _it('&fLingote de oro', 'GOLD_INGOT'),
          _it('&fAmatista', 'AMETHYST_SHARD'), _it('&fObsidiana', 'OBSIDIAN'), _it('&fAmatista', 'AMETHYST_SHARD')]),
        ('estofado', 'Tarta astral (+8% Vida y Mana)', ['Olla de Cocina · Coleccion Trigo Nv. 3', 'Bonus de 30 minutos (+5% XP).'],
         _it('&6&lTarta astral', 'PAPER', 'astral:e6/tarta_astral', ['&a+8% Vida, +8% Mana, +5% XP (30 min)', '&7Se prepara en la Olla de Cocina.']),
         [_it('&fManzana dorada', 'GOLDEN_APPLE'), _it('&fTrigo', 'WHEAT', amount=4), _it('&fAzucar', 'SUGAR', amount=2),
          None, None, None,
          None, None, None]),
        ('elixir', 'Fuerza Astral I (+10% Fuerza)', ['Mesa de Alquimia · Coleccion Verruga del Nether Nv. 1', 'Bonus de combate (10 min). II y III mas fuertes.'],
         _it('&d&lFuerza Astral I', 'PAPER', 'astral:e6/fuerza_1', ['&c+10% Fuerza (10 min)', '&7Se prepara en la Mesa de Alquimia.']),
         [_it('&fFrasco de cristal', 'GLASS_BOTTLE'), _it('&fVerruga del Nether', 'NETHER_WART'), _it('&fPolvo de Blaze', 'BLAZE_POWDER'),
          None, None, None,
          None, None, None]),
    ],
    'pesca': [
        ('cana_t1', 'Cana Astral T1-T2', ['Ventana Pesca -> Fabricar', 'Primera cana astral (+10% velocidad, +0.5% criatura).'],
         _it('&b&lCana Astral T1-T2', 'FISHING_ROD', 'astral:items_expansion/cana_t1_t2', ['&7+10% velocidad · +0.5% criaturas']),
         [_it('&fCana vanilla', 'FISHING_ROD'), _it('&fLingote de hierro', 'IRON_INGOT', amount=8), _it('&fHilo', 'STRING', amount=16),
          None, None, None, None, None, None]),
        ('cana_t5', 'Cana Astral T5-T6', ['Ventana Pesca -> Fabricar', 'Usa materiales de criaturas marinas.'],
         _it('&b&lCana Astral T5-T6', 'FISHING_ROD', 'astral:items_expansion/cana_t5_t6', ['&7+30% velocidad · +1.5% criaturas']),
         [_it('&fCana Astral T3-T4', 'FISHING_ROD', 'astral:items_expansion/cana_t3_t4'), _it('&fLingote de oro', 'GOLD_INGOT', amount=8), _it('&bCoral Ahogado', 'PAPER', 'astral:items_expansion/coral_ahogado', amount=4),
          _it('&bTinta Abisal', 'PAPER', 'astral:items_expansion/tinta_abisal', amount=4), _it('&fHilo', 'STRING', amount=16), None,
          None, None, None]),
        ('cana_lava', 'Cana de Lava (T5+)', ['Ventana Pesca -> Fabricar', 'Permite pescar en lava del Nether.'],
         _it('&6&lCana de Lava', 'FISHING_ROD', 'astral:items_expansion/cana_lava', ['&6Pesca en lava del Nether', '&7+30% velocidad · +1.5% criaturas']),
         [_it('&fCana Astral T5-T6', 'FISHING_ROD', 'astral:items_expansion/cana_t5_t6'), _it('&fVara de Blaze', 'BLAZE_ROD', amount=8), _it('&6Escama de Salamandra', 'PAPER', 'astral:items_expansion/escama_salamandra', amount=4),
          _it('&6Nucleo Magma Marino', 'PAPER', 'astral:items_expansion/nucleo_magma_marino', amount=2), _it('&fObsidiana', 'OBSIDIAN', amount=16), None,
          None, None, None]),
        ('arpon', 'Arpon Abisal', ['Ventana Pesca -> Fabricar', 'Arma marina de largo alcance (usa materiales de Pesca).'],
         _it('&b&lArpon Abisal', 'TRIDENT', 'astral:e7/arpon_abisal', ['&7Arma especial de Pesca Astral.']),
         [_it('&bDiente de Tiburon', 'PAPER', 'astral:items_expansion/diente_tiburon', amount=8), _it('&bEscama de Serpiente', 'PAPER', 'astral:items_expansion/escama_serpiente', amount=16), _it('&fLingote de hierro', 'IRON_INGOT', amount=32),
          None, None, None, None, None, None]),
        ('cana_batalla', 'Cana de Batalla', ['Ventana Pesca -> Fabricar', 'Cana ofensiva que aturde enemigos con materiales de Pesca.'],
         _it('&d&lCana de Batalla', 'FISHING_ROD', 'astral:e7/cana_batalla', ['&7Arma especial de Pesca Astral.']),
         [_it('&bCaparazon de Cangrejo', 'PAPER', 'astral:items_expansion/caparazon_cangrejo', amount=16), _it('&bBateria de Anguila', 'PAPER', 'astral:items_expansion/bateria_anguila', amount=8), _it('&fHilo', 'STRING', amount=32),
          None, None, None, None, None, None]),
        ('carnada_trofeos', 'Carnada de Trofeos', ['Ventana Pesca -> Fabricar', 'Aumenta la probabilidad de peces trofeo (15% -> 35%).'],
         _it('&e&lCarnada de Trofeos', 'PAPER', 'astral:items_expansion/carnada_trofeos', ['&7Sube chance de peces trofeo al 35%.']),
         [_it('&fBacalao crudo', 'COD', amount=4), _it('&fPepita de oro', 'GOLD_NUGGET', amount=8), _it('&bTinta Abisal', 'PAPER', 'astral:items_expansion/tinta_abisal', amount=2),
          None, None, None, None, None, None]),
    ],
    'accesorios': [
        ('mejora_etapa', 'Subir Accesorio de Etapa', ['Ventana Accesorios -> Mejorar', 'Combina 3 copias iguales (I -> II o II -> III).'],
         _it('&d&lAccesorio Etapa II / III', 'PAPER', 'astral:e7/cronista_3', ['&7Mas Poder Magico y mejores stats.', '&7Todo desde la ventana Mejorar Accesorio.'], glow=True),
         [_it('&bAccesorio igual #1', 'PAPER', 'astral:e7/cronista_1'), _it('&bAccesorio igual #2', 'PAPER', 'astral:e7/cronista_1'), _it('&bAccesorio igual #3', 'PAPER', 'astral:e7/cronista_1'),
          None, None, None, None, None, None]),
        ('brujula', 'Brujula Astral (Exploracion)', ['Drop raro / premio de exploracion', 'Clic derecho: marca secreto mas cercano.', 'Agachado + clic derecho: lista 3 secretos cercanos.'],
         _it('&d&lBrujula Astral', 'CARROT_ON_A_STICK', 'astral:e7/brujula_astral', ['&7Herramienta de exploracion (sin dano).', '&eClic derecho: &7estrella y flecha al secreto cercano.'], glow=True),
         [None, _it('&dEstrella del Nether', 'NETHER_STAR'), None,
          _it('&fAmatista', 'AMETHYST_SHARD'), _it('&fBrujula', 'COMPASS'), _it('&fAmatista', 'AMETHYST_SHARD'),
          None, _it('&bPagina del Cronista', 'PAPER', 'astral:items_expansion/libro_cronista'), None]),
    ],
    'cazas': [
        ('armadura_colmena', 'Pieza Set Rey de la Colmena', ['Gremio de Cazadores -> Forjar armadura', '32 Quitina de araña por cualquier pieza.'],
         _it('&a&lCasco de la Colmena', 'LEATHER_HELMET', 'astral:colmena_helmet', ['&732 materiales del Rey de la Colmena.']),
         [_it('&aQuitina de araña', 'PAPER', 'astral:items_expansion/quitina_arana', amount=32), None, None,
          None, None, None, None, None, None]),
        ('armadura_eclipse', 'Pieza Set Lobo Eclipse', ['Gremio de Cazadores -> Forjar armadura', '32 Colmillo Lunar por cualquier pieza.'],
         _it('&5&lCasco del Eclipse', 'LEATHER_HELMET', 'astral:eclipse_helmet', ['&732 materiales del Lobo Eclipse.']),
         [_it('&5Colmillo Lunar', 'PAPER', 'astral:items_expansion/colmillo_lunar', amount=32), None, None,
          None, None, None, None, None, None]),
        ('armadura_brasas', 'Pieza Set Senor de las Brasas', ['Gremio de Cazadores -> Forjar armadura', '32 Nucleo de brasa por cualquier pieza.'],
         _it('&6&lCasco de las Brasas', 'LEATHER_HELMET', 'astral:brasas_helmet', ['&732 materiales del Senor de las Brasas.']),
         [_it('&6Nucleo de brasa', 'PAPER', 'astral:items_expansion/nucleo_brasa', amount=32), None, None,
          None, None, None, None, None, None]),
        ('armadura_vacio', 'Pieza Set Coloso del Vacio', ['Gremio de Cazadores -> Forjar armadura', '32 Esencia del vacio por cualquier pieza.'],
         _it('&d&lCasco del Vacio', 'LEATHER_HELMET', 'astral:vacio_helmet', ['&732 materiales del Coloso del Vacio.']),
         [_it('&dEsencia del vacio', 'PAPER', 'astral:items_expansion/esencia_vacio', amount=32), None, None,
          None, None, None, None, None, None]),
    ],
}

# Items reales destacados en la fila 4 (slots 37 y 43) de cada pagina de sistema
MUESTRAS_EXP = {
    'sets': (
        _it('&b&lSets de Clase (T1-T10)', 'DIAMOND_CHESTPLATE', 'astral:menu/icon_equipo',
            ['&7Forja y sube de tier en la Forja Astral', '&7conservando mejoras y encantamientos.']),
        _it('&d&lSets Especiales (Adaptables)', 'LEATHER_HELMET', 'astral:dragon_estelar_helmet',
            ['&7Se adaptan automaticamente a tu tier', '&7con bonus unicos de 2 y 4 piezas.']),
    ),
    'armaduras': (
        _it('&b&lSet Escarcha & Tormenta', 'LEATHER_HELMET', 'astral:escarcha_helmet',
            ['&7Yeti, lluvia y clima de Survival.', '&78 sets unicos con 32 piezas reales.']),
        _it('&d&lSet Dragon & Espectro', 'LEATHER_HELMET', 'astral:dragon_estelar_helmet',
            ['&7Dragon del End, noche y colecciones.', '&7Ve todas las piezas en Armaduras Especiales.']),
    ),
    'cocina': (
        _it('&6&lOlla de Cocina', 'PAPER', 'astral:e6/olla', ['&7Comidas con bonus de 30 min.']),
        _it('&d&lMesa de Alquimia', 'PAPER', 'astral:e6/alquimia', ['&7Elixires y pociones de combate.']),
    ),
    'accesorios': (
        _it('&d&lBrujula Astral', 'CARROT_ON_A_STICK', 'astral:e7/brujula_astral', ['&7Encuentra paginas, ruinas y secretos.']),
        _it('&b&lTalisman del Cronista III', 'PAPER', 'astral:e7/cronista_3', ['&742 accesorios en tu Bolsa permanente.']),
    ),
    'arbol': (
        _it('&b&lCorazon Astral', 'PAPER', 'astral:ui_r/corazon', ['&7+3 puntos por nivel (retroactivo).']),
        _it('&e&lHabilidades Mineras', 'DIAMOND_PICKAXE', 'astral:menu/icon_arbol_minero', ['&721 nodos + 3 habilidades activas.']),
    ),
    'pesca': (
        _it('&b&lCana Astral', 'FISHING_ROD', 'astral:items_expansion/cana_t9_t10', ['&76 canas progresivas + cana de lava.']),
        _it('&6&lPeces Trofeo y Mercader', 'COD', 'astral:items_expansion/pez_cometa', ['&7Coleccion + venta por plata segun calidad.']),
    ),
    'colecciones': (
        _it('&a&lColecciones Retroactivas', 'BOOK', 'astral:menu/icon_colecciones', ['&7Suben solas picando, talando y pescando.']),
        _it('&c&lBestiario Hostil', 'PAPER', 'astral:ui_r/bestiario', ['&7Hasta +15% dano y defensa por mob.']),
    ),
    'cazas': (
        _it('&6&lContrato de Caza', 'PAPER', 'astral:items_expansion/contrato_caza', ['&7Niveles I a V contra 4 jefes nuevos.']),
        _it('&a&lArmaduras de Caza', 'LEATHER_HELMET', 'astral:colmena_helmet', ['&7Forjables con 32 materiales de caza.']),
    ),
    'mazmods': (
        _it('&d&lNota S+ Semanal', 'PAPER', 'astral:items_expansion/menu/nota_s_plus', ['&7Mejor nota por secretos y acertijos.']),
        _it('&e&lSecretos con Pistas', 'PAPER', 'astral:ui_r/secretos', ['&7Pistas al acercarte + palancas Mastermind.']),
    ),
    'lore': (
        _it('&e&lLibro del Cronista', 'PAPER', 'astral:items_expansion/libro_cronista', ['&740 paginas, 6 ruinas y 5 misiones nuevas.']),
        _it('&6&lPremios de Misiones', 'CHEST', 'astral:ui_r/premios', ['&7Plata, materiales, fragmentos y cajas.']),
    ),
}


def _exp_menu_id(page):
    base = g.MENU if PUBLICA else EXP_INDEX
    return base if page == 0 else f'{base}_{page + 1}'


def entradas_expansion(data):
    """Reparte los 11 sistemas de la Expansion como categorias propias del indice y quita 'Novedades'."""
    base = []
    for e in N.entradas(data):
        if e['short'] == 'Novedades':
            base.append(dict(e, caption='Vacio y Alas', short='Vacio'))
        else:
            base.append(e)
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


def _pagina_recetas_lista(sid, titulo, recetas, back_sys):
    mid = f'{INDICE}_rec_{sid}'
    lines = [f'menu_title: {g.q(g.title(g.BG_CHARS["general"], "Recetas · " + titulo))}', 'size: 54']
    lines += abrir_dueno()
    lines.append('items:')
    content_slots = [r * 9 + c for r in range(1, 4) for c in range(1, 8)]
    for n, (rid, rtit, metodo, res, _grid) in enumerate(recetas[:21]):
        slot = content_slots[n]
        it = dict(res)
        it['name'] = '&e' + rtit
        it['lore'] = list(res.get('lore', [])) + [''] + ['&7' + m for m in metodo] + ['', '&e» Clic para ver crafteo']
        lines += g.yaml_item(f'rec_{n}', slot, it, ['[sound] UI_BUTTON_CLICK', f'[openguimenu] {mid}_{rid}'])
    lines += g.yaml_item('volver', 45, dict(material='PAPER', model='astral:ui_r/volver', name='&e&lVolver',
                                            lore=[f'&7Volver a {titulo}']),
                         ['[sound] UI_BUTTON_CLICK', f'[openguimenu] {back_sys}'])
    lines += g.yaml_item('cerrar', 53, dict(material='PAPER', model='astral:ui_r/cerrar', name='&c&lCerrar'),
                         ['[sound] UI_BUTTON_CLICK', '[close]'])
    return mid, '\n'.join(lines) + '\n'


def _pagina_receta_detalle(sid, titulo, rid, rtit, metodo, res, grid, back_list):
    mid = f'{INDICE}_rec_{sid}_{rid}'
    lines = [f'menu_title: {g.q(g.title(g.BG_CHARS["receta_stellarity"], rtit))}', 'size: 54']
    lines += abrir_dueno()
    lines.append('items:')
    for idx, (slot, ing) in enumerate(zip(g.INGREDIENTS, grid)):
        if ing:
            lines += g.yaml_item(f'ing_{idx}', slot, ing)
    lines += g.yaml_item('resultado', g.OUTPUT, res)
    info = dict(material='BOOK', name='&b&lComo se fabrica', lore=g.wrap(['&7' + m for m in metodo], 38))
    for k, slot in enumerate(g.FORGE):
        lines += g.yaml_item(f'metodo_{k}', slot, info if k == 0 else dict(name=info['name'], lore=info['lore'], model='astral:viajes/blank'))
    lines += g.yaml_item('volver', 45, dict(material='PAPER', model='astral:ui_r/volver', name='&e&lVolver',
                                            lore=[f'&7Volver a Recetas de {titulo}']),
                         ['[sound] UI_BUTTON_CLICK', f'[openguimenu] {back_list}'])
    lines += g.yaml_item('cerrar', 53, dict(material='PAPER', model='astral:ui_r/cerrar', name='&c&lCerrar'),
                         ['[sound] UI_BUTTON_CLICK', '[close]'])
    return mid, '\n'.join(lines) + '\n'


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

    # Fila 4: botones interactivos y muestras con items reales
    if sid == 'clanes':
        # Clanes: botones directos SIN comandos para CREAR clan, MI CLAN y VER CLANES
        lines += g.yaml_item(
            'crear_clan', 38,
            dict(material='PAPER', model='astral:ui_r/crear_clan', name='&a&lCrear Clan',
                 lore=['&7Funda tu clan (25.000$) o acepta invitaciones', '&7sin escribir comandos.', '', '&e» Clic para abrir']),
            ['[sound] UI_BUTTON_CLICK', '[close]', '[player] clan crear<delay=3>'],
        )
        lines += g.yaml_item(
            'abrir_sistema', 40,
            dict(material='PAPER', model='astral:items_expansion/menu/clan_estandarte', name='&6&lMi Clan',
                 lore=['&7Abre tu panel de clan (banco, cofre,', '&7misiones, miembros e invitaciones).', '', '&e» Clic para abrir'],
                 glow=True),
            ['[sound] UI_BUTTON_CLICK', '[close]', '[player] clan menu<delay=3>'],
        )
        lines += g.yaml_item(
            'ver_clanes', 42,
            dict(material='PAPER', model='astral:ui_r/ranking', name='&b&lVer Clanes',
                 lore=['&7Lista y ranking semanal de todos', '&7los clanes del servidor.', '', '&e» Clic para abrir']),
            ['[sound] UI_BUTTON_CLICK', '[close]', '[player] clan lista<delay=3>'],
        )
    else:
        if sid in MUESTRAS_EXP:
            m_left, m_right = MUESTRAS_EXP[sid]
            lines += g.yaml_item('muestra_izq', 37, m_left)
            lines += g.yaml_item('muestra_der', 43, m_right)
        if sid in RECETAS_EXP:
            lines += g.yaml_item(
                'recetas', 38,
                dict(material='CRAFTING_TABLE', model='astral:ui_r/recetas', name='&e&lCrafteos y Recetas',
                     lore=['&7Mira los ingredientes reales y como se', '&7fabrica el equipo de este sistema.', '', '&e» Clic para ver recetas']),
                ['[sound] UI_BUTTON_CLICK', f'[openguimenu] {INDICE}_rec_{sid}'],
            )
        abrir = dict(
            material='PAPER',
            model='astral:ui_r/abrir_sistema',
            name='&a&lAbrir ' + titulo,
            lore=['&7Abre la ventana de este sistema ahora.', '', '&e» Clic para abrir'],
            glow=True,
        )
        lines += g.yaml_item('abrir_sistema', 40, abrir, ['[sound] UI_BUTTON_CLICK', '[close]', f'[player] {comando}<delay=3>'])

    # Navegación fila 5: Volver (45), Anterior (47), X/11 (49), Siguiente (51), Cerrar (53)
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


def pagina_sistema_clasica(idx, entry_data, back_menu):
    """09/12 (dueno): la Guia conserva el diseño de antes (fondo general de guia_cofre)."""
    sid, titulo, _short, _after, _mat, _model, comando, que_es, como_consigue, como_usa = entry_data
    name = f'{INDICE}_{sid}'
    total = len(SISTEMAS)
    prev_id = f'{INDICE}_{SISTEMAS[(idx - 1) % total][0]}'
    next_id = f'{INDICE}_{SISTEMAS[(idx + 1) % total][0]}'
    content = [N.card('Que es', que_es, model='astral:ui_r/que_es', material='PAPER'),
               N.card('Como se consigue', como_consigue, model='astral:ui_r/como_consigue', material='PAPER'),
               N.card('Como se usa', como_usa, model='astral:ui_r/como_usa', material='PAPER')]
    if sid == 'clanes':
        for nm, mod, cmd, lore in [('&a&lCrear Clan', 'astral:ui_r/crear_clan', 'clan crear', ['&7Funda tu clan (25.000$).']),
                                   ('&6&lMi Clan', 'astral:items_expansion/menu/clan_estandarte', 'clan menu', ['&7Banco, cofre, misiones y miembros.']),
                                   ('&b&lVer Clanes', 'astral:ui_r/ranking', 'clan lista', ['&7Lista y ranking semanal.'])]:
            content.append((dict(material='PAPER', model=mod, name=nm, lore=lore + ['', '&e» Clic para abrir']),
                            ['[sound] UI_BUTTON_CLICK', '[close]', f'[player] {cmd}<delay=3>']))
    else:
        if sid in MUESTRAS_EXP:
            content += list(MUESTRAS_EXP[sid])
        if sid in RECETAS_EXP:
            content.append((dict(material='CRAFTING_TABLE', model='astral:ui_r/recetas', name='&e&lCrafteos y Recetas',
                                 lore=['&7Ingredientes reales y como se fabrica.', '', '&e» Clic para ver recetas']),
                            ['[sound] UI_BUTTON_CLICK', f'[openguimenu] {INDICE}_rec_{sid}']))
        content.append((dict(material='PAPER', model='astral:ui_r/abrir_sistema', name='&a&lAbrir ' + titulo,
                             lore=['&7Abre la ventana de este sistema ahora.', '', '&e» Clic para abrir'], glow=True),
                        ['[sound] UI_BUTTON_CLICK', '[close]', f'[player] {comando}<delay=3>']))
    body = N.pagina(name, titulo, content, back_menu, prev_id, next_id)
    return name, body


def registrar_paginas_volver(data):
    """Con PUBLICA=True, actualiza PAGINA_DE con las 4 paginas del indice expandido antes de dialog_menus()."""
    if not PUBLICA:
        return
    g.PAGINA_DE.clear()
    for page, chunk in enumerate(grupos_expansion(data)):
        mid = _exp_menu_id(page)
        for entry in chunk:
            if entry['command'].startswith('[openguimenu] '):
                dest = entry['command'].split('[openguimenu] ', 1)[-1].strip()
                if page > 0 or dest in N.PRIVADOS:
                    g.PAGINA_DE[dest] = mid


def menus(data=None):
    """Genera las 4 paginas del indice expandido (guia_astral..4 cuando PUBLICA=True, o guia_astral_exp..4),
    las 11 paginas de sistemas y sus recetas reales."""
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
        body = '\n'.join(lines) + '\n'
        out[mid] = body
        # Alias publico guia_astral_exp..4 (sin open_command duplicado ni requisito ByTrainx) para compatibilidad
        if PUBLICA:
            alias_id = EXP_INDEX if page == 0 else f'{EXP_INDEX}_{page + 1}'
            alias_lines = [l for l in lines if not l.startswith(('open_command:', 'register_command:'))]
            out[alias_id] = '\n'.join(alias_lines) + '\n'

    for idx, entry_data in enumerate(SISTEMAS):
        sid, titulo = entry_data[0], entry_data[1]
        dest = f'{INDICE}_{sid}'
        name, body = pagina_sistema_clasica(idx, entry_data, back_of.get(dest, _exp_menu_id(0)))
        out[name] = body
        if sid in RECETAS_EXP:
            list_id, list_body = _pagina_recetas_lista(sid, titulo, RECETAS_EXP[sid], name)
            out[list_id] = list_body
            for rid, rtit, metodo, res, grid in RECETAS_EXP[sid]:
                d_id, d_body = _pagina_receta_detalle(sid, titulo, rid, rtit, metodo, res, grid, list_id)
                out[d_id] = d_body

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


def preview_indices(source=None, out_dir=None):
    """Renderiza vistas previas PNG de cada pagina del indice expandido (guia_astral_exp..4)."""
    data = g.load() if source is None else source
    from guia_ampliacion import extend_source
    data = extend_source(data)
    groups = grupos_expansion(data)
    out = Path(out_dir) if out_dir else (Path(__file__).resolve().parent.parent / 'build' / 'previews')
    out.mkdir(parents=True, exist_ok=True)
    imgs = []
    for page, chunk in enumerate(groups):
        panel = g.index_panel(chunk, page, len(groups))
        scaled = panel.resize((panel.width * 2, panel.height * 2), Image.Resampling.NEAREST)
        scaled.save(out / f'guia-indice-exp-{page + 1}.png')
        imgs.append(scaled)
    if imgs:
        pw, ph = imgs[0].size
        pad = 16
        sheet = Image.new('RGBA', (pw * 2 + pad * 3, ph * 2 + pad * 3), (20, 18, 28, 255))
        for i, im in enumerate(imgs[:4]):
            sheet.paste(im, (pad + (i % 2) * (pw + pad), pad + (i // 2) * (ph + pad)), im)
        sheet.save(out / 'guia-indice-exp-paginas.png')
    return len(imgs)
