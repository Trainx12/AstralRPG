"""E10: lógica sobre arte existente de Antigravity. No despliega ni dibuja."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/lore'


def config():
    from dueno import DUENOS
    from escala import VIDA_REF, DANO_GOLPE_JEFE
    from instancias import MV_WORLDS, bukkit, copias
    manifest = json.loads((ROOT/'datapack-src/pack-source/arte_sistemas/manifiesto.json').read_text(encoding='utf8'))
    menu = next(x for x in manifest['menus'] if x['sistema'] == 'E10')
    pages = json.loads((ROOT/'datapack-src/lore_paginas.json').read_text(encoding='utf8'))
    assert len(pages) == 40
    return dict(publico=False, owners=DUENOS, title=menu['titulo_deluxemenus'],
                pages={str(n): p for n, p in enumerate(pages, 1)}, markers={}, placements={}, npcs={},
                copies={w:copias(w)[1:] for w in [*MV_WORLDS.values(), bukkit('santuario_azeroth')]},
                health={str(t): v for t,v in VIDA_REF.items()}, damage={str(t): v for t,v in DANO_GOLPE_JEFE.items()},
                ruins={r['id']: dict(name=r['nombre'], hint=r['descripcion'], parts=r['coordenadas_relativas']) for r in manifest['ruinas']})


def menu_access(body):
    data = yaml.safe_load(body)
    items = data['items']; items.pop('e10_lore', None)
    occupied = {s for v in items.values() for s in ([v['slot']] if 'slot' in v else v.get('slots', []))}
    slot = next((s for s in (52, 51, 50, 44, 43, 42, 41, 40, 39, 38, 37, 36, 47, 48) if s not in occupied), None)
    if slot is None:
        raise ValueError('Sin casilla libre para Lore; no se pisa otro botón')
    items['e10_lore'] = dict(
        material='PAPER', slot=slot, item_model='astral:items_expansion/libro_cronista',
        display_name='&d&lMisiones Nuevas · El Cronista',
        lore=[
            '&7Cadena de 5 misiones nuevas con premios útiles',
            '&7(plata hasta 5M$, materiales, fragmentos y cajas).',
            '&7Tus misiones de Historia y Diarias siguen arriba.',
            '',
            '&e» Clic izq.: &fMisiones nuevas del Cronista',
            '&e» Clic der.: &fLibro (40 páginas) y Atlas (6 ruinas)',
        ],
        view_requirement=dict(requirements=dict(e10={'type':'has permission','permission':'astral.lore.ver'})),
        left_click_commands=['[sound] UI_BUTTON_CLICK', '[close]', '[player] lore mision<delay=3>'],
        right_click_commands=['[sound] UI_BUTTON_CLICK', '[close]', '[player] lore<delay=3>'],
    )
    return yaml.safe_dump(data, allow_unicode=True, sort_keys=False)


def existing_art():
    """Sólo bytes propios ya exportados; fuente dedicada para no depender de default remoto."""
    ids = ('pagina_cronista', 'libro_cronista', 'atril_cronista', 'atril_cronista_display')
    with zipfile.ZipFile(ROOT/'build/AstralRPG-Textures.zip') as z:
        files = {n:z.read(n) for n in z.namelist() if '/libro_cronista_' in n or
                 any(n.endswith('/'+i+ext) for i in ids for ext in ('.json','.png'))}
        providers=[]
        for p in json.loads(z.read('assets/minecraft/font/default.json'))['providers']:
            if '/libro_cronista_' in p.get('file',''):providers.append(p)
            if p['type']=='space':
                advances={c:v for c,v in p['advances'].items() if ord(c) in (0xf700,0xf701,0xf702) or 0xf740<=ord(c)<=0xf74f}
                if advances:providers.append(dict(type='space', advances=advances))
        if sum('/libro_cronista_' in p.get('file','') for p in providers)!=6:
            raise ValueError('Falta el panel exportado E10 de Antigravity')
        for i in ids:
            if 'assets/astral/items/items_expansion/'+i+'.json' not in files:raise ValueError('Falta arte: '+i)
        files['assets/astral/font/e10.json']=json.dumps(dict(providers=providers),ensure_ascii=False).encode('utf8')
        from expansion_combate import puzzle_art
        files.update(puzzle_art(ROOT/'build/AstralRPG-Textures.zip',navigation=True))
        return files


def write_zip(path, files):
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(files.items()):
            i=zipfile.ZipInfo(n,(2026,12,8,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)


def build(jdk, server):
    OUT.mkdir(parents=True,exist_ok=True)
    work=Path(tempfile.mkdtemp(prefix='e10-build-',dir=ROOT/'.local'));classes=work/'classes';classes.mkdir()
    deps=[*(server/'libraries').rglob('*.jar'),*(server/'versions').rglob('*.jar'),server/'plugins/mythicmobs.jar',server/'plugins/bettermodel.jar']
    subprocess.run([str(jdk/('java.exe' if os.name=='nt' else 'java')),'-m','jdk.compiler/com.sun.tools.javac.Main',
        '-encoding','UTF-8','-nowarn','-classpath',os.pathsep.join(map(str,deps)),'-d',str(classes),
        str(ROOT/'datapack-src/runtime/AstralLore.java'),str(ROOT/'datapack-src/runtime/AstralExpansionCombat.java'),str(ROOT/'datapack-src/runtime/AstralPuzzleDisplay.java')],check=True)
    cfg=yaml.safe_dump(config(),allow_unicode=True,sort_keys=False)
    files={p.relative_to(classes).as_posix():p.read_bytes() for p in (classes/'astral').glob('AstralLore*.class')}
    files.update({p.relative_to(classes).as_posix():p.read_bytes() for p in (classes/'astral').glob('Astral*Display*.class')})
    files.update({p.relative_to(classes).as_posix():p.read_bytes() for p in (classes/'astral').glob('AstralExpansionCombat*.class')})
    files['plugin.yml']="name: AstralLore\nversion: 1.1.2\nmain: astral.AstralLore\napi-version: '26.1.2'\ndepend: [MythicMobs, BetterModel]\nsoftdepend: [Vault, AstralAccesorios, BetterModel, CrazyCrates]\ncommands:\n  lore: {}\npermissions:\n  astral.lore.admin:\n    default: op\n  astral.lore.ver:\n    default: false\n"
    files['config.yml']=cfg;write_zip(OUT/'AstralLore.jar',files)
    (OUT/'config.yml').write_text(cfg,encoding='utf8')
    files=existing_art()
    if (OUT/'model-delta.zip').exists():
        with zipfile.ZipFile(OUT/'model-delta.zip') as z:files.update({n:z.read(n) for n in z.namelist()})
    write_zip(OUT/'pack-delta.zip',files)
    skills={'e10_eco_modelo':{'Skills':['model{m=astral_eco_primer_guardian;s=1.0} @self']},
            'e10_eco_memoria':{'Skills':['state{s=eco_astral} @self']}}
    from expansion_combate import skills as combat_skills
    skills.update(combat_skills('AstralLore'))
    (OUT/'lore-skills.yml').write_text(yaml.safe_dump(skills,sort_keys=False),encoding='utf8')
    # Los menús parten de HEAD, nunca del build sucio de otra tarea.
    for name in ('principal','guia_astral'):
        src='build/clanes/'+name+'.yml'
        body=subprocess.check_output(['git','show','HEAD:'+src],cwd=ROOT).decode('utf8')
        (OUT/(name+'.yml')).write_text(menu_access(body),encoding='utf8')
    body=subprocess.check_output(['git','show','HEAD:build/menus/DeluxeMenus/gui_menus/misiones.yml'],cwd=ROOT).decode('utf8')
    (OUT/'misiones.yml').write_text(menu_access(body),encoding='utf8')
    delivery()


def delivery():
    rows=[]
    for p in sorted(OUT.iterdir()):
        if p.suffix not in ('.jar','.yml','.zip'):continue
        dest='plugins/'+p.name if p.suffix=='.jar' else 'plugins/AstralLore/config.yml (sólo primera instalación)' if p.name=='config.yml' else 'DELTA, combinar sobre FINAL verificado' if p.suffix=='.zip' else 'plugins/MythicMobs/Skills/lore-skills.yml' if p.name=='lore-skills.yml' else 'plugins/DeluxeMenus/gui_menus/'+p.name
        rows.append(f'| `build/lore/{p.name}` | `{dest}` | `{hashlib.sha256(p.read_bytes()).hexdigest()}` |')
    p=ROOT/'build/models/astral_eco_primer_guardian.bbmodel'
    rows.append(f'| `{p.relative_to(ROOT).as_posix()}` | `plugins/BetterModel/models/{p.name}` | `{hashlib.sha256(p.read_bytes()).hexdigest()}` |')
    for id in config()['ruins']:
        p=ROOT/f'datapack-src/pack-source/arte_sistemas/ruinas/{id}.schem'
        rows.append(f'| `{p.relative_to(ROOT).as_posix()}` | `plugins/WorldEdit/schematics/{id}.schem` | `{hashlib.sha256(p.read_bytes()).hexdigest()}` |')
    text='''# E10 — Lore y exploración · 08/12/2026

Preparado, privado por defecto, no desplegado ni anunciado. Paper 26.1.2 / Java 25.
Principal documentado: Empower; Aternos es copia. Confirmar con el dueño el destino.
Aternos no admite instalar este JAR propio por el flujo habitual: si ése es el destino,
Claude debe informar esa limitación, sin APIs privadas ni eludir restricciones.

| Local | Destino | SHA-256 |
|---|---|---|
'''+ '\n'.join(rows)+'''

## Instalación por Claude

1. Verificar versión y respaldar los archivos afectados y plugins/AstralLore/.
   Mantener E7 activo para ByTrainx: los premios usan su API idempotente y su registro.
2. Detener durante el reinicio autorizado/diario; instalar AstralLore.jar. Config sólo
   en primera instalación; conservar data.yml y ubicaciones posteriores. Reinicio completo
   obligatorio: no /reload ni PlugMan. No reiniciar por cuenta propia.
3. Los cuatro menús se basan en HEAD/E9, sin trabajo previo ajeno. Compararlos con
   los del servidor; si tienen cambios posteriores, aplicar sólo el item e10_lore
   conservando el resto y eligiendo una casilla libre. Registrar los mismos nombres
   existentes en DeluxeMenus; `dm reload` carga YAML, no el JAR.
4. Verificar resource-pack-sha1 de server.properties contra el FINAL instalado.
   `python tools/preparar_lore_final.py --base <FINAL-instalado> --sha1 <SHA1-real> --out .local/e10-final/FINAL.zip`.
   El delta no es un pack completo. Claude publica el FINAL en R2 y verifica descarga
   sólo al desplegar; actualizar resource-pack-sha1 y reiniciar. No hay FINAL supuesto.
5. Reiniciar y revisar consola: AstralLore 1.0.0 habilitado sin excepciones, E7 disponible,
   `lore publico no`; comprobar ByTrainx y una cuenta OP ajena.
6. Usar los seis schematics de Antigravity ya existentes (tabla en docs/LORE.md).
   El dueño elige terreno seguro en world a más de 512 bloques del spawn y coloca
   cada estructura con WorldEdit, sin rotación. Registrar el origen local 0,0,0 mediante
   `/lore ruina <id>` estando exactamente allí. El plugin no pega ni sustituye terreno.
   Proteger el volumen completo con WorldGuard antes de habilitarlo; E10 protege puntos.
7. `/lore npc cronista` y `/lore npc herrero` mirando al NPC existente (no recrearlos).
   `/lore arena` en una sala de prueba despejada y protegida, sin público alrededor.
   `/lore poner <1..40>` mirando un atril/cartel/cabeza existente a 5 bloques o menos.
   `/lore quitar <n>` retira sólo el marcador, nunca el bloque ni el progreso.
   Después de editar config manualmente, reiniciar: no hay recarga parcial de ubicaciones.

## Probar en /sala

- /menu y Guía → Libro; acceso desde misiones del Cronista; otra cuenta OP excluida.
- Página encontrada, lectura, ??? y pista, nueve páginas por hoja, cinco hojas,
  progreso 40/40, Shift/hotbar/doble clic/arrastre no extraen iconos. Cliente visual pendiente.
- Repetir clic/reconectar/reiniciar conserva páginas y estados individuales.
- Resolver las seis ruinas según sus pistas, error de orden reinicia secuencia;
  cofre antes/después, dos jugadores independientes, inventario lleno y E7 apagado.
- Premios 10/20/30/40 una sola vez por UUID en E7; 40 = cronista_3 legendario.
  10 = cronista_1; 20 y 30 = cronista_2 (dos copias sirven para combinar).
  Cada ruina resuelta da cronista_1 una vez. Reintentar con /lore premios si E7 no estaba listo.
- Atlas y títulos privados al descubrir una ruina y las seis. Son logros persistentes
  y títulos de pantalla; no agregan un título equipable a la galería de cosméticos.
- Cadena nueva: elegir recordar/proteger → tres páginas → resolver ruina → Herrero
  → duelo del Eco → volver al Cronista y guardar/compartir. No toca aq.* ni diarias.
- Duelo: salud/daño de escala.py y renacimiento canónico; supervivencia, un duelo a la vez,
  timeout 180 s, muerte/salida/cambio de mundo y reinicio limpian el eco; terceros no cobran.
- Mantener /lore publico no. Nada de anuncios globales ni Discord durante piloto.

## Arte faltante para Antigravity

Se reutilizan las seis construcciones, panel libro_cronista y cuatro items E10.
E14 conecta `astral_eco_primer_guardian` de Antigravity sobre zombie silencioso,
con `lore-skills.yml` y animación `eco_astral`. Navegación/Atlas/hitos usan
libro_cronista/pagina_cronista como placeholders en slots 5..8/41..43/45/46/49/53.
Los acertijos muestran estado por chat/sonido por jugador: no rotan bloques compartidos
ni prenden fuego/agua global. Animación individual de pedestales/canales/brasas/cristales
pendiente de diseño y cliente; la lógica de sellos y cofres sí es individual.

## Pendientes

Sin acceso ni cambios al servidor. Ubicar 40 páginas, seis ruinas, dos NPC y arena;
base FINAL instalada y SHA-1 sin verificar, R2, consola remota, cliente y OK del dueño.
El Océano regenera cada 72 h: no dejar marcadores allí sin plantilla persistente de E5/Océano;
elegir Fosa u otra estructura estable para sus páginas. No copiar mundos ni Worlds > Upload.
Verificado localmente en E14: 76 controles de runtime, 15 de entrega y siete accesos de
generadores correctos. Dos clientes, E7 real, reinicios y bloqueo sin borrar datos
corruptos. No certifica cliente visual, timeout de tres minutos ni consola remota.
'''
    (ROOT/'build/deploy/e10-lore.md').write_text(text,encoding='utf8')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--jdk',type=Path,required=True)
    ap.add_argument('--server',type=Path,default=ROOT/'.local/testsrv');a=ap.parse_args()
    build(a.jdk.resolve(),a.server.resolve())
