"""Contrato del catalogo, aislamiento del piloto, balance 2b, rarezas 2c y salida de integraciones."""
import unittest
import zipfile
import yaml
from pathlib import Path
from mascotas_hypixel import config, CURVA, MULT, TABLA, TABLA_VIEJA, ESPECIALES_LEGENDARIAS, RAREZA_XP_NUEVO, GACHA_RAREZAS
from mobs.mascotas import MASCOTAS, mob_yml, skill_yml

ROOT=Path(__file__).resolve().parents[1]

class MascotasContract(unittest.TestCase):
    def test_catalogo_y_balance(self):
        c=config()
        self.assertFalse(c['publico'])
        self.assertFalse(c['ui_nueva_publica'])
        self.assertFalse(c['balance-nuevo-publico'])
        self.assertEqual(set(c['mascotas']),set(MASCOTAS))
        self.assertEqual(set(c['mascotas-viejo']),set(MASCOTAS))
        self.assertEqual(set(ESPECIALES_LEGENDARIAS),set(MASCOTAS))
        self.assertAlmostEqual(sum(GACHA_RAREZAS.values()),100.0)
        self.assertLessEqual(GACHA_RAREZAS['legendary'],0.2)
        for pid,d in c['mascotas'].items():
            rarity=d['rareza']
            self.assertEqual(len(d['habilidades']),3)
            self.assertEqual([a['desde'] for a in d['habilidades'].values()],[1,25,50])
            self.assertEqual([a['rareza-min'] for a in d['habilidades'].values()],['common','rare','epic'])
            self.assertIn('especial-legendaria',d)
            for attr,rate in d['atributos'].items():
                expected=TABLA[pid][1][attr]
                self.assertAlmostEqual(rate*100*MULT[rarity],expected)
                if attr in ('dano','vida','magia','flechas'):self.assertLessEqual(expected,15)
        # Verificar defensa porcentual 2b y reemplazo de cura_mina -> esporas_oro
        for pid,exp_def in [('desierto',3),('canonero',4),('nieve',5),('bombardero',6),('fenix',8)]:
            self.assertEqual(TABLA[pid][1]['defensa'],exp_def)
        self.assertIn('esporas_oro',c['mascotas']['honguito']['habilidades'])
        self.assertNotIn('cura_mina',c['mascotas']['honguito']['habilidades'])
        self.assertEqual(c['mascotas']['honguito']['especial-legendaria']['clave'],'fortuna_total')

    def test_curva_y_ritmo(self):
        self.assertEqual(len(CURVA),99)
        self.assertEqual(sum(CURVA),5624785)
        self.assertTrue(all(a<b for a,b in zip(CURVA,CURVA[1:])))
        c=config()
        for r,ratio in RAREZA_XP_NUEVO.items():
            self.assertAlmostEqual(sum(CURVA)*ratio/c['xp-multiplicador']/3600,10*ratio)
            self.assertAlmostEqual(CURVA[0]*ratio,100*ratio)
        self.assertAlmostEqual(c['xp-peso-skill']['mining'],0.4)
        self.assertAlmostEqual(c['xp-peso-skill']['fighting'],1.0)
        self.assertAlmostEqual(c['xp-peso-skill']['farming'],0.6)
        self.assertAlmostEqual(c['xp-tope-por-minuto'],round(sum(CURVA)/(10*60),2))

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
            pdef=z.read('data/astral/function/player/def.mcfunction')
            self.assertEqual(pdef.count(b'pet.def matches'),1)
            self.assertGreaterEqual(pdef.count(b'pet.defpct matches'),1)
            self.assertIn(b'pet.luck',z.read('data/astral/function/gemas/suerte.mcfunction'))
        with zipfile.ZipFile(ROOT/'build/mascotas-hypixel/AstralMascotas.jar') as z:
            cfg=yaml.safe_load(z.read('config.yml'))
            self.assertFalse(cfg['publico'])
            self.assertFalse(cfg['balance-nuevo-publico'])
            self.assertFalse(cfg['ui_nueva_publica'])
            self.assertEqual(yaml.safe_load(z.read('plugin.yml'))['api-version'],'26.1.2')

    def test_old_menu_solo_intercepta_mascotas(self):
        src=(ROOT/'datapack-src/runtime/AstralMascotas.java').read_text(encoding='utf8')
        self.assertNotIn('title.contains("\\ue800")',src)
        self.assertNotIn('clean.contains("\\ue800")',src)
        for seq in ('\\ue800\\ue810','\\ue800\\ued30','\\ue800\\ued34'):
            self.assertIn(seq,src)
        # Los menues que comparten el glifo de alineacion \ue800 (Infinita, Parkour) no deben coincidir.
        for menu_name in ('infinita_tier.yml','infinita_vel.yml','infinita_tier_alto.yml','parkour.yml'):
            m=yaml.safe_load((ROOT/'build/menus/DeluxeMenus/gui_menus'/menu_name).read_text(encoding='utf8'))
            t=m['menu_title']
            for bad in ('\ue800\ue810','\ue800\ued30','\ue800\ued34'):
                self.assertNotIn(bad,t,menu_name)
        for menu_name,seq in (('mascotas.yml','\ue800\ue810'),('mascotas_2.yml','\ue800\ued30'),('mascotas_3.yml','\ue800\ued34')):
            m=yaml.safe_load((ROOT/'build/menus/DeluxeMenus/gui_menus'/menu_name).read_text(encoding='utf8'))
            self.assertIn(seq,m['menu_title'],menu_name)

    def test_fusionar_todo_presente(self):
        src=(ROOT/'datapack-src/runtime/AstralMascotas.java').read_text(encoding='utf8')
        for token in ('public int fuseAll(','public void openFusionAllConfirm(','ConfirmAllView','Fusionar Todo','CONFIRMAR FUSIONAR TODO'):
            self.assertIn(token,src)

if __name__=='__main__':unittest.main()
