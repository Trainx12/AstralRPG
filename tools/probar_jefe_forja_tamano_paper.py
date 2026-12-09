"""Ensayo aislado Paper (08/12): jefe de la Forja y resto de jefes con dos clientes NMS,
red de seguridad AstralTamanos 1.4.0 y ayudantes del Santuario (T5/T10). No despliega ni toca testsrv."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def run(java, source):
    sys.path.insert(0, str(ROOT / 'datapack-src'))
    from deploy_jefe_forja_tamano_08_12 import generate
    from terceros import privado
    import yaml

    outputs = generate()
    server = ROOT / '.local/jefe-forja-paper'
    if server.exists():
        if (server / 'session.lock').exists():
            raise RuntimeError('Ensayo ya en curso')
        shutil.rmtree(server, ignore_errors=True)
    server.mkdir(parents=True, exist_ok=True)

    for folder in ('libraries', 'versions', 'cache'):
        shutil.copytree(source / folder, server / folder, dirs_exist_ok=True)
    shutil.copy2(source / 'paper.jar', server / 'paper.jar')
    (server / 'eula.txt').write_text('eula=true\n', encoding='utf8')
    (server / 'server.properties').write_text(
        'online-mode=false\nserver-ip=127.0.0.1\nserver-port=25592\nview-distance=4\n'
        'simulation-distance=4\nspawn-protection=0\nlevel-type=minecraft:flat\ngenerate-structures=false\n',
        encoding='utf8',
    )
    spigot_src = source / 'spigot.yml'
    if spigot_src.exists():
        spigot_cfg = yaml.safe_load(spigot_src.read_text(encoding='utf8')) or {}
    else:
        spigot_cfg = {}
    attrs = spigot_cfg.setdefault('settings', {}).setdefault('attribute', {})
    attrs.setdefault('maxHealth', {})['max'] = 1.0e12
    attrs.setdefault('attackDamage', {})['max'] = 1.0e12
    (server / 'spigot.yml').write_text(yaml.safe_dump(spigot_cfg, sort_keys=False), encoding='utf8')

    plugins = server / 'plugins'
    plugins.mkdir(exist_ok=True)
    for name in ('bettermodel', 'mythicmobs'):
        shutil.copy2(source / f'plugins/{name}.jar', plugins / f'{name}.jar')
    shutil.copy2(ROOT / 'build/tamanos/AstralTamanos.jar', plugins / 'AstralTamanos.jar')

    models = plugins / 'BetterModel/models'
    models.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / 'datapack-src/mobs/bettermodel_config.yml', models.parent / 'config.yml')
    for base in (ROOT / 'build/models', privado() / 'build/models', privado() / 'build/entregas/correcciones-goblin-golems/models'):
        if base.exists():
            for path in base.glob('*.bbmodel'):
                shutil.copy2(path, models / path.name)

    shutil.copytree(ROOT / 'build/mythicmobs', plugins / 'MythicMobs', dirs_exist_ok=True)
    for dest, local in outputs.items():
        path = server / dest
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(local, path)
    shutil.copy2(ROOT / 'build/cazas/cazas.yml', plugins / 'MythicMobs/mobs/cazas.yml')

    # Datapack real completo (para que minecraft:load y astral:mob/nombre carguen sin referencias rotas)
    dp = server / 'world/datapacks/astral-probe'
    with zipfile.ZipFile(ROOT / 'build/AstralRPG-Items.zip') as z:
        z.extractall(dp)
    load_p = dp / 'data/astral/function/load.mcfunction'
    txt = load_p.read_text(encoding='utf8')
    if 'astral.renmaz' not in txt:
        load_p.write_text(txt + '\nscoreboard objectives add astral.renmaz dummy\n', encoding='utf8')

    work = ROOT / '.local/jefe-forja-probe'
    work.mkdir(parents=True, exist_ok=True)
    deps = [*server.joinpath('libraries').rglob('*.jar'), *server.joinpath('versions').rglob('*.jar'),
            plugins / 'mythicmobs.jar', plugins / 'bettermodel.jar']
    subprocess.run(
        [str(java), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-encoding', 'UTF-8',
         '-classpath', os.pathsep.join(map(str, deps)), '-d', str(work),
         str(ROOT / 'datapack-src/test_runtime/JefeForjaProbe.java')],
        check=True,
    )
    with zipfile.ZipFile(plugins / 'JefeForjaProbe.jar', 'w') as z:
        for c in (work / 'astraltest').glob('*.class'):
            z.write(c, f'astraltest/{c.name}')
        z.writestr('plugin.yml',
                   "name: JefeForjaProbe\nversion: 1\nmain: astraltest.JefeForjaProbe\napi-version: '26.1.2'\n"
                   "depend: [BetterModel, MythicMobs, AstralTamanos]\ncommands:\n  jefeforjaprobe: {}\n")

    def expected_scale(path, key):
        data = yaml.safe_load((ROOT / path).read_text(encoding='utf8'))
        rows = data[key]['Skills']
        return next((re.search(r'minecraft:scale base set ([\d.]+)', r)[1] for r in rows if 'minecraft:scale base set' in r), '1.0')

    cases = [
        # (mob_id, yaml_path, key, two_clients)
        ('astral_forja_golem_forja', 'build/mythicmobs/skills/astral.yml', 'AST_MODEL_astral_golem_forja_mazmorra', True),
        ('astral_bosque_chaman', 'build/mythicmobs/skills/astral.yml', 'AST_MODEL_astral_chaman_bosque', True),
        ('astral_tumba_momia', 'build/mythicmobs/skills/astral.yml', 'AST_MODEL_astral_momia', False),
        ('astral_cumbre_yeti', 'build/mythicmobs/skills/astral.yml', 'AST_MODEL_astral_yeti_cumbre', False),
        ('astral_mina_guardian', 'build/mythicmobs/skills/mazmorra.yml', 'MINA_MODELO_astral_mina_guardian', False),
        ('astral_nave_capitan', 'build/mythicmobs/skills/nave.yml', 'NAVE_CAP_MODELO', True),
        ('astral_nave_ojo', 'build/mythicmobs/mobs/nave.yml', 'astral_nave_ojo', False),
        ('astral_golem_bosque_infinita', 'build/mythicmobs/mobs/correcciones-goblin.yml', 'astral_golem_bosque_infinita', False),
        ('astral_golem_hielo_infinita', 'build/mythicmobs/mobs/correcciones-goblin.yml', 'astral_golem_hielo_infinita', False),
        ('astral_golem_cristal_infinita', 'build/mythicmobs/mobs/correcciones-goblin.yml', 'astral_golem_cristal_infinita', False),
        ('astral_golem_forja_ancestral', 'build/mythicmobs/skills/astral.yml', 'AST_MODEL_astral_golem_forja_ancestral_mundo', True),
        ('astral_momia_ancestral', 'build/mythicmobs/skills/astral.yml', 'AST_MODEL_astral_momia_ancestral_mundo', False),
        ('astral_yeti_ancestral', 'build/mythicmobs/skills/astral.yml', 'AST_MODEL_astral_yeti_ancestral_mundo', False),
        ('astral_cangrejo_ancestral', 'build/mythicmobs/skills/astral.yml', 'AST_MODEL_astral_cangrejo_ancestral_mundo', False),
        ('astral_chaman_ancestral', 'build/mythicmobs/skills/astral.yml', 'AST_MODEL_astral_chaman_ancestral_mundo', False),
        ('astral_rey_colmena', 'build/cazas/cazas.yml', 'astral_rey_colmena', False),
        ('astral_lobo_eclipse', 'build/cazas/cazas.yml', 'astral_lobo_eclipse', False),
        ('astral_senor_brasas', 'build/cazas/cazas.yml', 'astral_senor_brasas', True),
        ('astral_coloso_vacio', 'build/cazas/cazas.yml', 'astral_coloso_vacio', False),
    ]

    log = work / 'paper.log'
    with log.open('w', encoding='utf8') as out:
        p = subprocess.Popen(
            [str(java), '-Dterminal.jline=false', '-Dterminal.ansi=false', '-Xms512M', '-Xmx2G', '-jar', 'paper.jar', '--nogui'],
            cwd=server, stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT, text=True,
        )
        def cmd(c): p.stdin.write(c + '\n'); p.stdin.flush()
        def wait_for(marker, timeout=30):
            deadline = time.time() + timeout
            while time.time() < deadline:
                if marker in log.read_text(encoding='utf8', errors='replace'):
                    return
                if p.poll() is not None:
                    raise RuntimeError('Paper termino inesperadamente: ' + str(log))
                time.sleep(0.25)
            raise TimeoutError(f'Timeout esperando {marker} en {log}')
        try:
            wait_for('For help, type', timeout=240)
            time.sleep(5)
            cmd('gamerule minecraft:spawn_mobs false')
            cmd('jefeforjaprobe setup')
            time.sleep(2)
            for mid, path, key, two in cases:
                exp = expected_scale(path, key)
                cmd(f'jefeforjaprobe boss {mid} {exp}' + (' clients' if two else ''))
                wait_for(f'FORJA_PROBE STEP_DONE {mid}', timeout=25)
            cmd('jefeforjaprobe rescale')
            wait_for('FORJA_PROBE STEP_DONE rescale', timeout=25)
            cmd('jefeforjaprobe santuario_adds')
            wait_for('FORJA_PROBE STEP_DONE santuario_adds', timeout=25)
            cmd('jefeforjaprobe result')
            wait_for('FORJA_PROBE RESULT ', timeout=15)
            time.sleep(1)
        finally:
            if p.poll() is None:
                cmd('stop')
                p.wait(timeout=60)

    text = log.read_text(encoding='utf8', errors='replace')
    print('\n'.join(l for l in text.splitlines() if 'FORJA_PROBE ' in l or 'AstralTamanos:' in l or 'CreateEntityTrackerEvent' in l))
    m = re.search(r'FORJA_PROBE RESULT checks=(\d+) failures=(\d+)', text)
    if not m or int(m.group(2)) != 0 or 'FORJA_PROBE FAIL' in text:
        raise AssertionError(f'Fallo ensayo Paper: {log}')
    print(f'PASS ({m.group(1)} comprobaciones, 0 fallos). Log privado: {log}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--java', type=Path, required=True)
    parser.add_argument('--source', type=Path, default=ROOT / '.local/testsrv')
    args = parser.parse_args()
    run(args.java.resolve(), args.source.resolve())
