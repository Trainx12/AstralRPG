"""Datos y cola de oleadas vanilla. La cola usa comandos vanilla, sin Mythic Premium.

Cada sala tiene su propio storage, etiquetas y contador del controlador. Los cuatro
de llegada no ocupan plazas de la oleada, pero bloquean su finalizacion.
"""
import json
import math
import re
from copy import deepcopy
from escala import (VIDA_JEFE, OLEADA_TOPE, OLEADA_TOPE_FORJA, OLEADA_TANDA, OLEADA_TOPE_CUMBRE, OLEADA_TANDA_CUMBRE, CUMBRE_VELOCIDAD, CUMBRE_CERCA,
                    OLEADA_INTERVALO, LLEGADA_MOBS, EXTRA_JUGADOR_PCT, OLEADA_TOPE_FORJA_DURO, FORJA_CERCA,
                    FORJA_ERUPCION_CADA, FORJA_ERUPCION_FURIA, FORJA_REFUERZO_CADA)

# Punto unico para reemplazar esqueletos por las variantes de la tanda 3.
ESQUELETOS = {'normal': 'SKELETON', 'hielo': 'STRAY', 'forja': 'WITHER_SKELETON'}
# Estos tipos reservan una plaza; el controlador los convierte en MythicMobs.
ESQUELETOS_VARIANTES = frozenset((ESQUELETOS['normal'], ESQUELETOS['hielo']))
WAVES = {
 'bosque': [[ [('ZOMBIE',6),('SPIDER',3)], [('ZOMBIE',6),('SKELETON',4),('SPIDER',3)],
               [('ZOMBIE',5),('SKELETON',4),('SPIDER',3),('WITCH',2)] ]],
 'mina': [[ [('ZOMBIE',5),('SKELETON',3),('SILVERFISH',4)], [('ZOMBIE',5),('SKELETON',3),('CAVE_SPIDER',3)] ],
          [ [('ZOMBIE',5),('SKELETON',4),('CAVE_SPIDER',3)], [('ZOMBIE',6),('SKELETON',3),('CREEPER',2)] ],
          [ [('ZOMBIE',6),('SKELETON',4),('CAVE_SPIDER',3)], [('ZOMBIE',6),('SKELETON',4),('CREEPER',2),('WITCH',2)] ]],
 'tumba': [[ [('HUSK',5),('SKELETON',3),('CAVE_SPIDER',3)], [('HUSK',5),('SKELETON',4),('CAVE_SPIDER',4)] ],
           [ [('HUSK',6),('SKELETON',4),('SPIDER',4)], [('HUSK',6),('SKELETON',5),('CAVE_SPIDER',3),('CREEPER',2)],
             [('RAVAGER',2),('HUSK',4)] ]],
 # 28/11 (dueno): la plaza es grande y se escapaba de todo. Aranas en todas las oleadas (rapidas, saltan y
 # trepan), mas mobs vivos a la vez (OLEADA_TOPE_CUMBRE) y todos con Velocidad I (CUMBRE_VELOCIDAD).
 'cumbre': [[ [('ZOMBIE',6),('STRAY',4),('SPIDER',6)], [('ZOMBIE',6),('STRAY',5),('SPIDER',6),('WITCH',1)],
              [('ZOMBIE',5),('STRAY',4),('VINDICATOR',4),('SPIDER',5)], [('ZOMBIE',2),('STRAY',4),('VINDICATOR',4),('WITCH',2),('SPIDER',6)] ]],
 'forja': [[ [('WITHER_SKELETON',8),('BLAZE',4),('MAGMA_CUBE',2)], [('WITHER_SKELETON',6),('PIGLIN_BRUTE',4),('BLAZE',4)] ],
           [ [('WITHER_SKELETON',6),('PIGLIN_BRUTE',4),('HOGLIN',2)], [('PIGLIN_BRUTE',4),('HOGLIN',3),('BLAZE',4),('MAGMA_CUBE',2)] ]],
}

def expanded(wave, players):
    base=[m for m,n,_ in wave for _ in range(n)]
    total=math.ceil(len(base)*(100+EXTRA_JUGADOR_PCT*max(0,players-2))/100)
    return [base[i % len(base)] for i in range(total)]

def configure(dungeon):
    if dungeon['key']=='santuario' or dungeon.get('tanda2'):
        return dungeon
    from mobs.terreno import points
    d=dungeon; key=d['key']; world=d['world']
    d['tanda2']=True
    d['tier']={'bosque':1,'mina':2,'tumba':3,'cumbre':4,'forja':5}[key]
    old=d['rooms']; boss=deepcopy(old[-1])
    boss['oleadas']=[[(old[-1]['oleadas'][-1][0][0],1,0)]]
    boss['spawn_radius']=0
    if key=='mina':
        d['mobs']['astral_mina_guardian']['hp']=VIDA_JEFE[key]
        d['mobs']={k:v for k,v in d['mobs'].items() if k=='astral_mina_guardian'}
    else:
        d['mobs']={}
        # Las variantes antiguas de criaturas no se usan en las oleadas.
        blocks=d['mob_blocks']; start=blocks.index(f'astral_{key}_'+{'bosque':'chaman','tumba':'momia','cumbre':'yeti','forja':'golem_forja'}[key]+':')
        d['mob_blocks']=blocks[start:]
    if key=='bosque':
        pts=points(world,((1425,97,1550),(1482,102,1583)))
        old=[dict(id='sala1',name='Claro de las raices',centro=pts[len(pts)//2],llegada=pts[len(pts)//2],r=40,
                  spawn_points=pts,spawn_bounds=((1425,97,1550),(1482,102,1583)))]
        boss.update(id='sala2',centro=(1604.5,101,1382.5),llegada=(1603.7,100,1413.4),yaw=-177.9,r=40)
        boss['final_npcs']={'cofre':boss['llegada']}
    elif key=='cumbre':
        arrival=(-25.6,33,-23.4)
        pts=points(world,((-51,25,-49),(0,40,2)),white=True,origin=arrival)
        old=[dict(id='sala1',name='Plaza de la fuente',centro=arrival,llegada=arrival,yaw=49.9,r=34,spawn_points=pts)]
        boss.update(id='sala2',centro=(-101.8,30,56.9),llegada=(-54.9,30,6.5),r=128,yaw=45.7,boss_yaw=-138.9)
        boss['final_npcs']={'cofre':arrival}
    elif key=='forja':
        bounds=[((-21,12,-203),(53,13,-122)),((-158,12,-121),(-92,13,-104))]
        arrivals=[(23.2,13,-159.4),(-125.5,13,-125.7)]
        old=[dict(id=f'sala{i+1}',name=f'Forja - sala {i+1}',centro=arrivals[i],llegada=arrivals[i],
                  yaw=[151.5,-13.4][i],r=[64,48][i],spawn_points=points(world,bounds[i],width=3),spawn_bounds=bounds[i]) for i in range(2)]
        boss.update(id='sala3',centro=(-7.9,47,-21.1),llegada=(0.8,47,26),yaw=-178.2,boss_yaw=-14.8,r=56)
        boss['final_npcs']={'cofre':boss['llegada']}
    else:
        old=old[:-1]
    for room,waves in zip(old,WAVES[key]):
        skeletons={'SKELETON':ESQUELETOS['normal'],'STRAY':ESQUELETOS['hielo'],'WITHER_SKELETON':ESQUELETOS['forja']}
        room['oleadas']=[[(skeletons.get(m,m),n,0) for m,n in wave] for wave in waves]
        from correcciones_goblin import GOLEM_DUNGEONS
        if key in GOLEM_DUNGEONS:
            # Sustituir 2-4 zombis, sin aumentar el total de la oleada.
            for wave in room['oleadas']:
                for i,(mob,count,extra) in enumerate(wave):
                    if mob=='ZOMBIE':
                        n=min(4,max(2,count//2))
                        wave[i]=(mob,count-n,extra)
                        wave.insert(i,('ASTRAL_GOLEM',n,0))
                        break
        room.pop('group_scaling',None); room['extra']=[]
        if 'spawn_points' not in room:
            x,y,z=room['centro']; radius=room['r']-2
            room['spawn_points']=points(world,((math.floor(x-radius),math.floor(y-3),math.floor(z-radius)),
                                                     (math.floor(x+radius),math.floor(y+7),math.floor(z+radius))),width=2)
    # Jefes y sus companeros aparecen juntos. Estos ayudantes tampoco son modelos.
    boss['boss_room']=True
    boss['companions']=('WITHER_SKELETON' if key=='forja' else 'HUSK' if key=='tumba' else 'ZOMBIE',3 if key=='bosque' else 4)
    boss['extra']=[]
    if 'spawn_points' not in boss:
        x,y,z=boss['centro']
        boss['spawn_points']=points(world,((math.floor(x-12),math.floor(y-2),math.floor(z-12)),
                                                 (math.floor(x+12),math.floor(y+2),math.floor(z+12))),width=2)
    d['rooms']=old+[boss]
    from mobs.rutas_mazmorras import apply
    apply(d)
    from mobs.salas_seguras import configure as secure_rooms
    secure_rooms(d)
    return d

_ZONAS=[]
def reset_reach(room):
    """Distancia del controlador a la esquina mas lejana del borde (y al piso), mas 8."""
    from zonas_pelea import catalog, load
    if not _ZONAS: _ZONAS.append((load(),catalog()))
    zones,rooms=_ZONAS[0]
    for r in rooms:
        if r['name']!=room['name'] or r['id'] not in zones: continue
        x1,z1,x2,z2=zones[r['id']][:4]; x,y,z=room['centro'][:3]
        dy=y-r['floor'] if r.get('floor')!='' else 0
        far=math.sqrt(max(abs(x-x1),abs(x-x2))**2+max(abs(z-z1),abs(z-z2))**2+dy**2)
        return math.ceil(far)+8
    return 0

def path(d,r): return f'tanda2/{d["key"]}/{r["id"]}'
def tag(d,r): return 'ad.'+d['key']+'.'+r['id']
def cmd(function): return f'command{{c="execute as <caster.uuid> at @s run function astral:{function}"}} @self'

def transform(text,d,kind):
    if not d.get('tanda2'): return text
    import yaml
    data=yaml.safe_load(text); key=d['key']; prefix=key.upper()
    for room in d['rooms']:
        p=path(d,room); S=f'{prefix}_{room["id"].upper()}'; busy=f'{key}.{room["id"]}.busy'
        pedida=f'{key}.{room["id"]}.pedida'
        if kind=='mobs':
            control=data[f'astral_{key}_control_{room["id"]}']
            sk=control['Skills']
            if key != 'forja':
                sk.insert(0,f'foreach{{s=AST_ESQ_CONVIERTE_{key}_{room["id"]};sync=true}} @EntitiesInRadius{{r={room["r"]+32}}} ~onTimer:5 ?hastag{{tag={key}.on}}')
            if key=='forja' and not room.get('boss_room'):
                # 30/11 (dueno): Forja mas dificil "de otra forma": cae magma sobre los jugadores de la sala activa.
                # Oculto como los jefes duros (astral.duro_ok: ByTrainx cerca o /jefesduros publico).
                from mobs.jefes_combate import duro_check, TAG_DURO
                sk[0:0]=[*duro_check(),
                         f'skill{{s=AST_FORJA_ERUPCION}} @PlayersInRadius{{r={room["r"]};sort=RANDOM;limit=2}} ~onTimer:{FORJA_ERUPCION_CADA} '
                         f'?hastag{{tag={key}.on}} ?hastag{{tag={TAG_DURO}}}']
            if key in ('bosque','mina','cumbre') and not room.get('boss_room'):
                sk.insert(0,f'foreach{{s=AST_GOLEM_CONVIERTE_{key}_{room["id"]};sync=true}} @EntitiesInRadius{{r={room["r"]+32}}} ~onTimer:5 ?hastag{{tag={key}.on}}')
            # El mantenimiento corre en loop/t20 del datapack. Pasarlo por
            # consola Mythic imprime Running function / returned aun sin sala activa.
            reach=reset_reach(room)
            for i,line in enumerate(sk):
                if f'{S}_RESET}}' in line and reach:
                    # Nunca reiniciar con el jugador adentro del borde (esquinas y piso incluidos).
                    line=re.sub(r'playerwithin\{d=(\d+)\}',lambda m:f'playerwithin{{d={max(int(m.group(1)),reach)}}}',line)
                if f'{S}_RESET}}' in line and key=='cumbre' and not room.get('boss_room'):
                    # 02/12 (Kamikes): la plaza limpia conserva .on/.fin. Peleando con el Yeti quedaban a mas de 58
                    # bloques, el RESET la volvia a armar (.ready) y al caminar hacia atras arrancaban las oleadas
                    # otra vez. Limpia no se reinicia; la proxima entrada la arma `tanda2/cumbre/fresh`.
                    line+=f' ?!hastag{{tag={key}.fin}}'
                line=re.sub(r'\?mobsinradius\{[^}]+\}',f'?!hastag{{tag={busy}}}',line)
                # Oleada pedida y todavia sin armar (bug 24/11: la 1 salia junto con la 2 y la sala
                # se daba por limpia en el mismo instante en que arrancaba la 3).
                if not room.get('boss_room') and ('_LIMPIA}' in line or re.search(r'_OLA\d+\}',line)):
                    if f'?!hastag{{tag={pedida}}}' not in line: line+=f' ?!hastag{{tag={pedida}}}'
                if '_INICIO}' in line:
                    line += f' ?hastag{{tag={key}.ready}}'
                if key=='cumbre' and room.get('boss_room') and '_INICIO}' in line:
                    line+= ' ?hastag{tag=cumbre.unlocked}'
                sk[i]=line
            # Nada de victoria por desaparicion: todos los jefes confirman su muerte.
            if room.get('boss_room'):
                for i,line in enumerate(sk):
                    if '_LIMPIA}' in line:
                        if f'?!hastag{{tag={busy}}}' not in line: line+=f' ?!hastag{{tag={busy}}}'
                        if f'?hastag{{tag={key}.jefe.derrotado}}' not in line: line+=f' ?hastag{{tag={key}.jefe.derrotado}}'
                        sk[i]=line
        else:
            # Cada sala se habilita una sola vez por expedicion. No puede arrancar
            # por el radio de otro controlador ni volver a empezar al avanzar.
            data[S+'_INICIO']['Skills'].insert(0, f'removetag{{tag={key}.ready}} @self')
            idx = d['rooms'].index(room)
            if idx + 1 < len(d['rooms']):
                following = d['rooms'][idx+1]
                data[f'{prefix}_IR_{following["id"].upper()}']['Skills'].insert(0,
                    f'command{{c="execute at <caster.uuid> run tag @e[type=armor_stand,name=\'Control {following["name"]}\',distance=0..] add {key}.ready"}}')
            for n in range(1,len(room['oleadas'])+1):
                skill=data[S+('_INICIO' if n==1 else f'_OLA{n}')]['Skills']
                skill[:]=[s for s in skill if not s.startswith(('summon{','randomskill{')) and 'GRUPO' not in s
                          and not s.startswith('removetag{tag='+key+'.espera}')]
                if not room.get('boss_room'):
                    # La cola se arma sin demoras: tick no puede liberar espera entre
                    # la marca de la ola siguiente y la escritura de sus pendientes.
                    skill[:]=[s for s in skill if not s.startswith('delay ')]
                if room.get('boss_room'):
                    mob=room['oleadas'][0][0][0]
                    x,y,z=room.get('boss_spawn',room['centro'])
                    skill += [f'removetag{{tag={key}.jefe.derrotado}} @self',
                              cmd(p+'/arrival'),f'summon{{type={mob};amount=1;radius=0;onSurface=false}} @Location{{x={x};y={y};z={z}}}',
                              cmd(p+'/companions'),'delay 10',f'removetag{{tag={key}.espera}} @self']
                else:
                    if key=='bosque' and n in (2,3):
                        # Primero las plantas fijas: sus tags .wave ocupan plazas
                        # del mismo tope que usa la cola vanilla.
                        skill += [f'skill{{s=AST_PLANTAS_OLA{n}}} @self']
                    # La espera y la marca de pedida se ponen ACA (en el mismo momento): el tick del
                    # datapack no puede soltar la espera hasta que wave{n} cargue la cola nueva.
                    lock=[f'addtag{{tag={key}.espera}} @self',f'addtag{{tag={pedida}}} @self']
                    skill[:0]=[s for s in lock if s not in skill]
                    skill += [cmd(p+f'/wave{n}')]
            reset=data[S+'_RESET']['Skills']
            reset.insert(0,cmd(p+'/reset'))
            # Si se fueron y vuelven, la sala arranca de nuevo (antes quedaba trabada sin .ready).
            reset.append(f'addtag{{tag={key}.ready}} @self')
            if key=='cumbre' and not room.get('boss_room'):
                limpia=data[S+'_LIMPIA']['Skills']
                limpia[:]=[s for s in limpia if not s.startswith('removetag{')]
                # 02/12 (Kamikes): el paso al Yeti llevaba solo a los que estaban a 42 bloques del control; el que
                # quedaba atras en la plaza grande se quedaba solo. La copia es de la party: va todo el mundo.
                limpia[:]=[re.sub(r'@PlayersInRadius\{r=\d+\}','@PlayersInWorld',s) for s in limpia]
                limpia.append('command{c="execute at <caster.uuid> run tag @e[type=armor_stand,name=\'Control Trono del Yeti\',distance=..200] add cumbre.unlocked"} @self')
            if room.get('boss_room'):
                data[S+'_LIMPIA']['Conditions']=[f'hastag{{tag={key}.jefe.derrotado}} true',f'hastag{{tag={key}.fin}} false']
                # Ayudantes siguen contando para la limpieza. No retirarlos antes de ganar.
                boss_id=room['oleadas'][0][0][0]
                # Bloques de jefes se agregan en mob_yml, no aqui.
                reset.append(f'removetag{{tag={key}.jefe.derrotado}} @self')
            # Aplicar la orientacion elegida por el dueno en entradas y transiciones.
            targets=[r for r in d['rooms'] if r.get('yaw') is not None]
            for value in data.values():
                for i,line in enumerate(value.get('Skills',[])):
                    if 'minecraft:tp ' not in line: continue
                    for target in targets:
                        xyz=' '.join(map(str,target['llegada']))
                        line=line.replace(xyz+'"}',xyz+f' {target["yaw"]} 0'+'"}')
                    value['Skills'][i]=line
    if kind=='mobs':
        for suffix in ('cofre','guia'):
            npc=data.get(f'astral_{key}_{suffix}')
            if npc:
                npc.setdefault('Skills', []).extend(f'addtag{{tag=ad.{key}.end}} @self ~{event}' for event in ('onSpawn','onLoad'))
        # BetterModel 3.6.0: el flag vanilla de la base invisible no pinta
        # los ItemDisplay. glowbone actualiza los huesos del tracker.
        # Solo estas copias de mazmorra; no toca elites, mascotas ni estatuas.
        for mid, mob in data.items():
            if mob.get('Options', {}).get('Glowing') and '_control_' not in mid:
                mob.setdefault('Skills', []).append('glowbone{g=true;c=FFFFFF} @self ~onTimer:20')
        room=d['rooms'][-1]; boss_id=room['oleadas'][0][0][0]
        if boss_id in data:
            sk=data[boss_id]['Skills']
            if not any('jefe.derrotado' in s for s in sk):
                sk.append(f'command{{c="execute at <caster.uuid> run tag @e[type=armor_stand,distance=..160,name=\'Control {room["name"]}\'] add {key}.jefe.derrotado"}} @self ~onDeath')
            sk += [f'addtag{{tag={tag(d,room)}}} @self ~onSpawn']
            sk += [f'addtag{{tag={tag(d,room)}}} @self ~onLoad']
            if key=='forja':
                from mobs.jefes_combate import TAG_DURO
                sk += [f'skill{{s=TANDA2_FORJA_REFUERZO}} @self ~onTimer:{FORJA_REFUERZO_CADA} ?hastag{{tag={TAG_DURO}}}',
                       f'skill{{s=AST_FORJA_ERUPCION}} @PlayersInRadius{{r={room["r"]};sort=RANDOM;limit=2}} ~onTimer:{FORJA_ERUPCION_CADA} ?hastag{{tag={TAG_DURO}}}',
                       f'skill{{s=AST_FORJA_ERUPCION}} @PlayersInRadius{{r={room["r"]};sort=RANDOM;limit=2}} ~onTimer:{FORJA_ERUPCION_FURIA} '
                       f'?healthpercent{{p=<0.25}} ?hastag{{tag={TAG_DURO}}}']
            # Los ayudantes de fase tambien son vanilla y pertenecen a su sala.
            helper=cmd(path(d,room)+'/helpers')
            sk[:]=[re.sub(r'summon\{[^}]+\} @self',helper,s) if 'summon{' in s else s for s in sk]
            # Conservar fases, usando copias de mazmorra con ayudantes vanilla.
            sk[:]=[s.replace('skill{s=AST_FASE_',f'skill{{s=TANDA2_{key}_AST_FASE_') for s in sk]
            if room.get('boss_yaw') is not None:
                sk += [f'command{{c="execute as <caster.uuid> at @s run minecraft:tp @s ~ ~ ~ {room["boss_yaw"]} 0"}} @self ~onSpawn']
    else:
        from mobs import mythic
        source={'bosque':'chaman','tumba':'momia','cumbre':'yeti','forja':'golem_forja'}.get(key)
        helper=cmd(path(d,d['rooms'][-1])+'/helpers')
        if source:
            for name,value in yaml.safe_load(mythic.metaskills()).items():
                if name.startswith('AST_FASE_astral_'+source+'_'):
                    value=deepcopy(value)
                    value['Skills']=[re.sub(r'summon\{[^}]+\} @self',helper,s) for s in value['Skills']]
                    data[f'TANDA2_{key}_'+name]=value
        if key=='forja':
            # 30/11: el Golem llama 4 esqueletos wither de la sala si quedan 2 o menos cerca (tope ~6).
            p3=path(d,d['rooms'][-1])
            data['TANDA2_FORJA_REFUERZO']={'Cooldown':5,'Skills':[
                'sound{s=entity.wither_skeleton.ambient;v=2;p=0.6} @self',
                'command{c="execute as <caster.uuid> at @s store result score #ws ad.i if entity @e[type=wither_skeleton,distance=..64]"} @self',
                f'command{{c="execute as <caster.uuid> at @s if score #ws ad.i matches ..2 run function astral:{p3}/companions"}} @self']}
        if key=='mina':
            for name,value in data.items():
                if name.startswith('MINA_GUARDIAN_'):
                    value['Skills']=[re.sub(r'summon\{[^}]+\} @self',helper,s) for s in value['Skills']]
    return '# Generado por mobs/mazmorra.py + mobs/tanda2.py\n'+yaml.safe_dump(data,allow_unicode=True,sort_keys=False,width=10000)

def generate(files):
    from mobs.mazmorra import MINA
    from mobs.mazmorras_data import catalog
    ds=[configure(MINA)]+[d for d in catalog() if d['key']!='santuario']
    def fn(p,lines): files['data/astral/function/'+p+'.mcfunction']='\n'.join(lines)+'\n'
    fn('boss/chaman_ice', [
        f'execute positioned ~{x} ~-1 ~{z} if block ~ ~ ~ minecraft:water if block ~ ~1 ~ minecraft:air run setblock ~ ~ ~ minecraft:frosted_ice'
        for x in range(-3,4) for z in range(-3,4) if x*x+z*z <= 9])
    # Objetivos propios: no dependen de ejecutar comandos de instalacion manuales.
    load='data/astral/function/load.mcfunction'
    files.setdefault(load, '')
    files[load]+='\n'+ '\n'.join('scoreboard objectives add '+o+' dummy' for o in ('ad.party','ad.n','ad.i','ad.clock','ad.alive','ad.q','ad.qm','ad.w','ad.ped','ad.spawn','ad.point','astral.jefesduros'))+'\n'
    maintenance=[]
    for d in ds:
        key=d['key']
        fresh=[f'kill @e[tag=ad.{key}.end,distance=0..]']
        for room in d['rooms']:
            ctrl=f'@e[type=armor_stand,name={json.dumps("Control "+room["name"],ensure_ascii=False)},distance=0..]'
            fresh += [f'execute as {ctrl} at @s run function astral:{path(d,room)}/reset']
            fresh += [f'tag {ctrl} remove {key}.{room["id"]}.pedida']
            fresh += [f'tag {ctrl} remove {key}.{tagname}' for tagname in
                      ('on','fin','espera','jefe.derrotado','unlocked','ready',
                       *[f'ola{i}' for i in range(1,len(room['oleadas'])+1)])]
        first=d['rooms'][0]
        fresh += [f'tag @e[type=armor_stand,name={json.dumps("Control "+first["name"],ensure_ascii=False)},distance=0..] add {key}.ready']
        fn(f'tanda2/{key}/fresh',fresh)
        for r in d['rooms']:
            p=path(d,r); t=tag(d,r); store='astral:'+p; busy=f'{key}.{r["id"]}.busy'; pedida=f'{key}.{r["id"]}.pedida'
            # El nombre ya identifica los controles persistentes (tambien en la UI).
            # No necesita recrearlos ni cargar chunks de salas vacias.
            control=f'@e[type=armor_stand,name={json.dumps("Control "+r["name"],ensure_ascii=False)},tag={key}.on]'
            # Antes habia una linea `execute in <copia> as @e[...]` por copia, pero un @e sin distance
            # recorre TODOS los mundos: cada linea encontraba los controles de las 6 copias (84 recorridas
            # completas por segundo) y cada sala corria su tick una vez por linea. Optimizado 24/11:
            # una sola busqueda por sala y el mismo numero de ticks por controlador (comportamiento igual).
            from instancias import copias
            maintenance.append(f'execute as {control} at @s run function astral:{p}/tick_copias')
            fn(p+'/tick_copias',[f'function astral:{p}/tick']*(1 if key=='forja' else len(copias(d['world']))))
            cap=OLEADA_TOPE_FORJA if key=='forja' else OLEADA_TOPE_CUMBRE if key=='cumbre' else OLEADA_TOPE
            # distance=0.. limita al mundo del controlador: las 6 copias no se pisan.
            sel=f'@e[tag={t},distance=0..,nbt=!{{Health:0.0f}}]'
            wave_sel=f'@e[tag={t}.wave,distance=0..,nbt=!{{Health:0.0f}}]'
            fn(p+'/reset',[f'kill @e[tag={t},distance=0..]','scoreboard players set @s ad.q 0','scoreboard players set @s ad.qm 0',
                           'scoreboard players set @s ad.w 0','scoreboard players set @s ad.alive 0',
                           f'tag @s remove {busy}',f'tag @s remove {pedida}',f'scoreboard players set @s ad.clock 0'])
            fn(p+'/cleanup',[f'kill @e[tag={t},distance=0..]','scoreboard players set @s ad.q 0','scoreboard players set @s ad.qm 0'])
            def spawn(m,pt,suffix):
                x,y,z=pt; tags=[t,t+'.'+suffix,'ad.vanilla']
                nbt='Tags:'+json.dumps(tags)+',Glowing:1b,PersistenceRequired:1b'
                if m in ESQUELETOS_VARIANTES:
                    tags.append(f'ad.esq.{key}.{r["id"]}')
                    nbt='Tags:'+json.dumps(tags+['astral.seen'])+',NoAI:1b,Silent:1b,Invulnerable:1b,PersistenceRequired:1b,active_effects:[{id:"minecraft:invisibility",amplifier:0,duration:2147483647,show_particles:0b}]'
                if m=='ASTRAL_GOLEM':
                    tags.append(f'ad.golem.{key}.{r["id"]}')
                    nbt='Tags:'+json.dumps(tags+['astral.seen'])+',NoAI:1b,Silent:1b,Invulnerable:1b,PersistenceRequired:1b,active_effects:[{id:"minecraft:invisibility",amplifier:0,duration:2147483647,show_particles:0b}]'
                if m in ('ZOMBIE','HUSK'): nbt+=',IsBaby:0b'
                if m in ('PIGLIN_BRUTE','HOGLIN'): nbt+=',IsImmuneToZombification:1b'
                # Todos persiguen a los jugadores de la sala (pedido del dueno 13/11): rango de seguimiento 64.
                follow='{id:"minecraft:follow_range",base:64}'
                if m=='MAGMA_CUBE':
                    # Size 0 never splits; scale restores the large cube hitbox.
                    nbt+=',Size:0,Health:16f,attributes:[{id:"minecraft:max_health",base:16},{id:"minecraft:attack_damage",base:6},{id:"minecraft:scale",base:4},'+follow+']'
                else:
                    nbt+=',attributes:['+follow+']'
                if m in ('SKELETON','STRAY'): nbt+=',equipment:{mainhand:{id:"minecraft:bow",count:1}}'
                if m=='WITHER_SKELETON': nbt+=',equipment:{mainhand:{id:"minecraft:stone_sword",count:1}}'
                if m=='VINDICATOR': nbt+=',equipment:{mainhand:{id:"minecraft:iron_axe",count:1}}'
                lines=[f'summon minecraft:{('zombie' if m=='ASTRAL_GOLEM' else m.lower())} {x} {y} {z} {{{nbt}}}',
                       f'execute as @e[tag={t},tag=!astral.seen,distance=0..] at @s run function astral:mob/roll']
                if m=='ASTRAL_GOLEM': lines=lines[:1]  # Reserva: el mob final recibe la escala al convertirse.
                if key=='forja': lines += [f'effect give @e[tag={t},distance=0..] minecraft:fire_resistance infinite 0 true']
                if key=='cumbre' and not r.get('boss_room'):
                    lines += [f'effect give @e[tag={t},distance=0..] minecraft:speed infinite {CUMBRE_VELOCIDAD} true']
                # Validar otra vez en el mundo real: nunca invocar dentro de una
                # barrier o sin piso, aunque el servidor difiera de la copia local.
                from mobs.terreno import get
                choices=[pt]+[v for v in r['spawn_points'] if v!=pt]
                payload=p+f'/safe/{m.lower()}_{suffix}'
                lines[0]=lines[0].replace(f' {x} {y} {z} ', ' ~ ~ ~ ', 1)
                lines[0]='execute store success score @s ad.spawn run '+lines[0]
                fn(payload,lines)
                guards=[]
                if key=='cumbre' and not r.get('boss_room'):
                    # 28/11 (dueno): en la plaza grande los mobs aparecian lejos y se esquivaban. Primero se
                    # prueba un punto a CUMBRE_CERCA bloques de algun jugador (sin aparecer encima); si no hay, el de siempre.
                    lo,hi=CUMBRE_CERCA
                    for px,py,pz in choices:
                        floor=get(d['world'],px,py-1,pz)
                        guards.append(f'execute positioned {px} {py} {pz} if entity @a[distance={lo}..{hi},gamemode=!spectator] '
                                      f'unless entity @a[distance=..{lo-1},gamemode=!spectator] if block ~ ~-1 ~ {floor} '
                                      f'if block ~ ~ ~ #astral:spawn_air if block ~ ~1 ~ #astral:spawn_air '
                                      f'if block ~ ~2 ~ #astral:spawn_air run return run function astral:{payload}')
                if key=='forja' and not r.get('boss_room'):
                    # 30/11: salon enorme; con jefes duros aparecen a FORJA_CERCA bloques de algun jugador.
                    lo,hi=8,18
                    guards += ['execute unless score @s ad.point matches 0.. run scoreboard players set @s ad.point 0',
                               'scoreboard players operation #start ad.point = @s ad.point',
                               'scoreboard players add @s ad.point 1',
                               f'execute if score @s ad.point matches {len(choices)}.. run scoreboard players set @s ad.point 0']
                    for index,(px,py,pz) in enumerate(choices):
                        floor=get(d['world'],px,py-1,pz)
                        candidate=(f'execute positioned {px} {py} {pz} if entity @a[distance={lo}..{hi},gamemode=!spectator] '
                                      f'unless entity @a[distance=..{lo-0.001},gamemode=!spectator] '
                                      f'unless entity @e[tag={t},distance=..4.999] if block ~ ~-1 ~ {floor} '
                                      f'if block ~ ~ ~ #astral:spawn_air if block ~ ~1 ~ #astral:spawn_air '
                                      f'if block ~ ~2 ~ #astral:spawn_air run return run function astral:{payload}')
                        guards.append(f'execute if score #start ad.point matches ..{index} run '+candidate)
                    # Dar la vuelta al indice sin caer en puntos sin validar distancia/separacion.
                    for index,(px,py,pz) in enumerate(choices):
                        guards.append(guards[4+index].replace(f'if score #start ad.point matches ..{index}',
                                                            f'if score #start ad.point matches {index+1}..'))
                    return guards
                for px,py,pz in choices:
                    floor=get(d['world'],px,py-1,pz)
                    guards.append(f'execute positioned {px} {py} {pz} if block ~ ~-1 ~ {floor} '
                                  f'if block ~ ~ ~ #astral:spawn_air if block ~ ~1 ~ #astral:spawn_air '
                                  f'if block ~ ~2 ~ #astral:spawn_air run return run function astral:{payload}')
                return guards
            # Cada invocacion va en su propia funcion: los guardias de spawn seguro
            # usan `return`, que cortaria la lista entera tras el primer mob.
            def group(name,count,mob,tag_):
                calls=[]
                for i in range(count):
                    fn(p+f'/{name}/{i}',spawn(mob,r['spawn_points'][i%len(r['spawn_points'])],tag_))
                    calls.append(f'function astral:{p}/{name}/{i}')
                fn(p+'/'+name,calls)
            arrival='HUSK' if key=='tumba' else 'ZOMBIE'
            group('arrival',LLEGADA_MOBS,arrival,'arrival')
            if r.get('boss_room'):
                m,n=r['companions']
                group('companions',n,m,'companion')
                group('helpers',2,'HUSK' if key=='tumba' else 'SKELETON' if key=='mina' else 'ZOMBIE','companion')
            # Cola por indices en el controlador: ad.w = oleada, ad.q = proximo, ad.qm = total
            # (base + extra por jugadores). La extra repite la composicion base en orden.
            picks=[]
            for n,wave in enumerate(r['oleadas'],1):
                if r.get('boss_room'): continue
                base=[m for m,count,_ in wave for _ in range(count)]
                pick=['scoreboard players operation #i ad.i = @s ad.q',f'scoreboard players set #m ad.i {len(base)}',
                      'scoreboard players operation #i ad.i %= #m ad.i']
                for i,m in enumerate(base):
                    pts=r.get('golem_points',r['spawn_points']) if m=='RAVAGER' else r['spawn_points']
                    f=p+f'/w{n}/spawn{i}'
                    fn(f,spawn(m,pts[i%len(pts)],'wave'))
                    pick.append(f'execute if score #i ad.i matches {i} run return run function astral:{f}')
                fn(p+f'/w{n}/pick',pick)
                picks.append(f'execute if score @s ad.w matches {n} run function astral:{p}/w{n}/pick')
                # ceil(base * 40% * jugadores extra), repartido siguiendo la composicion base.
                lines=[f'tag @s add astral.enc.snapshot', f'tag @s add astral.enc.{t}',
                       f'tag @s add {key}.espera',f'tag @s add {busy}',
                       f'scoreboard players set @s ad.w {n}','scoreboard players set @s ad.q 0',
                       f'execute store result score @s ad.party run execute if entity @a[distance=..{r["r"]},gamemode=!spectator]',
                       'scoreboard players remove @s ad.party 2','scoreboard players set @s ad.n 0',
                       f'execute if score @s ad.party matches 1.. run scoreboard players operation @s ad.n = @s ad.party',
                       f'scoreboard players set #factor ad.n {len(base)*EXTRA_JUGADOR_PCT}',
                       'scoreboard players operation @s ad.n *= #factor ad.n',
                       'scoreboard players add @s ad.n 99','scoreboard players set #hundred ad.n 100',
                       'scoreboard players operation @s ad.n /= #hundred ad.n',
                       f'scoreboard players set @s ad.qm {len(base)}','scoreboard players operation @s ad.qm += @s ad.n',
                       'scoreboard players set @s ad.clock 0']
                from mazmods import wave_hook
                lines = wave_hook(lines)
                if n==1 and key!='forja': lines += [f'function astral:{p}/arrival']
                lines += [f'function astral:{p}/pop']*(2 if key=='forja' else cap)
                # Cola nueva cargada: recien ahora el tick puede soltar la espera.
                lines += [f'tag @s remove {pedida}']
                fn(p+f'/wave{n}',lines)
            # 30/11: Forja con jefes duros (astral.duro_ok en el control) llega a OLEADA_TOPE_FORJA_DURO vivos.
            topes=[f'execute if score @s ad.alive matches {cap}.. run return 0']
            if key=='forja' and not r.get('boss_room'):
                topes=[f'execute if score @s ad.alive matches 12.. run return 0']
            fn(p+'/pop',['execute unless score @s ad.q < @s ad.qm run return 0',
                         f'execute store result score @s ad.alive run execute if entity {wave_sel}',
                         *topes,
                         'scoreboard players set @s ad.spawn 0', *picks,
                         'execute if score @s ad.spawn matches 1 run scoreboard players add @s ad.q 1'])
            # Rescate (pedido del dueno 13/11): un mob de la sala metido dentro de bloques (tierra, roca,
            # obsidiana...) vuelve a un punto de aparicion validado de la sala.
            sx,sy,sz=r['spawn_points'][0]
            rescue=f'execute as @e[tag={t},distance=0..] at @s if block ~ ~0.9 ~ #astral:enterrado run tp @s {sx} {sy} {sz}'
            # Marca pedida pegada (bug 24/11 noche, Matute en el Bosque): MythicMobs aplica el addtag
            # de la marca DESPUES de que wave{n} ya la saco, y la sala queda trabada para siempre.
            # Si la oleada pedida ya esta cargada (ad.w = ultima ola{n}) durante ~3 s, se suelta.
            stale=[]
            if not r.get('boss_room'):
                n_olas=len(r['oleadas']); umbral=3*len(copias(d['world']))
                stale=['scoreboard players set #st ad.i 0',
                       *[f'execute if entity @s[tag={pedida},tag={key}.ola{n}'+(f',tag=!{key}.ola{n+1}' if n<n_olas else '')+
                         f'] if score @s ad.w matches {n} run scoreboard players set #st ad.i 1' for n in range(1,n_olas+1)],
                       'execute if score #st ad.i matches 1 run scoreboard players add @s ad.ped 1',
                       'execute if score #st ad.i matches 0 run scoreboard players set @s ad.ped 0',
                       f'execute if score @s ad.ped matches {umbral}.. run tag @s remove {pedida}',
                       f'execute if score @s ad.ped matches {umbral}.. run scoreboard players set @s ad.ped 0']
            # 02/12 (Kamikes): los golems de hielo/roca son ZOMBIE de MythicMobs y en dificil pueden llamar
            # refuerzos (zombis sin etiqueta). No contaban, y la sala pasaba al jefe con 1-2 vivos. Ahora se suman.
            adopt=[]
            if not r.get('boss_room'):
                boss_t=tag(d,d['rooms'][-1])
                # Los refuerzos son ZOMBIE comunes. BukkitValues descarta entidades de plugins
                # (MythicMobs/duenos); persistencia descarta mobs guardados del mapa. Las marcas
                # explicitas protegen tambien aliados durante spawn, antes de recibir sus datos.
                adopt=[f'execute unless entity @s[tag={key}.fin] as @e[type=minecraft:zombie,tag=!ad.vanilla,tag=!{t},'
                       f'tag=!{boss_t},tag=!astral.pet,tag=!astral.invocacion,tag=!astral.dueno,'
                       f'tag=!astral.mount_mode,tag=!santuario.adds,nbt=!{{BukkitValues:{{}}}},'
                       f'nbt=!{{PersistenceRequired:1b}},nbt=!{{Invulnerable:1b}},distance=..{r["r"]}] run tag @s add {t}']
            fn(p+'/tick',[f'execute unless entity @s[tag={key}.on] run return 0', rescue, *adopt, *stale,
                          'scoreboard players add @s ad.clock 20',
                          *[f'execute if score @s ad.clock matches {20 if key=="forja" else OLEADA_INTERVALO}.. run function astral:{p}/pop']*(1 if key=='forja' else OLEADA_TANDA_CUMBRE if key=='cumbre' else OLEADA_TANDA),
                          f'execute if score @s ad.clock matches {20 if key=="forja" else OLEADA_INTERVALO}.. run scoreboard players set @s ad.clock 0',
                          f'execute if score @s ad.q < @s ad.qm run tag @s add {key}.espera',
                          f'execute unless score @s ad.q < @s ad.qm unless entity @s[tag={pedida}] run tag @s remove {key}.espera',
                          f'tag @s remove {busy}',f'execute if entity {sel} run tag @s add {busy}',
                          f'execute if score @s ad.q < @s ad.qm run tag @s add {busy}',
                          f'execute if entity @s[tag={pedida}] run tag @s add {busy}'])

    fn('tanda2/tick',maintenance)
    files['data/astral/tags/block/spawn_air.json']=json.dumps({'values':['minecraft:air','minecraft:cave_air','minecraft:void_air']})+'\n'
    files['data/astral/tags/block/enterrado.json']=json.dumps({'values':[
        '#minecraft:dirt','#minecraft:base_stone_overworld','#minecraft:base_stone_nether','#minecraft:sand','#minecraft:logs',
        '#minecraft:stone_bricks','#minecraft:terracotta','#minecraft:nylium','minecraft:gravel','minecraft:cobblestone',
        'minecraft:mossy_cobblestone','minecraft:sandstone','minecraft:red_sandstone','minecraft:obsidian','minecraft:crying_obsidian',
        'minecraft:magma_block','minecraft:snow_block','minecraft:packed_ice','minecraft:blue_ice','minecraft:ice',
        'minecraft:nether_bricks','minecraft:polished_blackstone_bricks','minecraft:cobbled_deepslate','minecraft:deepslate_bricks',
        'minecraft:smooth_basalt','minecraft:polished_basalt','minecraft:clay','minecraft:calcite','minecraft:barrier']},indent=1)+'\n'
    files.setdefault('data/astral/function/loop/t20.mcfunction','')
    files['data/astral/function/loop/t20.mcfunction']+='function astral:tanda2/tick\n'
    from mobs.progreso_oleadas import generate as generate_progress
    generate_progress(files, ds)
