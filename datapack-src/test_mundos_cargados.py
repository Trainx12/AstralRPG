"""Regresiones: cobertura de tickets auditados, aislamiento y reservas de carga."""
import unittest
from pathlib import Path
import mundos_cargados as mundos
import mazmorras_copias as copias
import infinita
from minijuegos_datapack import lifecycle_files, Adapter, MAPS


class MundosCargadosTests(unittest.TestCase):
    def test_cubre_los_controladores_observados_en_las_seis_copias(self):
        expected = {'mina': {(2,-16),(2,-13),(1,-10),(0,-8)},
                    'bosque': {(100,86),(91,98)}, 'tumba': {(-10,-7),(0,0),(-11,12)},
                    'cumbre_hielo': {(-2,-2),(-7,3)}, 'forja_volcano': {(1,-10),(-8,-8),(-1,-2)}}
        areas = mundos.areas_mazmorras()
        for base, chunks in expected.items():
            for dim in copias.copias(base):
                self.assertEqual({(x//16,z//16) for x,z in areas[dim]}, chunks)

    def test_no_administra_mundos_protegidos_ni_tickets_temporales_de_minas(self):
        managed = {*mundos.areas_mazmorras(), *mundos.extras()}
        self.assertTrue(managed.isdisjoint({'world','overworld','world_nether','world_the_end',
                                           'the_nether','the_end','astral_minas','astral_bosque'}))
        for source in (copias.script(), mundos.script(), infinita.script()):
            self.assertNotIn('forceload remove all', source)
            self.assertNotIn('mv unload', source)

    def test_lobby_conserva_el_control_global_de_mascotas(self):
        self.assertEqual(mundos.extras()['lobby'], [(128,256,223,335)])
        self.assertNotIn('remove 180 190', mundos.script())
        self.assertIn('if {-mundos.presencia::lobby} is not {_hay}', mundos.script())

    def test_todas_las_copias_liberan_y_esperan_antes_del_tp(self):
        sk = copias.script()
        for dim in [dim for d in copias.dungeons() for dim in d['dims']]:
            self.assertIn(f'maz_soltar("{dim}", {{_w}})', sk)
        entry = sk[sk.index('function maz_entrar'):sk.index('command /mazentrar')]
        self.assertNotIn('if {_key} is "santuario":\n        wait 2 seconds', entry)
        self.assertLess(entry.index('maz_carga({_d}, true)'),entry.index('wait 2 seconds'))
        self.assertLess(entry.index('wait 2 seconds'),entry.index('run minecraft:tp'))
        self.assertIn('if {_cancelar} is true:', entry)

    def test_infinita_reserva_no_arranca_durante_la_carga_y_libera(self):
        sk = infinita.script()
        entry = sk[sk.index('function inf_entrar'):sk.index('every 1 second:')]
        self.assertLess(entry.index('set {-inf.on::'),entry.index('wait 2 seconds'))
        self.assertLess(entry.index('maz_carga({_n}, true)'),entry.index('wait 2 seconds'))
        self.assertLess(entry.index('wait 2 seconds'),entry.index('run minecraft:tp'))
        self.assertIn('if {-inf.cargando::%{_n}%} is set:',sk[sk.index('every 1 second:'):])
        self.assertIn('maz_carga({_n}, false)', sk[sk.index('function inf_limpiar'):])

    def test_salidas_corresponden_a_los_generadores(self):
        root = Path(__file__).resolve().parents[1]
        for filename, text in [('mazmorras/astral_mazmorras_copias.sk',copias.script()),
                               ('mazmorras/astral_mundos_cargados.sk',mundos.script()),
                               ('infinita/astral_infinita.sk',infinita.script())]:
            self.assertEqual((root/'build'/filename).read_text('utf8'),text)

    def test_overlay_solo_adaptadores_propios_y_pausa_sin_perder_schedule(self):
        files = lifecycle_files()
        self.assertEqual(len(files),19)
        for path, body in files.items():
            self.assertIn('/function/astral/',path)
            self.assertNotIn('forceload add',body)
            self.assertNotIn('@e',body)
            if '/s/' in path:
                self.assertIn('unless entity @a[distance=0..,limit=1] run return run schedule function',body)
                self.assertIn('20t replace',body)

    def test_adapter_y_overlay_coinciden_si_estan_los_originales_privados(self):
        root = Path(__file__).resolve().parents[1]
        for world in ('parkour_paradise3','parkour_spiral2'):
            cfg = MAPS[world]
            original = root/'.local/mapas'/cfg['source']
            if not original.exists():
                self.skipTest('Mapas privados opcionales ausentes; el overlay se genera sin ellos.')
            adapter = Adapter(world,original,cfg['prefix'],cfg['console'])
            generated = adapter.build()
            selected = {p:v for p,v in generated.items() if '/function/astral/s/' in p or p.endswith('/astral/start.mcfunction')}
            own = {p:v for p,v in lifecycle_files().items() if '/'+cfg['prefix']+'_main/' in p}
            self.assertEqual(selected,own)


if __name__ == '__main__':
    unittest.main()
