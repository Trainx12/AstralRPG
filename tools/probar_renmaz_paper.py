"""Ensayo aislado de renmaz: Skript real, datapack y AstralProgression. Sin red remota."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'datapack-src'))


def run(java, base, work):
    if work.exists() or not work.resolve().is_relative_to(ROOT / '.local'):
        raise ValueError('Elegir un banco NUEVO dentro de .local')
    server = work / 'paper'
    server.mkdir(parents=True)
    for name in ('libraries', 'versions', 'cache'):
        shutil.copytree(base / name, server / name)
    shutil.copy2(base / 'paper.jar', server / 'paper.jar')
    plugins = server / 'plugins'
    plugins.mkdir()
    for name in ('skript.jar', 'mythicmobs.jar', 'auraskills.jar', 'Vault.jar', 'EssentialsX.jar',
                 'nightcore.jar', 'excellentenchants.jar', 'packetevents.jar'):
        shutil.copy2(base / 'plugins' / name, plugins / name)
    shutil.copy2(ROOT / '.local/tanda5a/GriefPrevention.jar', plugins / 'GriefPrevention.jar')
    shutil.copy2(ROOT / 'build/runtime/AstralProgression.jar', plugins / 'AstralProgression.jar')
    shutil.copy2(ROOT / 'build/santuario-dificultad/AstralEncuentros.jar', plugins / 'AstralEncuentros.jar')
    libs = base / 'plugins/MythicMobs/.libs'
    if libs.exists():
        shutil.copytree(libs, plugins / 'MythicMobs/.libs')
    # El preset real incluye Sorcery; el default de AuraSkills no la trae.
    with zipfile.ZipFile(base / 'plugins/AuraSkills/presets/legacy.zip') as z:
        for name in z.namelist():
            if name.startswith('files/') and name.endswith('.yml'):
                path = plugins / 'AuraSkills' / name[len('files/'):]
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(z.read(name))
    # Config de AuraSkills local sin overlays que requieren canal de cliente real.
    import yaml
    aura = plugins / 'AuraSkills'
    aura.mkdir(exist_ok=True)
    config_path = aura / 'config.yml'
    config = yaml.safe_load(config_path.read_text(encoding='utf8')) if config_path.exists() else {}
    config.setdefault('hooks', {})['packetevents'] = {'enabled': False}
    config.setdefault('action_bar', {})['enabled'] = False
    config_path.write_text(yaml.safe_dump(config), encoding='utf8')
    scripts = plugins / 'Skript/scripts'
    scripts.mkdir(parents=True)
    import mazmorras_copias as M
    import mazmorras_puntaje as P
    import economia as E
    import gameplay as G
    import infinita as I
    # No genera chunks del mapa privado: los tickets no forman parte de este ensayo.
    copies = '\n'.join(line if ' run forceload ' not in line else ' ' * (len(line)-len(line.lstrip())) + 'set {_probe} to true'
                       for line in M.script().splitlines())
    for name, text in [('copias', copies), ('puntaje', P.script()), ('economia', E.skript()),
                       ('vida', G.vida()), ('infinita', I.script())]:
        (scripts / f'{name}.sk').write_text(text, encoding='utf8')
    (scripts / 'probe.sk').write_text('''function astral_renac(p: player) :: number:
    return {astral.renac::%uuid of {_p}%} ? 0

command /rmcapture <player> <text>:
    executable by: console
    trigger:
        renmaz_marcar(arg-2, true)
        renmaz_capturar(arg-2, arg-1)
        set metadata value "rm.capture.tier" of arg-1 to renmaz_tier(arg-2, 5)

command /rmtest <player> <text>:
    executable by: console
    trigger:
        if arg-2 is "habilita":
            if renmaz_habilita(arg-1) is true:
                add "probe.ok" to scoreboard tags of arg-1
            else:
                remove "probe.ok" from scoreboard tags of arg-1
        else if arg-2 is "tier":
            set metadata value "rm.tier" of arg-1 to renmaz_tier(name of world of arg-1, 1)
        else if arg-2 is "damage":
            loop all living entities in world of arg-1:
                if loop-entity has scoreboard tag "probe.boss":
                    set metadata value "rm.damage" of arg-1 to astral_dano_tier(loop-entity)
''', encoding='utf8')
    mm = plugins / 'MythicMobs/mobs'
    mm.mkdir(parents=True, exist_ok=True)
    (mm / 'probe.yml').write_text('''astral_renmaz_probe:
  Type: ZOMBIE
  Display: "[T4] Probe"
  Health: 12500
  Damage: 5
  BossBar:
    Enabled: true
    Title: Probe
    Range: 32
    Color: PURPLE
    Style: SOLID
  Options:
    NoAI: true
    Despawn: false
    PreventSunburn: true
  Skills:
  - addtag{tag=astral.seen} @self ~onSpawn
  - addtag{tag=probe.boss} @self ~onSpawn
''', encoding='utf8')
    # Real guardian definition and room initializer, without the private visual model.
    from mobs.tanda3b import definitions
    mobs, skills = definitions()
    guardian = next(k for k in mobs if k.startswith('astral_esq_guardian_bosque_'))
    wave = mobs[guardian].copy()
    wave['Options'] = dict(wave['Options'], NoAI=True)
    wave['Skills'] = wave['Skills'][:1]
    (mm / 'guardian.yml').write_text(yaml.safe_dump({guardian: wave}), encoding='utf8')
    init = wave['Skills'][0].split('s=')[1].split('}')[0]
    skill_dir = plugins / 'MythicMobs/skills'
    skill_dir.mkdir(exist_ok=True)
    (skill_dir / 'guardian.yml').write_text(yaml.safe_dump({init: skills[init]}), encoding='utf8')
    (server / 'eula.txt').write_text('eula=true\n')
    (server / 'server.properties').write_text('server-ip=127.0.0.1\nserver-port=0\nonline-mode=false\nlevel-name=world\n'
        'level-type=minecraft:flat\ngenerate-structures=false\nmanagement-server-enabled=false\nview-distance=2\nsimulation-distance=2\n')
    (server / 'spigot.yml').write_text('settings:\n  attribute:\n    maxHealth:\n      max: 1.0E15\n    attackDamage:\n      max: 1.0E15\n')
    packs = server / 'world/datapacks'
    packs.mkdir(parents=True)
    with zipfile.ZipFile(ROOT / 'build/AstralRPG-Items.zip') as src, zipfile.ZipFile(packs / 'AstralRPG-Items.zip', 'w') as dst:
        for name in src.namelist():
            if name not in ('data/minecraft/tags/function/load.json', 'data/minecraft/tags/function/tick.json'):
                dst.writestr(name, src.read(name))
    deps = [*server.joinpath('libraries').rglob('*.jar'), *server.joinpath('versions').rglob('*.jar'), *plugins.glob('*.jar')]
    subprocess.run([str(java), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-encoding', 'UTF-8',
        '-classpath', os.pathsep.join(map(str, deps)), '-d', str(work),
        str(ROOT / 'datapack-src/test_runtime/RenmazProbe.java')], check=True)
    with zipfile.ZipFile(plugins / 'RenmazProbe.jar', 'w') as z:
        for path in (work / 'astraltest').glob('RenmazProbe*.class'):
            z.write(path, 'astraltest/' + path.name)
        z.writestr('plugin.yml', "name: RenmazProbe\nversion: 1\nmain: astraltest.RenmazProbe\napi-version: '26.1.2'\n"
            'depend: [Skript, AstralProgression]\ncommands:\n  renmazprobe: {}\n')
    log = work / 'paper.log'
    with log.open('w', encoding='utf8') as out:
        proc = subprocess.Popen([str(java), '-Xms512M', '-Xmx3G', '-jar', 'paper.jar', '--nogui'], cwd=server,
            stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT, text=True)
        def command(cmd):
            proc.stdin.write(cmd + '\n')
            proc.stdin.flush()
        def until(marker):
            for _ in range(240):
                text = log.read_text(encoding='utf8', errors='replace')
                if marker in text:
                    return
                if proc.poll() is not None:
                    raise RuntimeError('Paper termino: ' + str(log))
                time.sleep(1)
            raise TimeoutError(marker + ': ' + str(log))
        try:
            until('Done (')
            text = log.read_text(encoding='utf8', errors='replace')
            if 'All scripts loaded without errors' not in text:
                raise RuntimeError('Skript no cargo: ' + str(log))
            for cmd, delay in [('setup', 40), ('private', 2), ('normal', 5), ('reborn', 5), ('boss', 2),
                               ('bosscheck', 2), ('late', 7), ('infinite', 5), ('reward', 2), ('leave', 7),
                               ('empty', 1), ('extras', 10), ('claim', 2), ('guardian', 12)]:
                command('renmazprobe ' + cmd)
                time.sleep(delay)
                if cmd == 'guardian':
                    until('RENMAZ guardian terminado')
            command('renmazprobe result')
            until('RENMAZ RESULT')
        finally:
            if proc.poll() is None:
                command('stop')
                proc.wait(timeout=60)
    text = log.read_text(encoding='utf8', errors='replace')
    print('\n'.join(line for line in text.splitlines() if 'RENMAZ ' in line))
    if 'RENMAZ RESULT failures=0' not in text or 'RENMAZ FAIL' in text or 'RENMAZ EXCEPTION' in text:
        raise AssertionError(str(log))
    report = {'checks': text.count('RENMAZ PASS '), 'failures': 0, 'skript_sin_errores': True,
              'guardian_matriz_terminada': 'RENMAZ guardian terminado' in text,
              'guardian_mundos': 11, 'guardian_casos_normal_renacido': 22,
              'paper': '26.1.2', 'progression': '1.9.1', 'encuentros': '1.0.1', 'jugadores': 'NMS simulados; sin cliente real',
              'registros': 'Datapack real, sin load/tick de otros sistemas; sin tickets de mapas privados'}
    (work / 'verificacion-paper.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--java', required=True, type=Path)
    parser.add_argument('--base', required=True, type=Path)
    parser.add_argument('--work', required=True, type=Path)
    args = parser.parse_args()
    run(args.java.resolve(), args.base.resolve(), args.work.resolve())
