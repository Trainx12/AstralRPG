"""Contrato de cadencias y preservacion exacta de las rutas con tiempo."""
import unittest
import zipfile
import io
import subprocess
from pathlib import Path
from lag_compat import incendium_patches, stellarity_patches
from lag_cadence import stellar, incendium
from stellarity_balance import animal_patch

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless((ROOT / '.local/stellarity/Stellarity-5.4.2.zip').exists() and
                     (ROOT / '.local/incendium/Incendium-5.4.12.zip').exists(), 'Originales privados no instalados')
class CadenceTests(unittest.TestCase):
    def test_own_timers_and_endstone_are_byte_identical_to_previous_delivery(self):
        previous = subprocess.check_output(['git', 'show', 'b9eaeb78:build/AstralRPG-Items.zip'], cwd=ROOT)
        with zipfile.ZipFile(io.BytesIO(previous)) as before, zipfile.ZipFile(ROOT / 'build/AstralRPG-Items.zip') as after:
            paths = ['data/astral/function/' + n + '.mcfunction' for n in
                     ['tick', 'loop/t5', 'mine/endstone']]
            paths += [p for p in before.namelist() if p.startswith('data/astral/function/tanda4b/asura/')]
            for path in paths:
                self.assertEqual(before.read(path), after.read(path), path)
        # Items ya tenia trabajo previo sin publicar; Defensa se compara con el
        # Compat vigente, que es el artefacto que esta tarea reemplaza.
        previous = subprocess.check_output(['git', 'show', 'b9eaeb78:build/stellarity/AstralStellarity-Compat.zip'], cwd=ROOT)
        with zipfile.ZipFile(io.BytesIO(previous)) as before, zipfile.ZipFile(ROOT / 'build/stellarity/AstralStellarity-Compat.zip') as after:
            path = 'data/astral/function/player/def.mcfunction'
            self.assertEqual(before.read(path), after.read(path))

    def test_stellar_keeps_timed_paths_and_splits_only_cauldron_discovery(self):
        with zipfile.ZipFile(ROOT / '.local/stellarity/Stellarity-5.4.2.zip') as z:
            files = stellarity_patches(z)
            for name in ['kohara/main', 'stellarity/main', 'stellarity/item/main', 'stellarity/entity/main',
                         'stellarity/sfx/main', 'stellarity/util/main', 'stellarity/block/main', 'stellarity/mechanic/main']:
                ns, path = name.split('/', 1)
                path = f'data/{ns}/function/{path}.mcfunction'
                files.setdefault(path, z.read(path).decode())
            files['data/stellarity/function/entity/main.mcfunction'] = animal_patch(files['data/stellarity/function/entity/main.mcfunction'])
            before = files.copy()
            stellar(files, z)
            for name in ['item', 'sfx', 'util', 'block', 'mechanic']:
                path = f'data/stellarity/function/{name}/main.mcfunction'
                self.assertEqual(files[path], before[path])
            for path, body in before.items():
                for line in body.splitlines():
                    if any(token in line for token in ['kohara.status_effect.tick', 'kohara:as_players',
                        'kohara:heal/reset_hp', 'particle_main', 'crystal/main', 'loop/marker/main', 'loop/player/main',
                        'entity/dragon/main', 'convert_sheep', 'shulking/', 'empress_of_light/']):
                        self.assertIn(line, files[path])
            path = 'data/stellarity/function/loop/item_loop.mcfunction'
            head = files[path].split('execute if score #cad.')[0]
            self.assertTrue(z.read(path).decode().startswith(head))
            self.assertEqual(head + files['data/astral/function/cadence/cauldron_discovery.mcfunction'], z.read(path).decode())

    def test_incendium_keeps_combat_frozen_and_clocks(self):
        with zipfile.ZipFile(ROOT / '.local/incendium/Incendium-5.4.12.zip') as z:
            files = incendium_patches(z)
            before = files.copy()
            incendium(files)
            main = files['data/incendium/function/clocks/main.mcfunction']
            for line in before['data/incendium/function/clocks/main.mcfunction'].splitlines():
                if any(token in line for token in ['entity/mob/main', 'entity/other/main', 'in.frozen 1',
                    'technical/main', 'castle/main', 'player/main', 'effect clear', 'border_of_life']):
                    self.assertIn(line, main)
            for name in ['1s', '2t', '7s']:
                path = f'data/incendium/function/clocks/{name}.mcfunction'
                self.assertEqual(files[path], before[path])
            self.assertNotIn('$toggle', main)
            self.assertEqual(main.count('function astral:cadence/'), 4)


if __name__ == '__main__':
    unittest.main()
