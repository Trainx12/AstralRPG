"""Tabla final de Combat del 28/11, incluidos especiales y equipo existente."""
import json
import os
from pathlib import Path
import re
import unittest
import zipfile

from items import SWORDS, AXES, SCYTHES, SPEARS, CUCHILLOS, ARMOR_LEVELS, COMBAT_LEVELS
from skill_tiers import requirements

ROOT = Path(__file__).resolve().parents[1]


class CombatRequisitosTest(unittest.TestCase):
    def test_family_boundaries(self):
        for family in (SWORDS, AXES, SCYTHES, SPEARS, CUCHILLOS):
            self.assertEqual([w['lvl'] for w in family[2:]], [22,28,34,40,47,54,61,70])
        self.assertEqual([w['lvl'] for w in SWORDS[:2]], [4, 16])
        self.assertEqual([w['lvl'] for w in SPEARS[:2]], [4, 15])
        self.assertEqual(ARMOR_LEVELS['berserker'], tuple(requirements()['fighting']))
        self.assertEqual(requirements()['sorcery'][:3], [0, 14, 20])
        self.assertEqual(requirements()['archery'][:3], [8, 14, 20])

    def test_exported_requirements_and_migration(self):
        pack = Path(os.environ.get('ASTRAL_TEST_PACK', ROOT / 'build/combat-28-11/Combat-actualizacion.zip'))
        count = 0
        with zipfile.ZipFile(pack) as z:
            for name in z.namelist():
                if not name.startswith('data/astral/loot_table/item/'):
                    continue
                c = json.loads(z.read(name))['pools'][0]['entries'][0]['functions'][0]['components']
                raw = c['minecraft:custom_data']
                tier = re.search(r'\btier:(\d+)', raw)
                level = re.search(r'"auraskills:fighting":(\d+)', raw)
                if not tier or not level or int(tier[1]) < 3:
                    continue
                with self.subTest(item=name):
                    count += 1
                    self.assertEqual(int(level[1]), COMBAT_LEVELS[int(tier[1])])
                    self.assertIn('v:32', raw)
                    self.assertIn('Requiere: Combate ' + level[1], str(c['minecraft:lore']))
            self.assertIn('v:32', z.read('data/astral/function/upgrade/check.mcfunction').decode())
        self.assertGreater(count, 80)

    def test_automatic_migration_only_merges_metadata(self):
        pack = Path(os.environ.get('ASTRAL_TEST_PACK', ROOT / 'build/combat-28-11/Combat-actualizacion.zip'))
        with zipfile.ZipFile(pack) as z:
            for iid in ('espada_3', 'guantes_meteoro', 'berserker_5_chestplate'):
                data = json.loads(z.read(f'data/astral/item_modifier/upgrade/{iid}.json'))
                self.assertEqual([x['function'] for x in data], ['minecraft:set_custom_data'])
                tag = json.loads(data[0]['tag'])
                self.assertEqual(tag['astral'], {'v': 32})
                self.assertLessEqual(set(tag), {'astral', 'PublicBukkitValues'})


if __name__ == '__main__':
    unittest.main()
