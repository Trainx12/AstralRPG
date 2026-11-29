"""Alas funcionales: modificadores en el lugar y confirmacion privada en la Forja."""
import copy
import json

LINE = {'text': 'Alas del Vacio: planeo + impulso (Shift)', 'color': 'light_purple', 'italic': False}
MARK = '*[minecraft:custom_data~{astral:{alas_vacio:1b}}]'
COST = 150_000_000


def patch_gameplay(text):
    anchor = '                if chestplate of loop-player is elytra:\n'
    addition = ('                    execute console command "naveidentify %name of loop-player%"\n'
                '                    if scoreboard tags of loop-player contains "astral.alas_vacio":\n'
                '                        set gliding state of loop-player to false\n'
                '                        continue\n')
    if text.count(anchor) != 1:
        raise ValueError('Control de elitras ausente o ambiguo; revisar copia remota.')
    if anchor + addition in text:
        return text
    if 'naveidentify ' in text or 'function astral:navepremios/identify' in text:
        raise ValueError('Parche de elitras desconocido; revisar copia remota.')
    return text.replace(anchor, anchor+addition, 1)


def patch_services(text):
    text = text.replace('set slot 9 of {_inv} to elytra named "&dAlas del Vacio"',
                        'set slot 9 of {_inv} to asg_icon("astral:alas_vacio", "&dAlas del Vacio")')
    anchor = '    asg_refresh({_p})\n    open {_inv} to {_p}'
    addition = '''    # Acceso a Alas del Vacio: publico con navepremios publico (29/11), si no solo el dueno.
    if {_mode} is "forge":
        set {_alasok} to {navepremios.publico}
        if name of {_p} is "ByTrainx":
            set {_alasok} to true
        if {_alasok} is true:
            set slot 9 of {_inv} to asg_icon("astral:alas_vacio", "&dAlas del Vacio")
            set lore of slot 9 of {_inv} to "&7Combinar o separar alas de una pechera." and "&7Sostene la pechera en la mano principal."
'''
    click = '    if {_slot} is 53:\n        close player\'s inventory'
    hook = '''    if {_slot} is 9:
        if {asg.mode::%{_id}%} is "forge":
            close player's inventory
            wait 1 tick
            execute player command "alasforja"
        stop
'''
    if text.count(anchor) != 1 or text.count(click) != 1:
        raise ValueError('Herrero ausente o ambiguo; revisar copia remota.')
    if addition+anchor in text and hook+click in text:
        return text
    if 'alasforja' in text or 'Alas del Vacio' in text:
        raise ValueError('Parche del Herrero desconocido; revisar copia remota.')
    return text.replace(anchor, addition+anchor, 1).replace(click, hook+click, 1)


def variant(asset):
    ns, path = asset.split(':', 1)
    return 'astral:' + ns + '_' + path + '_vacio'


def equipment_assets(entries):
    """Deriva en el mismo circuito que la fuente: nunca copia privados al publico."""
    result = {}
    for path, value in entries.items():
        parts = path.split('/')
        if len(parts) < 4 or parts[0] != 'assets' or parts[2] != 'equipment' or not path.endswith('.json'):
            continue
        asset = parts[1] + ':' + '/'.join(parts[3:])[:-5]
        if asset == 'astral:alas_vacio' or asset.endswith('_vacio'):
            continue
        data = json.loads(value)
        if 'humanoid' not in data.get('layers', {}):
            continue
        data['layers']['wings'] = [{'texture': 'astral:alas_vacio'}]
        result['assets/astral/equipment/' + variant(asset).split(':')[1] + '.json'] = json.dumps(data).encode()
    return result


def preserve_modifiers(files):
    """Mezcla custom_data en pecheras y restaura alas solo en piezas marcadas.

    Se ejecuta al FINAL de build.py: cubre migracion, ficha del Herrero y tier.
    Los otros componentes conservan los modificadores originales.
    """
    for path in list(files):
        if not path.startswith('data/astral/item_modifier/') or not any('/'+p+'/' in path for p in ('upgrade', 'ficha', 'forja')):
            continue
        if 'chestplate' not in path:
            continue
        original = json.loads(files[path])
        steps = original if isinstance(original, list) else [original]
        asset = next((step['components']['minecraft:equippable']['asset_id']
                      for step in steps if step.get('components', {}).get('minecraft:equippable', {}).get('slot') == 'chest'
                      and 'asset_id' in step['components']['minecraft:equippable']), None)
        # Mezclar custom_data conserva las claves personales; el resto de la
        # mejora usa exactamente sus modificadores anteriores.
        result = []
        for step in copy.deepcopy(steps):
            cd = step.get('components', {}).pop('minecraft:custom_data', None)
            result.append(step)
            if cd is not None:
                result.append({'function': 'minecraft:set_custom_data', 'tag': cd})
        tail = []
        if asset:
            eq = copy.deepcopy(next(s['components']['minecraft:equippable'] for s in steps
                                    if 'minecraft:equippable' in s.get('components', {})))
            eq['asset_id'] = variant(asset)
            tail += [{'function': 'minecraft:set_components', 'components': {
                'minecraft:equippable': eq, 'minecraft:glider': {}}},
                {'function': 'minecraft:set_custom_data', 'tag': '{astral:{alas_asset:"'+asset+'"}}'}]
        if any('minecraft:lore' in s.get('components', {}) or s.get('function') == 'minecraft:set_lore' for s in steps):
            tail.append({'function': 'minecraft:set_lore', 'lore': [LINE], 'mode': 'append'})
        if tail:
            result.append({'function': 'minecraft:filtered', 'item_filter': {
                'predicates': {'minecraft:custom_data': '{astral:{alas_vacio:1b}}'}}, 'on_pass': tail})
        files[path] = json.dumps(result, ensure_ascii=False)
