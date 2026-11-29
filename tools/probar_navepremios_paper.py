"""Paper local aislado: carga real Skript/datapack y prueba de impulso con NMS."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
import zipfile
import sys

ROOT = Path(__file__).resolve().parents[1]


def run(java, base, work):
    if work.exists():
        raise ValueError('Usar un directorio nuevo: no se borra ni reemplaza un ensayo previo.')
    server = work/'paper'; server.mkdir(parents=True)
    for name in ('libraries', 'versions', 'cache'):
        shutil.copytree(base/name, server/name)
    shutil.copy2(base/'paper.jar', server/'paper.jar')
    (server/'eula.txt').write_text('eula=true\n')
    (server/'server.properties').write_text('server-ip=127.0.0.1\nserver-port=25639\nonline-mode=false\nlevel-name=world\nlevel-type=minecraft:flat\ngenerator-settings={"layers":[{"block":"minecraft:bedrock","height":1}],"biome":"minecraft:plains"}\ngenerate-structures=false\nmanagement-server-enabled=false\n')
    plugins=server/'plugins'; plugins.mkdir()
    shutil.copy2(base/'plugins/skript.jar', plugins/'skript.jar')
    scripts=plugins/'Skript/scripts'; scripts.mkdir(parents=True)
    shutil.copy2(ROOT/'build/navepremios/astral_navepremios.sk', scripts/'astral_navepremios.sk')
    # Comando de reclamo REAL generado, con doble de la ruleta (sin Vault/LP).
    # Se conserva validacion, consumo de victoria y el bloque nuevo completos.
    sys.path.insert(0, str(ROOT/'datapack-src'))
    import mazmorras_puntaje
    claim = 'command /astralcofre' + mazmorras_puntaje.script().split('command /astralcofre', 1)[1].split('\nfunction ', 1)[0]
    (scripts/'claim_probe.sk').write_text('''function pz_cofre(p: player, key: text, n: number):
    set metadata value "cofre_previos" of {_p} to true

'''+claim, encoding='utf8')
    packs=server/'world/datapacks'; packs.mkdir(parents=True)
    shutil.copy2(ROOT/'build/navepremios/AstralRPG-NavePremios.zip', packs/'AstralRPG-NavePremios.zip')
    deps=[*server.joinpath('libraries').rglob('*.jar'), *server.joinpath('versions').rglob('*.jar'), plugins/'skript.jar']
    subprocess.run([str(java), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-encoding', 'UTF-8',
        '-classpath', os.pathsep.join(map(str,deps)), '-d', str(work),
        str(ROOT/'datapack-src/test_runtime/NavePremiosProbe.java')],check=True)
    with zipfile.ZipFile(plugins/'NavePremiosProbe.jar','w') as z:
        for p in (work/'astraltest').glob('NavePremiosProbe*.class'):
            z.write(p,'astraltest/'+p.name)
        z.writestr('plugin.yml',"name: NavePremiosProbe\nversion: 1\nmain: astraltest.NavePremiosProbe\napi-version: '26.1.2'\ndepend: [Skript]\ncommands:\n  naveprobe: {}\n")
    log=work/'paper.log'
    with log.open('w',encoding='utf8') as out:
        proc=subprocess.Popen([str(java),'-Xms512M','-Xmx1536M','-jar','paper.jar','--nogui'],cwd=server,stdin=subprocess.PIPE,stdout=out,stderr=subprocess.STDOUT,text=True)
        def command(c): proc.stdin.write(c+'\n'); proc.stdin.flush()
        def until(marker):
            for _ in range(240):
                text=log.read_text(encoding='utf8',errors='replace')
                if marker in text: return
                if proc.poll() is not None: raise RuntimeError('Paper termino: '+str(log))
                time.sleep(1)
            raise TimeoutError(marker+': '+str(log))
        try:
            until('Done (')
            content=re.sub(r'\x1b\[[0-9;]*m','',log.read_text(encoding='utf8',errors='replace'))
            if 'All scripts loaded without errors.' not in content:
                raise RuntimeError('Skript no cargo: '+str(log))
            command('naveprobe');until('NAVE RESULT')
        finally:
            if proc.poll() is None: command('stop');proc.wait(timeout=60)
    content=re.sub(r'\x1b\[[0-9;]*m','',log.read_text(encoding='utf8',errors='replace'))
    print('\n'.join(line for line in content.splitlines() if 'NAVE ' in line))
    assert 'failures=0' in content and not any(s in content for s in ('NAVE FAIL','NAVE EXCEPTION','Encountered','Failed to load','Error loading'))
    # Reinicio real, sin jugadores: el interruptor publico debe seguir guardado.
    persist_log=work/'persist.log'
    with persist_log.open('w',encoding='utf8') as out:
        proc=subprocess.Popen([str(java),'-Xms512M','-Xmx1536M','-jar','paper.jar','--nogui'],cwd=server,stdin=subprocess.PIPE,stdout=out,stderr=subprocess.STDOUT,text=True)
        try:
            for _ in range(180):
                if 'Done (' in persist_log.read_text(encoding='utf8',errors='replace'): break
                if proc.poll() is not None: raise RuntimeError('Paper termino al reiniciar')
                time.sleep(1)
            else: raise TimeoutError('Reinicio local')
            command('naveprobe persist')
            for _ in range(30):
                if 'NAVE PERSIST' in persist_log.read_text(encoding='utf8',errors='replace'): break
                time.sleep(1)
            else: raise TimeoutError('Prueba de persistencia')
        finally:
            if proc.poll() is None: command('stop');proc.wait(timeout=60)
    content=persist_log.read_text(encoding='utf8',errors='replace')
    print('\n'.join(line for line in content.splitlines() if 'NAVE ' in line))
    assert 'NAVE PERSIST failures=0' in content and 'NAVE FAIL' not in content


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--java',type=Path,required=True);p.add_argument('--base',type=Path,required=True)
    p.add_argument('--work',type=Path,required=True)
    a=p.parse_args();run(a.java.resolve(),a.base.resolve(),a.work.resolve())
