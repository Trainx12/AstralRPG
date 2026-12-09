"""E7: catálogo, plugins y entrega aislada. No modifica mundos ni publica R2."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import zipfile
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/accesorios'
ART = ROOT / 'datapack-src/pack-source/art/e7/estantes.png'

# Catorce siluetas, tres evoluciones por línea. Los valores son porcentajes.
LINES = [
 ('roble','Roble','health',1,'oak'),('hierro','Hierro','defense',1,'iron'),
 ('amatista','Amatista','mana',1,'amethyst'),('trigo','Cosecha','fortune',1,'wheat'),
 ('coral','Coral','fishing',1,'cod'),('estrella','Estrella','luck',1,'vanilla_zombie'),
 ('colmena','Colmena','vs_arthropod',2,'caza:colmena'),('eclipse','Eclipse','damage',.5,'caza:eclipse'),
 ('brasas','Brasas','vs_nether',2,'caza:brasas'),('vacio','Vacío','speed',.5,'caza:vacio'),
 ('perla','Perla','fishing',1,'pesca:criaturas'),('dragon','Dragón','damage',.5,'raro:dragon'),
 ('cripta','Cripta','vs_undead',2,'mazmorra:tumba'),('cronista','Cronista','luck',1,'exploracion:paginas')]
RARES = ['comun','raro','epico','legendario','mitico']
POWER = dict(zip(RARES,[3,8,12,16,22]))


def config():
    items={}
    for line,name,stat,value,source in LINES:
        for stage,kind in enumerate(('Talismán','Anillo','Reliquia'),1):
            rarity=RARES[min(4,stage-1+(1 if ':' in source else 0)+(1 if line=='dragon' else 0))]
            items[f'{line}_{stage}']=dict(name=f'{kind} de {name}',line=line,stage=stage,rarity=rarity,power=POWER[rarity],bonuses={stat:round(value*stage,2)},source=source)
    from escala import DANO
    from minijuegos import arena_worlds
    return dict(publico=False,arenas=list(arena_worlds()),items=items,damage=dict(DANO),weapons={
      'aguijon_colmena':dict(name='Colmillo de la Colmena',material='DIAMOND_SWORD',source='caza:colmena',ability='Picadura: veneno 3 s',factor=1.05),
      'colmillo_eclipse':dict(name='Garra del Eclipse',material='DIAMOND_AXE',source='caza:eclipse',ability='Cacería: cura 2% de vida al acertar',factor=1.15),
      'martillo_brasas':dict(name='Brasa Eterna',material='DIAMOND_AXE',source='caza:brasas',ability='Ascua: golpe x1,5 y fuego 3 s',factor=1.2),
      'daga_vacio':dict(name='Fragmento del Vacío',material='DIAMOND_SWORD',source='caza:vacio',ability='Corte vacío: golpe x1,8 a distancia',factor=.9),
      'arpon_abisal':dict(name='Arpón Astral',material='TRIDENT',source='pesca:criaturas',ability='Ancla: golpe y lentitud 3 s',factor=1.1),
      'cana_batalla':dict(name='Caña de Batalla',material='CARROT_ON_A_STICK',source='pesca:trofeos',ability='Latigazo: golpe y debilidad 3 s',factor=.95)},
      expansion_cost=[0,0,250000,1000000,3000000,8000000],collection_levels=[0,0,5,15,30,50],
      tuning={'ofensiva':dict(damage=.06,mana=.04),'defensiva':dict(defense=.08,health=.04),'equilibrada':dict(damage=.025,defense=.035,health=.025,mana=.025)},
      labels=dict(health='Vida',defense='Defensa',mana='Maná',fortune='Fortuna',fishing='Velocidad de pesca',luck='Suerte Mágica',speed='Velocidad',damage='Daño contra mobs',vs_arthropod='Daño a artrópodos',vs_nether='Daño al Nether',vs_undead='Daño a no muertos'))


def rare_config():
    # IDs Mythic actuales: no se confunden los jefes con su especie vanilla.
    return dict(publico=False,tables={
      'ZOMBIE':[dict(item='estrella_1',denominator=1000)],
      'SKELETON':[dict(item='cripta_1',denominator=1500)],
      'SPIDER':[dict(item='colmena_1',denominator=1000)],
      'ENDERMAN':[dict(item='vacio_1',denominator=2500)],
      'BLAZE':[dict(item='brasas_1',denominator=1500)],
      'GUARDIAN':[dict(item='perla_1',denominator=2000)],
      'ELDER_GUARDIAN':[dict(item='perla_2',denominator=500)],
      # 09/12: no hay dragon del End (SIN_DRAGON); la linea sale del Wither.
      'WITHER':[dict(item='dragon_3',denominator=10000)],
      'mythic:astral_momia':[dict(item='cripta_2',denominator=1000)]})


def menu_access(body):
    menu=yaml.safe_load(body);items=menu['items'];items.pop('e7_accesorios',None)
    used=set()
    for v in items.values():
        used.update(v.get('slots',[]))
        if 'slot' in v:used.add(v['slot'])
    slot=next((i for i in (47,46,50,51,52,44,43,42,41) if i not in used),None)
    if slot is None:raise ValueError('No queda casilla libre para E7')
    items['e7_accesorios']=dict(material='PAPER',item_model='astral:e7/cronista_3',slot=slot,display_name='&6Bolsa de Accesorios',lore=['&7Coleccioná, combiná y afiná tu Poder Mágico.','&eDerecho: catálogo de drops raros.'],view_requirement=dict(requirements={'e7':{'type':'has permission','permission':'astral.accesorios.ver'}}),left_click_commands=['[close]','[player] accesorios<delay=3>'],right_click_commands=['[close]','[player] raros<delay=3>'])
    return yaml.safe_dump(menu,allow_unicode=True,sort_keys=False)


def merge_pack(base,sha1,delta):
    if hashlib.sha1(base.read_bytes()).hexdigest()!=sha1:raise ValueError('SHA-1 no coincide con el FINAL instalado')
    with zipfile.ZipFile(base) as z:files={n:z.read(n) for n in z.namelist()}
    if 'pack.mcmeta' not in files:raise ValueError('La base no es un pack completo')
    if any(not n.startswith('assets/astral/') or '/e7/' not in n and '/e7_' not in n for n in delta):raise ValueError('Delta ajeno a E7')
    files.update(delta);return files


def assets(cfg):
    with zipfile.ZipFile(OUT/'pack-delta.zip') as z:
        return {n:z.read(n) for n in z.namelist()}


def build(jdk,server,base=None,sha1=None):
    from cocina import write_zip
    OUT.mkdir(parents=True,exist_ok=True);cfg=config()
    classes=ROOT/'.local/e7-classes';classes.mkdir(parents=True,exist_ok=True)
    deps=[*(server/'libraries').rglob('*.jar'),*(server/'versions').rglob('*.jar'),*(server/'plugins').glob('*.jar'),ROOT/'build/colecciones/AstralColecciones.jar']
    subprocess.run([str(jdk/('java.exe' if os.name=='nt' else 'java')),'-m','jdk.compiler/com.sun.tools.javac.Main','-encoding','UTF-8','-nowarn','-classpath',os.pathsep.join(map(str,deps)),'-d',str(classes),*[str(ROOT/f'datapack-src/runtime/{n}.java') for n in ('AstralAccesorios','AstralAccesoriosWeapons','AstralRaros')]],check=True)
    VER={'AstralAccesorios':'1.0.3','AstralRaros':'1.0.1'}
    for name,commands,conf,depend in [('AstralAccesorios',['accesorios'],cfg,'[AstralColecciones, AuraSkills, Skript, Vault]'),('AstralRaros',['raros'],rare_config(),'[AstralAccesorios]')]:
        files={p.relative_to(classes).as_posix():p.read_bytes() for p in (classes/'astral').glob(name+'*.class')}
        files['plugin.yml']=f"name: {name}\nversion: {VER[name]}\nmain: astral.{name}\napi-version: '26.1.2'\ndepend: {depend}\nsoftdepend: [AstralCocina, MythicMobs, AstralEspecialesTier]\ncommands:\n"+''.join('  '+c+': {}\n' for c in commands)+'permissions:\n  astral.'+commands[0]+'.admin:\n    default: op\n  astral.'+commands[0]+'.ver:\n    default: false\n'
        files['config.yml']=yaml.safe_dump(conf,allow_unicode=True,sort_keys=False);write_zip(OUT/(name+'.jar'),files)
        (OUT/(commands[0]+'-catalogo.yml')).write_text(files['config.yml'],encoding='utf8')
    delta=assets(cfg);write_zip(OUT/'pack-delta.zip',delta)
    from pack_audit import audit
    audit(OUT/'pack-delta.zip')
    if base:
        target=ROOT/'.local/terceros/AstralRPG-privado/build/entregas/e7-accesorios/AstralRPG-Textures-FINAL.zip';target.parent.mkdir(parents=True,exist_ok=True)
        write_zip(target,merge_pack(base,sha1,delta))
        (OUT/'pack-base.json').write_text(json.dumps(dict(base_sha1=sha1,final_sha1=hashlib.sha1(target.read_bytes()).hexdigest()),indent=2)+'\n')
    # Entregas completas E6 como base: preservan accesos de E1-E3 y E6.
    for name in ('principal','guia_astral','guia_astral_n'):
        source=ROOT/f'build/cocina/{name}.yml'
        if source.exists():(OUT/(name+'.yml')).write_text(menu_access(source.read_text(encoding='utf8')),encoding='utf8')
    from cocina import mining_hook
    from arbol_minero import mining_hooks
    import minas
    body=mining_hook(mining_hooks(minas.script()))
    body=body.replace(' + (astral cocina "fortune" of {_p})',' + (astral cocina "fortune" of {_p}) + (astral accesorios "fortune" of {_p})')
    (OUT/'astral_minas.sk').write_text(body,encoding='utf8')
    delivery()


def delivery():
    from accesorios_entrega import write
    write(ROOT,OUT)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--jdk',type=Path,required=True);ap.add_argument('--server',type=Path,default=ROOT/'.local/testsrv');ap.add_argument('--base-final',type=Path);ap.add_argument('--base-sha1')
    a=ap.parse_args();build(a.jdk,a.server,a.base_final,a.base_sha1)
