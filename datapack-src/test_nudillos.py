"""Balance, requisitos y migracion conservadora de los Nudillos de Rubi."""
import json
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / 'build/AstralRPG-Items/data/astral'


class NudillosTests(unittest.TestCase):
    def test_balance_and_requirements(self):
        c = json.loads((PACK / 'loot_table/item/guantes_meteoro.json').read_text('utf8'))['pools'][0]['entries'][0]['functions'][0]['components']
        self.assertEqual(c['minecraft:attribute_modifiers'], [{
            'type': 'minecraft:attack_damage', 'id': 'astral:guantes_meteoro',
            'amount': .25, 'operation': 'add_multiplied_total', 'slot': 'offhand'}])
        self.assertIn('"auraskills:fighting":16', c['minecraft:custom_data'])
        lore = json.dumps(c['minecraft:lore'], ensure_ascii=False)
        self.assertIn('+25%', lore)
        self.assertIn('Combate 16', lore)
        self.assertNotIn('Combate 12', lore)
        rows = json.loads((ROOT / 'build/runtime/mesa.json').read_text('utf8'))
        self.assertEqual(next(r for r in rows if r['output'] == 'guantes_meteoro')['requirements'], {'auraskills:fighting': 16})

    def test_migration_preserves_custom_data_and_enchantments(self):
        modifiers = json.loads((PACK / 'item_modifier/guantes_mano_secundaria.json').read_text('utf8'))
        self.assertNotIn('minecraft:enchantments', modifiers[0]['components'])
        self.assertNotIn('minecraft:custom_data', modifiers[0]['components'])
        self.assertEqual(modifiers[1]['ops'], [{'source': 'requirements', 'target': 'PublicBukkitValues."auraskills:item_requirements"', 'op': 'replace'}])
        fn = (PACK / 'function/upgrade/guantes_mano_secundaria.mcfunction').read_text('utf8')
        self.assertIn('amount:0.25d', fn)
        self.assertIn('run return 0', fn.splitlines()[0])
        self.assertIn('requirements set value {"auraskills:fighting":16}', fn)
        self.assertIn('container.35', fn)
        self.assertIn('weapon.offhand', fn)

    def test_runtime_embeds_current_crafting_requirement(self):
        with zipfile.ZipFile(ROOT / 'build/runtime/AstralDecor.jar') as jar:
            self.assertEqual(jar.read('mesa.json'), (ROOT / 'build/runtime/mesa.json').read_bytes())
            self.assertIn(b'version: 1.25.2', jar.read('plugin.yml'))


if __name__ == '__main__':
    unittest.main()
