"""Auditoria independiente del paquete exacto destinado al servidor."""
import hashlib
import json
from pathlib import Path
import re
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/nudillos-27-11'


def entries(path):
    with zipfile.ZipFile(path) as z:
        return {n: z.read(n) for n in z.namelist()}


class IsolatedDeliveryTests(unittest.TestCase):
    def test_decor_keeps_every_class_and_other_recipe(self):
        base = entries(ROOT / '.local/nudillos-base/AstralDecor-server.jar')
        final = entries(OUT / 'AstralDecor.jar')
        self.assertEqual(base.keys(), final.keys())
        self.assertEqual({n for n in base if base[n] != final[n]}, {'mesa.json', 'plugin.yml'})
        rows = json.loads(base['mesa.json'])
        for row in rows:
            if row['output'] == 'guantes_meteoro': row['requirements']['auraskills:fighting'] = 16
        self.assertEqual(rows, json.loads(final['mesa.json']))
        self.assertEqual(base['plugin.yml'].replace(b'1.24.9', b'1.24.10'), final['plugin.yml'])

    def test_datapack_only_changes_gloves(self):
        base = entries(ROOT / '.local/nudillos-base/Items-server.zip')
        final = entries(OUT / 'AstralRPG-Items.zip')
        self.assertEqual(base.keys(), final.keys())
        delta = {n for n in base if base[n] != final[n]}
        self.assertEqual(delta, set(json.loads((OUT / 'manifest.json').read_text('utf8'))['datapack_changed']))
        for name in delta:
            self.assertTrue('guantes_meteoro' in name or name.endswith('guantes_mano_secundaria.json') or name.endswith('guantes_mano_secundaria.mcfunction'), name)
            self.assertNotIn(b'+10%', final[name])
            self.assertNotIn(b'Combate 12', final[name])
        # Comprobar TODO componente de atributo/PDC, incluyendo variantes del Herrero.
        def visit(value):
            if isinstance(value, dict):
                if value.get('id') == 'astral:guantes_meteoro':
                    self.assertEqual(value['amount'], .25)
                    self.assertEqual(value['operation'], 'add_multiplied_total')
                    self.assertEqual(value['slot'], 'offhand')
                for v in value.values(): visit(v)
            elif isinstance(value, list):
                for v in value: visit(v)
            elif isinstance(value, str) and 'auraskills:fighting' in value:
                self.assertIn('"auraskills:fighting":16', value)
        for name in delta:
            if name.endswith('.json'): visit(json.loads(final[name]))

    def test_menus_preserve_every_other_block(self):
        for path in (OUT / 'gui_menus').glob('*.yml'):
            base = (ROOT / 'build/abrir-todo-27-11/gui_menus' / path.name).read_bytes().decode('utf8')
            final = path.read_bytes().decode('utf8')
            split = lambda s: re.split(r'(?=^  \x27[^\n]+\x27:\r?$)', s, flags=re.M)
            a, b = split(base), split(final)
            self.assertEqual(len(a), len(b))
            for old, new in zip(a, b):
                if "item_model: 'astral:guantes_meteoro'" in old:
                    self.assertIn('+25%', new)
                    self.assertIn('Combate 16', new)
                    self.assertIn('mano secundaria', new)
                else: self.assertEqual(old, new)

    def test_manifest_hashes_and_guard_contents(self):
        manifest = json.loads((OUT / 'manifest.json').read_text('utf8'))
        for n, row in manifest['files'].items():
            for algo in ('sha1', 'sha256'):
                self.assertEqual(row[algo], hashlib.new(algo, (OUT / n).read_bytes()).hexdigest())
        guard = entries(OUT / 'AstralNudillos.jar')
        self.assertEqual(set(guard), {'plugin.yml', 'astral/AstralNudillos.class'})
        self.assertIn(b'depend: [AstralDecor, AuraSkills]', guard['plugin.yml'])


if __name__ == '__main__':
    unittest.main()
