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
            self.assertIn('~onTimer:560 ?playerwithin{d=40}', skills)
            self.assertIn('SAN_ADD_APOYO} @self ~onTimer:880 ?playerwithin{d=40}', skills)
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
            conditions = '\n'.join(one['Conditions'])
            self.assertIn('amount=0to3;radius=320', conditions)
            self.assertTrue(all(mid in conditions for mid in IDS))
            self.assertIn('playerwithin{d=40} true', conditions)
            self.assertIn(f'hastag{{tag={TAG}}} true', conditions)
            self.assertIn(';sync=true}', one['Skills'][0])
            self.assertIn(';y=66;', one['Skills'][0])
            roof = self.skills['SAN_ADD_TECHO_' + kind]
            self.assertEqual(roof['TargetConditions'], ['inblock{m=AIR} true'])
            self.assertIn(';y=65;', roof['Skills'][0])
            head = self.skills['SAN_ADD_CABEZA_' + kind]
            self.assertEqual(head['TargetConditions'], ['inblock{m=AIR} true'])
            self.assertIn(';y=64;', head['Skills'][0])
            floor = self.skills['SAN_ADD_PISO_' + kind]
            self.assertIn('onblock{m=*GLASS} true', floor['TargetConditions'])
            self.assertIn('inblock{m=AIR} true', floor['TargetConditions'])
            self.assertIn('amount=1;radius=0;onSurface=false', floor['Skills'][0])

    def test_private_defaults_and_instance_scope(self):
        sk = script()
        self.assertIn('permission: op', sk)
        self.assertNotIn('on load:\n    set {astral.santuarioadds.publico} to true', sk)
        self.assertEqual(sk.count('name=ByTrainx,distance=0..'), 6)
        self.assertEqual(sk.count('run tag @s remove ' + TAG), 6)
        self.assertIn('if {astral.santuarioadds.publico} is true:', sk)
        self.assertIn('arg-2 is "no"', sk)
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
            self.assertNotIn('mob/roll', str(mob))
            self.assertIn(mid, str(self.skills['SAN_ADD_LIMPIA']))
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
                self.assertEqual(yaml.safe_load(generate(dungeon)), yaml.safe_load(before), path)


if __name__ == '__main__':
    unittest.main()
