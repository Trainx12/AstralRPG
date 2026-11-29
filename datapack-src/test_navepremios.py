"""Contrato de entrega privada, identificacion y parche del reclamo real."""
import ast
import hashlib
import json
import unittest
import zipfile
from pathlib import Path
import autoventa
import economia as E
import mazmorras_puntaje as P
import navepremios as N
import deploy_navepremios as D


class NavePremios(unittest.TestCase):
    def test_componentes_y_registro(self):
        registry = D.core()
        items = registry['ITEMS']
        self.assertEqual(set(items), N.PRIVATE_ITEMS)
        core, wings = items['nucleo_vacio'], items['alas_vacio']
        self.assertEqual(core['base'], 'minecraft:echo_shard')
        self.assertEqual(core['components']['minecraft:max_stack_size'], 64)
        self.assertIn(f'v:{registry["ITEM_VERSIONS"]["nucleo_vacio"]}', core['components']['minecraft:custom_data'])
        self.assertEqual(registry['_vers']['nucleo_vacio'],
                         json.loads((D.ROOT/'datapack-src/item_versions.json').read_text())['nucleo_vacio'])
        self.assertEqual(wings['base'], 'minecraft:elytra')
        self.assertEqual(wings['components']['minecraft:unbreakable'], {})
        self.assertEqual(wings['components']['minecraft:equippable'], {'slot': 'chest', 'asset_id': 'astral:alas_vacio'})
        self.assertTrue(wings['components']['minecraft:enchantment_glint_override'])
        for iid, item in items.items():
            self.assertIn(f'id:"{iid}"', item['components']['minecraft:custom_data'])
            self.assertEqual(item['components']['minecraft:item_model'], 'astral:'+iid)

    def test_recetas_y_ocultamiento(self):
        self.assertIn(('c', 'nucleo_vacio', 4), autoventa.RECIPE[2])
        self.assertNotIn(('v', 'minecraft:nether_star', 2), autoventa.RECIPE[2])
        self.assertEqual(N.RECIPE[2], [('v', 'minecraft:elytra', 1), ('c', 'nucleo_vacio', 8),
            ('c', 'chispa_astral', 16), ('v', 'minecraft:phantom_membrane', 32), ('v', 'minecraft:shulker_shell', 8)])
        self.assertFalse(json.loads((D.OUT/'receta-desactivada.json').read_text())['enabled'])
        self.assertFalse(json.loads((D.ROOT/'build/autoventa/receta-desactivada.json').read_text())['enabled'])
        source = (D.ROOT/'datapack-src/build.py').read_text(encoding='utf8')
        self.assertIn('register_navepremios(add_item, txt, aura_pdc, req_line, fn)', source)
        self.assertIn('if i not in PRIVATE_ITEMS and i != "autoventa"', source)
        for filename in ('navepremios.py', 'autoventa.py'):
            tree = ast.parse((D.ROOT/'datapack-src'/filename).read_text(encoding='utf8'))
            self.assertNotIn('RECIPES', {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)})

    def test_reclamo_parche_aislado(self):
        new = P.script(); old = new.replace(N.reward_hook(), '')
        self.assertEqual(D.patch_script(old), new)
        self.assertEqual(D.patch_script(new), new)
        self.assertEqual(D.patch_script('PREVIO\n'+old+'\nOTRO'), 'PREVIO\n'+new+'\nOTRO')
        for invalid in (old+ D.ANCHOR, old.replace('delete {pz.pend.key::%{_u}%}', '# roto'),
                        new.replace('# navepremios: fin', '# roto')):
            with self.assertRaises(ValueError):
                D.patch_script(invalid)
        self.assertLess(new.index('delete {pz.pend.nota::%{_u}%}'), new.index('# navepremios: inicio'))
        self.assertIn(f'if {{_n}} is {E.NOTAS.index("S")+1}:', N.reward_hook())
        self.assertIn('if arg-2 is "nave":', N.reward_hook())
        self.assertIn('set {_np} to {navepremios.publico}', N.reward_hook())
        self.assertIn('if name of {_p} is "ByTrainx":', N.reward_hook())
        self.assertIn('if {_np} is true:', N.reward_hook())
        # Ningun premio previo es retirado: TODO el diff es un bloque aditivo.
        self.assertEqual(new.replace(N.reward_hook(), ''), old)

    def test_skript_privado_mundos_recarga(self):
        sk = N.script()
        self.assertEqual(sk, (D.OUT/'astral_navepremios.sk').read_text(encoding='utf8'))
        for part in ('permission: op', 'name of {_p} is not "ByTrainx"', '{navepremios.publico} is not true',
                     '"world" or "world_nether" or "world_the_end"', 'function np_mundo',
                     'x-coordinate', 'y-coordinate', 'z-coordinate', 'player is gliding',
                     'player is not sneaking', '< 4 seconds', '>= 4 seconds', 'vector from yaw (yaw of player)',
                     'set vector length of {_v} to 1.6', 'recargando', 'listas', 'np_identify(player) is true',
                     'set gliding state of loop-player to false'):
            self.assertIn(part, sk)
        self.assertNotIn('{np.uso', sk)
        identify = D.datapack()['data/astral/function/navepremios/identify.mcfunction']
        self.assertIn('armor.chest', identify)
        self.assertIn('minecraft:custom_data~{astral:{id:"alas_vacio"}}', identify)
        self.assertTrue(identify.startswith('tag @s remove astral.alas_vacio\n'))

    def test_zip_solo_lo_suyo(self):
        expected = {'pack.mcmeta', 'data/astral/loot_table/item/nucleo_vacio.json',
                    'data/astral/loot_table/item/alas_vacio.json',
                    'data/astral/function/navepremios/identify.mcfunction'}
        with zipfile.ZipFile(D.OUT/'AstralRPG-NavePremios.zip') as z:
            self.assertTrue(expected <= set(z.namelist()))
            for name, value in D.datapack().items():
                self.assertEqual(z.read(name).decode(), value)

    def test_final_delta_exacto_y_arte_propio(self):
        self.assertEqual(hashlib.sha1(D.BASE.read_bytes()).hexdigest(), D.BASE_SHA)
        assets = D.art()
        self.assertEqual(set(assets), set(N.ASSET_PATHS))
        with zipfile.ZipFile(D.BASE) as old, zipfile.ZipFile(D.FINAL) as new:
            variants = {n for n in new.namelist() if '/equipment/' in n and n.endswith('_vacio.json') and n != 'assets/astral/equipment/alas_vacio.json'}
            self.assertGreater(len(variants), 60)
            for name in old.namelist():
                if name not in assets:
                    self.assertEqual(old.read(name), new.read(name), name)
            for name,data in assets.items():
                self.assertEqual(new.read(name),data)
            for name in variants:
                data=json.loads(new.read(name))
                self.assertIn('humanoid',data['layers'])
                self.assertEqual(data['layers']['wings'],[{'texture':'astral:alas_vacio'}])
        for name in ('nucleo_vacio.png','alas_vacio.png'):
            self.assertEqual((D.ROOT/'.local/gemini-nave/final'/name).read_bytes(),
                             (D.ROOT/'datapack-src/pack-source/assets/astral/textures/item'/name).read_bytes())

    def test_conserva_equipo_y_precio(self):
        import alas_forja as A
        self.assertEqual(A.COST,150000000)
        files={'data/astral/item_modifier/upgrade/demo_chestplate.json':json.dumps([{
            'function':'minecraft:set_components','components':{'minecraft:custom_data':'{astral:{id:"nuevo"}}',
            'minecraft:equippable':{'slot':'chest','asset_id':'astral:nuevo'},'minecraft:lore':[]}}])}
        A.preserve_modifiers(files)
        result=json.loads(next(iter(files.values())))
        self.assertEqual(result[1],{'function':'minecraft:set_custom_data','tag':'{astral:{id:"nuevo"}}'})
        tail=result[-1]['on_pass']
        self.assertEqual(tail[0]['components']['minecraft:equippable']['asset_id'],'astral:astral_nuevo_vacio')
        self.assertEqual(tail[-1]['lore'],[A.LINE])

    def test_parches_remotos_idempotentes(self):
        import alas_forja as A
        import gameplay
        original=gameplay.script()
        self.assertEqual(A.patch_gameplay(A.patch_gameplay(original)),A.patch_gameplay(original))
        with self.assertRaises(ValueError):A.patch_gameplay('sin ancla')
        import services
        rendered=services.script()
        self.assertEqual(A.patch_services(rendered),rendered)
        with self.assertRaises(ValueError):A.patch_services('sin ancla')

    def test_privados_no_se_copian_a_pack_source(self):
        import alas_forja as A
        with zipfile.ZipFile(D.BASE) as z:
            equipment={n:z.read(n) for n in z.namelist() if '/equipment/' in n and n.endswith('.json')}
        with zipfile.ZipFile(__import__('io').BytesIO(__import__('subprocess').check_output([
            'git','show','7122b960:build/AstralRPG-Textures.zip'],cwd=D.ROOT))) as z:
            public=set(z.namelist())
        private={k:v for k,v in equipment.items() if k not in public}
        for path in A.equipment_assets(private):
            self.assertFalse((D.ROOT/'datapack-src/pack-source'/path).exists(),path)


if __name__ == '__main__':
    unittest.main()
