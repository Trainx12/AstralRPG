"""Refuerzos privados del Santuario. No modifica definiciones del survival."""
from copy import deepcopy
from pathlib import Path
import re
import yaml
from escala import VIDA_REF
from instancias import copias
from santuario_azeroth import WORLD, CENTER, FLOOR_Y

ROOT = Path(__file__).resolve().parents[2]
PREFIX = 'astral_santuario_add_'
KINDS = ('guardian', 'momia', 'arquero', 'rescoldo', 'nigromante')
IDS = tuple(PREFIX + k for k in KINDS)
THEMES = dict(coloso_musgoso=('guardian', 'guardian'), chaman=('nigromante', 'nigromante'),
              momia=('momia', 'momia'), yeti=('arquero', 'arquero'),
              golem_forja=('rescoldo', 'rescoldo'), trainx=('arquero', 'nigromante'))
TAG = 'santuario.adds.permitido'


def attach(source, block):
    # Las invocaciones viejas eludian tanto el interruptor como el limite nuevo.
    block = '\n'.join(l for l in block.splitlines() if 'summon{' not in l) + '\n'
    block = block.replace('s=MINA_GUARDIAN_F2}', 's=SAN_ADD_COLOSO_F2}')
    # Copias de las fases: mismos efectos, sin los summons del mundo.
    block = re.sub(r's=(AST_FASE_[^;}]+)', r's=SAN_ADD_\1', block)
    hooks = [f'addtag{{tag=santuario.adds.jefe}} @self ~onSpawn',
             f'addtag{{tag=santuario.adds.jefe}} @self ~onLoad',
             f'skill{{s=SAN_ADD_{source.upper()}}} @self ~onTimer:560 ?playerwithin{{d=40}}',
             'skill{s=SAN_ADD_APOYO} @self ~onTimer:880 ?playerwithin{d=40}',
             'skill{s=SAN_ADD_LIMPIA} @self ~onDeath']
    return block.replace('  Skills:\n', '  Skills:\n' + ''.join('  - ' + h + '\n' for h in hooks), 1)


def definitions():
    mobs, skills = {}, {}
    # Modelos y combate de esqueletos existentes, sin llamar definitions() de tanda3b
    # (esa funcion consulta catalog() y produciria una dependencia circular).
    for kind in KINDS:
        skeleton = kind in ('guardian', 'arquero', 'nigromante')
        model = 'AST_ESQ_MODELO_' + kind if skeleton else None
        sk = ['addtag{tag=santuario.adds} @self ~onSpawn',
              'addtag{tag=astral.mt5} @self ~onSpawn',
              'addtag{tag=astral.seen} @self ~onSpawn',
              'skill{s=AST_MUERTE} @self ~onDeath']
        if model:
            sk += [f'skill{{s={model}}} @self ~onSpawn', f'skill{{s={model}}} @self ~onLoad']
        if kind == 'nigromante':
            sk += ['skill{s=AST_ESQ_HECHIZO} @target ~onTimer:100',
                   'skill{s=AST_ESQ_ONDA} @self ~onTimer:100 ?playerwithin{d=4}']
        if kind == 'rescoldo':
            sk += ['particles{p=flame;amount=3;hS=0.2;vS=0.3} @self ~onTimer:40']
        mob = dict(Type='SKELETON' if skeleton else 'HUSK' if kind == 'momia' else
                   'WITHER_SKELETON' if kind == 'rescoldo' else 'VEX',
                   Display='&5Eco del Santuario: &7' + kind.capitalize(),
                   Health=round(VIDA_REF[5] * (0.8 if kind == 'guardian' else 0.6)), Damage=3,
                   Drops=[], Options=dict(Glowing=True, Despawn=False, Silent=True,
                       PreventOtherDrops=True, PreventRandomEquipment=True, PreventSunburn=True,
                       PreventItemPickup=True, MovementSpeed=0.24, FollowRange=40),
                   AIGoalSelectors=['clear', 'bowattack' if kind == 'arquero' else 'meleeattack'],
                   AITargetSelectors=['clear', 'players'], Skills=sk)
        if kind == 'arquero':
            mob['Equipment'] = ['BOW HAND']
        mobs[PREFIX + kind] = mob
    condition = f'mobsinradius{{types={",".join(IDS)};amount=0to3;radius=320}} true'
    # Un summon por skill, sin delays y sincronicos: recontar antes de CADA mob
    # impide pasar de 3 a 5 cuando coincide el apoyo con la pareja tematica.
    # Conservar los puntos existentes aunque se retire un tipo del catalogo.
    offsets = dict(guardian=(4, 4), momia=(4, -4), arquero=(-4, 4),
                   rescoldo=(4, -4), nigromante=(-4, -4))
    for kind in KINDS:
        x, _, z = CENTER
        dx, dz = offsets[kind]
        x += dx
        z += dz
        # Validar cabeza, pies y piso sobre ubicaciones explicitas antes del summon.
        leaf = 'SAN_ADD_PISO_' + kind.upper()
        head = 'SAN_ADD_CABEZA_' + kind.upper()
        roof = 'SAN_ADD_TECHO_' + kind.upper()
        location = f'@Location{{x={x};y={FLOOR_Y};z={z}}}'
        skills['SAN_ADD_UNO_' + kind.upper()] = dict(
            Conditions=[f'hastag{{tag={TAG}}} true', 'playerwithin{d=40} true', condition],
            Skills=[f'skill{{s={roof};sync=true}} @Location{{x={x};y={FLOOR_Y + 2};z={z}}}'])
        skills[roof] = dict(TargetConditions=['inblock{m=AIR} true'],
                            Skills=[f'skill{{s={head};sync=true}} @Location{{x={x};y={FLOOR_Y + 1};z={z}}}'])
        skills[head] = dict(TargetConditions=['inblock{m=AIR} true'],
                            Skills=[f'skill{{s={leaf};sync=true}} {location}'])
        # El piso comprobado de esta arena es vidrio; no aceptar aire, agua ni paneles.
        skills[leaf] = dict(TargetConditions=['inblock{m=AIR} true', 'onblock{m=*GLASS} true'],
                            Skills=[f'summon{{type={PREFIX + kind};amount=1;radius=0;onSurface=false}}'])
    for source, kinds in THEMES.items():
        skills['SAN_ADD_' + source.upper()] = dict(Skills=[
            f'skill{{s=SAN_ADD_UNO_{k.upper()};sync=true}} @self' for k in kinds])
    skills['SAN_ADD_APOYO'] = dict(Skills=[
        'randomskill{skills=SAN_ADD_UNO_ARQUERO,SAN_ADD_UNO_NIGROMANTE;sync=true} @self'])
    skills['SAN_ADD_LIMPIA'] = dict(Skills=[f'remove @MobsInRadius{{types={",".join(IDS)};r=320}}'])
    skills['SAN_ADD_COLOSO_F2'] = dict(Skills=['addtag{tag=mina.f2} @self'])
    from mobs import mythic
    for name, data in yaml.safe_load(mythic.metaskills()).items():
        if any(name.startswith('AST_FASE_astral_' + k + '_') for k in ('chaman', 'momia', 'yeti', 'golem_forja')):
            data = deepcopy(data)
            data['Skills'] = [s for s in data['Skills'] if 'summon{' not in s]
            skills['SAN_ADD_' + name] = data
    return mobs, skills


def script():
    lines = ['# Generado por mobs/santuario_invocaciones.py. Oculto por defecto.',
             'function santuario_adds_actualizar():']
    for world in copias(WORLD):
        command = f'execute in minecraft:{world} as @e[tag=santuario.adds.jefe,distance=0..]'
        lines += [f'    execute console command "{command} run tag @s remove {TAG}"',
                  '    if {astral.santuarioadds.publico} is true:',
                  f'        execute console command "{command} run tag @s add {TAG}"',
                  '    else:',
                  f'        execute console command "{command} if entity @a[name=ByTrainx,distance=0..] run tag @s add {TAG}"']
    lines += ['', 'on load:', '    santuario_adds_actualizar()', '', 'every 1 second:',
              '    santuario_adds_actualizar()', '', 'command /santuarioadds <text> [<text>]:',
              '    permission: op', '    trigger:', '        if arg-1 is "estado":',
              '            if {astral.santuarioadds.publico} is true:',
              '                send "&eInvocaciones del Santuario: publico." to sender',
              '            else:', '                send "&aInvocaciones privadas: solo copias con ByTrainx." to sender',
              '        else if arg-1 is "publico":', '            if arg-2 is "si":',
              '                set {astral.santuarioadds.publico} to true',
              '            else if arg-2 is "no":', '                set {astral.santuarioadds.publico} to false',
              '            else:', '                send "&cUso: /santuarioadds publico si|no" to sender',
              '                stop', '            santuario_adds_actualizar()',
              '            send "&aInterruptor actualizado. Consultar /santuarioadds estado." to sender',
              '        else:', '            send "&cUso: /santuarioadds estado | publico si|no" to sender']
    return '\n'.join(lines) + '\n'


def generate(out):
    out = Path(out)
    for sub, data in zip(('mobs', 'skills'), definitions()):
        dest = out / 'mythicmobs' / sub / 'santuario_invocaciones.yml'
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding='utf-8')
    dest = out / 'gameplay/astral_santuario_adds.sk'
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(script(), encoding='utf-8')
    dest = out / 'deploy/santuario-invocaciones.md'
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(deployment(), encoding='utf-8')


def deployment():
    files = [('mythicmobs/mobs/santuario.yml', 'MythicMobs/mobs/santuario.yml'),
             ('mythicmobs/skills/santuario.yml', 'MythicMobs/skills/santuario.yml'),
             ('mythicmobs/mobs/santuario_invocaciones.yml', 'MythicMobs/mobs/santuario_invocaciones.yml'),
             ('mythicmobs/skills/santuario_invocaciones.yml', 'MythicMobs/skills/santuario_invocaciones.yml')]
    table = '\n'.join(f'| `build/{local}` | `plugins/{remote}` |' for local, remote in files)
    controllers = '\n'.join(f'mm mobs spawn astral_santuario_control_sala1 1 world_minecraft_{w},256.5,64,256.5'
                            for w in copias(WORLD))
    return f'''# Santuario: invocaciones de jefes (29/11/2026)

Generado por `datapack-src/mobs/santuario_invocaciones.py`; regenerar con
`python mobs/mazmorra.py` desde `datapack-src/`.
Estado: preparado localmente; instalacion, consola remota y combate real pendientes.
El repositorio identifica Empower como principal y Aternos como copia: confirmar el destino con Claude.
Actualizacion sobre 6b87e6dc y 39b2d47c (base informada en vivo y oculta):
el Chaman invoca dos nigromantes y se retira el tipo espantapajaros del Santuario.
El limite compartido de cuatro, los tiempos y los puntos de los demas tipos se conservan.
El Skript existente no cambia y no requiere subida ni recarga.

## Archivos de esta tarea

| Archivo local | Destino exacto |
| --- | --- |
{table}

Conservar la capitalizacion de las carpetas MythicMobs ya activas del servidor
(si son `Mobs`/`Skills`, usar esas mismas; nunca crear dos arboles paralelos).
Requiere MythicMobs con los YAML existentes de Astral, mazmorra, Trainx y tanda3b,
sus modelos BetterModel y el Skript de gameplay ya instalado. No cambia esos archivos.
No modifica JAR, resource pack, datapack ni regiones.

## Instalacion (solo con las seis copias vacias, sin jefes activos)

Confirmar que esta instalada la base indicada; respaldar los cuatro destinos existentes
y subir los cuatro archivos de la tabla correspondientes a esta actualizacion.
Antes de recargar, comprobar que no queden ayudantes anteriores en las copias vacias:
la nueva lista de limpieza ya no incluye el tipo retirado. Si quedaron, retirarlos
con `mm mobs kill astral_santuario_add_espantapajaros` antes de `mm reload`.
No ejecutar instaladores historicos de mapas. No sustituir mundos ni usar Worlds > Upload.
No hace falta apagar ni reiniciar por esta tarea: solo cambian configs de MythicMobs.
Desde consola, sin barra inicial:

```text
santuarioadds publico no
mm reload
santuarioadds estado
```

Verificar que la recarga no tenga errores en consola. No abrir pruebas si los hay.
Recrear los controladores vacios para que carguen las listas nuevas de limpieza y espera
(el primer comando afecta las seis copias; nunca ejecutarlo con una partida activa):

```text
mm mobs kill astral_santuario_control_sala1
{controllers}
```

No crear duplicados: confirmar un solo controlador por copia. Los jefes deben nacer
en una partida nueva despues de recargar; no usar los que ya estuvieran activos.
Si se acumularon muchas recargas y hace falta reiniciar por memoria, coordinarlo
con el dueno o el reinicio diario; esta entrega no programa ni fuerza reinicios.

## Comportamiento e interruptor

Oculto por defecto: solo funciona en la copia donde esta ByTrainx (tambien creativo
para habilitar la copia). Se refresca cada segundo y comprueba jugadores de esa dimension.
El combate necesita un jugador cercano que MythicMobs detecte dentro de 40 bloques.
La variable persistente solo se vuelve publica con `santuarioadds publico si`;
`santuarioadds publico no` vuelve a privado y `santuarioadds estado` informa el estado.
Solo OP/consola; no activar publico antes de la prueba y autorizacion del dueno.
Desactivar impide nuevas invocaciones; los ayudantes presentes se limpian con la muerte
del jefe o el reset de sala. No borrar variables de Skript al instalar.

Dos ayudantes cada 28 s y un arquero/nigromante cada 44 s. Maximo cuatro compartidos,
recontados antes de cada aparicion sincronica. Mantiene el ritmo en todas las fases.
Coloso: guardianes musgosos; Chaman: nigromantes; Momia: HUSK;
Yeti: arqueros de escarcha; Forja: esqueletos de la Forja con brasas;
Trainx: arquero y nigromante. Variantes propias, sin drops ni plata,
vida 60-80% de referencia T5, golpe base 3 con escala T5; nigromante cada 5 s.
Las fases conservan sus demas ataques pero no invocan ayudantes antiguos sin limite.

Aparecen en cuatro posiciones centrales a Y64 (X/Z252.5 o 260.5), sobre vidrio
completo, con pies/cabeza libres. Si el punto no cumple esas condiciones, se omite.
El conteo y retiro por tipos propios usa radio 320 para cubrir toda la arena
aunque el jefe se desplace. Los controladores incluyen los cinco tipos en su reset.

## Verificacion y pendientes

`python -m unittest test_santuario_invocaciones test_santuario_mapa test_mazmorras_copias`

Resultado local de esta actualizacion: 15 pruebas correctas. Generacion aislada
desde HEAD con este generador y copias fisicas de las regiones locales existentes;
solo se trasladaron los cuatro YAML y esta nota. Comparacion YAML contra HEAD:
unicamente cambia el Chaman y se elimina el tipo retirado, sin cambios ajenos.
Comprobar YAML valido, referencias de skills, Chaman con dos nigromantes,
ausencia del tipo retirado y de MINIS en los cuatro YAML, y otras mazmorras iguales a HEAD.
Revisar el diff para confirmar que no cambian jefes, modelos, afijos ni posiciones ajenos.
La busqueda literal `mini` coincide con el drop previo `gema_luminica` del Coloso;
se comprueba ausencia de identificadores MINI con `(?:\\bmini|_mini)`, sin retirar ese drop.

Pendiente en servidor: probar primero privado en dos copias a la vez; sin ByTrainx
no debe invocar y su presencia en una copia no debe habilitar la otra. Esperar
al menos 90 s por jefe, contar nunca mas de cuatro, comprobar modelos/arcos/hechizos,
vida y dano razonables, puntos de aparicion, muerte/reset y avance hasta el cofre.
Probar publico si/no unicamente durante la revision autorizada y dejarlo en no.
Revisar consola por condiciones o skills desconocidas y errores de Skript.
No se certifica combate ni despliegue remoto con las pruebas de generacion.
No corresponde anuncio de Discord mientras siga oculto y sin instalar.

Referencias de sintaxis: [mobsinradius](https://wiki.mythiccraft.io/mythicmobs/Skills/conditions/mobsinradius),
[summon](https://wiki.mythiccraft.io/mythicmobs/skills/mechanics/summon) y
[targeters](https://wiki.mythiccraft.io/mythicmobs/Skills/Targeters).
'''
