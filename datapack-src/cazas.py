"""E4: Cazas. Reutiliza arte existente; no dibuja, publica ni despliega."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile
import yaml

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/cazas'
IDS=('colmena','eclipse','brasas','vacio')
PIECES={'helmet':'head','chestplate':'chest','leggings':'legs','boots':'feet'}


def config():
    from dueno import DUENOS
    from escala import VIDA_REF,DANO_GOLPE_JEFE,DANO,VIDA_PIEZA,DEFENSA_SET,DEF_REPARTO
    art=json.loads((ROOT/'datapack-src/pack-source/arte_sistemas/manifiesto.json').read_text(encoding='utf8'))
    names=['Rey de la Colmena','Lobo Eclipse','Señor de las Brasas','Coloso Vacío']
    mobs=[r['id'] for r in art['jefes_caza']]
    mats=['quitina_arana','colmillo_lunar','nucleo_brasa','esencia_vacio']
    rares=['corona_reina_arana','ojo_eclipse','cuerno_brasa','corazon_vacio']
    weapons=['aguijon_colmena','colmillo_eclipse','martillo_brasas','daga_vacio']
    two=['2p: +5% daño contra arañas.','2p: +5% daño a enemigos con menos de 50% de vida.','2p: +5% daño en el Nether.','2p: +5% daño en el End.']
    four=['4p Plaga: 3 pulsos de 15% espada del tier (8 s).','4p Sed de sangre: los golpes curan 2% de vida (1 s).','4p Fénix: evita daño letal y vuelve con 30% vida (5 min).','4p Agujero negro: atrae hasta 6 enemigos, 25% espada (20 s).']
    hunts={k:dict(name=names[i],mob=mobs[i],material=mats[i],**{'material-name':['Quitina de araña','Colmillo lunar','Núcleo de brasa','Esencia del vacío'][i],'rare-name':['Corona de la Colmena','Ojo del Eclipse','Cuerno de Brasa','Corazón del Vacío'][i],'set-name':k.title()},rare=rares[i],weapon=weapons[i],**{'weapon-name':['Colmillo de la Colmena','Garra del Eclipse','Brasa Eterna','Fragmento del Vacío'][i]},two=two[i],four=four[i],targets=[['SPIDER','CAVE_SPIDER'],['WOLF','ZOMBIE'],['BLAZE','MAGMA_CUBE','WITHER_SKELETON'],['ENDERMAN','ENDERMITE','SHULKER']][i],worlds=[['world'],['world'],['world_nether'],['world_the_end']][i]) for i,k in enumerate(IDS)}
    armor={}
    for k in IDS:
        armor[k]={}
        for piece,slot in PIECES.items():
            defense=round(DEFENSA_SET[1]*DEF_REPARTO[piece]*.9)
            equippable=dict(slot=slot,equip_sound='minecraft:item.armor.equip_leather') if piece=='helmet' else dict(slot=slot,asset_id='astral:'+k)
            components={'minecraft:custom_data':f'{{astral:{{id:"caza_{k}_{piece}",type:"armor",set:"{k}",tier:1,piece:"{piece}",def:{defense}}}}}',
                'minecraft:custom_name':{'text':{'helmet':'Casco','chestplate':'Pechera','leggings':'Pantalones','boots':'Botas'}[piece]+' de '+k.title(),'italic':False,'color':'light_purple'},
                'minecraft:item_model':'astral:'+k+'_'+piece,
                'minecraft:equippable':equippable,
                'minecraft:attribute_modifiers':[dict(id=f'astral:caza_{k}_{piece}_vida',type='minecraft:max_health',amount=VIDA_PIEZA[1]*.9,operation='add_value',slot=slot)],
                'minecraft:unbreakable':{}}
            # JSON is valid SNBT for structured values; custom_data retains the canonical ID format.
            import re
            attrs=[]
            for key,value in components.items():
                encoded=value if key=='minecraft:custom_data' else json.dumps(value,ensure_ascii=False,separators=(',',':'))
                attrs.append(key+'='+encoded)
            armor[k][piece]='minecraft:leather_'+piece+'['+','.join(attrs)+']'
    levels={str(n):dict(price=p,kills=q,hunter=h,tier=t,xp=x,health=hp,damage=d) for n,p,q,h,t,x,hp,d in [
        (1,2500,15,1,1,50,4,1),(2,10000,30,3,3,125,6,1.2),(3,40000,50,5,5,300,9,1.4),(4,150000,75,7,7,700,13,1.6),(5,600000,100,9,8,1500,18,1.8)]}
    return dict(publico=False,owners=DUENOS,title=next(m for m in art['menus'] if m['sistema']=='E4')['titulo_deluxemenus'],hunts=hunts,levels=levels,
        **{'xp-levels':{str(n):x for n,x in enumerate([0,100,300,700,1500,3000,5500,9000,14000],1)}},
        health={str(t):v for t,v in VIDA_REF.items()},damage={str(t):v for t,v in DANO_GOLPE_JEFE.items()},sword={str(t):v for t,v in DANO.items()},armor=armor)


def write_zip(path,files):
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(files.items()):
            info=zipfile.ZipInfo(n,(2026,12,8,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,b)


def menu_access(body):
    data=yaml.safe_load(body);items=data['items'];old=items.pop('e4_cazas',None)
    used={s for v in items.values() for s in ([v['slot']] if 'slot' in v else v.get('slots',[]))}
    slot=next((s for s in (45,43,42,41,40,39,38,37,36,44,47,48,50,51,52) if s not in used),None)
    if slot is None:raise ValueError('Sin casilla libre para E4')
    items['e4_cazas']=dict(material='PAPER',slot=slot,item_model='astral:items_expansion/contrato_caza',display_name='&6Gremio de Cazadores',lore=['&7Encargos, jefes y sets de caza.'],view_requirement=dict(requirements=dict(e4={'type':'has permission','permission':'astral.cazas.ver'})),click_commands=['[close]','[player] cazas<delay=3>'])
    return yaml.safe_dump(data,allow_unicode=True,sort_keys=False)


def mythic(cfg):
    from mobs.tamanos import spawn_skills
    result={}
    for k,row in cfg['hunts'].items():
        entity={'colmena':'SPIDER','eclipse':'WOLF','brasas':'IRON_GOLEM','vacio':'IRON_GOLEM'}[k]
        # 08/12: tamano final desde el nacimiento con sync=true (sin ajuste tardio de AstralTamanos).
        model_skills=(spawn_skills(row['mob'],1.0,entity,initial_scale=1)
                      if entity!='WOLF' else [f'model{{m={row["mob"]};s=1.0;sync=true}} @self ~onSpawn',
                                              f'model{{m={row["mob"]};s=1.0;sync=true}} @self ~onLoad'])
        result[row['mob']]=dict(Type=entity,Display=row['name'],Health=2000,
            Options=dict(PreventOtherDrops=True,PreventSunburn=True,Despawn=False,Silent=True,FollowRange=48,PreventRandomEquipment=True),
            Skills=[*model_skills,'addtag{tag=astral.jefe} @self ~onSpawn','addtag{tag=astral.sinestados} @self ~onSpawn','addtag{tag=clearlag_exclude} @self ~onSpawn','state{s=spawn} @self ~onSpawn','state{s=death} @self ~onDeath'])
    result['astral_npc_maestra_gremio']=dict(Type='VILLAGER',Display='&6Maestra del Gremio',Health=100,Options=dict(NoAI=True,Invincible=True,Silent=True,PreventOtherDrops=True,Despawn=False),Skills=['model{m=astral_npc_maestra_gremio;s=1.0} @self ~onSpawn','state{s=hablar} @self ~onInteract','addtag{tag=astral.sincombate} @self ~onSpawn'])
    return yaml.safe_dump(result,allow_unicode=True,sort_keys=False)


def existing_art():
    cfg=config();ids=[x[f] for x in cfg['hunts'].values() for f in ('material','rare')]+['contrato_caza']
    with zipfile.ZipFile(ROOT/'build/AstralRPG-Textures.zip') as z:
        files={n:z.read(n) for n in z.namelist() if '/gremio_cazadores_' in n or any(n.endswith('/'+i+ext) for i in ids for ext in ('.json','.png'))}
        providers=[]
        for p in json.loads(z.read('assets/minecraft/font/default.json'))['providers']:
            if '/gremio_cazadores_' in p.get('file',''):providers.append(p)
            if p['type']=='space':
                advances={c:v for c,v in p['advances'].items() if ord(c) in (0xf700,0xf701,0xf702) or 0xf710<=ord(c)<=0xf71f}
                if advances:providers.append(dict(type='space',advances=advances))
        if sum('/gremio_cazadores_' in p.get('file','') for p in providers)!=6:raise ValueError('Falta panel E4 exportado')
        files['assets/astral/font/e4.json']=json.dumps(dict(providers=providers),ensure_ascii=False).encode()
    root=ROOT/'datapack-src/pack-source/armaduras_nuevas'
    for folder,prefix in [('items','items'),('models','models'),('equipment','equipment'),('textures','textures')]:
        for p in (root/folder).rglob('*'):
            if p.is_file() and any(p.stem==k or p.stem.startswith(k+'_') for k in IDS):files['assets/astral/'+prefix+'/'+p.relative_to(root/folder).as_posix()]=p.read_bytes()
    for k in IDS:
        for piece in PIECES:
            if 'assets/astral/items/'+k+'_'+piece+'.json' not in files:raise ValueError('Falta armadura '+k+'_'+piece)
    if (OUT/'model-delta.zip').exists():
        with zipfile.ZipFile(OUT/'model-delta.zip') as z:files.update({n:z.read(n) for n in z.namelist()})
    return files


def build(jdk,server):
    OUT.mkdir(parents=True,exist_ok=True);work=Path(tempfile.mkdtemp(prefix='e4-build-',dir=ROOT/'.local'));classes=work/'classes';classes.mkdir()
    deps=[*(server/'libraries').rglob('*.jar'),*(server/'versions').rglob('*.jar'),*(server/'plugins').glob('*.jar')]
    source=ROOT/'datapack-src/runtime'
    subprocess.run([str(jdk/('java.exe' if os.name=='nt' else 'java')),'-m','jdk.compiler/com.sun.tools.javac.Main','-encoding','UTF-8','-nowarn','-classpath',os.pathsep.join(map(str,deps)),'-d',str(classes),*[str(source/(n+'.java')) for n in ('AstralSets','AstralColecciones','AstralCazas','AstralExpansionCombat')]],check=True)
    cfg=config();body=yaml.safe_dump(cfg,allow_unicode=True,sort_keys=False)
    files={p.relative_to(classes).as_posix():p.read_bytes() for p in (classes/'astral').glob('AstralCazas*.class')}
    files.update({p.relative_to(classes).as_posix():p.read_bytes() for p in (classes/'astral').glob('AstralExpansionCombat*.class')})
    files['config.yml']=body
    files['plugin.yml']="name: AstralCazas\nversion: 1.0.5\nmain: astral.AstralCazas\napi-version: '26.1.2'\ndepend: [MythicMobs, AstralSets, AstralColecciones, AstralAccesorios]\nsoftdepend: [Vault, AstralParty, AstralProgression, AstralJefesInmunes, AstralTamanos]\ncommands:\n  cazas: {}\npermissions:\n  astral.cazas.admin:\n    default: op\n  astral.cazas.ver:\n    default: false\n"
    write_zip(OUT/'AstralCazas.jar',files)
    for name,folder in [('AstralSets','sets-armadura'),('AstralColecciones','colecciones')]:
        original=ROOT/f'build/{folder}/{name}.jar'
        with zipfile.ZipFile(original) as z:files={n:z.read(n) for n in z.namelist() if not n.startswith('astral/'+name)}
        files.update({p.relative_to(classes).as_posix():p.read_bytes() for p in (classes/'astral').glob(name+'*.class')})
        write_zip(OUT/(name+'.jar'),files)
    from expansion_combate import cazas_skills
    skills=cazas_skills()
    (OUT/'cazas-skills.yml').write_text(yaml.safe_dump(skills,sort_keys=False),encoding='utf8')
    (OUT/'config.yml').write_text(body,encoding='utf8');(OUT/'cazas.yml').write_text(mythic(cfg),encoding='utf8');write_zip(OUT/'pack-delta.zip',existing_art())
    for name in ('principal','guia_astral'):
        # Fuente publicada E10; no incorporar menus.py/guia_cofre.py con trabajo previo.
        body=subprocess.check_output(['git','show','HEAD:build/lore/'+name+'.yml'],cwd=ROOT).decode('utf8')
        (OUT/(name+'.yml')).write_text(menu_access(body),encoding='utf8')
    import rankings
    (OUT/'astral_rankings.sk').write_text(rankings.skript(),encoding='utf8')
    delivery()
    print('E4 generado:',OUT)


def delivery():
    rows=[]
    for p in sorted(OUT.iterdir()):
        if p.suffix not in ('.jar','.yml','.zip','.sk'):continue
        dest='plugins/Skript/scripts/'+p.name if p.suffix=='.sk' else 'plugins/'+p.name if p.suffix=='.jar' else 'plugins/AstralCazas/config.yml (primera instalación)' if p.name=='config.yml' else 'DELTA, no instalar como pack completo' if p.suffix=='.zip' else 'plugins/MythicMobs/Skills/cazas-skills.yml' if p.name=='cazas-skills.yml' else 'plugins/MythicMobs/Mobs/cazas.yml' if p.name=='cazas.yml' else 'plugins/DeluxeMenus/gui_menus/'+p.name
        rows.append(f'| `build/cazas/{p.name}` | `{dest}` | `{hashlib.sha256(p.read_bytes()).hexdigest()}` |')
    for model in [v['mob'] for v in config()['hunts'].values()]+['astral_npc_maestra_gremio']:
        p=ROOT/f'build/models/{model}.bbmodel'
        if not p.exists():raise FileNotFoundError(p)
        rows.append(f'| `build/models/{model}.bbmodel` (Antigravity existente) | `plugins/BetterModel/models/{model}.bbmodel` | `{hashlib.sha256(p.read_bytes()).hexdigest()}` |')
    header='# E4 — Gremio de Cazadores\n\nPreparado local. Privado por defecto; sin despliegue ni anuncios. Paper 26.1.2 / Java 25.\n\n| Local | Destino | SHA-256 |\n|---|---|---|\n'+'\n'.join(rows)+'\n\n'
    details=(ROOT/'docs/CAZAS.md').read_text(encoding='utf8')
    report=OUT/'pruebas.json'
    if report.exists():
        tested=json.loads(report.read_text(encoding='utf8'))
        if tested.get('failures')==0 and tested.get('sha256')==hashlib.sha256((OUT/'AstralCazas.jar').read_bytes()).hexdigest():
            header+=f"Ensayo de este JAR: {tested['runtime_checks']} controles de runtime y {tested['output_checks']} de entrega, sin fallas.\n\n"
    (ROOT/'build/deploy/e4-cazas.md').write_text(header+details,encoding='utf8')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--jdk',type=Path,required=True);ap.add_argument('--server',type=Path,default=ROOT/'.local/testsrv');a=ap.parse_args();build(a.jdk.resolve(),a.server.resolve())
