"""Parser del retiro manual: límites, copias, terreno intacto e idempotencia."""
from copy import deepcopy
import json
import re
import unittest

import retiro_secretos_manuales as R


class ManualRetirement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = R.inventory()
        cls.body = R.commands(cls.data)

    def test_all_fill_cells_and_registered_origins(self):
        expected = {
            'fosa': [(15,109,100), (48,106,36), (-48,106,38), (-12,97,85)],
            'nave': [(-22,71,78), (-31,78,65), (-34,78,57), (-56,74,50)],
            'santuario': [(244,63,286), (266,63,283), (234,63,279), (277,63,271)],
        }
        for d in self.data['dungeons']:
            self.assertEqual([tuple(p['origin']) for p in d['placements']], expected[d['id']])
            self.assertEqual([p['coordinates'] for p in d['placements']], [36,125,126,245])
            self.assertLessEqual(len(d['blocks']), 532)  # Puede haber solapamiento.
            self.assertEqual(len(d['blocks']), len({tuple(r['pos']) for r in d['blocks']}))
            for p in d['placements']:
                x,y,z = p['origin']
                self.assertIn([x,y,z], [r['pos'] for r in d['blocks']])
        self.assertEqual([len(d['dimensions']) for d in self.data['dungeons']], [3,3,6])
        self.assertTrue(any(r['expected']==['minecraft:air'] for d in self.data['dungeons'] for r in d['blocks']))

    def test_source_matches_private_positions_when_available(self):
        backup = R.ROOT/'.local/respaldo-mazmods-10-12'
        if not backup.exists():
            self.skipTest('Respaldo privado no disponible; instantánea pública reproducible')
        import yaml
        source = json.loads(R.SOURCE.read_text(encoding='utf8'))
        cfg = yaml.safe_load((backup/'config.yml').read_text(encoding='utf8'))
        self.assertEqual(source['prefabs'], cfg['prefabs'])
        for key, positions in source['positions'].items():
            actual = yaml.safe_load((backup/f'posiciones/{key}.yml').read_text(encoding='utf8'))
            self.assertEqual(positions, {s: actual[s] for s in ('secrets','puzzles')})
        self.assertFalse(yaml.safe_load((backup/'estado.yml').read_text(encoding='utf8')).get('walls'))

    def test_inconsistent_anchor_rejected(self):
        source = json.loads(R.SOURCE.read_text(encoding='utf8'))
        source['positions']['fosa']['puzzles']['admin_memoria_bloques']['nodes'][0][0] += 1
        with self.assertRaises(ValueError):
            R.inventory(source)

    def test_parser_and_safe_idempotent_application_to_each_copy(self):
        expected_rows = {(w,tuple(r['pos'])): r for d in self.data['dungeons'] for w in d['dimensions'] for r in d['blocks']}
        loaded = set()
        mutations = []
        for line in self.body.splitlines():
            if line.startswith('#'):
                continue
            m = re.fullmatch(r'execute in minecraft:(\S+) run forceload (add|remove) (-?\d+) (-?\d+)', line)
            if m:
                w, action, x, z = m.groups()
                key = (w,int(x)>>4,int(z)>>4)
                if action == 'add':
                    self.assertNotIn(key,loaded)
                    loaded.add(key)
                else:
                    self.assertIn(key,loaded)
                    loaded.remove(key)
                continue
            m = re.fullmatch(r'execute in minecraft:(\S+) if block (-?\d+) (-?\d+) (-?\d+) (minecraft:\w+) run setblock (-?\d+) (-?\d+) (-?\d+) minecraft:air', line)
            self.assertIsNotNone(m,line)
            w,x,y,z,state,tx,ty,tz = m.groups()
            self.assertEqual((x,y,z),(tx,ty,tz))
            pos = tuple(map(int,(x,y,z)))
            self.assertIn((w,int(x)>>4,int(z)>>4), loaded)
            row = expected_rows[w,pos]
            self.assertEqual(row['action'],'remove_piece')
            self.assertIn(state,row['expected'])
            self.assertTrue(R.piece(state))
            mutations.append(((w,pos),state))
        self.assertFalse(loaded)
        self.assertEqual({k for k,_ in mutations}, {k for k,r in expected_rows.items() if r['action']=='remove_piece'})
        for foreign in (False,True):
            blocks = {k: 'minecraft:bedrock' if foreign else r['expected'][0] for k,r in expected_rows.items()}
            before = deepcopy(blocks)
            for _ in range(2):
                for key,state in mutations:
                    if R.material(blocks[key])==state:
                        blocks[key]='minecraft:air'
                for key,row in expected_rows.items():
                    self.assertEqual(blocks[key], 'minecraft:air' if row['action']=='remove_piece' and not foreign else before[key])

    def test_generated_outputs_are_reproducible(self):
        self.assertEqual((R.ROOT/'build/mazmods/retirar-secretos-3.txt').read_text(encoding='utf8'),self.body)
        self.assertEqual(json.loads((R.ROOT/'build/mazmods/retiro-manuales-inventario.json').read_text(encoding='utf8')),self.data)
        self.assertEqual((R.ROOT/'build/deploy/retirar-secretos-3.md').read_text(encoding='utf8'),R.delivery(self.data))


if __name__ == '__main__':
    unittest.main()
