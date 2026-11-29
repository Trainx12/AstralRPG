"""Ensayo local de la invocacion del Invocador (26/11, pedido del dueno). No toca el server remoto.

python tools/probar_invocacion_paper.py --java <bin JDK25> [--base .local/testsrv]

Paper local con el datapack, AuraSkills, MythicMobs + BetterModel, AstralClases y AstralProgression (+GriefPrevention):
InvocacionProbe comprueba que no sea invulnerable, vida/golpe nuevos, 3 golpes, enemigo mas cercano, 30 s y lore.

Para reproducir el bloqueo remoto del 29/11, incluir AstralDecor y los demas plugins reales
con --overlay y usar --probe datapack-src/test_runtime/InvocacionServidorProbe.java --observer.
Ver build/deploy/invocacion-29-11.md. Sin AstralDecor, el ensayo anterior no detectaba su regla de combate.
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import time
import uuid
import zipfile
import yaml
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORT = 25621
BOT_NAME = 'InvProbe'


def offline_uuid(name):
    h = bytearray(hashlib.md5(('OfflinePlayer:' + name).encode()).digest())
    h[6] = (h[6] & 0x0f) | 0x30
    h[8] = (h[8] & 0x3f) | 0x80
    return str(uuid.UUID(bytes=bytes(h)))


def run(java, base, pack=None, progression=None, reuse=False, work=None, overlay=None, probe=None, clases=None, observer=False):
    work = (work or ROOT / '.local/invocacion-probe').resolve()
    local = (ROOT / '.local').resolve()
    if work == local or not work.is_relative_to(local):
        raise ValueError('El ensayo debe estar en una subcarpeta propia de .local')
    marker = work / '.invocacion-probe'
    if work.exists() and not marker.exists() and work != ROOT / '.local/invocacion-probe':
        raise ValueError('Usar una carpeta nueva o creada por este ensayo')
    if work.exists() and not reuse:
        shutil.rmtree(work)
    srv = work / 'srv'
    srv.mkdir(parents=True, exist_ok=True)
    marker.touch()
    for name in ('libraries', 'versions', 'cache'):
        if not (srv / name).exists():
            shutil.copytree(base / name, srv / name, copy_function=shutil.copy2)
    shutil.copy2(base / 'paper.jar', srv / 'paper.jar')
    (srv / 'eula.txt').write_text('eula=true\n')
    (srv / 'server.properties').write_text(f'server-ip=127.0.0.1\nserver-port={PORT}\nonline-mode=false\nlevel-name=world\n'
                                           'level-type=minecraft:flat\ngenerate-structures=false\nmanagement-server-enabled=false\n'
                                           'view-distance=4\nsimulation-distance=4\nspawn-protection=0\n')
    (srv / 'spigot.yml').write_text('settings:\n  attribute:\n    maxHealth:\n      max: 1000000000\n    attackDamage:\n      max: 10000000\n')
    (srv / 'world/datapacks').mkdir(parents=True, exist_ok=True)
    shutil.copy2(pack or ROOT / 'build/AstralRPG-Items.zip', srv / 'world/datapacks/AstralRPG-Items.zip')
    plugins = srv / 'plugins'
    plugins.mkdir(exist_ok=True)
    for jar in ('mythicmobs.jar', 'bettermodel.jar', 'packetevents.jar', 'auraskills.jar', 'nightcore.jar', 'excellentenchants.jar'):
        shutil.copy2(base / 'plugins' / jar, plugins / jar)
    for name in ('ExcellentEnchants', 'nightcore'):
        if (base / 'plugins' / name).exists() and not (plugins / name).exists():
            shutil.copytree(base / 'plugins' / name, plugins / name)
    shutil.copy2(clases or ROOT / 'build/clases/AstralClases.jar', plugins / 'AstralClases.jar')
    shutil.copy2(progression or ROOT / 'build/runtime/AstralProgression.jar', plugins / 'AstralProgression.jar')
    shutil.copy2(ROOT / 'build/combat-28-11/AstralNudillos.jar', plugins / 'AstralNudillos.jar')
    shutil.copy2(ROOT / '.local/tanda5a/GriefPrevention.jar', plugins / 'GriefPrevention.jar')
    bm = plugins / 'BetterModel'
    (bm / 'models').mkdir(parents=True, exist_ok=True)
    for m in ('astral_invocacion', 'astral_fx_clases', 'astral_esq_guardian', 'astral_esq_arquero', 'astral_mapache'):
        shutil.copy2(ROOT / f'build/models/{m}.bbmodel', bm / f'models/{m}.bbmodel')
    (plugins / 'MythicMobs/Mobs').mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / 'build/clases/MythicMobs/astral_clases.yml', plugins / 'MythicMobs/Mobs/astral_clases.yml')
    # Definiciones y modelos reales del proyecto, sin instalar contenido de prueba en remoto.
    mobs = yaml.safe_load((ROOT / 'build/mythicmobs/mobs/tanda3b.yml').read_text(encoding='utf8'))
    normal = yaml.safe_load((ROOT / 'build/mythicmobs/mobs/astral.yml').read_text(encoding='utf8'))
    fixture = {k: mobs[k] for k in ('astral_esq_guardian', 'astral_esq_arquero')}
    fixture['astral_mapache'] = normal['astral_mapache']
    (plugins / 'MythicMobs/Mobs/enemigos.yml').write_text(yaml.safe_dump(fixture), encoding='utf8')
    skills = yaml.safe_load((ROOT / 'build/mythicmobs/skills/tanda3b.yml').read_text(encoding='utf8'))
    normal = yaml.safe_load((ROOT / 'build/mythicmobs/skills/astral.yml').read_text(encoding='utf8'))
    fixture = {k: skills[k] for k in ('AST_ESQ_MODELO_guardian', 'AST_ESQ_MODELO_arquero')}
    fixture['AST_MODEL_astral_mapache'] = normal['AST_MODEL_astral_mapache']
    (plugins / 'MythicMobs/Skills').mkdir(exist_ok=True)
    (plugins / 'MythicMobs/Skills/enemigos.yml').write_text(yaml.safe_dump(fixture), encoding='utf8')
    if overlay:
        shutil.copytree(overlay, plugins, dirs_exist_ok=True)
    deps = [*srv.joinpath('libraries').rglob('*.jar'), *plugins.glob('*.jar')]
    subprocess.run([str(java / 'java'), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-encoding', 'UTF-8', '-nowarn', '-classpath',
                    os.pathsep.join(map(str, deps)), '-d', str(work), str(probe or ROOT / 'datapack-src/test_runtime/InvocacionProbe.java')],
                   check=True)
    probe_name = probe.stem if probe else 'InvocacionProbe'
    with zipfile.ZipFile(plugins / 'InvocacionProbe.jar', 'w') as z:
        for f in (work / 'astraltest').glob(probe_name + '*.class'):
            z.write(f, 'astraltest/' + f.name)
        z.writestr('plugin.yml', f"name: InvocacionProbe\nversion: 1\nmain: astraltest.{probe_name}\napi-version: '26.1.2'\n"
                                 "depend: [AuraSkills, AstralClases, AstralProgression]\n")
    (work / 'bot.js').write_text((BOT + (OBSERVER if observer else '')).replace('__PORT__', str(PORT)).replace('__NAME__', BOT_NAME)
                                 .replace('__NM__', (ROOT / '.local/asw-test/node_modules').as_posix()))
    log = work / 'paper.log'
    bot = None
    with log.open('w', encoding='utf8') as out:
        proc = subprocess.Popen([str(java / 'java'), '-Dterminal.jline=false', '-Dterminal.ansi=false', '-Xmx4G', '-jar', 'paper.jar', '--nogui'], cwd=srv, stdin=subprocess.PIPE,
                                stdout=out, stderr=subprocess.STDOUT)
        t0 = time.time()
        while proc.poll() is None and time.time() - t0 < 900:
            time.sleep(2)
            text = log.read_text(encoding='utf8', errors='replace')
            if bot is None and 'Done (' in text:
                time.sleep(5)
                bot = subprocess.Popen(['node', str(work / 'bot.js')], cwd=ROOT / '.local/asw-test',
                                       stdout=(work / 'bot.log').open('w'), stderr=subprocess.STDOUT)
        if proc.poll() is None:
            proc.kill()
    if bot and bot.poll() is None:
        bot.kill()
    text = log.read_text(encoding='utf8', errors='replace')
    print('\n'.join(l[-260:] for l in text.splitlines() if 'INV ' in l or 'Exception' in l or
                    (('AstralClases' in l or 'AstralProgression' in l) and ('rror' in l or 'arn' in l))))
    res = [l for l in text.splitlines() if 'INV RESULT' in l]
    if not res or 'failures=0' not in res[0]:
        raise SystemExit('fallo: ' + str(log))


BOT = """
const mc = require('__NM__/minecraft-protocol');
const client = mc.createClient({host: '127.0.0.1', port: __PORT__, username: '__NAME__', auth: 'offline', version: '26.1.2'});
client.on('error', e => console.log('ERR', e.message));
client.on('login', () => console.log('LOGIN'));
client.on('position', p => { client.write('teleport_confirm', {teleportId: p.teleportId}); });
client.on('end', r => { console.log('END', r); process.exit(0); });
setTimeout(() => process.exit(0), 300000);
"""

OBSERVER = """
const friend = mc.createClient({host: '127.0.0.1', port: __PORT__, username: 'InvFriend', auth: 'offline', version: '26.1.2'});
friend.on('error', e => console.log('FRIEND ERR', e.message));
friend.on('position', p => friend.write('teleport_confirm', {teleportId: p.teleportId}));
"""


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument('--java', type=Path, required=True, help='carpeta bin del JDK 25')
    a.add_argument('--base', type=Path, default=ROOT / '.local/testsrv')
    a.add_argument('--pack', type=Path)
    a.add_argument('--progression', type=Path)
    a.add_argument('--reuse', action='store_true', help='Reusar exclusivamente el servidor de ensayo local')
    a.add_argument('--work', type=Path, help='Directorio exclusivo del ensayo local')
    a.add_argument('--overlay', type=Path, help='Plugins/configs adicionales copiados solo al ensayo')
    a.add_argument('--probe', type=Path, help='Variante de InvocacionProbe.java para el ensayo')
    a.add_argument('--clases', type=Path, help='JAR de clases a comparar')
    a.add_argument('--observer', action='store_true', help='Conectar tambien InvFriend para verificar protecciones de otros jugadores')
    args = a.parse_args()
    run(args.java.resolve(), args.base.resolve(), args.pack, args.progression, args.reuse,
        args.work, args.overlay, args.probe, args.clases, args.observer)
