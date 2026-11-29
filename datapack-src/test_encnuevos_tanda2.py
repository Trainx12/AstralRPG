"""Contrato de la segunda tanda: los 14 IDs enumerados por el arquitecto."""
import json
from pathlib import Path
import unittest
import zipfile
from encnuevos import NUEVOS, generate
import economia
import minas

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {'francotirador': 3, 'rebote': 2, 'rafaga': 3, 'puno_hierro': 2,
            'cosecha_almas': 3, 'barrido_amplio': 2, 'sombra': 3, 'rebote_piedra': 2,
            'prospector': 3, 'lenador_veloz': 3, 'pescador_astral': 3, 'agilidad': 3,
            'saqueo_astral': 3, 'experto': 5}

class TandaDos(unittest.TestCase):
    def test_registros_y_reconstruccion_sin_duplicar(self):
        with zipfile.ZipFile(ROOT/'build/AstralRPG-Items.zip') as z:
            files = {n: z.read(n).decode('utf8') for n in z.namelist()}
        for key, maximum in EXPECTED.items():
            with self.subTest(encantamiento=key):
                self.assertEqual(NUEVOS[key][1], maximum)
                data = json.loads(files[f'data/astral/enchantment/{key}.json'])
                self.assertEqual(data['max_level'], maximum)
                self.assertNotIn('exclusive_set', data)
        before = files.copy()
        generate(files)
        self.assertEqual(files, before)

    def test_prospector_conserva_limites_y_marcas(self):
        sk = minas.script()
        self.assertEqual(sk, (ROOT/'build/minas/Skript/scripts/astral_minas.sk').read_text('utf8'))
        drops = sk.split('function am_drops(', 1)[1].split('function am_can_break(', 1)[0]
        self.assertIn('am_can_break({_b}, {_p})', drops)
        self.assertIn('set {_extra} to 1 of type of {_d::1}', drops)
        self.assertIn('astral mine give loop-value to {_p}', sk)
        self.assertEqual(sk.count('to am_drops('), 3)  # manual, taladro y Minero de Vetas
        self.assertIn('set {_total} to {_total} * am_mult({_p})', sk)

    def test_saqueo_solo_plata_de_mobs(self):
        sk = economia.skript()
        participants = sk.split('function astral_eco_participantes(', 1)[1].split('function astral_eco_oleada(', 1)[0]
        self.assertNotIn('astral_eco_saqueo', participants)
        reparto = sk.split('function astral_eco_repartir(', 1)[1].split('function astral_eco_participantes(', 1)[0]
        self.assertEqual(reparto.count('astral_eco_saqueo'), 1)
        self.assertIn('astral_eco_saqueo(attacker, astral_eco_vanilla(victim))', sk)

    def test_materiales_pesca_existen(self):
        with zipfile.ZipFile(ROOT/'build/AstralRPG-Items.zip') as z:
            for key in ('fragmento_cristal', 'cristal_arcano', 'cristal_refinado', 'netherita_reforzada',
                        'nucleo_astral', 'fragmento_ocaso', 'esquirla_eclipse', 'nucleo_supernova', 'esencia_vacio', 'corazon_fin'):
                self.assertIn(f'data/astral/loot_table/item/{key}.json', z.namelist())

if __name__ == '__main__':
    unittest.main()
