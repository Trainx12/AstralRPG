import unittest
from pathlib import Path
import zipfile

import renacer_mazmorras as R
import economia as E
import escala as S


class RenacerMazmorrasTests(unittest.TestCase):
    def test_guardian_oleada_no_es_jefe(self):
        from tanda5a import mythic_catalog
        from mobs.tanda3b import definitions
        catalog = mythic_catalog()
        mobs, _ = definitions()
        for mid in mobs:
            if mid.startswith('astral_esq_'):
                self.assertFalse(catalog[mid]['boss'], mid)
        self.assertTrue(catalog['astral_mina_guardian']['boss'])
        self.assertTrue(catalog['astral_bosque_chaman']['boss'])
        self.assertEqual(26 * S.VIDA_MOB[6], 1625000)
        self.assertEqual(26 * S.VIDA_MOB[6] * 2, 3250000)
        self.assertEqual(26 * S.VIDA_MOB[6] * 2 * S.VIDA_REF[6] / S.VIDA_REF[1], 8125000000)

    def test_privado_publico_y_repetidos(self):
        for n in (1, 2, 3, 50):
            self.assertTrue(R.habilita('ByTrainx', n))
            self.assertFalse(R.habilita('Otro', n))
            self.assertTrue(R.habilita('Otro', n, True))
            for base in range(1, 6):
                self.assertEqual(R.tier_efectivo(base, R.habilita('ByTrainx', n)), base + 5)
        self.assertFalse(R.habilita('ByTrainx', 0, True))

    def test_mundos_y_vida_extra(self):
        self.assertEqual(R.tier_efectivo(10, True), 10)
        for w, base in R.WORLDS.items():
            self.assertEqual(R.tier_efectivo(base, False), base)
            self.assertEqual(R.tier_efectivo(base, True), base + 5)
        for w in ('oceano', 'cavernas_cristal', 'vacio_estelar', 'world'):
            self.assertNotIn(w, R.WORLDS)
        for w in ('santuario_azeroth',):
            # Nave tiene sus nombres propios; revisar todos los mundos con vida extra.
            if w in R.WORLDS:
                self.assertEqual(R.tier_efectivo(R.WORLDS[w], True), 10)
        self.assertTrue(all(S.EXTRA_VIDA_MAZMORRA[w] == 1.5 for w in S.EXTRA_VIDA_MAZMORRA))
        for w in ('nave', 'nave_2', 'nave_3', 'fosa', 'fosa_2', 'fosa_3'):
            self.assertNotIn(w, R.WORLDS)
            self.assertIn(w, R.COPY_SKILL_WORLDS)
        self.assertEqual(R.tier_skill(4), 4)
        self.assertEqual(R.tier_skill(4, 7), 7)
        self.assertEqual(R.tier_skill(4, 3), 4)
        self.assertEqual(R.tier_skill(4, 6, 9), 9)
        self.assertEqual(R.tier_skill(4, 15), 10)

    def test_infinita_conversion_completa(self):
        for t in range(1, 12):
            for marcada in (False, True):
                base, plus = R.infinita_tier(t, marcada)
                self.assertLessEqual(base, 10)
                self.assertEqual(base + plus, t + 5 * marcada)
        self.assertEqual(R.infinita_tier(8, True), (10, 3))
        self.assertEqual(R.infinita_tier(11, True), (10, 6))

    def test_economia_y_premios_altos(self):
        from items_t6_10 import MATERIAL_TIER
        import items
        self.assertEqual(E.JEFE_MAZMORRA_TIER[6], 6_500_000)
        self.assertEqual(E.JEFE_MAZMORRA_TIER[7], 8_000_000)
        self.assertEqual(E.JEFE_MAZMORRA_TIER[8], 10_000_000)
        self.assertEqual(E.JEFE_MAZMORRA_TIER[9], 12_500_000)
        self.assertEqual(E.JEFE_MAZMORRA_TIER[10], 15_000_000)
        for t in range(6, 11):
            self.assertGreater(E.JEFE_MAZMORRA_TIER[t], E.JEFE_MAZMORRA_TIER[t - 1])
            self.assertEqual(E.OLEADA_TIER_NUEVO[t], int(E.PLATA_MOB_TIER[t] * E.MAZMORRA_PLATA_FACTOR))
            self.assertEqual(E.ruleta_mult('santuario', t), E.ruleta_mult('forja', t) * 1.5)
            pool = {i for i, *_ in E.pool(t)}
            self.assertIn(MATERIAL_TIER[t], pool)
            self.assertIn('barril_xp', pool)
            self.assertTrue(E.equipo(min(10, t+1)))
            self.assertTrue(all('_11' not in i for i in E.equipo(min(10, t+1))))

    def test_jefe_y_oleadas_pagan_tier_real(self):
        # 29/12 (dueno): mobs y jefes de mazmorra pagan segun su tier real (renacida / skill / +-1).
        sk = (Path(E.__file__).resolve().parents[1] / 'build/economia/Skript/scripts/astral_economia.sk').read_text(encoding='utf-8')
        cmd = sk[sk.index('command /astralplatamob'):]
        cmd = cmd[:cmd.index('# Mobs vanilla de las oleadas')]
        self.assertIn('set {_tm} to renmaz_tier({_w}, {_tm})', cmd)
        self.assertIn('set {_tm} to min(10, {_ta})', cmd)
        self.assertIn('{-eco.jefe::%{_tm}%})', cmd)
        self.assertIn('{-eco.santuario} * ({-eco.jefe::%{_tm}%} / {-eco.jefe::5})', cmd)
        self.assertIn('function astral_eco_tier_mob(', sk)
        self.assertGreaterEqual(sk.count('astral_eco_tier_mob(victim, renmaz_tier({_w}, {_tm}))'), 3)
        self.assertIn('astral_eco_mult({_p})', sk)
        from mobs.mythic import plata_metaskills
        meta = '\n'.join(plata_metaskills())
        self.assertIn('?hastag{tag=astral.rmjt8}', meta)
        self.assertIn('?!hastag{tag=astral.rmjt8}', meta)

    def test_entrada_antes_de_puntaje_y_reset(self):
        import mazmorras_copias as M
        sk = M.script()
        start = sk.index('function maz_entrar(')
        entry = sk[start:]
        self.assertLess(entry.index('renmaz_marcar({_d}, true)'), entry.index('mazpuntaje inicio'))
        self.assertIn('renmaz_habilita(loop-value)', entry)
        self.assertIn('renmaz_marcar("bosque_6", false)', entry)

    def test_cofre_snapshot_y_tope(self):
        import mazmorras_puntaje as P
        sk = P.script()
        self.assertIn('set {pz.pend.tier::%{_u}%} to {_tier}', sk)
        self.assertIn('set {_t} to {pz.pend.tier::', sk)
        self.assertIn('{-pz.mult::%{_key}%::%{_t}%}', sk)
        self.assertIn('set {-pz.eq::10::', sk)
        self.assertNotIn('loot astral:item/espada_11', sk)

    def test_sin_selectores_globales_nuevos(self):
        for line in R.mob_roll():
            self.assertNotIn('@e', line)
            if '@a' in line:
                self.assertIn('distance=..128', line)
                self.assertIn('sort=nearest,limit=1', line)

    def test_menu_real_y_cofre(self):
        from infinita_ui import menus
        item = menus()['infinita_tier_alto']['items']['tier8_0_renacida']
        self.assertIn('+3 de X+', item['display_name'])
        from cofre_mazmorra import cofre_menu
        from nave import dungeon
        menu = cofre_menu(dungeon())
        self.assertIn('tier &f10', str(menu['items']['materiales_renacida']['lore']))
        from oceano_fosa import dungeon as fosa
        for lugar in (dungeon(), fosa()):
            menu = cofre_menu(lugar)
            from mazmorras_puntaje import mazmorras
            base = {k: t for k, _, t, _ in mazmorras()}[lugar['key']]
            for t in range(base + 1, 11):
                key = 'plata_renacida' if t == 10 else f'plata_renacida_t{t}'
                self.assertEqual(menu['items'][key]['view_requirement']['requirements']['tier']['output'], str(t))

    def test_parches_conservan_arte_y_pvp_previos(self):
        from deploy_renacer_mazmorras import menu_patch, gameplay_patch
        original = {'items': {'plata': {'material': 'PAPER', 'item_model': 'privado:icono',
            'click_commands': ['[player] comando_previo'], 'slot': 21, 'lore': ['previo']}}}
        generated = {'items': {'plata_renacida': {'priority': 1, 'display_name': 'Tier6',
            'lore': ['nuevo'], 'view_requirement': {'tier': 6}}}}
        patched = menu_patch(original, generated)
        self.assertEqual(patched['items']['plata_renacida']['item_model'], 'privado:icono')
        self.assertEqual(patched['items']['plata_renacida']['click_commands'], ['[player] comando_previo'])
        old = 'function astral_dano_tier(e: entity) :: number:\n    return 0\n\n# PvP previo\non damage:\n    stop\n'
        new = gameplay_patch(old, {'astral_dano_tier': 'function astral_dano_tier(e: entity) :: number:\n    return 42\n\n'})
        self.assertIn('# PvP previo\non damage:\n    stop\n', new)
        self.assertIn('return 42', new)
        self.assertIn('return 0', old)


if __name__ == '__main__':
    unittest.main()
