"""E1: registro, plugin y complemento final de armaduras, sin reescribir entregas ajenas.

python sets_armadura.py --jdk <bin Java25> [--server <Paper local>]
Importar build obtiene sus datos sin regenerar sus salidas ni item_versions.json.
"""
import argparse
import copy
import hashlib
import json
import math
import os
import re
import subprocess
import zipfile
from pathlib import Path

import yaml
from escala import DANO, VIDA_PIEZA, DEFENSA_SET, DEF_REPARTO
from minijuegos import arena_worlds, parkour_worlds

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/sets-armadura'
STAMP = (2026, 12, 7, 0, 0, 0)
VERSION = '1.0.0'
COMUNES = ('berserker', 'mago', 'arquero', 'segador', 'invocador', 'asesino')
# Los bonus historicos de build.py/AstralClases siguen vigentes; E1 agrega estos.
SETS = {
    'berserker': ('Berserker', '2p: +5% de daño cuerpo a cuerpo.',
                  '4p: cada 8 golpes, onda de 20% de espada del tier, inmoviliza 1 s; +20% daño por 3 s.'),
    'mago': ('Mago', '2p: hechizos +5% de daño.',
             '4p: matar con hechizo devuelve 30% del costo del bastón del tier (máximo una vez por segundo).'),
    'arquero': ('Arquero', '2p: flechas +5% de daño.',
                '4p: cada quinta flecha perfora hasta 3 enemigos y detona al primer impacto: 20% de espada del tier, radio 3.'),
    'segador': ('Segador', '2p: al matar un enemigo recuperás 1% de vida.',
                '4p: cada 5 golpes, cosecha de 25% de espada del tier, radio 3.'),
    'invocador': ('Invocador', '2p: tus invocaciones hacen +10% de daño.',
                  '4p: al matar tu invocación, recuperás 2% de vida y 5% de maná máximo (recarga 1 s).'),
    'asesino': ('Asesino', '2p: ataques por la espalda +10% de daño.',
                '4p: matar por la espalda te da una carga: próximo ataque +25% y velocidad por 3 s (recarga 5 s).'),
    'agua': ('Mareas', '2p: bajo agua o lluvia, +10% de daño.',
             '4p: bajo agua o lluvia, +25% de daño total y recuperás aire al atacar o recibir un golpe.'),
    'carnivora': ('Carnívora', '2p: +10% de daño contra enemigos con menos de 35% de vida.',
                  '4p: al matar un enemigo recuperás 2% de vida.'),
    'minero': ('Minero', '2p: al romper una mena, 10% de recuperar 1% de vida (recarga 2 s).',
               '4p: romper una mena te da Prisa I por 5 s.'),
    'talador': ('Talador', '2p: al cortar un tronco, 10% de recuperar 1% de vida (recarga 2 s).',
                '4p: cortar un tronco te da Velocidad I por 5 s.'),
}
PLATA = {2: 2500, 3: 7500, 4: 20000, 5: 50000, 6: 125000, 7: 300000,
         8: 750000, 9: 1800000, 10: 4500000}
RULES = {
    'berserker': dict(damage=.05, hits=8, wave=.2, stun_ticks=20, fury=.2, fury_ms=3000),
    'mago': dict(damage=.05, refund=.3, cooldown_ms=1000),
    'arquero': dict(damage=.05, shots=5, pierce=3, wave=.2),
    'segador': dict(heal=.01, hits=5, wave=.25),
    'invocador': dict(damage=.1, heal=.02, refund=.05, cooldown_ms=1000),
    'asesino': dict(back=.1, charge=.25, speed_ticks=60, cooldown_ms=5000),
    'agua': dict(damage_two=.1, damage_four=.25),
    'carnivora': dict(damage=.1, below=.35, heal=.02),
    'recoleccion': dict(chance=.1, heal=.01, cooldown_ms=2000, effect_ticks=100),
    'onda': dict(radius=3, targets=6),
    'velocidad': dict(amount=.2),
}


def registry():
    import build
    return build


def armor_rows(items):
    rows = {}
    for iid, it in items.items():
        if it['kind'] != 'armor':
            continue
        cd = it['components']['minecraft:custom_data']
        def field(key):
            return re.search(r'\b' + key + r':(?:"([^"]+)"|([0-9]+))', cd).groups()
        sid = next(v for v in field('set') if v is not None)
        if sid not in SETS:
            raise ValueError(f'Set sin diseño: {sid}')
        tier = int(next(v for v in field('tier') if v is not None))
        piece = next(v for v in field('piece') if v is not None)
        defense = int(next(v for v in field('def') if v is not None))
        rows[iid] = dict(set=sid, tier=tier, piece=piece, defense=defense,
                         health=VIDA_PIEZA[tier], special=sid not in COMUNES,
                         base=it['base'],
                         slot=it['components']['minecraft:equippable']['slot'])
    return rows


def ascensions(b, rows):
    recipes = {iid: ings for iid, n, ings, _ in b.RECIPES if n == 1}
    result = {}
    for iid, row in rows.items():
        target = f"{row['set']}_{row['tier'] + 1}_{row['piece']}"
        # No inventar tiers faltantes (Segador e Invocador tienen series discontinuas).
        if row['special'] or target not in rows:
            continue
        ingredients = [dict(kind=k, id=i, count=math.ceil(n / 2))
                       for k, i, n in recipes[target] if i != iid]
        assert ingredients and any(i == iid for _, i, _ in recipes[target])
        result[iid] = dict(target=target, tier=row['tier'] + 1,
                           price=PLATA[row['tier'] + 1], ingredients=ingredients)
    return result


def patch_defense(text):
    for slot in ('head', 'chest', 'legs', 'feet'):
        anchor = (f'execute store result score #p astral.tmp run data get storage astral:tmp '
                  f'eq.{slot}.components."minecraft:custom_data".astral.def\n')
        if text.count(anchor) != 1:
            raise ValueError(f'Hook Defensa ambiguo: {slot}')
        # Antes de Proteccion, Talisman y Opalo: todos usan la misma Defensa adaptada.
        text = text.replace(anchor, anchor + f'execute if score @s sets.{slot} matches 1.. run scoreboard players operation #p astral.tmp += @s sets.{slot}\n')
    return text


def modifier(steps):
    """Conservar desgaste y mezclar datos propios en TODAS las piezas, no solo pecheras."""
    result = []
    for step in copy.deepcopy(steps):
        c = step.get('components', {})
        c.pop('minecraft:damage', None)
        c.pop('!minecraft:damage', None)
        cd = c.pop('minecraft:custom_data', None)
        result.append(step)
        if cd:
            result.append(dict(function='minecraft:set_custom_data', tag=cd))
    return result


def companion(b, rows, asc):
    f = {'pack.mcmeta': json.dumps({'pack': {'min_format': [101, 1], 'max_format': [101, 1],
          'description': 'E1 privado: sets y ascender. Cargar al final.'}})}
    f['data/astral/function/player/def.mcfunction'] = patch_defense(b.files['data/astral/function/player/def.mcfunction'])
    f['data/astral/function/gemas/defensa.mcfunction'] = patch_defense(b.files['data/astral/function/gemas/defensa.mcfunction'])
    from guia_atlas import dialog, message, body_item, action, glyph
    actions = []
    for sid, (name, two, four) in SETS.items():
        example = next(i for i, r in rows.items() if r['set'] == sid and r['piece'] == 'chestplate')
        page = dialog(name, [glyph('cabecera'), body_item(b.item_stack(example), name, 48),
                             message(two), message(four)],
                      [action('Tus bonus activos', command='sets ver'), action('Ascender pieza de la mano', command='ascender')], back=None)
        page['exit_action'] = dict(label={'text': 'Volver'}, action={'type': 'show_dialog', 'dialog': 'astral_sets:inicio'})
        f[f'data/astral_sets/dialog/{sid}.json'] = json.dumps(page, ensure_ascii=False)
        actions.append(dict(label={'text': name}, action={'type': 'show_dialog', 'dialog': 'astral_sets:' + sid}))
    page = dialog('Sets y ascender', [glyph('cabecera'), message('Elegí un set. Los bonus se activan con piezas del mismo set y tier. Las especiales se adaptan a tu tier.')],
                  actions + [action('Tus bonus activos', command='sets ver'), action('Ascender pieza de la mano', command='ascender')], back=None)
    f['data/astral_sets/dialog/inicio.json'] = json.dumps(page, ensure_ascii=False)
    for iid, r in asc.items():
        for level in range(11):
            src = f"data/astral/item_modifier/forja/{r['target']}/{iid}/{level}.json"
            f[f"data/astral_sets/item_modifier/ascender/{iid}/{level}.json"] = json.dumps(modifier(json.loads(b.files[src])), ensure_ascii=False)
    return f


def forge_script():
    from services import script
    result = script()
    anchor = '    asg_refresh({_p})\n    open {_inv} to {_p}'
    addition = '''    if {_mode} is "forge":
        if {_p} has permission "astral.sets.ver":
            set slot 8 of {_inv} to asg_icon("astral:menu/icon_guia", "&eSets y ascender armadura")
            set lore of slot 8 of {_inv} to "&7Consulta bonus y ascendé el tier." and "&7Sostené la pieza en la mano principal."
'''
    click = '    if {_slot} is 53:\n'
    hook = '''    if {_slot} is 8:
        if {asg.mode::%{_id}%} is "forge":
            if player has permission "astral.sets.ver":
                close player's inventory
                wait 3 ticks
                execute player command "sets"
                stop
'''
    assert result.count(anchor) == result.count(click) == 1
    return result.replace(anchor, addition + anchor).replace(click, hook + click)


def write_zip(path, files):
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, value in sorted(files.items()):
            info = zipfile.ZipInfo(name, STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, value)


def build(jdk, server):
    b = registry()
    rows = armor_rows(b.ITEMS)
    asc = ascensions(b, rows)
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = dict(publico=False, **{'ascender-publico': False}, probadores=['ByTrainx'],
               sets={k: dict(name=v[0], two=v[1], four=v[2]) for k, v in SETS.items()}, rules=RULES,
               armor=rows, ascensions=asc, damage=DANO, health=VIDA_PIEZA,
               defense={t: {p: round(DEFENSA_SET[t] * q * .9) for p, q in DEF_REPARTO.items()} for t in DANO},
               spell_cost=__import__('escala').MANA_HECHIZO,
               excluded_worlds=list(dict.fromkeys((*arena_worlds(), *parkour_worlds()))))
    write_zip(OUT / 'zzzzz-AstralRPG-Sets.zip', companion(b, rows, asc))
    (OUT / 'astral_servicios.sk').write_text(forge_script(), encoding='utf8')
    # Interfaces actuales intactas: variante privada del cartel ilustrado Guia, sin arte nuevo.
    from menus import principal_menu
    menu = yaml.safe_load(principal_menu())
    for key, value in list(menu['items'].items()):
        if key != 'guia' and not key.startswith('guia_'):
            continue
        v = copy.deepcopy(value)
        v['priority'] = 1
        v['view_requirement'] = {'requirements': {'sets': {'type': 'has permission', 'permission': 'astral.sets.ver'}}}
        v['lore'] += ['&eClic derecho: sets y ascender armadura.']
        v['left_click_commands'] = v.pop('click_commands')
        v['right_click_commands'] = ['[close]', '[player] sets<delay=3>']
        value['priority'] = 2
        menu['items'][key + '_sets'] = v
    (OUT / 'principal.yml').write_text(yaml.safe_dump(menu, allow_unicode=True, sort_keys=False), encoding='utf8')
    jdk, server = Path(jdk), Path(server)
    classes = ROOT / '.local/sets-armadura-classes'
    classes.mkdir(parents=True, exist_ok=True)
    jars = [*(server / 'libraries').rglob('*.jar'), *(server / 'versions').rglob('*.jar')]
    # Solo APIs de Paper y sus tipos publicos; no cargar dependencias de Maven/arranque innecesarias.
    jars = [p for p in jars if any(key in p.name for key in
            ('paper-api', 'adventure-', 'guava-', 'annotations-', 'jspecify-', 'bungeecord-chat', 'examination-'))]
    subprocess.run([str(jdk / ('java.exe' if os.name == 'nt' else 'java')), '-m', 'jdk.compiler/com.sun.tools.javac.Main',
        '-encoding', 'UTF-8', '-source', '25', '-target', '25', '-nowarn', '-classpath', os.pathsep.join(map(str, jars)),
        '-d', str(classes), str(ROOT / 'datapack-src/runtime/AstralSets.java')], check=True)
    plugin = f'''name: AstralSets
version: {VERSION}
main: astral.AstralSets
api-version: '26.1.2'
softdepend: [AuraSkills, Vault, AstralClases, AstralEspecialesTier]
commands:
  sets:
    description: Tus bonus de armadura
  ascender:
    description: Ascender la armadura de tu mano
permissions:
  astral.sets.admin:
    default: op
  astral.sets.ver:
    default: false
'''
    content = {str(p.relative_to(classes)).replace('\\', '/'): p.read_bytes()
               for p in (classes / 'astral').glob('AstralSets*.class')}
    content.update({'plugin.yml': plugin, 'config.yml': yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False)})
    write_zip(OUT / 'AstralSets.jar', content)
    (OUT / 'registro.json').write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding='utf8')
    doc = '# Sets de armadura — E1\n\nPreparado oculto; sin desplegar. `/sets publico si|no` y `/ascender publico si|no`, permiso OP; por defecto solo ByTrainx.\n\n'
    doc += 'Las seis clases comunes reciben los bonus de esta tanda además de sus bonus históricos. Se sigue el plan E1 específico (el resumen de expansión decía que las comunes no tenían bonus). Los requisitos vigentes son de habilidad de clase: ReqArmadura elimina Defensa antigua; E1 no lo revierte.\n\n'
    doc += '| Set | Tiers existentes | 2 piezas | 4 piezas |\n|---|---|---|---|\n'
    for sid, (name, two, four) in SETS.items():
        tiers = sorted({r['tier'] for r in rows.values() if r['set'] == sid})
        doc += f"| {name} | {', '.join(map(str, tiers))} | {two[4:]} | {four[4:]} |\n"
    doc += '\nLas piezas comunes cuentan solo si son del mismo set **y tier**; los especiales cuentan por set. Dos pares distintos pueden activar ambos 2p. No existe armadura Ender/Danza: son armas. Minero y Talador sí existen y se incluyen como especiales. Daño plano: `DANO[astral.wt]` de escala.py; no se aplica contra jugadores, mascotas ni invocaciones. Máximo 6 objetivos por onda; se respeta cancelación de daño.\n\n'
    doc += 'Especiales de tier inferior: Defensa por pieza = `round(DEFENSA_SET[wt] × reparto × 0,9)`, vida plana = `VIDA_PIEZA[wt] × 0,9`. Se suma únicamente la diferencia sobre los valores originales, sin reducirlos. No cambia requisitos, objetos ni atributos personales. La Defensa se integra antes de Protección/Talismán/Ópalo; vida usa un modificador temporal del jugador. Las comunes no escalan. Arenas y minijuegos excluidos; contra jugadores no hay bonus de daño/cura por kill.\n\n'
    doc += 'Equipo leído por eventos (entrada, inventario, equipo, respawn, cambio de mundo). Solo quien lleva especiales tiene una tarea cada segundo que mira el score de tier y refresca si cambió; no hay barrido global por tick. El lore en inventario puede refrescarse al abrirlo. Partículas de activación respetan `astral.fx` y `astral.fx.armadura` por observador.\n\n'
    doc += '## Ascender\n\n`/menu` → Guía (clic derecho, privado) → `/sets`; `/ascender` cotiza la pieza de la mano y `/ascender confirmar` confirma durante 30 s. También `/ascender` desde la Forja: no se reemplazan recetas ni `forge/r`, por lo que ForjarTodo no puede pisarlo. Se necesita Vault con economía; sin proveedor no cobra ni transforma. Materiales: 50% de **cada ingrediente** de la receta destino, redondeado hacia arriba, excluyendo la pieza anterior.\n\n'
    doc += '| Tier destino | Plata |\n|---|---:|\n' + ''.join(f'| {t} | {v:,} |\n' for t, v in PLATA.items())
    doc += '\nT6+ exige renacimiento y Santuario para todos, incluso OP. T+1 debe existir: no se inventan T2/T4/T6/T8 de las clases discontinuas. Esos saltos siguen disponibles en la Forja histórica a su costo original. Conserva encantamientos, gemas, reforja/PDC, +N, nombre personalizado, modificadores personales y desgaste absoluto. La receta nueva actualiza base, aspecto, requisitos y estadísticas; por seguridad se rechaza si falta el complemento final o el objeto cambió desde la cotización.\n'
    doc += '\nLos efectos temporales de velocidad/minería usan atributos propios, equivalentes a +20%, para poder retirarlos al quitar equipo o entrar en arenas sin borrar pociones ajenas. Los valores mecánicos viven en RULES, en este generador. El menú nativo reutiliza la cabecera y los modelos existentes del Atlas; no cambia assets del pack.\n'
    (ROOT / 'docs/SETS_ARMADURA.md').write_text(doc, encoding='utf8')
    delivery = '# E1 — armaduras (07/12/2026)\n\nPreparado, OCULTO. No desplegado. No necesita cambiar pack ni R2 ni reemplazar mundos.\n\n'
    delivery += '| Archivo local | Destino | SHA-256 |\n|---|---|---|\n'
    for name, dest in [('AstralSets.jar', 'plugins/AstralSets.jar'), ('zzzzz-AstralRPG-Sets.zip', 'world/datapacks/zzzzz-AstralRPG-Sets.zip'), ('principal.yml', 'plugins/DeluxeMenus/gui_menus/principal.yml'), ('astral_servicios.sk', 'plugins/Skript/scripts/astral_servicios.sk')]:
        delivery += f'| build/sets-armadura/{name} | {dest} | `{hashlib.sha256((OUT / name).read_bytes()).hexdigest()}` |\n'
    delivery += '\nRequiere apagado y reinicio completo coordinado por el dueño (reinicio diario; no reiniciar automáticamente). Copiar solo los cuatro archivos; no copiar configuraciones privadas ni plugins de prueba. Mantener los complementos existentes. El ZIP debe cargar **después** de Stellarity-Compat, ForjarTodo y ReqArmadura: comprobar `datapack list enabled`; si ya existe lista explícita, habilitar este al final con `datapack enable "file/zzzzz-AstralRPG-Sets.zip" last` y reiniciar. No usar Worlds > Upload.\n\n'
    delivery += 'Consola tras arrancar: `version AstralSets`, `datapack list enabled`, `dm reload`, `sets publico no`, `ascender publico no`. Revisar ausencia de errores en consola. Primera instalación genera plugins/AstralSets/config.yml con ambos interruptores false. Si había una versión de prueba, revisar esos dos valores. No abrir al público ni anunciar Discord.\n\n'
    delivery += 'Recarga aislada de interfaces (si hiciera falta después del arranque): `dm reload` y `skript:skript reload astral_servicios`. No usar `/reload` ni recargar JAR en caliente. En Aternos el panel puede impedir instalar JAR propios: en ese caso queda pendiente instalar en el hosting que admita archivos propios; nunca eludir esa restricción ni reemplazar mundos.\n\n'
    delivery += 'Probar en `/modo admin`, `/sala`: equipar/quitar 2p/4p de cada set y mezclar tiers; Mareas/Carnívora/Minero/Talador a T5 y T8; común T1 no escala; cambiar wt sin cambiar equipo, salir/entrar y morir. Comparar `sets ver`, `astraldef`, vida y lore; Protección y Ópalo; fx Bajo/Medio/Alto y categoría armaduras apagada. Probar ondas, flechas y maná con AuraSkills real, invocaciones con AstralClases, jefes inmunes, cancelación WorldGuard. Ascender con encantamientos, gema, reforja, +N, nombre, desgaste y alas; sin plata/materiales, T6 sin renacer/Santuario, doble confirmación y cambio de objeto. Entrar a arenas y salir: estadísticas históricas intactas; sin bonus PvP. Segundo jugador sin acceso privado. Prueba visual real y conjunto remoto pendientes.\n'
    delivery += '\nEnsayo reproducible: `tools/probar_sets_armadura_paper.py --java <Java25> --base .local/testsrv --node <node> --node-modules .local/asw-test/node_modules`. Resultado y hashes de los archivos ensayados: `build/sets-armadura/pruebas.json`. Usa Paper real y dos clientes, Vault real con proveedor económico simulado; no certifica el render, maná de AuraSkills ni el conjunto remoto completo.\n'
    delivery += '\nRegresiones ejecutadas: 28/28 de `test_gemas` + `test_defensa_xp`. En `test_forja_renacer` + `test_gemas` + `test_combat_requisitos`: 29/31; dos fallas preexistentes en archivos idénticos a HEAD: Archery T1 se espera 8 pero skill_tiers define 0; el JAR histórico de mesa guarda Archery 8 y mesa.json guarda 0. E1 no modifica ni publica esos archivos.\n'
    (ROOT / 'build/deploy/e1-armaduras.md').write_text(delivery, encoding='utf8')
    return OUT


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--jdk', required=True)
    ap.add_argument('--server', default=str(ROOT / '.local/testsrv'))
    args = ap.parse_args()
    print(build(args.jdk, args.server))
