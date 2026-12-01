"""Modelo, poses y FINAL privados de Trainx. No publica R2 ni usa mapas.

--prepare exporta solo a la entrega privada. --assets combina SOLO las entradas de Trainx
sobre --base (FINAL vigente que Claude debe cotejar contra el SHA remoto antes de subir).
"""
import argparse
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import zipfile
from PIL import Image,ImageDraw
from terceros import privado
from mobs import trainx
from mobs.build_models import preview3d

OUT=privado()/'build/entregas/santuario-dificultad-01-12'


def sample(model,animation,at):
    m=deepcopy(model)
    channels=m.anims[animation][2]
    def number(n):
        if isinstance(n,(int,float)):return n
        return eval(n.replace('math.sin','sin').replace('math.cos','cos').replace('q.anim_time',str(at)),
                    {'__builtins__':{}},{'sin':lambda v:math.sin(math.radians(v)), 'cos':lambda v:math.cos(math.radians(v))})
    def value(keys):
        if not isinstance(keys,list):return tuple(number(n) for n in keys)
        keys=[(t,*v) for t,v in keys]
        left=keys[0];right=keys[-1]
        for a,b in zip(keys,keys[1:]):
            if a[0]<=at<=b[0]:left,right=a,b;break
        f=max(0,min(1,(at-left[0])/(right[0]-left[0]))) if right[0]!=left[0] else 0
        return tuple(left[i]+(right[i]-left[i])*f for i in range(1,4))
    for bone,data in channels.items():
        if 'rotation' in data:m.bones[bone]['rotation']=list(value(data['rotation']))
        if 'position' in data:
            delta=value(data['position'])
            def desc(child):
                while child:
                    if child==bone:return True
                    child=m.bones[child]['parent']
                return False
            for cube in m.cubes:
                if desc(cube['bone']):
                    for key in ('from','to','origin'):
                        if cube.get(key) is not None:cube[key]=[x+y for x,y in zip(cube[key],delta)]
            for child,data in m.bones.items():
                if desc(child):data['origin']=[x+y for x,y in zip(data['origin'],delta)]
    return m


def prepare():
    dest=OUT/'models/astral_trainx.bbmodel'
    trainx.export(dest,preview=False)
    model=trainx.build()
    rows=[]
    for pose,at in [('idle',.5),('walk',.2),('cast',.38),('cast',.5),('lluvia',.8),('dash',.4)]:
        m=sample(model,pose,at);_,tex=m.export()
        views=[preview3d(m,tex,yaw,15,2) for yaw in (0,90)]
        row=Image.new('RGBA',(sum(v.width for v in views)+30,max(v.height for v in views)+35),(35,38,46,255));d=ImageDraw.Draw(row)
        d.text((10,5),f'{pose} @ {at}s - frente / lateral (CPU)',fill='white')
        x=10
        for view in views:row.paste(view,(x,30));x+=view.width+10
        rows.append(row)
    image=Image.new('RGBA',(max(r.width for r in rows),sum(r.height for r in rows)),(35,38,46,255));y=0
    for row in rows:image.paste(row,(0,y));y+=row.height
    image.save(OUT/'poses-trainx.png')
    print('Modelo y poses privados:',OUT)


def pack(base,assets):
    original=base.read_bytes()
    with zipfile.ZipFile(base) as z: files={n:z.read(n) for n in z.namelist()}
    before=dict(files)
    new={p.relative_to(assets).as_posix():p.read_bytes() for p in assets.rglob('*') if p.is_file()
         and 'astral_trainx' in p.name and p.relative_to(assets).as_posix().startswith('assets/')}
    if not any(n.endswith('.json') for n in new) or not any(n.endswith('.png') for n in new):raise ValueError('Faltan assets de Trainx generados por BetterModel')
    for n in list(files):
        if n.startswith('assets/bettermodel/') and 'astral_trainx' in Path(n).name:del files[n]
    files.update(new);OUT.mkdir(parents=True,exist_ok=True)
    dest=OUT/'AstralRPG-Textures.zip'
    with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(files.items()):z.writestr(zipfile.ZipInfo(n,(2026,12,1,0,0,0)),b)
    sha=hashlib.sha1(dest.read_bytes()).hexdigest()
    (OUT/'pack.sha1').write_text(sha+'\n')
    (OUT/'procedencia.json').write_text(json.dumps(dict(base=str(base),base_sha1=hashlib.sha1(original).hexdigest(),
        final_sha1=sha,changed=[n for n in files if before.get(n)!=files[n]],removed=sorted(set(before)-set(files))),indent=2),encoding='utf8')
    for n in set(before)&set(files)-set(new):assert before[n]==files[n],n
    print('FINAL privado:',dest,sha)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--prepare',action='store_true');ap.add_argument('--base',type=Path);ap.add_argument('--assets',type=Path)
    a=ap.parse_args()
    if a.prepare:prepare()
    if a.assets:
        if not a.base:ap.error('--assets requiere --base')
        pack(a.base,a.assets)
