"""Encantamientos públicos de ambas tandas; catálogo compartido por datapack y mesa."""
import json

NUEVOS = {
    'crecimiento': ('Crecimiento', 5, 'armadura', '+1% de vida máxima por nivel y pieza; set V: +20%.'),
    'recuperacion': ('Recuperación', 3, 'armadura', 'La curación fuera de pelea empieza 3 s antes por nivel. Cuenta la mejor pieza.'),
    'ultimo_aliento': ('Último Aliento', 1, 'pechera', 'Un golpe mortal te deja con 10% de vida. Recarga: 5 min. No funciona en PvP.'),
    'matagigantes': ('Matagigantes', 3, 'espada', '+3% de daño por nivel contra mobs de tier mayor que tu tier de Combate.'),
    'ejecutor': ('Ejecutor', 4, 'espada', '+4% de daño por nivel contra enemigos con menos del 30% de vida. Solo el mayor entre esto y Temple.'),
    'combo': ('Combo', 3, 'espada', '+1% por golpe seguido al mismo enemigo, máximo 5/10/15%. Se corta al cambiar de blanco o pasar 2 s.'),
    'alcance': ('Alcance', 2, 'lanza', '+0,25 bloques de alcance de ataque por nivel.'),
    'quiebra': ('Quiebra', 3, 'lanza', 'El mob recibe +3/6/9% de daño de cualquier fuente durante 4 s. Renueva, no acumula.'),
    'renuevo': ('Renuevo', 3, 'cura', 'Cada curado recupera 1% de vida máxima por segundo y nivel durante 3 s. Renueva, no acumula.'),
    'purificar': ('Purificar', 1, 'cura', 'Quita un efecto por curado: wither, veneno, lentitud, debilidad o ceguera, en ese orden.'),
    'escudo_sagrado': ('Escudo Sagrado', 3, 'cura', 'Si el curado ya tenía vida llena, absorbe 5% de su vida máxima por nivel durante 10 s. No acumula.'),
    'amplitud': ('Amplitud', 2, 'estallido', '+0,5 bloques de radio por nivel para la Varita de Estallido.'),
    'concentracion': ('Concentración', 5, 'ofensivo', '+2% de daño de hechizo por nivel si no recibiste daño en los últimos 5 s.'),
    'escarcha': ('Escarcha', 3, 'ofensivo', '10% de aplicar lentitud II durante 2 s al acertar un hechizo. Nunca a jefes.'),
    'francotirador': ('Francotirador', 3, 'arco', '+2% de daño por nivel cada 10 bloques al disparar; máximo +6/12/18%.'),
    'rebote': ('Rebote', 2, 'arco', '15/25% de saltar al enemigo más cercano a 5 bloques con 50% del daño. No vuelve a rebotar.'),
    'rafaga': ('Ráfaga', 3, 'nudillos', 'Cada quinto golpe seguido hace +10/20/30% de daño. Se corta tras 2 s sin pegar.'),
    'puno_hierro': ('Puño de Hierro', 2, 'nudillos', '5/10% de aturdir durante 0,5 s. Nunca a jefes.'),
    'cosecha_almas': ('Cosecha de Almas', 3, 'guadana', 'Matar un mob cura 1/2/3% de vida máxima. Máximo una vez cada 0,5 s.'),
    'barrido_amplio': ('Barrido Amplio', 2, 'guadana', '+0,5 bloques por nivel al radio del tajo de la guadaña.'),
    'sombra': ('Sombra', 3, 'cuchillo', '+5% de daño por nivel al primer golpe a un enemigo si le pegás por la espalda.'),
    'rebote_piedra': ('Rebote de Piedra', 2, 'gomera', 'La piedra pega a 1/2 enemigos adicionales a 4 bloques con 50% del daño.'),
    'prospector': ('Prospector', 3, 'pico', '+2% por nivel de chance de un mineral extra en las Minas Astrales. No sale de las minas.'),
    'lenador_veloz': ('Leñador Veloz', 3, 'hacha', '+5% de XP de Tala por nivel con hacha o motosierra.'),
    'pescador_astral': ('Suerte del Pescador Astral', 3, 'pesca', '+2% por nivel de chance de pescar un material de tu tier (Combate, Arquería o Hechicería: el mayor).'),
    'agilidad': ('Agilidad', 3, 'botas', '+2% de velocidad de movimiento por nivel.'),
    'saqueo_astral': ('Saqueo Astral', 3, 'arma', '+3% de plata por nivel al matar mobs. No aumenta cofres, minas, rankings ni jefes de mazmorra.'),
    'experto': ('Experto', 5, 'pechera', '+2% de XP de habilidades por nivel. Solo cuenta la pechera.'),
}


def generate(files):
    prefix = 'data/astral/function/'
    def fn(name, text):
        files[prefix + name + '.mcfunction'] = text + '\n'
    for key, (name, maximum, kind, _) in NUEVOS.items():
        tag = {'armadura': '#minecraft:enchantable/armor', 'pechera': '#minecraft:enchantable/chest_armor',
               'espada': '#minecraft:enchantable/sharp_weapon', 'lanza': '#minecraft:enchantable/sharp_weapon',
               'cura': '#astral:magia', 'ofensivo': '#astral:magia', 'estallido': '#astral:magia',
               'arco': ['minecraft:bow', 'minecraft:crossbow'], 'nudillos': ['minecraft:paper'],
               'guadana': '#minecraft:hoes', 'cuchillo': '#minecraft:enchantable/sharp_weapon',
               'gomera': ['minecraft:stick'], 'pico': '#minecraft:pickaxes', 'hacha': '#minecraft:axes',
               'pesca': ['minecraft:fishing_rod'], 'botas': '#minecraft:enchantable/foot_armor',
               'arma': '#astral:encnuevos_armas'}[kind]
        files[f'data/astral/enchantment/{key}.json'] = json.dumps(dict(
            description={'text': name, 'color': 'aqua'}, supported_items=tag,
            weight=1, max_level=maximum, min_cost={'base': 999, 'per_level_above_first': 0},
            max_cost={'base': 999, 'per_level_above_first': 0}, anvil_cost=8,
            slots=['armor'] if kind in ('armadura', 'pechera', 'botas') else ['hand'] if kind == 'nudillos' else ['mainhand'], effects={}), ensure_ascii=False)
    files['data/astral/tags/item/encnuevos_armas.json'] = json.dumps({'values': [
        '#minecraft:enchantable/sharp_weapon', '#minecraft:hoes', 'minecraft:bow', 'minecraft:crossbow',
        'minecraft:trident', 'minecraft:mace', 'minecraft:paper', 'minecraft:stick', 'minecraft:carrot_on_a_stick']})
    if 'function astral:encnuevos/load' not in files[prefix + 'load.mcfunction']:
        files[prefix + 'load.mcfunction'] += '\nfunction astral:encnuevos/load\n'
    fn('encnuevos/load', 'scoreboard objectives add astral.encnuevos dummy\n'
       'execute unless score #pub astral.encnuevos matches -1..1 run scoreboard players set #pub astral.encnuevos 1')
    for name, value in [('apagar', -1), ('publico', 1)]:
        fn('encnuevos/' + name, f'scoreboard players set #pub astral.encnuevos {value}')
    cast = prefix + 'spell/cast.mcfunction'
    bonus = []
    for level in range(1, 6):
        bonus.append(f'execute unless score #pub astral.encnuevos matches -1 if entity @s[tag=astral.concentrado] if items entity @s weapon.mainhand *[minecraft:enchantments~[{{enchantments:"astral:concentracion",levels:{level}}}]] run scoreboard players add #pct astral.tmp {200*level}')
    anchor = 'scoreboard players set #mej astral.tmp 100'
    assert anchor in files[cast]
    if 'enchantments:"astral:concentracion"' not in files[cast]:
        files[cast] = files[cast].replace(anchor, '\n'.join(bonus) + '\n' + anchor)


def delivery():
    # La primera entrega queda como antecedente; regenerar siempre la entrega vigente.
    from deploy_encnuevos_tanda2 import prepare, delivery as latest
    prepare()
    latest()


if __name__=='__main__':
    delivery()
