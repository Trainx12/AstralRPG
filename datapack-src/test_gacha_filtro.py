"""Pruebas del catalogo, cajas CrazyCrates, menus y JAR para el filtro auto-eliminar de gachas."""
import json
import re
import unittest
import zipfile
from pathlib import Path

import yaml

import lobby
import menus

ROOT = Path(__file__).resolve().parents[1]


class GachaFiltroTest(unittest.TestCase):
    def test_catalog_has_unique_stable_ids_and_valid_slots(self):
        cat = lobby.gacha_catalog()
        self.assertEqual(set(cat), set(lobby.GACHAS))
        for gid, g in cat.items():
            ids = [p['id'] for p in g['prizes']]
            self.assertEqual(len(ids), len(set(ids)), f'IDs duplicados en {gid}')
            self.assertEqual(len(ids), len(lobby.GACHAS[gid]['rewards']()))
            for p in g['prizes']:
                self.assertRegex(p['id'], r'^[a-z0-9_]+$')
                self.assertGreater(p['weight'], 0)
                self.assertGreater(p['weight_luck'], 0)
                self.assertGreaterEqual(p['slots'], 0)
                self.assertTrue(p['commands'])
                if p['rarity'] in ('epic', 'legendary'):
                    self.assertTrue(p['broadcast'])
                else:
                    self.assertEqual(p['broadcast'], '')

    def test_crates_delegate_delivery_and_keep_pity_and_ack(self):
        cat = lobby.gacha_catalog()
        for gid, g in lobby.GACHAS.items():
            valid_ids = {p['id']: p for p in cat[gid]['prizes']}
            for garantia in (False, True):
                for suerte in (False, True):
                    data = yaml.safe_load(lobby.crate_yml(gid, g, garantia=garantia, suerte=suerte))['Crate']
                    self.assertEqual(data['Prize-Message'], [])
                    for prize in data['Prizes'].values():
                        cmds = prize['Commands']
                        delivers = [c for c in cmds if c.startswith(f'astralgacha %player% {gid} deliver ')]
                        acks = [c for c in cmds if c == f'astralgacha %player% {gid} ack false']
                        self.assertEqual(len(delivers), 1)
                        self.assertEqual(len(acks), 1)
                        pid = delivers[0].split()[-1]
                        self.assertIn(pid, valid_ids)
                        pdef = valid_ids[pid]
                        pity_resets = [c for c in cmds if c == f'scoreboard players set %player% {lobby.pity_obj(gid)} 0']
                        if pdef['rarity'] in lobby.PITY_RARITIES:
                            self.assertEqual(len(pity_resets), 1)
                        else:
                            self.assertEqual(len(pity_resets), 0)

    def test_gacha_menus_route_preview_through_astralgacha_with_private_label(self):
        cases = [(gid, gid, menus.gacha_menu(gid, g)) for gid, g in lobby.GACHAS.items()]
        cases += [(mid, gid, menus.gacha_menu(gid, lobby.GACHAS[gid], (back, label), f'astralmenu_{mid}'))
                  for mid, (gid, back, label) in menus.GACHA_DESDE.items()]
        for menu_id, gid, raw in cases:
            data = yaml.safe_load(raw)['items']
            self.assertIn('premios_filtro', data)
            self.assertIn('premios', data)
            self.assertEqual(data['premios_filtro']['slot'], 49)
            self.assertEqual(data['premios']['slot'], 49)
            self.assertLess(data['premios_filtro']['priority'], data['premios']['priority'])
            expected = f'[console] astralgacha %player_name% {gid} preview {menu_id}<delay=3>'
            self.assertIn(expected, data['premios_filtro']['click_commands'])
            self.assertIn(expected, data['premios']['click_commands'])

    def test_gacha_skills_route_shift_click_preview(self):
        skills = lobby.gacha_skills()
        for gid in lobby.GACHAS:
            self.assertIn(f'astralgacha <trigger.name> {gid} preview none', skills)
            self.assertNotIn(f'crates preview {gid}', skills)

    def test_built_jar_embeds_catalog_command_and_private_default(self):
        jar = ROOT / 'build/runtime/AstralDecor.jar'
        if not jar.exists():
            self.skipTest('AstralDecor.jar no compilado aun')
        with zipfile.ZipFile(jar) as z:
            self.assertIn('gachas.json', z.namelist())
            embedded = json.loads(z.read('gachas.json').decode('utf-8'))
            self.assertEqual(embedded, lobby.gacha_catalog())
            pyml = yaml.safe_load(z.read('plugin.yml').decode('utf-8'))
            self.assertIn('gachafiltro', pyml['commands'])
            cfg = yaml.safe_load(z.read('config.yml').decode('utf-8'))
            self.assertFalse(cfg['gacha-filtro-publico'])
            self.assertEqual(cfg['gacha-filtro-probadores'], ['ByTrainx'])


if __name__ == '__main__':
    unittest.main()
