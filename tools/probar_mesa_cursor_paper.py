"""Ensayo local del arreglo del cursor de AstralMesa (huella del clic). No toca el server.

python tools/probar_mesa_cursor_paper.py --java <java25 bin/java> [--base .local/testsrv] [--pe .local/spam-paper-cs2dghr2/plugins]
"""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def run(java, base, pe):
    work = ROOT/'.local/mesa-cursor-probe'
    if work.exists():
        shutil.rmtree(work)
    srv = work/'srv'
    srv.mkdir(parents=True)
    for name in ('libraries', 'versions', 'cache'):
        shutil.copytree(base/name, srv/name)
    shutil.copy2(base/'paper.jar', srv/'paper.jar')
    (srv/'eula.txt').write_text('eula=true\n')
    (srv/'server.properties').write_text('server-ip=127.0.0.1\nserver-port=25612\nonline-mode=false\nlevel-name=world\n'
        'level-type=minecraft:flat\ngenerate-structures=false\nmanagement-server-enabled=false\n')
    plugins = srv/'plugins'
    plugins.mkdir()
    shutil.copy2(ROOT/'build/mesa/AstralMesa.jar', plugins/'AstralMesa.jar')
    shutil.copy2(pe/'packetevents.jar', plugins/'packetevents.jar')
    shutil.copy2(base/'plugins/auraskills.jar', plugins/'auraskills.jar')  # AstralMesa depende de AuraSkills
    deps = [*srv.joinpath('libraries').rglob('*.jar'), *srv.joinpath('versions').rglob('*.jar'), pe/'packetevents.jar']
    subprocess.run([str(java), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-encoding', 'UTF-8', '-nowarn', '-classpath',
                    os.pathsep.join(map(str, deps)), '-d', str(work),
                    str(ROOT/'datapack-src/test_runtime/MesaCursorProbe.java')], check=True)
    with zipfile.ZipFile(plugins/'MesaCursorProbe.jar', 'w') as z:
        for p in (work/'astraltest').glob('MesaCursorProbe*.class'):
            z.write(p, 'astraltest/' + p.name)
        z.writestr('plugin.yml', "name: MesaCursorProbe\nversion: 1\nmain: astraltest.MesaCursorProbe\n"
                   "api-version: '26.1.2'\ndepend: [AstralMesa, packetevents]\n")
    log = work/'paper.log'
    with log.open('w', encoding='utf8') as out:
        subprocess.run([str(java), '-Xmx2G', '-jar', 'paper.jar', '--nogui'], cwd=srv, stdin=subprocess.DEVNULL,
                       stdout=out, stderr=subprocess.STDOUT, timeout=600)
    text = log.read_text(encoding='utf8', errors='replace')
    print('\n'.join(l for l in text.splitlines() if 'CURSOR' in l or 'AstralMesa' in l or 'Exception' in l))
    return 'CURSOR RESULTADO' in text and 'fallas=0' in text


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--java', required=True)
    ap.add_argument('--base', default=str(ROOT/'.local/testsrv'))
    ap.add_argument('--pe', default=str(ROOT/'.local/spam-paper-cs2dghr2/plugins'))
    a = ap.parse_args()
    raise SystemExit(0 if run(Path(a.java), Path(a.base), Path(a.pe)) else 1)
