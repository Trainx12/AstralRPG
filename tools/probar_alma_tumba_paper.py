"""Regresion local con Paper y los plugins reales; nunca conecta al servidor remoto.

--graves apunta al JAR 1.32.2 descargado. Ejecuta LOW (reproduce el duplicado)
y HIGHEST (arreglo) en servidores temporales nuevos dentro de .local.
Requiere PyYAML y un JDK 25, ademas de las dependencias locales indicadas.
"""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

import yaml

ROOT = Path(__file__).resolve().parents[1]


def run(args, priority):
    work = Path(tempfile.mkdtemp(prefix=f'alma-tumba-{priority.lower()}-', dir=ROOT / '.local'))
    srv = work / 'paper'
    srv.mkdir()
    for name in ('libraries', 'versions', 'cache'):
        shutil.copytree(args.base / name, srv / name)
    shutil.copy2(args.base / 'paper.jar', srv / 'paper.jar')
    plugins = srv / 'plugins'
    plugins.mkdir()
    if args.axapi_cache:
        shutil.copytree(args.axapi_cache, plugins / 'AxAPI/libraries/AxGraves')
    for name in ('excellentenchants.jar', 'nightcore.jar', 'packetevents.jar', 'auraskills.jar', 'skript.jar'):
        shutil.copy2(args.base / 'plugins' / name, plugins / name)
    shutil.copy2(args.papi, plugins / 'placeholderapi.jar')
    shutil.copy2(args.graves, plugins / 'AxGraves.jar')
    shutil.copy2(ROOT / 'build/runtime/AstralParty.jar', plugins / 'AstralParty.jar')
    shutil.copy2(ROOT / 'build/mesa/AstralMesa.jar', plugins / 'AstralMesa.jar')
    cfg = yaml.safe_load((ROOT / 'build/gameplay/AxGraves/config.yml').read_text(encoding='utf8'))
    cfg['death-listener-priority'] = priority
    (plugins / 'AxGraves').mkdir()
    (plugins / 'AxGraves/config.yml').write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding='utf8')
    (srv / 'eula.txt').write_text('eula=true\n')
    (srv / 'server.properties').write_text(
        'server-ip=127.0.0.1\nserver-port=25643\nonline-mode=false\nlevel-name=world\n'
        'level-type=minecraft:flat\ngenerate-structures=false\nmanagement-server-enabled=false\n'
        'view-distance=2\nsimulation-distance=2\nspawn-protection=0\n'
        'generator-settings={"layers":[{"block":"minecraft:bedrock","height":1}],"biome":"minecraft:plains"}\n')
    deps = [*srv.joinpath('libraries').rglob('*.jar'), *srv.joinpath('versions').rglob('*.jar'),
            *plugins.glob('*.jar')]
    subprocess.run([str(args.java), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-encoding', 'UTF-8',
                    '-classpath', os.pathsep.join(map(str, deps)), '-d', str(work),
                    str(ROOT / 'datapack-src/test_runtime/AlmaTumbaProbe.java')], check=True)
    with zipfile.ZipFile(plugins / 'AlmaTumbaProbe.jar', 'w') as z:
        for p in (work / 'astraltest').glob('AlmaTumbaProbe*.class'):
            z.write(p, 'astraltest/' + p.name)
        z.writestr('plugin.yml', "name: AlmaTumbaProbe\nversion: 1\nmain: astraltest.AlmaTumbaProbe\n"
                   "api-version: '26.1.2'\ndepend: [ExcellentEnchants, AxGraves, AstralMesa, AstralParty]\n")
        z.writestr('priority.txt', priority)
    log = work / 'paper.log'
    print(f'Paper {priority}: {log}', flush=True)
    with log.open('w', encoding='utf8') as out:
        subprocess.run([str(args.java), '-Xmx2G', '-Dterminal.jline=false', '-Dterminal.ansi=false',
                        '-jar', 'paper.jar', '--nogui'], cwd=srv,
                       stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, timeout=300)
    output = log.read_text(encoding='utf8', errors='replace')
    print('\n'.join(l for l in output.splitlines() if 'ALMA ' in l), flush=True)
    if 'ALMA RESULT failures=0' not in output:
        raise AssertionError(f'Fallo el ensayo {priority}; revisar {log}')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--java', type=Path, required=True)
    p.add_argument('--base', type=Path, default=ROOT / '.local/testsrv')
    p.add_argument('--graves', type=Path, required=True)
    p.add_argument('--papi', type=Path, required=True)
    p.add_argument('--axapi-cache', type=Path, help='cache opcional de bibliotecas AxAPI de AxGraves')
    a = p.parse_args()
    for key in ('java', 'base', 'graves', 'papi'):
        setattr(a, key, getattr(a, key).resolve())
    run(a, 'LOW')
    run(a, 'HIGHEST')
