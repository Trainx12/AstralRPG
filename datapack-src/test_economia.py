"""Economia E1 (18/11/2026): x100, topes de Netherita, anti-arbitraje, Banco y perdida al morir."""
import json
import re
import unittest
from pathlib import Path

import economia as E
import minas

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'build'


def _textos():
    for p in BUILD.rglob('*'):
        if p.suffix in ('.yml', '.sk', '.txt') and p.is_file() and 'deploy' not in p.parts:
            yield p, p.read_text(encoding='utf-8', errors='ignore')


class Cobertura(unittest.TestCase):
    def test_mobs_pagan_por_categoria(self):
        for p, t in _textos():
            for m in re.findall(r'astralplatamob <(?:trigger|target)\.name> (\S+?)["\s]', t):
                self.assertIn(m, ('hostil', 'elite', 'jefe', 'ancestral'), f'{p}: astralplatamob {m}')

    def test_sin_cifras_viejas(self):
        """eco give / takemoney / has money: nunca cifras de la escala vieja (menos de 1.000)."""
        pat = re.compile(r'eco give \S+ (\d+)|\[takemoney\] (\d+)|type: has money\s+amount: (\d+)')
        for p, t in _textos():
            if 'economia_tienda' in p.parts:
                continue
            for g in pat.findall(t):
                n = int(next(x for x in g if x))
                self.assertGreaterEqual(n, 1000, f'{p}: {n}')

    def test_tablas_del_plan(self):
        from items import MEJORAS
        import lobby, minas, renacimiento
        self.assertEqual([m for m, _, _ in MEJORAS.values()], E.MEJORAS_PLATA)
        self.assertEqual({k: g['cost'] for k, g in lobby.GACHAS.items()}, E.GACHA_TIRADA)
        # Recorte del 25/11: Netherita III cuesta 250M (antes 2.500M, que siguen pagando los sin recorte).
        self.assertEqual(minas.MINES[-1][-1], 250_000_000)
        self.assertEqual(minas.COSTS_VIEJOS[-1], 2_500_000_000)

    def test_recorte_minas_25_11(self):
        """La mina mas alta abierta siempre paga mas; Tier I igual que antes; Netherita III 1.505 por bloque (01/12: 2,6M por inventario)."""
        vf = [minas.mine_value(m[1], m[2], m[3], E.MINAS_FORTUNA) for m in minas.MINES]
        v = [minas.mine_value(m[1], m[2], m[3]) for m in minas.MINES]
        for r in range(1, len(minas.MINES) + 1):
            pago = [x * minas.mult(r) for x in vf[:r]]
            self.assertEqual(max(pago), pago[-1], f'rango {r}: conviene una mina vieja')
            pago = [x * minas.mult(r) for x in v[:r]]
            self.assertEqual(max(pago), pago[-1], f'rango {r} sin Fortuna: conviene una mina vieja')
        paga = [round(vf[r - 1] * minas.mult(r)) for r in range(1, len(vf) + 1)]
        self.assertEqual(paga, sorted(paga))
        self.assertTrue(all(minas.mult(r) == 1 for r in range(1, 7)))
        self.assertEqual(paga[-1], 1736)   # 02/12 (dueno): 3M por inventario
        self.assertEqual(round(1736 * 27 * 64, -5), 3_000_000)
        self.assertEqual(minas.MINES[4][-1], minas.COSTS_VIEJOS[4])   # Esmeralda I: mismo costo
        sk = minas.script()
        self.assertIn('set {-am.mult::13} to', sk)
        self.assertIn('set {_total} to {_total} * am_mult({_p})', sk)

    def test_pay_limite(self):
        sk = E.skript()
        self.assertIn(f'pagolim: {E.PAGO_LIMITE}', sk)
        self.assertEqual(E.PAGO_LIMITE, 100_000)
        self.assertIn('command is "pay" or "epay" or "essentials:pay" or "essentials:epay"', sk)
        self.assertIn('{eco.pago.modo} ? "privado"', sk)

    def test_tablas_del_plan_2(self):
        import renacimiento
        self.assertEqual(renacimiento.tope(), 250_000_000)
        self.assertEqual(renacimiento.tope_lite(), 62_500_000)
        self.assertEqual(E.PLATA_MOB_TIER[10], 800_000)


class Tienda(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.shops = E.tienda()
        buy, sell = {}, {}
        for data in cls.shops.values():
            for _, it in E._items_tienda(data):
                n = it.get('stack-size') or 1
                if it.get('buy') not in (None, -1) and it.get('sell') not in (None, -1):
                    assert it['sell'] <= it['buy'], (it['material'], it)
                if set(it) & {'enchantments', 'potiontypes', 'spawnertype', 'ominous-strength', 'instrument', 'colors'}:
                    continue  # mismo material, objeto distinto (libros, pociones, spawners, cohetes)
                m = str(it['material']).lower()
                if it.get('buy') not in (None, -1):
                    buy[m] = min(buy.get(m, 1e30), it['buy'] / n)
                if it.get('sell') not in (None, -1):
                    sell[m] = max(sell.get(m, 0), it['sell'] / n)
        cls.buy, cls.sell = buy, sell

    def test_x100(self):
        self.assertAlmostEqual(self.buy['copper_block'], 386)
        self.assertEqual(len(self.shops), 28)

    def test_venta_menor_que_compra(self):
        for m, s in self.sell.items():
            if m in self.buy:
                self.assertLessEqual(s, self.buy[m], m)

    def test_anti_arbitraje_cadenas(self):
        for bloque, unidad, n in E.CADENAS:
            if bloque in self.sell and unidad in self.buy:
                self.assertLessEqual(self.sell[bloque], n * self.buy[unidad] + 1e-6, bloque)
            if unidad in self.sell and bloque in self.buy:
                self.assertLessEqual(n * self.sell[unidad], self.buy[bloque] + 1e-6, unidad)

    def test_topes_netherita(self):
        self.assertLessEqual(self.sell['netherite_block'], E.NETHERITA_BLOQUE)
        self.assertLessEqual(self.sell['netherite_ingot'] * 9, E.NETHERITA_BLOQUE + 0.1)
        tpl = self.sell['netherite_upgrade_smithing_template']
        for neth, dia in E.NETHERITA_EQUIPO.items():
            if neth in self.sell:
                self.assertLessEqual(self.sell[neth], self.sell[dia] + E.NETHERITA_LINGOTE + tpl + 0.1, neth)

    def test_catalogo_por_unidad(self):
        cat = json.loads((Path(E.__file__).parent / 'services_catalog.json').read_text())
        self.assertEqual(cat['ROTTEN_FLESH']['min'], 125)
        self.assertEqual(cat, E.catalogo(self.shops))


class Skript(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sk = E.skript()

    def test_generado_al_dia(self):
        self.assertEqual(self.sk, (BUILD / 'economia/Skript/scripts/astral_economia.sk').read_text(encoding='utf-8'))

    def test_perdida_mundos(self):
        mundos = E.mundos_con_perdida()
        for w in ('world', 'world_nether', 'astral_minas', 'astral_bosque', 'oceano', 'tumba', 'infinita', 'santuario'):
            self.assertIn(w, mundos)
        self.assertIn('world_minecraft_santuario_azeroth_3', mundos)   # nombre Bukkit real
        self.assertIn('world_minecraft_santuario_azeroth', E.mundos_mazmorra())
        for w in ('lobby', 'arena', 'arenas_tft', 'colorescape', 'portales_astrales'):
            self.assertNotIn(w, mundos)
        self.assertIn('on death of player:', self.sk)
        self.assertIn('scoreboard tags of player contain "astral.party.fallen"', self.sk)
        self.assertIn('perdida: 0.5', self.sk)

    def test_banco(self):
        lim_max = E.BANCO_NIVELES[-1][1]
        self.assertGreater(lim_max, 100_000_000_000_000)   # > 100 mil billones (100T)
        self.assertEqual(lim_max, 1_000_000_000_000_000)   # 1 millon de billones (1Q), exacto en double
        self.assertEqual(E.corto(100_000_000_000_000), '100T')
        self.assertEqual(E.corto(lim_max), '1Q')
        for frag in ('command /banco:', 'command /astralbanco', 'every 1 minute:', '{astral.banco.saldo::',
                     'function astral_banco_fmt(', 'log "', f'set {{-eco.banco.lim::5}} to {lim_max}',
                     'set {-eco.banco.costo::5} to 200000000',
                     'set {_real} to min({_v}, round(balance of {_p} - {_antes}))'):
            self.assertIn(frag, self.sk)
        self.assertNotIn('{-astral.banco.saldo', self.sk)  # persistente, nunca en memoria

    def test_rebase_unica_vez(self):
        self.assertIn('if {astral.eco.rebase} is set:', self.sk)
        self.assertIn('executable by: console', self.sk.split('command /astraleconomia')[1])

    def test_astralplatamob_solo_aca(self):
        ren = (BUILD / 'renacimiento/astral_renacimiento.sk').read_text(encoding='utf-8')
        self.assertNotIn('command /astralplatamob', ren)
        self.assertIn('delete {astral.banco.saldo::', ren)
        self.assertIn('command /astralplatamob', self.sk)

    def test_npc_banco(self):
        import lobby
        from mobs.mythic import NPCS
        import menus
        self.assertNotIn('astral_npc_banco', lobby.NPC_POS)   # sin NPC aparte: va en el aldeano de Subastas
        self.assertIn('dm open subastas_inicio', NPCS['astral_npc_subastas'][2][0])
        m = menus.subastas_inicio_menu()
        self.assertIn('[openguimenu] subastas', m)
        self.assertIn('[player] banco', m)


if __name__ == '__main__':
    unittest.main()
