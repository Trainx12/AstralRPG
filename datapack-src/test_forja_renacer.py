"""Cobertura de todas las recetas T6+ y prioridad del parche de fabricacion."""
import json
from pathlib import Path
import unittest
import zipfile

from forja_requisitos import pide_progreso, MENSAJE_RENACER, LORE
from deploy_forja_t6_renacer import PACK

ROOT = Path(__file__).resolve().parents[1]


class ForjaRenacer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with zipfile.ZipFile(ROOT / 'build/AstralRPG-Items.zip') as z:
            cls.files = {n: z.read(n) for n in z.namelist()}
        cls.rows = json.loads(ROOT.joinpath('build/runtime/mesa.json').read_text('utf8'))

    def test_all_high_recipes_stop_before_any_consumption(self):
        high = 0
        for rid, row in enumerate(self.rows, 1):
            components = json.loads(self.files[f'data/astral/loot_table/item/{row["output"]}.json'])['pools'][0]['entries'][0]['functions'][0]['components']
            # La marca exportada tambien incluye herramientas; materiales no entran.
            high += row['progression']
            forge = self.files[f'data/astral/function/forge/r/{rid}.mcfunction'].decode()
            altar = self.files.get(f'data/astral/function/altar/r/{row["output"]}.mcfunction', b'').decode()
            for context, text in [('forge', forge), ('altar', altar)]:
                if not text:
                    continue  # Dos recetas finales solo tienen via de Guia/mesa.
                with self.subTest(output=row['output'], context=context):
                    gate = f'execute if function astral:{context}/sin_renacer run return 0'
                    self.assertEqual(gate in text, row['progression'])
                    if row['progression']:
                        sant = f'execute if function astral:{context}/sin_sant run return 0'
                        self.assertLess(text.index(gate), text.index(sant))
                        mutations = [text.find(x) for x in ('run clear @s ', 'run item modify ', 'loot give ', 'loot spawn ') if x in text]
                        self.assertTrue(mutations)
                        self.assertLess(text.index(sant), min(mutations))
            if row['progression']:
                self.assertIn(LORE, json.dumps(components, ensure_ascii=False))
        self.assertGreater(high, 100)
        self.assertTrue(next(r for r in self.rows if r['output'] == 'taladro_titanio')['progression'])

    def test_classification_excludes_low_tiers_and_materials(self):
        for kind in ('weapon', 'armor', 'material'):
            for tier in range(1, 11):
                item = {'kind': kind, 'components': {'minecraft:custom_data': f'{{astral:{{tier:{tier}}}}}'}}
                self.assertEqual(pide_progreso(item), kind != 'material' and tier >= 6)

    def test_no_operator_or_hidden_switch_bypass(self):
        for context in ('forge', 'altar'):
            for check in ('sin_sant', 'sin_renacer'):
                text = self.files[f'data/astral/function/{context}/{check}.mcfunction'].decode()
                self.assertNotIn('ByTrainx', text)
                self.assertNotIn('#pub', text)
        self.assertIn(MENSAJE_RENACER, self.files['data/astral/function/forge/sin_renacer.mcfunction'].decode())
        self.assertIn('astral.santuario=1,astral.renac=1..', self.files['data/astral/function/altar/sin_sant.mcfunction'].decode())

    def test_final_overlay_overrides_every_high_recipe(self):
        with zipfile.ZipFile(ROOT / 'build/forja-t6-05-12' / PACK) as z:
            for n, data in self.files.items():
                if b'requiere renacer al menos una vez y vencer el Santuario.' in data:
                    self.assertEqual(z.read(n), data)
                if n.startswith(('data/astral/function/forge/', 'data/astral/function/altar/')) and (
                    b':forge/sin_renacer' in data or b':altar/sin_renacer' in data or n.endswith(('/sin_renacer.mcfunction', '/sin_sant.mcfunction'))):
                    self.assertEqual(z.read(n), data)
        # Un nombre no decide la prioridad real: la entrega exige habilitarlo last.
        self.assertNotIn('mob/roll', '\n'.join(z.namelist()))

    def test_table_packaging_and_both_event_checks(self):
        with zipfile.ZipFile(ROOT / 'build/runtime/AstralDecor.jar') as z:
            self.assertEqual(z.read('mesa.json'), ROOT.joinpath('build/runtime/mesa.json').read_bytes())
            self.assertIn(b'version: 1.25.10', z.read('plugin.yml'))
        source = ROOT.joinpath('datapack-src/runtime/AstralDecor.java').read_text('utf8')
        for method in ('prepareTable', 'takeTable'):
            body = source.split('public void ' + method + '(', 1)[1].split('\n    }', 1)[0]
            self.assertIn('!allowedTable(', body)
        self.assertIn('if(data.progression)', source)
        self.assertIn('getObjective("astral.renac")', source)
        self.assertIn('getObjective("astral.santuario")', source)


if __name__ == '__main__':
    unittest.main()
