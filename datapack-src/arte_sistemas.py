# -*- coding: utf-8 -*-
"""Generador maestro de ARTE de sistemas (E4, E5, E8, E9, E10) — solo arte y construccion, sin logica.

Orquesta y exporta:
  1) 4 Jefes de caza BetterModel (.bbmodel) + 1 NPC Maestra del Gremio (arte_sistemas_mobs.py)
  2) 10 Criaturas marinas BetterModel (.bbmodel), incluido Leviatan Astral (arte_sistemas_marinos.py)
  3) 5 Menus ilustrados HD 2x de cofre (arte_sistemas_menus.py, glifos PUA 0xF700..0xF75F)
  4) 6 Ruinas Astrales (.schem Sponge v2 + _comandos.txt + .json + renders isometricos) (arte_sistemas_ruinas.py)
  5) Secretos (3x5) y Salas de Acertijo (5) en los 5 mapas locales reales + 7 prefabs relativos (arte_sistemas_mazmorras.py)
  6) Manifiesto unificado: datapack-src/pack-source/arte_sistemas/manifiesto.json
  7) Previews comparativos en build/previews/arte-*.png

Uso:
  python datapack-src/arte_sistemas.py
  python datapack-src/arte_sistemas.py --no-mazmorras   # omite lectura de mapas locales si no existen
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import arte_sistemas_mobs as m_boss  # noqa: E402
import arte_sistemas_marinos as m_sea  # noqa: E402
import arte_sistemas_menus as m_menu  # noqa: E402
import arte_sistemas_ruinas as m_ruin  # noqa: E402
import arte_sistemas_mazmorras as m_dung  # noqa: E402

MANIFEST_PATH = HERE / 'pack-source' / 'arte_sistemas' / 'manifiesto.json'

# Lista de constructores .bbmodel para integrar en mobs/build_models.py sin romper los existentes
ALL_MODEL_MAKERS = (
    list(m_boss.HUNT_BOSSES)
    + list(m_boss.NPCS_NUEVOS)
    + list(m_boss.LORE_MOBS)
    + list(m_sea.MARINE_CREATURES)
)


def assets():
    """Devuelve (files_dict, font_providers) de los 5 menus ilustrados HD para build_pack.py."""
    return m_menu.assets()


def generate(include_mazmorras=True):
    jefes_npcs = m_boss.export_all()
    jefes = [x for x in jefes_npcs if x['tipo'] == 'jefe_caza']
    npcs = [x for x in jefes_npcs if x['tipo'] == 'npc_lobby']
    lore_mobs = [x for x in jefes_npcs if x['tipo'] == 'jefe_memoria']
    marinos = m_sea.export_all()
    menus = m_menu.export_all()
    ruinas = m_ruin.export_all()

    m_boss.build_previews()
    m_sea.build_previews()
    m_menu.build_previews()
    m_ruin.build_previews()

    if include_mazmorras and (ROOT / '.local/mapas/server/mina/region').is_dir():
        mazmorras = m_dung.process_all(render=True)
    else:
        mazmorras = {'mazmorras_reales': [], 'prefabs': [], 'mazmorras_sin_mapa_local': m_dung.MAPLESS_DUNGEONS}

    manifest = {
        'version': 1,
        'descripcion': (
            'Arte y construcciones de la Expansion 12/2026 (E4 Cazas, E5 Pesca, E8 Mazmorras, '
            'E9 Clanes, E10 Lore y Ruinas, E13 Armaduras especiales). Generado por datapack-src/arte_sistemas.py. Solo arte/construccion, sin logica.'
        ),
        'resumen': {
            'jefes_caza': len(jefes),
            'jefes_memoria': len(lore_mobs),
            'criaturas_marinas': len(marinos),
            'npcs_lobby': len(npcs),
            'menus_ilustrados': len(menus),
            'ruinas_astrales': len(ruinas),
            'mazmorras_con_secretos_reales': len(mazmorras['mazmorras_reales']),
            'secretos_reales_totales': sum(len(m['secretos']) for m in mazmorras['mazmorras_reales']),
            'salas_acertijo_reales': len(mazmorras['mazmorras_reales']),
            'prefabs_mazmorra': len(mazmorras['prefabs']),
            'mazmorras_sin_mapa_local': len(mazmorras['mazmorras_sin_mapa_local']),
        },
        'jefes_caza': jefes,
        'jefes_memoria': lore_mobs,
        'criaturas_marinas': marinos,
        'npcs': npcs,
        'menus': menus,
        'ruinas': ruinas,
        'mazmorras': mazmorras,
        'previews': [
            'build/previews/arte-jefes-caza.png',
            'build/previews/arte-criaturas-marinas.png',
            'build/previews/arte-maestra.png',
            'build/previews/arte-eco-guardian.png',
            'build/previews/arte-menus.png',
            'build/previews/arte-e13-menu.png',
            'build/previews/arte-ruinas.png',
            'build/previews/arte-mazmorras-secretos.png',
            'build/previews/arte-mazmorras-prefabs.png',
        ],
    }
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    return manifest


if __name__ == '__main__':
    inc = '--no-mazmorras' not in sys.argv
    mf = generate(include_mazmorras=inc)
    print('Manifiesto generado:', MANIFEST_PATH.relative_to(ROOT))
    print('Resumen:', json.dumps(mf['resumen'], ensure_ascii=False))
