"""Integridad de la entrega: kits separados, modelos y objetos compatibles."""
import json
from pathlib import Path
import unittest
import zipfile
from special_weapons import WEAPONS
from special_weapons3d import MODELS
from varitas3d import check, WANDS

ROOT=Path(__file__).resolve().parent.parent


class SpecialWeaponTests(unittest.TestCase):
    def test_specials_fit_in_box_and_are_excluded_from_class_kits(self):
        with zipfile.ZipFile(ROOT/'build/AstralRPG-Items.zip') as z:
            special=json.loads(z.read('data/astral/loot_table/kit/especiales.json'))
            entries=special['pools'][0]['entries'][0]['functions'][0]['entries']
            self.assertLessEqual(len(entries),27)
            ids={e['value'] for e in entries}
            self.assertTrue({'astral:item/'+i for i in WEAPONS} <= ids)
            for kit in ('berserker','arquero','mago','armas'):
                data=z.read(f'data/astral/loot_table/kit/{kit}.json').decode()
                for iid in WEAPONS:self.assertNotIn('astral:item/'+iid+'"',data)

    def test_every_weapon_has_a_resolved_animated_model(self):
        models = {w.iid: w for w in [*MODELS, *WANDS] if w.iid in WEAPONS}
        self.assertEqual({iid for iid, w in WEAPONS.items() if not w.get('model', '').startswith('minecraft:')}, set(models))
        self.assertEqual(check(list(models.values())),[])
        with zipfile.ZipFile(ROOT/'build/AstralRPG-Textures.zip') as z:
            for iid, weapon in WEAPONS.items():
                if weapon.get('model', '').startswith('minecraft:'):
                    continue
                item=json.loads(z.read(f'assets/astral/items/{iid}.json'))
                model=item['model']['model'].replace('astral:','assets/astral/models/')+'.json'
                self.assertTrue(json.loads(z.read(model))['elements'])
                self.assertIn(f'assets/astral/textures/{models[iid].tex_dir}/{iid}.png.mcmeta',z.namelist())

    def test_weapon_stats_and_auraskills_interaction_marker_survive_export(self):
        with zipfile.ZipFile(ROOT/'build/AstralRPG-Items.zip') as z:
            for iid,w in WEAPONS.items():
                loot=json.loads(z.read(f'data/astral/loot_table/item/{iid}.json'))
                comp=next(f['components'] for f in loot['pools'][0]['entries'][0]['functions'] if f['function']=='minecraft:set_components')
                self.assertEqual(comp['minecraft:item_model'],w.get('model', 'astral:'+iid))
                self.assertIn('"auraskills:ignore_interact":1b',comp['minecraft:custom_data'])
                # 23/11: nivel minimo segun el tier (la Varita de Curacion sigue sin requisito).
                from special_weapons import requisito
                req = requisito(iid)
                if req:
                    self.assertIn(f'"auraskills:item_requirements":{{"auraskills:{req[0]}":{req[1]}}}', comp['minecraft:custom_data'])
                else:
                    self.assertNotIn('requirements', comp['minecraft:custom_data'])
                damage=next(m for m in comp['minecraft:attribute_modifiers'] if m['type']=='minecraft:attack_damage')
                from escala import FACTOR_ARMA, TIER_ESPECIAL
                self.assertAlmostEqual(damage['amount']+1,w['damage_total'],places=2)


    def test_identify_filter_covers_every_special_base_item(self):
        # special_weapons.sk (asw_identify) solo manda el comando con estos items base en la mano.
        filtro={'minecraft:netherite_sword','minecraft:netherite_axe','minecraft:diamond_sword','minecraft:stick','minecraft:carrot_on_a_stick'}
        sk=(ROOT/'datapack-src/special_weapons.sk').read_text(encoding='utf-8')
        self.assertIn('netherite sword or netherite axe or diamond sword or stick or carrot on a stick',sk)
        with zipfile.ZipFile(ROOT/'build/AstralRPG-Items.zip') as z:
            for iid in (*WEAPONS,'espada_heroe_errante','agua_espada',*[f'baston_{t}' for t in range(1,11)]):
                loot=json.loads(z.read(f'data/astral/loot_table/item/{iid}.json'))
                self.assertIn(loot['pools'][0]['entries'][0]['name'],filtro,iid)


if __name__=='__main__':unittest.main()
