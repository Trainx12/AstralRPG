import tempfile
import unittest
import zipfile
from pathlib import Path

import yaml
import cavernas
import economia
import lobby
import menus
from deploy_gacha_cavernas_28_11 import MINE, patch_datapack, patch_mine


class Entrega(unittest.TestCase):
    def test_precio_lotes_y_cobro(self):
        self.assertEqual(economia.GACHA_TIRADA['gacha_rpg'], 400_000)
        menu = yaml.safe_load(menus.gacha_menu('gacha_rpg', lobby.GACHAS['gacha_rpg']))
        cobros = []
        for item in menu['items'].values():
            for cmd in item.get('click_commands', []):
                if cmd.startswith('[takemoney] '):
                    price = int(cmd.split()[-1])
                    self.assertIn(f'amount: {price}', yaml.safe_dump(item['click_requirement']))
                    cobros.append(price)
        self.assertEqual(sorted(set(cobros)), [400_000, 4_000_000, 10_000_000, 20_000_000])
        self.assertEqual(economia.PAGO_LIMITE, 100_000)

    def test_parche_conserva_resto_y_es_idempotente(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, dest = Path(tmp) / 'base.zip', Path(tmp) / 'dest.zip'
            mine = ('execute unless block ~ ~ ~ #astral:drillable run return 0\n'
                    + '\n'.join(cavernas.tool_mine_lines()[4:])
                    + '\nloot spawn ~ ~ ~ mine ~ ~ ~ mainhand\nsetblock ~ ~ ~ air\n')
            with zipfile.ZipFile(base, 'w') as z:
                z.writestr(MINE, mine)
                z.writestr('otra-tarea.txt', b'conservar exactamente')
            patch_datapack(base, dest)
            with zipfile.ZipFile(base) as a, zipfile.ZipFile(dest) as b:
                self.assertEqual(a.namelist(), b.namelist())
                self.assertEqual(a.read('otra-tarea.txt'), b.read('otra-tarea.txt'))
                result = b.read(MINE).decode()
            self.assertEqual(patch_mine(result), result)
            self.assertEqual([line for line in result.splitlines()
                              if line not in cavernas.tool_mine_lines()[:4]], mine.splitlines())
            self.assertLess(result.index('minecraft:deepslate'), result.index('loot spawn'))
            self.assertIn('if dimension minecraft:cavernas_cristal', result)

    def test_rechaza_base_desconocida(self):
        with self.assertRaises(ValueError):
            patch_mine('loot spawn ~ ~ ~ mine ~ ~ ~ mainhand\n')


if __name__ == '__main__':
    unittest.main()
