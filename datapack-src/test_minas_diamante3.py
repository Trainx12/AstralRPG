"""Geometria y comandos de la ampliacion aislada de Diamante III."""
import math
import re
import unittest

import minas


def volume(b):
    return math.prod(b[a + '2'] - b[a + '1'] + 1 for a in 'xyz')


def overlaps(a, b):
    return all(a[k + '1'] <= b[k + '2'] and b[k + '1'] <= a[k + '2'] for k in 'xyz')


class DiamanteIII(unittest.TestCase):
    def test_solo_19(self):
        self.assertEqual(set(minas.PIT_OVERRIDES), {19})
        for i in range(1, 21):
            if i != 19:
                self.assertEqual(minas.pit(i), minas.PIT)
                for m, b in enumerate(minas.mold_regions(i)):
                    self.assertEqual(b['y1'], minas.MOLD_Y - m * minas.MOLD_STEP)
                    self.assertEqual(volume(b), 19220)
        p = minas.pit(19)
        self.assertEqual(volume(p), 53816)
        self.assertAlmostEqual(volume(p) / volume(minas.PIT), 2.8)
        self.assertEqual({k: v for k, v in p.items() if k != 'y1'},
                         {k: v for k, v in minas.PIT.items() if k != 'y1'})
        self.assertEqual(p['z1'], 78)

    def test_moldes_y_tandas(self):
        p = dict(minas.pit(19), x1=9298, x2=9328)
        molds = minas.mold_regions(19)
        self.assertFalse(overlaps(*molds))
        for b in molds:
            self.assertFalse(overlaps(p, b))
            self.assertGreaterEqual(b['y1'], -64)
            self.assertLess(b['x2'], 19 * minas.SPACING)  # no toca la mina 20
            self.assertEqual(volume(b), volume(p))
            parts = minas.slices(b)
            self.assertEqual([volume(s) for s in parts], [32674, 21142])
            self.assertEqual(sum(map(volume, parts)), volume(b))
            self.assertFalse(overlaps(*parts))

    def test_comandos_reales(self):
        text = minas.script()
        self.assertNotRegex(text, r'@[A-Z_0-9]+@')
        clones = re.findall(r'run clone ((?:-?\d+ ){9})replace', text)
        self.assertEqual(len(clones), 4)
        for coords in clones:
            x1, y1, z1, x2, y2, z2, dx, dy, dz = map(int, coords.split())
            b = dict(x1=x1, x2=x2, y1=y1, y2=y2, z1=z1, z2=z2)
            self.assertLessEqual(volume(b), 32768)
            self.assertEqual((dx, dz), (9298, 78))
            self.assertIn(dy, (37, 71))
        for source in (text, minas.diamond3_deploy()):
            for coords in re.findall(r'run fill ((?:-?\d+ ){6})', source):
                x1, y1, z1, x2, y2, z2 = map(int, coords.split())
                self.assertLessEqual(volume(dict(x1=x1, x2=x2, y1=y1, y2=y2, z1=z1, z2=z2)), 32768)
        self.assertIn('set {-am.pit::19::y1} to 37', text)
        self.assertIn('set {-am.fall::19} to 30', text)
        for i in list(range(1, 19)) + [20]:
            self.assertIn(f'set {{-am.pit::{i}::y1}} to 73', text)
            self.assertIn(f'set {{-am.fall::{i}}} to 66', text)
        # Ramas antiguas siguen usando las dimensiones originales y un solo clone/fill.
        self.assertIn('run clone %{_x} + 82% %{_y}% 78 %{_x} + 112% %{_y} + 20 - 1% 108', text)
        self.assertIn('if {_i} is 19:\n        if {-am.reset19} is true:', text)

    def test_entrada_unica_de_proteccion(self):
        text = minas.script()
        body = text.split('function am_in_pit(', 1)[1].split('\nfunction ', 1)[0]
        for a in 'xyz':
            self.assertIn(f'{{-am.pit::%{{_i}}%::{a}1}}', body)
            self.assertIn(f'{{-am.pit::%{{_i}}%::{a}2}} + 0.999', body)
        for name in ('am_can_break', 'am_reset'):
            body = text.split(f'function {name}(', 1)[1].split('\nfunction ', 1)[0]
            self.assertIn('am_in_pit(', body)

    def test_entrega_generada(self):
        self.assertEqual((minas.ROOT / 'build/deploy/mina-diamante3-27-11.md').read_text(encoding='utf8'),
                         minas.diamond3_deploy())
        text = minas.diamond3_deploy()
        self.assertLess(text.index('/schem save'), text.index('run fill'))
        self.assertLess(text.index('minasmoldes 19'), text.index('minasreset 19'))


if __name__ == '__main__':
    unittest.main()
