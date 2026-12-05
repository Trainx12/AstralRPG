"""Balance, migracion sin reemplazar inventarios y reglas de las mazmorras."""
import json
from santuario_azeroth import BUKKIT_WORLD as SANCTUARY_BUKKIT_WORLD, ARRIVAL as SANCTUARY_ARRIVAL, ARRIVAL_YAW as SANCTUARY_YAW, ARRIVAL_SPREAD as SANCTUARY_SPREAD
from pathlib import Path
from items import mejora_de
from minijuegos import parkour_worlds, arena_worlds

ROOT=Path(__file__).resolve().parent.parent
from instancias import expand, expand_map
# expand suma las 6 copias de cada mazmorra (instancias.py).
DUNGEONS=expand(('bosque','tumba','mina','cumbre','forja','santuario',
          # mundos actuales de Cumbre, Forja y Santuario (08/11/2026)
          'cumbre_hielo','forja_volcano','santuario_interstellar','santuario_azeroth',SANCTUARY_BUKKIT_WORLD))
from infinita import WORLDS as INFINITA
DUNGEONS=DUNGEONS+tuple(INFINITA)
PROTECTED=('lobby',)+DUNGEONS+('cavernas','reino','exp_desierto','exp_hielo','exp_santuario')
# 30/11 pedido del dueno: morir en el End del Survival no hace perder las cosas (sin tumba).
CONSERVAR=('world_the_end',)
# Altura absoluta de rescate. Mina tiene salas bajo Y=0; no usar el mismo limite.
RESCUE_HEIGHTS=expand_map({'lobby':60, 'bosque':0, 'tumba':0, 'mina':-60,
                'cumbre':0, 'forja':0, 'santuario':0, 'santuario_azeroth':0, SANCTUARY_BUKKIT_WORLD:0})
RESCUE_HEIGHTS.update({w:40 for w in INFINITA})  # Mazmorra Infinita: caer = volver al spawn

def apply(files,items,versions,old_preds):
    # versions: id -> version propia (apilables: item_versions.json; resto ITEM_VERSION); old_preds: selectores de item viejo (build.py)
    def fn(name,lines):files[f'data/astral/function/{name}.mcfunction']='\n'.join(lines)+'\n'
    slots=[f'container.{n}' for n in range(36)]+['armor.head','armor.chest','armor.legs','armor.feet','weapon.offhand']
    for iid,item in items.items():
        components={k:v for k,v in item['components'].items() if k!='minecraft:enchantments'}
        modifier=[{'function':'minecraft:set_components','components':components}]
        enchant=dict(item['components'].get('minecraft:enchantments',{}))
        if iid.startswith('taladro_'):
            enchant['excellentenchants:tunnel']=0
        if enchant:modifier.append({'function':'minecraft:set_enchantments','enchantments':enchant,'add':False})
        files[f'data/astral/item_modifier/upgrade/{iid}.json']=json.dumps(modifier,ensure_ascii=False)
    for slot in slots:
        lines=[]
        for iid,item in items.items():
            selector=f'*[minecraft:custom_data~{{astral:{{id:"{iid}"}}}},!minecraft:custom_data~{{astral:{{v:{versions[iid]}}}}}]'
            if item.get('mejorable'):
                mej=mejora_de(iid, item['kind'])
                for level in range(1,11):
                    upgraded=selector[:-1]+f',minecraft:enchantments~[{{enchantments:"astral:{mej}",levels:{level}}}]]'
                    lines.append(f'execute if items entity @s {slot} {upgraded} run return run item modify entity @s {slot} astral:upgrade/{iid}/{level}')
            lines.append(f'execute if items entity @s {slot} {selector} run return run item modify entity @s {slot} astral:upgrade/{iid}')
        fn('upgrade/slot/'+slot.replace('.','_'),lines)
    # Reparacion puntual incluso en v15; no reconstruye items ni toca mejoras.
    helmet_old='*[minecraft:custom_data~{astral:{id:"carnivora_helmet"}},minecraft:equippable~{asset_id:"astral:carnivora"}]'
    files['data/astral/item_modifier/carnivora_head.json']=json.dumps({
        'function':'minecraft:set_components','components':{'minecraft:equippable':{'slot':'head'}}})
    fn('upgrade/carnivora_head',[
        f'execute unless items entity @s container.* {helmet_old} unless items entity @s armor.head {helmet_old} unless items entity @s weapon.offhand {helmet_old} run return 0',
    ]+[f'execute if items entity @s {slot} {helmet_old} run item modify entity @s {slot} astral:carnivora_head' for slot in slots])
    wand_old='*[minecraft:custom_data~{astral:{id:"varita_curacion"}},!minecraft:item_model="astral:varita_curacion"]'
    files['data/astral/item_modifier/varita_curacion_modelo.json']=json.dumps({
        'function':'minecraft:set_components','components':{
            'minecraft:item_model':'astral:varita_curacion', 'minecraft:enchantment_glint_override':False}})
    fn('upgrade/varita_curacion_modelo',[
        f'execute unless items entity @s container.* {wand_old} unless items entity @s weapon.offhand {wand_old} run return 0',
    ]+[f'execute if items entity @s {slot} {wand_old} run item modify entity @s {slot} astral:varita_curacion_modelo'
       for slot in slots])
    # 24/11 (dueno): taladros viejos sin golpe de pico (todo item trae swing_animation por defecto: comparar con none); solo cambia ese componente (no toca encantamientos ni gemas).
    drill_old='*[minecraft:custom_data~{astral:{tool:"drill"}},!minecraft:swing_animation={type:"none"}]'
    files['data/astral/item_modifier/taladro_sin_golpe.json']=json.dumps({
        'function':'minecraft:set_components','components':{'minecraft:swing_animation':{'type':'none'}}})
    fn('upgrade/taladro_sin_golpe',[
        f'execute unless items entity @s container.* {drill_old} unless items entity @s weapon.offhand {drill_old} run return 0',
    ]+[f'execute if items entity @s {slot} {drill_old} run item modify entity @s {slot} astral:taladro_sin_golpe'
       for slot in slots])
    # 26/11 (dueno): Nudillos de Rubi pasan a la mano secundaria con +% de dano (antes +2.000 fijo en la principal).
    # 27/11: migrar tambien el +10%; los +25% correctos no vuelven a escribirse.
    gloves_old='*[minecraft:custom_data~{astral:{id:"guantes_meteoro"}},!minecraft:attribute_modifiers~{modifiers:{contains:[{id:"astral:guantes_meteoro",type:"minecraft:attack_damage",amount:0.25d,operation:"add_multiplied_total",slot:"offhand"}]}}]'
    gc=items['guantes_meteoro']['components']
    files['data/astral/item_modifier/guantes_mano_secundaria.json']=json.dumps({
        'function':'minecraft:set_components','components':{k:gc[k] for k in (
            'minecraft:item_name','minecraft:lore','minecraft:attribute_modifiers','minecraft:tooltip_display') if k in gc}},
        ensure_ascii=False)
    files['data/astral/item_modifier/guantes_mano_secundaria.json']=json.dumps([
        json.loads(files['data/astral/item_modifier/guantes_mano_secundaria.json']),
        {'function':'minecraft:copy_custom_data','source':{'type':'minecraft:storage','source':'astral:guantes_upgrade'},
         'ops':[{'source':'requirements','target':'PublicBukkitValues."auraskills:item_requirements"','op':'replace'}]}],ensure_ascii=False)
    fn('upgrade/guantes_mano_secundaria',[
        f'execute unless items entity @s container.* {gloves_old} unless items entity @s weapon.offhand {gloves_old} run return 0',
        'data modify storage astral:guantes_upgrade requirements set value {"auraskills:fighting":16}',
    ]+[f'execute if items entity @s {slot} {gloves_old} run item modify entity @s {slot} astral:guantes_mano_secundaria'
       for slot in slots])
    # 29/11 (dueno): no se gastaba nada. La Forja borraba el componente damage ("!minecraft:damage") y sin el el juego
    # trata el objeto como irrompible. Equipo que ya tienen: durabilidad de 12 mazmorras, contador en 0 y ficha
    # (nombre + lore) de nuevo para que "Durabilidad" diga el numero real. Taladros y motosierras: indestructibles.
    from balance_equipo import ARMOR_MIN, WEAPON_MIN
    nub='!minecraft:unbreakable'
    dur_preds=[
        (f'*[minecraft:custom_data~{{astral:{{type:"armor"}}}},{nub},!minecraft:max_damage={ARMOR_MIN}]','desgaste_armadura'),
        (f'*[minecraft:custom_data~{{astral:{{type:"weapon"}}}},minecraft:max_damage,{nub},!minecraft:max_damage={WEAPON_MIN}]','desgaste_arma'),
        (f'*[minecraft:custom_data~{{astral:{{type:"staff"}}}},{nub},!minecraft:max_damage={WEAPON_MIN}]','desgaste_arma'),
        ('*[minecraft:custom_data~{astral:{type:"tool"}},!minecraft:unbreakable]','desgaste_herramienta'),
        (f'*[minecraft:custom_data~{{astral:{{}}}},minecraft:max_damage,!minecraft:damage,{nub}]','desgaste_cero'),
    ]
    files['data/astral/item_modifier/desgaste_armadura.json']=json.dumps({'function':'minecraft:set_components',
        'components':{'minecraft:max_damage':ARMOR_MIN,'minecraft:damage':0}})
    files['data/astral/item_modifier/desgaste_arma.json']=json.dumps({'function':'minecraft:set_components',
        'components':{'minecraft:max_damage':WEAPON_MIN,'minecraft:damage':0}})
    files['data/astral/item_modifier/desgaste_herramienta.json']=json.dumps({'function':'minecraft:set_components',
        'components':{'minecraft:unbreakable':{}}})
    files['data/astral/item_modifier/desgaste_cero.json']=json.dumps({'function':'minecraft:set_components',
        'components':{'minecraft:damage':0}})
    def nbt_path(slot):
        if slot.startswith('container.'):return f'Inventory[{{Slot:{slot.split(".")[1]}b}}]'
        return 'equipment.'+{'armor.head':'head','armor.chest':'chest','armor.legs':'legs','armor.feet':'feet','weapon.offhand':'offhand'}[slot]
    gate=' '.join(f'unless items entity @s {grp} {pred}' for pred,_ in dur_preds for grp in ('container.*','armor.*','weapon.offhand'))
    dl=[f'execute {gate} run return 0']
    for slot in slots:
        name=slot.replace('.','_')
        any_old=[f'execute if items entity @s {slot} {pred} run tag @s add astral.durfix' for pred,_ in dur_preds]  # incluye lo que sale de la Forja vieja sin damage
        fn(f'upgrade/desgaste/{name}',['tag @s remove astral.durfix']+any_old+[
            f'execute if items entity @s {slot} {pred} run item modify entity @s {slot} astral:{mod}' for pred,mod in dur_preds]+[
            'execute if entity @s[tag=astral.durfix] run function astral:upgrade/desgaste_ficha '
            + json.dumps({'slot':slot,'path':nbt_path(slot)}).replace('"slot"','slot').replace('"path"','path'),
            'tag @s remove astral.durfix'])
        # Cada linea vuelve a mirar el slot: despues del arreglo ya no coincide y no se repite.
        dl+=[f'execute if items entity @s {slot} {pred} run function astral:upgrade/desgaste/{name}' for pred,_ in dur_preds]
    fn('upgrade/desgaste',dl)
    # Nivel de mejora del Herrero (arma, armadura o taladro) para elegir la ficha correcta (ficha/<id>/<nivel>).
    fn('upgrade/desgaste_ficha',[
        '$data modify storage astral:tmp durfix set value {slot:"$(slot)",id:"",L:0}',
        '$data modify storage astral:tmp durfix.id set from entity @s $(path).components."minecraft:custom_data".astral.id',
        '$execute store result score #la astral.tmp run data get entity @s $(path).components."minecraft:enchantments"."astral:mejora_arma"',
        '$execute store result score #lb astral.tmp run data get entity @s $(path).components."minecraft:enchantments"."astral:mejora_armadura"',
        '$execute store result score #lc astral.tmp run data get entity @s $(path).components."minecraft:enchantments"."astral:mejora_taladro"',
        'scoreboard players operation #la astral.tmp += #lb astral.tmp',
        'scoreboard players operation #la astral.tmp += #lc astral.tmp',
        'execute store result storage astral:tmp durfix.L int 1 run scoreboard players get #la astral.tmp',
        'function astral:upgrade/desgaste_ficha2 with storage astral:tmp durfix'])
    fn('upgrade/desgaste_ficha2',['$item modify entity @s $(slot) astral:ficha/$(id)/$(L)'])
    fn('upgrade/check',['function astral:upgrade/carnivora_head', 'function astral:upgrade/varita_curacion_modelo',
                        'function astral:upgrade/taladro_sin_golpe', 'function astral:upgrade/guantes_mano_secundaria',
                        'function astral:upgrade/desgaste']+[
        f'execute if items entity @s {slot} {old} run function astral:upgrade/slot/{slot.replace(".","_")}'
        for slot in slots for old in old_preds])
    # El impulso lo aplica Skript con velocidad real; el datapack solo valida el objeto y solicita el uso.
    fn('grapple/use',['tag @s add astral.grapple.request'])
    fn('grapple/tick',['scoreboard players reset @s astral.grap'])
    fn('grapple/realistic_check',[
        'tag @s remove astral.realistic.held',
        'execute if items entity @s weapon.mainhand minecraft:fishing_rod[minecraft:custom_data~{astral:{id:"gancho_realista"}}] run tag @s add astral.realistic.held'])
    hook=json.loads(files['data/astral/enchantment/gancho.json']);hook['effects']={}
    files['data/astral/enchantment/gancho.json']=json.dumps(hook)
    output=ROOT/'build/gameplay';output.mkdir(parents=True,exist_ok=True)
    generate_action_bar(output)
    (output/'astral_gameplay.sk').write_text(script(),encoding='utf-8')
    commands=[]
    for world in PROTECTED:
        if 'santuario_azeroth' in world:
            continue  # esta dimension pertenece al datapack, no a Multiverse
        commands += [f'mv gamerule set minecraft:keep_inventory true {world}']
    commands += ['execute in minecraft:santuario_azeroth run gamerule minecraft:keep_inventory true']
    commands += [f'mv gamerule set minecraft:keep_inventory true {world}' for world in CONSERVAR]
    for world in DUNGEONS:
        if world.startswith('santuario_azeroth'):
            continue  # WorldGuard identifica el nombre Bukkit
        commands += [f'rg flag -w {world} __global__ block-break deny',
                     f'rg flag -w {world} __global__ block-place deny',
                     f'rg flag -w {world} __global__ build deny',
                     # 26/11/2026: build deny tambien bloqueaba pegarle a jefes IRON_GOLEM (WorldGuard los toma
                     # como animales): el Coloso Musgoso quedaba con la vida llena.
                     f'rg flag -w {world} __global__ damage-animals allow']
    for world in arena_worlds():
        commands += [f'rg flag -w {world} __global__ block-break deny',
                     f'rg flag -w {world} __global__ block-place deny',
                     f'rg flag -w {world} __global__ build deny']
        # 23/11/2026: que nada indirecto rompa la arena (fuego, mobs, pisoteo, escarcha).
        commands += [f'rg flag -w {world} __global__ {flag} deny'
                     for flag in ('fire-spread', 'lava-fire', 'enderman-grief', 'ravager-grief',
                                  'block-trampling', 'leaf-decay', 'frosted-ice-form',
                                  'snowman-trails', 'crop-growth', 'vine-growth')]
    commands += ['lp group default permission set axgraves.allowgraves true']
    (output/'comandos.txt').write_text('\n'.join(commands)+'\n',encoding='utf-8')

def generate_action_bar(output):
    # Defensa directa: evita depender de claves de mensaje adicionales en AuraSkills.
    block = {
        'idle': '{{action_bar.hp_display}}      <green>%objective_score_astraldef%❈ Defensa      {{action_bar.mana_display}}',
        'hp_display': '<red>{hp}/{max_hp}❤',
        'mana_display': '<aqua>{mana}/{max_mana}✎ Maná',
        'xp': '{{action_bar.hp_display}}  <gold>{xp_gained} {skill} {{units.xp}} <gray>({current_xp}/{level_xp} {{units.xp}})  {{action_bar.mana_display}}',
        'maxed': '{{action_bar.hp_display}}  <gold>{xp_gained} {skill} {{units.xp}} <gray>({{ui.maxed}})  {{action_bar.mana_display}}',
        'ability': '{message}',
        'boss_bar_xp': '<gold>{xp_gained} {skill} {{units.xp}} <gray>({percent}%)',
        'boss_bar_maxed': '<gold>{xp_gained} {skill} {{units.xp}} <gray>({{ui.maxed}})',
        'boss_bar_income': '<gold>{xp_gained} {skill} {{units.xp}} <gray>({percent}%) <green>(+${income})',
        'boss_bar_income_maxed': '<gold>{xp_gained} {skill} {{units.xp}} <gray>({{ui.maxed}}) <green>(+${income})',
    }
    from escala import MANA_BASE, REGEN_BASE
    # Mana base y regeneracion de AuraSkills (referencia Hypixel): se editan a mano en el server.
    (output/'AuraSkills').mkdir(parents=True,exist_ok=True)
    (output/'AuraSkills/stats-mana.txt').write_text(
        'plugins/AuraSkills/stats.yml (seccion traits:), despues "skills reload":\n'
        f'  auraskills/max_mana:\n    base: {MANA_BASE}\n'
        f'  auraskills/mana_regen:\n    base: {REGEN_BASE}\n'
        'Sale de datapack-src/escala.py (MANA_BASE, REGEN_BASE). mana_regen = mana por segundo.\n',encoding='utf-8')
    path=output/'AuraSkills/global-action_bar.yml'
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text('action_bar:\n'+''.join(f'  {key}: '+json.dumps(value,ensure_ascii=False)+'\n' for key,value in block.items()),encoding='utf-8')

# Arenas PvP (15/11/2026, pedido del dueno): las armas tienen stats propias contra jugadores. Cada golpe saca un
# porcentaje de la vida maxima del que lo recibe. Depende de:
# - el tipo de arma (PVP_PCT),
# - el tier del arma contra el tier de la armadura del otro (sale de su Defensa): x1,15 por cada tier de diferencia,
#   entre x0,4 y x2,5 (un T10 contra un T5 pega el doble; un T5 contra un T10, la mitad),
# - un tope por golpe (sin muertes de un golpe por Ejecucion, hechizos o habilidades).
# Mismo tier: ~11 golpes de espada para matar.
PVP_PCT = {'espada': 9.0, 'hacha': 11.0, 'lanza': 9.5, 'flecha': 7.5, 'hechizo': 8.5, 'otro': 6.0}
PVP_PASO = 1.15
PVP_MIN, PVP_MAX = 0.4, 2.5
PVP_TOPE = 25.0      # % maximo de la vida por golpe
PVP_SURVIVAL = ('world', 'world_nether', 'world_the_end')   # 02/12: PvP abierto en el Survival


def pvp():
    """Arena PvP: dano en % de la vida del rival (ver PVP_PCT); reemplaza la division por FACTOR_ARMA."""
    from escala import DEFENSA_SET, HECHIZO_PERFORA
    tiers = chr(10).join(f'    if scoreboard tags of {{_a}} contains "astral.ht{t}":' + chr(10) + f'        return {t}' for t in range(10, 0, -1))
    # Tier de armadura por la Defensa: el mas alto cuyo set completo (90%) ya alcanza.
    armadura = chr(10).join(f'    if {{_d}} >= {round(DEFENSA_SET[t] * 0.9)}:' + chr(10) + f'        return {t}' for t in range(10, 0, -1))
    perfora = '    if {_causa} contains "magic":\n' + '\n'.join(
        f'        if scoreboard tags of victim contains "astral.spell.hit{i}":\n            set {{_pct}} to {{_pct}} * {factor}'
        for i, factor in enumerate(HECHIZO_PERFORA, 1))
    # 02/12 (dueno): PvP tambien en el Survival, con el mismo dano en % que las arenas (si no, un arma Astral mata de un golpe).
    arenas = ' or '.join(f'"{w}"' for w in (*arena_worlds(), *PVP_SURVIVAL))
    p = PVP_PCT
    return f'''# Arena PvP: stats propias contra jugadores (gameplay.py PVP_PCT). Corre al final, despues de la defensa.
function astral_pvp_tier(a: player) :: number:
{tiers}
    return 0

function astral_pvp_armadura(d: number) :: number:
{armadura}
    return 0

on damage of player with priority highest:
    attacker is a player
    name of world of victim is {arenas}
    set {{_pct}} to {p['otro']}
    set {{_tool}} to "%type of attacker's tool%"
    set {{_causa}} to "%damage cause%"
    if {{_tool}} contains "sword":
        set {{_pct}} to {p['espada']}
    if {{_tool}} contains "trident":
        set {{_pct}} to {p['lanza']}
    if {{_tool}} contains "axe":
        if {{_tool}} does not contain "pickaxe":
            set {{_pct}} to {p['hacha']}
    if {{_causa}} contains "magic":
        set {{_pct}} to {p['hechizo']}
    if {{_causa}} contains "projectile":
        set {{_pct}} to {p['flecha']}
    set {{_dif}} to astral_pvp_tier(attacker) - astral_pvp_armadura(astral_defensa(victim))
    set {{_f}} to {PVP_PASO} ^ {{_dif}}
    if {{_f}} < {PVP_MIN}:
        set {{_f}} to {PVP_MIN}
    if {{_f}} > {PVP_MAX}:
        set {{_f}} to {PVP_MAX}
    set {{_pct}} to {{_pct}} * {{_f}}
    # Asesino por la espalda (AstralClases pone la etiqueta en ese golpe; clases.ASESINO['espalda_pvp_pct']).
    if scoreboard tags of attacker contains "astral.espalda":
        set {{_pct}} to {{_pct}} * {1 + __import__('clases').ASESINO['espalda_pvp_pct'] / 100}
    if {{_pct}} > {PVP_TOPE}:
        set {{_pct}} to {PVP_TOPE}
{perfora}
    set damage to (max health of victim) * {{_pct}} / 100
'''


REGEN_COMIDA = 0.2   # fraccion de la regeneracion natural por comida (1 = como vanilla en proporcion)


def vida():
    """Escala de vida (escala.py): mobs con tier pegan DANO_GOLPE; lo demas, en proporcion a la vida."""
    from escala import (DANO_MOB, DANO_JEFE, DANO_JEFE_MUNDO, TIER_MAZMORRA, FACTOR_JEFE_DURO,
                        FACTOR_JEFE_MUNDO_DURO, JEFES_DUROS_PRUEBA)
    # 30/11 "jefes duros" (escala.py): factor extra para jefes de mazmorra T4/T5 (sin astral.mt#) y jefes del Survival.
    duros = '\n'.join(f'    if {{_n}} is "{w}" or "minecraft:{w}" or "world_minecraft_{w}":\n        return {FACTOR_JEFE_DURO[t]}'
                      for w, t in TIER_MAZMORRA.items() if FACTOR_JEFE_DURO[t] != 1)
    duros += f'\n    if {{_n}} is "{SANCTUARY_BUKKIT_WORLD}":\n        return {FACTOR_JEFE_DURO[5]}'
    # Jefes del Survival (astral.jmN, 26/11): su propia escala por tier, antes que la de los mobs con tier.
    tiers = '\n'.join(f'    if {{_e}} has scoreboard tag "astral.jm{t}":\n        return {DANO_JEFE_MUNDO[t]}'
                      for t in range(10, 0, -1)) + '\n' + '\n'.join(f'    if scoreboard tags of {{_e}} contains "astral.mt{t}":\n        return {DANO_MOB[t]}'
                      for t in range(10, 0, -1))
    # Las dimensiones del datapack se llaman world_minecraft_<dim> en Bukkit (el Santuario y sus copias).
    # Jefes de mazmorra (sin tier): escala propia DANO_JEFE (23/11); los mobs con tier usan DANO_MOB.
    mundos = '\n'.join(f'    if {{_n}} is "{w}" or "minecraft:{w}" or "world_minecraft_{w}":\n        return {DANO_JEFE[t]}'
                       for w, t in TIER_MAZMORRA.items())
    mundos += f'\n    if {{_n}} is "{SANCTUARY_BUKKIT_WORLD}":\n        return {DANO_JEFE[5]}'
    # Snapshot del jefe al aparecer: no volver a escalarlo al entrar un companero tarde.
    tiers = '\n'.join(f'    if {{_e}} has scoreboard tag "astral.rmjt{t}":\n        return {DANO_JEFE[t]}'
                      for t in range(10, 0, -1)) + '\n' + tiers
    duros = '\n'.join(f'    if {{_e}} has scoreboard tag "astral.rmjt{t}":\n        return {FACTOR_JEFE_DURO[t]}'
                      for t in range(10, 0, -1)) + '\n' + duros
    mundos += f'\n    if {{_n}} is "fosa" or "fosa_2" or "fosa_3":\n        return {DANO_JEFE[3]}'
    from santuario_dificultad import damage_functions
    return damage_functions() + r'''
# Escala de vida (escala.py, referencia Hypixel): el jugador tiene 100 de vida base y la armadura suma mucho.
# - Mob con tier (astral.mt#): su golpe, flecha o explosion x DANO_MOB del tier.
# - Mob sin tier dentro de una mazmorra (jefes de MythicMobs): x DANO_MOB del tier de la mazmorra.
# - Todo lo demas (caidas, lava, ahogo, mobs sin tier, PvP): x (vida maxima / 20), como en vanilla.
function astral_dano_tier(e: entity) :: number:
__TIERS__
    return 0

# 30/11 Jefes duros (oculto): solo ByTrainx hasta /jefesduros publico.
function astral_jefes_duros(p: player) :: boolean:
    if {astral.jefesduros.publico} is true:
        return true
    if name of {_p} is "__DUROS_PRUEBA__":
        return true
    return false

function astral_duro_factor(e: entity, w: world) :: number:
    loop 10 times:
        if {_e} has scoreboard tag "astral.jm%loop-number%":
            return __DURO_MUNDO__
    loop 10 times:
        if scoreboard tags of {_e} contains "astral.mt%loop-number%":
            return 1
    set {_n} to name of {_w}
__DUROS__
    return 1

command /jefesduros [<text>]:
    permission: op
    trigger:
        if arg-1 is "publico":
            set {astral.jefesduros.publico} to true
            execute console command "scoreboard players set #pub astral.jefesduros 1"
            send "&aJefes duros ABIERTOS a todos." to sender
        else if arg-1 is "privado":
            delete {astral.jefesduros.publico}
            execute console command "scoreboard players set #pub astral.jefesduros 0"
            send "&eJefes duros solo para __DUROS_PRUEBA__." to sender
        else if {astral.jefesduros.publico} is true:
            send "&7/jefesduros publico | privado (ahora: publico)" to sender
        else:
            send "&7/jefesduros publico | privado (ahora: privado)" to sender

function astral_dano_mundo(w: world) :: number:
    set {_n} to name of {_w}
__MUNDOS__
    return 0

# Defensa Astral del jugador (etiquetas astral.db0..db11 del datapack, en binario).
function astral_defensa(p: player) :: number:
    set {_d} to 0
    set {_v} to 1
    loop 12 times:
        if scoreboard tags of {_p} contains "astral.db%loop-number - 1%":
            add {_v} to {_d}
        set {_v} to {_v} * 2
    return {_d}

on damage of player with priority high:
    delete {-astral.dmgx::%uuid of victim%}
    set {_k} to (max health of victim) / 10
    if attacker is set:
        if attacker is not a player:
            set {_m} to astral_dano_tier(attacker)
            if {_m} is 0:
                set {_m} to astral_dano_mundo(world of victim)
            if {_m} > 0:
                set {_skill} to true
                if astral_jefes_duros(victim) is true:
                    set {_m} to {_m} * astral_duro_factor(attacker, world of victim)
                set {_m} to {_m} * astral_encuentro_factor(attacker)
                set {_k} to {_m}
        # Defensa (Hypixel): golpes, flechas, explosiones y PvP x 100 / (defensa + 100).
        set {_d} to astral_defensa(victim)
        if {_k} > 1:
            set damage to damage * {_k}
        if {_d} > 0:
            set damage to damage * 100 / ({_d} + 100)
        if {_skill} is true:
            set {-astral.dmgx::%uuid of victim%} to damage
        stop
    if {_k} > 1:
        set damage to damage * {_k}

# 30/11 (dueno: "ni me hacian nada los ataques a distancia de ningun jefe"): MythicMobs (basedamage/damage de las
# skills: disparo, golpe al piso, meteoro, embestida...) vuelve a poner SU dano despues de este handler, y quedaba
# sin la escala del tier (medido en Paper: 520 calculado -> 9,7 aplicado). Al final (monitor) se repone lo calculado.
# Correccion publica; el balance oculto ya se aplico una sola vez en high.
on damage of player with priority monitor:
    set {_x} to {-astral.dmgx::%uuid of victim%}
    delete {-astral.dmgx::%uuid of victim%}
    {_x} is set
    event is not cancelled
    damage > 0
    if damage < {_x} / 2:
        set damage to {_x}

# Regeneracion natural, pociones y robo de vida: tambien en proporcion a la vida maxima.
on heal of player:
    heal reason is not custom
    set {_k} to (max health of player) / 10
    # 15/11/2026: la regeneracion por comida (saturacion) era como vanilla, hasta 10% de la vida por segundo
    # y con comida el jugador era casi inmortal. Ahora rinde __REGEN_COMIDA__ de eso (mobs del survival incluidos).
    if "%heal reason%" contains "satiat":
        set {_k} to {_k} * __REGEN_COMIDA__
    if {_k} > 1:
        set heal amount to heal amount * {_k}
'''.replace('__REGEN_COMIDA__', str(REGEN_COMIDA)).replace('__TIERS__', tiers).replace('__MUNDOS__', mundos)        .replace('__DUROS__', duros).replace('__DURO_MUNDO__', str(FACTOR_JEFE_MUNDO_DURO)).replace('__DUROS_PRUEBA__', JEFES_DUROS_PRUEBA)


def indicador():
    """Numeros de dano y vida del mob (reemplaza DamageIndicator).

    El dano y la vida reales son chicos (sin miles de corazones); lo que se ve es lo real
    x FACTOR_MOSTRADO del tier del mob (etiqueta astral.mt# que pone el datapack).
    """
    from escala import FACTOR_MOSTRADO
    factores = '\n'.join(f'    if scoreboard tags of {{_e}} contains "astral.mt{t}":\n        return {round(FACTOR_MOSTRADO[t], 4)}'
                         for t in range(1, 11))
    return r'''
# Indicador de dano: "-2.500" y la vida del mob, en numeros del tier (escala.py).
function astral_factor(e: entity) :: number:
__FACTORES__
    return 1

function astral_fmt(n: number) :: text:
    set {_n} to floor({_n})
    set {_out} to ""
    while {_n} >= 1000:
        set {_r} to mod({_n}, 1000)
        if {_r} < 10:
            set {_out} to ".00%{_r}%%{_out}%"
        else if {_r} < 100:
            set {_out} to ".0%{_r}%%{_out}%"
        else:
            set {_out} to ".%{_r}%%{_out}%"
        set {_n} to floor({_n} / 1000)
    return "%{_n}%%{_out}%"

function astral_dim(w: world) :: text:
    set {_name} to name of {_w}
    if {_name} contains ":":
        return {_name}
    if {_name} is "world":
        return "minecraft:overworld"
    if {_name} is "world_nether":
        return "minecraft:the_nether"
    if {_name} is "world_the_end":
        return "minecraft:the_end"
    return "minecraft:%{_name}%"

on uncancelled damage of living entity with priority monitor:
    victim is not a player
    attacker is a player
    set {_f} to astral_factor(victim)
    set {_real} to final damage * 2
    if {_real} <= 0:
        stop
    set {_vida} to (health of victim * 2) - {_real}
    if {_vida} < 0:
        set {_vida} to 0
    set {_v} to astral_fmt({_vida} * {_f})
    set {_max} to astral_fmt(max health of victim * 2 * {_f})
    set {_color} to "&f"
    if damage cause is lightning:
        set {_color} to "&b"
    else if damage cause is entity explosion or block explosion:
        set {_color} to "&6"
    else if damage cause is projectile:
        set {_color} to "&e"
    # Ventana fija desde la creacion: los golpes agrupados no prolongan los 2 ticks.
    # time lived usa ticks del mob (tambien con TPS bajos); todo queda en memoria.
    set {_id} to uuid of victim
    set {_e} to {-astral_num::%{_id}%::cartel}
    if {_e} is set:
        if {_e} is valid:
            set {_edad} to time lived of victim - {-astral_num::%{_id}%::creado}
            if {_edad} <= 2 ticks:
                set {_juntar} to true
    if {_juntar} is true:
        add {_real} * {_f} to {-astral_num::%{_id}%::total}
    else:
        set {_paso} to {-astral_num::%{_id}%::paso}
        if {_paso} is not set:
            set {_paso} to 0
        set {-astral_num::%{_id}%::paso} to mod({_paso} + 1, 4)
        set {_posd} to location of victim
        # La vida esta a +2.7; el dano empieza a +3.3 y solo sube.
        add 3.3 + {_paso} * 0.3 to y-coordinate of {_posd}
        set {_lado} to 0.6
        if mod({_paso}, 2) is 0:
            set {_lado} to -0.6
        add {_lado} to x-coordinate of {_posd}
        spawn a text display at {_posd}
        set {_e} to last spawned entity
        prevent {_e} from persisting
        set billboard of {_e} to center
        make {_e} visible through walls
        apply drop shadow to {_e}
        set color of {_e} to rgb(0, 0, 0, 0)
        add "astral.dmgv" to scoreboard tags of {_e}
        set teleport duration of {_e} to 19 ticks
        set {-astral_num::%{_id}%::cartel} to {_e}
        set {-astral_num::%{_id}%::total} to {_real} * {_f}
        set {-astral_num::%{_id}%::color} to {_color}
        set {-astral_num::%{_id}%::creado} to time lived of victim
        set {-astral_num::%{_id}%::vivos::%uuid of {_e}%} to {_e}
    set {_dano} to astral_fmt({-astral_num::%{_id}%::total})
    set {_color} to {-astral_num::%{_id}%::color}
    set text of {_e} to colored "%{_color}%&l-%{_dano}%"

    # Un solo cartel de vida por UUID; cada golpe renueva su vencimiento en memoria.
    set {_id} to uuid of victim
    set {_hp} to {-astral_hpd::%{_id}%}
    if {_hp} is set:
        if {_hp} is not valid:
            delete {-astral_hpd::%{_id}%}
            delete {-astral_hpd_marca::%{_id}%}
            delete {_hp}
    if {_vida} <= 0:
        if {_hp} is set:
            kill {_hp}
        delete {-astral_hpd::%{_id}%}
        delete {-astral_hpd_marca::%{_id}%}
    else:
        set {_pos} to location of victim
        add 2.7 to y-coordinate of {_pos}
        if {_hp} is not set:
            spawn a text display at {_pos}
            set {_hp} to last spawned entity
            prevent {_hp} from persisting
            set billboard of {_hp} to center
            make {_hp} visible through walls
            apply drop shadow to {_hp}
            set color of {_hp} to rgb(0, 0, 0, 0)
            add "astral.dmgv" to scoreboard tags of {_hp}
            set {-astral_hpd::%{_id}%} to {_hp}
        teleport {_hp} to {_pos}
        set text of {_hp} to colored "&c❤ %{_v}% / %{_max}%"
        # Secuencia global: no reutilizar una marca al morir o recrear un cartel.
        add 1 to {-astral_hpd_seq}
        set {_marca} to {-astral_hpd_seq}
        set {-astral_hpd_marca::%{_id}%} to {_marca}
    if {_juntar} is not true:
        # Un tick para enviar la posicion inicial antes del unico teleport interpolado.
        wait 1 tick
        if {_e} is valid:
            add 0.6 to y-coordinate of {_posd}
            teleport {_e} to {_posd}
        wait 19 ticks
        if {_e} is valid:
            kill {_e}
        delete {-astral_num::%{_id}%::vivos::%uuid of {_e}%}
        # Un cartel viejo nunca borra el grupo mas nuevo de la misma victima.
        if {-astral_num::%{_id}%::cartel} is {_e}:
            delete {-astral_num::%{_id}%::cartel}
            delete {-astral_num::%{_id}%::total}
            delete {-astral_num::%{_id}%::color}
            delete {-astral_num::%{_id}%::creado}
        if {-astral_num::%{_id}%::vivos::*} is not set:
            delete {-astral_num::%{_id}%::*}
        wait 10 ticks
    else:
        wait 30 ticks
    if {_marca} is set:
        if {-astral_hpd_marca::%{_id}%} is {_marca}:
            if {_hp} is valid:
                kill {_hp}
            delete {-astral_hpd::%{_id}%}
            delete {-astral_hpd_marca::%{_id}%}

on death of living entity:
    set {_id} to uuid of victim
    loop {-astral_num::%{_id}%::vivos::*}:
        if loop-value is valid:
            kill loop-value
    delete {-astral_num::%{_id}%::*}
    set {_hp} to {-astral_hpd::%{_id}%}
    if {_hp} is set:
        if {_hp} is valid:
            kill {_hp}
    delete {-astral_hpd::%{_id}%}
    delete {-astral_hpd_marca::%{_id}%}

# Carteles viejos (tag astral.dmg, de antes del 30/11) que quedaron guardados en chunks sin cargar.
on load:
    execute console command "minecraft:kill @e[type=minecraft:text_display,tag=astral.dmg]"
    # Los nuevos que quedaron sin borrar al recargar el script.
    execute console command "minecraft:kill @e[type=minecraft:text_display,tag=astral.dmgv]"
    delete {-astral_hpd::*}
    delete {-astral_hpd_marca::*}
    delete {-astral_num::*}

every 30 seconds:
    execute console command "minecraft:execute if entity @e[type=minecraft:text_display,tag=astral.dmg] run kill @e[type=minecraft:text_display,tag=astral.dmg]"
'''.replace('__FACTORES__', factores)


# 23/11: el End queda sin dragon (Stellarity + escala Astral: el dragon vanilla moria de un golpe o no aparecia).
# No se puede volver a invocar: se cancelan los cristales sobre el portal de salida.
SIN_DRAGON = r'''
# End sin dragon (gameplay.py SIN_DRAGON): no se puede resucitar.
on right click with end crystal:
    name of world of player is "world_the_end"
    event-block is set
    event-block is bedrock or obsidian
    distance between location of event-block and location(0, y-coordinate of event-block, 0, world of player) < 12
    cancel event
    send "&5El dragon del End ya no vuelve: &7el portal de salida y los portales a las islas estan abiertos." to player
'''

# 23/11: las menas propias (vetas de Cavernas = campana, Oceano y Asura = banjo) son bloques de nota. Poner uno sobre
# oro (campana) o heno (banjo) y afinarlo con clic derecho daba gemas, perlas y corales infinitos.
ANTI_NOTAS = r'''
# Menas de bloque de nota (gameplay.py ANTI_NOTAS): no se afinan ni se arman a mano (campana, banjo y campanilla del Vacio).
on right click on note block:
    set {_d} to "%block data of event-block%"
    if {_d} contains "instrument=bell" or "instrument=banjo" or "instrument=chime":
        cancel event

on place of note block:
    type of block below event-block is gold block or hay block or packed ice
    cancel event
    send "&cNo se puede poner un bloque de nota sobre oro, heno o hielo compactado." to player

on place of gold block or hay block or packed ice:
    type of block above event-block is note block
    cancel event
    send "&cNo se puede poner oro, heno o hielo compactado debajo de un bloque de nota." to player
'''


def script():
    # Solo mazmorras: los mini juegos guardan el inventario al entrar y sus mapas necesitan poner
    # bloques, perlas, elitros, agua y monturas (Color Escape, Paradise 3, droppers). 08/11/2026.
    worlds=' or '.join('"'+w+'"' for w in DUNGEONS)
    protected=' or '.join('"'+w+'"' for w in PROTECTED + parkour_worlds() + arena_worlds())
    rescue_options='\n'.join(f'    rescate-y-{w}: {y}' for w,y in RESCUE_HEIGHTS.items())
    rescue_limits='\n'.join(f'    if name of {{_w}} is "{w}":\n        return {{@rescate-y-{w}}}' for w in RESCUE_HEIGHTS)
    return r'''# Generado por gameplay.py. Skript 2.17+, Paper 26.1. Sin addons ni permisos de vuelo.
options:
__RESCUE_OPTIONS__

# Solo lobby y mazmorras. La altura -10000 deja fuera al resto de mundos.
function astral_rescue_height(w: world) :: number:
__RESCUE_LIMITS__
    return -10000

# Santuario vuelve a su entrada; el resto conserva su rescate al lobby.
function astral_rescue(p: player):
    set velocity of {_p} to vector(0, 0, 0)
    set fall distance of {_p} to 0
    if name of world of {_p} contains "santuario_azeroth":
        # En la misma copia del Santuario donde estaba (instancias.py).
        execute console command "execute as %name of {_p}% at @s run minecraft:tp @s __SANCT_TP__ __SANCT_YAW__ 0"
        set fall distance of {_p} to 0
        send action bar "&eCaiste al vacio: volviste a la entrada del Santuario." to {_p}
        stop
    execute console command "spawn %name of {_p}%"
    send action bar "&eCaiste fuera del mapa: volviste al spawn." to {_p}

# Santuario: si ya hay alguien en la entrada, el que llega queda al costado (2, -2, 4, -4...).
on world change:
    if name of player's world contains "santuario_azeroth":
        wait 2 ticks
        set {_entrada} to location(__SANCT_X__, __SANCT_Y__, __SANCT_Z__, world of player, __SANCT_YAW__, 0)
        if distance between player and {_entrada} > 1.5:
            stop
        set {_n} to 0
        loop players in world of player:
            loop-player is not player
            distance between loop-player and {_entrada} < 10
            add 1 to {_n}
        if {_n} > 0:
            set {_dx} to ceil({_n} / 2) * __SANCT_SPREAD__
            if mod({_n}, 2) is 0:
                set {_dx} to -1 * {_dx}
            teleport player to location(__SANCT_X__ + {_dx}, __SANCT_Y__, __SANCT_Z__, world of player, __SANCT_YAW__, 0)

function astral_dungeon(w: world) :: boolean:
    if name of {_w} is __WORLDS__:
        return true
    return false

function astral_builder(p: player) :: boolean:
    if gamemode of {_p} is creative:
        if {_p} has permission "astral.mazmorras.editar":
            return true
    return false

# 28/11/2026: los objetos de escape se pueden LLEVAR a la mazmorra (no se pueden poner bloques);
# lo que se bloquea es USARLOS adentro: perlas, chorus, cargas de viento, Propulsion, botes, agua y elitras.
on toggle gliding:
    if event-entity is a player:
        if astral_dungeon(world of event-entity) is true:
            if astral_builder(event-entity) is false:
                cancel event

on break:
    if astral_dungeon(world of player) is true:
        if astral_builder(player) is false:
            cancel event
    # Arenas PvP: no se rompe ni se pone nada (pedido 12/11/2026).
    if name of world of player is __ARENAS__:
        if astral_builder(player) is false:
            cancel event

on place:
    if astral_dungeon(world of player) is true:
        if astral_builder(player) is false:
            cancel event
    if name of world of player is __ARENAS__:
        if astral_builder(player) is false:
            cancel event

# Arenas PvP intactas (23/11/2026): ademas de romper/poner a mano, nada indirecto las cambia.
# Cancelar la explosion solo saca los bloques: el dano a jugadores ya se aplico.
on explode:
    if name of world of event-location is __ARENAS__:
        cancel event

on bucket empty:
    if name of world of player is __ARENAS__:
        if astral_builder(player) is false:
            cancel event

on bucket fill:
    if name of world of player is __ARENAS__:
        if astral_builder(player) is false:
            cancel event

on burn:
    if name of world of event-block is __ARENAS__:
        cancel event

on ignition:
    if name of world of event-block is __ARENAS__:
        cancel event

on leaves decay:
    if name of world of event-block is __ARENAS__:
        cancel event

on right click:
    if astral_dungeon(world of player) is true:
        if astral_builder(player) is false:
            if player's tool is ender pearl or chorus fruit or elytra or wind charge or water bucket:
                cancel event
            if player's offhand item is ender pearl or chorus fruit or elytra or wind charge or water bucket:
                cancel event
            if player's tool is enchanted with riptide:
                cancel event
            if player's offhand item is enchanted with riptide:
                cancel event
            if "%type of player's tool%" contains "boat" or "minecart":
                cancel event
            if "%type of player's offhand item%" contains "boat" or "minecart":
                cancel event
            if "%type of event-block%" contains "trapdoor":
                cancel event

on consume of chorus fruit:
    if astral_dungeon(world of player) is true:
        cancel event

on bucket empty:
    if astral_dungeon(world of player) is true:
        if astral_builder(player) is false:
            cancel event

on mount:
    if event-entity is a player:
        if astral_dungeon(world of event-entity) is true:
            if astral_builder(event-entity) is false:
                cancel event

on death of player:
    set {_w} to name of world of victim
    if {_w} is __PROTECTED__:
        keep the inventory and experiences
        clear drops
        set {_x} to floor(x-coordinate of victim)
        set {_y} to floor(y-coordinate of victim)
        set {_z} to floor(z-coordinate of victim)
        send "&eMoriste en &f%{_w}%&e: &f%{_x}%, %{_y}%, %{_z}%&e. Conservas tus objetos." to victim
    else:
        # Fuera de las zonas protegidas AxGraves deja una tumba: se recuerda donde al reaparecer.
        set {-astral.tumba::%uuid of victim%} to "&f%{_w}% &e(&f%floor(x-coordinate of victim)%, %floor(y-coordinate of victim)%, %floor(z-coordinate of victim)%&e)"
    delete {-astral.jump.used::%uuid of victim%}
    delete {-astral.launch::%uuid of victim%}

on respawn:
    if {-astral.tumba::%uuid of player%} is set:
        wait 1 second
        send "&6&lTus cosas quedaron en una tumba: %{-astral.tumba::%uuid of player%}%" to player
        send "&7Volve a ese lugar y abrila con clic para recuperarlas." to player
        delete {-astral.tumba::%uuid of player%}

on jump:
    set {-astral.jump.armed::%uuid of player%} to true
    delete {-astral.jump.released::%uuid of player%}

on player jump key release:
    if {-astral.jump.armed::%uuid of player%} is true:
        set {-astral.jump.released::%uuid of player%} to true

on player jump key press:
    if astral_dungeon(world of player) is true:
        stop
    if name of world of player is __NO_DOUBLE_JUMP__:
        stop
    if gamemode of player is not survival:
        if gamemode of player is not adventure:
            stop
    if player is on ground:
        if y component of velocity of player <= 0:
            stop
    if player is swimming:
        stop
    if player is flying:
        stop
    if {-astral.jump.armed::%uuid of player%} is not true:
        stop
    if {-astral.jump.used::%uuid of player%} is true:
        stop
    if {-astral.jump.released::%uuid of player%} is not true:
        stop
    set {-astral.jump.used::%uuid of player%} to true
    delete {-astral.jump.armed::%uuid of player%}
    delete {-astral.jump.released::%uuid of player%}
    # El server no conoce bien la velocidad lateral del jugador (la mueve el cliente): se usa
    # cuanto se movio en el ultimo tick, asi el doble salto conserva el impulso y no frena en seco.
    set {_v} to vector(0, 0.65, 0)
    set {_move} to {-astral.lastmove::%uuid of player%}
    if {_move} is set:
        set {_vx} to x component of {_move}
        set {_vz} to z component of {_move}
        set {_h} to sqrt({_vx} * {_vx} + {_vz} * {_vz})
        if {_h} > 0.6:
            set {_vx} to {_vx} * 0.6 / {_h}
            set {_vz} to {_vz} * 0.6 / {_h}
        set {_v} to vector({_vx} * 1.1, 0.65, {_vz} * 1.1)
    set velocity of player to {_v}
    play sound "entity.breeze.jump" with volume 0.4 and pitch 1.4 at player

every tick:
    loop all players:
        set {_id} to uuid of loop-player
        # Movimiento del ultimo tick (posicion actual - la del tick anterior): lo usa el doble
        # salto para saber hacia donde ibas. El cliente manda el salto antes que su posicion.
        set {_now} to location of loop-player
        set {_prev} to {-astral.lastpos::%{_id}%}
        set {-astral.lastpos::%{_id}%} to {_now}
        delete {-astral.lastmove::%{_id}%}
        if {_prev} is set:
            if world of {_prev} is world of {_now}:
                set {-astral.lastmove::%{_id}%} to vector from {_prev} to {_now}
        set {_limit} to astral_rescue_height(world of loop-player)
        if {_limit} is not -10000:
            if gamemode of loop-player is survival or adventure:
                if y-coordinate of loop-player is less than {_limit}:
                    astral_rescue(loop-player)
                    continue
        if astral_dungeon(world of loop-player) is true:
            if astral_builder(loop-player) is false:
                # Se puede nadar (pedido del dueno, 08/11/2026: el agua trababa Minas Olvidadas).
                if chestplate of loop-player is elytra:
                    execute console command "naveidentify %name of loop-player%"
                    if scoreboard tags of loop-player contains "astral.alas_vacio":
                        set gliding state of loop-player to false
                        continue
                    execute console command "spawn %name of loop-player%"
                    send "&cNo puedes equipar elitras dentro de una mazmorra. Conservas el objeto." to loop-player
                    continue
        if loop-player is on ground:
            if y component of velocity of loop-player <= 0:
                delete {-astral.jump.used::%{_id}%}
                delete {-astral.jump.armed::%{_id}%}
                delete {-astral.jump.released::%{_id}%}
            if {-astral.launch.air::%{_id}%} is true:
                delete {-astral.launch::%{_id}%}
                delete {-astral.launch.air::%{_id}%}
        else:
            if {-astral.launch::%{_id}%} is set:
                set {-astral.launch.air::%{_id}%} to true
        if scoreboard tags of loop-player contains "astral.grapple.request":
            remove "astral.grapple.request" from scoreboard tags of loop-player
            if astral_dungeon(world of loop-player) is true:
                send action bar "&cEl gancho no se puede usar dentro de las mazmorras." to loop-player
                continue
            if {-astral.grapple.cd::%{_id}%} is set:
                if difference between now and {-astral.grapple.cd::%{_id}%} is less than 2 seconds:
                    continue
            if gamemode of loop-player is spectator:
                continue
            set {-astral.grapple.cd::%{_id}%} to now
            set {_v} to vector from yaw (yaw of loop-player) and pitch (pitch of loop-player)
            set x component of {_v} to (x component of {_v}) * 1.25
            set y component of {_v} to (y component of {_v}) * 1.25
            set z component of {_v} to (z component of {_v}) * 1.25
            if y component of {_v} is less than 0.9:
                set y component of {_v} to 0.9
            set velocity of loop-player to {_v}
            set {-astral.launch::%{_id}%} to now
            delete {-astral.launch.air::%{_id}%}
            play sound "entity.fishing_bobber.throw" with volume 0.6 and pitch 1.1 at loop-player
        if {-astral.launch::%{_id}%} is set:
            if difference between now and {-astral.launch::%{_id}%} is greater than 30 seconds:
                delete {-astral.launch::%{_id}%}
                delete {-astral.launch.air::%{_id}%}

on damage of player:
    if damage cause is fall:
        if {-astral.launch::%uuid of victim%} is set:
            cancel event
            delete {-astral.launch::%uuid of victim%}
            delete {-astral.launch.air::%uuid of victim%}

__REALISTIC_HOOK__

on quit:
    delete {-astral.lastpos::%uuid of player%}
    delete {-astral.lastmove::%uuid of player%}
    delete {-astral.jump.used::%uuid of player%}
    delete {-astral.jump.armed::%uuid of player%}
    delete {-astral.jump.released::%uuid of player%}
    delete {-astral.grapple.cd::%uuid of player%}
    astral_hook_clear(player)
    delete {-astral.launch::%uuid of player%}
    delete {-astral.launch.air::%uuid of player%}
__INDICADOR__
__PVP__
__VIDA__
__SIN_DRAGON__
__ANTI_NOTAS__'''.replace('__SIN_DRAGON__',SIN_DRAGON).replace('__ANTI_NOTAS__',ANTI_NOTAS).replace('__NO_DOUBLE_JUMP__',' or '.join('"'+w+'"' for w in dict.fromkeys(parkour_worlds()+arena_worlds()))).replace('__VIDA__',vida()).replace('__REALISTIC_HOOK__',realistic_hook()).replace('__INDICADOR__',indicador()).replace('__PVP__',pvp()).replace('__WORLDS__',worlds).replace('__PROTECTED__',protected).replace('__ARENAS__',' or '.join('"'+w+'"' for w in arena_worlds())).replace('__RESCUE_OPTIONS__',rescue_options).replace('__RESCUE_LIMITS__',rescue_limits).replace('__SANCT_TP__',' '.join(map(str,SANCTUARY_ARRIVAL))).replace('__SANCT_YAW__',str(SANCTUARY_YAW)).replace('__SANCT_X__',str(SANCTUARY_ARRIVAL[0])).replace('__SANCT_Y__',str(SANCTUARY_ARRIVAL[1])).replace('__SANCT_Z__',str(SANCTUARY_ARRIVAL[2])).replace('__SANCT_SPREAD__',str(SANCTUARY_SPREAD))


def realistic_hook():
    return r'''
# FishingHook aplica -0.03 incluso con NoGravity: compensar y fijar el anclaje.
function astral_hook_clear(p: player):
    set {_id} to uuid of {_p}
    set {_hook} to {-astral.realistic::%{_id}%::hook}
    delete {-astral.realistic::%{_id}%}
    delete {-astral.realistic::%{_id}%::*}
    if {_hook} is set:
        if {_hook} is valid:
            kill {_hook}

on unload:
    loop all players:
        astral_hook_clear(loop-player)

# La boya vanilla rebota en paredes. Detectamos el contacto por sus caras.
function astral_hook_contact(at: location) :: block:
    set {_offsets::*} to vector(0, 0, 0), vector(0.18, 0, 0), vector(-0.18, 0, 0), vector(0, 0.28, 0), vector(0, -0.18, 0), vector(0, 0, 0.18) and vector(0, 0, -0.18)
    loop {_offsets::*}:
        set {_probe} to {_at} offset by loop-value
        if block at {_probe} is solid:
            return block at {_probe}

every tick:
    loop all players:
        set {_id} to uuid of loop-player
        set {_hook} to {-astral.realistic::%{_id}%::hook}
        if {_hook} is not set:
            continue
        if {_hook} is not valid:
            astral_hook_clear(loop-player)
            continue
        if world of {_hook} is not world of loop-player:
            astral_hook_clear(loop-player)
            continue
        if distance between {_hook} and loop-player > 32:
            astral_hook_clear(loop-player)
            continue
        if {-astral.realistic::%{_id}%::anchor} is set:
            if {-astral.realistic::%{_id}%::block} is not solid:
                astral_hook_clear(loop-player)
                send action bar "&7El bloque del anclaje desaparecio." to loop-player
                continue
            set gravity of {_hook} to false
            teleport {_hook} to {-astral.realistic::%{_id}%::anchor}
            set velocity of {_hook} to vector(0, 0.03, 0)
            continue
        set {_block} to astral_hook_contact(location of {_hook})
        if {_block} is set:
            # No se engancha al piso bajo los pies al lanzar.
            if distance between {_hook} and eye location of loop-player < 1.5:
                continue
            set {-astral.realistic::%{_id}%::anchor} to location of {_hook}
            set {-astral.realistic::%{_id}%::block} to {_block}
            set gravity of {_hook} to false
            set velocity of {_hook} to vector(0, 0.03, 0)
            teleport {_hook} to {-astral.realistic::%{_id}%::anchor}
            play sound "block.chain.hit" with volume 0.6 and pitch 1.4 at {_hook}
            send action bar "&dGancho anclado. Clic derecho para tirar." to loop-player

# La identidad se valida con custom_data en el momento del evento, no por nombre.
# Cada lanzamiento pertenece a un jugador y a un anzuelo concreto.
on fishing state change:
    set {_id} to uuid of player
    execute console command "execute as %name of player% run function astral:grapple/realistic_check"
    set {_real} to false
    if scoreboard tags of player contains "astral.realistic.held":
        set {_real} to true
    remove "astral.realistic.held" from scoreboard tags of player
    if event-fishing state is fishing line cast:
        astral_hook_clear(player)
        if {_real} is false:
            stop
        if astral_dungeon(world of player) is true:
            cancel event
            send action bar "&cEl gancho no se puede usar dentro de las mazmorras." to player
            stop
        if gamemode of player is spectator:
            cancel event
            stop
        set {-astral.realistic::%{_id}%} to uuid of fishing hook
        set {-astral.realistic::%{_id}%::hook} to fishing hook
        stop
    if {-astral.realistic::%{_id}%} is not set:
        stop
    if uuid of fishing hook is not {-astral.realistic::%{_id}%}:
        stop
    # Mordidas y peces nunca sirven como anclaje ni generan premios de pesca.
    if event-fishing state is fish bite or fish caught or fish escaped:
        cancel event
        stop
    if event-fishing state is not bobber in ground or entity caught or reel in:
        stop
    set {_anchor} to {-astral.realistic::%{_id}%::anchor}
    set {_block} to {-astral.realistic::%{_id}%::block}
    if event-fishing state is not reel in:
        if {_anchor} is not set:
            set {_anchor} to location of fishing hook
    if event-fishing state is entity caught:
        set {_anchor} to location of hooked entity
    cancel event
    astral_hook_clear(player)
    if {_real} is false:
        stop
    if astral_dungeon(world of player) is true:
        stop
    if gamemode of player is spectator:
        stop
    if {_block} is set:
        if {_block} is not solid:
            stop
    if event-fishing state is reel in:
        if {_anchor} is not set:
            send action bar "&7El anzuelo no se engancho a nada." to player
            stop
    if world of {_anchor} is not world of player:
        stop
    set {_distance} to distance between eye location of player and {_anchor}
    if {_distance} > 32:
        send action bar "&cEl anclaje esta demasiado lejos (max. 32 bloques)." to player
        stop
    if {_distance} < 2:
        stop
    set {_v} to vector from eye location of player to {_anchor}
    set vector length of {_v} to 1.35
    set velocity of player to {_v}
    set {-astral.launch::%{_id}%} to now
    delete {-astral.launch.air::%{_id}%}
    play sound "entity.fishing_bobber.retrieve" with volume 0.6 and pitch 1.1 at player

on death of player:
    astral_hook_clear(victim)

on world change:
    astral_hook_clear(player)
    delete {-astral.jump.used::%uuid of player%}
    delete {-astral.jump.armed::%uuid of player%}
    delete {-astral.jump.released::%uuid of player%}
'''

# EE 5.4.3 conserva Alma Ligada en HIGH: la tumba debe copiar los drops despues.
# AxGraves 1.32.2 registra esta prioridad al iniciar; reload no la cambia.
GRAVES_DEATH_PRIORITY='HIGHEST'


def patch_graves(config):
    """Conservar objetos en la tumba hasta recogerlos; respetar keep_inventory."""
    config=dict(config)
    config['despawn-time-seconds']=-1
    config['store-items']=True
    config['override-keep-inventory']=False
    config['override-keep-level']=False
    config['death-listener-priority']=GRAVES_DEATH_PRIORITY
    config['instant-pickup-only-own']=True
    config['interact-only-own']=True   # 23/11: con el server publico, solo el dueno abre su tumba
    # 24/11: la tumba ponia la armadura sin pasar por los requisitos de AuraSkills: todo vuelve al inventario.
    config['auto-equip-armor']=False
    config['disabled-worlds']=list(dict.fromkeys(config.get('disabled-worlds',[])+list(PROTECTED)+list(CONSERVAR)))
    return config

def prepare_graves_config(source):
    """Parche puntual de prioridad sobre el config actual; conserva todos sus otros valores."""
    import yaml
    config=yaml.safe_load(Path(source).read_text(encoding='utf-8'))
    config['death-listener-priority']=GRAVES_DEATH_PRIORITY
    path=ROOT/'build/gameplay/AxGraves/config.yml'
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(yaml.safe_dump(config,allow_unicode=True,sort_keys=False),encoding='utf-8')


def prepare_plugin_configs():
    import yaml
    out=ROOT/'build/gameplay'
    before=ROOT/'.local'
    config=yaml.safe_load((before/'axgraves-antes-balance.yml').read_text(encoding='utf-8'))
    messages=yaml.safe_load((before/'axgraves-messages-antes-balance.yml').read_text(encoding='utf-8'))
    messages['death-message']={'enabled':True,'message':'&eMoriste en &f%world%&e, coordenadas &f%x%, %y%, %z%&e.'}
    for name,data in [('config.yml',patch_graves(config)),('messages.yml',messages)]:
        path=out/'AxGraves'/name;path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(yaml.safe_dump(data,allow_unicode=True,sort_keys=False),encoding='utf-8')
    for skill in ('mining','foraging'):
        data=yaml.safe_load((before/f'auraskills-{skill}-actual.yml').read_text(encoding='utf-8'))
        # Lista explicita: solo las fuentes naturales actuales, nunca contenedores ni bloques de recursos.
        denied={'diamond_block','emerald_block','gold_block','iron_block','copper_block','netherite_block','beacon','chest','barrel'}
        allowed=[key for key,source in data['sources'].items() if source.get('block','') not in denied and 'shulker' not in source.get('block','')]
        data['tags'][skill+'_luck_applicable']=allowed
        data['default']['check_replace']=True
        path=out/'AuraSkills'/f'{skill}.yml';path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(yaml.safe_dump(data,allow_unicode=True,sort_keys=False),encoding='utf-8')

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--graves-only',type=Path,metavar='CONFIG_ACTUAL',
                        help='regenerar solo AxGraves desde el config.yml real descargado del servidor')
    args=parser.parse_args()
    if args.graves_only:
        prepare_graves_config(args.graves_only)
        raise SystemExit(0)
    prepare_plugin_configs()
    (ROOT/'build/gameplay/astral_gameplay.sk').write_text(script(),encoding='utf-8')
    selector='@e[type=minecraft:armor_stand,tag=astral.balance_test,limit=1]'
    commands=[
        'execute in minecraft:lobby run forceload add 178 225',
        'execute in minecraft:lobby unless entity '+selector+' run summon minecraft:armor_stand 178.636 104 225.735 {Tags:["astral.balance_test"],Invisible:1b,Marker:1b,NoGravity:1b,Invulnerable:1b}',
        f'execute in minecraft:lobby run minecraft:loot replace entity {selector} armor.head loot astral:item/berserker_1_helmet',
        f'execute in minecraft:lobby run minecraft:item modify entity {selector} armor.head '+
        '{function:"minecraft:set_components",components:{"minecraft:damage":117,"minecraft:trim":{material:"minecraft:gold",pattern:"minecraft:coast"}}}',
        f'execute in minecraft:lobby run minecraft:item modify entity {selector} armor.head '+
        '{function:"minecraft:set_enchantments",enchantments:{"astral:mejora_armadura":7,"minecraft:thorns":3},add:false}',
        f'execute in minecraft:lobby run minecraft:item modify entity {selector} armor.head '+
        '{function:"minecraft:set_custom_data",tag:{astral:{v:3}}}',
        f'execute in minecraft:lobby as {selector} run function astral:upgrade/slot/armor_head',
        *[f'execute in minecraft:lobby run minecraft:data get entity {selector} equipment.head.components."minecraft:{key}"' for key in ('custom_data','damage','enchantments','trim','max_damage')],
        f'execute in minecraft:lobby run minecraft:item replace entity {selector} armor.head with minecraft:air',
        f'execute in minecraft:lobby run minecraft:item replace entity {selector} weapon.mainhand with minecraft:air',
        f'execute in minecraft:lobby run minecraft:kill {selector}',
        'execute in minecraft:lobby run forceload remove 178 225',
    ]
    (ROOT/'build/gameplay/prueba-equipo.txt').write_text('\n'.join(commands)+'\n',encoding='utf-8')
