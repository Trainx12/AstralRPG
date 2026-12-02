import unittest
import json
from pathlib import Path
import zipfile
from escala import defensa_por_nivel, defensa_xp


class DefensaTest(unittest.TestCase):
    def test_niveles(self):
        for nivel, expected in [(-1, 0), (0, 0), (1, 1), (10, 10), (14, 14),
                                (15, 16), (50, 86), (100, 186)]:
            with self.subTest(nivel=nivel):
                self.assertEqual(defensa_por_nivel(nivel), expected)

    def test_proporcion_independiente_del_tier(self):
        for vida in [20, 100, 1000, 1000000]:
            for base in [1, 2]:
                with self.subTest(vida=vida, base=base):
                    chica = defensa_xp(vida * .01, vida, base)
                    grande = defensa_xp(vida * .1, vida, base)
                    self.assertAlmostEqual(grande / chica, 10)
                    self.assertAlmostEqual(grande, 2 * base)
                    self.assertEqual(defensa_xp(vida * 4, vida, base), 20 * base)

    def test_cero(self):
        for dano, vida in [(0, 20), (-1, 20), (20, 0), (20, -1)]:
            self.assertEqual(defensa_xp(dano, vida), 0)

    def test_entrega_aislada_y_suma_unica(self):
        root = Path(__file__).resolve().parents[1]
        with zipfile.ZipFile(root / 'build/defensa-xp/zzz-AstralRPG-DefensaNivel.zip') as z:
            entry = 'data/astral/function/player/def.mcfunction'
            self.assertEqual(set(z.namelist()), {'pack.mcmeta', entry})
            text = z.read(entry).decode()
        self.assertEqual(text.count('astral.dfn matches 1..'), 1)
        self.assertLess(text.index('run function astral:gemas/defensa'), text.index('astral.dfn matches 1..'))
        self.assertLess(text.index('astral.dfn matches 1..'), text.index('operation @s astraldef ='))
        self.assertLess(text.index('operation @s astraldef ='), text.index('tag @s remove astral.db0'))

    def test_jar_privado_y_balance_compartido(self):
        root = Path(__file__).resolve().parents[1]
        with zipfile.ZipFile(root / 'build/defensa-xp/AstralDefensaXP.jar') as z:
            cfg = json.loads(z.read('config.yml'))
        self.assertFalse(cfg['publico'])
        for n in (10, 14, 15, 50, 100):
            self.assertEqual(min(n,14)*cfg['nivel']['hasta-14'] + max(0,n-14)*cfg['nivel']['desde-15'], defensa_por_nivel(n))
        self.assertEqual(cfg['xp'], {'escala': 20, 'tope': 20})


if __name__ == '__main__':
    unittest.main()
