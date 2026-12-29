"""Compila exclusivamente codigo propio con un JDK y librerias Paper locales."""
import argparse
import os
from pathlib import Path
import subprocess
import zipfile
import yaml

ROOT=Path(__file__).resolve().parents[1]


def lag_groups():
    groups=set()
    for path in (ROOT/'build/lag-02-12/zzzz-AstralRPG-Lag.zip',
                 ROOT/'build/stellarity/AstralStellarity-Compat.zip',
                 ROOT/'.local/incendium/AstralIncendium-Compat.zip'):
        with zipfile.ZipFile(path) as z:
            groups.update(z.read('astral-lag-groups.txt').decode().splitlines())
    return '\n'.join(sorted(groups))+'\n'


def build_mounts(jdk, server):
    """Actualiza solo monturas sobre el JAR existente, sin integrar recursos de otras tareas."""
    import tempfile
    target=Path(tempfile.mkdtemp(prefix='monturas-moverse-',dir=ROOT/'.local'))
    dest=ROOT/'build/runtime/AstralDecor.jar'
    jars=list((server/'libraries').rglob('*.jar')) + list((server/'versions').rglob('*.jar')) + [server/'plugins/bettermodel.jar',server/'plugins/mythicmobs.jar',dest]
    subprocess.run([str(jdk/('java.exe' if os.name=='nt' else 'java')), '-m','jdk.compiler/com.sun.tools.javac.Main',
        '-encoding','UTF-8','-source','25','-target','25','-classpath',os.pathsep.join(map(str,jars)),
        '-d',str(target),str(ROOT/'datapack-src/runtime/AstralMounts.java')],check=True)
    with zipfile.ZipFile(dest) as z:
        content={n:z.read(n) for n in z.namelist() if not n.startswith('astral/AstralMounts')}
    import re
    if not re.search(rb'(?m)^version: 1\.25\.(?:[789]|10)\r?$',content['plugin.yml']):
        raise ValueError('La actualizacion de monturas necesita AstralDecor 1.25.7 a 1.25.10')
    # 1.25.10 (05/12): conserva PvP y agrega requisitos de fabricacion T6+.
    content['plugin.yml']=re.sub(rb'(?m)^version: 1\.25\.(?:[789]|10)',b'version: 1.25.10',content['plugin.yml'])
    from minijuegos import arena_worlds
    from gameplay import PVP_SURVIVAL
    content['spell-arenas.txt']='\n'.join((*arena_worlds(), *PVP_SURVIVAL)).encode()
    for p in (target/'astral').glob('AstralMounts*.class'):
        content[p.relative_to(target).as_posix()]=p.read_bytes()
    with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
        for name,body in sorted(content.items()):
            z.writestr(zipfile.ZipInfo(name,(2026,12,2,0,0,0)),body)
    print(dest)


def build(jdk,server):
    target=ROOT/'.local/tanda4b-classes'
    target.mkdir(parents=True,exist_ok=True)
    jars=list((server/'libraries').rglob('*.jar')) + list((server/'versions').rglob('*.jar')) + [server/'plugins/bettermodel.jar',server/'plugins/mythicmobs.jar']
    if not jars:
        raise FileNotFoundError('Faltan dependencias Paper locales')
    compiler = [str(jdk/('java.exe' if os.name=='nt' else 'java')), '-m','jdk.compiler/com.sun.tools.javac.Main']
    subprocess.run([*compiler, '-encoding','UTF-8','-source','25','-target','25',
        '-classpath',os.pathsep.join(str(p) for p in jars),'-d',str(target),str(ROOT/'datapack-src/runtime/AstralDecor.java'),str(ROOT/'datapack-src/runtime/AstralMerchant.java'),str(ROOT/'datapack-src/runtime/AstralMounts.java'),str(ROOT/'datapack-src/runtime/AstralEntityWorlds.java'),str(ROOT/'datapack-src/runtime/AstralGacha.java'),str(ROOT/'datapack-src/runtime/AstralSpell.java')],check=True)
    dest=ROOT/'build/runtime/AstralDecor.jar'; dest.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('astral-lag-groups.txt',lag_groups())
        from minijuegos import arena_worlds
        # 05/12 (dueno): hechizos de bastones tambien contra jugadores en el PvP del Survival.
        from gameplay import PVP_SURVIVAL
        z.writestr('spell-arenas.txt','\n'.join((*arena_worlds(), *PVP_SURVIVAL)))
        from correcciones_goblin import MERCHANT, MERCHANT_SPECIAL
        z.writestr('mercader.json',__import__('json').dumps({iid:{'price':p,'stock':s,**MERCHANT_SPECIAL.get(iid,{})} for iid,p,s in MERCHANT}))
        from tanda_xp import XP, SUERTE_SEGUNDOS
        from gacha_balance import luck_data
        from balance_equipo import ASURA_GOLPES, ASURA_EXTRA, ASURA_CURA, CARNIVORA_CURA_BAJA
        from lobby import gacha_catalog
        import json
        z.writestr(zipfile.ZipInfo('consumibles.json',(2026,11,16,0,0,0)),json.dumps({'xp':XP,'suerte_segundos':SUERTE_SEGUNDOS,**luck_data()}))
        z.writestr(zipfile.ZipInfo('manzanas.json',(2026,11,21,0,0,0)),json.dumps(__import__('manzanas').runtime_data()))
        z.writestr(zipfile.ZipInfo('gachas.json',(2026,12,29,0,0,0)),json.dumps(gacha_catalog(),ensure_ascii=False))
        z.writestr('balance.json',json.dumps(dict(asura_golpes=ASURA_GOLPES,asura_extra=ASURA_EXTRA,asura_cura=ASURA_CURA,carnivora_cura=CARNIVORA_CURA_BAJA,
                                                 peluche=__import__('economia').plata(1000))))
        for p in sorted((target/'astral').glob('Astral*.class')):
            z.writestr(zipfile.ZipInfo(p.relative_to(target).as_posix(),(2026,11,10,0,0,0)),p.read_bytes())
        z.writestr(zipfile.ZipInfo('mesa.json',(2026,11,10,0,0,0)), (ROOT/'build/runtime/mesa.json').read_bytes())
        z.writestr(zipfile.ZipInfo('plugin.yml',(2026,11,10,0,0,0)), 'name: AstralDecor\nversion: 1.26.1\nmain: astral.AstralDecor\napi-version: \'26.1.2\'\nsoftdepend: [CrazyCrates, WorldGuard, MythicMobs, BetterModel, Vault, EconomyShopGUI, AuthMe, SkinsRestorer, AuraSkills]\ncommands:\n  astralmount:\n    description: Interaccion interna de monturas\n  astralchill:\n    description: Golpe helado interno\n  astralblink:\n    description: Teletransporte interno en el mismo mundo (solo consola)\n  astralmercader:\n    description: Visitas OP y compra interna del Goblin Mercader\n  astralgacha:\n    description: Tirada interna de consola\n  gachafiltro:\n    description: Filtro auto-eliminar de premios en las gachas\n    usage: /gachafiltro [armas|monturas|cosmeticos|publico|estado]\n  astralcosmetic:\n    usage: /astralcosmetic <sombrero> <clave|quitar>\n')
        from mobs.tanda3c import NPC_MODELOS, MAQUINAS, MAZMORRAS
        models={mid:'astral_npc_'+name for mid,name in NPC_MODELOS.items()}
        skills={mid:'AST_NPC_'+name for mid,name in NPC_MODELOS.items()}
        for mid in MAQUINAS:
            models[mid]=mid; skills[mid]='AST_MODELO_'+mid
        for suffix in ('venta','mina_venta','bosque_venta'):
            mid='astral_npc_'+suffix; models[mid]='astral_vendedor'; skills[mid]='AST_VENDEDOR_PRIVADO'
        for dungeon in MAZMORRAS:
            for mid,name in [('astral_npc_'+dungeon,'bruja'),('astral_'+dungeon+'_guia','mago')]:
                models[mid]='astral_npc_'+name; skills[mid]='AST_NPC_'+name
        from cosmeticos_catalogo import catalog
        cosmetics={kind:{key:model for k,key,_,_,model in catalog() if k==kind} for kind in ('sombrero','alas','espalda')}
        config={'skins-after-login':True,'gacha-filtro-publico':False,'gacha-filtro-probadores':['ByTrainx'],'cosmetics':cosmetics,'npc-models':models,'npc-skills':skills,'hidden-npcs':['astral_npc_'+d for d in MAZMORRAS]}
        z.writestr(zipfile.ZipInfo('config.yml',(2026,11,10,0,0,0)),yaml.safe_dump(config,sort_keys=False))
    print(dest)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jdk',required=True,type=Path,help='Carpeta bin del JDK 25')
    parser.add_argument('--server',required=True,type=Path)
    parser.add_argument('--mounts-only',action='store_true')
    args=parser.parse_args()
    (build_mounts if args.mounts_only else build)(args.jdk.resolve(),args.server.resolve())
