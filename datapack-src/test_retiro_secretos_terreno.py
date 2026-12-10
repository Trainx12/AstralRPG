"""Cobertura histórica, restauración exacta, idempotencia y protección ajena."""
import json
import re
import unittest
import retiro_secretos_terreno as R


class Terrain(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = R.inventory()
        cls.body = R.commands(cls.data)

    def test_generated_matches_original_maps(self):
        stored = json.loads((R.OUT/'retiro-terreno-inventario.json').read_text(encoding='utf8'))
        self.assertEqual(stored['dungeons'], self.data)
        self.assertEqual((R.OUT/'retirar-secretos-2.txt').read_text(encoding='utf8'), self.body)

    def test_each_version_and_runtime_open_walls_restore_exactly(self):
        for dungeon in self.data:
            targets = {tuple(r['pos']): r['target'] for r in dungeon['blocks']}
            for revision in R.REVISIONS:
                blocks = dict(targets)
                for line in R.git_file(revision, f'{R.ART}/{dungeon["id"]}_comandos.txt').splitlines():
                    m = R.PLACEMENT.fullmatch(line)
                    if m:
                        x,y,z,state = m.groups()
                        blocks[int(x),int(y),int(z)] = state
                # Reproduce primer retiro y pared abierta por runtime.
                for row in dungeon['blocks']:
                    if 'minecraft:air' in row['expected']:
                        blocks[tuple(row['pos'])] = 'minecraft:air'
                for _ in range(2):  # también debe ser idempotente
                    self.apply(dungeon, blocks)
                    self.assertEqual(blocks, targets, (revision, dungeon['id']))

    def apply(self, dungeon, blocks):
        world = dungeon['world']
        pattern = re.compile(rf'execute in minecraft:{world} if block (-?\d+) (-?\d+) (-?\d+) (\S+) run setblock (-?\d+) (-?\d+) (-?\d+) (\S+)')
        for line in self.body.splitlines():
            m = pattern.fullmatch(line)
            if not m:
                continue
            x,y,z,expected,tx,ty,tz,target = m.groups()
            self.assertEqual((x,y,z), (tx,ty,tz))
            pos = tuple(map(int,(x,y,z)))
            self.assertIn(pos, blocks)
            if R.material(blocks[pos]) == expected:
                blocks[pos] = target

    def test_unexpected_materials_untouched(self):
        for dungeon in self.data:
            blocks = {tuple(r['pos']): 'minecraft:bedrock' for r in dungeon['blocks']}
            old = dict(blocks)
            self.apply(dungeon, blocks)
            self.assertEqual(blocks, old)

    def test_chunks_and_entities_are_bounded(self):
        loaded = set()
        mutations = 0
        for line in self.body.splitlines():
            m = re.fullmatch(r'execute in minecraft:(\S+) run forceload (add|remove) (-?\d+) (-?\d+)', line)
            if m:
                world, action, x,z = m.groups()
                key = world,int(x)>>4,int(z)>>4
                if action == 'add':
                    self.assertNotIn(key, loaded)
                    loaded.add(key)
                else:
                    loaded.remove(key)
            m = re.match(r'execute in minecraft:(\S+) if block (-?\d+) (-?\d+) (-?\d+)',line)
            if m:
                world,x,y,z = m.groups()
                self.assertIn((world,int(x)>>4,int(z)>>4),loaded)
                mutations += 1
            if 'minecraft:kill' in line:
                self.assertRegex(line, r'@e\[type=minecraft:(item_display|text_display|interaction|marker),tag=')
                self.assertIn(',dx=',line)
                self.assertIn(',dy=',line)
                self.assertIn(',dz=',line)
                self.assertNotIn('astral.sincombate',line)
        self.assertFalse(loaded)
        self.assertGreater(mutations, 3000)


if __name__ == '__main__':
    unittest.main()
