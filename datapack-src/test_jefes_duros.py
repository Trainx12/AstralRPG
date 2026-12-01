"""Jefes duros (30/11/2026): escala T4/T5, embestida, Forja con magma, Varita con mana proporcional. Oculto."""
import unittest
import yaml

import escala
from mobs import jefes_combate


class JefesDurosTests(unittest.TestCase):
    def test_escala_solo_sube_t4_t5(self):
        self.assertEqual(escala.DANO_GOLPE_JEFE_DURO[5], 2200)
        self.assertEqual(escala.DANO_GOLPE_JEFE_DURO[4], 900)
        for t in (1, 2, 3, 6, 10):
            self.assertEqual(escala.FACTOR_JEFE_DURO[t], 1)
        # Golem de la Forja (Damage 16, facil = 9) contra un jugador T5 de referencia: ~16% por golpe.
        golpe = 9 * escala.DANO_GOLPE_JEFE_DURO[5] / 2.5 * 100 / (escala.DEFENSA_SET[5] + 100)
        self.assertAlmostEqual(golpe / escala.VIDA_SET[5], 0.165, delta=0.02)

    def test_trainx_y_capitan_usan_dano_mob(self):
        # Llevan astral.mt5: Skript usa DANO_MOB y el factor duro devuelve 1 para mobs con tier.
        from mobs import trainx, capitan_vacio
        import inspect
        self.assertIn('astral.mt5', inspect.getsource(trainx))
        self.assertIn('astral.mt5', inspect.getsource(capitan_vacio))
        from gameplay import vida
        sk = vida()
        self.assertIn('function astral_duro_factor', sk)
        self.assertIn('contains "astral.mt%loop-number%":\n            return 1', sk)
        self.assertIn('if astral_jefes_duros(victim) is true:', sk)

    def test_dash_para_jefes_con_golpe_al_piso(self):
        skills = yaml.safe_load(jefes_combate.metaskills())
        for model, t in jefes_combate.TEMAS.items():
            name = f'AST_JEFE_DASH_{model}'
            if t['slam']:
                self.assertIn(name, skills)
                self.assertTrue(any(s.startswith('lunge{') for s in skills[name]['Skills']))
                self.assertTrue(any(f'?hastag{{tag={jefes_combate.TAG_DURO}}}' in s and name in s
                                    for s in jefes_combate.triggers(model)))
            else:
                self.assertNotIn(name, skills)
        self.assertIn('AST_FORJA_ERUPCION_FIN', skills)
        self.assertTrue(any('#pub astral.jefesduros' in s for s in skills['AST_JEFE_DURO_CHECK']['Skills']))

    def test_varita_cobra_porcentaje_del_maximo(self):
        from pathlib import Path
        sk = Path(__file__).with_name('special_weapons.sk').read_text(encoding='utf-8')
        self.assertIn('%%auraskills_mana_max_int%%', sk)
        self.assertIn('round({_max} * {@cura_mana_pct} / 100)', sk)
        self.assertEqual(escala.CURACION_MANA_PCT, 20)


if __name__ == '__main__':
    unittest.main()
