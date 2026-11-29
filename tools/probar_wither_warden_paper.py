"""Prueba local en Paper: Wither y Warden toman el tier del jugador cercano y muestran [T#] (zz-AstralRPG-WitherWarden).

Uso: python tools/probar_wither_warden_paper.py --java <java25> --source .local/testsrv
"""
import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(java, source, work, port):
    sys.path.insert(0, str(ROOT / 'datapack-src'))
    from escala import VIDA_REF
    server = work / 'paper'
    if server.exists():
        shutil.rmtree(server / 'world', ignore_errors=True)
    server.mkdir(parents=True, exist_ok=True)
    for name in ('libraries', 'versions', 'cache'):
        if not (server / name).exists():
            shutil.copytree(source / name, server / name)
    shutil.copy2(source / 'paper.jar', server / 'paper.jar')
    packs = server / 'world/datapacks'
    packs.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / '.local/wither-warden-generated.zip', packs / 'AstralRPG-Items.zip')
    shutil.copy2(ROOT / 'build/wither-warden-28-11/zz-AstralRPG-WitherWarden.zip', packs / 'zz-AstralRPG-WitherWarden.zip')
    (server / 'eula.txt').write_text('eula=true\n')
    (server / 'server.properties').write_text(
        'online-mode=false\nserver-ip=127.0.0.1\nserver-port=' + str(port) + '\nlevel-name=world\nlevel-type=minecraft:flat\n'
        'generator-settings={"layers":[{"block":"minecraft:bedrock","height":1}],"biome":"minecraft:plains"}\n'
        'view-distance=2\nsimulation-distance=2\nmanagement-server-enabled=false\ndifficulty=easy\n')
    (server / 'spigot.yml').write_text('settings:\n  attribute:\n    maxHealth:\n      max: 1000000000000\n'
                                       '    attackDamage:\n      max: 1000000000000\n')
    bot = work / 'bot.cjs'
    bot.write_text("const mc=require(" + repr(str(ROOT / '.local/asw-test/node_modules/minecraft-protocol').replace('\\', '/'))
                   + "); const c=mc.createClient({host:'127.0.0.1',port:" + str(port)
                   + ",username:'ByTrainx',auth:'offline',version:'26.1.2'}); c.on('error',console.error);", encoding='utf8')
    log = work / 'paper.log'

    def read():
        return log.read_text(encoding='utf8', errors='replace')

    def wait_for(marker, attempts=180):
        for _ in range(attempts):
            if marker in read():
                return
            if proc.poll() is not None:
                raise RuntimeError(read()[-3000:])
            time.sleep(1)
        raise TimeoutError(marker)

    with log.open('w', encoding='utf8') as out:
        proc = subprocess.Popen([str(java), '-Xms512M', '-Xmx4G', '-jar', 'paper.jar', '--nogui'], cwd=server,
                                stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT, text=True)
        client = None

        def command(c):
            proc.stdin.write(c + '\n')
            proc.stdin.flush()
        try:
            wait_for('For help, type')
            command('datapack enable "file/zz-AstralRPG-WitherWarden.zip" last')
            command('datapack list enabled')
            time.sleep(3)
            client = subprocess.Popen(['node', str(bot)], stdout=out, stderr=subprocess.STDOUT)
            wait_for('ByTrainx joined the game')
            command('gamemode survival ByTrainx')
            command('effect give ByTrainx minecraft:resistance infinite 255 true')
            command('tp ByTrainx 0 10 0')
            time.sleep(3)
            # 1) privado (por defecto) con ByTrainx cerca, arma T5 -> Wither T5
            command('item replace entity ByTrainx weapon.mainhand with minecraft:diamond_sword[minecraft:custom_data={astral:{type:"weapon",tier:5}}]')
            time.sleep(2)
            command('summon minecraft:wither 6 3 0 {Tags:["wwprobe"],NoAI:1b}')
            command('summon minecraft:warden -6 3 0 {Tags:["wwprobe2"],NoAI:1b}')
            time.sleep(3)
            for tag, name in (('wwprobe', 'WITHER'), ('wwprobe2', 'WARDEN')):
                command(f'execute as @e[tag={tag},limit=1] if score @s astral.mt matches 5 if entity @s[tag=astral.jm5] run say {name} TIER PASS')
                command(f'execute store result score #ww astral.tmp run attribute @e[tag={tag},limit=1] minecraft:max_health base get 0.0001')
                command(f'execute if score #ww astral.tmp matches {int(25 * VIDA_REF[5] * 0.0001)} run say {name} HEALTH PASS')
                command(f'data get entity @e[tag={tag},limit=1] CustomName')
            # 2) apagado -> Wither como Minecraft
            command('function astral:jvan/apagar')
            command('summon minecraft:wither 0 3 8 {Tags:["wwprobe3"],NoAI:1b}')
            time.sleep(3)
            command('execute as @e[tag=wwprobe3,limit=1] unless score @s astral.mt matches 1.. unless data entity @s CustomName run say OFF PASS')
            time.sleep(2)
            content = read()
            for m in ('WITHER TIER PASS', 'WITHER HEALTH PASS', 'WARDEN TIER PASS', 'WARDEN HEALTH PASS', 'OFF PASS'):
                print(m, 'OK' if m in content else 'FALTA')
            for line in content.splitlines():
                if 'has the following entity data' in line or 'Unknown' in line or 'rror' in line:
                    print(line[-300:])
        finally:
            if client:
                client.terminate()
            if proc.poll() is None:
                command('stop')
                proc.wait(timeout=60)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--java', type=Path, required=True)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--work', type=Path, default=ROOT / '.local/wither-warden-paper')
    p.add_argument('--port', type=int, default=25641)
    a = p.parse_args()
    run(a.java.resolve(), a.source.resolve(), a.work.resolve(), a.port)
