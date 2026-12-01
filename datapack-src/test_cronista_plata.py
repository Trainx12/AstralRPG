"""Regresion: pago real, menus, decimales y preservacion del FINAL instalado."""
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import zipfile

from PIL import Image
import cronista_ui as ui
import deploy_cronista as deploy
import deploy_cronista_plata_01_12 as delivery
import economia as eco
import menus
import misiones


class StoryMoney(unittest.TestCase):
    def test_rewards_and_dailies(self):
        self.assertEqual(eco.HISTORIA_PLATA, [250000, 500000, 1000000, 1500000,
                         2500000, 5000000, 12500000, 30000000, 50000000])
        self.assertEqual(eco.DIARIA_PLATA, [100000, 250000, 600000])
        files = deploy.payload()
        for chapter, amount in enumerate(eco.HISTORIA_PLATA, 1):
            self.assertIn(f'scoreboard players add @s aqmoney {amount}'.encode(),
                files[f'data/astral/function/quest/complete/{chapter}.mcfunction'])
            self.assertIn(eco.texto(amount), menus.misiones_menu(0))

    def test_card_text_and_bounds(self):
        self.assertEqual(eco.corto(1500000), '1,5M')
        self.assertEqual(eco.corto(12500000), '12,5M')
        objective = misiones.CHAPTERS[3].split(': ', 1)[-1]
        self.assertNotIn('Caras', objective)
        self.assertIn('monstruos hostiles', objective)
        self.assertIn('Chaman', objective)
        for amount in eco.HISTORIA_PLATA:
            self.assertLessEqual(135 + ui.width(eco.corto(amount) + '$') / 2, 160)
        calls = []
        original = ui.text
        def capture(im, caption, *args, **kwargs):
            calls.append(caption)
            return original(im, caption, *args, **kwargs)
        with patch.object(ui, 'text', capture):
            ui.card('Capitulo 4 / 9', objective, 1500000, 'active', True)
        self.assertIn('1,5M$', calls)
        self.assertIn('monstruos hostiles', ' '.join(calls))

    def test_patch_only_money_delta(self):
        old, delta = delivery.story_delta()
        self.assertTrue(delta)
        with tempfile.TemporaryDirectory() as tmp:
            base, output = Path(tmp)/'base.zip', Path(tmp)/'out.zip'
            deploy.write_zip(base, dict(old, sentinel=b'private data preserved'))
            delivery.patch_datapack(base, output)
            with zipfile.ZipFile(base) as before, zipfile.ZipFile(output) as after:
                self.assertEqual(set(before.namelist()), set(after.namelist()))
                for n in before.namelist():
                    self.assertEqual(after.read(n), delta.get(n, before.read(n)))
            with zipfile.ZipFile(base, 'a') as z:
                z.writestr('incompatible', b'check')
            # Missing quest members must fail rather than silently replace a different version.
            deploy.write_zip(base, {'sentinel': b'keep'})
            with self.assertRaises(ValueError):
                delivery.patch_datapack(base, output)

    def test_final_story_tiles_and_preserved_assets(self):
        final = delivery.OUT / 'AstralRPG-Textures.zip'
        self.assertEqual(delivery.digest(delivery.BASE), delivery.BASE_SHA)
        with zipfile.ZipFile(delivery.BASE) as before, zipfile.ZipFile(final) as after:
            delta = delivery.pack_change(before.namelist(), before)
            self.assertEqual(set(before.namelist()), set(after.namelist()))
            self.assertTrue(delta)
            for n in before.namelist():
                self.assertEqual(after.read(n), delta.get(n, before.read(n)), n)
            objective = misiones.CHAPTERS[3].split(': ', 1)[-1]
            for status in ('available', 'active'):
                actual = Image.new('RGBA', (162, 54))
                for i in range(27):
                    n = f'assets/astral/textures/item/cronista/story_4_{status}_{i}.png'
                    actual.paste(Image.open(io.BytesIO(after.read(n))), ((i % 9)*18, (i // 9)*18))
                expected = ui.card('Capitulo 4 / 9', objective, 1500000, status, True)
                self.assertEqual(actual.tobytes(), expected.tobytes())


if __name__ == '__main__':
    unittest.main()
