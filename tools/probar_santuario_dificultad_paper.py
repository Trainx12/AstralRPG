"""Banco aislado R2: nunca se conecta al servidor remoto ni modifica el banco original."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import time
import zipfile
import sys
import io
import re
import json
import yaml

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'datapack-src'))


def run(java,base,work,focused=False,dash_patch=None,dash_source=None):
    if not work.resolve().is_relative_to(ROOT/'.local') or work.exists(): raise ValueError('Elegir un banco nuevo dentro de .local')
    server=work/'paper';server.mkdir(parents=True)
    for name in ('libraries','versions','cache'):
        shutil.copytree(base/name,server/name)
    shutil.copy2(base/'paper.jar',server/'paper.jar')
    plugins=server/'plugins';plugins.mkdir()
    for n in ('mythicmobs.jar','bettermodel.jar','skript.jar'):
        shutil.copy2(base/'plugins'/n,plugins/n)
    for name in ('BetterModel','MythicMobs'):
        src=base/'plugins'/name/'.libs'
        if src.exists():shutil.copytree(src,plugins/name/'.libs')
    shutil.copy2(ROOT/'build/santuario-dificultad/AstralEncuentros.jar',plugins/'AstralEncuentros.jar')
    shutil.copy2(ROOT/'build/tamanos/AstralTamanos.jar',plugins/'AstralTamanos.jar')
    models=plugins/'BetterModel/models';models.mkdir(parents=True)
    for f in (ROOT/'build/models').glob('*.bbmodel'): shutil.copy2(f,models/f.name)
    # Modelo de Trainx privado, solo en el banco privado.
    from terceros import privado
    private=privado()/'build/entregas/santuario-dificultad-01-12/models/astral_trainx.bbmodel'
    if private.exists(): shutil.copy2(private,models/private.name)
    shutil.copy2(ROOT/'datapack-src/mobs/bettermodel_config.yml',plugins/'BetterModel/config.yml')
    from mobs.mazmorra import mob_yml,skill_yml,MINA
    from mobs.mazmorras_data import catalog
    from mobs import mythic,trainx
    from mobs.santuario_invocaciones import definitions
    mobs,skills=definitions()
    for sub in ('mobs','skills'):
        (plugins/'MythicMobs'/sub).mkdir(parents=True)
        for f in (ROOT/'build/mythicmobs'/sub).glob('*.yml'):shutil.copy2(f,plugins/'MythicMobs'/sub/f.name)
    (plugins/'MythicMobs/mobs/astral.yml').write_text('\n'.join([mythic.mini_block(k) for k in mythic.MINIS]+
        [mythic.mob_block(k,v) for k,v in mythic.MOBS.items()]),encoding='utf8')
    (plugins/'MythicMobs/skills/astral.yml').write_text(mythic.metaskills(),encoding='utf8')
    (plugins/'MythicMobs/skills/trainx.yml').write_text(trainx.skills_yaml(),encoding='utf8')
    for d in [MINA]+catalog():
        for sub,fun in (('mobs',mob_yml),('skills',skill_yml)):
            (plugins/f'MythicMobs/{sub}/{d["key"]}.yml').write_text(fun(d),encoding='utf8')
    for sub,data in (('mobs',mobs),('skills',skills)):
        (plugins/f'MythicMobs/{sub}/santuario_invocaciones.yml').write_text(yaml.safe_dump(data,allow_unicode=True,sort_keys=False),encoding='utf8')
    (plugins/'MythicMobs/mobs/r2.yml').write_text('''r2_shooter:
  Type: HUSK
  Health: 100000
  Damage: 10
  Options:
    Despawn: false
    NoAI: true
  Skills:
  - addtag{tag=astral.mt5} @self ~onSpawn
''',encoding='utf8')
    # Dependencias de esqueletos/afijos que ya usa la cadena, sin ejecutarlas de nuevo en build compartido.
    for name in ('tanda3a','tanda3b','tanda3c'):
        for sub in ('mobs','skills'):
            src=ROOT/f'build/mythicmobs/{sub}/{name}.yml'
            if src.exists(): shutil.copy2(src,plugins/f'MythicMobs/{sub}/{name}.yml')
    if dash_patch:
        if not dash_source: raise ValueError('--dash-source es obligatorio con --dash-patch')
        # Probar exactamente los YAML privados remotos y el parche r3, solo en el banco.
        for src in (dash_source,dash_patch):
            for sub in ('mobs','skills'):
                for f in (src/sub).glob('*.yml'): shutil.copy2(f,plugins/'MythicMobs'/sub/f.name)
        # Aislar la embestida: conservar su timer y DURO_CHECK, sin otros ataques/movimientos.
        for f in (plugins/'MythicMobs/mobs').glob('*.yml'):
            data=yaml.safe_load(f.read_text(encoding='utf8'))
            if not isinstance(data,dict): continue
            for value in data.values():
                if not isinstance(value,dict): continue
                value['Skills']=[s for s in value.get('Skills',[]) if '~onTimer:' not in s
                    or 'AST_JEFE_DASH_' in s or 'AST_JEFE_DURO_CHECK' in s]
            f.write_text(yaml.safe_dump(data,allow_unicode=True,sort_keys=False),encoding='utf8')
        # Marca de observacion del cuerpo anterior; no cambia condiciones, velocidad ni dano.
        f=plugins/'MythicMobs/skills/astral.yml'
        data=yaml.safe_load(f.read_text(encoding='utf8'))
        for key,value in data.items():
            if key.startswith('AST_JEFE_DASH_BASE_'):
                value['Skills'].insert(0,'addtag{tag=r3.dash.base} @self')
        f.write_text(yaml.safe_dump(data,allow_unicode=True,sort_keys=False),encoding='utf8')
    scripts=plugins/'Skript/scripts';scripts.mkdir(parents=True)
    from gameplay import vida
    # Ruta real de dano y defensa, sin funciones de otros plugins no instalados en este banco.
    (scripts/'astral_dano.sk').write_text(vida(),encoding='utf8')
    # Datapack minimo del banco: funciones REALES de Forja/mob, sin crear dimensiones/mapas.
    original=subprocess.check_output(['git','show','HEAD:build/AstralRPG-Items.zip'],cwd=ROOT)
    with zipfile.ZipFile(io.BytesIO(original)) as z:
        entries={n:z.read(n) for n in z.namelist() if n.startswith(('data/astral/function/tanda2/forja/',
            'data/astral/function/mob/','data/astral/tags/block/','data/astral/tags/entity_type/'))
            or n=='data/astral/predicate/in_sanctuary.json'}
        load='\n'.join(l for l in z.read('data/astral/function/load.mcfunction').decode().splitlines()
                       if l.startswith(('scoreboard objectives add','scoreboard players set')))+'\n'
    with zipfile.ZipFile(ROOT/'build/santuario-dificultad/zz-AstralRPG-Encuentros.zip') as z:
        entries.update({n:z.read(n) for n in z.namelist() if n.startswith('data/astral/function/tanda2/forja/')})
        entries['pack.mcmeta']=z.read('pack.mcmeta')
    entries['data/astral/function/r2/load.mcfunction']=(load+'\nscoreboard objectives add ad.point dummy\nscoreboard objectives add ad.spawn dummy\nscoreboard objectives add astral.solo dummy\n').encode()
    entries['data/minecraft/tags/function/load.json']=b'{"values":["astral:r2/load"]}'
    packs=server/'world/datapacks';packs.mkdir(parents=True)
    with zipfile.ZipFile(packs/'R2-Test.zip','w',zipfile.ZIP_DEFLATED) as z:
        for n,b in entries.items():z.writestr(n,b)
    from mobs.terreno import get
    forja=next(d for d in catalog() if d['key']=='forja');room=forja['rooms'][0]
    conf=plugins/'EncuentrosProbe';conf.mkdir()
    from escala import DANO_MOB
    (conf/'config.yml').write_text(yaml.safe_dump({'dano-t5':DANO_MOB[5], 'forja-arrival':list(room['llegada']),
        'forja-points':[[x,y,z,get(forja['world'],x,y-1,z).removeprefix('minecraft:')] for x,y,z in room['spawn_points']]}),encoding='utf8')
    (server/'eula.txt').write_text('eula=true\n')
    (server/'server.properties').write_text('online-mode=false\nserver-ip=127.0.0.1\nserver-port=0\nlevel-name=world\nlevel-type=minecraft:flat\ngenerator-settings={"layers":[{"block":"minecraft:bedrock","height":1}],"biome":"minecraft:plains"}\nview-distance=2\nsimulation-distance=2\nmanagement-server-enabled=false\n')
    (server/'spigot.yml').write_text('settings:\n  attribute:\n    maxHealth:\n      max: 1000000000000\n    attackDamage:\n      max: 1000000000000\n')
    deps=list((server/'libraries').rglob('*.jar'))+list((server/'versions').rglob('*.jar'))+list(plugins.glob('*.jar'))
    classes=work/'classes';classes.mkdir()
    subprocess.run([str(java),'-m','jdk.compiler/com.sun.tools.javac.Main','-encoding','UTF-8','-classpath',os.pathsep.join(map(str,deps)),'-d',str(classes),str(ROOT/'datapack-src/test_runtime/EncuentrosProbe.java')],check=True)
    with zipfile.ZipFile(plugins/'EncuentrosProbe.jar','w') as z:
        for f in classes.rglob('*.class'): z.write(f,f.relative_to(classes).as_posix())
        z.writestr('plugin.yml',"name: EncuentrosProbe\nversion: 1\nmain: astraltest.EncuentrosProbe\napi-version: '26.1.2'\ndepend: [MythicMobs, BetterModel, AstralEncuentros, AstralTamanos, Skript]\ncommands:\n  encuentrosprobe: {}\n")
    log=work/'paper.log'
    with log.open('w',encoding='utf8') as out:
        p=subprocess.Popen([str(java),'-Xms512M','-Xmx3G','-jar','paper.jar','--nogui'],cwd=server,stdin=subprocess.PIPE,stdout=out,stderr=subprocess.STDOUT,text=True)
        def cmd(s): p.stdin.write(s+'\n');p.stdin.flush()
        try:
            for _ in range(180):
                if 'For help, type' in log.read_text(encoding='utf8',errors='replace'): break
                if p.poll() is not None: raise RuntimeError('Paper termino: '+str(log))
                time.sleep(1)
            else: raise TimeoutError(str(log))
            cmd('mm reload');time.sleep(4)
            if dash_patch:
                cmd('encuentrosprobe regressiondash')
                for _ in range(150):
                    content=log.read_text(encoding='utf8',errors='replace')
                    if 'R3 DONE' in content or 'R2 EXCEPTION' in content: break
                    time.sleep(1)
                else: raise TimeoutError('No termino la prueba de embestida: '+str(log))
                cmd('encuentrosprobe result');time.sleep(2)
            elif focused:
                cmd('encuentrosprobe forja');time.sleep(16)
                cmd('encuentrosprobe result');time.sleep(2)
            else:
                exercise(cmd,log)
        finally:
            if p.poll() is None: cmd('stop');p.wait(timeout=60)
    content=log.read_text(encoding='utf8',errors='replace')
    print('\n'.join(l for l in content.splitlines() if 'R2 ' in l or '[Skript]' in l and ('error' in l.lower() or 'Line ' in l)))
    if 'R2 RESULT failures=0' not in content or 'R2 FAIL' in content or 'R2 EXCEPTION' in content: raise AssertionError(str(log))
    if 'All scripts loaded without errors.' not in content:raise AssertionError('Skript no cargo limpio: '+str(log))
    if focused or dash_patch:
        if dash_patch:
            from santuario_dificultad import OUT,deployment
            checks=int(re.search(r'R2 RESULT failures=0 checks=(\d+)',content)[1])
            (OUT/'verificacion-r3.json').write_text(json.dumps({'checks':checks,'failures':0,
                'paper':'26.1.2-74','mythicmobs':'5.13.0','solo-publico':False,'jefesduros-publico':True,
                'scope':['remote-yaml-patch','timer-240-legacy-sanctuary-and-mina-without-owner',
                         'timer-240-new-jump-with-owner','active-tag-all-11-main-bosses','forest-shaman-exception']},indent=2)+'\n',encoding='utf8')
            (ROOT/'build/deploy/santuario-dificultad-01-12.md').write_text(deployment(),encoding='utf8')
        print('Log privado:',log)
        return
    from santuario_dificultad import OUT,deployment
    checks=int(re.search(r'R2 RESULT failures=0 checks=(\d+)',content)[1])
    (OUT/'verificacion.json').write_text(json.dumps({'checks':checks,'failures':0,
        'paper':'26.1.2-74','mythicmobs':'5.13.0','bettermodel':'3.6.0','skript':'2.17.1',
        'scope':['sizes-0-3-10-chunk','helpers-6-bosses-90s','dash-10-30-60','forja-2-copies-pace-spacing-queue',
                 'solo-duo-trio-tier-plus-one','projectile-through-helper-damage-once']},indent=2)+'\n',encoding='utf8')
    (ROOT/'build/deploy/santuario-dificultad-01-12.md').write_text(deployment(),encoding='utf8')
    print('Log privado:',log)


def exercise(cmd,log):
    cmd('encuentrosprobe setup')
    for _ in range(120):
        content=log.read_text(encoding='utf8',errors='replace')
        if 'R2 READY' in content or 'R2 EXCEPTION' in content: break
        time.sleep(1)
    time.sleep(3);cmd('encuentrosprobe balance');time.sleep(4)
    for distance in (10,30,60):
        cmd(f'encuentrosprobe dash {distance}');time.sleep(3)
    cmd('encuentrosprobe forja');time.sleep(15)
    # Se observan las seis peleas en paralelo al menos 90 segundos.
    for _ in range(85):time.sleep(1)
    cmd('encuentrosprobe projectile');time.sleep(25)
    cmd('encuentrosprobe result');time.sleep(2)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ('java','base','work'):ap.add_argument('--'+key,type=Path,required=True)
    ap.add_argument('--focused-forja',action='store_true')
    ap.add_argument('--dash-patch',type=Path)
    ap.add_argument('--dash-source',type=Path)
    a=ap.parse_args();run(a.java.resolve(),a.base.resolve(),a.work.resolve(),a.focused_forja,a.dash_patch,a.dash_source)
