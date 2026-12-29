"""Pruebas de tiradas personalizadas (+50) en menus de gachas y JAR compilado."""
import unittest
import zipfile
from pathlib import Path

import yaml

import lobby
import menus

ROOT = Path(__file__).resolve().parents[1]


class GachaCustomTest(unittest.TestCase):
    def test_all_gacha_menus_have_custom_roll_button(self):
        cases = [(gid, gid, menus.gacha_menu(gid, g)) for gid, g in lobby.GACHAS.items()]
        cases += [(mid, gid, menus.gacha_menu(gid, lobby.GACHAS[gid], (back, label), f'astralmenu_{mid}'))
                  for mid, (gid, back, label) in menus.GACHA_DESDE.items()]
        for menu_id, gid, raw in cases:
            data = yaml.safe_load(raw)['items']
            self.assertIn('otra_cantidad', data, f'Falta boton otra_cantidad en {menu_id}')
            btn = data['otra_cantidad']
            self.assertEqual(btn['slot'], 0)
            self.assertEqual(btn['material'], 'NAME_TAG')
            self.assertNotIn('view_requirement', btn)
            expected = f'[console] astralgacha %player_name% {gid} custom {menu_id}<delay=3>'
            self.assertIn(expected, btn['click_commands'])
            self.assertIn('[close]', btn['click_commands'])
            lore_text = '\n'.join(btn['lore'])
            self.assertIn(lobby.money(lobby.GACHAS[gid]['cost']), lore_text)
            self.assertIn('50', lore_text)
            self.assertIn('pagar', lore_text.lower())

    def test_generated_menu_files_match_generator(self):
        menu_dir = ROOT / 'build/menus/DeluxeMenus/gui_menus'
        for gid, g in lobby.GACHAS.items():
            self.assertEqual((menu_dir / f'{gid}.yml').read_text('utf-8'), menus.gacha_menu(gid, g))
        for mid, (gid, back, label) in menus.GACHA_DESDE.items():
            expected = menus.gacha_menu(gid, lobby.GACHAS[gid], (back, label), f'astralmenu_{mid}')
            self.assertEqual((menu_dir / f'{mid}.yml').read_text('utf-8'), expected)

    def test_built_jar_contains_confirm_custom_classes_and_version(self):
        jar = ROOT / 'build/runtime/AstralDecor.jar'
        if not jar.exists():
            self.skipTest('AstralDecor.jar no compilado aun')
        with zipfile.ZipFile(jar) as z:
            names = set(z.namelist())
            self.assertIn('astral/AstralGacha$ConfirmCustomView.class', names)
            self.assertIn('astral/AstralGacha$CustomPrompt.class', names)
            pyml = yaml.safe_load(z.read('plugin.yml').decode('utf-8'))
            self.assertEqual(pyml['version'], '1.26.1')


if __name__ == '__main__':
    unittest.main()
