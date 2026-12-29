# -*- coding: utf-8 -*-
"""AstralEspecialesTier (07/12/2026): las armas especiales se adaptan al tier del jugador.

Pedido del dueno: Carnivora, Asura, Mareas, Tormenta, Ender, etc. quedaban inutiles al subir de tier. Con el jugador en
tier W (score astral.wt, el mismo que usan los mobs) y un arma especial de tier T < W, cada golpe del arma (directo,
flecha, hechizo o habilidad) se multiplica por DANO[W] / DANO[T] de escala.py (x5 por tier). Las habilidades quedan.
Las armas Carnivora que no tenian habilidad reciben una (ver runtime/AstralEspecialesTier.java).

python especiales_tier.py --jdk <bin JDK 25> [--server .local/testsrv]  ->  build/especiales-tier/AstralEspecialesTier.jar
Subir a /plugins y reiniciar. OCULTO (solo ByTrainx) hasta `/especialestier publico si` (solo con OK del dueno).
`/especialestier ver <jugador>` muestra tier, arma en la mano y multiplicador.
"""
import argparse
import os
import subprocess
import zipfile
from pathlib import Path

import yaml

from escala import DANO, MANA_HECHIZO
from items import MEJORA_DANO

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / 'build' / 'especiales-tier'
VERSION = '1.0.3'
STAMP = (2026, 12, 7, 0, 0, 0)
PROBADORES = ['ByTrainx']
PUBLICO = False   # se abre con /especialestier publico si tras la prueba del dueno

# Armas especiales con dano propio (no las series espada_N/hacha_N...). Fuera: varita_curacion (cura por %) y
# guantes_meteoro (suman % al arma de la mano principal, que ya escala).
ARMAS = {
    'carnivora_espada': 'diamond_sword', 'carnivora_hacha': 'diamond_axe', 'carnivora_martillo': 'diamond_axe',
    'carnivora_guadana': 'diamond_hoe', 'carnivora_lanza': 'diamond_spear', 'carnivora_arco': 'bow',
    'carnivora_baston': 'carrot_on_a_stick',
    'asura_espada': 'diamond_sword',
    'agua_espada': 'diamond_sword', 'agua_hacha': 'diamond_axe', 'agua_arco': 'bow',
    'espada_destello': 'netherite_sword', 'espada_tormenta': 'netherite_sword', 'espada_sombras': 'netherite_sword',
    'espada_heroe_errante': 'diamond_sword', 'hacha_terremoto': 'netherite_axe', 'varita_estallido': 'stick',
    'guadana_umbria': 'netherite_hoe',
}

HABILIDADES = {
    'carnivora_espada': {'nombre': 'Mordida  PASIVA',
                         'texto': ['20% por golpe: la planta muerde, +60% de daño', 'y Lentitud II por 2 s.']},
    'carnivora_hacha': {'nombre': 'Tajo Voraz  PASIVA',
                        'texto': ['+40% de daño a enemigos con menos del 35% de vida.']},
    'carnivora_lanza': {'nombre': 'Espinas  PASIVA',
                        'texto': ['Cada golpe lanza espinas: 35% del daño', 'a hasta 2 enemigos cerca del golpeado.']},
    'carnivora_guadana': {'nombre': 'Cosecha  PASIVA',
                          'texto': ['Al matar un enemigo: +30% de daño por 5 s.']},
    'carnivora_martillo': {'nombre': 'Raíces  CLIC DERECHO',
                           'texto': ['Raíces atrapan a los enemigos a 4 bloques:', '100% de tu golpe y Lentitud IV por 3 s.',
                                     'Recarga: 10s']},
}

PLUGIN_YML = f"""name: AstralEspecialesTier
version: {VERSION}
main: astral.AstralEspecialesTier
api-version: '26.1.2'
softdepend: [AuraSkills]
commands:
  especialestier:
    description: Armas especiales por tier (estado, ver y apertura)
    permission: astral.especialestier.admin
permissions:
  astral.especialestier.admin:
    default: op
"""


def config():
    return {
        'publico': PUBLICO, 'probadores': PROBADORES,
        'armas': sorted(ARMAS),
        'tier_agua_espada': 3,   # disparo de agua de la Espada de las Mareas (bola con etiqueta astral.water_sword)
        'materiales': sorted({m.upper() for m in ARMAS.values()}),
        'dano': {t: v for t, v in sorted(DANO.items())},
        'mana_hechizo': {t: v for t, v in sorted(MANA_HECHIZO.items())},
        'mejora': list(MEJORA_DANO),
        'mordida': {'chance': .2, 'extra': .6},
        'tajo': {'vida': .35, 'extra': .4},
        'espinas': {'pct': .35, 'max': 2, 'radio': 3},
        'cosecha': {'extra': .3, 'segundos': 5},
        'raices': {'pct': 1.0, 'radio': 4, 'recarga': 10},
        'habilidades': HABILIDADES,
    }


def build(jdk, server):
    jdk, server = Path(jdk), Path(server)
    classes = ROOT / '.local' / 'especiales-tier-classes'
    classes.mkdir(parents=True, exist_ok=True)
    jars = [*(server / 'libraries').rglob('*.jar'), *(server / 'versions').rglob('*.jar')]
    javac = [str(jdk / ('java.exe' if os.name == 'nt' else 'java')), '-m', 'jdk.compiler/com.sun.tools.javac.Main']
    subprocess.run([*javac, '-encoding', 'UTF-8', '-source', '25', '-target', '25', '-nowarn', '-classpath',
                    os.pathsep.join(map(str, jars)), '-d', str(classes),
                    str(HERE / 'runtime' / 'AstralEspecialesTier.java')], check=True)
    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / 'AstralEspecialesTier.jar'
    with zipfile.ZipFile(dest, 'w', zipfile.ZIP_DEFLATED) as z:
        for p in sorted((classes / 'astral').glob('AstralEspecialesTier*.class')):
            z.writestr(zipfile.ZipInfo(p.relative_to(classes).as_posix(), STAMP), p.read_bytes())
        z.writestr(zipfile.ZipInfo('plugin.yml', STAMP), PLUGIN_YML)
        z.writestr(zipfile.ZipInfo('config.yml', STAMP), yaml.safe_dump(config(), allow_unicode=True, sort_keys=False))
    return dest


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--jdk', required=True)
    ap.add_argument('--server', default=str(ROOT / '.local' / 'testsrv'))
    a = ap.parse_args()
    print(build(a.jdk, a.server))
