import io
import unittest
import zipfile
from pathlib import Path
from lag_compat import incendium_patches, stellarity_patches

ROOT = Path(__file__).resolve().parents[1]


class LagCompatTests(unittest.TestCase):
    def test_unknown_original_fails_closed(self):
        for patch, path in [(incendium_patches, 'data/incendium/function/clocks/main.mcfunction'),
                            (stellarity_patches, 'data/stellarity/function/main.mcfunction')]:
            with self.subTest(patch=patch.__name__):
                data = io.BytesIO()
                with zipfile.ZipFile(data, 'w') as z:
                    z.writestr(path, 'say upstream changed\n')
                with zipfile.ZipFile(data) as z, self.assertRaises(AssertionError):
                    patch(z)

    def test_incendium_portable_handlers_unchanged(self):
        path = ROOT / '.local/incendium/Incendium-5.4.12.zip'
        if not path.exists():
            self.skipTest('Original privado no instalado')
        with zipfile.ZipFile(path) as z:
            patches = incendium_patches(z)
            for clock in ['1s', '2t']:
                name = f'data/incendium/function/clocks/{clock}.mcfunction'
                self.assertEqual(patches[name], z.read(name).decode())
            name = 'data/incendium/function/clocks/main.mcfunction'
            changed = patches[name]
            self.assertEqual(changed.count('predicate=incendium:holding/'), 2)
            self.assertEqual(changed.count('run effect clear @s'), 2)
            self.assertEqual(z.read(name).decode().count('predicate=incendium:holding/'), 4)
            self.assertNotIn('in minecraft:the_nether', changed)
            self.assertEqual(changed.count('if score $toggle in.constants matches 1 as'), 3)

    def test_stellarity_portable_handlers_unchanged(self):
        path = ROOT / '.local/stellarity/Stellarity-5.4.2.zip'
        if not path.exists():
            self.skipTest('Original privado no instalado')
        with zipfile.ZipFile(path) as z:
            patches = stellarity_patches(z)
            original = z.read('data/stellarity/function/main.mcfunction').decode()
            self.assertNotIn('data/stellarity/function/main.mcfunction', patches)
            entity = patches['data/stellarity/function/entity/main.mcfunction']
            self.assertEqual(entity.count('@e[tag=stellarity.shulking.body]'), 1)
            self.assertIn('#shulking.compat_seen', entity)


if __name__ == '__main__':
    unittest.main()
