"""Los botones Forjar de Novedades apuntan a la receta correcta del datapack."""
import unittest
import zipfile
from pathlib import Path

import guia_nuevo

ZIP = Path(__file__).resolve().parents[1] / 'build/AstralRPG-Items.zip'


class ForjaNovedades(unittest.TestCase):
    def test_rid(self):
        with zipfile.ZipFile(ZIP) as z:
            for menu, iid in (('g_guia_novedad_autoventa', 'autoventa'), ('g_guia_novedad_alas', 'alas_vacio')):
                fn = z.read(f'data/astral/function/forge/r/{guia_nuevo.RID_FORJA[menu]}.mcfunction').decode()
                self.assertIn(f'loot give @s loot astral:item/{iid}', fn)


if __name__ == '__main__':
    unittest.main()
