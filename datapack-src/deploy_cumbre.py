"""Arma el override de Cumbre despues de build.py; conserva los complementos anteriores."""
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/cumbre-02-12/zzzzzzz-AstralRPG-Cumbre.zip'


def generate():
    with zipfile.ZipFile(ROOT / 'build/AstralRPG-Items.zip') as src:
        roll = 'data/astral/function/mob/roll.mcfunction'
        body = src.read(roll)
        # RenacerMazmorras es el ultimo override conocido de roll. No perder cambios
        # suyos ni agregar diferencias que no pertenezcan a esta correccion.
        previous = ROOT / 'build/renacer-mazmorras/zzzzzz-AstralRPG-RenacerMazmorras.zip'
        with zipfile.ZipFile(previous) as old:
            stripped = b'\n'.join(line for line in body.split(b'\n') if b'minecraft:spawn_reinforcements ' not in line)
            if stripped != old.read(roll):
                raise ValueError('mob/roll cambio fuera del arreglo: revisar el complemento RenacerMazmorras')
        entries = {roll: body, 'pack.mcmeta': src.read('pack.mcmeta')}
        for name in src.namelist():
            if name.startswith('data/astral/function/tanda2/') and name.endswith('/tick.mcfunction'):
                text = src.read(name)
                if b'nbt=!{BukkitValues:{}}' in text:
                    entries[name] = text
        if len(entries) != 11:
            raise ValueError('Se esperaban mob/roll y nueve salas de oleadas')
        OUT.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as dst:
            for name, text in sorted(entries.items()):
                dst.writestr(zipfile.ZipInfo(name, (2026, 12, 2, 0, 0, 0)), text)
    print(OUT)
    return OUT


if __name__ == '__main__':
    generate()
