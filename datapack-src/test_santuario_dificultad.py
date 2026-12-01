"""Regresiones de entrega: conservacion de YAML privado, colision y economia real."""
from pathlib import Path
import importlib.util
import unittest
import yaml
from santuario_dificultad import projectile, combat_skills, sanctuary_models, OUT
from cofre_mazmorra import cofre_menu
from mobs.mazmorra import MINA
from mobs.mazmorras_data import catalog

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('patch',ROOT/'tools/parche_santuario_dificultad.py')
patcher=importlib.util.module_from_spec(spec);spec.loader.exec_module(patcher)


class EntregaTests(unittest.TestCase):
    def test_patch_preserves_private_models_and_unrelated_blocks(self):
        raw='''# privado de prueba, sin arte
AST_MODEL_propio:
  Skills:
  - model{m=privado_propio;s=0.123} @self ?world{w=santuario_azeroth}
AST_JEFE_DASH_astral_momia:
  Cooldown: 10
  Skills:
  - lunge{velocity=3.2} @target
OTRA_SKILL:
  Skills:
  - message{m="conservar"} @self
'''
        replacements=yaml.safe_load(combat_skills(raw))
        # Se proporciona exclusivamente el bloque autorizado, nunca el modelo privado.
        replacements={k:v for k,v in replacements.items() if k.startswith('AST_JEFE_DASH_')}
        new=patcher.patch('skills/astral.yml',raw,replacements)
        self.assertIn('model{m=privado_propio;s=0.123}',new)
        self.assertIn(patcher.blocks(raw)['OTRA_SKILL'],new)
        self.assertIn('world_minecraft_santuario_azeroth',new)
        self.assertEqual(patcher.patch('skills/astral.yml',new,replacements),new)

    def test_projectiles_players_only_and_idempotent(self):
        for raw in ['projectile{onHit=AST_JEFE_MAGO_HIT_astral_yeti;hR=0.5;vR=0.5;hnp=true;v=22}',
                    'projectile{onHit=TRAINX_RAYO_HIT;v=18;hnp=true}']:
            new=projectile(raw)
            self.assertIn('hp=true;hnp=false;hR=1;vR=1;',new)
            self.assertEqual(projectile(new),new)
        self.assertEqual(projectile('projectile{type=METEOR;hp=false}'),'projectile{type=METEOR;hp=false}')

    def test_trainx_patch_keeps_private_effects_and_no_recursive_damage(self):
        raw='''TRAINX_DASH:
  Skills:
  - damage{a=28} @PlayersInRadius{r=4}
TRAINX_RAYO_HIT:
  Skills:
  - damage{a=45}
  - particles{p=firework;amount=25} @origin
TRAINX_MODELO:
  Skills:
  - model{m=privado_propio;s=0.123} @self
'''
        all_skills=yaml.safe_load(combat_skills(raw))
        replacements={k:v for k,v in all_skills.items() if k.startswith(('TRAINX_DASH','TRAINX_DANO_'))}
        new=patcher.patch('skills/trainx.yml',raw,replacements)
        self.assertEqual(patcher.patch('skills/trainx.yml',new,replacements),new)
        data=yaml.safe_load(new)
        self.assertEqual(data['TRAINX_MODELO'],yaml.safe_load(raw)['TRAINX_MODELO'])
        self.assertIn('particles{p=firework;amount=25} @origin',data['TRAINX_RAYO_HIT']['Skills'])
        for name,value in data.items():
            if name.startswith('TRAINX_DANO_'):
                self.assertTrue(all(s.startswith('damage{') for s in value['Skills']))

    def test_all_six_chests_match_money_source(self):
        from economia import RULETA_MIN,ruleta_mult,texto
        from mazmorras_puntaje import mazmorras
        tiers={key:t for key,_,t,_ in mazmorras()}
        for dungeon in [MINA]+catalog():
            menu=cofre_menu(dungeon)
            text=str(menu)
            minimum=RULETA_MIN*ruleta_mult(dungeon['key'],tiers[dungeon['key']])
            self.assertIn(texto(minimum),text,dungeon['key'])
        self.assertEqual(RULETA_MIN*ruleta_mult('santuario',5),36000)

    def test_explicit_sanctuary_model_not_survival_preset(self):
        models=sanctuary_models()
        for name,data in models.items():
            self.assertIn('minecraft:scale base set 1',str(data))
            self.assertIn(';s=2}',str(data))
            self.assertNotIn('predicate',str(data))


if __name__=='__main__': unittest.main()
