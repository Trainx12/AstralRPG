"""Ronda 2, 01/12: entrega aislada, sin regenerar el ZIP compartido ni configs privadas."""
from pathlib import Path
import argparse
import os
import re
import subprocess
import zipfile
import hashlib
import json
import yaml

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / 'datapack-src'
OUT = ROOT / 'build/santuario-dificultad'
# Balance oculto por copia; constantes de ajuste (el dano se aplica una vez en gameplay).
SOLO_VIDA, SOLO_DANO, SOLO_OLEADA = 2.0, 1.4, 1.5
DUO_VIDA, DUO_DANO = 1.2, 1.1
SANTUARIO_DANO = 1.15
TRAINX_DANO = {36: 40, 28: 31, 72: 79, 45: 50, 30: 33}
VERSION = '1.0.1'


def damage_functions():
    lines = ['function astral_encuentro_factor(e: entity) :: number:', '    set {_k} to 1',
             '    if {_e} has scoreboard tag "astral.solo.d140":', f'        set {{_k}} to {SOLO_DANO}',
             '    else if {_e} has scoreboard tag "astral.solo.d110":', f'        set {{_k}} to {DUO_DANO}',
             '    if {_e} has scoreboard tag "astral.san.damage":', f'        set {{_k}} to {{_k}} * {SANTUARIO_DANO}',
             '    return {_k}', '', '']
    return '\n'.join(lines)


def trainx_damage(line):
    # Se elige el valor en Mythic antes de la dificultad vanilla y de las unidades de Skript (corazones).
    m=re.search(r'(?<!base)damage\{a=(28|72|45|30)\}',line)
    if not m or 'astral.san.trainx' in line:return [line]
    return [line.replace(m[0],f'skill{{s=TRAINX_DANO_{m[1]}_BASE}}',1),
            line.replace(m[0],f'skill{{s=TRAINX_DANO_{m[1]}_DURO}}',1)]


def trainx_damage_skills():
    result={}
    for before,after in TRAINX_DANO.items():
        if before==36:continue  # cuerpo a cuerpo: atributo vanilla en AstralEncuentros
        for suffix,allowed,amount in [('BASE','false',before),('DURO','true',after)]:
            result[f'TRAINX_DANO_{before}_{suffix}']={'Conditions':[f'hastag{{tag=astral.san.trainx}} {allowed}'],
                'Skills':[f'damage{{a={amount}}}']}
    return result


def combat_skills(text):
    """Sustituye solo metaskills de salto; declara colision de proyectiles a jugadores."""
    data = yaml.safe_load(text)
    for key, value in list(data.items()):
        if key.startswith('AST_JEFE_DASH_') and not key.startswith('AST_JEFE_DASH_BASE_'):
            model = key.removeprefix('AST_JEFE_DASH_')
            base = 'AST_JEFE_DASH_BASE_' + model
            if base not in data:
                data[base] = dict(Skills=list(value['Skills']))
            value['Skills'] = ['command{c="astralencuentro salto <caster.uuid>"} @self ?hastag{tag=astral.solo.activo}',
                f'skill{{s={base}}} @PlayersInRing{{min=5;max=28;sort=RANDOM;limit=1}} ?!hastag{{tag=astral.solo.activo}} ?hastag{{tag=astral.duro_ok}}']
        if key == 'TRAINX_DASH':
            data['TRAINX_DASH_BASE'] = dict(Skills=[new for s in value['Skills'] for new in trainx_damage(s)])
            value['Skills'] = ['command{c="astralencuentro salto <caster.uuid>"} @self ?hastag{tag=astral.solo.activo}',
                'skill{s=TRAINX_DASH_BASE} @PlayersInRing{min=12;max=40;sort=FURTHEST;limit=1} ?!hastag{tag=astral.solo.activo}']
        if isinstance(value, dict):
            value['Skills'] = [projectile(s) for s in value.get('Skills', [])]
            if key.startswith('TRAINX_') and not key.startswith('TRAINX_DANO_'):
                value['Skills']=[new for s in value['Skills'] for new in trainx_damage(s)]
    if any(k.startswith('TRAINX_') for k in data):data.update(trainx_damage_skills())
    return yaml.safe_dump(data, allow_unicode=True, sort_keys=False)


def projectile(line):
    if 'projectile{' not in line or not ('onHit=AST_JEFE_' in line or 'onHit=TRAINX_RAYO' in line):
        return line
    def replace(m):
        parts=[p for p in m[1].split(';') if p.split('=')[0] not in ('hp','hnp','hR','vR')]
        return 'projectile{hp=true;hnp=false;hR=1;vR=1;'+';'.join(parts)+'}'
    return re.sub(r'projectile\{([^}]+)\}',replace,line)


def sanctuary_models():
    # El Santuario siempre uso el modelo x2 sin el ajuste tardio del Survival.
    models = dict(coloso_musgoso='astral_coloso_musgoso', chaman='astral_chaman', momia='astral_momia',
                  yeti='astral_yeti', golem_forja='astral_golem_forja')
    # 01/12 (Claude): conservar el color de ancestral (tint) y la marca astral.seen que tenian AST_MODEL_*_ancestral.
    tints = dict(chaman='7CFF6A', momia='FFD24A', yeti='9FE8FF', golem_forja='FF6A2A')
    return {'SAN_MODELO_' + k.upper(): dict(Skills=[
        'addtag{tag=astral.seen} @self',
        'command{c="attribute <caster.uuid> minecraft:scale base set 1"} @self',
        'command{c="attribute <caster.uuid> minecraft:step_height base set 0.6"} @self',
        f'model{{m={m};sync=true;s=2}} @self',
        *([ 'delay 2', f'tint{{c={tints[k]}}} @self'] if k in tints else [])]) for k, m in models.items()}


def compile_plugin(jdk, server):
    classes = ROOT / '.local/santuario-dificultad-classes'
    classes.mkdir(parents=True, exist_ok=True)
    deps = list((server / 'libraries').rglob('*.jar')) + [server / 'plugins/mythicmobs.jar']
    subprocess.run([str(jdk / 'java.exe'), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-encoding', 'UTF-8',
        '-source', '25', '-target', '25', '-classpath', os.pathsep.join(map(str, deps)), '-d', str(classes),
        str(HERE / 'runtime/AstralEncuentros.java')], check=True)
    with zipfile.ZipFile(OUT / 'AstralEncuentros.jar', 'w', zipfile.ZIP_DEFLATED) as z:
        for p in sorted((classes / 'astral').glob('AstralEncuentros*.class')):
            z.writestr(zipfile.ZipInfo(p.relative_to(classes).as_posix(), (2026,12,1,0,0,0)), p.read_bytes())
        z.writestr('plugin.yml', f'''name: AstralEncuentros
version: {VERSION}
main: astral.AstralEncuentros
api-version: '26.1.2'
depend: [MythicMobs]
commands:
  astralencuentro:
    permission: astral.encuentros.admin
permissions:
  astral.encuentros.admin:
    default: op
''')
        z.writestr('config.yml', yaml.safe_dump({'solo':dict(vida=SOLO_VIDA,dano=SOLO_DANO,oleada=SOLO_OLEADA),
            'duo':dict(vida=DUO_VIDA,dano=DUO_DANO),'trainx-espada':TRAINX_DANO[36],'trainx-tajo':TRAINX_DANO[28]}))


def deployment():
    from terceros import privado
    private=privado()/'build/entregas/santuario-dificultad-01-12'
    manifest=json.loads((private/'procedencia.json').read_text(encoding='utf8')) if (private/'procedencia.json').exists() else {}
    sha=manifest.get('final_sha1','PENDIENTE');base=manifest.get('base_sha1','PENDIENTE')
    rows=[('build/santuario-dificultad/AstralEncuentros.jar','plugins/AstralEncuentros.jar'),
          ('build/tamanos/AstralTamanos.jar','plugins/update/AstralTamanos.jar'),
          ('build/santuario-dificultad/zz-AstralRPG-Encuentros.zip','world/datapacks/zz-AstralRPG-Encuentros.zip'),
          *[(f'build/santuario-dificultad/{name}.sk',f'plugins/Skript/scripts/{name}.sk') for name in
            ('astral_gameplay','astral_mazmorras_copias','astral_santuario_adds')],
          ('.local/terceros/AstralRPG-privado/build/entregas/santuario-dificultad-01-12/models/astral_trainx.bbmodel',
           'plugins/BetterModel/models/astral_trainx.bbmodel')]
    table='\n'.join(f'| `{a}` | `{b}` |' for a,b in rows)
    sums='\n'.join(f'- `{p.relative_to(ROOT).as_posix()}`: SHA-256 `{hashlib.sha256(p.read_bytes()).hexdigest()}`'
                   for p in [OUT/'AstralEncuentros.jar',ROOT/'build/tamanos/AstralTamanos.jar',OUT/'zz-AstralRPG-Encuentros.zip'] if p.exists())
    report=json.loads((OUT/'verificacion.json').read_text(encoding='utf8')) if (OUT/'verificacion.json').exists() else {}
    verification=f'Paper: {report.get("checks",0)} comprobaciones; fallos: {report.get("failures","sin bateria final certificada")}.'
    r3_path=OUT/'verificacion-r3.json'
    if r3_path.exists():
        r3=json.loads(r3_path.read_text(encoding='utf8'))
        verification+=f' Ronda 3 sobre YAML remotos parcheados: {r3["checks"]} comprobaciones; fallos: {r3["failures"]}.'
    return f'''# Santuario y dificultad — 01/12/2026

Entrega generada por `datapack-src/santuario_dificultad.py`. Instalacion remota **pendiente**.
No se accedio al servidor, no se publico R2 ni se cambiaron mundos. Claude continua desde el navegador.
El repo identifica Empower como principal y Aternos como copia: confirmar el destino y los archivos
instalados antes de aplicar. Esta entrega necesita poder instalar dos JAR propios; si el panel de
Aternos no los admite, queda bloqueada alli, sin usar APIs privadas ni eludir esa restriccion.

## Comportamiento

Para todos: agarre del baston; cofres con los minimos vigentes (Santuario 36.000$, pago sin cambio);
Forja inicia con dos, agrega uno por segundo con punto valido, maximo doce vivos, 8–18 bloques de
jugadores y cinco bloques de separacion; conserva la cola cuando no hay punto. Ayudantes del Santuario:
participantes reales de la copia, 36 puntos de vidrio con piso/cabeza libres, tope compartido cuatro;
se retiran las invocaciones MINI heredadas que eludian ese tope. Colision de proyectiles hR/vR=1,
solo jugadores, y correccion de escala en monitor independiente de jefesduros, sin repetir multiplicadores.
Tamanos del Santuario: modelo x2, atributo 1, sin ajuste tardio de AstralTamanos; nombres Bukkit reconocidos.

Oculto por encuentro/copia, habilitado solo si esta ByTrainx: balance solo/dos/tres participantes,
+15% al dano de Coloso/Chaman/Momia/Yeti del Santuario y Trainx (espada 40, tajo 31, barrido 79,
rayo 50, estrella 33). No cambia el Golem salvo el balance general del grupo. Embestida comun sin
tope artificial de distancia, marca de posicion de 18 ticks, trayectoria calculada de 20 ticks y un
impacto al aterrizar sobre los participantes de esa copia. Chaman del Bosque conserva su excepcion.
Los jefes con embestida comun conservan su dash anterior fuera del circuito oculto si astral.duro_ok
esta activo. Trainx conserva su alternativa anterior independiente de ese tag.

| Grupo al inicio del encuentro | Vida jefe | Dano | Vida oleada |
| --- | --- | --- | --- |
| Solo, astral.wt <= tier mazmorra | x2 | x1,4 | x1,5 |
| Dos | x1,2 | x1,1 | x1 |
| Tres o mas | x1 | x1 | x1 |
| Solo, tier >= mazmorra + 1 | x1 | x1 | x1 |

Constantes al principio de `santuario_dificultad.py`. Se captura el grupo al empezar cada oleada/jefe;
no se vuelve a escalar ni curar una entidad ya aplicada. Se conserva la composicion extra desde tres jugadores.
`mazmorras_copias.py` avisa al entrar solo, contando despues de que la party se teletransporta completa.

## Archivos directos

Respaldar exactamente cada destino antes de reemplazarlo. Conservar la capitalizacion real Mobs/Skills
del servidor; no crear arboles duplicados. El JAR existente se coloca en update para el proximo arranque.

| Archivo local | Destino en servidor |
| --- | --- |
{table}

No subir `build/AstralRPG-Items.zip`: tiene trabajo de otra tarea. El complemento de esta entrega
cambia solamente funciones de oleadas; habilitarlo con prioridad superior al pack principal.
Si ya hay complementos que reemplazan esas mismas funciones, revisar el orden antes de continuar.
Los archivos `build/santuario-dificultad/menus/*.yml` quedan excluidos de esta entrega:
Claude parchea solamente el lore de plata sobre los menus remotos, conservando todos sus item_model.

## MythicMobs privado: parche, nunca YAML completo del repo

Descargar los YAML actuales de `plugins/MythicMobs/mobs` y `skills` a
`.local/santuario-r2-remoto-1796167717/MythicMobs/`. Ejecutar desde la raiz:

```text
py tools/parche_santuario_dificultad.py --origen .local/santuario-r2-remoto-1796167717/MythicMobs --salida .local/deploy-santuario-01-12-r3
```

La herramienta imprime cada archivo exacto a subir: `.local/deploy-santuario-01-12-r3/subir/<ruta>`
va a `plugins/MythicMobs/<ruta>` y deja los originales en `respaldo/`.
Modifica solo bloques de embestida, lineas de colision/dano, condiciones de mundo de AST_MODEL,
los disparadores de ayudantes y las cinco referencias de modelo en mobs/santuario.yml.
Conserva modelos privados, texturas, NPC y demas configuracion. Rechaza bases incompletas.
Lista exacta r3, relativa a `.local/deploy-santuario-01-12-r3/subir/`; cada ruta conserva el mismo
destino relativo dentro de `plugins/MythicMobs/`:

```text
mobs/astral.yml
mobs/cumbre.yml
mobs/forja.yml
mobs/mazmorra.yml
mobs/santuario.yml
mobs/tumba.yml
skills/astral.yml
skills/santuario_invocaciones.yml
skills/trainx.yml
skills/santuario_dificultad.yml
```

Los ocho cuerpos AST_JEFE_DASH_BASE conservan las Skills remotas originales; veinte mobs mantienen
AST_JEFE_DURO_CHECK. Se excluyen el YAML vacio de bazar y ExampleSkills.yml (solo cambiaba el salto final).
No subir `skills-parche.yml`: es un insumo local del parche.

## FINAL privado y reinicio

FINAL preparado: `.local/terceros/AstralRPG-privado/build/entregas/santuario-dificultad-01-12/AstralRPG-Textures.zip`.
SHA-1 `{sha}`, sobre base privada `{base}` (deseo-pedido-01-12).
Conserva byte por byte todas las entradas ajenas a Trainx. Las seis poses CPU estan en la misma
carpeta privada (`poses-trainx.png`); no publicar el modelo, el ZIP ni sus vistas en GitHub publico.
**Cotejar el SHA-1 de la base con el pack realmente instalado**. Si no coincide, reconstruir con el
FINAL vigente mediante `deploy_santuario_dificultad_privado.py --base <FINAL-vigente> --assets <banco>/plugins/BetterModel/build`.

Durante el despliegue autorizado, subir el FINAL con:

```text
py tools/subir_pack_r2.py .local/terceros/AstralRPG-privado/build/entregas/santuario-dificultad-01-12/AstralRPG-Textures.zip
```

Verificar descarga publica y poner ese SHA-1 en resource-pack-sha1 de server.properties.
Requiere **apagado/reinicio completo** por los JAR, el datapack y resource pack. Coordinar con el
dueno o el reinicio diario; no programar ni forzar un reinicio. Instalar con copias vacias y sin
peleas activas. No usar /reload del servidor. Tras arrancar, revisar versiones y consola.
Si se repite solo el YAML despues de instalar los JAR: `mm reload`; scripts: `skript reload
astral_gameplay`, `skript reload astral_mazmorras_copias`, `skript reload astral_santuario_adds`;
menus: `dm reload`. El reinicio ya carga todo; no hace falta repetir esas recargas por rutina.

Comprobar por consola:

```text
datapack list enabled
version AstralEncuentros
version AstralTamanos
astralencuentro estado
scoreboard players set #pub astral.solo 0
```

Abrir el balance nuevo al publico **solo despues de la prueba y OK del dueno**:

```text
scoreboard players set #pub astral.solo 1
```

Volver a ocultarlo: `scoreboard players set #pub astral.solo 0`. El interruptor afecta encuentros
nuevos; los ya iniciados conservan sus valores. `santuarioadds` informa ahora el arreglo publico;
su interruptor historico deja de gobernar las invocaciones. `jefesduros` conserva su balance anterior.

## Verificacion y limites

{verification}
Pruebas reproducibles: `tools/probar_santuario_dificultad_paper.py` (Java 25, Paper 26.1.2,
MythicMobs 5.13.0, BetterModel 3.6.0, Skript 2.17.1). Regresiones: `py -m unittest
test_santuario_dificultad test_santuario_invocaciones test_trainx_deseos test_mazmorras_copias`
desde datapack-src. El banco usa pisos sinteticos propios, jugadores NMS simulados y mobs reales;
no certifica recorrido, paredes, desniveles, animacion vista en cliente ni consola remota.
Reproducir la regresion r3 (Python con PyYAML/Pillow y Java 25 disponibles):

```text
py tools/probar_santuario_dificultad_paper.py --java <java25.exe> --base .local/santuario-r2-paper-13/paper --work .local/santuario-r3-paper-nuevo --dash-patch .local/deploy-santuario-01-12-r3/subir --dash-source .local/santuario-r2-remoto-1796167717/MythicMobs
```

La prueba mantiene #pub astral.solo=0 y #pub astral.jefesduros=1. Observa el timer real de 240 ticks
de Momia del Santuario y Coloso de Minas, primero sin ByTrainx (dash viejo) y luego con el dueno
(salto nuevo). Aisla otros ataques en el banco para medir exclusivamente la embestida. Comprueba
tambien astral.solo.activo en los once jefes principales y la excepcion del Chaman del Bosque.
Forja: se congelan los enemigos para medir posiciones y se apartan tras cada muestra para
liberar puntos; se comprueba tambien que sin jugadores no consuma cola y reintente al volver.
Pendiente: prueba del dueno T5/T6 con su equipo real, revision visual en cliente, comparar YAML
privados y SHA remoto, subir R2/archivos, reiniciar coordinadamente y revisar consola.

{sums}

## Volver atras

Con servidor apagado y copias vacias: restaurar los YAML desde el respaldo del parche y los scripts,
menus, modelo y JAR anteriores; retirar solo `zz-AstralRPG-Encuentros.zip` y `AstralEncuentros.jar`,
y restaurar el FINAL anterior en R2 con su SHA-1 anterior. Quitar tambien cualquier JAR pendiente
en plugins/update para que no se reinstale al iniciar. Reiniciar y revisar consola. No sustituir
mundos, regiones ni usar Worlds > Upload en world. No borrar variables de Skript ni inventarios.

Aviso preparado para Discord al quedar en vivo (sin publicar todavia):
"Corregimos los tamanos y ayudantes del Santuario, la colision de los ataques a distancia,
el agarre del baston de Trainx y el ritmo de aparicion en la Forja. Los cofres muestran
el minimo real de plata." No anunciar el balance oculto hasta que se abra con autorizacion.
'''


def generate():
    OUT.mkdir(parents=True, exist_ok=True)
    from mobs.tanda2 import generate as waves
    files = {'data/astral/function/load.mcfunction': ''}
    waves(files)
    # Overlay: solamente funciones distintas a HEAD; base y cambios ajenos quedan intactos.
    import io
    original = subprocess.check_output(['git', 'show', 'HEAD:build/AstralRPG-Items.zip'], cwd=ROOT)
    with zipfile.ZipFile(io.BytesIO(original)) as base:
        delta = {k:v for k,v in files.items() if k in base.namelist() and base.read(k).decode()!=v
                 and k not in ('data/astral/function/load.mcfunction','data/astral/function/loop/t20.mcfunction')}
    delta['data/astral/function/encuentros/load.mcfunction'] = '\n'.join(
        f'scoreboard objectives add {o} dummy' for o in ('ad.spawn','ad.point','astral.solo'))+'\n'
    delta['data/minecraft/tags/function/load.json'] = '{"values":["astral:encuentros/load"]}\n'
    delta['pack.mcmeta'] = '{"pack":{"min_format":[101,1],"max_format":[101,1],"description":"Astral: encuentros y Forja 01/12"}}\n'
    with zipfile.ZipFile(OUT / 'zz-AstralRPG-Encuentros.zip','w',zipfile.ZIP_DEFLATED) as z:
        for k,v in sorted(delta.items()): z.writestr(zipfile.ZipInfo(k,(2026,12,1,0,0,0)),v)
    import gameplay
    (OUT / 'astral_gameplay.sk').write_text(gameplay.script(),encoding='utf8')
    import mazmorras_copias
    # El generador ofrece script(); no se ejecuta su CLI ni se pisan otras salidas.
    (OUT / 'astral_mazmorras_copias.sk').write_text(mazmorras_copias.script(),encoding='utf8')
    from mobs.santuario_invocaciones import definitions
    _, skills = definitions()
    skills = {k:v for k,v in skills.items() if k.startswith('SAN_ADD_UNO_')}
    (OUT / 'santuario_dificultad.yml').write_text(yaml.safe_dump(sanctuary_models(),allow_unicode=True,sort_keys=False),encoding='utf8')
    from mobs import mythic, trainx
    from mobs.mazmorra import mob_yml,skill_yml
    from mobs.mazmorras_data import catalog
    sanctuary=next(d for d in catalog() if d['key']=='santuario')
    for sub,content in [('mobs',mob_yml(sanctuary)),('skills',skill_yml(sanctuary))]:
        (ROOT/f'build/mythicmobs/{sub}/santuario.yml').write_text(content,encoding='utf8')
    (ROOT/'build/mythicmobs/skills/trainx.yml').write_text(trainx.skills_yaml(),encoding='utf8')
    (ROOT/'build/mythicmobs/skills/astral.yml').write_text(mythic.metaskills(),encoding='utf8')
    changes = yaml.safe_load(mythic.metaskills())
    changes = {k:v for k,v in changes.items() if k.startswith('AST_JEFE_DASH_')}
    changes.update({k:v for k,v in yaml.safe_load(trainx.skills_yaml()).items() if k.startswith(('TRAINX_DASH','TRAINX_DANO_'))})
    changes.update(skills)
    (OUT / 'skills-parche.yml').write_text(yaml.safe_dump(changes,allow_unicode=True,sort_keys=False),encoding='utf8')
    # Salida publica completa del generador propio; el despliegue privado usa el parche por bloques.
    _, full_skills=definitions()
    (ROOT/'build/mythicmobs/skills/santuario_invocaciones.yml').write_text(
        yaml.safe_dump(full_skills,allow_unicode=True,sort_keys=False),encoding='utf8')
    from mobs.santuario_invocaciones import script as adds_script
    for path in (OUT/'astral_santuario_adds.sk',ROOT/'build/gameplay/astral_santuario_adds.sk'):
        path.write_text(adds_script(),encoding='utf8')
    # Menus excluidos: el lore se parchea sobre los remotos conservando sus item_model.
    print(f'Entrega aislada: {len(delta)} entradas de datapack, Skript y parches (sin menus). {OUT}')


if __name__ == '__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--jdk',type=Path)
    ap.add_argument('--server',type=Path,default=ROOT/'.local/testsrv')
    a=ap.parse_args(); generate()
    if a.jdk: compile_plugin(a.jdk,a.server)
    (ROOT/'build/deploy/santuario-dificultad-01-12.md').write_text(deployment(),encoding='utf8')
