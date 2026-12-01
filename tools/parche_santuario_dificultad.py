"""Parche de lineas sobre YAML privados descargados; salida y respaldos SOLO en .local.

py tools/parche_santuario_dificultad.py --origen .local/descarga/MythicMobs --salida .local/deploy-santuario-01-12
No usa red. Conserva modelos privados y secciones no relacionadas. Rechaza bases incompletas.
"""
from pathlib import Path
import argparse
import re
import sys
import yaml

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'datapack-src'))
from santuario_dificultad import projectile, trainx_damage, OUT


def blocks(text):
    return {m[1]:m[0] for m in re.finditer(r'(?m)^([A-Za-z0-9_]+):[^\n]*\n(?:(?!^[A-Za-z0-9_]+:)[\s\S])*',text)}


def patch(relative,text,replacements):
    data=yaml.safe_load(text)
    if data is None: return text  # archivo solo con comentarios (ej. skills/bazar.yml del server)
    if not isinstance(data,dict): raise ValueError(f'YAML sin secciones: {relative}')
    original=blocks(text)
    if relative.startswith('skills/'):
        for key,value in replacements.items():
            if key.startswith('AST_JEFE_DASH_BASE_'): continue  # cuerpo remoto conservado
            if key not in data: continue
            if data[key]==value: continue
            # Reemplazar solo los ataques de dash, no el modelo privado ni otras skills.
            text=text.replace(original[key],yaml.safe_dump({key:value},allow_unicode=True,sort_keys=False)+'\n',1)
        # Agregar la embestida anterior sin perder efectos propios de la base remota.
        for key,value in data.items():
            if not key.startswith('AST_JEFE_DASH_') or key.startswith('AST_JEFE_DASH_BASE_'): continue
            base=key.replace('AST_JEFE_DASH_', 'AST_JEFE_DASH_BASE_', 1)
            if base in data or base not in replacements: continue
            skills=value.get('Skills',[])
            legacy=any('lunge{' in s for s in skills)
            body={'Skills':skills} if legacy else replacements[base]
            text+='\n'+yaml.safe_dump({base:body},allow_unicode=True,sort_keys=False)
        if relative=='skills/trainx.yml' and 'TRAINX_DASH_BASE' not in data:
            text+='\n'+yaml.safe_dump({'TRAINX_DASH_BASE':replacements['TRAINX_DASH_BASE']},allow_unicode=True,sort_keys=False)
        # El nombre Bukkit corregido se agrega sin retirar las variantes anteriores.
        def worlds(m):
            names=m[1].split(',')
            names=list(dict.fromkeys(names+['world_minecraft_'+w for w in names if w.startswith('santuario')]))
            return 'world{w='+','.join(names)+'}'
        for key,block in blocks(text).items():
            if key.startswith('AST_MODEL_'):
                text=text.replace(block,re.sub(r'world\{w=([^}]+)\}',worlds,block),1)
        text='\n'.join(projectile(line) for line in text.splitlines())+'\n'
        if relative=='skills/trainx.yml':
            # Conservar arte y efectos privados; cambiar solamente las lineas damage{a}.
            # Operar sobre la lista YAML evita colocar la condicion fuera de las comillas.
            for key,block in blocks(text).items():
                if not key.startswith('TRAINX_') or key.startswith('TRAINX_DANO_'):continue
                obj=yaml.safe_load(block)[key]
                old=obj.get('Skills',[])
                new=[v for line in old for v in trainx_damage(line)]
                if new!=old:
                    obj['Skills']=new
                    text=text.replace(block,yaml.safe_dump({key:obj},allow_unicode=True,sort_keys=False)+'\n',1)
            current=yaml.safe_load(text)
            for key,value in replacements.items():
                if key.startswith('TRAINX_DANO_') and key not in current:
                    text+='\n'+yaml.safe_dump({key:value},allow_unicode=True,sort_keys=False)
    else:
        for key,value in data.items():
            if not isinstance(value,dict): continue
            old=original.get(key)
            if not old: continue
            new=old
            new=re.sub(r'(skill\{s=AST_JEFE_DASH_[^}]+\}) @PlayersInRing\{[^}]+\}( ~onTimer:\d+)(?: \?hastag\{tag=astral.duro_ok\})?',r'\1 @self\2',new)
            if key=='astral_santuario_trainx':
                new=new.replace('skill{s=TRAINX_DASH} @PlayersInRing{min=12;max=40;sort=FURTHEST;limit=1}', 'skill{s=TRAINX_DASH} @self')
            if relative=='mobs/santuario.yml' and (key.endswith('_eco') or key=='astral_santuario_trainx'):
                new='\n'.join(line for line in new.splitlines() if 'AST_MINI_' not in line and '_mini}' not in line)+'\n'
                new=re.sub(r'(s=SAN_ADD_[^}]+\} @self ~onTimer:\d+) \?playerwithin\{d=40\}',r'\1',new)
                if key.endswith('_eco'):
                    kind=key.removeprefix('astral_santuario_').removesuffix('_eco')
                    if kind in ('coloso_musgoso','chaman','momia','yeti','golem_forja'):
                        new=re.sub(r's=(?:AST_MODEL_[^;}]+|MINA_MODELO_astral_mina_guardian)', 's=SAN_MODELO_'+kind.upper(),new)
            text=text.replace(old,new,1)
    yaml.safe_load(text)
    return text


def main(source,dest):
    dest=dest.resolve()
    if not dest.is_relative_to(ROOT/'.local'): raise ValueError('La salida privada debe estar en .local')
    replacements=yaml.safe_load((OUT/'skills-parche.yml').read_text(encoding='utf8'))
    required=['mobs/santuario.yml','skills/astral.yml','skills/trainx.yml']
    for rel in required:
        if not (source/rel).is_file(): raise FileNotFoundError(source/rel)
    # Chequeo previo completo: no escribir media entrega ante una base desconocida.
    for rel,key in [('mobs/santuario.yml','astral_santuario_trainx'),('skills/astral.yml','AST_JEFE_DISPARO_astral_momia'),('skills/trainx.yml','TRAINX_DASH')]:
        if key not in yaml.safe_load((source/rel).read_text(encoding='utf8')): raise ValueError(f'Falta {key} en {rel}')
    updates={}
    for folder in ('mobs','skills'):
        for f in (source/folder).glob('*.yml'):
            rel=f.relative_to(source).as_posix()
            old=f.read_text(encoding='utf8');new=patch(rel,old,replacements)
            # No entregar archivos cuyo unico cambio es el salto de linea final.
            if old.rstrip('\r\n')!=new.rstrip('\r\n'): updates[rel]=(old,new)
    for rel,(old,new) in updates.items():
        out=dest/'subir'/rel;backup=dest/'respaldo'/rel
        if backup.exists() and backup.read_text(encoding='utf8')!=old: raise ValueError(f'Ya existe otro respaldo: {backup}')
        out.parent.mkdir(parents=True,exist_ok=True);backup.parent.mkdir(parents=True,exist_ok=True)
        backup.write_text(old,encoding='utf8');out.write_text(new,encoding='utf8')
    target=dest/'subir/skills/santuario_dificultad.yml';target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes((OUT/'santuario_dificultad.yml').read_bytes())
    print('\n'.join(f'{dest / "subir" / rel} -> plugins/MythicMobs/{rel}' for rel in sorted(updates)))
    print(f'{target} -> plugins/MythicMobs/skills/santuario_dificultad.yml')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--origen',type=Path,required=True);ap.add_argument('--salida',type=Path,required=True)
    a=ap.parse_args();main(a.origen,a.salida)
