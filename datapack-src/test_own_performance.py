"""Contrato del overlay propio contra funciones efectivas descargadas."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from probar_own_paper import snapshot
from own_performance import optimize, PREFIX


class OwnPerformanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before, _ = snapshot()
        cls.after = dict(cls.before)
        cls.changed = optimize(cls.after)

    def test_scope_and_idempotence(self):
        self.assertEqual(self.changed, {PREFIX + p + '.mcfunction' for p in [
            'upgrade/check', 'upgrade/versions_fast', 'loop/t5', 'player/lvl',
            'performance/lvl/lvl', 'performance/lvl/ht', 'performance/lvl/wt', 'performance/lvl/at']})
        self.assertEqual(optimize(self.after), set())

    def test_all_other_gameplay_byte_identical(self):
        # Incluye DefensaNivel, Proteccion/Filo, dano, sets, elites, sangrado,
        # remate, encantamientos, Asura, endstone, jefes, durabilidad y recetas.
        for path, body in self.before.items():
            if path not in self.changed:
                self.assertEqual(body, self.after[path], path)

    def test_migration_order_and_exact_predicates(self):
        original = self.before[PREFIX + 'upgrade/check.mcfunction'].decode()
        wrapper = self.after[PREFIX + 'upgrade/check.mcfunction']
        helper = self.after[PREFIX + 'upgrade/versions_fast.mcfunction']
        restored = wrapper.replace('function astral:upgrade/versions_fast\n', helper.split('\n', 1)[1])
        self.assertEqual(original, restored)
        self.assertEqual(helper.count('run function astral:upgrade/slot/'), 82)
        self.assertEqual(helper.splitlines()[0].count('unless items entity'), 6)

    def test_backpack_keeps_exact_uuid_check_and_cadence(self):
        before = self.before[PREFIX + 'loop/t5.mcfunction'].decode()
        after = self.after[PREFIX + 'loop/t5.mcfunction']
        guard = 'if items entity @s armor.head *[minecraft:custom_data~{PublicBukkitValues:{}}] '
        self.assertEqual(before, after.replace(guard, ''))

    def test_level_helpers_are_descending_same_item_checks(self):
        import re
        before = self.before[PREFIX + 'player/lvl.mcfunction'].decode()
        for key in ('lvl', 'ht', 'wt', 'at'):
            entries = re.findall(r'if items entity @s (.+) run scoreboard players set @s astral\.' + key + r' (\d+)', before)
            helper = self.after[PREFIX + 'performance/lvl/' + key + '.mcfunction']
            after = re.findall(r'if items entity @s (.+) run return run scoreboard players set @s astral\.' + key + r' (\d+)', helper)
            self.assertCountEqual(entries, after)
            self.assertEqual([int(t) for _, t in after], sorted((int(t) for _, t in entries), reverse=True))


if __name__ == '__main__':
    unittest.main()
