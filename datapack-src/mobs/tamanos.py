"""Caja estatica del modelo existente y atributos vanilla desde un mismo dato."""
from functools import lru_cache
import itertools
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
VANILLA={'SKELETON':(.6,1.99),'CREEPER':(.6,1.7),'FOX':(.6,.7),'CHICKEN':(.4,.7),'VEX':(.4,.8),'SPIDER':(1.4,.9),
         'ZOMBIE':(.6,1.95),'DROWNED':(.6,1.95),'PHANTOM':(.9,.5),'HUSK':(.6,1.95),'RAVAGER':(1.95,2.2),'IRON_GOLEM':(1.4,2.7),'EVOKER':(.6,1.95),
         # 23/11: aranas y cangrejo pasaron de SPIDER a ZOGLIN (la arana dibuja sus ojos rojos aunque este invisible).
         # Se deja el alto de la arana para que el modelo se vea igual; AstralTamanos ajusta la caja en el server.
         'ZOGLIN':(1.4,.9)}
# 28/11 (dueno): el Yeti de la Cumbre se veia de ~22 bloques (3,5 x s x escala) y con AstralTamanos su caja era de
# ~20 x 18: se le pegaba desde lejos. s=1.2 -> se ve de ~8 bloques y la caja queda de ~7 de alto y ~6 de ancho.
SPECIAL={'astral_yeti_cumbre':('astral_yeti',1.2),
         'astral_golem_forja_mazmorra':('astral_golem_forja',2.0)}  # como un ancestral (dueno 13/11)

def rotate(p, origin, angles):
    x,y,z=[p[i]-origin[i] for i in range(3)]
    for axis,a in enumerate(angles):
        s,c=math.sin(math.radians(a)),math.cos(math.radians(a))
        if axis==0: y,z=y*c-z*s,y*s+z*c
        elif axis==1: x,z=x*c+z*s,-x*s+z*c
        else: x,y=x*c-y*s,x*s+y*c
    return tuple(v+o for v,o in zip((x,y,z),origin))

@lru_cache(maxsize=None)
def bounds(model):
    d=json.loads(model_path(model).read_text(encoding='utf-8'))
    return bounds_data(d)


def model_path(model):
    path = ROOT/'build/models'/f'{model}.bbmodel'
    if path.exists(): return path
    # Estos golems se generan exclusivamente en la entrega privada; solo leemos
    # sus medidas. Nunca copiar sus modelos/texturas al build publico.
    from terceros import privado
    private = privado()/'build'
    if model in ('astral_golem_bosque','astral_golem_cristal','astral_golem_hielo'):
        return private/'entregas/correcciones-goblin-golems/models'/f'{model}.bbmodel'
    if model == 'astral_trainx': return private/'models'/f'{model}.bbmodel'
    return path


def bounds_data(d):
    elements={e['uuid']:e for e in d['elements'] if e.get('type','cube')=='cube'}
    groups={g['uuid']:g for g in d.get('groups',[])}
    points=[]
    def visit(node,parents):
        if isinstance(node,str):
            e=elements.get(node)
            if not e: return
            inflate=e.get('inflate',0)
            for corner in itertools.product(*[(e['from'][i]-inflate,e['to'][i]+inflate) for i in range(3)]):
                p=rotate(corner,e.get('origin',[0,0,0]),e.get('rotation',[0,0,0]))
                for g in reversed(parents): p=rotate(p,g.get('origin',[0,0,0]),g.get('rotation',[0,0,0]))
                points.append(p)
        else:
            g=groups.get(node['uuid'],node)
            for child in node.get('children',[]): visit(child,parents+[g])
    for node in d['outliner']: visit(node,[])
    return tuple((min(p[i] for p in points)/16,max(p[i] for p in points)/16) for i in range(3))

def dimensions(model,s):
    return tuple((hi-lo)*s for lo,hi in bounds(model))

def scale(model,s,entity):
    # Restaurar la formula anterior a d51e4de: BetterModel tambien recibe la
    # escala vanilla. Ensanchar esta caja agranda el modelo completo en juego.
    return round(min(16,dimensions(model,s)[1]/VANILLA[entity][1]),6)

def visible_height(model,s,entity):
    # BetterModel dibuja el modelo (ya por s) multiplicado tambien por la scale vanilla de la entidad.
    return dimensions(model,s)[1]*scale(model,s,entity)

def skills(model,s,entity,protect_sanctuary=True):
    sc=scale(model,s,entity)
    # El argumento dimension requiere que ambos mundos esten cargados. Un
    # predicado compara claves sin resolver mundos inexistentes (tambien Paper local).
    guard=('execute unless predicate astral:in_sanctuary run '
           if protect_sanctuary else '')
    return [f'command{{c="execute at <caster.uuid> run {guard}attribute <caster.uuid> minecraft:scale base set {sc}"}} @self',
            f'command{{c="execute at <caster.uuid> run {guard}attribute <caster.uuid> minecraft:step_height base set {max(.6,min(8,sc*.6)):.6f}"}} @self']

# 01/12 (dueno: Espantapajaros Infernal desarmado): AstralTamanos (FACTOR 0,9) cambiaba la escala a los 3 s de aparecer
# (3,48 -> 10,9) y BetterModel dejaba piezas quietas con el tamano viejo. Ahora el mob aparece YA con el tamano final del
# plugin: escala = 0,9 x visible / alto real de la entidad y model{s} compensado para verse igual. El plugin mide <2% de
# diferencia y no lo toca. Solo tipos que el plugin ajusta (Enemy/IronGolem); alto REAL de la caja (zoglin 1,4, no ,9).
ALTO_REAL={'SKELETON':1.99,'CREEPER':1.7,'VEX':.8,'SPIDER':.9,'ZOMBIE':1.95,'PHANTOM':.5,'HUSK':1.95,'RAVAGER':2.2,
           'IRON_GOLEM':2.7,'EVOKER':1.95,'ZOGLIN':1.4,'DROWNED':1.95}
FACTOR_PLUGIN=.9   # tamanos_runtime.FACTOR
EXCLUIR_PLUGIN=('astral_pet_','astral_npc_','astral_cofre_','astral_maquina_','astral_invocacion','astral_fx_',
                'astral_vendedor','astral_poses')   # tamanos_runtime.EXCLUIR

def preset(model,s,entity,initial_scale=None,height=None):
    """(escala de la entidad, s del modelo) finales de AstralTamanos, o None si el plugin no toca este mob."""
    if entity not in ALTO_REAL or model.startswith(EXCLUIR_PLUGIN): return None
    h=dimensions(model,1)[1] if height is None else height
    visible=h*s*(scale(model,s,entity) if initial_scale is None else initial_scale)
    n=max(.0625,min(16,FACTOR_PLUGIN*visible/ALTO_REAL[entity]))
    return round(n,6),round(visible/(h*n),6)

def preset_skills(model,s,entity,mundos_santuario=None,initial_scale=None,sanctuary_scale=None,height=None):
    """Atributos + model{} con el tamano final. En el Santuario (sin escala, el plugin no actua) queda el s de siempre."""
    if mundos_santuario is None:
        from mobs.mythic import MUNDOS_SANTUARIO
        mundos_santuario = MUNDOS_SANTUARIO
    p=preset(model,s,entity,initial_scale,height)
    if not p: return None
    n,s2=p
    guard='execute unless predicate astral:in_sanctuary run '
    w=','.join(dict.fromkeys(w for name in mundos_santuario
               for w in (name, 'world_minecraft_' + name.removeprefix('world_minecraft_'))))
    result = [f'command{{c="execute at <caster.uuid> run {guard}attribute <caster.uuid> minecraft:scale base set {n}";sync=true}} @self',
            f'command{{c="execute at <caster.uuid> run {guard}attribute <caster.uuid> minecraft:step_height base set {max(.6,min(8,n*.6)):.6f}";sync=true}} @self',
            f'model{{m={model};s={s2};sync=true}} @self ?!world{{w={w}}}',
            f'model{{m={model};s={s:g};sync=true}} @self ?world{{w={w}}}']
    if sanctuary_scale is not None:
        result.insert(2, f'command{{c="attribute <caster.uuid> minecraft:scale base set {sanctuary_scale}";sync=true}} @self ?world{{w={w}}}')
    return result


def spawn_skills(model,s,entity,initial_scale=1):
    """Misma secuencia en spawn/load, siempre atributos antes de crear el tracker.
    En lineas directas ~onSpawn/~onLoad, delay=1 en model{} garantiza que attribute minecraft:scale
    ya corrio antes de crear el tracker (igual que en los MetaSkill AST_MODEL_*)."""
    rows = preset_skills(model,s,entity,initial_scale=initial_scale)
    rows = [r.replace(';sync=true}', ';delay=1;sync=true}') if r.startswith('model{') else r for r in rows]
    return [f'{row} ~{event}' for event in ('onSpawn','onLoad') for row in rows]

def rows():
    from mobs.mythic import MOBS,ELITES,ANCESTRALES
    out=[]
    for mid,d in MOBS.items():
        if d['kind']=='montura' or mid == 'astral_goblin': continue
        s=2.0 if d['kind']=='jefe' else d.get('model_s',1.0)
        out.append((mid,mid,s,d['type']))
        if mid in ELITES: out.append((mid+'_elite',mid,1.35,d['type']))
        if mid in ANCESTRALES: out.append((mid+'_ancestral',mid,2.0,d['type']))
    out.extend((mid,model,s,MOBS[model]['type']) for mid,(model,s) in SPECIAL.items())
    out.append(('astral_mina_guardian','astral_coloso_musgoso',2.0,'IRON_GOLEM'))
    out.append(('astral_bosque_planta','astral_bosque_planta',1.0,'HUSK'))
    return out

def preview():
    from PIL import Image,ImageDraw,ImageFont
    data=rows(); unit=14; cellw=540; cols=4
    heights=[max(dimensions(m,s)[1] for _,m,s,_ in data[i:i+cols])*unit+125 for i in range(0,len(data),cols)]
    offsets=[65+sum(heights[:i]) for i in range(len(heights))]
    im=Image.new('RGB',(cols*cellw,math.ceil(sum(heights))+75),(19,24,35)); draw=ImageDraw.Draw(im)
    try: font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15)
    except OSError: font=ImageFont.load_default()
    draw.text((20,12),'AstralRPG - tamanos medidos de los modelos existentes (pose de reposo)',font=font,fill='#ffffff')
    draw.text((20,35),'Escala unica: 14 px = 1 bloque. Azul: modelo / naranja: caja vanilla. Blanco: jugador de 1,8 bloques.',font=font,fill='#99dce9')
    for i,(mid,model,s,entity) in enumerate(data):
        x=(i%cols)*cellw+10; bottom=offsets[i//cols]+heights[i//cols]-100
        w,h,_=dimensions(model,s); sc=scale(model,s,entity)
        draw.line((x,bottom,x+510,bottom),fill='#687386')
        draw.rectangle((x+12,bottom-1.8*unit,x+18,bottom-1.3*unit),fill='#ffffff')
        draw.rectangle((x+10,bottom-1.3*unit,x+20,bottom-.6*unit),fill='#ffffff')
        draw.rectangle((x+11,bottom-.6*unit,x+14,bottom),fill='#ffffff')
        draw.rectangle((x+16,bottom-.6*unit,x+19,bottom),fill='#ffffff')
        draw.text((x,bottom+4),'Jugador 1,8 b',font=font,fill='#ffffff')
        draw.rectangle((x+55,bottom-h*unit,x+55+w*unit,bottom),fill='#287494',outline='#6ed4ef',width=2)
        draw.rectangle((x+55,bottom-VANILLA[entity][1]*sc*unit,x+55+VANILLA[entity][0]*sc*unit,bottom),outline='#ffbf6b',width=2)
        draw.text((x,bottom+23),mid.removeprefix('astral_').replace('_',' '),font=font,fill='#ffffff')
        draw.text((x,bottom+43),f's={s:g} | alto {h:.2f} b | scale {sc:g}',font=font,fill='#99dce9')
        draw.text((x,bottom+62),f'Caja vanilla: alto {VANILLA[entity][1]*sc:.2f} b',font=font,fill='#ffbf6b')
    dest=ROOT/'build/previews/tamanos-jefes.png'; dest.parent.mkdir(parents=True,exist_ok=True); im.save(dest)

if __name__=='__main__': preview()
