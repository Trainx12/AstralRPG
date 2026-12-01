"""Evita el doble inicio y el doble escalado de las plantas de MythicMobs."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import yaml
from mobs import tanda3a
import tanda4b_world

ROOT = Path(__file__).resolve().parents[1]
GUARDED_ROLL = ('command{c="execute as <caster.uuid> unless entity '
                '@s[tag=astral.hpname] at @s run function astral:mob/roll"} @self')


class PlantaInicioTests(unittest.TestCase):
    def test_generated_initializers_guard_roll_and_keep_one_spawn_hook(self):
        # Regenera aislado y compara con las salidas que se entregan al servidor.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(tanda3a, 'ROOT', root), patch.object(tanda4b_world, 'ROOT', root):
                tanda3a.generate()
                tanda4b_world.generate({})
            for file, mob_id, init in (
                ('tanda3a.yml', 'astral_bosque_planta', 'AST_PLANTA_INICIO'),
                ('tanda4b.yml', 'astral_planta_salvaje', 'AST_PLANTA_SALVAJE_INICIO'),
            ):
                with self.subTest(mob=mob_id):
                    data = {}
                    for folder in ('mobs', 'skills'):
                        path = Path('build/mythicmobs') / folder / file
                        data[folder] = yaml.safe_load((root / path).read_text(encoding='utf8'))
                        self.assertEqual(data[folder], yaml.safe_load((ROOT / path).read_text(encoding='utf8')))
                    hooks = data['mobs'][mob_id]['Skills']
                    self.assertEqual([s for s in hooks if '~onSpawn' in s],
                                     [f'skill{{s={init}}} @self ~onSpawn'])
                    self.assertIn('skill{s=AST_MUERTE} @self ~onDeath', hooks)
                    steps = data['skills'][init]['Skills']
                    self.assertEqual([s for s in steps if 'mob/roll' in s], [GUARDED_ROLL])
                    self.assertLess(steps.index(GUARDED_ROLL), steps.index('skill{s=AST_PLANTA_MODELO} @self'))
                    if file == 'tanda4b.yml':
                        self.assertIn('addtag{tag=astral.wildplant} @self', steps)
                        self.assertFalse(any('ad.bosque' in s or 'ad.vanilla' in s for s in steps))
                        self.assertTrue(any('tanda4b/planta/drop' in s and '~onDeath' in s for s in hooks))


if __name__ == '__main__':
    unittest.main()
