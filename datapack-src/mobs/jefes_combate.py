"""Combate comun de los jefes (pedido del dueno 13/11/2026): persiguen, pegan de cerca y de lejos.

Cada jefe (por modelo) recibe:
- Velocidad VELOCIDAD (un poco mas que la arana vanilla, 0.30) e IA hostil explicita.
- Golpe al piso (AST_JEFE_SLAM_<modelo>): animacion `slam`, anillo de aviso de radio RADIO_SLAM,
  y al impacto bloques que saltan (blockwave: bloques falsos, no cambia el mapa), columnas de
  particulas alrededor, dano y un empujon hacia arriba. Solo si hay un jugador a 6 bloques o menos.
- Ataque de lejos (AST_JEFE_DISPARO_<modelo>): animacion `throw` y un proyectil tematico a los
  jugadores que esten entre 7 y 32 bloques.
- Salto hacia el objetivo si se aleja mas de 11 bloques (AST_JEFE_SALTO), para que no se escape caminando.
Los tiempos coinciden con mobs/animaciones.py (impacto del slam a los 15 ticks).
El dano de las skills lo multiplica astral_gameplay.sk por el tier de la mazmorra, igual que el golpe.
"""
from mobs.animaciones import SLAM_IMPACTO
from efectos import COLOR_JEFE, ELEM_JEFE

VELOCIDAD = 0.33
RADIO_SLAM = 5
# 23/11 (dueno): el golpe al piso pega el DOBLE del golpe cuerpo a cuerpo del jefe y el disparo algo mas que un golpe.
# basedamage usa el Damage de cada jefe (el mismo modelo tiene distinto dano en cada mazmorra); despues
# astral_gameplay.sk lo multiplica por el tier igual que el golpe.
SLAM_X = 2.0
DISPARO_X = 1.25
DISPARO_MIN, DISPARO_MAX = 7, 48   # 28/11: solo a los que estan lejos (antes desde 4)
# 28/11 (dueno): de lejos los jefes casi no hacian nada (un disparo cada ~5 s, facil de esquivar) y los magos
# ganaban las mazmorras sin riesgo. Ahora, a los que estan lejos:
# - el disparo sale cada DISPARO_CADA ticks, mas rapido y con mas radio de impacto;
# - METEORO: cae del cielo sobre un jugador lejano (aviso: estela que baja ~1 s); pega en area METEORO_R;
# - MAGO: quien tiene un baston en la mano (etiqueta astral.mago, datapack loop/t20) recibe ademas un
#   proyectil propio cada MAGO_CADA ticks y un meteoro extra. Molesto, no instantaneo.
# Todo usa basedamage (Damage del jefe) y astral_gameplay.sk lo multiplica por el tier, igual que el golpe:
# cada jefe queda adaptado a su tier (mazmorras por mundo, jefes del Survival y ancestrales por astral.jmN).
DISPARO_CADA = 50
DISPARO_V, DISPARO_R = 22, 1.0
LEJOS = 7                      # desde esta distancia cuenta como "de lejos"
METEORO_X = 1.4
METEORO_R = 3
METEORO_CADA = 120             # uno a un jugador lejano al azar
MAGO_X = 0.45
MAGO_CADA = 40
MAGO_METEORO_CADA = 100
TAG_MAGO = 'astral.mago'
# 28/11 (dueno): el disparo era una bola de nieve chiquita. Ahora es un bloque del tema de cada jefe de
# BALA_ESCALA (ancho, alto, largo en bloques) con un rastro grueso de particulas, y la caja de impacto acompana.
BALA_ESCALA = '2,2,2'
METEORO_ESCALA = '2,2,2'
DISPARO_VR = 1.0


# 30/11 (dueno): EMBESTIDA de todos los jefes (como el dash de Trainx, que era lo que mas costaba). Cada DASH_CADA
# ticks elige a un jugador entre DASH_MIN y DASH_MAX bloques: aviso (rugido + anillo en el piso donde esta) y despues
# se lanza hacia el y pega DASH_X golpes en radio DASH_R. Oculto: solo con la etiqueta astral.duro_ok (ByTrainx cerca
# o `/jefesduros publico`), que pone AST_JEFE_DURO_CHECK.
DASH_CADA, DASH_MIN, DASH_MAX = 240, 5, 28
DASH_X, DASH_R = 1.6, 5
TAG_DURO = 'astral.duro_ok'
# Forja (30/11): lluvia de magma sobre los jugadores (oleadas y jefe). damage{a} lo escala Skript por el tier del mundo.
ERUPCION_DANO = 10
ERUPCION_R = 3


def duro_check():
    """Lineas de Skills (sin '- ') que mantienen astral.duro_ok en el mob (jefes y controles de sala)."""
    return ['skill{s=AST_JEFE_DURO_CHECK} @self ~onSpawn', 'skill{s=AST_JEFE_DURO_CHECK} @self ~onLoad',
            'skill{s=AST_JEFE_DURO_CHECK} @self ~onTimer:100']


def bala(t, escala=BALA_ESCALA):
    return f'bulletType=DISPLAY;bulletMaterial={t["bloque"]};bulletScale={escala}'
IMPACTO_TICKS = round(SLAM_IMPACTO * 20)

# modelo: particula, particula del proyectil, item del proyectil, sonido de aviso, dano slam, dano disparo, efecto extra del disparo
TEMAS = {
    'astral_momia': dict(p='cloud', bloque='SAND', item='SAND', trail='cloud', snd='entity.husk.ambient',
                         slam=8, disparo=6, extra='potion{type=SLOWNESS;duration=40;level=1}'),
    'astral_yeti': dict(p='snowflake', bloque='SNOW_BLOCK', item='SNOWBALL', trail='snowflake', snd='entity.ravager.roar',
                        slam=11, disparo=8, extra='potion{type=SLOWNESS;duration=60;level=1}'),
    'astral_golem_forja': dict(p='flame', bloque='MAGMA_BLOCK', item='MAGMA_BLOCK', trail='flame', snd='entity.blaze.shoot',
                               slam=12, disparo=9, extra='ignite{ticks=50}'),
    'astral_cangrejo': dict(p='bubble_pop', bloque='SAND', item='PRISMARINE_CRYSTALS', trail='splash', snd='entity.guardian.attack',
                            slam=7, disparo=5, extra='throw{velocity=6;velocityY=2}'),
    'astral_chaman': dict(p='happy_villager', bloque='MOSS_BLOCK', item='SLIME_BALL', trail='item_slime', snd='entity.evoker.prepare_attack',
                          slam=6, disparo=5, extra='potion{type=POISON;duration=60;level=1}'),
    'astral_coloso_musgoso': dict(p='spore_blossom_air', bloque='MOSSY_COBBLESTONE', item='MOSSY_COBBLESTONE', trail='spore_blossom_air',
                                  snd='entity.iron_golem.attack', slam=12, disparo=9, extra='potion{type=SLOWNESS;duration=40;level=0}'),
    # Mini jefes de las Minas Olvidadas: mobs vanilla sin modelo 3D (sin animaciones de BetterModel).
    'astral_mina_capataz': dict(p='bubble_pop', bloque='PRISMARINE', item='PRISMARINE_SHARD', trail='splash', snd='entity.drowned.shoot',
                                slam=8, disparo=6, extra='potion{type=SLOWNESS;duration=40;level=0}', modelo=False),
    'astral_mina_golem': dict(p='crit', bloque='COBBLESTONE', item='COBBLESTONE', trail='crit', snd='entity.iron_golem.attack',
                              slam=10, disparo=7, extra='potion{type=SLOWNESS;duration=40;level=0}', modelo=False),
    # 28/11: jefes con skills propias; solo usan el castigo de lejos (distancia()), no el golpe al piso ni el disparo.
    'astral_capitan_vacio': dict(p='reverse_portal', bloque='OBSIDIAN', item='ENDER_PEARL', trail='portal', snd='entity.enderman.scream',
                                 slam=0, disparo=0, extra='potion{type=SLOWNESS;duration=40;level=0}', modelo=False),
    'astral_trainx': dict(p='end_rod', bloque='AMETHYST_BLOCK', item='AMETHYST_SHARD', trail='end_rod', snd='entity.evoker.cast_spell',
                          slam=0, disparo=0, extra='potion{type=SLOWNESS;duration=40;level=0}', modelo=False),
}


def triggers(model):
    """Lineas de Skills (sin el '- ') para el bloque del jefe."""
    if model not in TEMAS:
        return []
    return [f'skill{{s=AST_JEFE_SLAM_{model}}} @self ~onTimer:30 ?playerwithin{{d=6}}',
            # 23/11: a TODOS los jugadores de la sala (no solo al que persigue) y cambia al mas cercano.
            f'skill{{s=AST_JEFE_DISPARO_{model}}} @PlayersInRing{{min={DISPARO_MIN};max={DISPARO_MAX}}} ~onTimer:{DISPARO_CADA}',
            'settarget @NearestPlayer{r=40} ~onTimer:30',
            'skill{s=AST_JEFE_SALTO} @target ~onTimer:40',
            *distancia(model), *dash(model)]


def dash(model):
    """30/11: embestida comun (no Capitan ni Trainx: slam=0, tienen la suya)."""
    if model not in TEMAS or not TEMAS[model]['slam']:
        return []
    return [*duro_check(),
            f'skill{{s=AST_JEFE_DASH_{model}}} @self ~onTimer:{DASH_CADA}']


def lejos(model):
    """28/11: jefes con skills propias (Cavernas, Coloso Estelar): disparo grande + meteoro + extra al mago."""
    if model not in TEMAS:
        return []
    return [f'skill{{s=AST_JEFE_DISPARO_{model}}} @PlayersInRing{{min={DISPARO_MIN};max={DISPARO_MAX}}} ~onTimer:{DISPARO_CADA}',
            *distancia(model)]


def distancia(model):
    """28/11: castigo de lejos (meteoro a cualquiera lejos; proyectil y meteoro extra al que tiene baston).
    Sirve tambien para jefes con skills propias (Capitan, Trainx): solo necesita el tema en TEMAS."""
    if model not in TEMAS:
        return []
    ring = f'@PlayersInRing{{min={LEJOS};max={DISPARO_MAX}'
    return [f'skill{{s=AST_JEFE_METEORO_{model}}} {ring};sort=RANDOM;limit=1}} ~onTimer:{METEORO_CADA}',
            f'skill{{s=AST_JEFE_MAGO_{model}}} {ring}}} ~onTimer:{MAGO_CADA}',
            f'skill{{s=AST_JEFE_MAGO_METEORO_{model}}} {ring}}} ~onTimer:{MAGO_METEORO_CADA}']
    # 26/11: el Chaman ya no congela el agua (pedido del dueno).


def metaskills():
    """YAML de MythicMobs (skills) comun a todos los jefes."""
    out = ['# Generado por mobs/jefes_combate.py: golpe al piso, disparo y salto de los jefes.',
           'AST_JEFE_SALTO:', '  Cooldown: 7', '  TargetConditions:', '  - distance{d=>11} true', '  Skills:',
           '  - sound{s=entity.ravager.step;v=1.2;p=0.6} @self',
           '  - leap{velocity=130;noise=0}', '']
    out += ['AST_JEFE_DURO_CHECK:', '  Skills:', f'  - removetag{{tag={TAG_DURO}}} @self',
            f'''  - 'command{{c="execute as <caster.uuid> if score #pub astral.jefesduros matches 1 run tag @s add {TAG_DURO}"}} @self' ''',
            f'''  - 'command{{c="execute as <caster.uuid> at @s if entity @a[name=ByTrainx,distance=..160] run tag @s add {TAG_DURO}"}} @self' ''',
            '',
            # Forja: cae magma donde esta el jugador (el anillo marca el lugar; moverse lo esquiva).
            'AST_FORJA_ERUPCION:', '  Cooldown: 3', '  Skills:',
            '  - sound{s=entity.blaze.shoot;v=1.6;p=0.5} @target',
            f'  - particlering{{p=lava;radius={ERUPCION_R};points=36;amount=1;y=0.2}} @targetlocation',
            f'  - particlering{{p=flame;radius={ERUPCION_R};points=36;amount=1;y=0.3}} @targetlocation',
            '  - projectile{type=METEOR;hfs=16;onTick=AST_FORJA_ERUPCION_TICK;onEnd=AST_FORJA_ERUPCION_FIN;v=10;i=1;hR=1;vR=1;'
            'hp=false;mr=40;bulletType=DISPLAY;bulletMaterial=MAGMA_BLOCK;bulletScale=2,2,2}',
            '',
            'AST_FORJA_ERUPCION_TICK:', '  Skills:',
            '  - particles{p=flame;amount=8;hS=0.7;vS=0.7;speed=0} @origin',
            '  - particles{p=large_smoke;amount=2;hS=0.4;vS=0.4;speed=0} @origin', '',
            'AST_FORJA_ERUPCION_FIN:', '  Skills:',
            '  - sound{s=entity.generic.explode;v=1.2;p=0.8} @origin',
            '  - sound{s=block.lava.extinguish;v=1.2;p=0.6} @origin',
            f'  - particlering{{p=lava;radius={ERUPCION_R};points=32;amount=2;y=0.2}} @origin',
            '  - particles{p=lava;amount=30;hS=1.2;vS=2;y=1;speed=0.1} @origin',
            '  - particles{p=flame;amount=40;hS=0.8;vS=2.5;y=1.5;speed=0.04} @origin',
            f'  - damage{{a={ERUPCION_DANO}}} @PlayersNearOrigin{{r={ERUPCION_R}}}',
            f'  - throw{{velocity=2;velocityY=5}} @PlayersNearOrigin{{r={ERUPCION_R}}}', '']
    for model, t in TEMAS.items():
        p = t['p']
        anim = (lambda st: [f'  - state{{s={st}}} @self']) if t.get('modelo', True) else (lambda st: [])
        out += [f'AST_JEFE_SLAM_{model}:', '  Cooldown: 9', '  Skills:',
                *anim('slam'),
                f'  - sound{{s={t["snd"]};v=1.6;p=0.7}} @self',
                # Aviso: anillo en el piso del radio del golpe, dos veces antes del impacto.
                f'  - particlering{{p={p};radius={RADIO_SLAM};points=48;amount=1;y=0.2}} @self',
                '  - delay 7',
                f'  - particlering{{p={p};radius={RADIO_SLAM};points=48;amount=1;y=0.2}} @self',
                f'  - delay {IMPACTO_TICKS - 7}',
                '  - sound{s=entity.generic.explode;v=1.3;p=0.6} @self',
                '  - sound{s=block.anvil.land;v=0.8;p=0.5} @self',
                # Bloques que saltan alrededor (falsos: el mapa no cambia).
                f'  - blockwave{{m={t["bloque"]};r={RADIO_SLAM};d=14;v=0.35;hv=0;n=0.15;hsb=false}} @selflocation',
                f'  - particles{{p={p};amount=30;hS=0.25;vS=1.6;y=1.6;speed=0.03}} @Ring{{radius=4;points=8}}',
                f'  - particles{{p={p};amount=16;hS=0.25;vS=1;y=1;speed=0.03}} @Ring{{radius=2;points=5}}',
                '  - particles{p=explosion;amount=4;hS=1.5;vS=0.2} @self',
                # Efectos (AstralEfectos): Medio anillos de color, Alto explosiones dibujadas (solo a quien lo eligio).
                f'  - command{{c="astralfx golpe <caster.l.w> <caster.l.x> <caster.l.y> <caster.l.z> {COLOR_JEFE.get(model, "#ffffff").lstrip("#")} {RADIO_SLAM} {ELEM_JEFE.get(model, "")}"}}',
                f'  - basedamage{{multiplier={SLAM_X}}} @PlayersInRadius{{r={RADIO_SLAM}}}',
                f'  - throw{{velocity=2;velocityY=4}} @PlayersInRadius{{r={RADIO_SLAM}}}',
                '']
        out += [f'AST_JEFE_DISPARO_{model}:', '  Cooldown: 2', '  Skills:',
                *anim('throw'),
                f'  - sound{{s={t["snd"]};v=1.2;p=1.2}} @self',
                '  - delay 8',
                # Fogonazo al lanzar y rastro dibujado del proyectil (AstralEfectos, Medio/Alto).
                f'  - command{{c="astralfx estallido <caster.l.w> <caster.l.x> <caster.l.y> <caster.l.z> {COLOR_JEFE.get(model, "#ffffff").lstrip("#")} 0.7 {ELEM_JEFE.get(model, "")}"}}',
                f'  - particles{{p={p};amount=25;hS=1;vS=1;y=1.5;speed=0.08}} @self',
                f'  - projectile{{onTick=AST_JEFE_DISPARO_TICK_{model};onHit=AST_JEFE_DISPARO_HIT_{model};v={DISPARO_V};i=1;hR={DISPARO_R};vR={DISPARO_VR};mr=52;'
                f'{bala(t)};hp=true;hnp=false}}',
                '',
                f'AST_JEFE_DISPARO_TICK_{model}:', '  Skills:',
                # Rastro grueso: nube del tamano de la bala + estela que queda atras.
                f'  - particles{{p={t["trail"]};amount=10;hS=0.9;vS=0.7;speed=0}} @origin',
                f'  - particles{{p={p};amount=4;hS=0.5;vS=0.4;speed=0.02}} @origin',
                '  - particles{p=cloud;amount=2;hS=0.4;vS=0.3;speed=0}} @origin'.replace('}}', '}'),
                f'  - command{{c="astralfx estela <target.l.w> <target.l.x> <target.l.y> <target.l.z> {COLOR_JEFE.get(model, "#ffffff").lstrip("#")} 1 {ELEM_JEFE.get(model, "")}"}} @origin',
                '',
                f'AST_JEFE_DISPARO_HIT_{model}:', '  Skills:',
                f'  - basedamage{{multiplier={DISPARO_X}}}',
                f'  - {t["extra"]}',
                f'  - particles{{p={p};amount=20;hS=0.6;vS=0.6;speed=0.05}} @origin',
                f'  - command{{c="astralfx estallido <target.l.w> <target.l.x> <target.l.y> <target.l.z> {COLOR_JEFE.get(model, "#ffffff").lstrip("#")} 1.7 {ELEM_JEFE.get(model, "")}"}}',
                '']
        color = COLOR_JEFE.get(model, "#ffffff").lstrip("#")
        # Meteoro: cae del cielo sobre donde estaba el jugador; al tocar el piso pega en area (moverse lo esquiva).
        meteoro = (f'  - projectile{{type=METEOR;hfs=14;onTick=AST_JEFE_METEORO_TICK_{model};onEnd=AST_JEFE_METEORO_FIN_{model};'
                   f'v=13;i=1;hR=1;vR=1;hp=false;mr=40;{bala(t, METEORO_ESCALA)}}}')
        out += [f'AST_JEFE_METEORO_{model}:', '  Cooldown: 4', '  Skills:',
                *anim('throw'),
                f'  - sound{{s={t["snd"]};v=1.4;p=0.8}} @self',
                '  - delay 6', meteoro, '',
                f'AST_JEFE_MAGO_METEORO_{model}:', '  Cooldown: 4', '  TargetConditions:', f'  - hastag{{tag={TAG_MAGO}}} true',
                '  Skills:', '  - delay 20', meteoro, '',
                f'AST_JEFE_METEORO_TICK_{model}:', '  Skills:',
                f'  - particles{{p={t["trail"]};amount=10;hS=0.8;vS=0.8;speed=0}} @origin',
                '  - particles{p=flame;amount=2;hS=0.15;vS=0.15;speed=0} @origin', '',
                f'AST_JEFE_METEORO_FIN_{model}:', '  Skills:',
                '  - sound{s=entity.generic.explode;v=1.1;p=1.3} @origin',
                f'  - particlering{{p={p};radius={METEORO_R};points=32;amount=1;y=0.2}} @origin',
                f'  - particles{{p={p};amount=30;hS=1.2;vS=0.4;speed=0.05}} @origin',
                f'  - basedamage{{multiplier={METEORO_X}}} @PlayersNearOrigin{{r={METEORO_R}}}',
                f'  - {t["extra"]} @PlayersNearOrigin{{r={METEORO_R}}}', '']
        if t['slam']:
            color = COLOR_JEFE.get(model, "#ffffff").lstrip("#")
            out += [f'AST_JEFE_DASH_{model}:', '  Cooldown: 10', '  Skills:',
                    '  - command{c="astralencuentro salto <caster.uuid>"} @self ?hastag{tag=astral.solo.activo}',
                    f'  - skill{{s=AST_JEFE_DASH_BASE_{model}}} @PlayersInRing{{min={DASH_MIN};max={DASH_MAX};sort=RANDOM;limit=1}} ?!hastag{{tag=astral.solo.activo}} ?hastag{{tag={TAG_DURO}}}',
                    '', f'AST_JEFE_DASH_BASE_{model}:', '  Skills:',
                    '  - sound{s=entity.ravager.roar;v=2;p=1.3} @self',
                    f'  - sound{{s={t["snd"]};v=1.8;p=0.6}} @self',
                    f'  - particles{{p={p};amount=40;hS=1.2;vS=1.5;y=1;speed=0.08}} @self',
                    # Aviso en el piso donde esta el jugador: dos anillos antes de lanzarse.
                    f'  - particlering{{p={p};radius=2.5;points=32;amount=1;y=0.2}} @targetlocation',
                    '  - particlering{p=crit;radius=1.5;points=20;amount=1;y=0.2} @targetlocation',
                    '  - delay 12',
                    f'  - particlering{{p={p};radius=2.5;points=32;amount=1;y=0.2}} @targetlocation',
                    '  - delay 6',
                    '  - lunge{velocity=3.2;velocityY=0.35} @target',
                    '  - delay 10',
                    '  - sound{s=entity.generic.explode;v=1.3;p=0.7} @self',
                    '  - particles{p=explosion;amount=4;hS=1.5;vS=0.3} @self',
                    f'  - command{{c="astralfx golpe <caster.l.w> <caster.l.x> <caster.l.y> <caster.l.z> {color} {DASH_R} {ELEM_JEFE.get(model, "")}"}}',
                    f'  - basedamage{{multiplier={DASH_X}}} @PlayersInRadius{{r={DASH_R}}}',
                    f'  - throw{{velocity=4;velocityY=2}} @PlayersInRadius{{r={DASH_R}}}', '']
        # Proyectil extra solo para el que tiene baston en la mano.
        out += [f'AST_JEFE_MAGO_{model}:', '  Cooldown: 1', '  TargetConditions:', f'  - hastag{{tag={TAG_MAGO}}} true',
                '  Skills:',
                f'  - sound{{s={t["snd"]};v=1.0;p=1.5}} @self',
                f'  - projectile{{onTick=AST_JEFE_DISPARO_TICK_{model};onHit=AST_JEFE_MAGO_HIT_{model};v={DISPARO_V + 4};i=1;'
                f'hR={DISPARO_R};vR={DISPARO_VR};mr=52;hp=true;hnp=false;{bala(t)}}}', '',
                f'AST_JEFE_MAGO_HIT_{model}:', '  Skills:',
                f'  - basedamage{{multiplier={MAGO_X}}}',
                '  - potion{type=SLOWNESS;duration=30;level=0}',
                f'  - particles{{p={p};amount=14;hS=0.5;vS=0.5;speed=0.05}} @origin', '']
    from santuario_dificultad import combat_skills
    return combat_skills('\n'.join(out) + '\n')
