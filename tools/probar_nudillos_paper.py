"""Ensayo local aislado: Nudillos +25%, niveles 15/16 y migracion con gemas/PDC."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import time
import zipfile
import re
import json
import hashlib

ROOT = Path(__file__).resolve().parents[1]


def run(java, base, work=None, decor=None, steps=None, cycles=2, pack=None, guard=None):
    if pack and guard:
        assert decor, 'El ensayo aislado requiere --decor'
        (pack.parent / 'verificacion.json').write_text('{"status":"running"}\n', encoding='utf8')
    work = work or ROOT / '.local/nudillos-27-11-probe'
    server = work / 'paper'
    server.mkdir(parents=True, exist_ok=True)
    for name in ('libraries', 'versions', 'cache'):
        if not (server / name).exists():
            shutil.copytree(base / name, server / name)
    shutil.copy2(base / 'paper.jar', server / 'paper.jar')
    (server / 'eula.txt').write_text('eula=true\n')
    (server / 'server.properties').write_text('server-ip=127.0.0.1\nserver-port=25627\nonline-mode=false\nlevel-name=probe\nlevel-type=minecraft:flat\ngenerator-settings={"layers":[{"block":"minecraft:bedrock","height":1}],"biome":"minecraft:plains"}\ngenerate-structures=false\nspawn-protection=0\nmanagement-server-enabled=false\n')
    (server / 'spigot.yml').write_text('settings:\n  attribute:\n    attackDamage:\n      max: 10000000\n    maxHealth:\n      max: 1000000000\n', encoding='utf8')
    plugins = server / 'plugins'
    plugins.mkdir(exist_ok=True)
    shutil.copy2(decor or ROOT / 'build/runtime/AstralDecor.jar', plugins / 'AstralDecor.jar')
    if guard:
        shutil.copy2(guard, plugins / 'AstralNudillos.jar')
    for name in ('nightcore.jar', 'excellentenchants.jar', 'packetevents.jar', 'auraskills.jar', 'bettermodel.jar', 'mythicmobs.jar'):
        shutil.copy2(base / 'plugins' / name, plugins / name)
    if not (plugins / 'AuraSkills').exists():
        shutil.copytree(base / 'plugins/AuraSkills', plugins / 'AuraSkills')
    config_path = plugins / 'AuraSkills/config.yml'
    config = config_path.read_text(encoding='utf8')
    # El jugador simulado no tiene canal PacketEvents. No requiere PyYAML.
    config, count = re.subn(r'(?m)(^action_bar:\s*\n\s+enabled:) (?:true|false)', r'\1 false', config)
    assert count == 1, 'No se encontro action_bar.enabled'
    config_path.write_text(config, encoding='utf8')
    packs = server / 'probe/datapacks'
    packs.mkdir(parents=True, exist_ok=True)
    shutil.copy2(pack or ROOT / 'build/AstralRPG-Items.zip', packs / 'AstralRPG-Items.zip')
    deps = [*server.joinpath('libraries').rglob('*.jar'), *server.joinpath('versions').rglob('*.jar'), plugins / 'auraskills.jar']
    subprocess.run([str(java), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-encoding', 'UTF-8',
                    '-classpath', os.pathsep.join(map(str, deps)), '-d', str(work), str(ROOT / 'datapack-src/test_runtime/NudillosProbe.java')], check=True)
    with zipfile.ZipFile(plugins / 'NudillosProbe.jar', 'w') as z:
        for p in (work / 'astraltest').glob('NudillosProbe*.class'):
            z.write(p, 'astraltest/' + p.name)
        z.writestr('plugin.yml', "name: NudillosProbe\nversion: 1\nmain: astraltest.NudillosProbe\napi-version: '26.1.2'\ndepend: [AstralDecor, AuraSkills]\ncommands:\n  nudillosprobe: {}\n")
    results = []
    for cycle in range(1, cycles+1):
        log = work / f'paper-{cycle}.log'
        with log.open('w', encoding='utf8') as out:
            process = subprocess.Popen([str(java), '-Xms512M', '-Xmx2G', '-jar', 'paper.jar', '--nogui'], cwd=server,
                                       stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT, text=True)
            def cmd(c):
                process.stdin.write(c + '\n')
                process.stdin.flush()
            try:
                for _ in range(180):
                    if 'For help, type' in log.read_text(encoding='utf8', errors='replace'):
                        break
                    if process.poll() is not None:
                        raise RuntimeError('Paper termino; ver ' + str(log))
                    time.sleep(1)
                else:
                    raise TimeoutError('Paper no arranco')
                for step in steps or ('start', 'test', 'migration0', 'check0', 'migration1', 'check1', 'result'):
                    cmd('nudillosprobe ' + step)
                    time.sleep(3)
            finally:
                if process.poll() is None:
                    cmd('stop')
                    process.wait(timeout=60)
        content = log.read_text(encoding='utf8', errors='replace')
        print('\n'.join(l for l in content.splitlines() if 'NUDILLOS' in l or 'ERROR' in l or 'recetas exactas' in l), flush=True)
        if 'NUDILLOS RESULT failures=0' not in content or 'NUDILLOS FAIL' in content:
            raise AssertionError('Fallo: ' + str(log))
        if 'Failed to load' in content or 'Error loading' in content:
            raise AssertionError('Fallo carga datapack: ' + str(log))
        if guard:
            assert '[AstralNudillos] Enabling AstralNudillos v1.0.0' in content
        results.append({'cycle': cycle, 'failures': 0,
                        'checks': re.findall(r'NUDILLOS PASS ([^\r\n]+)', content)})
    if pack and guard:
        report = {'status': 'passed', 'cycles': results,
                  'sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (decor, pack, guard)},
                  'scope': 'Paper local; jugador simulado. Sin despliegue ni verificacion visual remota.'}
        (pack.parent / 'verificacion.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--java', type=Path, required=True)
    parser.add_argument('--base', type=Path, required=True)
    parser.add_argument('--work', type=Path, help='Directorio aislado para conservar ensayos previos')
    parser.add_argument('--decor', type=Path, help='JAR alternativo para comparar contra el previo')
    parser.add_argument('--pack', type=Path, help='Datapack aislado que se va a desplegar')
    parser.add_argument('--guard', type=Path, help='Plugin independiente AstralNudillos')
    parser.add_argument('--steps', nargs='+', help='Pasos concretos del probe')
    parser.add_argument('--cycles', type=int, choices=(1, 2), default=1)
    args = parser.parse_args()
    run(args.java.resolve(), args.base.resolve(), args.work.resolve() if args.work else None,
        args.decor.resolve() if args.decor else None, args.steps, args.cycles,
        args.pack.resolve() if args.pack else None, args.guard.resolve() if args.guard else None)
