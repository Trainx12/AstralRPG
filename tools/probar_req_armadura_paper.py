"""Prueba local del datapack ReqArmadura: una bota vieja (Defensa 6 + Combate 4) queda solo con Combate 4.

Usa un soporte de armadura (sin jugador): prueba predicado, ruta equipment.*, storage y copy_custom_data.
python tools/probar_req_armadura_paper.py --java <java25> --source .local/testsrv
"""
import argparse
from pathlib import Path
import shutil
import subprocess
import re
import time

ROOT = Path(__file__).resolve().parents[1]
VIEJA = ('minecraft:chainmail_boots[minecraft:custom_data={astral:{id:"berserker_1_boots",v:32,gema:"x"},'
         'PublicBukkitValues:{"auraskills:armor_requirements":{"auraskills:defense":6,"auraskills:fighting":4}}}]')
SOLO_DEF = ('minecraft:leather_leggings[minecraft:custom_data={astral:{id:"mago_1_leggings"},'
            'PublicBukkitValues:{"auraskills:armor_requirements":{"auraskills:defense":6}}}]')
NUEVA = ('minecraft:chainmail_helmet[minecraft:custom_data={astral:{id:"berserker_1_helmet"},'
         'PublicBukkitValues:{"auraskills:armor_requirements":{"auraskills:fighting":4}}}]')


def run(java, source, work):
    server = work / 'paper'
    if server.exists():
        shutil.rmtree(server)
    server.mkdir(parents=True)
    for name in ('libraries', 'versions'):
        shutil.copytree(source / name, server / name)
    shutil.copy2(source / 'paper.jar', server / 'paper.jar')
    dp = server / 'world/datapacks'
    dp.mkdir(parents=True)
    shutil.copy2(ROOT / 'build/req-armadura/zzzz-AstralRPG-ReqArmadura.zip', dp)
    (server / 'eula.txt').write_text('eula=true\n')
    (server / 'server.properties').write_text(
        'online-mode=false\nserver-ip=127.0.0.1\nserver-port=25641\nlevel-name=world\nlevel-type=minecraft:flat\n'
        'generator-settings={"layers":[{"block":"minecraft:bedrock","height":1}],"biome":"minecraft:plains"}\n'
        'spawn-protection=0\nview-distance=2\nsimulation-distance=2\nmanagement-server-enabled=false\n')
    log = work / 'paper.log'
    with log.open('w', encoding='utf8') as out:
        proc = subprocess.Popen([str(java), '-Xmx1G', '-jar', 'paper.jar', '--nogui'], cwd=server,
                                stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT, text=True)

        def cmd(c):
            proc.stdin.write(c + '\n'); proc.stdin.flush()
        try:
            for _ in range(240):
                if 'For help, type' in log.read_text(encoding='utf8', errors='replace'):
                    break
                time.sleep(1)
            else:
                raise TimeoutError(str(log))
            cmd('datapack list enabled')
            cmd('forceload add 0 0')
            cmd('summon armor_stand 0 -60 0 {Tags:["rq"],NoGravity:1b}')
            time.sleep(1)
            cmd(f'minecraft:item replace entity @e[tag=rq,limit=1] armor.feet with {VIEJA}')
            cmd(f'minecraft:item replace entity @e[tag=rq,limit=1] armor.legs with {SOLO_DEF}')
            cmd(f'minecraft:item replace entity @e[tag=rq,limit=1] armor.head with {NUEVA}')
            time.sleep(1)
            cmd('execute as @e[tag=rq,limit=1] run function astral_reqfix:check')
            time.sleep(1)
            cmd('data get entity @e[tag=rq,limit=1] equipment.feet.components."minecraft:custom_data"')
            cmd('data get entity @e[tag=rq,limit=1] equipment.legs.components."minecraft:custom_data"')
            cmd('data get entity @e[tag=rq,limit=1] equipment.head.components."minecraft:custom_data"')
            time.sleep(3)
        finally:
            if proc.poll() is None:
                cmd('stop'); proc.wait(timeout=90)
    text = re.sub(r'\[[0-9;]*m', '', log.read_text(encoding='utf8', errors='replace'))
    lines = [l for l in text.splitlines() if 'custom_data' in l or 'ERROR' in l or 'reqfix' in l.lower()
             or 'Unknown' in l or 'nknown' in l]
    print('\n'.join(lines))
    datos = [l for l in text.splitlines() if 'has the following entity data' in l]
    assert len(datos) == 3, 'faltan respuestas'
    feet, legs, head = datos
    assert 'defense' not in feet and '"auraskills:fighting": 4' in feet and 'gema: "x"' in feet, feet
    assert 'defense' not in legs and '"auraskills:armor_requirements": {}' in legs, legs
    assert '"auraskills:fighting": 4' in head, head
    print('REQ ARMADURA OK')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--java', type=Path, required=True)
    p.add_argument('--source', type=Path, default=ROOT / '.local/testsrv')
    p.add_argument('--work', type=Path, default=ROOT / '.local/req-armadura-paper')
    a = p.parse_args()
    run(a.java.resolve(), a.source.resolve(), a.work.resolve())
