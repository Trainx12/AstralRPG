"""08/12: un jugador con astral.pet.new (mascotas nuevas) tiene que recibir dano. Solo local.

AstralProgression 1.9.1 tomaba al jugador por mascota (etiqueta que empieza con astral.pet.), cancelaba todo su dano
y lo dejaba invulnerable. Uso: --jar <AstralProgression.jar> --expect pass|fail.
"""
import argparse
from pathlib import Path
import shutil
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]


def run(java, source, jar, work, port, expect):
    if work.exists():
        shutil.rmtree(work)
    server = work / 'paper'
    server.mkdir(parents=True)
    for name in ('libraries', 'versions', 'cache'):
        shutil.copytree(source / name, server / name)
    shutil.copy2(source / 'paper.jar', server / 'paper.jar')
    plugins = server / 'plugins'
    plugins.mkdir()
    for name, path in [('mythicmobs.jar', ROOT / '.local/asw-native/server/plugins/mythicmobs.jar'),
                       ('auraskills.jar', ROOT / '.local/asw-native/server/plugins/auraskills.jar'),
                       ('GriefPrevention.jar', ROOT / '.local/tanda5a/GriefPrevention.jar'),
                       ('AstralProgression.jar', jar)]:
        shutil.copy2(path, plugins / name)
    (server / 'eula.txt').write_text('eula=true\n')
    (server / 'server.properties').write_text(
        'online-mode=false\nserver-ip=127.0.0.1\nserver-port=' + str(port) + '\nlevel-name=world\n'
        'level-type=minecraft:flat\ndifficulty=normal\nview-distance=2\nsimulation-distance=2\n'
        'management-server-enabled=false\n')
    bot = work / 'bot.cjs'
    bot.write_text("const mc=require(" + repr(str(ROOT / '.local/asw-test/node_modules/minecraft-protocol').replace('\\', '/'))
                   + "); const c=mc.createClient({host:'127.0.0.1',port:" + str(port)
                   + ",username:'PetProbe',auth:'offline',version:'26.1.2'}); c.on('error',console.error);",
                   encoding='utf8')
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

    with log.open('w', encoding='utf8') as out:
        proc = subprocess.Popen([str(java), '-Xms512M', '-Xmx2G', '-jar', 'paper.jar', '--nogui'], cwd=server,
                                stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT, text=True)
        client = None

        def command(c):
            proc.stdin.write(c + '\n')
            proc.stdin.flush()
        try:
            wait_for('For help, type')
            client = subprocess.Popen(['node', str(bot)], stdout=out, stderr=subprocess.STDOUT)
            wait_for('PetProbe joined the game')
            time.sleep(3)
            command('gamemode survival PetProbe')
            command('tag PetProbe add astral.pet.new')
            command('execute at PetProbe run summon minecraft:zombie ~3 ~ ~ {Tags:["petprobe"],NoAI:1b}')
            time.sleep(1)
            for _ in range(3):
                command('damage PetProbe 4 minecraft:mob_attack by @e[tag=petprobe,limit=1]')
                time.sleep(1)
            command('execute store result score #hp petprobe run data get entity PetProbe Health')
            command('scoreboard objectives add petprobe dummy')
            command('execute store result score #hp petprobe run data get entity PetProbe Health')
            command('execute if score #hp petprobe matches ..19 run say PETPROBE RECIBE DANO')
            command('execute if score #hp petprobe matches 20.. run say PETPROBE SIN DANO')
            command('execute if data entity PetProbe {Invulnerable:1b} run say PETPROBE INVULNERABLE')
            command('data get entity PetProbe Health')
            wait_for('PETPROBE ', 30)
            time.sleep(2)
            content = read()
        finally:
            if client:
                client.terminate()
            if proc.poll() is None:
                command('stop')
                proc.wait(timeout=90)
    ok = 'PETPROBE RECIBE DANO' in content and 'PETPROBE INVULNERABLE' not in content
    print('jugador recibe dano' if ok else 'jugador SIN dano / invulnerable')
    if ok != (expect == 'pass'):
        raise SystemExit('Resultado inesperado: se esperaba ' + expect)
    print('OK (' + expect + ')')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--java', type=Path, required=True)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--jar', type=Path, required=True)
    p.add_argument('--expect', choices=('pass', 'fail'), default='pass')
    p.add_argument('--work', type=Path, default=ROOT / '.local/petprobe-paper')
    p.add_argument('--port', type=int, default=25651)
    a = p.parse_args()
    run(a.java.resolve(), a.source.resolve(), a.jar.resolve(), a.work.resolve(), a.port, a.expect)
