"""E5: pesca privada. Reutiliza arte Antigravity, sin dibujar ni desplegar."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import shutil
import copy
import zipfile
import yaml

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/pesca'


def write_zip(path,files):
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for name,body in sorted(files.items()):
            info=zipfile.ZipInfo(name,(2026,12,8,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,body)


def config():
    from escala import VIDA_REF,DANO_GOLPE
    from dueno import DUENOS
    art=json.loads((ROOT/'datapack-src/pack-source/items_expansion/manifiesto.json').read_text(encoding='utf8'))['items']
    marine=json.loads((ROOT/'datapack-src/pack-source/arte_sistemas/manifiesto.json').read_text(encoding='utf8'))
    fish={r['id']:dict(name=r['nombre'],model=r['item_model'],material='COD') for r in art if r.get('categoria')=='peces_trofeo'}
    items={r['id']:dict(name=r['nombre'],model=r['item_model'],material='FISHING_ROD' if r.get('categoria')=='canas_pesca' else 'PAPER') for r in art if r.get('tanda')=='E5' and r['id'] not in fish}
    rods={f'cana_t{t}_t{t+1}':dict(tier=t,speed=10+10*i,chance=.005+.005*i) for i,t in enumerate((1,3,5,7,9))}
    rods['cana_lava']=dict(tier=5,speed=30,chance=.015)
    for id,row in rods.items():
        extra='Pescar en lava del Nether y mejorar tu equipo marino.' if id=='cana_lava' else f'Pescar más rápido y sacar criaturas/trofeos (Tier {row["tier"]}+).'
        items[id]['lore']=[f"§7Velocidad de Pesca: +{row['speed']}%",f"§7Criatura marina: +{row['chance']*100:g}%",f"§7Requiere tier {row['tier']}",f"§eSirve para: §f{extra}"]
    bait_uses={
        'carnada_rapida':('§7Reduce el tiempo de picada (+50% velocidad).','§eSirve para: §fpescar más rápido (llevándola en mano secundaria o inventario).'),
        'carnada_criaturas':('§7+5% de probabilidad de pescar criaturas marinas.','§eSirve para: §ffarmear materiales marinos y accesorios Perla.'),
        'carnada_trofeos':('§7Sube la probabilidad de peces trofeo de 15% a 35%.','§eSirve para: §fcompletar colección de trofeos y venderlos por millones.'),
    }
    for bid,(desc,use) in bait_uses.items():
        if bid in items:items[bid]['lore']=[desc,use]
    mat_uses={
        'tinta_abisal':('Material de Calamar Abisal','Fabricar Caña T3-T4, Carnada de Trofeos y vender en Pesca (15.000$).'),
        'bateria_anguila':('Material de Anguila Eléctrica','Fabricar Caña de Batalla y vender en Pesca (20.000$).'),
        'caparazon_cangrejo':('Material de Cangrejo Acorazado','Fabricar Caña de Batalla y vender en Pesca (20.000$).'),
        'escama_serpiente':('Material de Serpiente Marina','Fabricar Arpón Abisal y vender en Pesca (20.000$).'),
        'aguijon_medusa':('Material de Medusa Tormenta','Fabricar Caña T7-T8 y vender en Pesca (25.000$).'),
        'coral_ahogado':('Material de Ahogado Ancestral','Fabricar Caña T5-T6, Carnada de Criaturas y vender en Pesca (25.000$).'),
        'tentaculo_abisal':('Material de Tentáculo Errante','Fabricar Caña T7-T8, Carnada Rápida y vender en Pesca (25.000$).'),
        'diente_tiburon':('Material raro de Tiburón Astral','Fabricar Arpón Abisal, Caña T9-T10 y vender en Pesca (250.000$).'),
        'escama_salamandra':('Material de Salamandra de Magma','Fabricar Caña de Lava y vender en Pesca (35.000$).'),
        'nucleo_magma_marino':('Material raro de Gólem de Magma Marino','Fabricar Caña de Lava, Caña T9-T10 y vender en Pesca (350.000$).'),
        'perla_leviatan':('Drop legendario del Leviatán Astral','Fabricar Caña T9-T10, canje legendario o vender en Pesca (5.000.000$).'),
    }
    for mid,(src_txt,use_txt) in mat_uses.items():
        if mid in items:items[mid]['lore']=[f'§7{src_txt}.',f'§eSirve para: §f{use_txt}']
    for fid in fish:
        rare_zone=fid in ('pez_linterna_abisal','pez_fantasma','pez_cometa','salmon_magma')
        hi_txt='50k$–5M$' if rare_zone else '25k$–2,5M$'
        fish[fid]['lore']=['§7Pez trofeo de Pesca Astral.',f'§eSirve para: §fColección + vender en /pesca ({hi_txt} según calidad) o canjear por premios.']
    names=['Calamar Abisal','Anguila Eléctrica','Cangrejo Acorazado','Serpiente Marina','Medusa Tormenta','Ahogado Ancestral','Tiburón Astral','Salamandra de Magma','Gólem de Magma Marino','Leviatán Astral']
    drops=['tinta_abisal','bateria_anguila','caparazon_cangrejo','escama_serpiente','aguijon_medusa','coral_ahogado','diente_tiburon','escama_salamandra','nucleo_magma_marino','perla_leviatan']
    creatures={r['id']:dict(name=names[i],drop=drops[i],model=r['id'],base='MAGMA_CUBE' if i in (7,8) else 'DROWNED',health=20 if i==9 else 4 if i in (6,8) else 1,damage=2 if i==9 else 1.2 if i in (6,8) else .8,rarity='Legendaria' if i==9 else 'Rara' if i in (6,8) else 'Normal') for i,r in enumerate(marine['criaturas_marinas'][:10])}
    creatures['astral_tentaculo_errante']=dict(name='Tentáculo Errante',drop='tentaculo_abisal',model='astral_tentaculo_errante',base='DROWNED',health=1,damage=.8,rarity='Normal')
    normal=['astral_'+s for s in ('calamar_abisal','anguila_electrica','cangrejo_acorazado','serpiente_marina','medusa_tormenta','ahogado_ancestral','tentaculo_errante')]
    # Pesos explícitos: raros 1/20 cada uno dentro del encuentro, no 1/3000 condicional para Leviatán.
    tables=dict(survival=normal[:3]*10+normal[4:5]*10+normal[-1:]*10+['astral_tiburon_astral'],oceano=normal*10+['astral_tiburon_astral']*4+['astral_golem_magma_marino']*4,lava=['astral_salamandra_magma']*19+['astral_golem_magma_marino'])
    fish_ids=list(fish)
    fish_tables=dict(survival=fish_ids[:8],oceano=[i for i in fish_ids if i!='salmon_magma'],lava=['salmon_magma','pez_cometa','pez_fantasma'])
    recipes={
        'cana_t1_t2':{'FISHING_ROD':1,'IRON_INGOT':8,'STRING':16},
        'cana_t3_t4':{'e5_cana_t1_t2':1,'COPPER_INGOT':8,'e5_tinta_abisal':4,'STRING':16},
        'cana_t5_t6':{'e5_cana_t3_t4':1,'GOLD_INGOT':8,'e5_coral_ahogado':4,'STRING':16},
        'cana_t7_t8':{'e5_cana_t5_t6':1,'DIAMOND':8,'e5_aguijon_medusa':4,'e5_tentaculo_abisal':4},
        'cana_t9_t10':{'e5_cana_t7_t8':1,'NETHERITE_INGOT':8,'e5_diente_tiburon':4,'e5_perla_leviatan':1},
        'cana_lava':{'e5_cana_t5_t6':1,'BLAZE_ROD':8,'e5_escama_salamandra':4,'e5_nucleo_magma_marino':2},
        'carnada_rapida':{'WHEAT':4,'SUGAR':2,'e5_tentaculo_abisal':1},
        'carnada_criaturas':{'ROTTEN_FLESH':4,'SPIDER_EYE':2,'e5_coral_ahogado':1},
        'carnada_trofeos':{'COD':4,'GOLD_NUGGET':8,'e5_tinta_abisal':1},
        'arpon_abisal':{'e5_diente_tiburon':8,'e5_escama_serpiente':16,'IRON_INGOT':32},
        'cana_batalla':{'e5_caparazon_cangrejo':16,'e5_bateria_anguila':8,'STRING':32},
    }
    sell_prices=dict(
        trophy_normal=[25000,120000,500000,2500000],
        trophy_rare=[50000,250000,1000000,5000000],
        rare_fish=['pez_linterna_abisal','pez_fantasma','pez_cometa','salmon_magma'],
        materials=dict(tinta_abisal=15000,bateria_anguila=20000,caparazon_cangrejo=20000,escama_serpiente=20000,aguijon_medusa=25000,coral_ahogado=25000,tentaculo_abisal=25000,escama_salamandra=35000,diente_tiburon=250000,nucleo_magma_marino=350000,perla_leviatan=5000000),
    )
    return dict(publico=False,owners=DUENOS,excluded=['arenas','duelos'],title=next(m['titulo_deluxemenus'] for m in marine['menus'] if m['sistema']=='E5'),items=items,fish=fish,rods=rods,baits=['carnada_rapida','carnada_criaturas','carnada_trofeos'],creatures=creatures,tables=tables,**{'fish-tables':fish_tables},recipes=recipes,**{'sell-prices':sell_prices},ingredients=list(dict.fromkeys(drops+['tentaculo_abisal']+fish_ids)),health={str(t):v for t,v in VIDA_REF.items()},damage={str(t):v for t,v in DANO_GOLPE.items()})


def menu_access(body):
    data=yaml.safe_load(body);items=data['items']
    for k in list(items):
        if k.startswith('e5_pesca'):items.pop(k)
    used={s for v in items.values() for s in ([v['slot']] if 'slot' in v else v.get('slots',[]))}
    slot=next((s for s in (43,42,41,40,39,38,37,36,44,47,48,50,51,52) if s not in used),None)
    if slot is None:
        # Guía llena: conservar izquierdo/arte y añadir derecho sin tapar otras funciones.
        original=next(v for v in items.values() if v.get('slot')==49)
        v=copy.deepcopy(original);v['priority']=0;v['left_click_commands']=v.pop('click_commands',v.get('left_click_commands',[]));v['right_click_commands']=['[close]','[player] pesca<delay=3>'];v['lore']=v.get('lore',[])+['&bClic derecho: Pesca Astral.'];v['view_requirement']=dict(requirements=dict(e5={'type':'has permission','permission':'astral.pesca.ver'}));items['e5_pesca']=v
        for k,row in list(items.items()):
            if k.startswith('e5_pesca') or row.get('slot')!=49 or 'shift_right_click_commands' not in row:continue
            variant=copy.deepcopy(row);variant['priority']=-1;variant['left_click_commands']=variant.pop('click_commands',variant.get('left_click_commands',[]));variant['right_click_commands']=v['right_click_commands'];variant['lore']=variant.get('lore',[])+['&bClic derecho: Pesca Astral.'];variant.setdefault('view_requirement',{}).setdefault('requirements',{})['e5']={'type':'has permission','permission':'astral.pesca.ver'};items['e5_pesca_'+k]=variant
    else:items['e5_pesca']=dict(material='FISHING_ROD',slot=slot,item_model='astral:items_expansion/cana_t1_t2',display_name='&bPesca Astral',lore=['&7Peces trofeo, criaturas, cañas y carnadas.'],view_requirement=dict(requirements=dict(e5={'type':'has permission','permission':'astral.pesca.ver'})),click_commands=['[close]','[player] pesca<delay=3>'])
    return yaml.safe_dump(data,allow_unicode=True,sort_keys=False)


def mythic(cfg):
    mobs={}
    for id,r in cfg['creatures'].items():
        skills=['addtag{tag=astral.marino} @self ~onSpawn','addtag{tag=astral.sinestados} @self ~onSpawn','addtag{tag=clearlag_exclude} @self ~onSpawn']
        if r['model']:skills+=[f'model{{m={r["model"]};s=1.0}} @self ~onSpawn','state{s=spawn} @self ~onSpawn']
        mobs[id]=dict(Type=r['base'],Display=r['name'],Health=500,Damage=0,Options=dict(PreventOtherDrops=True,PreventSunburn=True,PreventRandomEquipment=True,Despawn=True,Silent=True,FollowRange=32,PreventDrowning=True,PreventRenaming=True),Skills=skills)
    return yaml.safe_dump(mobs,allow_unicode=True,sort_keys=False)


def existing_art():
    with zipfile.ZipFile(ROOT/'build/AstralRPG-Textures.zip') as z:
        files={n:z.read(n) for n in z.namelist() if '/items_expansion/' in n or '/e7/arpon_abisal' in n or '/e7/cana_batalla' in n or '/pesca_' in n}
        providers=[]
        for p in json.loads(z.read('assets/minecraft/font/default.json'))['providers']:
            if '/pesca_' in p.get('file',''):providers.append(p)
            if p['type']=='space':
                advances={c:v for c,v in p['advances'].items() if ord(c) in (0xf700,0xf701,0xf702) or 0xf720<=ord(c)<=0xf72f}
                if advances:providers.append(dict(type='space',advances=advances))
        if sum('/pesca_' in p.get('file','') for p in providers)!=6:raise ValueError('Falta panel E5 exportado por Antigravity')
        files['assets/astral/font/e5.json']=json.dumps(dict(providers=providers),ensure_ascii=False).encode()
    # Armas E5/E7 ya exportadas por Antigravity; conservar sus bytes y animaciones.
    weapons={f'assets/astral/{folder}/{id}{suffix}' for id in ('arpon_abisal','cana_batalla') for folder,suffix in (('items/e7','.json'),('models/item/e7','.json'),('textures/item/e7_armas','.png'),('textures/item/e7_armas','.png.mcmeta'))}
    with zipfile.ZipFile(ROOT/'build/accesorios/pack-delta.zip') as z:
        files.update({n:z.read(n) for n in weapons})
    # Sólo recursos usados por E5: cierre de referencias de modelos y texturas, sin arte de otras tandas.
    needed={f'assets/astral/items/items_expansion/{id}.json' for id in [*config()['items'],*config()['fish']]}
    needed|={'assets/astral/font/e5.json'}|{n for n in files if '/pesca_' in n}|weapons
    queue=list(needed)
    while queue:
        n=queue.pop()
        if n not in files:raise ValueError('Falta arte '+n)
        if not n.endswith('.json'):continue
        def refs(obj,key=''):
            if isinstance(obj,dict):
                for k,v in obj.items():yield from refs(v,k)
            elif isinstance(obj,list):
                for v in obj:yield from refs(v,key)
            elif isinstance(obj,str) and obj.startswith('astral:'):
                path=obj[7:]
                target='assets/astral/'+('textures/'+path+'.png' if key not in ('model','parent') else 'models/'+path+'.json')
                if target in files:yield target
        for target in refs(json.loads(files[n])):
            if target not in needed:needed.add(target);queue.append(target)
    result={n:files[n] for n in sorted(needed)}
    models=OUT/'model-delta.zip'
    if models.exists():
        with zipfile.ZipFile(models) as z:result.update({n:z.read(n) for n in z.namelist()})
    return result


def export_models(path):
    """Exporta modelos existentes, sin dibujar. Nombres estables, nunca los ofuscados globales."""
    ids=[r['model'] for r in config()['creatures'].values() if r['model']]
    with zipfile.ZipFile(path) as z:
        files={n:z.read(n) for n in z.namelist() if n.startswith('assets/bettermodel/') and any('/'+id in n for id in ids)}
    if any(not any('/'+id+'_' in n or '/'+id+'.' in n for n in files) for id in ids):raise ValueError('Falta modelo marino o BetterModel tiene pack.use-obfuscation=true')
    # Cierre de referencias: rechazar cualquier recurso ofuscado o faltante.
    for n,b in files.items():
        if not n.endswith('.json'):continue
        def check(obj,key=''):
            if isinstance(obj,dict):
                for k,v in obj.items():check(v,k)
            elif isinstance(obj,list):
                for v in obj:check(v,key)
            elif isinstance(obj,str) and obj.startswith('bettermodel:'):
                target='assets/bettermodel/'+('models/' if key in ('model','parent') else 'textures/')+obj.split(':',1)[1]+('.json' if key in ('model','parent') else '.png')
                if target not in files:raise ValueError('Referencia BetterModel fuera del delta: '+target)
        check(json.loads(b))
    write_zip(OUT/'model-delta.zip',files)


def build(jdk,server,bettermodel=None):
    OUT.mkdir(parents=True,exist_ok=True);work=Path(tempfile.mkdtemp(prefix='e5-build-',dir=ROOT/'.local'));classes=work/'classes';classes.mkdir()
    deps=[*(server/'libraries').rglob('*.jar'),*(server/'versions').rglob('*.jar'),*(server/'plugins').glob('*.jar'),ROOT/'build/cazas/AstralSets.jar',ROOT/'build/accesorios/AstralAccesorios.jar']
    source=ROOT/'datapack-src/runtime'
    local_deps=work/'deps';local_deps.mkdir()
    for i,p in enumerate(deps):shutil.copyfile(p,local_deps/(str(i)+'-'+p.name))
    subprocess.run([str(jdk/('java.exe' if os.name=='nt' else 'java')),'-m','jdk.compiler/com.sun.tools.javac.Main','-encoding','UTF-8','-nowarn','-classpath',os.pathsep.join(map(str,local_deps.glob('*.jar'))),'-d',str(classes),*[str(source/(n+'.java')) for n in ('AstralColecciones','AstralAccesorios','AstralAccesoriosWeapons','AstralPesca','AstralExpansionCombat')]],check=True)
    cfg=config();body=yaml.safe_dump(cfg,allow_unicode=True,sort_keys=False)
    files={p.relative_to(classes).as_posix():p.read_bytes() for p in (classes/'astral').glob('AstralPesca*.class')}
    files.update({p.relative_to(classes).as_posix():p.read_bytes() for p in (classes/'astral').glob('AstralExpansionCombat*.class')})
    files['config.yml']=body;files['plugin.yml']="name: AstralPesca\nversion: 1.1.0\nmain: astral.AstralPesca\napi-version: '26.1.2'\ndepend: [MythicMobs, AstralSets, AstralColecciones, AstralAccesorios, AuraSkills]\nsoftdepend: [Vault, AstralMesa, AstralCocina, BetterModel]\ncommands:\n  pesca: {}\npermissions:\n  astral.pesca.admin:\n    default: op\n  astral.pesca.ver:\n    default: false\n"
    write_zip(OUT/'AstralPesca.jar',files)
    for name,folder in [('AstralColecciones','cazas'),('AstralAccesorios','accesorios')]:
        with zipfile.ZipFile(ROOT/f'build/{folder}/{name}.jar') as z:files={n:z.read(n) for n in z.namelist() if not n.startswith('astral/'+name)}
        files.update({p.relative_to(classes).as_posix():p.read_bytes() for p in (classes/'astral').glob(name+'*.class')});write_zip(OUT/(name+'.jar'),files)
    (OUT/'config.yml').write_text(body,encoding='utf8');(OUT/'pesca.yml').write_text(mythic(cfg),encoding='utf8')
    from expansion_combate import skills
    (OUT/'pesca-skills.yml').write_text(yaml.safe_dump(skills('AstralPesca'),sort_keys=False),encoding='utf8')
    if bettermodel:export_models(bettermodel)
    write_zip(OUT/'pack-delta.zip',existing_art())
    for name in ('principal','guia_astral'):
        body=subprocess.check_output(['git','show','HEAD:build/cazas/'+name+'.yml'],cwd=ROOT).decode('utf8');(OUT/(name+'.yml')).write_text(menu_access(body),encoding='utf8')
    delivery();print('E5 generado:',OUT)


def delivery():
    rows=[]
    for p in sorted(OUT.iterdir()):
        if p.suffix not in ('.jar','.yml','.zip'):continue
        dest='plugins/'+p.name if p.suffix=='.jar' else 'plugins/AstralPesca/config.yml (sólo primera instalación)' if p.name=='config.yml' else 'DELTA: combinar con FINAL verificado; no subir solo al servidor' if p.suffix=='.zip' else 'plugins/MythicMobs/Skills/pesca-skills.yml' if p.name=='pesca-skills.yml' else 'plugins/MythicMobs/Mobs/pesca.yml' if p.name=='pesca.yml' else 'plugins/DeluxeMenus/gui_menus/'+p.name
        rows.append(f'| `build/pesca/{p.name}` | `{dest}` | `{hashlib.sha256(p.read_bytes()).hexdigest()}` |')
    for r in config()['creatures'].values():
        if r['model']:
            p=ROOT/f'build/models/{r["model"]}.bbmodel';rows.append(f'| `build/models/{p.name}` (Antigravity existente) | `plugins/BetterModel/models/{p.name}` | `{hashlib.sha256(p.read_bytes()).hexdigest()}` |')
    text='# E5 — Pesca Astral\n\nPreparado local; no instalado ni anunciado. Paper 26.1.2 / Java 25.\n\n| Local | Destino | SHA-256 |\n|---|---|---|\n'+'\n'.join(rows)+'\n\n'+(ROOT/'docs/PESCA.md').read_text(encoding='utf8')
    report=OUT/'pruebas.json'
    if report.exists():
        r=json.loads(report.read_text(encoding='utf8'))
        if r.get('sha256')==hashlib.sha256((OUT/'AstralPesca.jar').read_bytes()).hexdigest() and r.get('failures')==0:text+=f"\nPaper local: {r['runtime_checks']} controles runtime y {r['output_checks']} de entrega, sin fallas.\n"
    (ROOT/'build/deploy/e5-pesca.md').write_text(text,encoding='utf8')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--jdk',type=Path,required=True);ap.add_argument('--server',type=Path,default=ROOT/'.local/testsrv');ap.add_argument('--bettermodel-pack',type=Path);a=ap.parse_args();build(a.jdk.resolve(),a.server.resolve(),a.bettermodel_pack)
