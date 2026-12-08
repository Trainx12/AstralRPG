"""E13: lógica y entrega de las ocho armaduras de Antigravity; nunca genera arte.
python datapack-src/armaduras_nuevas_runtime.py --jdk <bin Java25> [--server .local/testsrv]
"""
import argparse
import copy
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
OUT=ROOT/'build/armaduras-nuevas'
PIECES={'helmet':'head','chestplate':'chest','leggings':'legs','boots':'feet'}
SETS={
 'escarcha':('Escarcha Eterna','cumbre',20,'Yeti de la Cumbre','2p: +5% Defensa.','4p: cada 6 golpes congela 1,5 s; +30% daño al marcado (jefes sin congelar).'),
 'tormenta':('Tormenta','lluvia',1000,'Mobs del Survival con lluvia','2p: +5% daño mientras llueve.','4p: cada 5 golpes un rayo salta a 3 enemigos; 6 con lluvia (30% espada).'),
 'paladin_solar':('Paladín Solar','santuario',20,'Trainx, jefe del Santuario','2p: +5% Defensa.','4p: cada golpe cura 1% a vos y party a 16 bloques; aura +10% Defensa.'),
 'nigromante':('Nigromante','tumba',40,'Momia de la Tumba / Coloso de Minas Olvidadas','2p: +5% Defensa.','4p: cada 3 kills invoca un esqueleto aliado; máximo 3 durante 20 s.'),
 'reliquia_antigua':('Reliquia Antigua','paginas',0,'Páginas 10/20/30/40; ruinas resueltas: 1/8 por pieza, una tirada por ruina','2p: +0,25% de estadísticas por página (máximo +5%).','4p: +1% daño, Defensa, vida, velocidad y maná por página (máximo +40%).'),
 'golem_hierro':('Gólem de Hierro','mineria',0,'Colección Hierro: niveles 3/5/7/10','2p: +10% Defensa.','4p: +30% Defensa, -15% velocidad; 20% de devolver mitad del daño recibido.'),
 'espectro':('Espectro','noche',2000,'Mobs del Survival de noche','2p: +5% velocidad.','4p: invisible agachado quieto 2 s; primer golpe x2.'),
 'dragon_estelar':('Dragón Estelar','end',200,'Dragón del End','2p: +5% daño en el End.','4p: aliento en cono cada 40 s (80% espada); +10% estadísticas en el End.'),
}

def config():
    from escala import DANO,VIDA_PIEZA,DEFENSA_SET,DEF_REPARTO
    from dueno import DUENOS
    from items import ARMOR_LEVEL_SIN_CLASE
    from clases import invocacion
    # El registro E1 ya contiene arenas/minijuegos canónicos; no importar generadores de arte.
    with zipfile.ZipFile(ROOT/'build/sets-armadura/AstralSets.jar') as z:
        excluded=yaml.safe_load(z.read('config.yml'))['excluded_worlds']
    rows={};items={}
    for sid,(name,source,den,origin,two,four) in SETS.items():
        rows[sid]=dict(name=name,source=source,denominator=den,origin=origin,two=two,four=four)
        for piece,slot in PIECES.items():
            aid=f'e13_{sid}_{piece}';defense=round(DEFENSA_SET[1]*DEF_REPARTO[piece]*.9);req=ARMOR_LEVEL_SIN_CLASE[1]
            cd=f'{{astral:{{id:"{aid}",type:"armor",set:"{sid}",tier:1,piece:"{piece}",def:{defense}}},PublicBukkitValues:{{"auraskills:armor_requirements":{{"auraskills:fighting":{req}}}}}}}'
            components={'minecraft:custom_data':cd,'minecraft:custom_name':{'text':{'helmet':'Casco','chestplate':'Pechera','leggings':'Pantalones','boots':'Botas'}[piece]+' · '+name,'italic':False,'color':'light_purple'},
                'minecraft:item_model':'astral:'+sid+'_'+piece,'minecraft:equippable':dict(slot=slot,asset_id='astral:'+sid),
                'minecraft:attribute_modifiers':[dict(id='astral:'+aid+'_vida',type='minecraft:max_health',amount=VIDA_PIEZA[1]*.9,operation='add_value',slot=slot)],
                'minecraft:lore':[dict(text=t,italic=False,color='gray') for t in [f'Defensa: {defense} · Vida: {VIDA_PIEZA[1]*.9:g}',f'Requiere Combate {req}. Se adapta al tier (90%).','Pieza especial: no se puede ascender.',origin]],'minecraft:unbreakable':{}}
            items[sid+'_'+piece]='minecraft:leather_'+piece+'['+','.join(k+'='+(v if k=='minecraft:custom_data' else json.dumps(v,ensure_ascii=False,separators=(',',':'))) for k,v in components.items())+']'
    return dict(publico=False,owners=DUENOS,sets=rows,items=items,damage={str(t):n for t,n in DANO.items()},summon_health={str(t):invocacion(t)['vida'] for t in DANO},
        title='\uf700\uf750\uf758\uf702\uf751\uf759\uf752\uf75a\uf702\uf753\uf75b\uf754\uf75c\uf702\uf755\uf75d\uf701',
        **{'excluded-worlds':excluded,'ruin-denominator':8},
        sources=dict(cumbre=['mythic:astral_cumbre_yeti'],santuario=['mythic:astral_santuario_trainx'],tumba=['mythic:astral_tumba_momia','mythic:astral_mina_guardian'],end=['ENDER_DRAGON']),
        bestiary={'mythic_astral_cumbre_yeti':'Escarcha: 1/20 por pieza.','mythic_astral_santuario_trainx':'Paladín Solar: 1/20 por pieza.','mythic_astral_tumba_momia':'Nigromante: 1/40 por pieza.','mythic_astral_mina_guardian':'Nigromante: 1/40 por pieza.','vanilla_ender_dragon':'Dragón Estelar: 1/200 por pieza.','iron':'Gólem: piezas a niveles 3/5/7/10.','vanilla_zombie':'Survival: Tormenta lluvia 1/1000; Espectro noche 1/2000, por pieza.'})

def write_zip(path,files):
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for name,data in sorted(files.items()):
            info=zipfile.ZipInfo(name,(2026,12,8,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,data)

def art():
    root=ROOT/'datapack-src/pack-source/armaduras_nuevas';files={}
    for folder in ('items','models','equipment','textures'):
        for p in (root/folder).rglob('*'):
            if p.is_file() and any(p.stem==sid or p.stem.startswith(sid+'_') for sid in SETS):files['assets/astral/'+folder+'/'+p.relative_to(root/folder).as_posix()]=p.read_bytes()
    for sid in SETS:
        for piece in PIECES:
            if 'assets/astral/items/'+sid+'_'+piece+'.json' not in files:raise ValueError('Falta arte '+sid+'_'+piece)
    # Reutilizar panel E8 de Antigravity, sin dibujar ni modificar sus píxeles.
    with zipfile.ZipFile(ROOT/'build/AstralRPG-Textures.zip') as z:
        providers=json.loads(z.read('assets/minecraft/font/default.json'))['providers'];selected=[]
        for p in providers:
            if p['type']=='space':
                adv={c:v for c,v in p['advances'].items() if ord(c) in (0xf700,0xf701,0xf702) or 0xf758<=ord(c)<=0xf75f}
                if adv:selected.append(dict(type='space',advances=adv))
            elif 'mazmorras' in p.get('file','') and any(0xf750<=ord(c)<=0xf75d for row in p.get('chars',[]) for c in row):
                selected.append(p);resource='assets/'+p['file'].replace(':','/textures/');files[resource]=z.read(resource)
        if sum(p['type']=='bitmap' for p in selected)!=6:raise ValueError('Falta panel ilustrado E8')
        files['assets/astral/font/e13.json']=json.dumps(dict(providers=selected),ensure_ascii=False).encode()
    return files

def menu_access(body):
    data=yaml.safe_load(body);items=data['items'];items.pop('e13_armaduras',None)
    used={s for v in items.values() for s in ([v['slot']] if 'slot' in v else v.get('slots',[]))}
    slot=next((s for s in (43,42,41,40,39,38,37,36,44,45,47,48,50,51,52) if s not in used),None)
    if slot is None:
        # Las dos grillas publicadas están completas: variante privada en Guía/Cerrar.
        candidates=[(k,v) for k,v in items.items() if v.get('slot')==49]
        for k,v in candidates:
            if k.startswith('e13_'):continue
            clone=copy.deepcopy(v);clone['priority']=v.get('priority',10)-100
            req=clone.setdefault('view_requirement',{}).setdefault('requirements',{})
            req['e13']={'type':'has permission','permission':'astral.armadurasnuevas.ver'}
            clone.setdefault('lore',[]).append('&dShift + clic izquierdo: armaduras nuevas.')
            clone['shift_left_click_commands']=['[close]','[player] armadurasnuevas<delay=3>']
            items['e13_'+k]=clone
        if not candidates:raise ValueError('Sin acceso Guía/Cerrar para E13')
        return yaml.safe_dump(data,allow_unicode=True,sort_keys=False)
    items['e13_armaduras']=dict(material='PAPER',slot=slot,item_model='astral:escarcha_helmet',display_name='&dArmaduras especiales nuevas',lore=['&7Ocho sets: bonus y dónde conseguirlos.'],view_requirement=dict(requirements=dict(e13={'type':'has permission','permission':'astral.armadurasnuevas.ver'})),click_commands=['[close]','[player] armadurasnuevas<delay=3>'])
    return yaml.safe_dump(data,allow_unicode=True,sort_keys=False)

def build(jdk,server):
    OUT.mkdir(parents=True,exist_ok=True);work=Path(tempfile.mkdtemp(prefix='e13-build-',dir=ROOT/'.local'));classes=work/'classes';classes.mkdir()
    deps=[p for p in (server/'libraries').rglob('*.jar') if any(k in p.name for k in ('paper-api','adventure-','guava-','annotations-','jspecify-','bungeecord-chat','examination-'))]
    deps += [server/'plugins/mythicmobs.jar',server/'plugins/auraskills.jar',server/'plugins/Vault.jar',ROOT/'build/accesorios/AstralAccesorios.jar']
    # Dependencias aisladas: no modificar ni seguir enlaces del servidor de referencia.
    lib=work/'lib';lib.mkdir();local=[]
    for p in deps:
        target=lib/p.name;shutil.copyfile(p,target);local.append(target)
    deps=local
    names=('AstralSets','AstralRaros','AstralColecciones','AstralLore','AstralArmadurasNuevas');source=ROOT/'datapack-src/runtime'
    subprocess.run([str(jdk/('java.exe' if os.name=='nt' else 'java')),'-m','jdk.compiler/com.sun.tools.javac.Main','-encoding','UTF-8','-nowarn','-classpath',os.pathsep.join(map(str,deps)),'-d',str(classes),*[str(source/(n+'.java')) for n in names]],check=True)
    for name,base in [('AstralSets','cazas'),('AstralColecciones','pesca'),('AstralRaros','accesorios'),('AstralLore','lore')]:
        with zipfile.ZipFile(ROOT/f'build/{base}/{name}.jar') as z:files={n:z.read(n) for n in z.namelist() if not n.startswith('astral/'+name)}
        files.update({p.relative_to(classes).as_posix():p.read_bytes() for p in (classes/'astral').glob(name+'*.class')});write_zip(OUT/(name+'.jar'),files)
    cfg=config();files={p.relative_to(classes).as_posix():p.read_bytes() for p in (classes/'astral').glob('AstralArmadurasNuevas*.class')}
    files['config.yml']=yaml.safe_dump(cfg,allow_unicode=True,sort_keys=False)
    files['plugin.yml']="name: AstralArmadurasNuevas\nversion: 1.0.0\nmain: astral.AstralArmadurasNuevas\napi-version: '26.1.2'\ndepend: [AstralSets, AstralColecciones, AstralRaros, AstralAccesorios]\nsoftdepend: [AstralLore, AstralParty, AuraSkills, AstralCocina, AstralJefesInmunes]\ncommands:\n  armadurasnuevas: {}\npermissions:\n  astral.armadurasnuevas.admin:\n    default: op\n  astral.armadurasnuevas.ver:\n    default: false\n"
    write_zip(OUT/'AstralArmadurasNuevas.jar',files);(OUT/'config.yml').write_text(files['config.yml'],encoding='utf8');write_zip(OUT/'pack-delta.zip',art())
    for name in ('principal','guia_astral'):
        body=subprocess.check_output(['git','show','HEAD:build/pesca/'+name+'.yml'],cwd=ROOT).decode('utf8');(OUT/(name+'.yml')).write_text(menu_access(body),encoding='utf8')
    delivery();print('E13 generado:',OUT)

def merge(base,sha,delta):
    if hashlib.sha1(base.read_bytes()).hexdigest()!=sha.lower():raise ValueError('SHA-1 base no coincide con el instalado verificado')
    with zipfile.ZipFile(base) as z:files={n:z.read(n) for n in z.namelist()}
    with zipfile.ZipFile(delta) as z:add={n:z.read(n) for n in z.namelist()}
    files.update(add)
    # Font separada para evitar colisiones con E8 y conservar default byte a byte.
    return files

def delivery():
    doc='# E13 — ocho armaduras especiales\n\nPreparado OCULTO, sin desplegar ni R2. Paper 26.1.2 / Java 25.\n\n| Archivo local | Destino | SHA-256 |\n|---|---|---|\n'
    for p in sorted(OUT.iterdir()):
        if p.suffix not in ('.jar','.zip','.yml'):continue
        dest='plugins/'+p.name if p.suffix=='.jar' else 'plugins/DeluxeMenus/gui_menus/'+p.name if p.name in ('principal.yml','guia_astral.yml') else 'plugins/AstralArmadurasNuevas/config.yml (sólo primera instalación)' if p.name=='config.yml' else 'DELTA: combinar con FINAL verificado; nunca instalar solo'
        doc+=f'| `build/armaduras-nuevas/{p.name}` | `{dest}` | `{hashlib.sha256(p.read_bytes()).hexdigest()}` |\n'
    report=OUT/'pruebas.json'
    if report.exists():doc+='\nPruebas: `build/armaduras-nuevas/pruebas.json` (comparar hashes).\n'
    doc+='\n'+(ROOT/'docs/ARMADURAS_NUEVAS.md').read_text(encoding='utf8')
    (ROOT/'build/deploy/e13-armaduras-nuevas.md').write_text(doc,encoding='utf8')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--jdk',type=Path);ap.add_argument('--server',type=Path,default=ROOT/'.local/testsrv');ap.add_argument('--base',type=Path);ap.add_argument('--base-sha1');ap.add_argument('--final',type=Path);a=ap.parse_args()
    if a.base:
        if not a.base_sha1 or not a.final:ap.error('--base requiere --base-sha1 y --final privados')
        final=a.final.resolve();private=(ROOT/'.local').resolve()
        if not final.is_relative_to(private):ap.error('El FINAL debe quedar dentro de .local, nunca en el repo público')
        files=merge(a.base,a.base_sha1,OUT/'pack-delta.zip');final.parent.mkdir(parents=True,exist_ok=True);write_zip(final,files);print('FINAL preparado, sin subir. SHA-1:',hashlib.sha1(final.read_bytes()).hexdigest())
    else:
        if not a.jdk:ap.error('Falta --jdk')
        build(a.jdk.resolve(),a.server.resolve())
