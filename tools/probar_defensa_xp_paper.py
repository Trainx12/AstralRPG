"""Ensayo aislado Paper 26.1.2 + AuraSkills 2.4.0. Sin navegador ni servidor remoto.

Usa jugadores NMS y eventos de dano sinteticos; no sustituye una pelea con cliente real.
python tools/probar_defensa_xp_paper.py --java <java25> --base .local/testsrv
"""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def run(java, base):
    import yaml
    work = Path(tempfile.mkdtemp(prefix='defensa-xp-', dir=ROOT / '.local'))
    server = work / 'paper'
    server.mkdir()
    for name in ('libraries', 'versions', 'cache'):
        shutil.copytree(base / name, server / name)
    shutil.copy2(base / 'paper.jar', server / 'paper.jar')
    plugins = server / 'plugins'
    plugins.mkdir()
    shutil.copy2(base / 'plugins/auraskills.jar', plugins / 'auraskills.jar')
    shutil.copy2(ROOT / 'build/defensa-xp/AstralDefensaXP.jar', plugins / 'AstralDefensaXP.jar')
    aura = plugins / 'AuraSkills'
    # Preset local ya disponible: no se publica ni se usa una config privada completa.
    with zipfile.ZipFile(base / 'plugins/AuraSkills/presets/legacy.zip') as z:
        for name in z.namelist():
            if name.startswith('files/') and name.endswith('.yml'):
                p = aura / name[len('files/'):]
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(z.read(name))
    cfg = {'action_bar': {'enabled': False}, 'boss_bar': {'enabled': False},
           'hooks': {'packetevents': {'enabled': False}}, 'blocked_worlds': ['lobby', 'arenas']}
    (aura / 'config.yml').write_text(yaml.safe_dump(cfg), encoding='utf8')
    skills = yaml.safe_load((aura / 'skills.yml').read_text(encoding='utf8'))
    skills['skills'].setdefault('auraskills/defense', {}).setdefault('options', {})['max_level'] = 100
    # Sin esquivas/inmunidad aleatorias: este ensayo mide XP y stats, no las habilidades.
    skills['skills']['auraskills/defense']['abilities'] = []
    (aura / 'skills.yml').write_text(yaml.safe_dump(skills), encoding='utf8')
    (aura / 'sources').mkdir(exist_ok=True)
    (aura / 'sources/defense.yml').write_text(yaml.safe_dump({
        'default': {'type': 'damage', 'excluded_cause': 'fall', 'must_survive': True, 'use_original_damage': True},
        'sources': {'mob_damage': {'damager': 'mob', 'xp': 1, 'include_projectiles': True},
                    'player_damage': {'damager': 'player', 'xp': 2, 'include_projectiles': True}}}), encoding='utf8')
    (server / 'eula.txt').write_text('eula=true\n')
    (server / 'server.properties').write_text('server-ip=127.0.0.1\nserver-port=25639\nonline-mode=false\n'
        'level-name=world\nlevel-type=minecraft:flat\nspawn-protection=0\nview-distance=2\nsimulation-distance=2\n'
        'management-server-enabled=false\n'
        'generator-settings={"layers":[{"block":"minecraft:bedrock","height":1}],"biome":"minecraft:plains"}\n')
    # Solo funciones propias necesarias para calcular Defensa; sin el tick completo del RPG.
    packs = server / 'world/datapacks'
    packs.mkdir(parents=True)
    with zipfile.ZipFile(ROOT / 'build/AstralRPG-Items.zip') as src, zipfile.ZipFile(packs / 'base.zip', 'w') as z:
        for n in src.namelist():
            if (n == 'pack.mcmeta' or n.startswith('data/astral/function/player/def')
                    or n == 'data/astral/function/gemas/defensa.mcfunction'
                    or '/enchantment/' in n or '/tags/item/' in n):
                z.writestr(n, src.read(n))
    shutil.copy2(ROOT / 'build/defensa-xp/zzz-AstralRPG-DefensaNivel.zip', packs)
    jars = [*server.joinpath('libraries').rglob('*.jar'), *server.joinpath('versions').rglob('*.jar'), *plugins.glob('*.jar')]
    compiler = ['-encoding', 'UTF-8', '-nowarn', '-classpath', os.pathsep.join(map(str, jars)), '-d', str(work),
                str(ROOT / 'datapack-src/test_runtime/DefensaXPProbe.java')]
    argfile = work / 'compile.args'
    argfile.write_text('\n'.join('"' + s.replace('\\', '/') + '"' for s in compiler), encoding='utf8')
    subprocess.run([str(java), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '@' + str(argfile)], check=True)
    with zipfile.ZipFile(plugins / 'DefensaXPProbe.jar', 'w') as z:
        for p in (work / 'astraltest').glob('*.class'):
            z.write(p, 'astraltest/' + p.name)
        z.writestr('plugin.yml', "name: DefensaXPProbe\nversion: 1\nmain: astraltest.DefensaXPProbe\n"
                   "api-version: '26.1.2'\ndepend: [AstralDefensaXP]\ncommands:\n  dfxprobe: {}\n")
    log = work / 'paper.log'
    print('Log privado:', log, flush=True)
    with log.open('w', encoding='utf8') as out:
        proc = subprocess.Popen([str(java), '-Xms512M', '-Xmx2G', '-Dterminal.jline=false',
            '-Dterminal.ansi=false', '-jar', 'paper.jar', '--nogui'], cwd=server,
            stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT, text=True)
        def cmd(text, wait=1):
            proc.stdin.write(text + '\n'); proc.stdin.flush(); time.sleep(wait)
        try:
            for _ in range(240):
                if 'For help, type' in log.read_text(encoding='utf8', errors='replace'): break
                if proc.poll() is not None: raise RuntimeError('Paper termino: ' + str(log))
                time.sleep(1)
            else: raise TimeoutError(str(log))
            for objective in ['astral.tmp', 'astraldef', 'astral.defp', 'astral.vanp', 'astral.vandef', 'astral.protdef', 'astral.filo']:
                cmd('scoreboard objectives add ' + objective + ' dummy', .1)
            cmd('dfxprobe players', 6)
            for level, expected in [(10, 10), (14, 14), (15, 16), (50, 86), (100, 186)]:
                cmd('dfxprobe level ' + str(level))
                cmd('dfxprobe bonus ByTrainx ' + str(expected))
                cmd('dfxprobe bonus DefOtro 0')
            cmd('dfxprobe math')
            for p, damage, mode, expected in [('ByTrainx',10,'mob',.2), ('ByTrainx',100,'mob',2),
                    ('ByTrainx',100,'player',4), ('DefOtro',10,'mob',1), ('DefOtro',100,'mob',1),
                    ('ByTrainx',100,'arrow',2),
                    ('ByTrainx',100,'cancel',0), ('ByTrainx',100,'fall',0), ('ByTrainx',100,'self',0),
                    ('ByTrainx',1000,'mob',0), ('ByTrainx',0,'mob',0)]:
                cmd(f'dfxprobe hit {p} {damage} {mode} {expected}')
            cmd('dfxprobe permission ByTrainx false')
            cmd('dfxprobe hit ByTrainx 100 mob 0')
            cmd('dfxprobe permission ByTrainx true')
            for world in ('lobby', 'arenas'):
                cmd('dfxprobe world ' + world, 3)
                cmd('dfxprobe hit ByTrainx 100 mob 0')
            cmd('dfxprobe world world')
            cmd('defensaxp publico si')
            cmd('dfxprobe bonus DefOtro 186')
            cmd('dfxprobe hit DefOtro 100 mob 2')
            cmd('defensaxp publico no')
            cmd('dfxprobe bonus DefOtro 0')
            cmd('dfxprobe hit DefOtro 100 mob 1')
            cmd('dfxprobe result')
        finally:
            if proc.poll() is None:
                cmd('stop', 0); proc.wait(timeout=60)
    content = log.read_text(encoding='utf8', errors='replace')
    print('\n'.join(s for s in content.splitlines() if 'DFXP' in s or 'ERROR' in s), flush=True)
    assert 'failures=0' in content and 'DFXP FAIL' not in content, 'Fallo: ' + str(log)
    assert 'Error occurred while enabling AstralDefensaXP' not in content and 'Could not pass event' not in content
    errors = [s for s in content.splitlines() if 'ERROR' in s and 'Failed to request yggdrasil public key' not in s]
    assert not errors, errors


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--java', type=Path, required=True)
    ap.add_argument('--base', type=Path, required=True)
    a = ap.parse_args()
    run(a.java.resolve(), a.base.resolve())
