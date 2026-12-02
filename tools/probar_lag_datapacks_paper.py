"""Ensayo aislado con originales privados, overlays y benchmark alternado en varios mundos."""
import argparse
import json
import os
import shutil
import subprocess
import time
import zipfile
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(java):
    sys.path.insert(0, str(ROOT / 'datapack-src'))
    from stellarity_balance import animal_patch
    work = ROOT / '.local' / ('lag-paper-' + str(time.time_ns()))
    server = work / 'paper'
    server.mkdir(parents=True)
    source = ROOT / '.local/testsrv'
    for name in ('libraries', 'versions', 'cache'):
        shutil.copytree(source / name, server / name)
    shutil.copy2(source / 'paper.jar', server / 'paper.jar')
    packs = server / 'world/datapacks'
    packs.mkdir(parents=True)
    files = {
        '01-items.zip': ROOT / 'build/AstralRPG-Items.zip',
        '02-incendium.zip': ROOT / '.local/incendium/Incendium-5.4.12.zip',
        '03-stellarity.zip': ROOT / '.local/stellarity/Stellarity-5.4.2.zip',
        '04-stellar-compat.zip': ROOT / 'build/stellarity/AstralStellarity-Compat.zip',
        '05-inc-compat.zip': ROOT / '.local/incendium/AstralIncendium-Compat.zip',
        '06-jext.zip': ROOT / 'build/jefes-externos-01-12/zz-AstralRPG-JefesExternos.zip',
        '06b-lag.zip': ROOT / 'build/lag-02-12/zzzz-AstralRPG-Lag.zip',
    }
    for name, path in files.items():
        shutil.copy2(path, packs / name)
    # Parte 4: baseline parte 3, helpers incluidos, contra las mismas 78 dimensiones.
    with zipfile.ZipFile(packs / '07-probe.zip', 'w') as target:
        target.writestr('pack.mcmeta', json.dumps({'pack': {'min_format': [101, 1], 'max_format': [101, 1], 'description': 'Ensayo local'}}))
        import io
        baseline = {}
        for artifact in ['build/lag-02-12/zzzz-AstralRPG-Lag.zip', 'build/stellarity/AstralStellarity-Compat.zip']:
            previous = subprocess.check_output(['git', 'show', '688cf4c7:' + artifact], cwd=ROOT)
            with zipfile.ZipFile(io.BytesIO(previous)) as original:
                baseline.update({p: original.read(p).decode() for p in original.namelist() if '/function/' in p})
        from lag_compat import incendium_patches
        from lag_worlds import localize
        with zipfile.ZipFile(files['03-stellarity.zip']) as original:
            path = 'data/stellarity/function/loop/item_loop.mcfunction'
            baseline[path] = original.read(path).decode()
        with zipfile.ZipFile(files['02-incendium.zip']) as original:
            inc = incendium_patches(original)
        localize(inc, ['data/incendium/function/clocks/main.mcfunction'], 'inc')
        baseline.update({p: b for p, b in inc.items() if '/function/' in p})
        ids = {p: p.split('/')[1] + ':' + p.split('/function/')[1].removesuffix('.mcfunction') for p in baseline}
        import re
        replacements = {n: 'lagprobe:before/' + n.replace(':', '/') for n in ids.values()}
        for path, body in baseline.items():
            # No crear otro reloj programado al llamar la baseline manualmente.
            body = '\n'.join(s for s in body.splitlines() if not s.startswith('schedule function ')) + '\n'
            body = re.sub(r'(?<=function )([\w./-]+:[\w./-]+)', lambda m: replacements.get(m[0], m[0]), body)
            target.writestr('data/lagprobe/function/before/' + ids[path].replace(':', '/') + '.mcfunction', body)
        for name, entry in [('incendium','incendium/clocks/main'), ('stellarity','stellarity/main'),
                            ('kohara','kohara/main'), ('own','astral/loop/t20')]:
            target.writestr('data/lagprobe/function/before_' + name + '.mcfunction', 'function lagprobe:before/' + entry + '\n')
    names = [*files, '07-probe.zip']
    (server / 'eula.txt').write_text('eula=true\n')
    (server / 'server.properties').write_text(
        'server-ip=127.0.0.1\nserver-port=25693\nonline-mode=false\nlevel-name=world\n'
        'level-type=minecraft:flat\ngenerate-structures=false\nview-distance=2\nsimulation-distance=2\n'
        'management-server-enabled=false\nspawn-monsters=false\n'
        'initial-enabled-packs=vanilla,' + ','.join('file/' + n for n in names) + '\n')
    plugins = server / 'plugins'
    plugins.mkdir()
    src = ROOT / 'datapack-src/test_runtime/LagProbe.java'
    deps = [*server.joinpath('libraries').rglob('*.jar'), *server.joinpath('versions').rglob('*.jar')]
    subprocess.run([str(java), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-encoding', 'UTF-8',
                    '-classpath', os.pathsep.join(map(str, deps)), '-d', str(work), str(src),
                    str(ROOT / 'datapack-src/runtime/AstralEntityWorlds.java')], check=True)
    with zipfile.ZipFile(plugins / 'LagProbe.jar', 'w') as z:
        for p in work.glob('LagProbe*.class'):
            z.write(p, p.name)
        for p in (work / 'astral').glob('AstralEntityWorlds*.class'):
            z.write(p, 'astral/' + p.name)
        from build_runtime import lag_groups
        z.writestr('astral-lag-groups.txt', lag_groups())
        z.writestr('plugin.yml', "name: LagProbe\nversion: 1\nmain: LagProbe\napi-version: '26.1.2'\ncommands:\n  lagprobe: {}\n")
    log = work / 'paper.log'
    with log.open('w', encoding='utf8') as out:
        proc = subprocess.Popen([str(java), '-Xms512M', '-Xmx3G', '-jar', 'paper.jar', '--nogui'],
                                cwd=server, stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT,
                                text=True, encoding='utf8')
        def command(text):
            proc.stdin.write(text + '\n')
            proc.stdin.flush()
        def wait(marker, timeout=300):
            end = time.monotonic() + timeout
            while time.monotonic() < end:
                body = log.read_text(encoding='utf8', errors='replace')
                if marker in body:
                    return body
                if proc.poll() is not None:
                    raise RuntimeError(body[-3000:])
                time.sleep(1)
            raise TimeoutError(str(log) + ' ' + marker)
        try:
            wait('For help, type')
            command('minecraft:datapack list enabled')
            command('lagprobe')
            body = wait('LAGPROBE DONE')
            failures = [l for l in body.splitlines() if 'Failed to load function' in l or 'LAGPROBE FAIL' in l]
            if failures:
                raise AssertionError('\n'.join(failures))
            print('\n'.join(l for l in body.splitlines() if 'LAGPROBE' in l))
            print('LOG', log)
        finally:
            if proc.poll() is None:
                command('stop')
                proc.wait(timeout=90)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--java', type=Path, required=True)
    run(parser.parse_args().java.resolve())
