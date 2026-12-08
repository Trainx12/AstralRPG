"""Arte E7 original y reproducible: 42 iconos 72px, Bolsa ilustrada y bastón Java 3D."""
import copy
import json
import math
from pathlib import Path
from PIL import Image,ImageDraw,ImageOps


def icon(line,stage):
    im=Image.new('RGBA',(288,288));d=ImageDraw.Draw(im)
    gold='#d5a653';light='#fff0ad';shadow='#38283b'
    # Cada familia tiene su propia silueta. Evoluciones añaden engastes, grabados y alas.
    def poly(points,fill):d.polygon([(x*4,y*4) for x,y in points],fill=fill)
    def ellipse(box,fill,outline=None,width=1):d.ellipse(tuple(v*4 for v in box),fill=fill,outline=outline,width=width*4)
    def stroke(points,fill,width=1):d.line([(x*4,y*4) for x,y in points],fill=fill,width=width*4,joint='curve')
    if stage>=2:
        ellipse((10,10,62,65),gold);ellipse((15,15,57,60),shadow);ellipse((18,20,54,57),'#101a29')
        for a in range(0,360,30):
            x=36+24*math.cos(math.radians(a));y=38+24*math.sin(math.radians(a));ellipse((x-1,y-1,x+1,y+1),light)
    if stage==3:
        poly([(16,48),(4,28),(15,33),(10,14),(25,24),(36,4),(47,24),(62,14),(57,33),(68,28),(56,48)],'#79618b')
        stroke([(10,18),(23,32),(36,9),(49,32),(62,18)],light)
    if line=='roble':
        poly([(30,27),(42,27),(40,55),(48,61),(24,61),(32,54)],'#9e663c')
        for box in [(15,14,40,39),(32,10,58,36),(12,27,36,48),(33,23,60,47)]:ellipse(box,'#32734f',gold)
        stroke([(35,30),(35,52),(40,57)],'#edcb8d',2)
    elif line=='hierro':
        poly([(16,17),(36,9),(56,17),(52,44),(36,60),(20,44)],'#9cb9c9');poly([(36,13),(51,20),(47,42),(36,54)],'#4b647d');stroke([(22,23),(34,18),(34,46)],light,2)
    elif line=='amatista':
        for x,y,h in [(18,35,14),(30,17,33),(44,28,22)]:poly([(x,y),(x+6,y-8),(x+12,y),(x+10,y+h),(x+3,y+h+6)],'#ad73df');stroke([(x+6,y-6),(x+7,y+h)],'#e6c3ff',2)
    elif line=='trigo':
        for x,tilt in [(26,-5),(36,0),(46,5)]:
            stroke([(36,60),(x,20)],gold,2)
            for y in range(23,46,7):poly([(x,y),(x-9,y-5),(x-7,y+3),(x,y+6)],'#e9c16b');poly([(x,y+1),(x+9,y-6),(x+7,y+3),(x,y+7)],'#f4d68e')
    elif line=='coral':
        for pts in [[(36,59),(34,21),(39,12)],[(35,38),(22,33),(15,20)],[(36,46),(52,35),(57,23)],[(23,33),(20,16)],[(50,36),(48,18)]]:stroke(pts,'#e98b8a',5);stroke(pts,'#ffc6ae',1)
    elif line=='estrella':
        pts=[]
        for n in range(10):a=n*math.pi/5-math.pi/2;r=25 if n%2==0 else 10;pts.append((36+r*math.cos(a),36+r*math.sin(a)))
        poly(pts,gold);poly([(36,14),(39,33),(54,37),(39,40),(36,56),(33,40),(19,37),(33,33)],'#fff0ad');ellipse((31,31,41,41),'#80dfe7')
    elif line=='colmena':
        for x,y in [(36,19),(25,29),(47,29),(25,43),(47,43),(36,53)]:
            poly([(x-8,y-5),(x,y-9),(x+8,y-5),(x+8,y+5),(x,y+9),(x-8,y+5)],gold);ellipse((x-4,y-4,x+4,y+4),'#59312d')
    elif line=='eclipse':
        ellipse((12,12,60,60),'#a1b9e0');ellipse((25,8,63,47),shadow);poly([(17,53),(22,34),(27,37),(32,26),(37,37),(44,33),(51,55),(36,62)],'#5c688e');ellipse((25,44,30,47),'#bbedff');ellipse((39,44,44,47),'#bbedff')
    elif line=='brasas':
        poly([(34,8),(48,26),(44,36),(57,28),(59,48),(45,63),(22,60),(13,43),(22,25),(24,41),(34,27)],'#c65c43');poly([(35,29),(45,47),(38,59),(26,56),(25,45)],'#ffcb65');poly([(36,42),(40,53),(32,57)],light)
    elif line=='vacio':
        for n in range(3):ellipse((13+n*5,15+n*5,59-n*5,59-n*5),None,['#b88ce5','#6c4e95','#ead0ff'][n],2)
        poly([(35,18),(43,35),(35,54),(28,36)],'#8ae3da');stroke([(35,24),(36,45)],light,2)
    elif line=='perla':
        poly([(12,47),(16,23),(29,32),(36,17),(44,32),(57,23),(60,47),(49,61),(24,61)],'#b7a9cf');
        for x in range(20,56,7):stroke([(36,55),(x,31)],'#5c7193',1)
        ellipse((25,34,48,57),'#d0f3f3',gold,2);ellipse((29,37,36,44),'#ffffff')
    elif line=='dragon':
        poly([(13,18),(27,24),(34,12),(45,24),(60,16),(53,39),(46,57),(35,62),(22,52),(18,36)],'#796195');poly([(26,29),(36,25),(46,30),(43,45),(36,53),(28,44)],'#333f63');stroke([(25,35),(31,37)],'#fcbe6e',2);stroke([(41,37),(47,34)],'#fcbe6e',2)
    elif line=='cripta':
        poly([(18,60),(18,24),(24,13),(48,13),(55,25),(55,60)],'#7a94a3');poly([(24,54),(24,26),(29,20),(44,20),(49,28),(49,54)],'#2a354a');ellipse((27,28,46,43),'#d5cab0');ellipse((29,32,34,37),shadow);ellipse((39,32,44,37),shadow);stroke([(34,43),(39,43)],light,2)
    else:
        poly([(16,18),(33,21),(36,26),(40,21),(57,17),(57,56),(40,60),(36,56),(32,60),(16,55)],'#98704a');poly([(20,22),(31,25),(33,53),(21,51)],'#e8d6a6');poly([(40,26),(53,22),(53,51),(39,55)],'#f5e5b5');stroke([(36,27),(36,53)],gold,2)
        for y in range(29,48,6):stroke([(23,y),(30,y+2)],'#8e6f57');stroke([(43,y),(51,y-2)],'#8e6f57')
    if stage==1:stroke([(25,14),(27,8),(45,8),(47,14)],gold,2)
    # Relieve y material reproducibles: borde biselado por región de color,
    # vetas finas y luz oblicua. No cambiar el alpha del dibujo original.
    import random
    rng=random.Random(line+str(stage));source=im.copy();pixels=im.load();original=source.load()
    for y in range(288):
        for x in range(288):
            r,g,b,a=original[x,y]
            if not a:continue
            north=original[x,max(0,y-3)];south=original[x,min(287,y+3)]
            edge=0.15 if north[:3]!=(r,g,b) else -.19 if south[:3]!=(r,g,b) else 0
            light=.94+(288-x-y)/2000+edge+(rng.random()-.5)*.08
            if (x+2*y)%47==0:light+=.08
            pixels[x,y]=(min(255,int(r*light)),min(255,int(g*light)),min(255,int(b*light)),a)
    return im.resize((72,72),Image.Resampling.LANCZOS)


def generate(cfg,art_path,preview):
    from services_ui import png,glyph_parts,outlined
    from adventure_ui import panel
    files={};icons={}
    for id,a in cfg['items'].items():
        image=icon(a['line'],a['stage']);icons[id]=image
        files[f'assets/astral/textures/item/e7/{id}.png']=png(image)
        files[f'assets/astral/models/item/e7/{id}.json']=json.dumps(dict(parent='minecraft:item/generated',textures={'layer0':f'astral:item/e7/{id}'})).encode()
        files[f'assets/astral/items/e7/{id}.json']=json.dumps({'model':{'type':'minecraft:model','model':f'astral:item/e7/{id}'}}).encode()
    # Bastón astral con astrolabio, aros segmentados, nervaduras y cristal central.
    colors=['#59416b','#9c71c3','#d9b66f','#fff0bb','#71cbd8','#3b314f','#947955','#d9e6ee']
    from types import SimpleNamespace
    from weapon_details import material_texture,laminate,band,rune,open_chain
    names=['wood','gem','gold','gold2','rune','dark','grip','silver']
    palette={name:(tuple(int(color[n:n+2],16) for n in (1,3,5)),'s') for name,color in zip(names,colors)}
    texture,_=material_texture(SimpleNamespace(palette=palette,slots={name:n for n,name in enumerate(names)}))
    texture=texture.resize((64,64),Image.Resampling.NEAREST)
    files['assets/astral/textures/item/e7/brujula_atlas.png']=png(texture)
    def cube(lo,hi,color):return dict(from_=lo,to=hi,faces={f:dict(texture='#all',uv=[color%4*4,color//4*4,color%4*4+4,color//4*4+4]) for f in ('north','south','east','west','up','down')})
    def box(lo,hi,color):
        c=cube(lo,hi,color);c['from']=c.pop('from_');return c
    class Detail:
        def __init__(self,parts):
            self.parts=parts;self.els=[]
            for part in list(parts):
                uv=part['faces']['north']['uv'];index=int(uv[1]/4)*4+int(uv[0]/4)
                self.els.append(dict(part,sw=names[index],rot=None,glow=0))
        def box(self,a,b,mat,rot=None,glow=0):
            part=box(list(a),list(b),names.index(mat))
            if rot:part['rotation']=dict(origin=[(lo+hi)/2 for lo,hi in zip(a,b)],axis=rot[0],angle=rot[1])
            self.parts.append(part)
        def cen(self,center,size,mat,rot=None,glow=0):self.box([c-s/2 for c,s in zip(center,size)],[c+s/2 for c,s in zip(center,size)],mat,rot,glow)
    elements=[box([7,0,7],[9,19,9],0),box([6.6,1,6.6],[9.4,3,9.4],2),box([6.7,14,6.7],[9.3,16,9.3],2)]
    for y in range(4,14,2):elements.append(box([6.8,y,6.8],[9.2,y+.5,9.2],6))
    for n in range(16):
        a=n*math.pi/8;x=8+5*math.cos(a);y=23+5*math.sin(a);elements.append(box([x-.8,y-.8,7],[x+.8,y+.8,9],2 if n%2 else 3))
    for n in range(12):
        a=n*math.pi/6;x=8+4*math.cos(a);z=8+4*math.sin(a);elements.append(box([x-.6,22.3,z-.6],[x+.6,23.7,z+.6],1))
    elements.extend([box([7,19,7],[9,27,9],4),box([5,22,7],[11,24,9],4),box([7.5,27,7.5],[8.5,30,8.5],3)])
    detail=Detail(elements)
    for y in (3.5,10.5,15.5):band(detail,y,'gold',2.8)
    for y in (6,9,12):rune(detail,8,y,6.85,'rune',.7)
    open_chain(detail,10.2,18,'gold',5)
    display={'gui':dict(rotation=[20,210,-35],translation=[0,-4,0],scale=[.65,.65,.65]),'firstperson_righthand':dict(rotation=[0,-90,20],translation=[1,0,0],scale=[.6,.6,.6]),'thirdperson_righthand':dict(rotation=[0,90,0],translation=[0,0,0],scale=[.7,.7,.7])}
    model=dict(textures={'all':'astral:item/e7/brujula_atlas'},elements=elements,display=display)
    files['assets/astral/models/item/e7/brujula_astral.json']=json.dumps(model).encode();files['assets/astral/items/e7/brujula_astral.json']=json.dumps({'model':{'type':'minecraft:model','model':'astral:item/e7/brujula_astral'}}).encode()
    # Seis siluetas de armas distintas, mismo atlas de materiales tallados.
    weapon_models=[]
    for id in cfg['weapons']:
        parts=[box([7,0,7],[9,16,9],0)]
        if id=='aguijon_colmena':
            parts.extend([box([3,12,6],[13,14,10],2),box([7,14,7],[9,26,9],7),box([7.5,26,7.5],[8.5,30,8.5],3)])
            for y in range(15,25,3):parts.append(box([9,y,7],[11,y+1.5,9],2))
        elif id=='colmillo_eclipse':
            parts.extend([box([3,17,7],[13,23,9],5),box([1,15,6],[4,25,10],7),box([2,25,7],[5,28,9],1),box([1,12,7],[3,16,9],7),box([12,18,7],[15,21,9],1)])
        elif id=='martillo_brasas':
            parts.extend([box([1,17,4],[15,25,12],5),box([0,18,3],[3,24,13],2),box([13,18,3],[16,24,13],2),box([6,19,3.5],[10,23,12.5],1),box([7,20,3],[9,22,13],3)])
        elif id=='daga_vacio':
            parts.extend([box([3,10,6],[13,12,10],1),box([6,12,7],[10,19,9],7),box([7,19,7.5],[9,25,8.5],4),box([4,10,5.5],[6,14,6.5],2),box([10,10,9.5],[12,14,10.5],2)])
        elif id=='arpon_abisal':
            parts=[box([7,0,7],[9,25,9],4),box([3,24,7],[13,26,9],2),box([2,23,7],[4,30,9],7),box([12,23,7],[14,30,9],7),box([7,25,7],[9,32,9],7)]
        else:
            parts=[box([7,0,7],[9,12,9],0)]
            for n in range(8):parts.extend([box([8+n*.6,12+n*2,7],[9.5+n*.6,14+n*2,8.5],2),box([13,8+n*2,7.5],[13.3,10+n*2,7.8],7)])
            parts.extend([box([11,7,6.5],[15,9,9.5],4),box([5,7,6],[10,10,10],1)])
        for y in (2,5,8):parts.append(box([6.8,y,6.8],[9.2,y+.6,9.2],6))
        parts.extend([box([6.5,10,6.5],[9.5,11,9.5],2),box([7,11,6],[9,13,7],4)])
        detail=Detail(parts);laminate(detail,{'silver','dark'},'gold','gem',minimum_y=12)
        for y in (2.5,5.5,9.5):band(detail,y,'gold',2.6)
        for y in (4,7):rune(detail,8,y,6.7,'gold2',.7)
        open_chain(detail,10.2,11,'gold',4)
        weapon=dict(textures=model['textures'],elements=parts,display=display)
        weapon_models.append((id,weapon))
        files[f'assets/astral/models/item/e7/{id}.json']=json.dumps(weapon).encode();files[f'assets/astral/items/e7/{id}.json']=json.dumps({'model':{'type':'minecraft:model','model':f'astral:item/e7/{id}'}}).encode()
    from types import SimpleNamespace
    from mobs.build_models import preview3d
    render_data=copy.deepcopy(model)
    for e in render_data['elements']:
        e['origin']=[0,0,0]
        if isinstance(e.get('rotation'),dict):
            rot=e['rotation'];e['origin']=rot['origin'];e['rotation']=[rot['angle'] if axis==rot['axis'] else 0 for axis in 'xyz']
        for face in e['faces'].values():face['uv']=[v*4 for v in face['uv']]
    renderer=SimpleNamespace(export=lambda:(render_data,texture),bones={},cubes=[dict(bone=None) for _ in elements])
    render=preview3d(renderer,texture,scale=8,background=(0,0,0,0))
    render=ImageOps.contain(render,(260,300),Image.Resampling.LANCZOS)
    background=Image.open(art_path).convert('RGBA');views=[]
    for rows in range(2,7):
        base=panel('expediciones');height=280-(6-rows)*18;im=Image.new('RGBA',(224,height));im.alpha_composite(base.crop((0,0,224,58)));im.alpha_composite(base.crop((0,166,224,280)),(0,height-114))
        cabinet=ImageOps.fit(background,(176,rows*18+6),Image.Resampling.LANCZOS);im.alpha_composite(cabinet,(24,55))
        outlined(im,'BOLSA DE ACCESORIOS',(112,37));providers=[];advances={'\uec00':-32,'\uec04':32}
        for n,((part,ascent),char,back) in enumerate(zip(glyph_parts(im,56),('\uec01','\uec03'),('\uec02','\uec05'))):
            path=f'font/e7/bolsa_{rows}_{n}.png';files['assets/astral/textures/'+path]=png(part)
            providers.append(dict(type='bitmap',file='astral:'+path,height=part.height,ascent=ascent,chars=[char]));advances[back]=-(part.getbbox()[2]+1)
        providers += [dict(type='space',advances=advances),dict(type='reference',id='minecraft:default')]
        files[f'assets/astral/font/e7_bolsa_{rows}.json']=json.dumps(dict(providers=providers)).encode()
        for n,image in enumerate(list(icons.values())[:(rows-1)*9]):im.alpha_composite(image.resize((16,16),Image.Resampling.LANCZOS),(32+n%9*18,58+n//9*18))
        views.append(im)
    sheet=Image.new('RGBA',(1120,1020),'#152032');d=ImageDraw.Draw(sheet)
    for n,(id,image) in enumerate(icons.items()):
        x=16+n%14*78;y=20+n//14*106;sheet.alpha_composite(image,(x,y));d.text((x,y+75),id[:12],fill='white')
    for n,view in enumerate((views[0],views[2],views[4])):sheet.alpha_composite(view,(20+n*260,360))
    sheet.alpha_composite(render,(830,380));d.text((830,710),'Brujula Astral - modelo 3D',fill='white')
    for n,(id,weapon) in enumerate(weapon_models):
        data=copy.deepcopy(weapon)
        for e in data['elements']:
            e['origin']=[0,0,0]
            if isinstance(e.get('rotation'),dict):
                rot=e['rotation'];e['origin']=rot['origin'];e['rotation']=[rot['angle'] if axis==rot['axis'] else 0 for axis in 'xyz']
            for face in e['faces'].values():face['uv']=[v*4 for v in face['uv']]
        obj=SimpleNamespace(export=lambda data=data:(data,texture),bones={},cubes=[dict(bone=None) for _ in data['elements']])
        view=ImageOps.contain(preview3d(obj,texture,scale=6,background=(0,0,0,0)),(160,210),Image.Resampling.LANCZOS)
        sheet.alpha_composite(view,(15+n*185,775));d.text((15+n*185,992),id,fill='white')
    preview.parent.mkdir(parents=True,exist_ok=True);sheet.save(preview)
    return files
