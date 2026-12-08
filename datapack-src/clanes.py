"""E9: AstralClanes; copia arte existente de Antigravity, sin dibujar ni desplegar."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import shutil
import tempfile
import zipfile
import yaml

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/clanes'


def config():
    manifest=json.loads((ROOT/'datapack-src/pack-source/arte_sistemas/manifiesto.json').read_text(encoding='utf8'))
    menu=next(x for x in manifest['menus'] if x['sistema']=='E9')
    from dueno import DUENOS
    return dict(publico=False,owners=DUENOS,
                title=menu['titulo_deluxemenus'],**{'creation-cost':25000,'mission-prize':2000,'weekly-prize':10000})


def menu_access(body):
    data=yaml.safe_load(body);items=data['items'];items.pop('e9_clanes',None)
    used={s for v in items.values() for s in ([v['slot']] if 'slot' in v else v.get('slots',[]))}
    slot=next((s for s in (51,52,44,43,42,41,40,39,38,37,36) if s not in used),None)
    if slot is None:raise ValueError('Sin casilla libre para Clanes')
    items['e9_clanes']=dict(material='PAPER',slot=slot,item_model='astral:items_expansion/menu/clan_estandarte',
        display_name='&6Clanes',lore=['&7Banco, miembros, cofre y misiones semanales.'],
        view_requirement=dict(requirements=dict(e9={'type':'has permission','permission':'astral.clanes.ver'})),
        click_commands=['[close]','[player] clan menu<delay=3>'])
    return yaml.safe_dump(data,allow_unicode=True,sort_keys=False)


def economy_hook(body):
    old='(astral cocina "silver" of {_p})'
    if body.count(old)!=1:raise ValueError('Se requiere economía con E6 actual')
    return body.replace(old,old+' + (astral clan silver of {_p})')


def existing_art():
    with zipfile.ZipFile(ROOT/'build/AstralRPG-Textures.zip') as z:
        ids=['clan_estandarte','clan_cofre','clan_banco','clan_misiones','clan_nivel','clan_ranking','clan_anterior','clan_siguiente','clan_cerrar']
        delta={n:z.read(n) for n in z.namelist() if '/arte_sistemas/clanes_' in n or any(n.endswith('/'+i+ext) for i in ids for ext in ('.json','.png'))}
        providers=[]
        for p in json.loads(z.read('assets/minecraft/font/default.json'))['providers']:
            if '/clanes_' in p.get('file',''):providers.append(p)
            if p['type']=='space':
                advances={c:v for c,v in p['advances'].items() if ord(c) in (0xf700,0xf701,0xf702) or 0xf730<=ord(c)<=0xf73f}
                if advances:providers.append(dict(type='space',advances=advances))
        if sum('/clanes_' in p.get('file','') for p in providers)!=6:raise ValueError('Falta exportación de arte Clanes de Antigravity')
        for i in ids:
            for prefix,ext in [('items/items_expansion/menu/','.json'),('models/item/items_expansion/menu/','.json'),('textures/item/items_expansion/menu/','.png')]:
                if 'assets/astral/'+prefix+i+ext not in delta:raise ValueError('Falta '+i)
        delta['assets/astral/font/e9.json']=json.dumps(dict(providers=providers),ensure_ascii=False).encode('utf8')
        return delta


def write_zip(path,files):
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for name,data in sorted(files.items()):
            i=zipfile.ZipInfo(name,(2026,12,8,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,data)


def build(jdk,server,papi):
    OUT.mkdir(parents=True,exist_ok=True);work=Path(tempfile.mkdtemp(prefix='e9-build-',dir=ROOT/'.local'));classes=work/'classes';classes.mkdir()
    deps=[*(server/'libraries').rglob('*.jar'),*(server/'versions').rglob('*.jar'),*(server/'plugins').glob('*.jar')]
    deps.append(papi or ROOT/'.local/party-probe/paper/plugins/placeholderapi.jar')
    copied=work/'deps';copied.mkdir()
    for i,p in enumerate(deps):shutil.copyfile(p,copied/f'{i}-{p.name}')
    deps=list(copied.glob('*.jar'))
    sources=['AstralClanes','AstralColecciones','AstralEstadisticas']
    subprocess.run([str(jdk/('java.exe' if os.name=='nt' else 'java')),'-m','jdk.compiler/com.sun.tools.javac.Main',
        '-encoding','UTF-8','-nowarn','-classpath',os.pathsep.join(map(str,deps)),'-d',str(classes),
        *[str(ROOT/f'datapack-src/runtime/{s}.java') for s in sources]],check=True)
    for name,base in [('AstralClanes',None),('AstralColecciones','colecciones'),('AstralEstadisticas','mazmods')]:
        files={}
        if base:
            with zipfile.ZipFile(ROOT/f'build/{base}/{name}.jar') as z:files={n:z.read(n) for n in z.namelist() if not n.endswith('.class')}
        else:
            files['plugin.yml']="name: AstralClanes\nversion: 1.0.0\nmain: astral.AstralClanes\napi-version: '26.1.2'\ndepend: [Vault]\nsoftdepend: [AstralColecciones, AstralEstadisticas, PlaceholderAPI, Skript]\ncommands:\n  clan:\n    aliases: [clanes]\n  cc: {}\n  clanesinternal: {}\npermissions:\n  astral.clanes.admin:\n    default: op\n  astral.clanes.ver:\n    default: false\n"
            files['config.yml']=yaml.safe_dump(config(),allow_unicode=True,sort_keys=False)
        files.update({p.relative_to(classes).as_posix():p.read_bytes() for p in (classes/'astral').glob(name+'*.class')})
        write_zip(OUT/(name+'.jar'),files)
    (OUT/'config.yml').write_text(yaml.safe_dump(config(),allow_unicode=True,sort_keys=False),encoding='utf8')
    for name in ('principal','guia_astral','guia_astral_n'):
        src=ROOT/f'build/mazmods/{name}.yml'
        if src.exists():(OUT/(name+'.yml')).write_text(menu_access(src.read_text(encoding='utf8')),encoding='utf8')
    (OUT/'astral_economia.sk').write_text(economy_hook((ROOT/'build/cocina/astral_economia.sk').read_text(encoding='utf8')),encoding='utf8')
    write_zip(OUT/'pack-delta.zip',existing_art())
    delivery()


def delivery():
    rows=[]
    for p in sorted(OUT.iterdir()):
        if p.suffix not in ('.jar','.yml','.sk','.zip'):continue
        if p.name=='pack-delta.zip':dest='SOLO combinar sobre FINAL verificado; no instalar solo'
        elif p.suffix=='.jar':dest='plugins/'+p.name
        elif p.name=='config.yml':dest='plugins/AstralClanes/config.yml (sólo primera instalación)'
        elif p.suffix=='.sk':dest='plugins/Skript/scripts/'+p.name
        else:dest='plugins/DeluxeMenus/gui_menus/'+p.name
        rows.append(f'| `build/clanes/{p.name}` | `{dest}` | `{hashlib.sha256(p.read_bytes()).hexdigest()}` |')
    text='''# E9 — Clanes · 08/12/2026

Preparado, privado por defecto; no desplegado, sin Discord ni R2. Paper 26.1.2 / Java 25.
Servidor principal documentado: Empower; Aternos es copia. Aternos no permite JARs
propios: si se continúa allí, esta instalación queda bloqueada por el hosting.

| Local | Destino | SHA-256 |
|---|---|---|
'''+ '\n'.join(rows)+'''

## Instalación por Claude

1. Confirmar servidor principal y versiones. Respaldar sólo los archivos afectados y
   `plugins/AstralClanes/`; nunca sustituir un mundo ni Worlds > Upload.
2. Detener en el reinicio autorizado/diario; subir los tres JARs de esta entrega juntos.
   AstralColecciones añade ProgressEvent sin resembrar estadísticas; AstralEstadisticas
   conserva E8 y entrega finalizaciones una vez. Conservar sus configs/datos existentes.
3. Subir menús y economía. Mantener los nombres registrados en DeluxeMenus. No instalar
   config.yml de nuevo si ya hay estado; confirmar `publico: false`.
4. Para TAB/nonchat usar `tools/preparar_clanes_formatos.py` con copias actuales de sus
   configs y las rutas exactas del formato (ver docs/CLANES.md). Subir los resultados
   privados, conservando LuckPerms, títulos y Dueño. No sustituir configs completas con ejemplos.
5. Confirmar SHA-1 del FINAL instalado en server.properties. Ejecutar
   `tools/preparar_clanes_final.py --base <FINAL-instalado> --sha1 <sha1-verificado> --out <ruta-privada>`.
   Sólo añade bytes del arte E9 de Antigravity; conserva el resto de esa base. Claude
   publica ese FINAL en R2, verifica descarga y cambia resource-pack-sha1 con el server apagado.
6. Iniciar y revisar consola: sin errores de carga/eventos/Economía/Skript; `skript reload
   astral_economia`, `dm reload`, `papi reload`, `tab reload` sólo verifican configs
   después del reinicio. El JAR nuevo requiere reinicio completo, no /reload ni PlugMan.
7. `papi parse ByTrainx %astralclan_tag%`, `clanes publico no`. No abrir al público
   ni anunciar hasta prueba y OK del dueño.

## Probar en /sala

- ByTrainx puede abrir /menu y Guía → Clanes; otra cuenta OP no ve acceso ni usa /clan.
- Crear (25.000 plata), tag único, invitar/aceptar en piloto público sólo en servidor
  local; en remoto la segunda cuenta necesita apertura autorizada. Rangos, expulsión,
  transferencia, salir y disolver con banco/cofre vacíos.
- Depósito y retiro por rango, registro, cofre (izquierdo stack/derecho uno), sin espacio,
  Shift, hotbar, arrastre, segundo miembro, desconexión y reinicio con ítems de meta/PDC.
- Chat general conserva prefijos/títulos/Dueño; /cc y chat de clan sólo a habilitados.
  Tag en TAB, cambio de color al desbloquearlo. Cliente visual real pendiente.
- XP por minería/pesca con E2 abierto, jefe, final de mazmorra con Estadisticas, misiones,
  nivel, slots, +% plata. E4 y criaturas E5 deben llamar la API al implementarse.
- PvP de compañeros en `world`, flechas incluidas; arena/duelo conserva sus reglas.
- Si hay journal al arrancar: queda bloqueado. Seguir recuperación manual de docs/CLANES.md;
  no borrar journal automáticamente ni repetir operaciones inciertas.

## Arte faltante para Antigravity

No se dibujó arte. Se usan `clan_estandarte`, `clan_cofre`, `clan_banco` y el panel E9.
E14 conecta los seis iconos específicos `clan_misiones`, `clan_nivel`, `clan_ranking`,
`clan_anterior`, `clan_siguiente`, `clan_cerrar` de Antigravity (slots 27/29..31/40/45/48/50/53).

## Verificaciones locales

Paper 26.1.2 / Java 25: 85 comprobaciones de runtime, 12 de entrega y una de
Skript, sin fallas. Dos clientes, Essentials real vía Vault, cofre con meta/PDC,
reconexión, dos reinicios y bloqueo por journal pendiente. E2/Estadisticas reales.
Supervivencia y flechas recorren eventos Bukkit; la exclusión de arena se comprueba
directamente en el listener E9 para separar la invulnerabilidad de teletransporte
de Essentials. Los comandos del fixture usan PluginCommand síncrono porque Paper
difiere performCommand anidado. No certifica el conjunto remoto ni el cliente visual.

```text
python tools/probar_clanes_paper.py --java <java25.exe> --base .local/testsrv --node <node.exe> --node-modules .local/asw-test/node_modules
```

## Pendientes y límites

Base FINAL remota no verificada; no se armó ni publicó un FINAL sobre una base supuesta.
Sin carga/consola remota ni cliente visual. E4/E5 aún no implementados: API lista,
sin simular cazas/criaturas; pesca vanilla entra por E2. Guerra territorial sólo diseño.
La recuperación de caídas en medio de Vault/inventario es conservadora: journal bloquea
todo hasta reconciliación manual, sin prometer atomicidad distribuida con Essentials.
Progreso de actividades se guarda cada 30 s; movimientos de plata/ítems son sincrónicos.
'''
    (ROOT/'build/deploy/e9-clanes.md').write_text(text,encoding='utf8')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--jdk',type=Path,required=True)
    ap.add_argument('--server',type=Path,default=ROOT/'.local/testsrv');ap.add_argument('--papi',type=Path)
    a=ap.parse_args();build(a.jdk.resolve(),a.server.resolve(),a.papi)
