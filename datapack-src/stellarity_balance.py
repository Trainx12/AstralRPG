"""Compila el complemento propio; no reconstruye ZIPs compartidos ni copia Stellarity."""
import argparse
import hashlib
import json
import os
import subprocess
import zipfile
from pathlib import Path
from stellarity_tiers import rows
from lag_compat import stellarity_patches
from lag_worlds import localize
from lag_cadence import stellar as apply_cadence

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/stellarity'
STAMP = (2026, 11, 26, 0, 0, 0)
PLUGIN = '''name: AstralStellarity
version: 1.3.0
main: astral.stellarity.AstralStellarity
api-version: '26.1.2'
softdepend: [AuraSkills, AstralMesa]
commands:
  stellarity:
    permission: astral.stellarity.admin
permissions:
  astral.stellarity.admin:
    default: op
'''


def defense_patch(text):
    # Nuestro equipo tiene cero armadura vanilla; no descontar la barra visual de las piezas Astral.
    lines = []
    for line in text.splitlines():
        if ('run scoreboard players remove #v astral.tmp' in line or 'run scoreboard players add #bar astral.tmp' in line) and 'custom_data' in line and '.astral.def ' in line and '.astral.stellarity ' not in line:
            slot = line.split('eq.', 1)[1].split('.', 1)[0]
            line = line.replace(' run scoreboard', f' unless data storage astral:tmp eq.{slot}.components."minecraft:custom_data".astral.stellarity run scoreboard', 1)
        lines.append(line)
    return '\n'.join(lines) + '\n'


# Stellarity original (terceros, no va al repo): copia del server en .local para el parche de abajo.
STELLARITY_ZIP = ROOT / '.local/stellarity/Stellarity-5.4.2.zip'
# Lag 01/12/2026: Stellarity leia el NBT de cada gato/gallina/vaca/rana/cerdo/lobo en CADA tick para ver si era
# variante del End. La variante no cambia despues de aparecer: se revisa una sola vez y se marca astral.var_ok.
ANIMAL_VIEJO = ('execute as @e[type=#stellarity:end_variant_animals,tag=!smithed.entity,nbt={variant:"stellarity:end"}] '
                'run function stellarity:entity/animal/convert')
ANIMAL_NUEVO = ('execute as @e[type=#stellarity:end_variant_animals,tag=!smithed.entity,tag=!astral.var_ok] '
                'run function astral:compat/animal_end')


def animal_patch(text):
    assert ANIMAL_VIEJO in text, 'Stellarity cambio entity/main: revisar el parche de animales'
    return text.replace(ANIMAL_VIEJO, ANIMAL_NUEVO)


def generate():
    assert hashlib.sha256(STELLARITY_ZIP.read_bytes()).hexdigest() == '6c42ac245cecd3882ec3fc160d2fdf31a74d88b16a29a6332cd52d3bb8fa498c', 'Stellarity original cambio'
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/'tiers.json').write_text(json.dumps(rows(),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    # player/def sale del datapack ya armado (build.py ya aplica defense_patch). Con la copia de git HEAD el
    # Compat (que carga ultimo) pisaba cambios sin commit de player/def: 01/12 casi apaga Proteccion/Filo por puntaje.
    with zipfile.ZipFile(ROOT/'build/AstralRPG-Items.zip') as z:
        original = z.read('data/astral/function/player/def.mcfunction').decode()
    with zipfile.ZipFile(STELLARITY_ZIP) as z:
        entity_main = z.read('data/stellarity/function/entity/main.mcfunction').decode()
        patches = stellarity_patches(z)
        entity_main = patches.pop('data/stellarity/function/entity/main.mcfunction', entity_main)
        for name in ('kohara/main', 'stellarity/main', 'stellarity/item/main',
                     'stellarity/mechanic/main', 'stellarity/sfx/main', 'stellarity/util/main', 'stellarity/block/main'):
            ns, path = name.split('/', 1)
            path = f'data/{ns}/function/{path}.mcfunction'
            patches[path] = z.read(path).decode('utf8')
    patches['data/stellarity/function/entity/main.mcfunction'] = animal_patch(entity_main)
    with zipfile.ZipFile(STELLARITY_ZIP) as source:
        apply_cadence(patches, source)
    localize(patches, list(patches), 'stellar')
    with zipfile.ZipFile(OUT/'AstralStellarity-Compat.zip','w',zipfile.ZIP_DEFLATED) as z:
        z.writestr(zipfile.ZipInfo('pack.mcmeta',STAMP),json.dumps({'pack':{'min_format':[101,1],'max_format':[101,1],'description':'Compatibilidad propia AstralStellarity: Defensa sin barra vanilla'}}))
        z.writestr(zipfile.ZipInfo('data/astral/function/player/def.mcfunction',STAMP),defense_patch(original))
        for path, body in patches.items():
            z.writestr(zipfile.ZipInfo(path, STAMP), body)
        z.writestr(zipfile.ZipInfo('data/astral/function/compat/animal_end.mcfunction',STAMP),
                   'execute if entity @s[nbt={variant:"stellarity:end"}] run function stellarity:entity/animal/convert\n'
                   'tag @s add astral.var_ok\n')


def menus():
    from guia_ampliacion import menus as guide_menus
    target=OUT/'menus'
    target.mkdir(parents=True,exist_ok=True)
    for name,body in guide_menus({}).items():
        if 'stellarity' in name: (target/(name+'.yml')).write_text(body,encoding='utf8')


def build(jdk, server):
    generate()
    classes=ROOT/'.local/stellarity-classes'
    classes.mkdir(parents=True,exist_ok=True)
    deps=[*server.joinpath('libraries').rglob('*.jar'),*server.joinpath('versions').rglob('*.jar')]
    subprocess.run([str(jdk/('java.exe' if os.name=='nt' else 'java')),'-m','jdk.compiler/com.sun.tools.javac.Main',
        '-encoding','UTF-8','-source','25','-target','25','-nowarn','-classpath',os.pathsep.join(map(str,deps)),
        '-d',str(classes),str(ROOT/'datapack-src/runtime/AstralStellarity.java')],check=True)
    dest=OUT/'AstralStellarity.jar'
    with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted((classes/'astral/stellarity').glob('AstralStellarity*.class')):
            z.writestr(zipfile.ZipInfo(p.relative_to(classes).as_posix(),STAMP),p.read_bytes())
        z.writestr(zipfile.ZipInfo('plugin.yml',STAMP),PLUGIN)
        z.writestr(zipfile.ZipInfo('config.yml',STAMP),'publico: false\n')
        z.writestr(zipfile.ZipInfo('tiers.json',STAMP),(OUT/'tiers.json').read_bytes())
    manifest = OUT/'manifest.json'
    if manifest.is_file():
        data = json.loads(manifest.read_text(encoding='utf8'))
        for entry in data['archivos']:
            entry['sha256'] = hashlib.sha256((ROOT/entry['local']).read_bytes()).hexdigest()
        manifest.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return dest


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--jdk',type=Path)
    a.add_argument('--menus',action='store_true')
    a.add_argument('--server',type=Path,default=ROOT/'.local/testsrv')
    args=a.parse_args()
    if args.jdk: print(build(args.jdk,args.server))
    else: generate()
    if args.menus: menus()
