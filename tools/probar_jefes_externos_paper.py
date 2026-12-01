"""Prueba local en Paper: jefes de Incendium/Stellarity con tier (build.py jext/* + astral_jefes_externos.sk).

Imita los jefes (blaze in.hovering_inferno 700 de vida y armadura 20; allay + shulker stellarity.shulking.body)
con ByTrainx cerca y arma T5: deben quedar T5 con su vida original, sin armadura, y un golpe de 65.625 debe sacar
65.625 x 700 / jefe_vida(T5) = 7. El remate (1e9 con astral.nohit) no les hace nada. Apagado: quedan como vienen.

Uso: python tools/probar_jefes_externos_paper.py --java <java25> --source .local/testsrv --skript .local/balance-mobs-paper/paper/plugins/skript.jar
"""
import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(java, source, skript, work, port):
    sys.path.insert(0, str(ROOT / 'datapack-src'))
    from escala import VIDA_REF
    server = work / 'paper'
    shutil.rmtree(server / 'world', ignore_errors=True)
    shutil.rmtree(server / 'plugins/Skript/scripts', ignore_errors=True)
    server.mkdir(parents=True, exist_ok=True)
    for name in ('libraries', 'versions', 'cache'):
        if not (server / name).exists():
            shutil.copytree(source / name, server / name)
    shutil.copy2(source / 'paper.jar', server / 'paper.jar')
    (server / 'plugins/Skript/scripts').mkdir(parents=True, exist_ok=True)
    shutil.copy2(skript, server / 'plugins/skript.jar')
    shutil.copy2(ROOT / 'build/gameplay/astral_jefes_externos.sk', server / 'plugins/Skript/scripts/astral_jefes_externos.sk')
    packs = server / 'world/datapacks'
    packs.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / 'build/AstralRPG-Items.zip', packs / 'AstralRPG-Items.zip')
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

    def wait_for(marker, attempts=240):
        for _ in range(attempts):
            if marker in read():
                return
            if proc.poll() is not None:
                raise RuntimeError(read()[-3000:])
            time.sleep(1)
        raise TimeoutError(marker)

    golpe = 65625
    esperado = golpe * 700 / (25 * VIDA_REF[5])   # 7
    with log.open('w', encoding='utf8') as out:
        proc = subprocess.Popen([str(java), '-Xms512M', '-Xmx4G', '-jar', 'paper.jar', '--nogui'], cwd=server,
                                stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT, text=True)
        client = None

        def command(c):
            proc.stdin.write(c + '\n')
            proc.stdin.flush()
        try:
            wait_for('For help, type')
            time.sleep(3)
            client = subprocess.Popen(['node', str(bot)], stdout=out, stderr=subprocess.STDOUT)
            wait_for('ByTrainx joined the game')
            command('gamemode survival ByTrainx')
            command('effect give ByTrainx minecraft:resistance infinite 255 true')
            command('tp ByTrainx 0 10 0')
            command('item replace entity ByTrainx weapon.mainhand with minecraft:diamond_sword[minecraft:custom_data={astral:{type:"weapon",tier:5}}]')
            time.sleep(3)
            command('summon minecraft:blaze 5 3 0 {NoAI:1b,Tags:["in.hovering_inferno","in.checked","jxp"],'
                    'attributes:[{id:"minecraft:max_health",base:700d},{id:"minecraft:armor",base:20d},{id:"minecraft:armor_toughness",base:12d}],'
                    'Health:700f,CustomName:{text:"Hovering Inferno"}}')
            command('summon minecraft:allay -5 3 0 {NoAI:1b,Invulnerable:1b,Tags:["stellarity.shulking","kohara.boss","jxa"],'
                    'Passengers:[{id:"minecraft:shulker",NoAI:1b,Tags:["stellarity.shulking.body","kohara.boss","jxs"],'
                    'attributes:[{id:"minecraft:max_health",base:500d}],Health:500f}]}')
            time.sleep(4)
            command('execute as @e[tag=jxp,limit=1] if entity @s[tag=astral.jx,tag=astral.jm5] if score @s astral.mt matches 5 run say INFERNO TIER PASS')
            command('execute store result score #a astral.tmp run attribute @e[tag=jxp,limit=1] minecraft:max_health get 1')
            command('execute if score #a astral.tmp matches 700 run say INFERNO VIDA MAX PASS')
            command('execute store result score #a astral.tmp run data get entity @e[tag=jxp,limit=1] Health 1')
            command('execute if score #a astral.tmp matches 700 run say INFERNO VIDA LLENA PASS')
            command('execute store result score #a astral.tmp run attribute @e[tag=jxp,limit=1] minecraft:armor get 1')
            command('execute if score #a astral.tmp matches 0 run say INFERNO ARMADURA PASS')
            command('execute as @e[tag=jxs,limit=1] if entity @s[tag=astral.jx,tag=astral.jm5] run say SHULKING TIER PASS')
            command('execute as @e[tag=jxa,limit=1] if entity @s[tag=astral.jm5] run say SHULKING ALLAY PASS')
            command('data get entity @e[tag=jxp,limit=1] CustomName')
            command('data get entity @e[tag=jxs,limit=1] CustomName')
            command(f'damage @e[tag=jxp,limit=1] {golpe} minecraft:player_attack by ByTrainx')
            time.sleep(1)
            command('execute store result score #a astral.tmp run data get entity @e[tag=jxp,limit=1] Health 100')
            lo, hi = int((700 - esperado - 0.5) * 100), int((700 - esperado + 0.5) * 100)
            command(f'execute if score #a astral.tmp matches {lo}..{hi} run say GOLPE ACHICADO PASS')
            command('data get entity @e[tag=jxp,limit=1] Health')
            time.sleep(1)
            command('tag @e[tag=jxp] add astral.nohit')
            command('damage @e[tag=jxp,limit=1] 1000000000 minecraft:generic')
            command('tag @e[tag=jxp] remove astral.nohit')
            time.sleep(1)
            command(f'execute as @e[tag=jxp,limit=1] store result score #a astral.tmp run data get entity @s Health 100')
            command(f'execute if score #a astral.tmp matches {lo}..{hi} run say REMATE PASS')
            # apagado
            command('function astral:jext/apagar')
            command('summon minecraft:blaze 0 3 6 {NoAI:1b,Tags:["in.hovering_inferno","in.checked","jxoff"],'
                    'attributes:[{id:"minecraft:max_health",base:700d}],Health:700f}')
            time.sleep(4)
            command('execute as @e[tag=jxoff,limit=1] unless entity @s[tag=astral.jx] run say OFF PASS')
            time.sleep(2)
            content = read()
            ok = True
            for m in ('INFERNO TIER PASS', 'INFERNO VIDA MAX PASS', 'INFERNO VIDA LLENA PASS', 'INFERNO ARMADURA PASS',
                      'SHULKING TIER PASS', 'SHULKING ALLAY PASS', 'GOLPE ACHICADO PASS', 'REMATE PASS', 'OFF PASS'):
                hit = m in content
                ok &= hit
                print(m, 'OK' if hit else 'FALTA')
            for line in content.splitlines():
                if 'has the following entity data' in line or 'Unknown' in line or 'rror' in line or 'jefes_externos' in line:
                    print(line[-300:])
            return ok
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
    p.add_argument('--skript', type=Path, required=True)
    p.add_argument('--work', type=Path, default=ROOT / '.local/jefes-externos-paper')
    p.add_argument('--port', type=int, default=25643)
    a = p.parse_args()
    sys.exit(0 if run(a.java.resolve(), a.source.resolve(), a.skript.resolve(), a.work.resolve(), a.port) else 1)
