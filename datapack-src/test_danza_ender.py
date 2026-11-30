"""Contrato T5 y migracion puntual de Danza sin alterar datos personales."""
import json
import unittest
from pathlib import Path
from test_balance_equipo import item, damage, text, PACK
from special_weapons import WEAPONS, requisito
from escala import DANO, fmt

ROOT = Path(__file__).resolve().parents[1]


class DanzaEnderTests(unittest.TestCase):
    def test_t5_damage_skill_and_catalog(self):
        c = item('espada_sombras')
        self.assertEqual(WEAPONS['espada_sombras']['tier'], 5)
        self.assertEqual(damage(c), DANO[5])
        self.assertEqual(requisito('espada_sombras'), ('fighting', 34))
        self.assertIn('tier:5', c['minecraft:custom_data'])
        lore = '\n'.join(map(text, c['minecraft:lore']))
        for line in ('Tier: 5', 'Requiere: Combate 34', 'Cada golpe causa '+fmt(DANO[5])):
            self.assertIn(line, lore)
        self.assertEqual(c['minecraft:max_damage'], 7200)
        script = (ROOT/'build/gameplay/astral_armas_especiales.sk').read_text(encoding='utf8')
        self.assertIn(f'dano_danza: {DANO[5]}', script)
        rows = json.loads((ROOT/'build/runtime/mesa.json').read_text(encoding='utf8'))
        row = next(r for r in rows if r['output'] == 'espada_sombras')
        self.assertEqual(row['requirements'], {'auraskills:fighting': 34})
        self.assertEqual(row['ingredients'], [list(i) for i in WEAPONS['espada_sombras']['cost']])

    def test_migration_merges_only_own_attributes_and_tier(self):
        for level in range(11):
            steps = json.loads((PACK/f'item_modifier/danza_ender/{level}.json').read_text(encoding='utf8'))
            self.assertEqual([s['function'] for s in steps],
                             ['minecraft:set_custom_data', 'minecraft:set_attributes', 'minecraft:set_lore'])
            self.assertIn('tier:5', steps[0]['tag'])
            self.assertNotIn('v:', steps[0]['tag'])
            self.assertFalse(steps[1]['replace'])
            self.assertEqual(next(m['amount']+1 for m in steps[1]['modifiers']
                                  if m['attribute']=='minecraft:attack_damage'), DANO[5])
            expected = json.loads((PACK/f'item_modifier/ficha/espada_sombras/{level}.json').read_text(encoding='utf8'))
            self.assertEqual(steps[2], next(s for s in expected if s['function']=='minecraft:set_lore'))
        check = (PACK/'function/upgrade/check.mcfunction').read_text()
        self.assertTrue(check.endswith('function astral:upgrade/danza_ender\n'))
        scan = (PACK/'function/upgrade/danza_ender.mcfunction').read_text()
        self.assertIn('!minecraft:custom_data~{astral:{tier:5}}', scan)
        for slot in (*[f'container.{n}' for n in range(36)], 'weapon.offhand'):
            self.assertIn(f'if items entity @s {slot}', scan)
        # Combat v32 de otros items sigue siendo solo merge de requisitos.
        other = json.loads((PACK/'item_modifier/upgrade/espada_3.json').read_text())
        self.assertEqual([s['function'] for s in other], ['minecraft:set_custom_data'])


if __name__ == '__main__':
    unittest.main()
