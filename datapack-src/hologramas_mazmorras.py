"""Pistas elegidas por el dueno mediante capturas. Solo text_display, sin bloques."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HINTS = [
    dict(tag='astral.pista.tumba.inicio', world='exp_desierto', pos=(180.3,107.8,134.783),
         text=[{'text':'Para encontrar la mazmorra\n','color':'white'},
               {'text':'"Tumba del Rey de Arena"\n','color':'gold','bold':True},
               {'text':'debes primero ver lo que queda del Rey','color':'white','bold':False}]),
    dict(tag='astral.pista.minas.inicio', pos=(154.9,105.6,108.976),
         text=[{'text':'Para encontrar la mazmorra de\n','color':'white'},
               {'text':'"Minas Olvidadas"\n','color':'gold','bold':True},
               {'text':'debes buscarla en las profundidades\nde este mapa','color':'white','bold':False}]),
    dict(tag='astral.pista.minas.profundidad1', pos=(137.421,74.5,109.607),
         text=[{'text':'Sigue explorando las profundidades\ny lo encontrarás','color':'gold'}]),
    dict(tag='astral.pista.minas.profundidad2', pos=(164.186,73.4,150.652),
         text=[{'text':'Sigue explorando las profundidades\ny lo encontrarás','color':'gold'}]),
    dict(tag='astral.pista.minas.cerca1', pos=(98.366,46.5,165.289),
         text=[{'text':'Cada vez más cerca','color':'gold'}]),
    dict(tag='astral.pista.minas.cerca2', pos=(122.815,44.6,179.578),
         text=[{'text':'Cada vez más cerca','color':'gold'}]),
    dict(tag='astral.pista.minas.cerca3', pos=(176.924,51.3,99.376),
         text=[{'text':'Cada vez más cerca','color':'gold'}]),
    dict(tag='astral.pista.minas.tramo1', pos=(166.119,25.8,179.571),
         text=[{'text':'Estás en el último tramo','color':'#B86AFF'}]),
    dict(tag='astral.pista.minas.tramo2', pos=(157.513,50.6,185.689),
         text=[{'text':'Estás en el último tramo','color':'#B86AFF'}]),
    dict(tag='astral.pista.minas.tramo3', pos=(140.838,-5.2,109.671),
         text=[{'text':'Estás en el último tramo','color':'#B86AFF'}]),
]

RIDDLES = []  # Retirados; historial en Git para la limpieza.


def commands(hints=None):
    lines=['# Cavernas: pistas de Minas Olvidadas. No modifica el terreno.',
           '# Posiciones de las capturas del dueno, texto unos 2.5 bloques sobre sus pies.']
    for hint in HINTS if hints is None else hints:
        world=hint.get('world','cavernas')
        x,y,z=hint['pos']; tag=hint['tag']
        text=json.dumps(hint['text'],ensure_ascii=False,separators=(',',':'))
        settings=(f'{{Tags:["{tag}"],Pos:[{x}d,{y}d,{z}d],billboard:"center",'
                  f'text:{text},line_width:{hint.get("line_width",300)},alignment:"center",shadow:{hint.get("shadow",1)}b,see_through:0b,'
                  f'background:1073741824,brightness:{{block:15,sky:15}},view_range:{hint.get("view_range",0.6)}f'
                  + (f',transformation:{{translation:[0f,0f,0f],left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],'
                     f'scale:[{hint["scale"]}f,{hint["scale"]}f,{hint["scale"]}f]}}' if 'scale' in hint else '') + '}')
        lines += [f'execute in minecraft:{world} run forceload add {int(x)} {int(z)}',
                  f'execute in minecraft:{world} unless entity @e[type=minecraft:text_display,tag={tag}] '
                  f'run summon minecraft:text_display {x} {y} {z} {settings}',
                  f'execute in minecraft:{world} as @e[type=minecraft:text_display,tag={tag}] run data merge entity @s {settings}',
                  f'execute in minecraft:{world} run data get entity @e[type=minecraft:text_display,tag={tag},limit=1] text',
                  f'execute in minecraft:{world} run forceload remove {int(x)} {int(z)}']
    return lines


# 23/11: el Oceano se regenera cada 3 dias (borra regiones) y el acertijo desaparecia. Guardia en Skript: cada
# 30 s, si hay alguien cerca (chunk cargado), lo vuelve a poner si falta. Sirve para cualquier mundo que se regenere.
GUARDIA = ()


def guardia():
    L = ['# Generado por hologramas_mazmorras.py (23/11): hologramas que vuelven solos si el mundo se regenera.', '',
         'on load:', '    # Acertijos de mazmorras retirados.', '    stop']
    for h in RIDDLES + HINTS:
        if h['tag'] not in GUARDIA:
            continue
        world = h.get('world', 'cavernas'); x, y, z = h['pos']
        summon = [c for c in commands([h]) if ' summon ' in c][0]
        summon = summon.replace(f'execute in minecraft:{world} unless entity @e[type=minecraft:text_display,tag={h["tag"]}]',
                                f'execute in minecraft:{world} positioned {x} {y} {z} unless entity @e[type=minecraft:text_display,tag={h["tag"]},distance=..4]')
        L += [f'    set {{_w}} to world("{world}")', '    if {_w} is set:',
              f'        set {{_l}} to location({x}, {y}, {z}, {{_w}})', '        set {_cerca} to false',
              '        loop all players in {_w}:', '            if distance between loop-player and {_l} < 64:',
              '                set {_cerca} to true',
              '        if {_cerca} is true:',
              '            execute console command "' + summon.replace('"', '""') + '"']
    return chr(10).join(L) + chr(10)


if __name__=='__main__':
    (ROOT/'build/mapas_exploracion/astral_hologramas.sk').write_text(guardia(),encoding='utf-8')
    path=ROOT/'build/mapas_exploracion/pistas-minas.txt'
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text('\n'.join(commands())+'\n',encoding='utf-8')
    private=ROOT/'.local/mapas/astral-nuevos/pistas-minas.json'
    private.parent.mkdir(parents=True,exist_ok=True)
    private.write_text(json.dumps(commands(),ensure_ascii=False),encoding='utf-8')
    desert=commands([h for h in HINTS if h.get('world')=='exp_desierto'])
    (path.parent/'pistas-tumba.txt').write_text('\n'.join(desert)+'\n',encoding='utf-8')
    (private.parent/'pistas-tumba.json').write_text(json.dumps(desert,ensure_ascii=False),encoding='utf-8')
    riddles=commands(RIDDLES)
    (path.parent/'acertijos.txt').write_text('\n'.join(riddles)+'\n',encoding='utf-8')
    print(path)
