"""Contratos de los arreglos del dueño del 10/12, sin tocar mapas ni datos privados."""
import unittest
from pathlib import Path
import yaml
import mazmods
import secretos
import retiro_secretos_mazmorras as retiro
import arte_sistemas_mazmorras as arte
import hologramas_mazmorras as hologramas
import guia_exp_items

ROOT = Path(__file__).resolve().parents[1]


class Arreglos(unittest.TestCase):
    def test_mazmorras_sin_acertijos_ni_prefabs(self):
        cfg = mazmods.config()
        self.assertNotIn('prefabs', cfg)
        self.assertTrue(all('secrets' not in d and 'puzzles' not in d for d in cfg['dungeons'].values()))
        self.assertFalse(arte.process_all()['mazmorras_reales'])
        self.assertFalse(arte.build_prefabs())

    def test_secretos_globales_no_se_reclaman_ni_crean_en_mazmorras(self):
        script = secretos.script()
        self.assertIn('set {-sec.mazmorra::mina_6} to true', script)
        self.assertIn('set {-sec.mazmorra::world_minecraft_santuario_azeroth_6} to true', script)
        self.assertNotIn('las mazmorras', script)
        self.assertIn('if {-sec.mazmorra::%name of world of {_p}%} is set:', script)

    def test_limpieza_acotada(self):
        body = retiro.cleanup()
        self.assertIn('if block', body)
        self.assertNotIn('minecraft:world ', body)
        self.assertNotIn(' fill ', body)
        self.assertNotIn(' run setblock 0 ', body)
        self.assertFalse(hologramas.RIDDLES)
        self.assertNotIn('summon', hologramas.guardia())

    def test_guia_explica_puntaje_vigente(self):
        text = str(guia_exp_items.mazmods())
        self.assertIn('Base 94', text)
        self.assertNotIn('por secreto', text)
        self.assertNotIn('Acertijos:', text)

    def test_ruinas_flags_solo_use(self):
        lines = (ROOT/'build/mazmods/ruinas-worldguard.txt').read_text(encoding='utf8').splitlines()
        self.assertEqual(len(lines), 6)
        self.assertTrue(all(line.endswith(' use allow') for line in lines))

    def test_menu_generado_sin_recomendacion_secretos(self):
        p = ROOT/'build/menus/DeluxeMenus/gui_menus/g_guia_exp_mazmods.yml'
        body = p.read_text(encoding='utf8')
        yaml.safe_load(body)
        self.assertNotIn('por secreto', body)
        self.assertNotIn('Secretos con Pistas', body)


if __name__ == '__main__':
    unittest.main()
