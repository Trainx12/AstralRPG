"""Contrato del catalogo, aislamiento del piloto y salida de integraciones."""
import unittest
import zipfile
import yaml
from pathlib import Path
from mascotas_hypixel import config, CURVA, MULT, TABLA
from mobs.mascotas import MASCOTAS, mob_yml, skill_yml

ROOT=Path(__file__).resolve().parents[1]

class MascotasContract(unittest.TestCase):
    def test_catalogo_y_balance(self):
        c=config()
        self.assertFalse(c['publico'])
        self.assertEqual(set(c['mascotas']),set(MASCOTAS))
        for pid,d in c['mascotas'].items():
            rarity=d['rareza']
            self.assertEqual(len(d['habilidades']),{'common':1,'rare':2,'epic':2,'legendary':3}[rarity])
            self.assertEqual([a['desde'] for a in d['habilidades'].values()],[1,25,50][:len(d['habilidades'])])
            for attr,rate in d['atributos'].items():
                expected=TABLA[pid][1][attr]
                self.assertAlmostEqual(rate*100*MULT[rarity],expected)
                if attr in ('dano','vida','magia','flechas'):self.assertLessEqual(expected,15)

    def test_curva_y_ritmo(self):
        self.assertEqual(len(CURVA),99)
        self.assertEqual(sum(CURVA),5624785)
        self.assertTrue(all(a<b for a,b in zip(CURVA,CURVA[1:])))
        c=config()
        for r,ratio in c['rareza-xp'].items():
            self.assertAlmostEqual(sum(CURVA)*ratio/c['xp-multiplicador']/3600,25*ratio)
            self.assertAlmostEqual(CURVA[0]*ratio,100*ratio)

    def test_mythic_privado_conserva_modelos_y_bloquea_bonus_viejos(self):
        mobs=yaml.safe_load(mob_yml());skills=yaml.safe_load(skill_yml())
        for pid in MASCOTAS:
            mob=mobs['astral_pet_'+pid]
            self.assertEqual(mob['Type'],'PIG')
            self.assertIn('goToOwner{followrange=4;minrange=2;speed=1.5;teleporttoworld=true}',mob['AIGoalSelectors'])
            for n in range(1,4):self.assertIn('hastag{tag=astral.pet.new} false',skills[f'PET_{pid}_BONUS{n}']['TargetConditions'])
            for name in (f'MASC_INVOCAR_{pid}',f'MASC_NOTIENE_{pid}',f'PET_{pid}_EVOLUCION'):
                self.assertIn('hastag{tag=astral.pet.new} false',skills[name]['TargetConditions'])
            self.assertIn('score{o=pet.newlv;v=100} true',skills[f'PET_{pid}_EVOLUCION_NUEVA']['TargetConditions'])
        self.assertTrue(all('tag=!astral.pet.new' in s for s in skills['MASC_NIVELES']['Skills'] if 'plv_' in s or 'pxp_' in s))

    def test_entrega_aislada(self):
        with zipfile.ZipFile(ROOT/'build/mascotas-hypixel/zzzz-AstralRPG-Mascotas.zip') as z:
            self.assertEqual(set(z.namelist()),{'pack.mcmeta','data/astral/function/player/def.mcfunction','data/astral/function/gemas/suerte.mcfunction'})
            self.assertEqual(z.read('data/astral/function/player/def.mcfunction').count(b'pet.def matches'),1)
            self.assertIn(b'pet.luck',z.read('data/astral/function/gemas/suerte.mcfunction'))
        with zipfile.ZipFile(ROOT/'build/mascotas-hypixel/AstralMascotas.jar') as z:
            self.assertFalse(yaml.safe_load(z.read('config.yml'))['publico'])
            self.assertEqual(yaml.safe_load(z.read('plugin.yml'))['api-version'],'26.1.2')

if __name__=='__main__':unittest.main()
