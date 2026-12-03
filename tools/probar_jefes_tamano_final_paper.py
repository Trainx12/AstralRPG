"""Ensayo aislado Paper: no toca testsrv ni despliega; logs solo en .local."""
import argparse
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
    sys.path.insert(0,str(ROOT/'datapack-src'))
    from deploy_jefes_tamano_final import generate
    from terceros import privado
    from mobs import tamanos
    import yaml
    outputs = generate()
    server = ROOT/'.local/jefes-final-paper'
    server.mkdir(parents=True,exist_ok=True)
    if (server/'session.lock').exists(): raise RuntimeError('Ensayo ya en curso')
    def independent_copy(src,dest):
        temp=Path(str(dest)+'.probe-copy')
        shutil.copy2(src,temp)
        os.replace(temp,dest)
        return dest
    for folder in ('libraries','versions','cache'):
        shutil.copytree(source/folder,server/folder,dirs_exist_ok=True,copy_function=independent_copy)
    shutil.copy2(source/'paper.jar',server/'paper.jar')
    (server/'eula.txt').write_text('eula=true\n',encoding='utf8')
    (server/'server.properties').write_text('online-mode=false\nserver-ip=127.0.0.1\nserver-port=25589\nview-distance=2\nsimulation-distance=2\nspawn-protection=0\nlevel-type=minecraft:flat\ngenerate-structures=false\n',encoding='utf8')
    plugins = server/'plugins'; plugins.mkdir(exist_ok=True)
    for name in ('bettermodel','mythicmobs'):
        shutil.copy2(source/f'plugins/{name}.jar',plugins/f'{name}.jar')
    shutil.copy2(ROOT/'build/tamanos/AstralTamanos.jar',plugins/'AstralTamanos.jar')
    models = plugins/'BetterModel/models'; models.mkdir(parents=True,exist_ok=True)
    shutil.copy2(ROOT/'datapack-src/mobs/bettermodel_config.yml',models.parent/'config.yml')
    for base in (ROOT/'build/models',privado()/'build/models',privado()/'build/entregas/correcciones-goblin-golems/models'):
        for path in base.glob('*.bbmodel'): shutil.copy2(path,models/path.name)
    shutil.copytree(ROOT/'build/mythicmobs',plugins/'MythicMobs',dirs_exist_ok=True)
    for dest,local in outputs.items():
        path=server/dest; path.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(local,path)
    # El mundo de prueba necesita el mismo predicado usado por los comandos de atributos.
    dp=server/'world/datapacks/probe'
    (dp/'data/astral/predicate').mkdir(parents=True,exist_ok=True)
    (dp/'pack.mcmeta').write_text('{"pack":{"min_format":101,"max_format":101,"description":"Solo ensayo local"}}',encoding='utf8')
    import json
    (dp/'data/astral/predicate/in_sanctuary.json').write_text(json.dumps({'condition':'minecraft:location_check','predicate':{'dimension':'minecraft:santuario_azeroth'}}),encoding='utf8')
    work=ROOT/'.local/jefes-final-probe'; work.mkdir(exist_ok=True)
    deps=[*server.joinpath('libraries').rglob('*.jar'),*server.joinpath('versions').rglob('*.jar'),plugins/'mythicmobs.jar',plugins/'bettermodel.jar']
    subprocess.run([str(java),'-m','jdk.compiler/com.sun.tools.javac.Main','-encoding','UTF-8','-classpath',os.pathsep.join(map(str,deps)),'-d',str(work),str(ROOT/'datapack-src/test_runtime/JefesFinalProbe.java')],check=True)
    with zipfile.ZipFile(plugins/'JefesFinalProbe.jar','w') as z:
        z.write(work/'astraltest/JefesFinalProbe.class','astraltest/JefesFinalProbe.class')
        z.writestr('plugin.yml',"name: JefesFinalProbe\nversion: 1\nmain: astraltest.JefesFinalProbe\napi-version: '26.1.2'\ndepend: [BetterModel, MythicMobs, AstralTamanos]\ncommands:\n  jefesfinalprobe: {}\n")
    cases=[('astral_mina_guardian','skills/mazmorra.yml','MINA_MODELO_astral_mina_guardian'),
           ('astral_santuario_trainx','skills/trainx.yml','TRAINX_MODELO'),
           ('astral_nave_capitan','skills/nave.yml','NAVE_CAP_MODELO'),
           ('astral_cav_jefe_amatista','mobs/cavernas.yml','astral_cav_jefe_amatista'),
           ('astral_fosa_cangrejo','mobs/fosa.yml','astral_fosa_cangrejo'),
           ('astral_vac_ojo','mobs/vacio.yml','astral_vac_ojo'),
           ('astral_cav_arana','mobs/cavernas.yml','astral_cav_arana')]
    log=work/'paper.log'
    with log.open('w',encoding='utf8') as out:
        p=subprocess.Popen([str(java),'-Dterminal.jline=false','-Dterminal.ansi=false','-Xms512M','-Xmx2G','-jar','paper.jar','--nogui'],cwd=server,stdin=subprocess.PIPE,stdout=out,stderr=subprocess.STDOUT,text=True)
        def cmd(c): p.stdin.write(c+'\n'); p.stdin.flush()
        try:
            for _ in range(240):
                if 'For help, type' in log.read_text(encoding='utf8',errors='replace'): break
                if p.poll() is not None: raise RuntimeError('Paper termino: '+str(log))
                time.sleep(1)
            else: raise TimeoutError(str(log))
            time.sleep(7)
            cmd('gamerule minecraft:spawn_mobs false')
            for mid,path,key in cases:
                data=yaml.safe_load((ROOT/'build/mythicmobs'/path).read_text(encoding='utf8'))
                rows=data[key]['Skills']
                expected=next(re.search(r'minecraft:scale base set ([\d.]+)',r)[1] for r in rows if 'minecraft:scale base set' in r)
                cmd(f'jefesfinalprobe {mid} {expected}'); time.sleep(8)
            cmd('jefesfinalprobe result'); time.sleep(1)
        finally:
            if p.poll() is None: cmd('stop'); p.wait(timeout=60)
    text=log.read_text(encoding='utf8',errors='replace')
    print('\n'.join(l for l in text.splitlines() if 'JEFES ' in l or 'AstralTamanos:' in l))
    if f'JEFES RESULT tested={len(cases)} failures=0' not in text or 'JEFES FAIL' in text: raise AssertionError(str(log))
    print('PASS; cliente real y consola remota pendientes. Log privado:',log)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--java',type=Path,required=True)
    parser.add_argument('--source',type=Path,default=ROOT/'.local/testsrv')
    args=parser.parse_args()
    run(args.java.resolve(),args.source.resolve())
