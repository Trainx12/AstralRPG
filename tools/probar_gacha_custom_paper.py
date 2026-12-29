"""Ensayo real en Paper 26.1.2 + CrazyCrates + Vault + AstralDecor de tiradas personalizadas (+50)."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def run(java, base, vault_jar):
    work = ROOT / '.local/gacha-custom-probe'
    if work.exists():
        shutil.rmtree(work)
    server = work / 'paper'
    server.mkdir(parents=True, exist_ok=True)
    for name in ('libraries', 'versions', 'cache'):
        shutil.copytree(base / name, server / name)
    shutil.copy2(base / 'paper.jar', server / 'paper.jar')
    (server / 'eula.txt').write_text('eula=true\n')
    (server / 'server.properties').write_text(
        'server-ip=127.0.0.1\nserver-port=25598\nonline-mode=false\nlevel-name=probe\n'
        'level-type=minecraft:flat\ngenerator-settings={"layers":[{"block":"minecraft:bedrock","height":1}],"biome":"minecraft:plains"}\n'
        'generate-structures=false\nspawn-protection=0\nmanagement-server-enabled=false\n'
        'view-distance=2\nsimulation-distance=2\nmax-tick-time=-1\n')
    plugins = server / 'plugins'
    plugins.mkdir(exist_ok=True)
    shutil.copy2(ROOT / 'build/runtime/AstralDecor.jar', plugins / 'AstralDecor.jar')
    shutil.copy2(vault_jar, plugins / 'Vault.jar')
    for name in ('mythicmobs', 'bettermodel', 'packetevents'):
        shutil.copy2(base / 'plugins' / f'{name}.jar', plugins / f'{name}.jar')
    for sub in ('.libs', '.cache'):
        if (base / 'plugins' / 'BetterModel' / sub).exists():
            shutil.copytree(base / 'plugins' / 'BetterModel' / sub, plugins / 'BetterModel' / sub)
    packs = server / 'probe/datapacks'
    packs.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / 'build/AstralRPG-Items.zip', packs / 'AstralRPG-Items.zip')
    shutil.copy2(ROOT / '.local/crazycrates-server/CrazyCrates-26.1.2-560610d.jar', plugins / 'CrazyCrates.jar')
    cc = plugins / 'CrazyCrates'
    cc.mkdir(exist_ok=True)
    shutil.copy2(ROOT / '.local/crazycrates-server/config-sin-menu.yml', cc / 'config.yml')
    crates = cc / 'crates'
    crates.mkdir(exist_ok=True)
    for source in (ROOT / 'build/lobby/CrazyCrates/crates').glob('*.yml'):
        shutil.copy2(source, crates / source.name)

    deps = [*server.joinpath('libraries').rglob('*.jar'), *server.joinpath('versions').rglob('*.jar')]
    subprocess.run([str(java), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-encoding', 'UTF-8',
                    '-classpath', os.pathsep.join(map(str, deps)), '-d', str(work),
                    str(ROOT / 'datapack-src/test_runtime/GachaCustomProbe.java')], check=True)
    with zipfile.ZipFile(plugins / 'GachaCustomProbe.jar', 'w') as z:
        for p in work.joinpath('astraltest').glob('GachaCustomProbe*.class'):
            z.write(p, 'astraltest/' + p.name)
        z.writestr('plugin.yml',
                   "name: GachaCustomProbe\nversion: 1\nmain: astraltest.GachaCustomProbe\napi-version: '26.1.2'\n"
                   "depend: [AstralDecor, CrazyCrates, Vault]\ncommands:\n  gachacustomprobe: {}\n")

    log = work / 'paper.log'
    with log.open('w', encoding='utf8') as out:
        p = subprocess.Popen([str(java), '-Xms512M', '-Xmx3G', '-jar', 'paper.jar', '--nogui'],
                             cwd=server, stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT, text=True)
        def cmd(c):
            p.stdin.write(c + '\n')
            p.stdin.flush()
        try:
            for _ in range(180):
                if 'For help, type' in log.read_text('utf8', errors='replace'):
                    break
                if p.poll() is not None:
                    raise RuntimeError('Paper termino: ' + str(log))
                time.sleep(1)
            else:
                raise TimeoutError('Paper no arranco')
            cmd('tick rate 200')
            cmd('gachacustomprobe')
            for _ in range(180):
                if p.poll() is not None:
                    raise RuntimeError('Paper termino durante el ensayo: ' + str(log))
                if 'CUSTOM RESULT' in log.read_text('utf8', errors='replace'):
                    break
                time.sleep(1)
            else:
                raise TimeoutError('Ensayo sin finalizar: ' + str(log))
        finally:
            if p.poll() is None:
                cmd('stop')
                p.wait(timeout=60)
    content = log.read_text('utf8', errors='replace')
    for line in content.splitlines():
        if 'CUSTOM PASS' in line or 'CUSTOM FAIL' in line or 'CUSTOM RESULT' in line:
            print(line)
    if 'CUSTOM RESULT failures=0' not in content or 'CUSTOM FAIL' in content or 'Error occurred' in content:
        raise AssertionError('Revisar ' + str(log))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--java', type=Path, required=True)
    ap.add_argument('--base', type=Path, required=True)
    ap.add_argument('--vault', type=Path, required=True)
    args = ap.parse_args()
    run(args.java.resolve(), args.base.resolve(), args.vault.resolve())
