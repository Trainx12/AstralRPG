"""Mascotas comerciables; genera config y compila AstralMascotas (Paper 26.1.2 / Java 25)."""
import argparse
import os
import subprocess
import tempfile
import shutil
import zipfile
from pathlib import Path
import yaml
from terceros import PETS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/mascotas-hypixel'
# Forma de la curva comun, primeros 99 incrementos. Datos numericos:
# https://raw.githubusercontent.com/NotEnoughUpdates/NotEnoughUpdates-REPO/master/constants/pets.json
CURVA = [100,110,120,130,145,160,175,190,210,230,250,275,300,330,360,400,440,490,540,600,
         660,730,800,880,960,1050,1150,1260,1380,1510,1650,1800,1960,2130,2310,2500,2700,2920,
         3160,3420,3700,4000,4350,4750,5200,5700,6300,7000,7800,8700,9700,10800,12000,13300,
         14700,16200,17800,19500,21300,23200,25200,27400,29800,32400,35200,38200,41400,44800,
         48400,52200,56200,60400,64800,69400,74200,79200,84700,90700,97200,104200,111700,
         119700,128200,137200,146700,156700,167700,179700,192700,206700,221700,237700,254700,
         272700,291700,311700,333700,357700,383700]

# Valores finales al 100 en rareza nativa; el YAML los normaliza por nivel y rareza.
# Habilidades: clave, nombre, valor final, unidad. Segunda desde nv25, tercera nv50.
TABLA = {
 'llamita': ('todo', {'velocidad':10,'vida':4}, [('caida','Paso firme',30,'% menos dano de caida')]),
 'hondero': ('combate', {'flechas':5,'velocidad':5}, [('lejano','Tiro certero',10,'% dano a mas de 10 bloques')]),
 'desierto': ('mineria', {'minado':8,'defensa':10}, [('fuego','Arena caliente',40,'% menos fuego/lava')]),
 'pradera': ('agricultura', {'suerte':5,'vida':4}, [('cosecha','Cosecha',10,'% cosecha doble')]),
 'sabana': ('todo', {'velocidad':8,'plata':3}, [('diaxp','Sol de la sabana',5,'% XP de dia')]),
 'ghastito': ('magia', {'mana':10,'regen_mana':5}, [('nube','Nube',100,'% menos dano de caida'),('lagrima','Lagrima',10,'% curacion bajo 30% vida (120 s)')]),
 'canonero': ('combate', {'dano':6,'defensa':15}, [('polvora','Polvora',10,'% explosion de 30% del golpe'),('jefes','Municion',5,'% dano a jefes')]),
 'saqueador': ('combate', {'suerte':6,'plata':5}, [('botin','Botin',8,'% plata de mobs'),('raro','Ojo de saqueador',5,'% duplicar drop Astral')]),
 'jungla': ('combate', {'velocidad':8,'dano':5}, [('salto','Salto de liana',30,'% altura de salto'),('emboscada','Emboscada',15,'% primer golpe a un mob')]),
 'frondoso': ('agricultura', {'vida':6,'regen_vida':20}, [('fotosintesis','Fotosintesis',1,'% vida / 5 s de dia'),('raices','Raices',10,'% resistencia al empuje')]),
 'nieve': ('mineria', {'defensa':20,'minado':6}, [('frio','Frio',1,'s lentitud (sin jefes)'),('escarcha','Escarcha',5,'% mineral doble en minas')]),
 'pantano': ('pesca', {'vida':6,'suerte':5}, [('branquias','Branquias',100,'% ahorro de aire'),('agua','Pantano',10,'% dano en agua/oceano')]),
 'bombardero': ('combate', {'dano':8,'defensa':25}, [('detonacion','Detonacion',20,'% vida del vencido en explosion'),('musgo','Musgo',8,'% menos dano de mobs')]),
 'encapuchado': ('combate', {'velocidad':12,'dano':8}, [('sigilo','Sigilo',20,'% critico por espalda'),('astucia','Astucia',10,'% esquivar mobs')]),
 'micelio': ('magia', {'mana':15,'magia':8}, [('esporas','Esporas',3,'s veneno magico (sin jefes)'),('simbiosis','Simbiosis',10,'% regen mana')]),
 'honguito': ('mineria', {'minado':10,'suerte':8}, [('mineral','Hongo minero',8,'% mineral doble'),('cura_mina','Esporas curativas',1,'% chance de curar 5% al minar')]),
 'brujita': ('magia', {'mana':20,'magia':12,'regen_mana':10}, [('estelar','Pocion estelar',40,'% proxima magia (60 s)'),('escoba','Escoba',20,'% ahorro mana'),('constelacion','Constelacion',10,'% maximo; 1% / 10 Hechiceria')]),
 'fenix': ('todo', {'vida':12,'dano':6,'defensa':30}, [('renacer','Renacer',4,'min recarga al 100 (10 min al 1)'),('llama','Llama',2,'s fuego (sin jefes)'),('cenizas','Cenizas',20,'% dano por 10 s tras rescate')]),
}
MULT = dict(common=1, rare=1.5, epic=2, legendary=3)

def config():
    pets = {}
    for pid, name, rarity, *_ in [*PETS, ('fenix','Fenix','legendary')]:
        tipo, stats, skills = TABLA[pid]
        pets[pid] = {'nombre':name,'rareza':rarity,'tipo':tipo,
                     'atributos':{k:v/(100*MULT[rarity]) for k,v in stats.items()},
                     'habilidades':{k:{'nombre':n,'por-nivel':v/(100*MULT[rarity]),'unidad':u,
                                        'desde':(1,25,50)[i]} for i,(k,n,v,u) in enumerate(skills)}}
    return {'publico':False,'xp-multiplicador':sum(CURVA)/(25*3600),
            'xp-referencia-por-segundo':1.0, 'curva':CURVA,
            'rareza-xp':dict(common=1,rare=1.6,epic=2.7,legendary=4.5),
            'rareza-bonus':MULT, 'titulo':'&8Mascotas Astrales', 'mascotas':pets}

PLUGIN = """name: AstralMascotas
version: 1.0.0
main: astral.AstralMascotas
api-version: '26.1.2'
depend: [AuraSkills, MythicMobs]
softdepend: [Skript, DeluxeMenus, LuckPerms, CrazyAuctions, AstralGemas, AstralDefensaXP]
commands:
  mascotas: {}
  mascotasnuevas:
    permission: astral.mascotas.admin
  mascotaadmin:
    permission: astral.mascotas.admin
permissions:
  astral.mascotas.admin:
    default: op
"""

def build(jdk, server):
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = yaml.safe_dump(config(), allow_unicode=True, sort_keys=False)
    (OUT/'config.yml').write_text(cfg, encoding='utf8')
    deps = [*Path(server).joinpath('libraries').rglob('*.jar'), *Path(server).joinpath('plugins').glob('*.jar')]
    work = ROOT/'.local/mascotas-build'
    work.mkdir(parents=True, exist_ok=True)
    # Copias propias: algunos respaldos Windows permiten leer el JAR pero no resolver
    # su ruta real al cerrar zipfs de javac. No cambiar permisos del respaldo.
    copied = work/'deps'
    copied.mkdir(exist_ok=True)
    for n,p in enumerate(deps):
        target=copied/f'{n}-{p.name}'
        if not target.exists() or target.stat().st_size!=p.stat().st_size:
            shutil.copyfile(p,target)
        deps[n]=target
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        subprocess.run([str(Path(jdk)/'java.exe' if os.name=='nt' else Path(jdk)/'java'),
            '-m','jdk.compiler/com.sun.tools.javac.Main','-encoding','UTF-8','--release','25',
            '-classpath',os.pathsep.join(map(str,deps)),'-d',tmp,
            str(ROOT/'datapack-src/runtime/AstralMascotas.java')],check=True)
        dest = OUT/'AstralMascotas.jar'
        with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
            for p in sorted(Path(tmp).rglob('*.class')):
                z.writestr(zipfile.ZipInfo(p.relative_to(tmp).as_posix(),(2026,12,7,0,0,0)),p.read_bytes())
            for name, data in [('plugin.yml',PLUGIN),('config.yml',cfg)]:
                z.writestr(zipfile.ZipInfo(name,(2026,12,7,0,0,0)),data.encode('utf8'))
    return dest

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--jdk',required=True)
    ap.add_argument('--server',default=str(ROOT/'.local/testsrv'))
    a=ap.parse_args()
    print(build(a.jdk,a.server))
