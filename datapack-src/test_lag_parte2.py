"""Contrato de la entrega aislada y del ciclo de carga, sin assets privados."""
import json
from pathlib import Path
import unittest
import zipfile
import mazmorras_copias as mc
from santuario_azeroth import generate, commands, WORLD, BOUNDS
from instancias import copias

ROOT = Path(__file__).resolve().parents[1]


class LagParte2Tests(unittest.TestCase):
    def test_startup_never_forces_empty_copies(self):
        files = {}
        generate(files)
        load = files['data/astral/function/santuario/load.mcfunction']
        self.assertNotIn('forceload', load)
        self.assertEqual(load.count('keep_inventory true'), 6)

    def test_managed_tickets_and_load_before_teleport(self):
        script = mc.script()
        for dim in copias(WORLD):
            for action in ('add', 'remove'):
                self.assertIn(f'execute in minecraft:{dim} run forceload {action} ' + ' '.join(map(str, BOUNDS)), script)
        from mundos_cargados import areas_mazmorras
        count = sum(map(len, areas_mazmorras().values()))
        self.assertEqual(script.count('run forceload add'), count)
        self.assertEqual(script.count('run forceload remove'), count)
        entry = script[script.index('function maz_entrar'):script.index('command /mazentrar')]
        self.assertLess(entry.index('maz_carga({_d}, true)'), entry.index('wait 2 seconds'))
        self.assertLess(entry.index('wait 2 seconds'), entry.index('run minecraft:tp'))
        self.assertIn('{-maz.reserva::', entry)
        self.assertIn('{-maz.limpiando::', entry)
        # Un grupo puede tener al lider en otro mundo y companeros en lobby (regla existente).
        self.assertIn('set {_origen::%uuid of loop-value%} to world of loop-value', entry)
        self.assertIn('if world of loop-value is not {_origen::%uuid of loop-value%}:', entry)

    def test_reset_grace_uses_ticks_and_rechecks_occupants(self):
        script = '\n'.join(mc.carga_santuario())
        release = script[script.index('function maz_soltar'):]
        self.assertLess(release.index('wait 15 seconds'), release.index('maz_carga({_d}, false)'))
        self.assertIn('if maz_jugadores({_w}) is 0:', release)
        self.assertIn('if {-maz.reserva::%name of {_w}%} is not set:', release)
        self.assertNotIn('forceload remove all', commands())

    def test_delivery_has_no_accumulated_items_or_other_functions(self):
        with zipfile.ZipFile(ROOT / 'build/lag-parte2/zzzzz-AstralRPG-Copias.zip') as z:
            self.assertEqual(set(z.namelist()), {'pack.mcmeta', 'data/astral/function/santuario/load.mcfunction'})
            self.assertNotIn(b'forceload', z.read('data/astral/function/santuario/load.mcfunction'))
        manifest = json.loads((ROOT / 'build/lag-parte2/manifest.json').read_text('utf8'))
        self.assertEqual(len(manifest), 3)
        self.assertFalse(any(p['local'].endswith('AstralRPG-Items.zip') for p in manifest))


if __name__ == '__main__':
    unittest.main()
