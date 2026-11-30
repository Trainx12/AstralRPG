"""Danza T5: migracion puntual incluso para equipo v32, sin reconstruirlo."""
import json

IID = 'espada_sombras'


def migrate(files, items):
    def fn(name, lines):
        files[f'data/astral/function/{name}.mcfunction'] = '\n'.join(lines) + '\n'

    c = items[IID]['components']
    from special_weapons import requisito
    skill, required = requisito(IID)
    # Merge NBT: conserva gemas, identidad, forja y otros datos personales.
    # No subir v global: Combat v32 sigue siendo una migracion conservadora.
    old = '*[minecraft:custom_data~{astral:{id:"espada_sombras"}},!minecraft:custom_data~{astral:{tier:5}}]'
    for level in range(11):
        card = json.loads(files[f'data/astral/item_modifier/ficha/{IID}/{level}.json'])
        steps = [
            {'function': 'minecraft:set_custom_data', 'tag':
             '{astral:{tier:5},PublicBukkitValues:{"auraskills:item_requirements":{"auraskills:' + skill + '":' + str(required) + '}}}'},
            # replace:false reemplaza por ID solo los atributos propios del arma.
            {'function': 'minecraft:set_attributes', 'replace': False,
             'modifiers': [dict(attribute=m['type'], **{k: v for k, v in m.items() if k != 'type'})
                           for m in c['minecraft:attribute_modifiers']]},
            *[s for s in card if s['function'] == 'minecraft:set_lore'],
        ]
        # Nombres (item_name/custom_name), encantamientos, damage y max_damage intactos.
        files[f'data/astral/item_modifier/danza_ender/{level}.json'] = json.dumps(steps, ensure_ascii=False)
    slots = [f'container.{n}' for n in range(36)] + ['weapon.offhand']
    lines = [f'execute unless items entity @s container.* {old} unless items entity @s weapon.offhand {old} run return 0']
    for slot in slots:
        name = slot.replace('.', '_')
        checks = []
        for level in range(10, 0, -1):
            pred = old[:-1] + f',minecraft:enchantments~[{{enchantments:"astral:mejora_arma",levels:{level}}}]]'
            checks.append(f'execute if items entity @s {slot} {pred} run return run item modify entity @s {slot} astral:danza_ender/{level}')
        checks.append(f'item modify entity @s {slot} astral:danza_ender/0')
        fn(f'upgrade/danza_ender/{name}', checks)
        lines.append(f'execute if items entity @s {slot} {old} run function astral:upgrade/danza_ender/{name}')
    fn('upgrade/danza_ender', lines)
    # Al final: primero se aplica v32 a quien aun tenia requisitos antiguos.
    files['data/astral/function/upgrade/check.mcfunction'] += 'function astral:upgrade/danza_ender\n'
