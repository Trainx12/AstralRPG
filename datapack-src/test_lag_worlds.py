import unittest
from lag_worlds import localize


class LagWorldTests(unittest.TestCase):
    def test_namespaces_do_not_collide(self):
        files = {f'data/{ns}/function/main.mcfunction':
                 f'execute as @e[type=item,tag={ns}] at @s run function {ns}:item\n'
                 for ns in ('kohara', 'stellarity')}
        helpers = localize(files, list(files), 'test')
        self.assertEqual(len(helpers), 2)
        self.assertTrue(any('/kohara/' in p for p in helpers))
        self.assertTrue(any('/stellarity/' in p for p in helpers))

    def test_preserve_position_and_global_order_sensitive_queries(self):
        path = 'data/test/function/main.mcfunction'
        original = '\n'.join([
            'execute as @e[type=item,distance=..4] at @s run function test:a',
            'execute as @e[type=item,sort=nearest] at @s run function test:b',
            'execute as @e[type=item,limit=1] at @s run function test:c',
            'execute as @e[type=item] run function test:d',
        ])
        files = {path: original}
        self.assertEqual(localize(files, [path], 'test'), {})
        self.assertTrue(files[path].endswith(original + '\n'))

    def test_single_world_optimization_and_fallbacks(self):
        path = 'data/test/function/main.mcfunction'
        original = 'execute as @e[type=item,tag=x] at @s run function test:a'
        files = {path: original}
        helpers = localize(files, [path], 'test')
        self.assertEqual(len(helpers), 1)
        self.assertIn('@e[x=0,type=item,tag=x] at @s', next(iter(helpers.values())))
        self.assertIn('unless score #lag.ready', files[path])
        self.assertIn('[1] run ' + original, files[path])
        self.assertIn('unless data storage astral:lag worlds.', files[path])
        self.assertIn('item\n', files['astral-lag-groups.txt'])


if __name__ == '__main__':
    unittest.main()
