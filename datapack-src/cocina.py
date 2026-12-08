"""E6: Cocina y Alquimia. Genera una entrega aislada; nunca despliega ni publica R2."""
import argparse
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import zipfile
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/cocina'
ART = ROOT / 'datapack-src/pack-source/art/e6/atlas.png'


def config():
    recipes = {}
    def food(id, name, collection, level, ingredients, **bonuses):
        recipes[id] = dict(name=name, station='olla', family='food', seconds=1800,
                           collection=collection, level=level, ingredients=ingredients, bonuses=bonuses)
    food('sopa_pescado','Sopa de pescado','cod',1,dict(COD=4,CARROT=2,BOWL=1),health=10)
    food('papa_hierbas','Papa con hierbas','potato',1,dict(POTATO=4,WHEAT_SEEDS=2),mana=10)
    food('tarta_bayas','Tarta de bayas','wheat',1,dict(SWEET_BERRIES=2,WHEAT=3,SUGAR=1),regen=.2)
    food('guiso_hongos','Guiso de hongos','wheat',2,dict(BROWN_MUSHROOM=3,RED_MUSHROOM=3,BOWL=1),mana_regen=15)
    food('pan_campesino','Pan campesino','wheat',2,dict(WHEAT=5,CARROT=3),xp=10)
    food('sopa_calabaza','Sopa de calabaza','pumpkin',1,dict(PUMPKIN=3,MILK_BUCKET=1,BOWL=1),health=15)
    food('salmon_dorado','Salmón dorado','salmon',2,dict(SALMON=4,GOLD_NUGGET=4),silver=15)
    food('brocheta_tropical','Brocheta tropical','tropical_fish',1,dict(TROPICAL_FISH=3,BAMBOO=1,KELP=3),fishing=20)
    food('ensalada_raiz','Ensalada de raíz','carrot',2,dict(BEETROOT=4,CARROT=2,BOWL=1),fortune=10)
    food('bacalao_miel','Bacalao con miel','cod',3,dict(COD=4,HONEY_BOTTLE=2),luck=15)
    food('caldo_abisal','Caldo abisal','pufferfish',2,dict(PUFFERFISH=2,PRISMARINE_SHARD=4,BOWL=1),mana=15,breathing=1)
    food('tarta_astral','Tarta astral','wheat',3,dict(GOLDEN_APPLE=1,WHEAT=4,SUGAR=2),health=8,mana=8,xp=5)
    for family, name, effect, base, ingredient in [('fuerza','Fuerza Astral','strength',[10,20,30],'BLAZE_POWDER'),('piel','Piel de Piedra','defense',[10,20,30],'IRON_INGOT')]:
        for level in range(1,4):
            ing=dict(GLASS_BOTTLE=1,NETHER_WART=1);ing[ingredient]=level
            if level>=2:ing['GLOWSTONE_DUST']=1
            if level==3:ing['AMETHYST_SHARD']=2
            recipes[f'{family}_{level}']=dict(name=name+' '+['I','II','III'][level-1],station='alquimia',family=family,seconds=[600,420,180][level-1],collection='nether_wart',level=level,ingredients=ing,bonuses={effect:base[level-1]})
    for id,name,seconds,ingredients,bonuses in [
        ('furia','Furia',300,dict(GLASS_BOTTLE=1,NETHER_WART=1,SUGAR=3,GHAST_TEAR=1),dict(fury=20)),
        ('regeneracion','Regeneración Mayor',180,dict(GLASS_BOTTLE=1,NETHER_WART=2,GHAST_TEAR=2),dict(regen=1)),
        ('respiracion','Respiración Abisal',600,dict(GLASS_BOTTLE=1,NETHER_WART=1,PUFFERFISH=2),dict(breathing=1)),
        ('vision','Visión Astral',600,dict(GLASS_BOTTLE=1,NETHER_WART=1,GOLDEN_CARROT=2),dict(vision=1))]:
        recipes[id]=dict(name=name,station='alquimia',family=id,seconds=seconds,collection='nether_wart',level=1,ingredients=ingredients,bonuses=bonuses)
    from minijuegos import arena_worlds
    return dict(publico=False,arenas=list(arena_worlds()),recipes=recipes,
                labels=dict(health='Vida máxima',mana='Maná máximo',regen='Vida máxima cada 2 s',mana_regen='Regeneración de maná',silver='Plata de mobs',fortune='Fortuna minera',fishing='Velocidad de pesca',xp='XP de habilidades',luck='Suerte Mágica',strength='Daño contra mobs',defense='Defensa Astral',fury='Velocidad de ataque',breathing='Respirar bajo agua',vision='Visión nocturna'),
                ingredients=dict(COD='Bacalao',CARROT='Zanahoria',BOWL='Cuenco',POTATO='Papa',WHEAT_SEEDS='Semillas de trigo',SWEET_BERRIES='Bayas dulces',WHEAT='Trigo',SUGAR='Azúcar',BROWN_MUSHROOM='Hongo marrón',RED_MUSHROOM='Hongo rojo',PUMPKIN='Calabaza',MILK_BUCKET='Balde de leche',SALMON='Salmón',GOLD_NUGGET='Pepita de oro',TROPICAL_FISH='Pez tropical',BAMBOO='Bambú',KELP='Alga',BEETROOT='Remolacha',HONEY_BOTTLE='Frasco de miel',PUFFERFISH='Pez globo',PRISMARINE_SHARD='Fragmento de prismarina',GOLDEN_APPLE='Manzana dorada',GLASS_BOTTLE='Frasco',NETHER_WART='Verruga del Nether',BLAZE_POWDER='Polvo de blaze',IRON_INGOT='Lingote de hierro',GLOWSTONE_DUST='Polvo luminoso',AMETHYST_SHARD='Fragmento de amatista',GHAST_TEAR='Lágrima de ghast',GOLDEN_CARROT='Zanahoria dorada',cod='Bacalao',salmon='Salmón',tropical_fish='Pez tropical',pufferfish='Pez globo',wheat='Trigo',potato='Papa',carrot='Zanahoria',pumpkin='Calabaza',nether_wart='Verrugas'))


def menu_access(body, guide=False):
    """Un acceso libre: no reasigna clics de E1/E2/E3 ni ocupa una casilla existente."""
    menu=yaml.safe_load(body);items=menu['items'];items.pop('e6_cocina',None)
    occupied=set()
    for v in items.values():
        if 'slot' in v:occupied.add(v['slot'])
        occupied.update(v.get('slots',[]))
    slot=next((i for i in (48,47,46,50,51,52,44,43,42) if i not in occupied),None)
    if slot is None:raise ValueError('Sin casilla libre para E6; no pisar otro acceso')
    items['e6_cocina']=dict(material='PAPER',item_model='astral:e6/olla',slot=slot,display_name='&6Cocina y Alquimia',
        lore=['&7Comidas de 30 min y pociones de pelea.','&aIzquierdo: recetas de Cocina.','&dDerecho: recetas de Alquimia.'],
        view_requirement=dict(requirements=dict(e6={'type':'has permission','permission':'astral.cocina.ver'})),
        left_click_commands=['[close]','[player] cocina<delay=3>'],right_click_commands=['[close]','[player] alquimia<delay=3>'])
    return yaml.safe_dump(menu,allow_unicode=True,sort_keys=False)


def economy_hook(body):
    before='    set {_v} to astral_eco_valor({_p}, {_n})'
    if body.count(before)!=1:raise ValueError('Cambió pago de economía')
    return body.replace(before,'    set {_v} to astral_eco_valor({_p}, {_n} * (1 + (astral cocina "silver" of {_p}) / 100))').rstrip()+'\n'


def mining_hook(body):
    before='set {_e3} to astral mining "fortune" of {_p}'
    if body.count(before)!=1:raise ValueError('Se requiere Minas con E3 actual')
    return body.replace(before,before+' + (astral cocina "fortune" of {_p})')


def tab_hook(body):
    data=yaml.safe_load(body)
    for design in data['header-footer']['designs'].values():design.setdefault('footer',[]).append('%astralcocina_linea%')
    for board in data['scoreboard']['scoreboards'].values():
        # Sustituir un separador si ya alcanza las 15 líneas de Minecraft.
        lines=board['lines']
        if len(lines)>=15:
            at=next((i for i,s in enumerate(lines[1:],1) if s==lines[1]),None)
            if at is None:raise ValueError('TAB sin lugar para E6')
            lines[at]='%astralcocina_corto%'
        else:lines.append('%astralcocina_corto%')
    data.setdefault('placeholder-refresh-intervals',{})['%astralcocina_linea%']=2000
    data['placeholder-refresh-intervals']['%astralcocina_corto%']=2000
    return yaml.safe_dump(data,allow_unicode=True,sort_keys=False)


def write_zip(path,files):
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for name,value in sorted(files.items()):
            info=zipfile.ZipInfo(name,(2026,12,7,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,value)


def merge_pack(base,sha1,delta):
    if not sha1 or hashlib.sha1(base.read_bytes()).hexdigest()!=sha1.lower():raise ValueError('SHA-1 base incorrecto')
    with zipfile.ZipFile(base) as z:previous={n:z.read(n) for n in z.namelist()}
    for required in ('pack.mcmeta','assets/astral/font/e2.json','assets/astral/font/e3.json'):
        if required not in previous:raise ValueError('Aplicar E2/E3 a la base vigente antes de E6; falta '+required)
    if any(not n.startswith('assets/astral/') or ('/e6/' not in n and '/e6_' not in n) for n in delta):raise ValueError('Delta fuera de E6')
    previous.update(delta);return previous


def _clean_icon(cell):
    """Recorta sin halos, sombras semitransparentes ni píxeles sueltos para item/generated."""
    from PIL import Image
    from collections import deque
    w, h = cell.size
    px = cell.load()
    # 1. Cortar sombra/fondo débil en alta resolución y premultiplicar RGB para evitar halos al achicar.
    mask = [[False] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a >= 185:
                mask[y][x] = True
    # Quitar motas sueltas pequeñas (<24 px) y recortes de la celda vecina que tocan el borde superior/inferior.
    visited = [[False] * w for _ in range(h)]
    comps = []
    for y in range(h):
        for x in range(w):
            if mask[y][x] and not visited[y][x]:
                comp = []
                q = deque([(x, y)])
                visited[y][x] = True
                while q:
                    cx, cy = q.popleft()
                    comp.append((cx, cy))
                    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < w and 0 <= ny < h and mask[ny][nx] and not visited[ny][nx]:
                            visited[ny][nx] = True
                            q.append((nx, ny))
                comps.append(comp)
    biggest = max((len(c) for c in comps), default=0)
    for comp in comps:
        touches_v_edge = any(cy <= 2 or cy >= h - 3 for _, cy in comp)
        if len(comp) < 24 or (touches_v_edge and len(comp) < biggest * 0.05):
            for cx, cy in comp:
                mask[cy][cx] = False
    clean = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    cpx = clean.load()
    for y in range(h):
        for x in range(w):
            if mask[y][x]:
                r, g, b, a = px[x, y]
                cpx[x, y] = (r, g, b, 255)
    box = clean.getbbox()
    art = clean.crop(box) if box else clean
    # 2. Reducir con BOX (sin anillos negativos de Lanczos) sobre canales premultiplicados.
    scale = min(68 / max(1, art.width), 68 / max(1, art.height))
    nw, nh = max(1, round(art.width * scale)), max(1, round(art.height * scale))
    # Premultiplicar RGB por alpha antes de BOX para no mezclar negro del fondo transparente en bordes.
    pre = Image.new('RGBA', art.size, (0, 0, 0, 0))
    apx, ppx = art.load(), pre.load()
    for y in range(art.height):
        for x in range(art.width):
            r, g, b, a = apx[x, y]
            ppx[x, y] = (r, g, b, 255) if a == 255 else (0, 0, 0, 0)
    resized = pre.resize((nw, nh), Image.Resampling.BOX)
    rpx = resized.load()
    # 3. Binarizar alfa (0 o 255) y des-premultiplicar color; así Minecraft nunca extruye halos ni bordes sucios.
    out_art = Image.new('RGBA', (nw, nh), (0, 0, 0, 0))
    opx = out_art.load()
    omask = [[False] * nw for _ in range(nh)]
    for y in range(nh):
        for x in range(nw):
            r, g, b, a = rpx[x, y]
            if a >= 140:
                omask[y][x] = True
                ur = min(255, round(r * 255 / a))
                ug = min(255, round(g * 255 / a))
                ub = min(255, round(b * 255 / a))
                opx[x, y] = (ur, ug, ub, 255)
    # Quitar cualquier píxel suelto aislado en 72x72 (componentes < 3 px).
    ov = [[False] * nw for _ in range(nh)]
    for y in range(nh):
        for x in range(nw):
            if omask[y][x] and not ov[y][x]:
                comp = []
                q = deque([(x, y)])
                ov[y][x] = True
                while q:
                    cx, cy = q.popleft()
                    comp.append((cx, cy))
                    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < nw and 0 <= ny < nh and omask[ny][nx] and not ov[ny][nx]:
                            ov[ny][nx] = True
                            q.append((nx, ny))
                if len(comp) < 3:
                    for cx, cy in comp:
                        opx[cx, cy] = (0, 0, 0, 0)
    icon = Image.new('RGBA', (72, 72), (0, 0, 0, 0))
    icon.alpha_composite(out_art, ((72 - nw) // 2, (72 - nh) // 2))
    return icon


def assets(cfg):
    from PIL import Image,ImageDraw,ImageOps
    from adventure_ui import panel
    from services_ui import png,glyph_parts,outlined
    if not ART.exists():raise FileNotFoundError('Falta atlas propio E6: '+str(ART))
    atlas=Image.open(ART).convert('RGBA');files={};icons={}
    ids=[*cfg['recipes'],'olla','alquimia']
    for n,id in enumerate(ids):
        x=n%6;y=n//6;art=atlas.crop((round(x*atlas.width/6),round(y*atlas.height/4),round((x+1)*atlas.width/6),round((y+1)*atlas.height/4)))
        icon=_clean_icon(art);icons[id]=icon
        files[f'assets/astral/textures/item/e6/{id}.png']=png(icon)
        files[f'assets/astral/models/item/e6/{id}.json']=json.dumps(dict(parent='minecraft:item/generated',textures={'layer0':f'astral:item/e6/{id}'})).encode()
        files[f'assets/astral/items/e6/{id}.json']=json.dumps({'model':{'type':'minecraft:model','model':f'astral:item/e6/{id}'}}).encode()
    # Muebles originales hechos de elementos Java: madera tallada, herrajes, fuego y cristales.
    tex=Image.new('RGBA',(64,64));d=ImageDraw.Draw(tex)
    palettes=['#463127','#251d24','#ba793f','#eab764','#ff7437','#61bfd1','#9270d5','#6b7279']
    import random
    rng=random.Random(6)
    for y in range(64):
        for x in range(64):
            rgb=tuple(int(palettes[x//8][i:i+2],16) for i in (1,3,5));f=.83+rng.random()*.25
            tex.putpixel((x,y),tuple(min(255,int(v*f)) for v in rgb)+(255,))
    files['assets/astral/textures/item/e6/muebles.png']=png(tex)
    def cube(lo,hi,color):return {'from':lo,'to':hi,'faces':{f:dict(texture='#all',uv=[color*2,0,color*2+2,16]) for f in ['north','south','east','west','up','down']}}
    furniture_views=[]
    for id in ('olla','alquimia'):
        elements=[cube([1,0,1],[3,9,3],0),cube([13,0,1],[15,9,3],0),cube([1,0,13],[3,9,15],0),cube([13,0,13],[15,9,15],0),cube([0,8,0],[16,10,16],0)]
        for z in (2,6,10,14):elements.append(cube([0,9,z],[16,10,z+.5],2))
        for x in (1,13):
            for z in (1,13):elements.extend([cube([x-.2,7,z-.2],[x+2.2,8,z+2.2],2),cube([x+.7,9.9,z+.7],[x+1.3,10.3,z+1.3],3)])
        elements.extend([cube([1,2,1],[15,3,3],0),cube([1,2,13],[15,3,15],0)])
        if id=='olla':
            elements += [cube([4,10,4],[12,11,12],1),cube([4.5,14.6,4.5],[11.5,15,11.5],4),cube([1,13,6],[3,15,10],2),cube([13,13,6],[15,15,10],2)]
            for lo,hi in [([5,3],[11,4]),([5,12],[11,13]),([3,5],[4,11]),([12,5],[13,11]),([4,4],[5,5]),([11,4],[12,5]),([4,11],[5,12]),([11,11],[12,12])]:
                elements.extend([cube([lo[0],11,lo[1]],[hi[0],15,hi[1]],1),cube([lo[0]-.2,15,lo[1]-.2],[hi[0]+.2,16,hi[1]+.2],7)])
            for x,z,h in [(5,5,6),(8,5,7),(10,8,6),(6,10,7),(8,8,8)]:
                elements.extend([cube([x,3,z],[x+1,h,z+1],4),cube([x+.2,h-1,z+.2],[x+.8,h+.5,z+.8],3)])
            for x,z in [(5.5,6),(8,8),(10,9),(7,10)]:elements.append(cube([x,15,z],[x+1,15.3,z+.7],3))
        else:
            elements += [cube([3,10,3],[9,11,9],2),cube([2,11,3],[10,14,9],2),cube([3,14,3],[9,16,9],2),cube([4,16,4],[8,17,8],3),cube([5,17,5],[7,21,7],2),cube([7,19,5],[14,21,7],2),cube([12,13,5],[14,19,7],2),cube([11,10,4],[15,13,8],5),cube([2,10,11],[5,14,14],6),cube([3,14,12],[4,16,13],6),cube([7,10,11],[10,13,14],6),cube([8,13,12],[9,15,13],6)]
            for y in (12,14,16):elements.extend([cube([11.5,y,4.5],[14.5,y+.5,5],3),cube([11.5,y,7],[14.5,y+.5,7.5],3)])
            elements.extend([cube([2,11,2.9],[10,11.5,3.1],3),cube([2,13.5,2.9],[10,14,3.1],3),cube([5.3,12,2.8],[6.7,13.5,3],6)])
        model=dict(textures={'all':'astral:item/e6/muebles'},elements=elements,display={'gui':dict(rotation=[25,225,0],translation=[0,-2,0],scale=[.7,.7,.7]),'fixed':dict(rotation=[0,0,0],translation=[0,0,0],scale=[1,1,1])})
        files[f'assets/astral/models/item/e6/{id}.json']=json.dumps(model).encode()
        from types import SimpleNamespace
        from mobs.build_models import preview3d
        render_data=copy.deepcopy(model)
        for e in render_data['elements']:
            e['origin']=[0,0,0]
            for face in e['faces'].values():face['uv']=[v*4 for v in face['uv']]
        renderer=SimpleNamespace(export=lambda:(render_data,tex),bones={},cubes=[dict(bone=None) for e in elements])
        render=preview3d(renderer,tex,scale=8,background=(0,0,0,0));render=ImageOps.contain(render,(240,240),Image.Resampling.NEAREST)
        tile=Image.new('RGBA',(256,270),'#18232b');tile.alpha_composite(render,((256-render.width)//2,5));ImageDraw.Draw(tile).text((12,250),id,fill='white');furniture_views.append(tile)
    furniture_sheet=Image.new('RGBA',(512,270));furniture_sheet.alpha_composite(furniture_views[0]);furniture_sheet.alpha_composite(furniture_views[1],(256,0));furniture_sheet.save(OUT/'muebles.png')
    previews=[]
    for station in ('olla','alquimia'):
        im=panel('expediciones' if station=='olla' else 'principal');d=ImageDraw.Draw(im)
        d.rectangle((24,32,199,166),fill='#33271f' if station=='olla' else '#1b2039')
        outlined(im,'COCINA ASTRAL' if station=='olla' else 'ALQUIMIA ASTRAL',(112,38))
        # Frascos y mueble como ilustración del encabezado, lejos de casillas de clic.
        im.alpha_composite(icons[station].resize((28,28),Image.Resampling.LANCZOS),(174,18))
        im.alpha_composite(icons[station].resize((56,56),Image.Resampling.LANCZOS),(84,108))
        providers=[];advances={'\uea00':-32,'\uea04':32}
        for n,((part,ascent),char,back) in enumerate(zip(glyph_parts(im,56),('\uea01','\uea03'),('\uea02','\uea05'))):
            path=f'font/e6/{station}_{n}.png';files['assets/astral/textures/'+path]=png(part)
            providers.append(dict(type='bitmap',file='astral:'+path,height=part.height,ascent=ascent,chars=[char]));advances[back]=-(part.getbbox()[2]+1)
        providers.append(dict(type='space',advances=advances));files[f'assets/astral/font/e6_{station}.json']=json.dumps(dict(providers=providers)).encode()
        for n,(id,r) in enumerate((i,r) for i,r in cfg['recipes'].items() if r['station']==station):
            slot=10+(n//7)*9+n%7;im.alpha_composite(icons[id].resize((16,16),Image.Resampling.LANCZOS),(32+18*(slot%9),58+18*(slot//9)))
        previews.append(im)
    sheet=Image.new('RGBA',(448,280));sheet.alpha_composite(previews[0]);sheet.alpha_composite(previews[1],(224,0));sheet.resize((1344,840)).save(OUT/'vista.png')
    return files


def delivery():
    rows=[('AstralCocina.jar','plugins/AstralCocina.jar'),('principal.yml','plugins/DeluxeMenus/gui_menus/principal.yml'),('guia_astral.yml','plugins/DeluxeMenus/gui_menus/guia_astral.yml'),('astral_economia.sk','plugins/Skript/scripts/astral_economia.sk'),('astral_minas.sk','plugins/Skript/scripts/astral_minas.sk'),('tab.yml','plugins/TAB/config.yml')]
    body='# E6 — Cocina y Alquimia\n\nPreparado local, privado por defecto. Sin despliegue ni anuncios.\n\n| Archivo local | Destino | SHA-256 |\n|---|---|---|\n'
    for name,dest in rows:body+=f'| build/cocina/{name} | {dest} | `{hashlib.sha256((OUT/name).read_bytes()).hexdigest()}` |\n'
    body+='''
Requiere Paper 26.1.2, Java 25, E2 AstralColecciones, E3 AstralArbolMinero,
AuraSkills, Skript, Vault y el proveedor económico vigente. DeluxeMenus/TAB y
PlaceholderAPI para los accesos y el resumen. El JAR incluye el catálogo inicial;
conservar config y datos existentes. No subir vistas, atlas ni pruebas al servidor.

## Pack FINAL

`build/cocina/pack-delta.zip` **no es un pack instalable**. Sólo contiene E6 propio.
No se verificó el SHA-1 remoto. Claude debe leer `resource-pack-sha1` del panel y
obtener exactamente ese FINAL y aplicar primero los deltas E2/E3 si faltan:

```text
python datapack-src/cocina.py --jdk <bin-java25> --base-final <FINAL-vigente.zip> --base-sha1 <sha1-verificado>
```

El hash debe coincidir. FINAL sale únicamente a
`.local/terceros/AstralRPG-privado/build/entregas/e6-cocina/AstralRPG-Textures-FINAL.zip`.
El generador preserva cada entrada fuera de E6 y deja hashes en `build/cocina/pack-base.json`.
Claude sube ese FINAL a R2 y verifica descarga antes de cambiar la propiedad.

## Instalación

Confirmar servidor: CLAUDE.md indica Empower vigente; Aternos es una copia.
No se tocó ninguno. Si Aternos impide JAR propio, queda bloqueado allí; no usar
APIs privadas. Nunca sustituir mundos ni Worlds > Upload sobre world.

Respaldar los seis destinos. Los menús y TAB son salidas completas: cotejar con
la configuración remota actual antes de reemplazar, conservando ajustes remotos.
Instalar también E2/E3 si faltan y sus componentes de pack. Apagar/subir/arrancar
coordinado con el dueño o en el reinicio diario: **el JAR requiere reinicio completo**.
No usar PlugMan ni `/reload`. No activar reinicio por servidor vacío.

Después del arranque: revisar consola, `version AstralCocina`, `cocina publico no`,
`dm reload`, `tab reload`. Sólo cambios de scripts con JAR ya cargado:
`skript:skript reload astral_economia` y `skript:skript reload astral_minas`.
No ejecutar recargas repetidas innecesarias. No abrir al público ni anunciar Discord.

## Probar en /sala

- `/modo admin`, `/sala`, `/cocina`, `/alquimia`: recetario ilustrado, lore e iconos 72 px;
  clic en recetario no fabrica. Ver accesos nuevos en `/menu` y Guía sin pisar E1/E2/E3.
- Fabricar olla/alquimia en mesa vanilla: libro de recetas muestra ambos muebles.
  También muestra las doce comidas y diez pociones con cantidades exactas;
  fabricarlas desde mesa requiere la estación cercana y la misma colección E2.
  Admin: `/cocina dar olla ByTrainx`, `/cocina dar alquimia ByTrainx`.
  Colocar, clic derecho abre preparación; agachado y romper devuelve un mueble.
  Ver alambique, olla, fuego, madera y cristales con cliente real y pack FINAL.
- Probar WorldGuard y claims: colocación/rotura canceladas, explosiones, pistones,
  tolvas; nadie puede usar mueble como cofre ni sacar elementos del menú.
- Reunir ingredientes y colección E2: sin nivel/material/espacio no se consume nada;
  preparar consume exactamente una receta. Shift, doble clic, número y arrastre no duplican.
- Consumir comida A y B: sólo B; pociones I→III de misma familia reemplazan;
  distintas familias se combinan. Duración 30 min comida / 3–10 min pociones.
- Morir, reconectar y reiniciar: se conservan vencimientos reales, no se renuevan;
  pasa tiempo desconectado. Expirar retira sólo modificadores E6.
- `/buffs`, TAB y `/sb`: resumen y tiempo. Arenas: sin efectos, sin acceso ni consumo;
  volver a mazmorra restaura el tiempo restante. Otra cuenta incluso OP: no ve/usa nada.
- Comparar daño T1/T5/T10 (porcentaje del daño vigente), Defensa Hypixel,
  vida/maná, Furia, regeneración, pesca, XP, plata por miembro de party y Fortuna.
- Volver a `/cocina publico no`. Abrir requiere aprobación posterior del dueño.

Límites: E5/E7 todavía no existen en este árbol. No se inventaron sus IDs ni sus
tablas de drops: ingredientes actuales de pesca/cultivos/drops, API canónica E5 y
`magicLuck` para E7 preparadas. Conectar los IDs reales al implementar esas tandas.
Revisión visual con cliente y conjunto remoto de plugins pendiente.
Balance, persistencia y API: `docs/COCINA.md`. Ensayo: `build/cocina/pruebas.json`.
'''
    report=OUT/'pruebas.json'
    if report.exists():
        data=json.loads(report.read_text(encoding='utf8'))
        if data.get('sha256')==hashlib.sha256((OUT/'AstralCocina.jar').read_bytes()).hexdigest() and data.get('failures')==0:
            body+=f"\nVerificado con este JAR: {data['runtime_checks']} controles de runtime, {data['output_checks']} de entrega y {data.get('skript_checks',2)} de Skript sin fallas. Muerte real, consumo desde cliente, reconexión y reinicio completos. Proveedor Vault y boya de pesca simulados; revisión visual y conjunto remoto pendientes.\n"
    (ROOT/'build/deploy/e6-cocina.md').write_text(body,encoding='utf8')


def build(jdk,server,base_final=None,base_sha1=None,papi=None):
    if base_final:merge_pack(base_final,base_sha1,{})
    OUT.mkdir(parents=True,exist_ok=True);cfg=config();body=yaml.safe_dump(cfg,allow_unicode=True,sort_keys=False)
    (OUT/'catalogo.yml').write_text(body,encoding='utf8')
    classes=ROOT/'.local/cocina-classes';classes.mkdir(parents=True,exist_ok=True)
    deps=[*(server/'libraries').rglob('*.jar'),*(server/'plugins').glob('*.jar'),ROOT/'build/colecciones/AstralColecciones.jar']
    if papi:deps.append(papi)
    subprocess.run([str(jdk/('java.exe' if os.name=='nt' else 'java')),'-m','jdk.compiler/com.sun.tools.javac.Main','-encoding','UTF-8','-nowarn','-classpath',os.pathsep.join(map(str,deps)),'-d',str(classes),str(ROOT/'datapack-src/runtime/AstralCocina.java'),str(ROOT/'datapack-src/runtime/CocinaPlaceholders.java')],check=True)
    jar={p.relative_to(classes).as_posix():p.read_bytes() for pattern in ('AstralCocina*.class','CocinaPlaceholders*.class') for p in (classes/'astral').glob(pattern)}
    jar['config.yml']=body;jar['plugin.yml']="name: AstralCocina\nversion: 1.0.0\nmain: astral.AstralCocina\napi-version: '26.1.2'\ndepend: [AstralColecciones, AuraSkills, Skript]\nsoftdepend: [AstralArbolMinero, AstralMascotas, PlaceholderAPI]\ncommands:\n  cocina: {}\n  alquimia: {}\n  buffs: {}\npermissions:\n  astral.cocina.admin:\n    default: op\n  astral.cocina.ver:\n    default: false\n"
    write_zip(OUT/'AstralCocina.jar',jar);write_zip(OUT/'pack-delta.zip',assets(cfg))
    from pack_audit import audit
    audit(OUT/'pack-delta.zip')
    if base_final:
        with zipfile.ZipFile(OUT/'pack-delta.zip') as z:delta={n:z.read(n) for n in z.namelist()}
        final=merge_pack(base_final,base_sha1,delta);target=ROOT/'.local/terceros/AstralRPG-privado/build/entregas/e6-cocina/AstralRPG-Textures-FINAL.zip';target.parent.mkdir(parents=True,exist_ok=True);write_zip(target,final)
        (OUT/'pack-base.json').write_text(json.dumps(dict(base_sha1=base_sha1,final_sha1=hashlib.sha1(target.read_bytes()).hexdigest()),indent=2)+'\n')
    import economia,lobby
    from arbol_minero import mining_hooks,menu_access as e3_access
    import minas
    (OUT/'astral_economia.sk').write_text(economy_hook(economia.skript()),encoding='utf8')
    (OUT/'astral_minas.sk').write_text(mining_hook(mining_hooks(minas.script())),encoding='utf8')
    (OUT/'tab.yml').write_text(tab_hook(lobby.TAB_SECTIONS),encoding='utf8')
    from menus import principal_menu
    from guia_cofre import menus
    (OUT/'principal.yml').write_text(menu_access(e3_access(principal_menu())),encoding='utf8')
    guides=menus()
    for name in ('guia_astral','guia_astral_n'):
        if name in guides:(OUT/(name+'.yml')).write_text(menu_access(e3_access(guides[name],True),True),encoding='utf8')
    delivery();print('E6 generado: '+str(OUT))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--jdk',type=Path,required=True);ap.add_argument('--server',type=Path,default=ROOT/'.local/testsrv');ap.add_argument('--papi',type=Path,default=ROOT/'.local/baston-requisito-probe/paper/plugins/placeholderapi.jar');ap.add_argument('--base-final',type=Path);ap.add_argument('--base-sha1')
    a=ap.parse_args();build(a.jdk.resolve(),a.server.resolve(),a.base_final.resolve() if a.base_final else None,a.base_sha1,a.papi.resolve())
