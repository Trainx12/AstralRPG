"""Contrato de generacion, aislamiento, limite y limpieza de los refuerzos."""
from pathlib import Path
import re
import subprocess
import unittest
import yaml
from mobs.mazmorras_data import catalog
from mobs.mazmorra import mob_yml, skill_yml
from mobs.santuario_invocaciones import definitions, script, IDS, THEMES, TAG
from escala import VIDA_REF

ROOT = Path(__file__).resolve().parent.parent


class SantuarioInvocacionesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dungeon = next(d for d in catalog() if d['key'] == 'santuario')
        cls.mobs, cls.skills = definitions()
        cls.bosses = yaml.safe_load(cls.dungeon['mob_blocks'])

    def test_chaman_summons_necromancers_without_scarecrows(self):
        self.assertEqual(THEMES['chaman'], ('nigromante', 'nigromante'))
        self.assertEqual(self.skills['SAN_ADD_CHAMAN']['Skills'], [
            'skill{s=SAN_ADD_UNO_NIGROMANTE;sync=true} @self'] * 2)
        self.assertEqual(len(IDS), 5)
        generated = '\n'.join((str(self.mobs), str(self.skills),
                               mob_yml(self.dungeon), skill_yml(self.dungeon)))
        self.assertNotIn('espantapajaros', generated.lower())
        for sub in ('mobs', 'skills'):
            for name in ('santuario', 'santuario_invocaciones'):
                text = (ROOT / f'build/mythicmobs/{sub}/{name}.yml').read_text(encoding='utf-8')
                self.assertNotIn('espantapajaros', text.lower())
                # gema_luminica ya existia; buscar identificadores MINI, no esa subcadena.
                self.assertNotRegex(text.lower(), r'(?:\bmini|_mini)')

    def test_six_bosses_timers_and_cleanup(self):
        for wave, source in zip(self.dungeon['rooms'][0]['oleadas'], THEMES, strict=True):
            boss = self.bosses[wave[0][0]]
            skills = '\n'.join(boss['Skills'])
            self.assertIn(f'SAN_ADD_{source.upper()}', skills)
            self.assertIn('~onTimer:560', skills)
            self.assertIn('SAN_ADD_APOYO} @self ~onTimer:880', skills)
            self.assertNotIn('~onTimer:560 ?playerwithin{d=40}', skills)
            self.assertIn('SAN_ADD_LIMPIA} @self ~onDeath', skills)
            self.assertNotIn('summon{', skills)
            self.assertNotIn('s=AST_FASE_', skills)
            self.assertNotIn('s=MINA_GUARDIAN_F2}', skills)
        for source, kinds in THEMES.items():
            self.assertEqual(len(self.skills['SAN_ADD_' + source.upper()]['Skills']), 2)
            self.assertTrue(all(k.upper() in str(self.skills['SAN_ADD_' + source.upper()]) for k in kinds))

    def test_cap_per_single_synchronous_spawn_and_safe_floor(self):
        for mid in IDS:
            kind = mid.removeprefix('astral_santuario_add_').upper()
            one = self.skills['SAN_ADD_UNO_' + kind]
            self.assertEqual(one['Skills'], [f'command{{c="astralencuentro ayuda <caster.uuid> {kind.lower()}"}} @self'])
            self.assertNotIn('Conditions', one)
            # Piso, participantes y tope se miden en el banco Paper R2.

    def test_private_defaults_and_instance_scope(self):
        sk = script()
        self.assertIn('permission: op', sk)
        self.assertIn('activos para todos', sk)
        self.assertNotIn('every 1 second', sk)
        self.assertNotIn('astral.santuarioadds.publico', sk)
        self.assertNotIn('@NearestPlayer', sk)

    def test_tier_five_without_loot_and_reset_integration(self):
        extra = self.dungeon['rooms'][0]['extra']
        reset = yaml.safe_load(skill_yml(self.dungeon))['SANTUARIO_SALA1_RESET']
        for mid, mob in self.mobs.items():
            self.assertIn(mid, extra)
            self.assertIn(mid, str(reset))
            self.assertEqual(mob['Drops'], [])
            self.assertGreaterEqual(mob['Health'], VIDA_REF[5] * 0.6)
            self.assertEqual(mob['Damage'], 3)
            self.assertTrue(mob['Options']['Glowing'])
            self.assertFalse(mob['Options']['Despawn'])
            self.assertIn('addtag{tag=astral.mt5} @self ~onSpawn', mob['Skills'])
            self.assertIn('skill{s=SAN_ADD_NOMBRE;sync=true} @self ~onSpawn', mob['Skills'])
            self.assertIn('skill{s=SAN_ADD_VIDA} @self ~onDamaged', mob['Skills'])
            self.assertNotIn('mob/roll', str(mob))
            self.assertIn(mid, str(self.skills['SAN_ADD_LIMPIA']))
        nombre = self.skills['SAN_ADD_NOMBRE']['Skills']
        self.assertIn('scoreboard players set #mt astral.tmp 5', nombre[0])
        self.assertTrue(any('santuario_azeroth astral.renmaz matches 1' in s and '#mt astral.tmp 10' in s for s in nombre))
        self.assertTrue(any('santuario_azeroth_6 astral.renmaz matches 1' in s and '#mt astral.tmp 10' in s for s in nombre))
        self.assertTrue(any('astral:mob/nombre' in s for s in nombre))
        self.assertTrue(any('astral:mob/vida' in s for s in self.skills['SAN_ADD_VIDA']['Skills']))
        self.assertFalse(any('summon{' in str(data) for name, data in self.skills.items()
                             if name.startswith('SAN_ADD_AST_FASE_')))

    def test_generated_yaml_and_references_exist(self):
        skills = {}
        for path in (ROOT / 'build/mythicmobs/skills').glob('*.yml'):
            skills.update(yaml.safe_load(path.read_text(encoding='utf-8')) or {})
        skills.update(self.skills)
        for obj in (self.mobs, self.skills, self.bosses):
            yaml.safe_load(yaml.safe_dump(obj))
            for ref in re.findall(r'(?:skill\{s=|onTick=|onHit=)([^;}]+)', str(obj)):
                self.assertIn(ref, skills)
            for choices in re.findall(r'randomskill\{skills=([^;}]+)', str(obj)):
                for ref in choices.split(','):
                    self.assertIn(ref, skills)
        self.assertEqual(yaml.safe_load((ROOT / 'build/mythicmobs/mobs/santuario_invocaciones.yml').read_text(encoding='utf-8')), self.mobs)
        self.assertEqual(yaml.safe_load((ROOT / 'build/mythicmobs/skills/santuario_invocaciones.yml').read_text(encoding='utf-8')), self.skills)
        self.assertEqual((ROOT / 'build/gameplay/astral_santuario_adds.sk').read_text(encoding='utf-8'), script())

    def test_other_dungeons_equal_published_baseline(self):
        for dungeon in catalog():
            if dungeon['key'] == 'santuario':
                continue
            for sub, generate in (('mobs', mob_yml), ('skills', skill_yml)):
                path = f'build/mythicmobs/{sub}/{dungeon["key"]}.yml'
                before = subprocess.check_output(['git', 'show', 'HEAD:' + path], cwd=ROOT).decode('utf-8')
                # La R2 cambia el disparador comun de embestida; todo lo demas permanece.
                def without_dash(text):
                    data=yaml.safe_load(text)
                    # Cumbre 02/12: normalizar solamente los dos cambios autorizados
                    # desde aquella base. Las demas skills siguen comparandose completas.
                    if dungeon['key']=='cumbre':
                        control=data.get('astral_cumbre_control_sala1',{})
                        control['Skills']=[s+' ?!hastag{tag=cumbre.fin}'
                                           if 's=CUMBRE_SALA1_RESET}' in s and '?!hastag{tag=cumbre.fin}' not in s else s
                                           for s in control.get('Skills',[])]
                        limpia=data.get('CUMBRE_SALA1_LIMPIA')
                        if limpia:
                            limpia['Skills']=[s.replace('@PlayersInRadius{r=42}','@PlayersInWorld')
                                              for s in limpia['Skills']]
                    for value in data.values():
                        if isinstance(value,dict) and 'Skills' in value:
                            value['Skills']=[s for s in value['Skills'] if 'AST_JEFE_DASH_' not in s]
                    return data
                self.assertEqual(without_dash(generate(dungeon)), without_dash(before), path)


if __name__ == '__main__':
    unittest.main()
