"""Retira la publicación de acertijos E8 y genera limpieza acotada, sin reemplazar mapas."""
from pathlib import Path
import json
import re
from retiro_secretos_terreno import git_file

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/mazmods'


def cleanup():
    """Sólo piezas identificables; nunca excava pisos ni restaura terreno supuesto."""
    manifest = json.loads(git_file('0b49d46e', 'datapack-src/pack-source/arte_sistemas/manifiesto.json'))
    lines = ['# Ejecutar sin partidas, después del reinicio con AstralMazmods 1.0.2.',
             '# Respaldar mundos afectados. No ejecutar los antiguos *_comandos.txt de colocación.',
             '# Condicional: sólo retira piezas que todavía coinciden con la exportación.',
             '# Se conservan pisos y mampostería: no existe diario del terreno anterior.']
    for dungeon in manifest['mazmorras']['mazmorras_reales']:
        raw = git_file('0b49d46e', dungeon['ruta_comandos'])
        commands = []
        for line in raw.splitlines():
            match = re.search(r'run setblock (-?\d+ -?\d+ -?\d+) (minecraft:[^ ]+)', line)
            if not match:
                continue
            xyz, block = match.groups()
            material = block.split('[', 1)[0]
            if not any(token in material for token in ('chest', 'lever', 'button', 'pressure_plate', 'sign')):
                continue
            commands.append((xyz, material))
        for world in dungeon['copias']:
            for xyz, material in dict.fromkeys(commands):
                x, _, z = xyz.split()
                lines += [f'execute in minecraft:{world} run forceload add {x} {z}',
                          f'execute in minecraft:{world} if block {xyz} {material} run setblock {xyz} minecraft:air',
                          f'execute in minecraft:{world} run forceload remove {x} {z}']
    # Tags exclusivos de pistas antiguas; no alcanza páginas ni ruinas de AstralLore.
    for world, tag, x, z in [('forja', 'astral.acertijo.forja', 1530, 1910),
                              ('exp_santuario', 'astral.acertijo.santuario', 33, -40),
                              ('oceano', 'astral.acertijo.oceano', -3, 11)]:
        lines += [f'execute in minecraft:{world} run forceload add {x} {z}',
                  f'execute in minecraft:{world} positioned {x} 64 {z} run kill @e[type=minecraft:text_display,tag={tag},distance=0..]',
                  f'execute in minecraft:{world} run forceload remove {x} {z}']
    return '\n'.join(lines) + '\n'


def generate():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'retirar-secretos.txt').write_text(cleanup(), encoding='utf8')
    commands = [f'rg flag -w world ruina_{rid} use allow' for rid in
                ('cripta', 'observatorio', 'santuario_brasas', 'pozo_mareas', 'jardin_eco', 'umbral_vacio')]
    (OUT / 'ruinas-worldguard.txt').write_text('\n'.join(commands) + '\n', encoding='utf8')


if __name__ == '__main__':
    generate()
