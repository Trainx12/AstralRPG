"""Contrato del YAML generado y punto fijo de AstralTamanos para cada hostil."""
import re
import unittest
import yaml
from mobs import tamanos
from terceros import ROOT, privado


class FinalSizeTests(unittest.TestCase):
    def test_all_hostile_models_are_fixed_points_before_creation(self):
        mm = ROOT/'build/mythicmobs'
        skills = {}
        for path in (mm/'skills').glob('*.yml'):
            skills.update(yaml.safe_load(path.read_text(encoding='utf8')) or {})
        mobs = {}
        for path in (mm/'mobs').glob('*.yml'):
            mobs.update(yaml.safe_load(path.read_text(encoding='utf8')) or {})
        cazas_path = ROOT/'build/cazas/cazas.yml'
        if cazas_path.exists():
            mobs.update(yaml.safe_load(cazas_path.read_text(encoding='utf8')) or {})
        seen = set()
        def visit(key, data, entity, stack):
            if key in stack or key.startswith('SAN_MODELO_'): return
            stack = stack | {key}
            rows = data.get('Skills',[])
            for row in rows:
                ref = re.search(r'^skill\{s=([^;}]+)',row)
                if ref and ref[1] in skills: visit(ref[1],skills[ref[1]],entity,stack)
            for event in ('onSpawn','onLoad',None):
                active = [r for r in rows if ('~'+event in r if event else '~' not in r)
                          and ' ?world{' not in r]
                scale = None
                scale_row = None
                for i,row in enumerate(active):
                    attr = re.search(r'minecraft:scale base set ([\d.]+)',row)
                    if attr: scale, scale_row = float(attr[1]), row
                    model = re.match(r'model\{m=([^;}]+)(?:;s=([^;}]+))?(?:;delay=\d+)?(?:;sync=true)?\}',row)
                    if not model or model[1].startswith(tamanos.EXCLUIR_PLUGIN): continue
                    token = (key,entity,event,model[1])
                    if token in seen: continue
                    seen.add(token)
                    with self.subTest(skill=key,entity=entity,event=event):
                        self.assertIsNotNone(scale,'Falta escala ANTES del model{}')
                        self.assertIn(';sync=true}', scale_row, 'command{minecraft:scale} debe ser sincrono (sync=true) para no quedar atras en ~onSpawn')
                        self.assertIn(';sync=true}', row, 'model{} debe ser sincrono (sync=true) para correr despues de minecraft:scale')
                        h = tamanos.dimensions(model[1],1)[1]
                        visible = h*float(model[2] or 1)*scale
                        expected = max(.0625,min(16,.9*visible/tamanos.ALTO_REAL[entity]))
                        self.assertLess(abs(expected-scale)/scale,.02)
                        self.assertFalse(any('minecraft:scale base set' in r for r in active[i+1:]))
        for mid,mob in mobs.items():
            entity = mob.get('Type')
            if entity not in tamanos.ALTO_REAL or mid.startswith(('astral_estatua_','astral_goblin_vendedor')): continue
            from mobs.mythic import MOBS
            if mid in MOBS and MOBS[mid].get('kind') == 'montura': continue
            visit(mid,mob,entity,set())
        self.assertGreater(len(seen),70)

    def test_private_goblin_and_grub_use_private_geometry(self):
        path = privado()/'build/entregas/jefe-forja-tamano-08-12/skills/astral.yml'
        skills = yaml.safe_load(path.read_text(encoding='utf8'))
        old = tamanos.ROOT
        try:
            tamanos.ROOT = privado(); tamanos.bounds.cache_clear()
            for mid,entity,s in [('astral_goblin','ZOMBIE',1),('astral_abejorro','VEX',1),('astral_abejorro_elite','VEX',1.35)]:
                expected = tamanos.preset_skills(mid.removesuffix('_elite'),s,entity)
                self.assertEqual(skills['AST_MODEL_'+mid]['Skills'][:4],expected)
        finally:
            tamanos.ROOT = old; tamanos.bounds.cache_clear()

    def test_visible_size_preserved_including_clamps(self):
        for model,s,entity,initial in [('astral_coloso_musgoso',2,'IRON_GOLEM',1),
                                       ('astral_cangrejo',1.55,'DROWNED',1.5),
                                       ('astral_golem_cristal',3,'ZOMBIE',1),
                                       ('astral_yeti',20,'RAVAGER',16)]:
            sc,ms = tamanos.preset(model,s,entity,initial)
            self.assertAlmostEqual(sc*ms,s*initial,delta=.00002)
            self.assertLessEqual(sc,16)
        self.assertIsNone(tamanos.preset('astral_pet_lobo',1,'ZOMBIE'))


if __name__ == '__main__': unittest.main()
