"""E3: Árbol Minero, interfaz y entrega aislada; no despliega ni sube a R2."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import zipfile
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/arbol-minero'
BRANCHES = [('velocidad','Velocidad',0,'Prisa', ['Pulso de piedra','Manos de oro','Prisa Astral']),
            ('fortuna','Fortuna',1,'+2% de probabilidad de duplicar drops por rango', ['Veta afortunada','Gema oculta','Fortuna Astral']),
            ('taladro','Taladros',3,'', ['Motor Astral','Filtro de polvo','Broca de gemas']),
            ('plata','Plata',5,'+1% de venta rápida de Minas por rango', ['Bolsillo de plata','Mercader minero','Tesoro Astral']),
            ('polvo','Polvo',7,'+5% de polvo por rango', ['Polvo brillante','Tamiz dorado','Núcleo de polvo']),
            ('reserva','Reserva',8,'', ['Reserva de prisa','Reserva de fortuna','Reserva de polvo'])]


def config():
    # 18 pasivos + 3 activas. La sexta rama es una mezcla pequeña, con los mismos topes.
    nodes = {}
    for prefix,branch,col,effect,names in BRANCHES:
        for i,name in enumerate(names,1):
            e = effect
            if prefix == 'velocidad': e = '+1 carga de Prisa por rango; cada 3 cargas sube un nivel (tope III)'
            if prefix == 'taladro': e = ['+1 carga de Prisa por rango con taladro','+5% polvo por rango con taladro','+2% duplicar drops por rango con taladro'][i-1]
            if prefix == 'reserva': e = ['+1 carga de Prisa por rango','+1% duplicar drops por rango','+5% polvo por rango'][i-1]
            nodes[prefix+str(i)] = dict(name=name,branch=branch,slot=i*9+col,max=3,unlock=1+(i-1)*3,parent=prefix+str(i-1) if i>1 else '',effect=e)
    for id,name,slot,effect in [('pulso','Pulso Minero',38,'Área 3×3 durante 5 s · enfriamiento 180 s'),('lluvia','Lluvia de Gemas',40,'Doble drop durante 10 s · enfriamiento 180 s'),('ojo','Ojo del Topo',42,'Resalta hasta 32 minerales cercanos durante 15 s · enfriamiento 120 s')]:
        nodes[id] = dict(name=name,branch='Activas',slot=slot,max=1,unlock=3,parent='',effect=effect)
    return dict(publico=False,**{'mining-worlds':['world','world_nether','world_the_end','astral_minas']},
                weights=dict(coal=1,copper=1,iron=2,gold=3,redstone=1,lapis=2,diamond=10,emerald=10,quartz=1,netherite=50,amethyst=5,obsidian=5),nodes=nodes)


def menu_access(body, guide=False):
    """Shift derecho en Guía; conserva clics normales/E1 y Shift izquierdo E2."""
    menu=yaml.safe_load(body)
    # E1/E2 pueden haber clonado una variante E3 al regenerarse: reconstruir sólo
    # nuestras variantes desde sus filas base, sin duplicarlas ni escalar prioridades.
    menu['items']={k:v for k,v in menu['items'].items() if 'e3' not in k.split('_')}
    candidates={k:v for k,v in menu['items'].items() if
                (v.get('slot') in (0,1,2) if guide else k=='guia' or k.startswith('guia_'))}
    priorities=sorted({v.get('priority',10) for v in candidates.values()})
    for value in candidates.values():value['priority']=100+priorities.index(value.get('priority',10))
    for key,value in list(menu['items'].items()):
        if key not in candidates: continue
        v=copy.deepcopy(value)
        v['priority']=value['priority']-50
        v.setdefault('view_requirement',{}).setdefault('requirements',{})['e3']={'type':'has permission','permission':'astral.arbolminero.ver'}
        v.setdefault('lore',[]).append('&6Shift + clic derecho: Árbol Minero.')
        v['shift_right_click_commands']=['[close]','[player] arbolminero<delay=3>']
        menu['items'][key+'_e3']=v
    return yaml.safe_dump(menu,allow_unicode=True,sort_keys=False)


def mining_hooks(body):
    """Entrega con E3; Minas base sigue generándose sin una dependencia nueva obligatoria."""
    replacements=[
        ('function am_count(p: player, i: number, n: number):',
         'function am_count(p: player, i: number, n: number):\n    astral mining count {_n} for {_p}'),
        ('    return am_tool_area({_p}\'s tool)',
         '    set {_area} to am_tool_area({_p}\'s tool)\n    if astral mining "pulse" of {_p} > 0:\n        return max(4, {_area})\n    return {_area}'),
        ('    return {_d::*}',
         '    # E3: todo sigue pasando despues por am_give/AstralMinasLimite.\n    if {_d::1} is set:\n        set {_e3} to astral mining "fortune" of {_p}\n        chance of min(100, {_e3})%:\n            set {_extra::*} to {_d::*}\n            add {_extra::*} to {_d::*}\n    return {_d::*}'),
        ('    return round({_total} * 100) / 100',
         '    # E3: conserva recorte y renacer; Bosque no recibe este bonus.\n    if name of world of {_p} is "astral_minas":\n        set {_total} to {_total} * (1 + (astral mining "silver" of {_p}) / 100)\n    return round({_total} * 100) / 100')]
    for before,after in replacements:
        if body.count(before)!=1:raise ValueError('Cambio incompatible de Minas: '+before)
        body=body.replace(before,after)
    return body


def assets(cfg):
    from PIL import Image, ImageDraw, ImageOps
    from adventure_ui import panel
    from services_ui import png, glyph_parts, outlined, picture_card
    im=panel('principal');d=ImageDraw.Draw(im)
    d.rectangle((24,30,199,55),fill='#151f35');outlined(im,'CORAZON ASTRAL',(112,38))
    d.rectangle((24,56,199,166),fill='#151f35')
    # Filigrana de constelación, con nodos en los centros reales de la grilla.
    for col in (0,1,3,5,7,8):
        x=40+18*col;d.line((x,84,x,120),fill='#b59a62',width=1)
        d.line((x,120,112,138),fill='#625233',width=1)
    for n in cfg['nodes'].values():
        x=40+n['slot']%9*18;y=66+n['slot']//9*18
        d.ellipse((x-8,y-8,x+8,y+8),fill='#242d39',outline='#cfb875')
    files={};providers=[];advances={'\ue900':-32,'\ue904':32}
    for i,((part,ascent),char,back) in enumerate(zip(glyph_parts(im,56),('\ue901','\ue903'),('\ue902','\ue905'))):
        path=f'font/e3/frame_{i}.png';files['assets/astral/textures/'+path]=png(part)
        providers.append(dict(type='bitmap',file='astral:'+path,height=part.height,ascent=ascent,chars=[char]));advances[back]=-(part.getbbox()[2]+1)
    providers.append(dict(type='space',advances=advances));files['assets/astral/font/e3.json']=json.dumps(dict(providers=providers)).encode()
    preview=im.copy()
    # Reutilizar ilustraciones terminadas propias de Cavernas: misma dirección de arte,
    # sin iconos geométricos de reserva ni assets licenciados.
    portraits=['veta_zafiro','veta_zafiro_honda','cristal_caverna',
               'veta_jade','veta_jade_honda','geoda_estelar',
               'veta_onix','veta_onix_honda','veta_geoda_estelar',
               'veta_topacio','veta_topacio_honda','veta_opalo',
               'polvo_cristal','veta_amatista','veta_amatista_honda',
               'veta_rubi','veta_rubi_honda','veta_opalo_honda',
               'veta_cristal_caverna','geoda_estelar','cristal_caverna','geoda_estelar']
    for idx,id in enumerate([*cfg['nodes'],'info']):
        n=cfg['nodes'].get(id,dict(slot=45,name='Guía',branch=''))
        icon=Image.new('RGBA',(72,72));draw=ImageDraw.Draw(icon)
        draw.ellipse((2,2,69,69),fill='#1e2632',outline='#b59a62',width=2)
        art=Image.open(ROOT/f'datapack-src/pack-source/arte-19-11/cavernas/{portraits[idx]}.png').convert('RGBA')
        art=ImageOps.contain(art,(60,60),Image.Resampling.LANCZOS)
        icon.alpha_composite(art,((72-art.width)//2,(72-art.height)//2))
        files[f'assets/astral/textures/e3/{id}.png']=png(icon)
        files[f'assets/astral/models/item/e3/{id}.json']=json.dumps(dict(parent='minecraft:item/generated',textures={'layer0':f'astral:e3/{id}'})).encode()
        files[f'assets/astral/items/e3/{id}.json']=json.dumps({'model':{'type':'minecraft:model','model':f'astral:item/e3/{id}'}}).encode()
        preview.alpha_composite(icon.resize((16,16)),(32+18*(n['slot']%9),58+18*(n['slot']//9)))
    preview.resize((672,840)).save(OUT/'vista.png')
    return files


def delivery():
    body='# E3 — Árbol Minero\n\nPreparado localmente, oculto. No desplegado ni anunciado.\n\n| Archivo local | Destino | SHA-256 |\n|---|---|---|\n'
    for name,dest in [('AstralArbolMinero.jar','plugins/AstralArbolMinero.jar'),('astral_minas.sk','plugins/Skript/scripts/astral_minas.sk'),('principal.yml','plugins/DeluxeMenus/gui_menus/principal.yml'),('guia_astral.yml','plugins/DeluxeMenus/gui_menus/guia_astral.yml')]:
        body+=f'| build/arbol-minero/{name} | {dest} | `{hashlib.sha256((OUT/name).read_bytes()).hexdigest()}` |\n'
    body+='''
Requiere Paper 26.1.2 / Java 25, E2 AstralColecciones, AuraSkills, Skript, Vault con
proveedor económico, DeluxeMenus y el AstralMinasLimite vigente. No subir catálogo,
fixtures, reportes ni vistas al servidor. El catálogo/config inicial está dentro del JAR.
Conservar `plugins/AstralArbolMinero/config.yml` y `players/` si existen; respaldarlos.
El script incluye `/subir`, renacer, limpiar piso, recorte 25/11, área y límites actuales.

## Pack (pendiente de base remota)

`build/arbol-minero/pack-delta.zip` NO es un pack instalable. No se verificó el
resource-pack-sha1 remoto. Claude debe leerlo del panel, obtener exactamente ese FINAL
y superponer E2 si aún no está instalado; después aplicar E3:

```text
python datapack-src/arbol_minero.py --jdk <bin-java25> --base-final <FINAL-con-E2.zip> --base-sha1 <sha1-exacto-de-esa-base>
```

El generador exige fuente E2 en la base y hash idéntico; preserva bytes de todas las
entradas fuera del delta E3. Deja FINAL exclusivamente en
`.local/terceros/AstralRPG-privado/build/entregas/e3-arbol-minero/AstralRPG-Textures-FINAL.zip`;
hashes en `build/arbol-minero/pack-base.json`. Claude publica en R2, verifica descarga y
actualiza `resource-pack-sha1`. No usar ZIP público como base ni eliminar componentes previos.

## Instalación y comandos

Confirmar servidor vigente: CLAUDE.md indica Empower, Aternos queda como copia.
No se tocó ninguno. Si Aternos no permite JAR propio, informar bloqueo; sin APIs privadas.
Coordinar apagado/reinicio completo con el dueño (o reinicio diario). Respaldar y subir
los cuatro destinos de la tabla, junto al FINAL y E2 completo si faltaba. No usar PlugMan
ni `/reload` de Bukkit. Nunca sustituir mundos ni Worlds > Upload sobre world.

Tras arrancar, revisar consola, `plugins`, `version AstralArbolMinero`,
`arbolminero publico no`, `colecciones publico no`. No abrir ni anunciar Discord.
Cambios posteriores solo de menús: `dm reload`; script solo: `skript reload astral_minas`
con el JAR E3 ya cargado. El JAR nuevo requiere reinicio. `/arbolminero` abre interfaz.
Admin: `/arbolminero publico si|no` (permiso `astral.arbolminero.admin`).

## Probar en /sala y minas

- `/modo admin`, `/sala`, `/arbolminero`: ver marco, constelación, iconos 72 px y lore.
- `/menu` → Guía, Shift derecho abre árbol; Shift izquierdo E2 y clics E1 siguen funcionando.
- Guía Astral: Shift derecho en primera tarjeta; revisar navegación normal.
- Con otra cuenta incluso OP: sin acceso ni bonus; probar abrir/cerrar y dejar privado.
- Comparar retroactivo y polvo; reconectar/reiniciar: no vuelve a dar la semilla.
- Comprar nodos, dependencias, puntos, costos; seleccionar una activa; Shift clic en reinicio:
  cobra `1000 × nivel` plata y devuelve exactamente el polvo gastado.
- Survival: mina con pico; Pulso 3×3 5 s, Lluvia doble drop 10 s, Ojo 15 s personal.
- Minas: taladros 2×1/2×2/3×3/4×4 en bordes/piso, Pulso nunca reduce área existente;
  Fortuna/Lluvia pasan por am_give y AstralMinasLimite, incluso sobrantes/autoventa.
- Venta rápida: bonus hasta +9% sobre precio recortado y renacer; bosque sin bonus.
- Probar `/subir`, renacer, limpieza de piso y evacuación al reset; no cambian sus reglas.
- Verificar con protecciones remotas de Survival y todos los plugins del servidor.

Balance y límites: `docs/ARBOL_MINERO.md`. Ensayo local: `build/arbol-minero/pruebas.json`.
Revisión visual en cliente y despliegue siguen pendientes; la vista PNG es una composición.

## Verificación reproducible

```text
python tools/probar_arbol_minero_paper.py --java <java25.exe> --base <Paper-local> --node <node.exe> --node-modules <node_modules>
python -m unittest test_minas_diamante3 test_minas_subir test_economia
python tools/verificar_terceros.py
```

El comando unittest se ejecuta con `datapack-src` en PYTHONPATH. Paper: 34 controles
de runtime, tres de Skript y tres de entrega correctos. Incluye conservación de
96 unidades al duplicar una pila de 48, privacidad, reconexión y protecciones de eventos.
Mil eventos de minado: 5 ms en este ensayo; no es una medición del servidor remoto.
Regresiones existentes: 26/27; falla previa `test_economia.Skript.test_generado_al_dia`
por salida de economía desactualizada respecto al bonus de mascotas del generador.
Ambos archivos son ajenos y se conservan sin cambios. Vault usa proveedor de prueba.
'''
    (ROOT/'build/deploy/e3-arbol-minero.md').write_text(body,encoding='utf8')


def build(jdk,server,base_final=None,base_sha1=None):
    from colecciones import write_zip
    if base_final:
        if not base_sha1 or hashlib.sha1(base_final.read_bytes()).hexdigest()!=base_sha1.lower(): raise ValueError('SHA-1 base incorrecto')
        with zipfile.ZipFile(base_final) as z:
            if 'assets/astral/font/e2.json' not in z.namelist(): raise ValueError('Aplicar E2 sobre la base vigente antes de E3')
    OUT.mkdir(parents=True,exist_ok=True);cfg=config();body=yaml.safe_dump(cfg,allow_unicode=True,sort_keys=False)
    (OUT/'catalogo.yml').write_text(body,encoding='utf8')
    classes=ROOT/'.local/arbol-minero-classes';classes.mkdir(parents=True,exist_ok=True)
    deps=[*(server/'libraries').rglob('*.jar'),*(server/'plugins').glob('*.jar'),ROOT/'build/colecciones/AstralColecciones.jar']
    subprocess.run([str(jdk/('java.exe' if os.name=='nt' else 'java')),'-m','jdk.compiler/com.sun.tools.javac.Main','-encoding','UTF-8','-nowarn','-classpath',os.pathsep.join(map(str,deps)),'-d',str(classes),str(ROOT/'datapack-src/runtime/AstralArbolMinero.java')],check=True)
    jar={p.relative_to(classes).as_posix():p.read_bytes() for p in (classes/'astral').glob('AstralArbolMinero*.class')}
    jar['config.yml']=body
    jar['plugin.yml']="name: AstralArbolMinero\nversion: 1.0.1\nmain: astral.AstralArbolMinero\napi-version: '26.1.2'\ndepend: [AstralColecciones, AuraSkills, Skript, Vault]\ncommands:\n  arbolminero: {}\npermissions:\n  astral.arbolminero.admin:\n    default: op\n  astral.arbolminero.ver:\n    default: false\n"
    write_zip(OUT/'AstralArbolMinero.jar',jar);delta=assets(cfg);write_zip(OUT/'pack-delta.zip',delta)
    if base_final:
        with zipfile.ZipFile(base_final) as z: final={n:z.read(n) for n in z.namelist()}
        final.update(delta);dest=ROOT/'.local/terceros/AstralRPG-privado/build/entregas/e3-arbol-minero/AstralRPG-Textures-FINAL.zip';dest.parent.mkdir(parents=True,exist_ok=True);write_zip(dest,final)
        (OUT/'pack-base.json').write_text(json.dumps(dict(base_sha1=base_sha1,final_sha1=hashlib.sha1(dest.read_bytes()).hexdigest()),indent=2)+'\n')
    import minas
    (OUT/'astral_minas.sk').write_text(mining_hooks(minas.script()),encoding='utf8')
    # Partir de E2 mantiene sus variantes E1/E2 en la misma casilla.
    (OUT/'principal.yml').write_text(menu_access((ROOT/'build/colecciones/principal.yml').read_text(encoding='utf8')),encoding='utf8')
    (OUT/'guia_astral.yml').write_text(menu_access((ROOT/'build/colecciones/guia_astral.yml').read_text(encoding='utf8'),True),encoding='utf8')
    delivery();print('E3: '+str(OUT))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--jdk',type=Path,required=True);ap.add_argument('--server',type=Path,default=ROOT/'.local/testsrv');ap.add_argument('--base-final',type=Path);ap.add_argument('--base-sha1')
    a=ap.parse_args();build(a.jdk.resolve(),a.server.resolve(),a.base_final.resolve() if a.base_final else None,a.base_sha1)
