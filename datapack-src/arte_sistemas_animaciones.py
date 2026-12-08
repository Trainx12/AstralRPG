# -*- coding: utf-8 -*-
"""Registro unificado de animaciones de la Expansion 12/2026, renderizador 3D por fotograma
y generador de documentacion (build/deploy/animaciones-expansion.md) + preview (build/previews/arte-animaciones.png).

Convenciones BetterModel / Blockbench (formato 'free'):
- 20 ticks = 1.0 segundo.
- Las rotaciones en animaciones son DELTAS sumados sobre la rotacion base del hueso en `groups`.
- `loop='loop'` para ciclos continuos (idle, walk, swim); `loop='once'` para ataques, hurt, spawn, enrage y death.
- Cada ataque documenta `tick_impacto` (y `ticks_impacto` si pega mas de una vez) para que Codex sincronice dano/particulas.
"""
import math
import os
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for _p in (str(HERE), str(HERE / 'mobs')):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from build_models import FACE_GEOM  # noqa: E402


# ==============================================================================
# CATALOGO DE METADATOS DE ANIMACIONES (duracion en ticks + tick de impacto)
# ==============================================================================
# Formato por mob -> {anim_name: dict(rol, impacto_s, impactos_s, desc)}
ANIM_INFO = {
    # ---------------- 4 JEFES DE CAZA (E4) ----------------
    'astral_rey_colmena': {
        'idle': dict(rol='ciclo', desc='Respiracion corporal, abdomen de panal pulsante, cabeza escaneando y queliceros alternos.'),
        'walk': dict(rol='ciclo', desc='Marcha aracnida pesada en 8 patas de 2 tramos, rebote corporal y contrapeso de abdomen.'),
        'attack': dict(rol='ataque', impacto_s=0.50, desc='Levanta patas delanteras y cuerpo (wind-up) y aplasta mordiendo con queliceros.'),
        'hurt': dict(rol='reaccion', desc='Retroceso brusco hacia atras, cabeza hundida y patas delanteras replegadas.'),
        'spawn': dict(rol='aparicion', desc='Emerge desde el suelo desplegando las 8 patas, se alza y chasquea mandibulas.'),
        'trepar': dict(rol='especial', impacto_s=0.80, desc='Se incorpora vertical en pose de trepar muro, patalea rapido subiendo y lanza lluvia desde arriba.'),
        'telarana': dict(rol='especial', impacto_s=0.65, desc='Agacha el cefalotorax, infla el abdomen de panal y lanza rafaga de telarana.'),
        'salto_colmena': dict(rol='especial', impacto_s=0.85, desc='Se agazapa comprimiendo patas, salta alto en arco y cae aplastando en area.'),
        'enjambre': dict(rol='especial', impacto_s=0.80, desc='Eleva e infla el abdomen temblando y se abre de golpe soltando crias.'),
        'enrage': dict(rol='fase2', impacto_s=0.75, desc='Fase 2: se agazapa temblando, se yergue agitando las 4 patas frontales y ruge abriendo queliceros.'),
        'death': dict(rol='muerte', desc='Se encoge en espasmo, curva las 8 patas hacia adentro y cae boca arriba.'),
    },
    'astral_lobo_eclipse': {
        'idle': dict(rol='ciclo', desc='Respiracion profunda del pecho, cabeza acechando, mandibula jadeante y cola ondeando.'),
        'walk': dict(rol='ciclo', desc='Trote lupino depredador con rebote de hombros, balanceo y cola fluida.'),
        'attack': dict(rol='ataque', impacto_s=0.45, desc='Se retrae sobre cuartos traseros abriendo fauces y se lanza en mordida con zarpazo.'),
        'hurt': dict(rol='reaccion', desc='Sacudida lateral hacia atras con gruñido breve y cola replegada.'),
        'spawn': dict(rol='aparicion', desc='Surge desde agazapado de sombra, sacude la melena y lanza un gruñido inicial.'),
        'aullido': dict(rol='especial', impacto_s=0.60, desc='Se sienta atras, eleva pecho y cabeza al cielo abriendo mandibula en aullido eclipse.'),
        'zarpazo_eclipse': dict(rol='especial', impacto_s=0.50, impactos_s=[0.50, 0.75], desc='Doble zarpazo cruzado: se para en dos patas, desgarra con izquierda (t10) y remata con derecha (t15).'),
        'embestida': dict(rol='especial', impacto_s=0.65, desc='Se agazapa como resorte, acelera en carrera baja y embiste con impacto frontal.'),
        'enrage': dict(rol='fase2', impacto_s=0.80, desc='Fase 2: tiembla agazapado, se alza rugiendo con garras abiertas y golpea el suelo.'),
        'death': dict(rol='muerte', desc='Tambalea hacia atras, ceden las patas delanteras y cae de costado con fauces abiertas.'),
    },
    'astral_senor_brasas': {
        'idle': dict(rol='ciclo', desc='Respiracion pesada de horno, nucleo de magma latiendo y puños colosales balanceando.'),
        'walk': dict(rol='ciclo', desc='Marcha sismica de golem con rebote fuerte, giro de torso y brazos pesados.'),
        'attack': dict(rol='ataque', impacto_s=0.50, desc='Carga el puño derecho girando el torso hacia atras y descarga un derechazo aplastante.'),
        'hurt': dict(rol='reaccion', desc='Retroceso macizo de roca con brazos abriendose brevemente por el golpe.'),
        'spawn': dict(rol='aparicion', desc='Erupciona saliendo desde abajo, se endereza y choca los puños incandescentes.'),
        'golpe_magma': dict(rol='especial', impacto_s=0.75, desc='Alza ambos puños sobre la cabeza (wind-up) y los estrella contra el suelo (t15, igual a SLAM_IMPACTO).'),
        'escudo_brasas': dict(rol='especial', impacto_s=0.40, impactos_s=[0.40, 1.00], desc='Cruza ambos brazos cubriendo el nucleo (escudo activo t8) y los abre en onda de fuego (t20).'),
        'lluvia_magma': dict(rol='especial', impacto_s=0.80, impactos_s=[0.80, 1.05], desc='Planta piernas, alza ambos brazos al cielo invocando meteoros volcanicos en dos pulsos.'),
        'enrage': dict(rol='fase2', impacto_s=0.80, desc='Fase 2: se encoge temblando, explota hacia arriba abriendo brazos en rugido volcanico.'),
        'death': dict(rol='muerte', desc='Tambalea hacia atras, cae de rodillas y se desploma de frente con peso.'),
    },
    'astral_coloso_vacio': {
        'idle': dict(rol='ciclo', desc='Levitacion sutil, cristal del pecho pulsando y 8 cubos runicos orbitando en contrafase.'),
        'walk': dict(rol='ciclo', desc='Paso pesado de obsidiana con balanceo y cubos flotantes acompañando la inercia.'),
        'attack': dict(rol='ataque', impacto_s=0.50, desc='Abre brazo derecho y cubos hacia atras y barre con golpe de vacio girando torso.'),
        'hurt': dict(rol='reaccion', desc='Retroceso seco; el cristal se contrae y los cubos se dispersan un instante.'),
        'spawn': dict(rol='aparicion', desc='Se materializa girando desde una singularidad diminuta mientras los cubos entran en orbita.'),
        'pulso_vacio': dict(rol='especial', impacto_s=0.75, desc='Absorbe energia juntando brazos y cubos; luego libera pulso de vacio con cristal a 1.85x y giro 720°.'),
        'clones_vacio': dict(rol='especial', impacto_s=0.70, desc='Eleva ambos brazos y los cubos sobre la cabeza canalizando la division de clones ilusorios.'),
        'teletransporte': dict(rol='especial', impacto_s=0.55, desc='Gira comprimiendose en una grieta fina hasta desaparecer (TP en t11) y reaparece expandiendose.'),
        'enrage': dict(rol='fase2', impacto_s=0.80, desc='Fase 2: se eleva con cristal a 1.9x, abre brazos y los cubos orbitan ultra-rapido (1080°).'),
        'death': dict(rol='muerte', desc='El cristal colapsa, los cubos pierden levitacion cayendo al suelo y el cuerpo se desploma atras.'),
    },

    # ---------------- JEFE DE MEMORIA (E10) ----------------
    'astral_eco_primer_guardian': {
        'idle': dict(rol='ciclo', desc='Flotacion espectral, nucleo dorado/cian pulsando y arco de 5 cubos orbitando sobre el casco.'),
        'walk': dict(rol='ciclo', desc='Avance firme ligeramente inclinado con espada en guardia y halo oscilando.'),
        'attack': dict(rol='ataque', impacto_s=0.50, desc='Tajo vertical de espada dorada/cian con preparacion de hombro y paso adelante.'),
        'hurt': dict(rol='reaccion', desc='Retroceso etereo; el halo se desestabiliza brevemente y el nucleo parpadea.'),
        'spawn': dict(rol='aparicion', desc='Desciende levitando desde arriba mientras el halo de cubos se ensambla girando y la espada baja a guardia.'),
        'eco_astral': dict(rol='especial', impacto_s=0.75, desc='Se eleva cargando palma izquierda y espada; el halo gira 720° y libera onda de memoria astral.'),
        'tajo': dict(rol='especial', impacto_s=0.55, desc='Gran tajo horizontal amplio con giro completo de torso y estela de espada cian.'),
        'death': dict(rol='muerte', desc='Cae de rodillas, el arco de cubos se apaga cayendo y el guardian se desploma hacia adelante.'),
    },

    # ---------------- NPC LOBBY (E4) ----------------
    'astral_npc_maestra_gremio': {
        'idle': dict(rol='ciclo', desc='Respiracion natural, mirada amable mirando alrededor y pergamino firme en mano derecha.'),
        'saludo': dict(rol='interaccion', desc='Levanta el brazo izquierdo hacia afuera saludando con dos vaivenes y cabeza inclinada.'),
        'hablar': dict(rol='interaccion', desc='Adelanta el pergamino sellado gesticulando al explicar un contrato, asiente dos veces y gesticula con mano izquierda.'),
    },

    # ---------------- LEVIATAN ASTRAL (E5 LEGENDARIO) ----------------
    'astral_leviatan_astral': {
        'idle': dict(rol='ciclo', desc='Ondulacion majestuosa en S por los 5 segmentos cosmicos, respiracion y mandibula sutil.'),
        'walk': dict(rol='ciclo', desc='Desplazamiento serpentino propagando ondas de cabeza a cola (alias terrestre de swim).'),
        'swim': dict(rol='ciclo', desc='Nado serpentino potente con ondas progresivas en los 5 segmentos y cabeza estabilizada.'),
        'attack': dict(rol='ataque', impacto_s=0.50, desc='Repliega el cuello en S abriendo fauces y lanza mordida rapida hacia adelante.'),
        'hurt': dict(rol='reaccion', desc='Sacudida brusca de cabeza hacia un costado propagando onda de retroceso por el lomo.'),
        'spawn': dict(rol='aparicion', desc='Emerge del abismo elevandose arqueado, despliega toda la cola y ruge abriendo las fauces.'),
        'rugido_astral': dict(rol='especial', impacto_s=0.60, desc='Se alza arqueando cabeza y cuello atras y suelta un rugido cosmico con mandibula a 58°.'),
        'mordida': dict(rol='especial', impacto_s=0.55, desc='Mordida abisal pesada: se enrosca atras con mandibula a 62°, embiste profundo y cierra sacudiendo.'),
        'coletazo': dict(rol='especial', impacto_s=0.65, desc='Enrolla los 5 segmentos de la cola a un costado y azota en barrido amplio de 180°.'),
        'torbellino': dict(rol='especial', impacto_s=0.70, desc='Se enrosca en anillo cosmico y gira 720° en remolino ascendente antes de desplegarse.'),
        'enrage': dict(rol='fase2', impacto_s=0.80, desc='Fase 2: se hunde y estalla hacia arriba en espiral draconica rugiendo con cola agitada.'),
        'death': dict(rol='muerte', desc='Se arquea en convulsion final, gira boca arriba y se hunde relajando los segmentos.'),
    },

    # ---------------- 10 CRIATURAS MARINAS (E5) ----------------
    'astral_calamar_abisal': {
        'idle': dict(rol='ciclo', desc='Flotacion bioluminiscente con 8 tentaculos ondulando desfasados.'),
        'walk': dict(rol='ciclo', desc='Propulsion de manto con barrido ritmico de los 8 tentaculos.'),
        'swim': dict(rol='ciclo', desc='Nado a chorro con inclinacion de manto y ondulacion amplia de tentaculos.'),
        'attack': dict(rol='ataque', impacto_s=0.50, desc='Contrae manto atras abriendo tentaculos y embiste cerrandolos sobre la presa.'),
        'hurt': dict(rol='reaccion', desc='Contrae el manto en sacudida corta abriendo los tentaculos en abanico.'),
        'spawn': dict(rol='aparicion', desc='Asciende girando suavemente desde lo profundo desplegando los 8 tentaculos.'),
        'tinta': dict(rol='especial', impacto_s=0.55, desc='Infla el manto abriendo tentaculos y se propulsa atras expulsando nube de tinta abisal.'),
        'death': dict(rol='muerte', desc='Gira boca arriba con tentaculos flojos y se hunde.'),
    },
    'astral_anguila_electrica': {
        'idle': dict(rol='ciclo', desc='Flotacion sinuosa suave a lo largo de sus 5 segmentos electricos.'),
        'walk': dict(rol='ciclo', desc='Serpenteo agil de 5 segmentos con cabeza estabilizada.'),
        'swim': dict(rol='ciclo', desc='Nado rapido en S con ondulacion creciente hacia la cola.'),
        'attack': dict(rol='ataque', impacto_s=0.45, desc='Se repliega en S y dispara mordida electrica hacia adelante.'),
        'hurt': dict(rol='reaccion', desc='Latigazo nervioso hacia un costado recorriendo los segmentos.'),
        'spawn': dict(rol='aparicion', desc='Brota serpenteando desde abajo con arco electrico y cabeza alzada.'),
        'descarga': dict(rol='especial', impacto_s=0.60, desc='Se enrolla cargando voltaje y estalla en vibracion electrica rapida estirando el cuerpo.'),
        'death': dict(rol='muerte', desc='Se voltea boca arriba quedando rigida tras una ultima sacudida.'),
    },
    'astral_cangrejo_acorazado': {
        'idle': dict(rol='ciclo', desc='Respiracion baja con las dos pinzas blindadas en guardia alterna.'),
        'walk': dict(rol='ciclo', desc='Marcha acorazada de 6 patas en 2 fases con rebote de caparazon.'),
        'swim': dict(rol='ciclo', desc='Avance submarino rapido impulsando patas y pinzas.'),
        'attack': dict(rol='ataque', impacto_s=0.50, desc='Alza ambas pinzas en tijera y cierra golpeando hacia adelante.'),
        'hurt': dict(rol='reaccion', desc='Se repliega bajo el caparazon cubriendose con las pinzas.'),
        'spawn': dict(rol='aparicion', desc='Emerge de la arena sacudiendo el caparazon y chasqueando ambas pinzas en alto.'),
        'pinza': dict(rol='especial', impacto_s=0.55, desc='Alza el caparazon y ambas pinzas bien arriba y las estrella aplastando contra el piso.'),
        'death': dict(rol='muerte', desc='Se voltea boca arriba agitando brevemente las patas.'),
    },
    'astral_serpiente_marina': {
        'idle': dict(rol='ciclo', desc='Cuello draconico alzado balanceando mientras la cola en S ondula.'),
        'walk': dict(rol='ciclo', desc='Deslizamiento serpentino con cuello equilibrado.'),
        'swim': dict(rol='ciclo', desc='Nado en S rapido de los 4 segmentos traseros.'),
        'attack': dict(rol='ataque', impacto_s=0.50, desc='Arquea el cuello hacia atras y lanza estocada con la cabeza.'),
        'hurt': dict(rol='reaccion', desc='Retrae cuello y cabeza en reflejo rapido hacia atras.'),
        'spawn': dict(rol='aparicion', desc='Sube desenroscando el cuello y despliega aletas en pose amenazante.'),
        'enroscar': dict(rol='especial', impacto_s=0.70, desc='Enrosca los 4 segmentos en espiral tensa girando y descarga golpe constrictor.'),
        'death': dict(rol='muerte', desc='El cuello se desploma y el cuerpo cae de costado.'),
    },
    'astral_medusa_tormenta': {
        'idle': dict(rol='ciclo', desc='Pulso suave de la campana translucida con 8 tentaculos de rayo flotando.'),
        'walk': dict(rol='ciclo', desc='Impulso ritmico de campana con arrastre electrico de rayos.'),
        'swim': dict(rol='ciclo', desc='Propulsion pulsante amplia de campana y latigueo de los 8 rayos.'),
        'attack': dict(rol='ataque', impacto_s=0.50, desc='Comprime campana y dispara los 8 rayos hacia adelante en latigazo.'),
        'hurt': dict(rol='reaccion', desc='Contrae la campana en sacudida electrica corta.'),
        'spawn': dict(rol='aparicion', desc='Desciende chispeando desde arriba abriendo campana y rayos.'),
        'pulso': dict(rol='especial', impacto_s=0.60, desc='Aplasta la campana absorbiendo rayos y estalla en anillo electrico expandiendo los 8 tentaculos.'),
        'death': dict(rol='muerte', desc='La campana se desinfla y cae disipandose hacia abajo.'),
    },
    'astral_ahogado_ancestral': {
        'idle': dict(rol='ciclo', desc='Respiracion pesada con tridente en guardia y cabeza escaneando.'),
        'walk': dict(rol='ciclo', desc='Marcha de guerrero marino con piernas alternas y tridente en alto.'),
        'swim': dict(rol='ciclo', desc='Avance submarino inclinado impulsando piernas y brazo libre.'),
        'attack': dict(rol='ataque', impacto_s=0.50, desc='Alza el tridente hacia atras girando el torso y estoca con peso hacia adelante.'),
        'hurt': dict(rol='reaccion', desc='Tambalea hacia atras protegiendose con el brazo izquierdo.'),
        'spawn': dict(rol='aparicion', desc='Emerge de las profundidades clavando el tridente y alzando la corona de coral.'),
        'tridente': dict(rol='especial', impacto_s=0.55, desc='Pose de lanzamiento: gira el cuerpo atras apuntando con mano libre y arroja/estoca el tridente.'),
        'death': dict(rol='muerte', desc='Suelta la postura, cae de lado con el tridente extendido.'),
    },
    'astral_tiburon_astral': {
        'idle': dict(rol='ciclo', desc='Planeo depredador suave con movimiento continuo de cola en 2 tramos.'),
        'walk': dict(rol='ciclo', desc='Deslizamiento rapido con batido firme de aleta caudal.'),
        'swim': dict(rol='ciclo', desc='Nado hidrodinamico potente con balanceo de cuerpo y latigueo caudal.'),
        'attack': dict(rol='ataque', impacto_s=0.45, desc='Toma impulso con la cola, abre mandibula dentada y muerde embistiendo.'),
        'hurt': dict(rol='reaccion', desc='Vira bruscamente de costado agitando la cola en reflejo.'),
        'spawn': dict(rol='aparicion', desc='Irrupcion ascendente en arco desde abajo abriendo las fauces.'),
        'mordida': dict(rol='especial', impacto_s=0.50, desc='Acelera con latigazo caudal, abre fauces a 52° y muerde sacudiendo lateralmente la presa.'),
        'death': dict(rol='muerte', desc='Se voltea panza arriba con la mandibula floja.'),
    },
    'astral_salamandra_magma': {
        'idle': dict(rol='ciclo', desc='Respiracion calida del vientre de magma con cola en S lenta.'),
        'walk': dict(rol='ciclo', desc='Paso de lagarto volcanico de 4 patas con meneo de cuerpo y cola.'),
        'swim': dict(rol='ciclo', desc='Nado en lava con patas replegadas y batido rapido de cola flameante.'),
        'attack': dict(rol='ataque', impacto_s=0.45, desc='Se impulsa hacia atras y lanza cabezazo ardiente hacia adelante.'),
        'hurt': dict(rol='reaccion', desc='Se encoge siseando con cabeza atras y cola azotando.'),
        'spawn': dict(rol='aparicion', desc='Salta emergiendo de la lava aterrizando agazapada con branquias encendidas.'),
        'fuego': dict(rol='especial', impacto_s=0.60, desc='Infla el pecho inhalando fuego con cabeza atras y exhala chorro volcanico hacia adelante.'),
        'death': dict(rol='muerte', desc='Cae de espaldas con las patas encogidas.'),
    },
    'astral_golem_magma_marino': {
        'idle': dict(rol='ciclo', desc='Respiracion pesada de prismarina con nucleo de lava y brazos macizos.'),
        'walk': dict(rol='ciclo', desc='Marcha pesada de golem submarino con rebote corporal y brazos alternos.'),
        'swim': dict(rol='ciclo', desc='Avance pesado empujando el agua con brazadas amplias.'),
        'attack': dict(rol='ataque', impacto_s=0.50, desc='Carga el puño derecho atras y golpea girando el torso de prismarina.'),
        'hurt': dict(rol='reaccion', desc='Retroceso rigido de piedra con cabeza echada atras.'),
        'spawn': dict(rol='aparicion', desc='Se alza pesadamente desde el fondo marino sacudiendo los hombros de coral.'),
        'golpe': dict(rol='especial', impacto_s=0.75, desc='Alza ambos puños de lava sobre la cabeza y los estrella contra el suelo (t15).'),
        'death': dict(rol='muerte', desc='Se inclina lentamente y cae de frente con impacto sordo.'),
    },
    'astral_tentaculo_errante': {
        'idle': dict(rol='ciclo', desc='Ondulacion hipnotica en S de los 4 tramos con punta señuelo balanceando.'),
        'walk': dict(rol='ciclo', desc='Desplazamiento sinuoso con base girando y tallo ondulando.'),
        'swim': dict(rol='ciclo', desc='Ondulacion marina amplia propagada de seg1 a la punta.'),
        'attack': dict(rol='ataque', impacto_s=0.50, desc='Se arquea atras abriendo el ojo abisal y golpea de frente con la punta.'),
        'hurt': dict(rol='reaccion', desc='Se encoge en espiral rapida hacia atras protegiendo el ojo.'),
        'spawn': dict(rol='aparicion', desc='Brota verticalmente desde el piso desenrollando los 4 tramos hacia el cielo.'),
        'latigo': dict(rol='especial', impacto_s=0.55, desc='Enrolla todo el tallo hacia atras como un latigo y descarga chasquido secuencial al frente.'),
        'death': dict(rol='muerte', desc='Se desploma flacido hacia adelante colapsando el tallo.'),
    },
}


def anim_metadata_for_model(m):
    """Devuelve lista detallada de animaciones del modelo (duracion en s y ticks + tick de impacto)."""
    info_map = ANIM_INFO.get(m.name, {})
    out = []
    for aname, (length, loop, _chans) in m.anims.items():
        ticks = round(length * 20)
        meta = info_map.get(aname, {})
        imp_s = meta.get('impacto_s')
        imps_s = meta.get('impactos_s')
        entry = {
            'nombre': aname,
            'loop': loop,
            'duracion_s': round(length, 3),
            'duracion_ticks': ticks,
            'rol': meta.get('rol', 'ciclo' if loop == 'loop' else 'accion'),
            'tick_impacto': round(imp_s * 20) if imp_s is not None else None,
            'descripcion': meta.get('desc', ''),
        }
        if imps_s:
            entry['ticks_impacto'] = [round(v * 20) for v in imps_s]
        out.append(entry)
    return out


# ==============================================================================
# EVALUADOR DE CANALES (Molang + Keyframes Catmull-Rom) Y RENDER 3D POSADO
# ==============================================================================
def _eval_expr(val, t):
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip()
    try:
        return float(s)
    except ValueError:
        pass
    expr = s.replace('q.anim_time', str(float(t)))
    expr = re.sub(r'math\.sin\s*\(', '_sind(', expr)
    expr = re.sub(r'math\.cos\s*\(', '_cosd(', expr)
    env = {
        '__builtins__': {},
        '_sind': lambda deg: math.sin(math.radians(deg)),
        '_cosd': lambda deg: math.cos(math.radians(deg)),
    }
    return float(eval(expr, env, {}))


def _eval_vec(val, t, default=(0.0, 0.0, 0.0)):
    if val is None:
        return default
    if isinstance(val, list):
        if not val:
            return default
        if t <= val[0][0]:
            return tuple(_eval_expr(c, t) for c in val[0][1])
        if t >= val[-1][0]:
            return tuple(_eval_expr(c, t) for c in val[-1][1])
        for i in range(len(val) - 1):
            t0, v0 = val[i]
            t1, v1 = val[i + 1]
            if t0 <= t <= t1:
                u = (t - t0) / max(1e-6, (t1 - t0))
                # Suavizado cubico (smoothstep) aproximando catmullrom sin overshoot extremo
                u2 = u * u * (3.0 - 2.0 * u)
                p0 = [_eval_expr(c, t) for c in v0]
                p1 = [_eval_expr(c, t) for c in v1]
                return tuple(p0[k] + (p1[k] - p0[k]) * u2 for k in range(3))
    return tuple(_eval_expr(c, t) for c in val)


def _eval_pose(model, anim_name, t):
    """Devuelve {bone: (rot_xyz, pos_xyz, scale_xyz)} evaluado en tiempo t (segundos)."""
    if anim_name not in model.anims:
        return {}
    _length, _loop, chans = model.anims[anim_name]
    pose = {}
    for bone, ch in chans.items():
        rot = _eval_vec(ch.get('rotation'), t, (0.0, 0.0, 0.0))
        pos = _eval_vec(ch.get('position'), t, (0.0, 0.0, 0.0))
        scl = _eval_vec(ch.get('scale'), t, (1.0, 1.0, 1.0))
        pose[bone] = (rot, pos, scl)
    return pose


def preview3d_pose(model, img, anim_name=None, t=0.0, yaw=34, pitch=20, scale=4,
                   background=(24, 26, 36, 255), bounds_override=None):
    """Renderiza el modelo 3D en un fotograma exacto `t` de la animacion `anim_name`."""
    data = model.export()[0]
    pose = _eval_pose(model, anim_name, t) if anim_name else {}
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))

    def eul(p, org, r):
        x, y, z = p[0] - org[0], p[1] - org[1], p[2] - org[2]
        if r[0]:
            c, s = math.cos(math.radians(r[0])), math.sin(math.radians(r[0]))
            y, z = y * c - z * s, y * s + z * c
        if r[1]:
            c, s = math.cos(math.radians(r[1])), math.sin(math.radians(r[1]))
            x, z = x * c + z * s, -x * s + z * c
        if r[2]:
            c, s = math.cos(math.radians(r[2])), math.sin(math.radians(r[2]))
            x, y = x * c - y * s, x * s + y * c
        return x + org[0], y + org[1], z + org[2]

    def chain(bone, p):
        while bone:
            info = model.bones[bone]
            org = info['origin']
            arot, apos, ascl = pose.get(bone, ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (1.0, 1.0, 1.0)))
            # Escala alrededor del origen del hueso
            if ascl != (1.0, 1.0, 1.0):
                p = (org[0] + (p[0] - org[0]) * ascl[0],
                     org[1] + (p[1] - org[1]) * ascl[1],
                     org[2] + (p[2] - org[2]) * ascl[2])
            # Rotacion total = base + delta de animacion
            br = info['rotation']
            rtot = (br[0] + arot[0], br[1] + arot[1], br[2] + arot[2])
            if any(rtot):
                p = eul(p, org, rtot)
            # Traslacion animada del hueso
            if any(apos):
                p = (p[0] + apos[0], p[1] + apos[1], p[2] + apos[2])
            bone = info['parent']
        return p

    def cam(p):
        x, y, z = p
        x, z = x * cy - z * sy, x * sy + z * cy
        y, z = y * cp + z * sp, -y * sp + z * cp
        return x, y, z

    faces = []
    for i, e in enumerate(data['elements']):
        if e.get('name') == 'astral_hitbox':
            continue
        a, b = e['from'], e['to']
        bone = model.cubes[i]['bone']
        er = e.get('rotation')

        def T(p, bone=bone, er=er, org=e['origin']):
            if er and any(er):
                p = eul(p, org, er)
            return cam(chain(bone, p))

        for face, (corner, du, dv, nrm) in FACE_GEOM.items():
            lu = abs(sum((b[k] - a[k]) * du[k] for k in range(3)))
            lv = abs(sum((b[k] - a[k]) * dv[k] for k in range(3)))
            if lu <= 0 or lv <= 0:
                continue
            o = corner(a, b)
            O = T(o)
            U = [q - w for q, w in zip(T(tuple(o[k] + du[k] * lu for k in range(3))), O)]
            V = [q - w for q, w in zip(T(tuple(o[k] + dv[k] * lv for k in range(3))), O)]
            # Normal desde producto cruz U x V (robusto incluso con escalas no uniformes)
            nx = U[1] * V[2] - U[2] * V[1]
            ny = U[2] * V[0] - U[0] * V[2]
            nz = U[0] * V[1] - U[1] * V[0]
            # Usar orientacion original de normal tambien
            N = [q - w for q, w in zip(T(tuple(o[k] + nrm[k] for k in range(3))), O)]
            if N[2] >= 0 and (nx * nx + ny * ny + nz * nz) >= 0:
                continue
            faces.append((O, U, V, e['faces'][face]['uv']))

    if not faces:
        return Image.new('RGBA', (64, 64), background)
    xs_all = [p[0] + du for (O, U, V, _) in faces for p in (O,) for du in (0, U[0], V[0], U[0] + V[0])]
    ys_all = [p[1] + dv for (O, U, V, _) in faces for p in (O,) for dv in (0, U[1], V[1], U[1] + V[1])]
    if bounds_override:
        minx, maxx, miny, maxy = bounds_override
    else:
        minx, maxx, miny, maxy = min(xs_all), max(xs_all), min(ys_all), max(ys_all)
    W = max(8, int((maxx - minx) * scale) + 10)
    H = max(8, int((maxy - miny) * scale) + 10)
    zbuf = [[1e9] * W for _ in range(H)]
    out = Image.new('RGBA', (W, H), background)
    px = out.load()
    tex = img.load()
    for (O, U, V, uv) in faces:
        u0, v0, u1, v1 = uv
        tw, th = u1 - u0, v1 - v0
        ox, oy = (O[0] - minx) * scale + 5, (maxy - O[1]) * scale + 5
        ux, uy = U[0] * scale, -U[1] * scale
        vx, vy = V[0] * scale, -V[1] * scale
        det = ux * vy - uy * vx
        if abs(det) < 1e-6:
            continue
        xs = [ox, ox + ux, ox + vx, ox + ux + vx]
        ys = [oy, oy + uy, oy + vy, oy + uy + vy]
        for Y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
            for X in range(max(0, int(min(xs))), min(W, int(max(xs)) + 1)):
                dx, dy = X + 0.5 - ox, Y + 0.5 - oy
                s = (dx * vy - dy * vx) / det
                tt = (ux * dy - uy * dx) / det
                if not (0 <= s < 1 and 0 <= tt < 1):
                    continue
                d = O[2] + s * U[2] + tt * V[2]
                if d >= zbuf[Y][X]:
                    continue
                c = tex[min(u1 - 1, max(u0, int(u0 + s * tw))), min(v1 - 1, max(v0, int(v0 + tt * th)))]
                if c[3] == 0:
                    continue
                zbuf[Y][X] = d
                px[X, Y] = c
    o2 = out.copy()
    p2 = o2.load()
    for Y in range(1, H - 1):
        for X in range(1, W - 1):
            z = zbuf[Y][X]
            if z >= 1e9:
                continue
            for (nx, ny) in ((X + 1, Y), (X - 1, Y), (X, Y + 1), (X, Y - 1)):
                if zbuf[ny][nx] - z > 2.5:
                    c = p2[X, Y]
                    p2[X, Y] = (int(c[0] * 0.55), int(c[1] * 0.55), int(c[2] * 0.55), 255)
                    break
    return o2


def _font(size=16):
    for p in ('C:/Windows/Fonts/segoeuib.ttf', 'C:/Windows/Fonts/arialbd.ttf', 'C:/Windows/Fonts/arial.ttf'):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                pass
    return ImageFont.load_default()


def _fit(im, box_w, box_h, bg=(22, 24, 34, 255)):
    out = Image.new('RGBA', (box_w, box_h), bg)
    r = min((box_w - 10) / max(1, im.width), (box_h - 10) / max(1, im.height))
    nw, nh = max(1, int(im.width * r)), max(1, int(im.height * r))
    res = im.resize((nw, nh), Image.Resampling.NEAREST if r >= 1 else Image.Resampling.LANCZOS)
    out.alpha_composite(res, ((box_w - nw) // 2, (box_h - nh) // 2))
    return out


# ==============================================================================
# PREVIEW: build/previews/arte-animaciones.png (cuadros clave de ataques de jefes)
# ==============================================================================
def build_anim_preview(out_path=ROOT / 'build' / 'previews' / 'arte-animaciones.png'):
    """Hoja visual con 4 cuadros clave (inicio, wind-up, IMPACTO, recuperacion) por ataque especial de los jefes."""
    import arte_sistemas_mobs as m_boss
    import arte_sistemas_marinos as m_sea

    boss_rows = [
        # (constructor, titulo, yaw, pitch, scale, [(anim_name, [(t, label, is_impact), ...]), ...])
        (m_boss.rey_colmena, 'REY DE LA COLMENA (E4)', 36, 20, 2, [
            ('trepar', [(0.0, 'Inicio', False), (0.40, 'Trepa', False), (0.80, 'IMPACTO t16', True), (1.15, 'Cae', False)]),
            ('telarana', [(0.0, 'Inicio', False), (0.35, 'Carga', False), (0.65, 'IMPACTO t13', True), (1.00, 'Vuelve', False)]),
            ('salto_colmena', [(0.0, 'Inicio', False), (0.35, 'Agazapa', False), (0.62, 'Salto', False), (0.85, 'IMPACTO t17', True)]),
            ('enjambre', [(0.0, 'Inicio', False), (0.45, 'Infla', False), (0.80, 'IMPACTO t16', True), (1.20, 'Cierra', False)]),
            ('enrage', [(0.0, 'Inicio', False), (0.35, 'Tiembla', False), (0.75, 'FURIA t15', True), (1.25, 'Golpea', False)]),
        ]),
        (m_boss.lobo_eclipse, 'LOBO ECLIPSE (E4)', 42, 16, 2, [
            ('aullido', [(0.0, 'Inicio', False), (0.30, 'Alza', False), (0.60, 'IMPACTO t12', True), (1.15, 'Sostiene', False)]),
            ('zarpazo_eclipse', [(0.0, 'Inicio', False), (0.28, 'Wind-up', False), (0.50, 'ZARPA 1 t10', True), (0.75, 'ZARPA 2 t15', True)]),
            ('embestida', [(0.0, 'Inicio', False), (0.22, 'Resorte', False), (0.45, 'Carrera', False), (0.65, 'IMPACTO t13', True)]),
            ('enrage', [(0.0, 'Inicio', False), (0.35, 'Agazapa', False), (0.80, 'FURIA t16', True), (1.25, 'Aterriza', False)]),
        ]),
        (m_boss.senor_brasas, 'SENOR DE LAS BRASAS (E4)', 32, 16, 2, [
            ('golpe_magma', [(0.0, 'Inicio', False), (0.48, 'Arriba', False), (0.75, 'IMPACTO t15', True), (1.00, 'Peso', False)]),
            ('escudo_brasas', [(0.0, 'Inicio', False), (0.40, 'ESCUDO t8', True), (0.75, 'Bloqueo', False), (1.00, 'ONDA t20', True)]),
            ('lluvia_magma', [(0.0, 'Inicio', False), (0.45, 'Invoca', False), (0.80, 'PULSO t16', True), (1.10, 'Pulso 2', False)]),
            ('enrage', [(0.0, 'Inicio', False), (0.40, 'Carga', False), (0.80, 'FURIA t16', True), (1.25, 'Guardia', False)]),
        ]),
        (m_boss.coloso_vacio, 'COLOSO DEL VACIO (E4)', 30, 14, 2, [
            ('pulso_vacio', [(0.0, 'Inicio', False), (0.42, 'Absorbe', False), (0.75, 'IMPACTO t15', True), (1.08, 'Orbita', False)]),
            ('clones_vacio', [(0.0, 'Inicio', False), (0.38, 'Eleva', False), (0.70, 'CLONES t14', True), (1.00, 'Vuelve', False)]),
            ('teletransporte', [(0.0, 'Inicio', False), (0.35, 'Comprime', False), (0.55, 'TP t11', True), (0.85, 'Reaparece', False)]),
            ('enrage', [(0.0, 'Inicio', False), (0.40, 'Carga', False), (0.80, 'FURIA t16', True), (1.20, 'Orbita 3x', False)]),
        ]),
        (m_sea.leviatan_astral, 'LEVIATAN ASTRAL (E5 LEGENDARIO)', 48, 22, 2, [
            ('rugido_astral', [(0.0, 'Inicio', False), (0.35, 'Arquea', False), (0.60, 'RUGIDO t12', True), (1.10, 'Resuena', False)]),
            ('mordida', [(0.0, 'Inicio', False), (0.32, 'Abre 62°', False), (0.55, 'MORDIDA t11', True), (0.82, 'Sacude', False)]),
            ('coletazo', [(0.0, 'Inicio', False), (0.38, 'Enrolla', False), (0.65, 'AZOTE t13', True), (0.95, 'Remate', False)]),
            ('torbellino', [(0.0, 'Inicio', False), (0.40, 'Espiral', False), (0.70, 'GIRO t14', True), (1.10, 'Despliega', False)]),
            ('enrage', [(0.0, 'Inicio', False), (0.40, 'Hunde', False), (0.80, 'FURIA t16', True), (1.25, 'Aploma', False)]),
        ]),
        (m_boss.eco_primer_guardian, 'ECO DEL PRIMER GUARDIAN (E10 LORE)', 30, 14, 3, [
            ('eco_astral', [(0.0, 'Inicio', False), (0.40, 'Carga', False), (0.75, 'IMPACTO t15', True), (1.05, 'Vuelve', False)]),
            ('tajo', [(0.0, 'Inicio', False), (0.30, 'Wind-up', False), (0.55, 'TAJO t11', True), (0.85, 'Remate', False)]),
            ('spawn', [(0.0, 'Desciende', False), (0.60, 'Aterriza', False), (1.10, 'Halo', False), (1.60, 'Guardia', False)]),
        ]),
    ]

    # Layout: cada ataque es una tarjeta con 4 mini-cuadros (132x122 c/u -> tarjeta 556x168)
    card_w, card_h = 556, 168
    frame_w, frame_h = 132, 118
    cols = 3
    margin = 24
    gap_x, gap_y = 16, 12

    # Calcular altura total
    total_h = 84
    for _, _, _, _, _, anims in boss_rows:
        n_rows = math.ceil(len(anims) / cols)
        total_h += 34 + n_rows * (card_h + gap_y) + 14

    W = margin * 2 + cols * card_w + (cols - 1) * gap_x
    sheet = Image.new('RGBA', (W, total_h), (13, 15, 22, 255))
    d = ImageDraw.Draw(sheet)
    d.text((margin, 14), 'ASTRALRPG — ANIMACIONES DE JEFES DE LA EXPANSION 12/2026 (CUADROS CLAVE + TICK DE IMPACTO)',
           font=_font(22), fill=(255, 226, 138, 255))
    d.text((margin, 44), '4 cuadros clave por ataque especial y fase 2 (enrage) | Marco dorado = fotograma exacto de IMPACTO para sincronizar dano en MythicMobs (20 ticks/s)',
           font=_font(13), fill=(154, 226, 240, 255))

    y = 78
    for fn, title, yaw, pitch, sc, anims in boss_rows:
        m = fn()
        img = m.export()[1]
        d.text((margin, y), f'{title}  —  {m.name} ({len(m.anims)} animaciones totales)',
               font=_font(16), fill=(224, 194, 255, 255))
        y += 28
        for idx, (aname, frames) in enumerate(anims):
            rr, cc = divmod(idx, cols)
            cx = margin + cc * (card_w + gap_x)
            cy = y + rr * (card_h + gap_y)
            dur = m.anims[aname][0]
            ticks = round(dur * 20)
            card = Image.new('RGBA', (card_w, card_h), (21, 24, 34, 255))
            cd = ImageDraw.Draw(card)
            cd.rectangle((0, 0, card_w - 1, card_h - 1), outline=(84, 78, 124, 255), width=2)
            cd.text((10, 6), f'{aname}  ({dur:.2f}s / {ticks} ticks)', font=_font(13), fill=(255, 236, 178, 255))
            for fi, (ft, flbl, is_imp) in enumerate(frames[:4]):
                fx = 8 + fi * (frame_w + 4)
                fy = 26
                ren = preview3d_pose(m, img, aname, ft, yaw=yaw, pitch=pitch, scale=sc, background=(26, 28, 40, 255))
                fit_im = _fit(ren, frame_w, frame_h, bg=(26, 28, 40, 255))
                card.alpha_composite(fit_im, (fx, fy))
                outline = (255, 198, 64, 255) if is_imp else (62, 68, 92, 255)
                cd.rectangle((fx, fy, fx + frame_w - 1, fy + frame_h - 1), outline=outline, width=2 if is_imp else 1)
                cd.text((fx + 4, fy + frame_h + 3), f'{flbl} ({ft:.2f}s)',
                        font=_font(10), fill=(255, 212, 92, 255) if is_imp else (178, 192, 216, 255))
            sheet.alpha_composite(card, (cx, cy))
        y += math.ceil(len(anims) / cols) * (card_h + gap_y) + 14

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert('RGB').save(out_path)
    return out_path


# ==============================================================================
# DOCUMENTACION PARA CODEX: build/deploy/animaciones-expansion.md
# ==============================================================================
def write_anim_doc(all_mobs_meta, acertijos_meta, lore_icons_meta,
                   out_path=ROOT / 'build' / 'deploy' / 'animaciones-expansion.md'):
    lines = [
        '# Animaciones de la Expansión 12/2026 y Arte Menor Pendiente',
        '',
        'Entrega **solo de arte y animaciones** (sin cambios de mecánicas, MythicMobs ni plugins).',
        'Referencia de tiempos (20 ticks = 1,0 s) para que Codex (`cola-e15`) conecte y sincronice los ataques, avisos y displays en MythicMobs / plugins.',
        '',
        '- Todos los modelos conservan exactamente sus IDs, `b_astral_hitbox`, `mtag_nombre`, tamaños jugables y nombres de animaciones previos.',
        '- Convención BetterModel: `idle`, `walk` y `swim` usan `loop=loop`; todos los ataques, `hurt`, `spawn`, `enrage`, `trepar`, `saludo`, `hablar` y `death` usan `loop=once` (reproducibles con `state{s=<clip>} @self` sin quedarse trabados).',
        '- Las rotaciones animadas son deltas sobre la pose base del hueso (igual que `astral_capitan_vacio`), evitando doble rotación en BetterModel.',
        '- Vista previa de fotogramas clave de ataques de jefes: `build/previews/arte-animaciones.png`.',
        '',
        '## 1. Catálogo de Animaciones por Mob (17 modelos)',
        '',
    ]

    for entry in all_mobs_meta:
        mid = entry['id']
        sist = entry['sistema']
        tipo = entry['tipo']
        dims = entry['dimensiones_bloques']
        hb = entry.get('hitbox_bloques')
        hb_txt = f"{hb['ancho_x']}×{hb['alto_y']}×{hb['largo_z']}b" if hb else '—'
        lines += [
            f"### `{mid}` ({sist} · {tipo})",
            f"- Archivo: `{entry['ruta_bbmodel']}` | Cubos: {entry['cubos']} | Huesos: {entry['huesos']} | Modelo: {dims['ancho_x']}×{dims['alto_y']}×{dims['largo_z']}b | Hitbox: {hb_txt}",
            '',
            '| Animación | Loop | Duración (s) | Duración (ticks) | Tick de impacto | Uso / descripción |',
            '|---|---|---:|---:|---:|---|',
        ]
        for a in entry.get('animaciones_detalle', []):
            if a.get('ticks_impacto'):
                imp_str = ', '.join(f"t{tk}" for tk in a['ticks_impacto'])
            elif a.get('tick_impacto') is not None:
                imp_str = f"t{a['tick_impacto']}"
            else:
                imp_str = '—'
            lines.append(
                f"| `{a['nombre']}` | `{a['loop']}` | {a['duracion_s']:.2f} | {a['duracion_ticks']} | {imp_str} | {a['descripcion']} |"
            )
        lines.append('')

    lines += [
        '## 2. Iconos de Navegación del Libro del Cronista (E10)',
        '',
        'Reemplazan los placeholders `libro_cronista`/`pagina_cronista` en el panel `libro_cronista` (estilo pixel-art `items_expansion`, 72×72 para menú).',
        'Definidos en `datapack-src/items_expansion.py`, empaquetados en `build/AstralRPG-Textures.zip` y registrados en `datapack-src/pack-source/items_expansion/manifiesto.json`.',
        '',
        '| ID | Nombre | `item_model` | Textura | Uso sugerido en `/lore` |',
        '|---|---|---|---|---|',
    ]
    for ic in lore_icons_meta:
        lines.append(
            f"| `{ic['id']}` | {ic['nombre']} | `{ic['item_model']}` | `{ic['icono_menu']}` | {ic['uso']} |"
        )
    lines.append('')

    lines += [
        '## 3. Modelos de Display para Acertijos (E8 y Ruinas E10)',
        '',
        'Se entregan **dos formatos complementarios** con los mismos IDs `acertijo_*` para dar máxima flexibilidad a Codex:',
        '1. **3D `item_model` (`astral:items_expansion/acertijo_*`)** en `build/AstralRPG-Textures.zip` (con texturas emisivas animadas `.mcmeta`): ideales para `ItemDisplay` **individuales por jugador** (`player.showEntity`/`hideEntity` + interpolación `Transformation`), como requiere E10 sin alterar bloques compartidos.',
        '2. **`.bbmodel` chicos animados (`build/models/acertijo_*.bbmodel`)** para BetterModel: incluyen clips de animación listos (`idle`, acción y estado activo) si Codex prefiere reproducirlos vía BetterModel.',
        'Preview visual: `build/previews/arte-acertijos.png`.',
        '',
        '| ID | Sistema / Ruina | `item_model` (ItemDisplay por jugador) | `.bbmodel` (BetterModel) | Animaciones `.bbmodel` (ticks / pico) | Transformación recomendada en `ItemDisplay` |',
        '|---|---|---|---|---|---|',
    ]
    for p in acertijos_meta:
        im_txt = ', '.join(f"`{m}`" for m in p['item_models'])
        an_txt = '; '.join(
            f"`{a['nombre']}` ({a['duracion_ticks']}t" + (f", pico t{a['tick_pico']}" if a.get('tick_pico') is not None else '') + ')'
            for a in p['animaciones_detalle']
        )
        lines.append(
            f"| `{p['id']}` | {p['origen']} | {im_txt} | `{p['ruta_bbmodel']}` | {an_txt} | {p['uso_item_display']} |"
        )

    lines += [
        '',
        '## 4. Despliegue pendiente (para Claude; NO ejecutado en esta tanda)',
        '',
        '- Subir los 17 `.bbmodel` de mobs actualizados (y los 6 `acertijo_*.bbmodel` si Codex elige BetterModel) a `plugins/BetterModel/models/`.',
        '- Compilar assets de BetterModel en Paper local y combinar junto a los nuevos iconos `lore_*` y displays `acertijo_*` de `build/AstralRPG-Textures.zip` sobre el FINAL privado verificado (respetando `resource-pack-sha1` vigente).',
        '- Subir el FINAL resultante a R2 con `python tools/subir_pack_r2.py <FINAL.zip>`, actualizar `resource-pack-sha1` en `server.properties` y reiniciar en el reinicio autorizado/diario (cambiar pack + BetterModel requiere reinicio; recarga de modelos en caliente solo tras pack actualizado: `bettermodel reload`).',
        '- No desplegado ni anunciado en Discord.',
        '',
    ]

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text('\n'.join(lines), encoding='utf-8')
    return out_path
