"""E8: lógica de mazmorras y entrega aislada. Arte existente de Antigravity; sin despliegue."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import zipfile
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/mazmods'
MANIFEST = ROOT / 'datapack-src/pack-source/arte_sistemas/manifiesto.json'


def secret(raw):
    kind = raw['tipo']
    return dict(type=kind, trigger=raw.get('posicion_palanca', raw.get('posicion_cofre')),
                walls=raw.get('pared_bloques', []), wall=raw.get('bloque_pared_cerrada', 'minecraft:stone'),
                lever=raw.get('bloque_palanca_inicial', 'minecraft:lever[powered=false]'))


def puzzle(raw):
    p = raw['piezas']; kind = raw['tipo']
    nodes = p.get('palancas', p.get('placas', p.get('lamparas_3x3', [])))
    return dict(type=kind, nodes=[n['pos'] for n in nodes], chest=p['cofre'],
                start=p.get('boton_inicio', p.get('inicio', [])), red=p.get('piso_prohibido', []))


# 08/12 (dueno): en el Santuario los secretos/acertijos se veian mal (displays blancos flotando): sin E8 ahi.
SIN_E8 = {'santuario'}


def config():
    from mazmorras_puntaje import mazmorras
    from economia import TIEMPO_OBJETIVO
    from rankings import e8_rewards
    m = json.loads(MANIFEST.read_text(encoding='utf8'))
    cfg = dict(publico=False, timezone='America/Argentina/Buenos_Aires',
               title=next(x['titulo_deluxemenus'] for x in m['menus'] if x['sistema']=='E8'),
               dungeons={k:dict(name=n, worlds=w, target=TIEMPO_OBJETIVO[k]*60) for k,n,t,w in mazmorras() if k not in SIN_E8},
               rewards=e8_rewards(), prefabs={})
    for d in cfg['dungeons'].values():
        d['secrets']={}; d['puzzles']={}
    for x in m['mazmorras']['mazmorras_reales']:
        raw=json.loads((ROOT/x['ruta_json']).read_text(encoding='utf8'));d=cfg['dungeons'][x['id']]
        d['secrets']={s['id']:secret(s) for s in raw['secretos']}
        p=raw['sala_acertijo'];d['puzzles'][p['id']]=puzzle(p)
    for x in m['mazmorras']['prefabs']:
        p=x['marcadores_relativos'];kind=x['subtipo']
        if kind=='palanca_escondida': data=dict(type=kind,trigger=p['palanca']['pos'],lever=p['palanca']['bloque'],walls=[])
        elif kind=='cofre_parkour': data=dict(type=kind,trigger=p['cofre']['pos'],walls=[])
        elif kind=='pared_falsa':
            a,b=p['pared_centro']['rango']
            walls=[[i,j,k] for i in range(a[0],b[0]+1) for j in range(a[1],b[1]+1) for k in range(a[2],b[2]+1)]
            data=dict(type=kind,trigger=p['cofre']['pos'],walls=walls,wall=p['pared_centro']['bloque'])
        else: data=puzzle(dict(tipo=kind,piezas=p))
        cfg['prefabs'][kind]=data
    return cfg


def menu_access(body):
    data=yaml.safe_load(body);items=data['items'];items.pop('e8_mazmods',None)
    used={s for v in items.values() for s in ([v['slot']] if 'slot' in v else v.get('slots',[]))}
    slot=next((s for s in (46,50,51,52,44,43,42,41,40) if s not in used),None)
    if slot is None: raise ValueError('Sin casilla libre para E8')
    items['e8_mazmods']=dict(material='PAPER',slot=slot,item_model='astral:items_expansion/menu/nota_s_plus',
        display_name='&6Mazmorras: semana y reporte',lore=['&7Afijo, bendición, nota y ranking semanal.'],
        view_requirement=dict(requirements={'e8':{'type':'has permission','permission':'astral.mazmods.ver'}}),
        click_commands=['[close]','[player] mazmods<delay=3>'])
    return yaml.safe_dump(data,allow_unicode=True,sort_keys=False)


def wave_hook(lines):
    """La cola aumenta antes de los pop, manteniendo composición y tope de vivos."""
    needle='scoreboard players operation @s ad.qm += @s ad.n'
    if needle not in lines: raise ValueError('Cambió la cola de oleadas')
    at=lines.index(needle)+1
    return lines[:at]+['execute if entity @a[tag=astral.e8.enjambre,distance=0..] run scoreboard players set #e8 ad.n 130',
        'execute if entity @a[tag=astral.e8.enjambre,distance=0..] run scoreboard players operation @s ad.qm *= #e8 ad.n',
        'execute if entity @a[tag=astral.e8.enjambre,distance=0..] run scoreboard players add @s ad.qm 99',
        'execute if entity @a[tag=astral.e8.enjambre,distance=0..] run scoreboard players set #e8 ad.n 100',
        'execute if entity @a[tag=astral.e8.enjambre,distance=0..] run scoreboard players operation @s ad.qm /= #e8 ad.n']+lines[at:]


def puntaje_hook(body):
    finish='    execute console command "astralstats fin %{_w}%"'
    if body.count(finish)!=1:raise ValueError('Cambió cierre de estadísticas')
    body=body.replace(finish,finish+'\n    # Esperar el despacho anidado de comandos antes de leer la nota E8.\n    wait 1 tick')
    marker='        set {pz.pend.nota::%{_u}%} to {_n}'
    # E8 calcula por copia, pero entrega sólo a los miembros originales elegibles.
    extra=''.join(f'        if loop-player has scoreboard tag "astral.e8.nota.{n}":\n            set {{_n}} to {n}\n' for n in range(3,7))
    if body.count(marker)!=1:raise ValueError('Cambió pz_fin')
    body=body.replace(marker,extra+marker)
    marker='    broadcast "&6&l✦ &e%name of {_p}% &6saco &f&l%{-pz.eq::%{_t}%::%{_j}%::nombre}% &6del cofre de &f%{_maz}%&6!"'
    if body.count(marker)!=1:raise ValueError('Cambió aviso de cofre')
    body=body.replace(marker,'    if {_p} has scoreboard tag "astral.e8.piloto":\n'+marker.replace('broadcast ','    send ')+' to {_p}\n    else:\n    '+marker)
    marker='        pz_cofre({_p}, arg-2, {_n})'
    if body.count(marker)!=1:raise ValueError('Cambió cobro')
    return body.replace(marker,marker+'\n        execute console command "mazmodsinternal cofre %name of {_p}% %arg-2%"')


def write_zip(path,files):
    path.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for name,data in sorted(files.items()):
            info=zipfile.ZipInfo(name,(2026,12,8,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,data)


def existing_art(source):
    """Copia bytes de Antigravity ya exportados; jamás vuelve a dibujar los assets."""
    items=json.loads((ROOT/'datapack-src/pack-source/items_expansion/manifiesto.json').read_text(encoding='utf8'))
    entries=next(v for v in items.values() if isinstance(v,list) and v and isinstance(v[0],dict) and 'id' in v[0])
    ids={x['id'] for x in entries if x.get('tanda')=='E8' and '/menu/' in x.get('item_model','')}
    with zipfile.ZipFile(source) as z:
        delta={n:z.read(n) for n in z.namelist() if 'mazmorras_mods_' in n or any(n.endswith('/'+iid+ext) for iid in ids for ext in ('.png','.json'))}
        providers=json.loads(z.read('assets/minecraft/font/default.json'))['providers'];selected=[]
        for p in providers:
            if 'mazmorras_mods_' in p.get('file',''):selected.append(p)
            if p['type']=='space':
                values={c:v for c,v in p['advances'].items() if ord(c) in (0xf700,0xf701,0xf702) or 0xf750<=ord(c)<=0xf75f}
                if values:selected.append(dict(type='space',advances=values))
        if len(ids)!=14 or sum('mazmorras_mods_' in p.get('file','') for p in selected)!=6:raise ValueError('Falta arte E8 exportado por Antigravity')
        for iid in ids:
            for prefix,ext in [('items/items_expansion/menu/','.json'),('models/item/items_expansion/menu/','.json'),('textures/item/items_expansion/menu/','.png')]:
                if 'assets/astral/'+prefix+iid+ext not in delta:raise ValueError('Falta asset E8: '+iid)
        delta['assets/astral/font/e8.json']=json.dumps(dict(providers=selected),ensure_ascii=False).encode('utf8')
        from expansion_combate import puzzle_art
        delta.update(puzzle_art(ROOT/'build/AstralRPG-Textures.zip',navigation=False))
        return delta


def build(jdk,server,papi=None):
    OUT.mkdir(parents=True,exist_ok=True);cfg=config()
    classes=ROOT/'.local/e8-classes';classes.mkdir(parents=True,exist_ok=True)
    deps=[*(server/'libraries').rglob('*.jar'),*(server/'versions').rglob('*.jar'),*(server/'plugins').glob('*.jar'),
          ROOT/'build/accesorios/AstralAccesorios.jar',ROOT/'build/colecciones/AstralColecciones.jar']
    if not any('placeholder' in p.name.lower() for p in deps):
        papi=papi or ROOT/'.local/party-probe/paper/plugins/placeholderapi.jar'
        if not papi.is_file():raise FileNotFoundError('Pasá --papi <PlaceholderAPI.jar> para compilar la integración TAB')
        deps.append(papi)
    sources=['AstralMazmods','AstralMazSecrets','AstralPuzzleDisplay','AstralEstadisticas','AstralRaros']
    subprocess.run([str(jdk/('java.exe' if os.name=='nt' else 'java')),'-m','jdk.compiler/com.sun.tools.javac.Main',
        '-encoding','UTF-8','-nowarn','-classpath',os.pathsep.join(map(str,deps)),'-d',str(classes),
        *[str(ROOT/f'datapack-src/runtime/{s}.java') for s in sources]],check=True)
    for name in ['AstralMazmods','AstralEstadisticas','AstralRaros']:
        files={p.relative_to(classes).as_posix():p.read_bytes() for p in (classes/'astral').glob(name+'*.class')}
        if name=='AstralMazmods':
            files.update({p.relative_to(classes).as_posix():p.read_bytes() for p in (classes/'astral').glob('AstralPuzzleDisplay*.class')})
            files.update({p.relative_to(classes).as_posix():p.read_bytes() for p in (classes/'astral').glob('AstralMazSecrets*.class')})
            files['config.yml']=yaml.safe_dump(cfg,allow_unicode=True,sort_keys=False)
            files['plugin.yml']="name: AstralMazmods\nversion: 1.0.1\nmain: astral.AstralMazmods\napi-version: '26.1.2'\nsoftdepend: [PlaceholderAPI, MythicMobs]\ncommands:\n  mazmods: {}\n  mazmodsinternal: {}\n  secreto: {}\n  acertijo: {}\npermissions:\n  astral.mazmods.admin:\n    default: op\n  astral.mazmods.ver:\n    default: false\n"
        elif name=='AstralEstadisticas':
            from estadisticas_mazmorra import PLUGIN_YML,config as stats_config
            files['plugin.yml']=PLUGIN_YML.replace('softdepend: [MythicMobs]','softdepend: [MythicMobs, AstralMazmods]')
            files['config.yml']=yaml.safe_dump(stats_config(),allow_unicode=True,sort_keys=False)
        else:
            with zipfile.ZipFile(ROOT/'build/accesorios/AstralRaros.jar') as z:
                files.update({n:z.read(n) for n in ['plugin.yml','config.yml']})
        write_zip(OUT/(name+'.jar'),files)
    (OUT/'config.yml').write_text(yaml.safe_dump(cfg,allow_unicode=True,sort_keys=False),encoding='utf8')
    # Una configuración de posiciones separada por mazmorra, editable y conservada en el servidor.
    for key,d in cfg['dungeons'].items():
        positions=dict(secrets=d['secrets'],puzzles=d['puzzles'])
        if not d['secrets']:positions['example']=dict(enabled=False,prefab='palanca_escondida',
            origin=['X','Y','Z'],command=f'/secreto poner {key} palanca_escondida',
            relative_trigger=cfg['prefabs']['palanca_escondida']['trigger'])
        (OUT/(key+'.yml')).write_text(yaml.safe_dump(positions,allow_unicode=True,sort_keys=False),encoding='utf8')
    from mazmorras_puntaje import script
    (OUT/'astral_puntaje.sk').write_text(script(),encoding='utf8')
    for name in ('principal','guia_astral','guia_astral_n'):
        source=ROOT/f'build/accesorios/{name}.yml'
        if not source.exists() and name=='guia_astral_n':
            (OUT/(name+'.yml')).unlink(missing_ok=True)
            continue
        if not source.exists(): raise FileNotFoundError(source)
        (OUT/(name+'.yml')).write_text(menu_access(source.read_text(encoding='utf8')),encoding='utf8')
    # Complemento acotado a las funciones waveN (sin ticks ni archivos ajenos).
    from mobs.tanda2 import generate
    files={'data/astral/function/load.mcfunction':''};generate(files)
    waves={k:v for k,v in files.items() if '/tanda2/' in k and __import__('re').search(r'/wave\d+\.mcfunction$',k)}
    waves['pack.mcmeta']=json.dumps({'pack':{'description':'Astral E8 · cola Enjambre','min_format':[101,1],'max_format':[101,1]}})
    write_zip(OUT/'zzzzzzzz-AstralRPG-E8.zip',waves)
    write_zip(OUT/'pack-delta.zip',existing_art(ROOT/'build/AstralRPG-Textures.zip'))
    from mazmods_entrega import delivery
    delivery(ROOT,OUT,cfg)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--jdk',type=Path,required=True)
    ap.add_argument('--server',type=Path,default=ROOT/'.local/testsrv')
    ap.add_argument('--papi',type=Path)
    a=ap.parse_args();build(a.jdk.resolve(),a.server.resolve(),a.papi)
