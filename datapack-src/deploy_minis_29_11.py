"""Entrega aislada 29/11: mini copias del afijo Invocador de los jefes (mobs/mythic.py MINIS, build.py mob/mini).

Datapack chico zz-AstralRPG-Minis.zip con mob/mini + objetivo astral.mini, para no pisar el datapack del server
(tiene cambios que el build local no). Usa mob/tN, mob/nombre y player/lvl que ya estan en el server.
Los yml de MythicMobs del server son PRIVADOS: se parchean con .local/deploy-minis-29-11/patch.py.
Uso: python build.py && python deploy_minis_29_11.py  -> build/minis-29-11/
"""
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'build/AstralRPG-Items'
OUT = ROOT / 'build/minis-29-11'
NOMBRE = 'zz-AstralRPG-Minis.zip'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT / NOMBRE, 'w', zipfile.ZIP_DEFLATED) as z:
        meta = json.loads((SRC / 'pack.mcmeta').read_text(encoding='utf8'))
        meta['pack']['description'] = 'AstralRPG: mini copias del Invocador (29/11)'
        z.writestr('pack.mcmeta', json.dumps(meta, ensure_ascii=False))
        z.writestr('data/minecraft/tags/function/load.json', json.dumps({'values': ['astral:minis/load']}))
        z.writestr('data/astral/function/minis/load.mcfunction',
                   'scoreboard objectives add astral.mini dummy\n'
                   # 29/11: abierto por el dueno; hasta el reinicio quedo oculto (faltaba mob/mini en el server).
                   # Una sola vez: despues #pub se puede cerrar a mano y no se vuelve a abrir solo.
                   'execute unless score #abierto astral.mini matches 1 run scoreboard players set #pub astral.mini 1\n'
                   'scoreboard players set #abierto astral.mini 1\n')
        path = 'data/astral/function/mob/mini.mcfunction'
        z.writestr(path, (SRC / path).read_text(encoding='utf8'))
    print(OUT / NOMBRE)


if __name__ == '__main__':
    main()
