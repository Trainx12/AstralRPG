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

# Catalogo anterior (usado mientras balance-nuevo-publico=false para jugadores que no son ByTrainx).
TABLA_VIEJA = {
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

# Balance nuevo 2b + 2c (oculto tras balance-nuevo-publico=false):
# Valores finales al Nv 100 en rareza nativa; defensa en PORCENTAJE; inicio en 20% al desbloquear.
# Cada especie tiene 3 habilidades escalables (Comun=1 [Nv1], Rara=2 [Nv25], Epica/Legendaria=3 [Nv50])
# + 1 habilidad especial unica SOLO en Legendaria (ESPECIALES_LEGENDARIAS, Nv50).
TABLA = {
 'llamita': ('todo', {'velocidad':10,'vida':4}, [
     ('caida','Paso firme',50,'% menos dano de caida'),
     ('trote','Trote ligero',15,'% velocidad fuera de pelea'),
     ('alforja','Alforja prospera',10,'% XP de todas las skills'),
 ]),
 'hondero': ('combate', {'flechas':5,'velocidad':5}, [
     ('lejano','Tiro certero',15,'% dano a mas de 10 bloques'),
     ('carcaj','Carcaj ligero',25,'% ahorro de flechas'),
     ('punteria','Ojo de honda',12,'% dano extra desde >15 bloques'),
 ]),
 'desierto': ('mineria', {'minado':8,'defensa':3}, [
     ('fuego','Arena caliente',40,'% menos fuego/lava'),
     ('horno','Calor del desierto',20,'% fundir menas al picar'),
     ('dunas','Piel de duna',10,'% menos dano en minas/Nether'),
 ]),
 'pradera': ('agricultura', {'suerte':5,'vida':4}, [
     ('cosecha','Cosecha',25,'% cosecha doble'),
     ('fertil','Tierra fertil',30,'% replantar cultivos maduros'),
     ('brisa','Brisa de campo',15,'% XP de Agricultura y Tala'),
 ]),
 'sabana': ('todo', {'velocidad':8,'plata':8}, [
     ('diaxp','Sol de la sabana',12,'% XP de dia'),
     ('estampida','Estampida',10,'% dano melee corriendo'),
     ('calidez','Botin solar',10,'% plata extra de mobs de dia'),
 ]),
 'ghastito': ('magia', {'mana':10,'regen_mana':5}, [
     ('nube','Nube',100,'% menos dano de caida'),
     ('lagrima','Lagrima',15,'% curacion bajo 30% vida (90 s)'),
     ('vapor','Velo de vapor',10,'% dano magico sobre 70% mana'),
 ]),
 'canonero': ('combate', {'dano':6,'defensa':4}, [
     ('polvora','Polvora',10,'% explosion de 30% del golpe'),
     ('jefes','Municion',10,'% dano a jefes'),
     ('blindaje','Casco reforzado',12,'% menos dano de explosiones/proyectiles'),
 ]),
 'saqueador': ('combate', {'suerte':6,'plata':10}, [
     ('botin','Botin',15,'% plata de mobs'),
     ('raro','Ojo de saqueador',10,'% duplicar drop Astral'),
     ('avaro','Golpe certero',8,'% dano a elites y mobs con mas vida'),
 ]),
 'jungla': ('combate', {'velocidad':8,'dano':5}, [
     ('salto','Salto de liana',30,'% altura de salto'),
     ('emboscada','Emboscada',15,'% primer golpe a un mob'),
     ('depredador','Instinto salvaje',4,'% vida al matar un mob (3 s)'),
 ]),
 'frondoso': ('agricultura', {'vida':6,'regen_vida':20}, [
     ('fotosintesis','Fotosintesis',2.5,'% vida / 5 s de dia'),
     ('raices','Raices',25,'% resistencia al empuje'),
     ('savia','Savia vital',10,'% curacion recibida'),
 ]),
 'nieve': ('mineria', {'defensa':5,'minado':6}, [
     ('frio','Frio',2,'s Lentitud II (25% golpe, sin jefes)'),
     ('escarcha','Escarcha',10,'% mineral doble en minas'),
     ('glaciar','Coraza helada',10,'% menos dano de mobs lentos/frio'),
 ]),
 'pantano': ('pesca', {'vida':6,'suerte':5}, [
     ('branquias','Branquias',100,'% ahorro de aire'),
     ('agua','Pantano',15,'% dano en agua/oceano'),
     ('anzuelo','Anzuelo fangoso',15,'% XP de Pesca'),
 ]),
 'bombardero': ('combate', {'dano':8,'defensa':6}, [
     ('detonacion','Detonacion',20,'% vida del vencido en explosion'),
     ('musgo','Musgo',8,'% menos dano de mobs'),
     ('esquirlas','Esquirlas musgosas',10,'% dano contra grupos (2+ mobs)'),
 ]),
 'encapuchado': ('combate', {'velocidad':12,'dano':8}, [
     ('sigilo','Sigilo',20,'% critico por espalda'),
     ('astucia','Astucia',10,'% esquivar mobs'),
     ('sombra','Paso sombrio',25,'% proximo golpe tras esquivar (4 s)'),
 ]),
 'micelio': ('magia', {'mana':15,'magia':8}, [
     ('esporas','Esporas',5,'s veneno magico (sin jefes)'),
     ('simbiosis','Simbiosis',10,'% regen mana'),
     ('micorriza','Micorriza',12,'% dano magico a enemigos con estado'),
 ]),
 'honguito': ('mineria', {'minado':10,'suerte':8}, [
     ('mineral','Hongo minero',12,'% mineral doble'),
     ('esporas_oro','Esporas de oro',10,'% plata al vender minerales de minas'),
     ('vetas','Olfato de vetas',15,'% XP de Mineria'),
 ]),
 'brujita': ('magia', {'mana':20,'magia':12,'regen_mana':10}, [
     ('estelar','Pocion estelar',40,'% proxima magia (60 s)'),
     ('escoba','Escoba',20,'% ahorro mana'),
     ('constelacion','Constelacion',10,'% maximo; 1% / 10 Hechiceria'),
 ]),
 'fenix': ('todo', {'vida':12,'dano':6,'defensa':8}, [
     ('llama','Llama',4,'s fuego (sin jefes)'),
     ('pluma_ignea','Pluma ignea',35,'% menos fuego y +10% dano a quemados'),
     ('cenizas','Cenizas',20,'% dano por 10 s tras rescate/bajo 40% vida'),
 ]),
}

# Habilidades especiales UNICAS de Legendaria (1 por especie, activas solo si rareza=legendary y Nv>=50).
ESPECIALES_LEGENDARIAS = {
 'llamita': ('caravana','Caravana Astral',20,'% escudo (45 s) y +15% vel. en movimiento'),
 'hondero': ('rafaga','Rafaga de Guijarros',60,'% golpe extra cada 4o proyectil + vel.'),
 'desierto': ('tormenta_arena','Tormenta de Arena',25,'% reflejo y ceguera en area al recibir golpe (12 s)'),
 'pradera': ('abundancia','Bendicion de la Pradera',8,'% triple cosecha/tala + saciedad y +5% vida'),
 'sabana': ('zenit','Cenit Eterno',20,'% vel. 3 s al matar + bonus solares siempre activos'),
 'ghastito': ('aura_nube','Flotacion Celestial',40,'% onda arcana y hechizo gratis cada 25 s'),
 'canonero': ('salva','Salva de Canon',50,'% bala explosiva segura cada 5o golpe (6 s)'),
 'saqueador': ('tesoro_saqueo','Boveda del Saqueador',6,'% doble oro en mobs (+25% oro garantizado en jefes)'),
 'jungla': ('frenesi_jungla','Frenesi de la Selva',20,'% dano y +15% vel. en racha (hasta 5 cargas)'),
 'frondoso': ('brote_eterno','Corazon del Bosque',10,'% menos dano y +3% vida/2 s bajo 50% vida'),
 'nieve': ('ventisca','Ventisca Cristalina',35,'% explosion helada a ralentizados/jefes (8 s)'),
 'pantano': ('marea_oscura','Senor del Pantano',20,'% pesca doble y +15% reduccion en agua'),
 'bombardero': ('cadena_explosiva','Detonacion en Cadena',15,'% curacion y explosion protectora bajo 25% vida (60 s)'),
 'encapuchado': ('ejecucion','Ejecucion Fantasma',30,'% dano bajo 35% vida (+15% jefes) y sigilo al matar'),
 'micelio': ('plaga_arcana','Nube de Micelio',30,'% esporas arcanas en area + 15% mana (6 s)'),
 'honguito': ('fortuna_total','Fortuna del Honguito',10,'% de TODA la plata ganada (sin /pay ni /ah)'),
 'brujita': ('eclipse_arcano','Grimorio Estelar',35,'% estrella arcana cada 3er hechizo (-5 s Pocion)'),
 'fenix': ('renacer','Renacer',4,'min recarga al 100 (10 min al 50): salva bajo 30% vida'),
}

MULT = dict(common=1.0, rare=1.5, epic=2.0, legendary=3.0)
RAREZA_XP_NUEVO = dict(common=1.0, rare=2.2, epic=5.0, legendary=11.0)
RAREZA_XP_VIEJO = dict(common=1.0, rare=1.6, epic=2.7, legendary=4.5)
GACHA_RAREZAS = dict(common=80.0, rare=17.0, epic=2.9, legendary=0.1)
XP_PESO_SKILL = {
    'fighting': 1.0, 'archery': 1.0, 'defense': 1.0,
    'sorcery': 1.0, 'alchemy': 1.0, 'enchanting': 1.0,
    'mining': 0.4, 'excavation': 0.4,
    'foraging': 0.6, 'farming': 0.6, 'fishing': 0.6,
    'default': 0.6,
}

def _build_pets(table, include_legendary=True):
    pets = {}
    rar_min = ('common', 'rare', 'epic')
    for pid, name, rarity, *_ in [*PETS, ('fenix','Fenix','legendary')]:
        tipo, stats, skills = table[pid]
        entry = {
            'nombre': name,
            'rareza': rarity,
            'tipo': tipo,
            'atributos': {k: v / (100 * MULT[rarity]) for k, v in stats.items()},
            'habilidades': {
                k: {
                    'nombre': n,
                    'por-nivel': v / (100 * MULT[rarity]),
                    'unidad': u,
                    'desde': (1, 25, 50)[i],
                    'rareza-min': rar_min[i],
                }
                for i, (k, n, v, u) in enumerate(skills)
            },
        }
        if include_legendary:
            ek, en, ev, eu = ESPECIALES_LEGENDARIAS[pid]
            entry['especial-legendaria'] = {
                'clave': ek,
                'nombre': en,
                'valor': ev,
                'unidad': eu,
                'desde': 50,
            }
        pets[pid] = entry
    return pets

def config():
    total = sum(CURVA)
    return {
        'publico': False,
        'ui_nueva_publica': False,
        'balance-nuevo-publico': False,
        # Ritmo nuevo: Comun 10h, Rara 22h, Epica 50h, Legendaria 110h (rareza-xp 1/2.2/5/11).
        'xp-multiplicador': total / (10 * 3600),
        'xp-multiplicador-viejo': total / (25 * 3600),
        # Tope por minuto (publico y urgente para todas las skills y fuentes).
        'xp-tope-por-minuto': round(total / (10 * 60), 2),
        'xp-tope-por-minuto-viejo': round(total / (25 * 60), 2),
        'xp-margen-tope': 1.05,
        'xp-peso-skill': dict(XP_PESO_SKILL),
        'xp-referencia-por-segundo': 1.0,
        'curva': CURVA,
        'rareza-xp': dict(RAREZA_XP_NUEVO),
        'rareza-xp-viejo': dict(RAREZA_XP_VIEJO),
        'rareza-bonus': dict(MULT),
        'gacha-rarezas': dict(GACHA_RAREZAS),
        'gacha-compensacion-legendaria': 100000,
        'fusion-cantidad': 4,
        'titulo': '&8Mascotas Astrales',
        'mascotas': _build_pets(TABLA, include_legendary=True),
        'mascotas-viejo': _build_pets(TABLA_VIEJA, include_legendary=False),
    }

PLUGIN = """name: AstralMascotas
version: 1.1.1
main: astral.AstralMascotas
api-version: '26.1.2'
depend: [AuraSkills, MythicMobs]
softdepend: [Skript, DeluxeMenus, LuckPerms, CrazyAuctions, AstralGemas, AstralDefensaXP, Vault, Essentials, EconomyShopGUI]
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
                z.writestr(zipfile.ZipInfo(p.relative_to(tmp).as_posix(),(2026,12,8,0,0,0)),p.read_bytes())
            for name, data in [('plugin.yml',PLUGIN),('config.yml',cfg)]:
                z.writestr(zipfile.ZipInfo(name,(2026,12,8,0,0,0)),data.encode('utf8'))
    return dest

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--jdk',required=True)
    ap.add_argument('--server',default=str(ROOT/'.local/testsrv'))
    a=ap.parse_args()
    print(build(a.jdk,a.server))
