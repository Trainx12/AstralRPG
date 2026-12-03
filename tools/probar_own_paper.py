"""Perfil local de packs propios a partir de copias descargadas. Nunca conecta al panel."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'datapack-src'))


def sources():
    """Orden observado en q1-1796229418.log; solo recursos propios."""
    base = ROOT / '.local/lag-02-12'
    paths = [base / 'antes-AstralRPG-Items.zip']
    paths += list((base / 'srv').glob('AstralRPG-Bosque*.zip'))
    paths += list((ROOT / '.local/lag-02-12-parte4/verif').glob('*AstralStellarity*.zip'))
    for name in ['AstralRPG-Autoventa', 'z-AstralRPG-TierSoporte', 'zz-AstralRPG-BalanceMobs',
                 'zz-AstralRPG-WitherWarden', 'AstralRPG-NavePremios', 'AstralRPG-KitNovedades',
                 'zz-AstralRPG-Minis', 'zz-AstralRPG-Desgaste', 'zz-AstralRPG-ForjarTodo']:
        matches = list((base / 'srv').glob(name + '-*.zip'))
        if len(matches) != 1:
            raise ValueError((name, matches))
        paths += matches
    paths += [ROOT / '.local/jext-01-12/chk-1796096674.zip']
    paths += list((base / 'srv').glob('zz-AstralRPG-Encuentros-*.zip'))
    paths += list((base / 'srv').glob('zzz-AstralRPG-DefensaNivel-*.zip'))
    paths += list((ROOT / '.local/lag-02-12-arreglo/verif').glob('*-zzzz-AstralRPG-Lag.zip'))
    paths += [ROOT / '.local/lag-02-12-tarde/servidor-Copias.zip']
    return paths


def snapshot():
    files, origin = {}, {}
    for path in sources():
        with zipfile.ZipFile(path) as z:
            for name in z.namelist():
                if name.endswith('/'):
                    continue
                if name.startswith('data/minecraft/tags/function/') and name in files:
                    tag = json.loads(z.read(name))
                    if not tag.get('replace'):
                        tag['values'] = list(dict.fromkeys(json.loads(files[name])['values'] + tag['values']))
                    files[name] = json.dumps(tag).encode()
                else:
                    files[name] = z.read(name)
                origin[name] = path.relative_to(ROOT).as_posix()
    return files, origin


def run(java):
    files, origin = snapshot()
    work = ROOT / '.local' / ('own-paper-' + str(time.time_ns()))
    server = work / 'paper'
    server.mkdir(parents=True)
    base = ROOT / '.local/testsrv'
    for name in ('libraries', 'versions', 'cache'):
        shutil.copytree(base / name, server / name)
    shutil.copy2(base / 'paper.jar', server / 'paper.jar')
    # Archivo privado auditable: fuentes, hashes y schedules, sin publicar los packs base.
    inventory = {'sources': [{'path': p.relative_to(ROOT).as_posix(), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in sources()],
                 'entrypoints': {n: b.decode() for n, b in files.items() if n.endswith('/tick.json') or n.endswith('/load.json')},
                 'schedules': {n: re.findall(r'schedule function ([\w:/.-]+) (\d+[tsd])', b.decode()) for n, b in files.items()
                               if n.endswith('.mcfunction') and b'schedule function' in b}}
    (work / 'inventory.json').write_text(json.dumps(inventory, indent=2), encoding='utf8')
    # Separar funciones antes/despues en namespaces de ensayo; retirar schedules de
    # las copias para medir llamadas completas sin crear relojes duplicados.
    patched = dict(files)
    from own_performance import optimize
    optimize(patched)
    candidates = ['tick', 'loop/t5', 'loop/t10', 'loop/t20', 'player/def', 'player/hp',
                  'upgrade/check', 'player/lvl', 'set/check', 'oficios/check', 'elite/fx',
                  'quest/tick', 'tanda2/tick', 'tanda2/ui_tick', 'mob/vida', 'jext/loop',
                  'tanda4b/asura/tick', 'mine/endstone']
    candidates += [n.removeprefix('data/astral/function/').removesuffix('.mcfunction')
                   for n, b in files.items() if n.endswith('.mcfunction') and b'schedule function' in b
                   and n.startswith('data/astral/function/')]
    candidates = list(dict.fromkeys(n for n in candidates if 'data/astral/function/' + n + '.mcfunction' in files))
    candidates += ['atlas/tick', 'total']
    total = []
    for tick in range(20):
        total += ['function astral:tick', 'function astral:atlas/tick']
        if tick % 5 == 0:
            total += ['function astral:loop/t5']
        if tick % 10 == 0:
            total += ['function astral:loop/t10']
        if tick == 0:
            total += ['function astral:loop/t20', 'function astral:jext/loop', 'function astral:jvan/loop']
    # Asura corre cada 100 ticks: se mide aparte, no inventar 5 llamadas por ciclo.
    files['data/astral/function/total.mcfunction'] = '\n'.join(total).encode()
    patched['data/astral/function/total.mcfunction'] = files['data/astral/function/total.mcfunction']
    # El reloj del ensayo llama cada entrada; no dejar schedules reales activos.
    for content in (files, patched):
        for n, b in list(content.items()):
            if n.endswith('.mcfunction'):
                body = b.decode() if isinstance(b, bytes) else b
                content[n] = ('\n'.join(s for s in body.splitlines() if not s.startswith('schedule function ')) + '\n').encode()
        content['data/minecraft/tags/function/tick.json'] = b'{"values":[]}'
    packs = server / 'world/datapacks'
    packs.mkdir(parents=True)
    # Cargar solo Astral: las dependencias ausentes se registran, nunca sustituir
    # funciones de terceros por copias publicadas.
    with zipfile.ZipFile(packs / 'own.zip', 'w', zipfile.ZIP_DEFLATED) as z:
        for n, b in files.items():
            z.writestr(n, b)
    with zipfile.ZipFile(packs / 'probe.zip', 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('pack.mcmeta', files['pack.mcmeta'])
        # Duplicar solo funciones cambiadas y sus llamadores: clonar las 19.000
        # funciones triplicaba los comandos compilados y agotaba el heap.
        changed = {n for n in patched if patched[n] != files.get(n)}
        while True:
            ids = {n.split('/function/')[1].removesuffix('.mcfunction') for n in changed if '/function/' in n}
            callers = {n for n, b in patched.items() if n.startswith('data/astral/function/')
                       and any(ref in ids for ref in re.findall(r'function astral:([\w/.-]+)', b.decode() if isinstance(b, bytes) else b))}
            if callers <= changed:
                break
            changed |= callers
        for label, content in [('before', files), ('after', patched)]:
            for n, b in content.items():
                if label == 'before' or n not in changed or not n.startswith('data/astral/function/'):
                    continue
                body = b.decode() if isinstance(b, bytes) else b
                body = '\n'.join(s for s in body.splitlines() if not s.startswith('schedule function ')) + '\n'
                body = re.sub(r'function astral:([\w/.-]+)', lambda m: 'function ownprobe:after/' + m[1] if m[1] in ids else m[0], body)
                z.writestr(n.replace('data/astral/function/', 'data/ownprobe/function/' + label + '/'), body)
            for n in candidates:
                context = 'execute as @a at @s run ' if n.startswith(('player/', 'upgrade/', 'set/', 'oficios/', 'mine/')) else ''
                if n == 'mob/vida':
                    context = 'execute in minecraft:overworld as @e[tag=ownprobe.mob,distance=0..,limit=1] at @s run '
                target = 'ownprobe:after/' if label == 'after' and n in ids else 'astral:'
                z.writestr('data/ownprobe/function/' + label + '_wrap/' + n + '.mcfunction', context + 'function ' + target + n + '\n')
        z.writestr('data/ownprobe/function/noop.mcfunction', '# coste de despacho\n')
        z.writestr('data/ownprobe/item_modifier/old_version.json', '{"function":"minecraft:set_custom_data","tag":"{astral:{v:1}}"}')
    (server / 'eula.txt').write_text('eula=true\n')
    (server / 'server.properties').write_text('server-ip=127.0.0.1\nserver-port=25694\nonline-mode=false\nlevel-name=world\nlevel-type=minecraft:flat\ngenerate-structures=false\nview-distance=2\nsimulation-distance=2\nmanagement-server-enabled=false\nspawn-monsters=false\ninitial-enabled-packs=vanilla,file/own.zip,file/probe.zip\n')
    plugins = server / 'plugins'
    plugins.mkdir()
    deps = [*server.joinpath('libraries').rglob('*.jar'), *server.joinpath('versions').rglob('*.jar')]
    src = ROOT / 'datapack-src/test_runtime/OwnProbe.java'
    subprocess.run([str(java), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-encoding', 'UTF-8', '-classpath', os.pathsep.join(map(str, deps)), '-d', str(work), str(src), str(ROOT / 'datapack-src/runtime/AstralEntityWorlds.java')], check=True)
    with zipfile.ZipFile(plugins / 'OwnProbe.jar', 'w') as z:
        for p in work.glob('OwnProbe*.class'):
            z.write(p, p.name)
        for p in (work / 'astral').glob('AstralEntityWorlds*.class'):
            z.write(p, 'astral/' + p.name)
        with zipfile.ZipFile(ROOT / 'build/runtime/AstralDecor.jar') as decor:
            z.writestr('astral-lag-groups.txt', decor.read('astral-lag-groups.txt'))
        z.writestr('candidates.txt', '\n'.join(candidates))
        world_names = re.findall(r'^minecraft:([\w_]+):$', (ROOT / '.local/lag-02-12/worlds.yml').read_text(encoding='utf8'), re.M)
        z.writestr('worldnames.txt', '\n'.join(world_names))
        z.writestr('plugin.yml', "name: OwnProbe\nversion: 1\nmain: OwnProbe\napi-version: '26.1.2'\ncommands:\n  ownprobe: {}\n")
    log = work / 'paper.log'
    print('LOG', log, flush=True)
    with log.open('w', encoding='utf8') as out:
        proc = subprocess.Popen([str(java), '-Xms512M', '-Xmx3G', '-jar', 'paper.jar', '--nogui'], cwd=server, stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT, text=True, encoding='utf8')
        def command(s):
            proc.stdin.write(s + '\n')
            proc.stdin.flush()
        def wait(marker, timeout=600):
            until = time.monotonic() + timeout
            while time.monotonic() < until:
                body = log.read_text(encoding='utf8', errors='replace')
                if marker in body:
                    return body
                if proc.poll() is not None:
                    raise RuntimeError(body[-4000:])
                time.sleep(1)
            raise TimeoutError(str(log))
        try:
            wait('For help, type')
            command('ownprobe')
            body = wait('OWNPROBE DONE', 1800)
            print('\n'.join(l for l in body.splitlines() if 'OWNPROBE' in l), flush=True)
            if 'OWNPROBE FAIL' in body:
                raise AssertionError('Fallo de ensayo: ' + str(log))
        finally:
            if proc.poll() is None:
                command('stop')
                proc.wait(timeout=120)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--java', required=True, type=Path)
    args = parser.parse_args()
    run(args.java.resolve())
