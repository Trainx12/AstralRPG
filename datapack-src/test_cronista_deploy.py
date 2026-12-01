"""La entrega no reemplaza objetos, peleas ni modelos privados del servidor."""
from pathlib import Path
import tempfile
import unittest
import zipfile

import yaml
import deploy_cronista as deploy


class IsolatedDelivery(unittest.TestCase):
    def test_patch_preserves_unrelated_zip_members(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, output = Path(tmp)/'base.zip', Path(tmp)/'final.zip'
            deploy.write_zip(base, {
                'pack.mcmeta': b'{"pack":{"pack_format":101,"description":"installed"}}',
                'private/sentinel': b'keep',
                'data/astral/function/quest/event/hostil.mcfunction': b'old'})
            deploy.patch_pack(base, output)
            with zipfile.ZipFile(output) as z:
                self.assertEqual(z.read('private/sentinel'), b'keep')
                self.assertIn(b'aq.face', z.read('data/astral/function/quest/event/hostil.mcfunction'))
            self.assertTrue(all(n.startswith(('data/astral/function/quest/',
                'data/astral/dialog/cronista/', 'data/astral/advancement/quest/'))
                for n in deploy.payload()))

    def test_private_mythic_fields_and_combat_skills_are_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, output = Path(tmp)/'base', Path(tmp)/'final'
            (base/'mobs').mkdir(parents=True)
            originals = {}
            for name in deploy.MOBS:
                data = yaml.safe_load((deploy.ROOT/'build/mythicmobs/mobs'/name).read_text(encoding='utf8'))
                for mob in data.values():
                    mob['PrivateSentinel'] = 'conservar'
                    mob['Skills'] = [s for s in mob.get('Skills', []) if not deploy.quest_hook(s)]
                originals[name] = data
                (base/'mobs'/name).write_text(yaml.safe_dump(data), encoding='utf8')
            deploy.patch_mythic(base, output)
            for name, original in originals.items():
                patched = yaml.safe_load((output/'mobs'/name).read_text(encoding='utf8'))
                for mid, mob in patched.items():
                    self.assertEqual(mob['PrivateSentinel'], 'conservar')
                    clean = dict(mob)
                    clean['Skills'] = [s for s in mob['Skills'] if not deploy.quest_hook(s)]
                    self.assertEqual(clean, original[mid])


if __name__ == '__main__':
    unittest.main()
