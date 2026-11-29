import json
import unittest
import zipfile
from PIL import Image
import ventana_alas as A
import ventanas_19_11 as V
import deploy_ventana_alas as D


class VentanaAlasTest(unittest.TestCase):
    def test_pack_conserva_base_y_fuente(self):
        with zipfile.ZipFile(D.BASE) as old, zipfile.ZipFile(D.OUT/'AstralRPG-Textures.zip') as new:
            delta = D.change(old.namelist(), old)
            self.assertEqual(set(new.namelist()), set(old.namelist()) | set(delta))
            for name in old.namelist():
                if name != D.FONT:
                    self.assertEqual(old.read(name), new.read(name), name)
            before = json.loads(old.read(D.FONT))['providers']
            after = json.loads(new.read(D.FONT))['providers']
            self.assertEqual(after[:len(before)], before)
            for name, data in delta.items():
                self.assertEqual(new.read(name), data, name)

    def test_glifos_y_titulo_coinciden_con_jar(self):
        title = V.titulo('alas').removeprefix('&f')
        with zipfile.ZipFile(A.ROOT/'build/navepremios/AstralAlas.jar') as z:
            self.assertEqual(z.read('title.txt').decode(), title)
        for g, v, piece, height, ascent, x, advance in V._tiles_hd('alas'):
            self.assertLessEqual(piece.height, 256)
            self.assertLessEqual(height, 256)
            self.assertIn(g+v, title)

    def test_rejilla_inventario(self):
        import numpy as np
        self.assertEqual(list(np.interp(A._GX, *A.GX)), A.V._rejilla(31, 9))
        self.assertEqual(list(np.interp([668,730,791,852,874,928], *A.GY)),
                         [178.5,196.5,214.5,232.5,236.5,254.5])
        with Image.open(A.V.OUT/'alas.png') as im:
            self.assertEqual(im.size, (448,560))

    def test_parche_remoto_solo_icono(self):
        import alas_forja
        source = (A.ROOT/'.local/servidor-29-11/sk/astral_servicios.sk').read_text(encoding='utf8')
        patched = alas_forja.patch_services(source)
        self.assertEqual(patched, source.replace('elytra named "&dAlas del Vacio"',
                         'asg_icon("astral:alas_vacio", "&dAlas del Vacio")'))
        self.assertEqual(alas_forja.patch_services(patched), patched)


if __name__ == '__main__':
    unittest.main()
