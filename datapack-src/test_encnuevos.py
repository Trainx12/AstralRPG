"""Contrato de los catorce registros y la llave de emergencia."""
import json
from pathlib import Path
import unittest
import zipfile
from encnuevos import NUEVOS
from mesa_encantamientos import config

ROOT=Path(__file__).resolve().parents[1]

class NuevosTests(unittest.TestCase):
    def test_catalogo(self):
        self.assertEqual(len(NUEVOS),28)
        c=config()
        with zipfile.ZipFile(ROOT/'build/AstralRPG-Items.zip') as z:
            for key,(name,maximum,kind,desc) in NUEVOS.items():
                data=json.loads(z.read(f'data/astral/enchantment/{key}.json'))
                self.assertEqual(data['max_level'],maximum)
                self.assertEqual(data['description']['text'],name)
                self.assertNotIn('exclusive_set',data)
                self.assertEqual(c['nombres']['astral:'+key],name)
                self.assertEqual(c['descripciones']['astral:'+key],desc)
                self.assertEqual(data['slots'],['armor'] if kind in ('armadura','pechera','botas') else ['hand'] if kind=='nudillos' else ['mainhand'])
            for name,value in [('apagar',-1),('publico',1)]:
                self.assertIn(f'#pub astral.encnuevos {value}',z.read(f'data/astral/function/encnuevos/{name}.mcfunction').decode())
            load=z.read('data/astral/function/encnuevos/load.mcfunction').decode()
            self.assertIn('unless score #pub astral.encnuevos matches -1..1',load)
            cast=z.read('data/astral/function/spell/cast.mcfunction').decode()
            lines=[l for l in cast.splitlines() if 'astral:concentracion' in l]
            self.assertEqual(len(lines),5)
            self.assertTrue(all('unless score #pub astral.encnuevos matches -1' in l and 'astral.concentrado' in l for l in lines))
            self.assertTrue(lines[-1].endswith('#pct astral.tmp 1000'))

if __name__=='__main__':
    unittest.main()
