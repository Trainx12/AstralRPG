"""Verificaciones E14 sobre deltas reales, sin red ni arte nuevo."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from preparar_expansion_final import ROOT, FOLDERS, MODEL_IDS, merge, model_delta, read_zip, menus, write_zip


class ExpansionFinalTests(unittest.TestCase):
    def test_merge_preserves_base_and_all_deltas(self):
        with tempfile.TemporaryDirectory(dir=ROOT / '.local', prefix='e14-pack-') as tmp:
            base = Path(tmp) / 'base.zip'
            files = read_zip(ROOT / 'build/AstralRPG-Textures.zip')
            files['assets/previo/conservar.bin'] = b'entrada ajena intacta'
            write_zip(base, files)
            result = merge(base, hashlib.sha1(base.read_bytes()).hexdigest())
            self.assertEqual(result['assets/previo/conservar.bin'], files['assets/previo/conservar.bin'])
            expected = {}
            for folder in FOLDERS:
                expected.update(read_zip(ROOT / 'build' / folder / 'pack-delta.zip'))
            from pack_audit import relocate_model_textures
            relocate_model_textures(expected)
            for name, body in expected.items():
                self.assertEqual(result[name], body, name)
            refs = json.loads(result['assets/minecraft/font/default.json'])['providers']
            for id in ('e4', 'e5', 'e8', 'e9', 'e10'):
                self.assertIn(dict(type='reference', id='astral:' + id), refs)
            with self.assertRaises(ValueError):
                merge(base, '0' * 40)
            # La reubicación histórica de E2/E3 mantiene los PNG originales.
            for name, body in expected.items():
                if '/textures/item/e2/' in name or '/textures/item/e3/' in name:
                    self.assertEqual(body, expected[name.replace('/textures/item/', '/textures/')])

    def test_model_deltas_are_complete(self):
        for folder, ids in MODEL_IDS.items():
            delta = model_delta(ROOT / f'build/{folder}/model-delta.zip', ids)
            self.assertTrue(delta)
            self.assertTrue(all(n.startswith('assets/bettermodel/') for n in delta))

    def test_original_art_is_copied_exactly(self):
        original = read_zip(ROOT / 'build/AstralRPG-Textures.zip')
        delta = read_zip(ROOT / 'build/armaduras-nuevas/pack-delta.zip')
        for n in ['assets/astral/font/e13.json', *[
                f'assets/astral/textures/font/arte_sistemas/armaduras_especiales_{i}.png' for i in range(6)]]:
            self.assertEqual(delta[n], original[n])
        clan = read_zip(ROOT / 'build/clanes/pack-delta.zip')
        for id in ('misiones', 'nivel', 'ranking', 'anterior', 'siguiente', 'cerrar'):
            n = f'assets/astral/items/items_expansion/menu/clan_{id}.json'
            self.assertEqual(clan[n], original[n])

    def test_accumulated_menus_and_compatible_jars(self):
        menus()  # Rechaza la falta de cualquiera de los accesos E4–E13.
        # Los JAR puente deben conservar exactamente las clases de Accesorios actualizadas.
        latest = read_zip(ROOT / 'build/accesorios/AstralAccesorios.jar')
        fishing = read_zip(ROOT / 'build/pesca/AstralAccesorios.jar')
        for n, b in latest.items():
            if n.endswith('.class'):
                self.assertEqual(fishing[n], b, n)
        # Lore definitivo es el que se incluye en la entrega acumulada E13.
        self.assertEqual(read_zip(ROOT / 'build/lore/AstralLore.jar'),
                         read_zip(ROOT / 'build/armaduras-nuevas/AstralLore.jar'))


if __name__ == '__main__':
    unittest.main()
