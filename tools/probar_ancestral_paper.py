"""Prueba local de XP ancestral en Paper, sin jugadores ni conexion remota."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def run(java, source):
    work = ROOT / '.local/ancestrales-28-11'
    server = work / 'paper'
    plugins = server / 'plugins'
    plugins.mkdir(parents=True, exist_ok=True)
    for name in ('libraries', 'versions', 'cache'):
        shutil.copytree(source / name, server / name, dirs_exist_ok=True)
    shutil.copy2(source / 'paper.jar', server / 'paper.jar')
    for name, path in {
        'auraskills.jar': source / 'plugins/auraskills.jar',
        'mythicmobs.jar': source / 'plugins/mythicmobs.jar',
        'GriefPrevention.jar': ROOT / '.local/tanda5a/GriefPrevention.jar',
        'AstralProgression.jar': ROOT / 'build/ancestrales-28-11/AstralProgression.jar',
    }.items():
        shutil.copy2(path, plugins / name)
    deps = list((server / 'libraries').rglob('*.jar')) + list(plugins.glob('*.jar'))
    args = ['-encoding', 'UTF-8', '-classpath', os.pathsep.join(map(str, deps)),
            '-d', str(work / 'probe-classes'), str(ROOT / 'datapack-src/test_runtime/AncestralProbe.java')]
    argfile = work / 'probe.args'
    argfile.write_text('\n'.join('"' + x.replace('\\', '/') + '"' for x in args))
    subprocess.run([str(java), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '@' + str(argfile)], check=True)
    with zipfile.ZipFile(plugins / 'AncestralProbe.jar', 'w') as z:
        z.write(work / 'probe-classes/astraltest/AncestralProbe.class', 'astraltest/AncestralProbe.class')
        z.writestr('plugin.yml', "name: AncestralProbe\nversion: 1\nmain: astraltest.AncestralProbe\napi-version: '26.1.2'\ndepend: [AstralProgression]\n")
    (server / 'eula.txt').write_text('eula=true\n')
    (server / 'server.properties').write_text('level-name=ancestral_probe\nserver-ip=127.0.0.1\nserver-port=0\nonline-mode=false\nmanagement-server-enabled=false\nview-distance=2\nsimulation-distance=2\nlevel-type=minecraft:flat\ngenerator-settings={"layers":[{"block":"minecraft:bedrock","height":1}],"biome":"minecraft:plains"}\n')
    log = work / 'paper.log'
    with log.open('w', encoding='utf8') as output:
        subprocess.run([str(java), '-Dterminal.jline=false', '-Dterminal.ansi=false', '-Xms512M', '-Xmx2G', '-jar', 'paper.jar', '--nogui'],
                       cwd=server, stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT, timeout=180, check=True)
    text = log.read_text(encoding='utf8', errors='replace')
    result = next((l for l in text.splitlines() if 'ANCESTRAL RESULT' in l), '')
    print(result[result.index('ANCESTRAL RESULT'):] if result else text[-2500:])
    assert 'checks=122 failures=0' in result, 'Prueba Paper sin aprobar; revisar .local/ancestrales-28-11/paper.log'


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--java', required=True, type=Path)
    p.add_argument('--server', required=True, type=Path)
    a = p.parse_args()
    run(a.java.resolve(), a.server.resolve())
