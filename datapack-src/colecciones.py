"""E2: catálogo, runtime e interfaz; no regenera salidas de otras tandas."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import zipfile
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/colecciones'
THRESHOLDS = [50, 100, 250, 1000, 2500, 5000, 10000, 25000, 50000, 100000]
BEST = [1, 10, 50, 100, 250, 500, 1000, 2500, 5000, 10000, 15000, 25000, 50000, 75000, 100000]
# Sólo mobs hostiles (y jefes) para el Bestiario; sin pasivos ni neutrales que no atacan.
VANILLA_NAMES = dict(line.split('=',1) for line in '''BLAZE=Blaze
BOGGED=Esqueleto pantanoso
BREEZE=Breeze
CAVE_SPIDER=Araña de cueva
CREAKING=Crujidor
CREEPER=Creeper
DROWNED=Ahogado
ELDER_GUARDIAN=Guardián anciano
ENDER_DRAGON=Dragón del End
ENDERMAN=Enderman
ENDERMITE=Endermite
EVOKER=Evocador
GHAST=Ghast
GUARDIAN=Guardián
HOGLIN=Hoglin
HUSK=Zombi momificado
ILLUSIONER=Ilusionista
MAGMA_CUBE=Cubo de magma
PHANTOM=Fantasma
PIGLIN=Piglin
PIGLIN_BRUTE=Piglin bruto
PILLAGER=Saqueador
RAVAGER=Devastador
SHULKER=Shulker
SILVERFISH=Lepisma
SKELETON=Esqueleto
SLIME=Slime
SPIDER=Araña
STRAY=Esqueleto glacial
VEX=Ánima
VINDICATOR=Vindicador
WARDEN=Warden
WITCH=Bruja
WITHER=Wither
WITHER_SKELETON=Esqueleto Wither
ZOGLIN=Zoglin
ZOMBIE=Zombi
ZOMBIE_VILLAGER=Aldeano zombi
ZOMBIFIED_PIGLIN=Piglin zombificado'''.splitlines())
MYTHIC_NON_HOSTILE = {'astral_grillo','astral_chocobo','astral_escarabajo','astral_lagarto','astral_ave','astral_pterodactilo'}

# Nombres limpios en español para mobs Mythic propios y jefes con nombre propio.
MYTHIC_CLEAN_NAMES = {
    'astral_abejorro': 'Escarabajo Acorazado',
    'astral_arana': 'Araña Amatista',
    'astral_cangrejo': 'Cangrejo Ermitaño Gigante',
    'astral_cangrejo_ancestral': 'Cangrejo Ancestral',
    'astral_cara': 'Cara Voladora',
    'astral_cav_golem_amatista': 'Gólem de Amatista',
    'astral_cav_golem_jade': 'Gólem de Jade',
    'astral_cav_golem_onix': 'Gólem de Ónix',
    'astral_cav_golem_rubi': 'Gólem de Rubí',
    'astral_cav_golem_zafiro': 'Gólem de Zafiro',
    'astral_cav_jefe_amatista': 'Guardián de Amatista',
    'astral_cav_jefe_corazon': 'Corazón de Ónix',
    'astral_cav_jefe_jade': 'Guardián de Jade',
    'astral_cav_jefe_rubi': 'Guardián de la Forja',
    'astral_cav_jefe_zafiro': 'Guardián del Lago',
    'astral_chaman': 'Chamán del Pantano',
    'astral_chaman_ancestral': 'Gran Chamán Ancestral',
    'astral_creeper_nuclear': 'Creeper Nuclear',
    'astral_cumbre_yeti': 'Yeti de las Cumbres',
    'astral_espantapajaros': 'Espantapájaros Maldito',
    'astral_fosa_cangrejo': 'Cangrejo de la Fosa',
    'astral_goblin': 'Goblin',
    'astral_golem_bosque': 'Gólem del Bosque',
    'astral_golem_cristal': 'Gólem de Cristal',
    'astral_golem_forja': 'Gólem de la Forja',
    'astral_golem_forja_ancestral': 'Coloso de la Forja Ancestral',
    'astral_golem_hielo': 'Gólem de Hielo',
    'astral_mapache': 'Mapache Rabioso',
    'astral_mina_guardian': 'Coloso Musgoso',
    'astral_momia': 'Momia Ancestral',
    'astral_momia_ancestral': 'Faraón Ancestral',
    'astral_nave_capitan': 'Capitán del Vacío',
    'astral_nave_timonel': 'Timonel del Vacío',
    'astral_pinguino': 'Pingüino de Hielo',
    'astral_planta_salvaje': 'Planta Carnívora',
    'astral_santuario_trainx': 'Trainx',
    'astral_tumba_momia': 'Momia de la Tumba',
    'astral_vac_acechador': 'Acechador Estelar',
    'astral_vac_coloso': 'Coloso Estelar',
    'astral_vac_golem': 'Gólem de Meteorito',
    'astral_vac_ojo': 'Ojo del Vacío',
    'astral_yeti': 'Yeti de las Cumbres',
    'astral_yeti_ancestral': 'Yeti Ancestral',
}

# Variantes de mazmorra/santuario/oleada (adds, minis, ecos, copias) -> mob base canónico
MYTHIC_ALIAS_EXACT = {
    'astral_santuario_add_arquero': 'vanilla_skeleton',
    'astral_santuario_add_guardian': 'vanilla_skeleton',
    'astral_santuario_add_nigromante': 'vanilla_skeleton',
    'astral_santuario_add_momia': 'vanilla_husk',
    'astral_santuario_add_rescoldo': 'vanilla_wither_skeleton',
    'astral_santuario_chaman_eco': 'mythic_astral_chaman_ancestral',
    'astral_santuario_coloso_musgoso_eco': 'mythic_astral_mina_guardian',
    'astral_santuario_golem_forja_eco': 'mythic_astral_golem_forja_ancestral',
    'astral_santuario_momia_eco': 'mythic_astral_momia_ancestral',
    'astral_santuario_yeti_eco': 'mythic_astral_yeti_ancestral',
    'astral_bosque_chaman': 'mythic_astral_chaman',
    'astral_bosque_planta': 'mythic_astral_planta_salvaje',
    'astral_forja_golem_forja': 'mythic_astral_golem_forja',
    'astral_nave_cria': 'vanilla_endermite',
    'astral_nave_ojo': 'vanilla_vex',
    'astral_cav_arana': 'mythic_astral_arana',
    'astral_cangrejo_mini': 'mythic_astral_cangrejo',
    'astral_chaman_mini': 'mythic_astral_chaman',
    'astral_golem_forja_mini': 'mythic_astral_golem_forja',
    'astral_momia_mini': 'mythic_astral_momia',
    'astral_yeti_mini': 'mythic_astral_yeti',
    'astral_abejorro_elite': 'mythic_astral_abejorro',
    'astral_arana_elite': 'mythic_astral_arana',
    'astral_cangrejo_elite': 'mythic_astral_cangrejo',
    'astral_cara_elite': 'mythic_astral_cara',
    'astral_espantapajaros_elite': 'mythic_astral_espantapajaros',
}


def canonical_mythic(mid):
    """Mapea variantes de mazmorra/oleada/mini/add a su mob base del Bestiario; None si es entrada propia."""
    if mid in MYTHIC_ALIAS_EXACT:
        return MYTHIC_ALIAS_EXACT[mid]
    if mid.startswith('astral_esq_'):
        return 'vanilla_skeleton'
    for base in ('astral_golem_bosque', 'astral_golem_cristal', 'astral_golem_hielo'):
        if mid.startswith(base + '_'):
            return 'mythic_' + base
    return None


def catalog():
    rows = {}
    def add(key, name, cat, stat, materials=(), divisor=1):
        rows[key] = dict(name=name, category=cat, statistic=stat, materials=list(materials),
                         thresholds=[max(1, x // divisor) for x in THRESHOLDS])
    for key, name in [('coal','Carbón'), ('copper','Cobre'), ('iron','Hierro'), ('gold','Oro'),
                      ('redstone','Redstone'), ('lapis','Lapislázuli'), ('diamond','Diamante'), ('emerald','Esmeralda'), ('quartz','Cuarzo')]:
        mats = [key.upper() + '_ORE', 'DEEPSLATE_' + key.upper() + '_ORE'] if key != 'quartz' else ['NETHER_QUARTZ_ORE']
        if key == 'gold': mats += ['NETHER_GOLD_ORE']
        add(key, name, 'mineria', 'MINE_BLOCK', mats, 10 if key in ('diamond','emerald') else 1)
    for key, name, mat, div in [('netherite','Escombros ancestrales','ANCIENT_DEBRIS',50), ('amethyst','Amatista','AMETHYST_CLUSTER',5), ('obsidian','Obsidiana','OBSIDIAN',5)]:
        add(key,name,'mineria','MINE_BLOCK',[mat],div)
    add('minas_astrales','Minas Astrales','mineria','CUSTOM')
    for key in ('oak','spruce','birch','jungle','acacia','dark_oak','mangrove','cherry','pale_oak','crimson','warped','bamboo'):
        names = dict(oak='Roble',spruce='Abeto',birch='Abedul',jungle='Jungla',acacia='Acacia',dark_oak='Roble oscuro',mangrove='Mangle',cherry='Cerezo',pale_oak='Roble pálido',crimson='Carmesí',warped='Distorsionada',bamboo='Bambú')
        suffix = '_STEM' if key in ('crimson','warped') else '_BLOCK' if key == 'bamboo' else '_LOG'
        add(key,names[key],'bosque','MINE_BLOCK',[key.upper()+suffix])
    add('bosque_astral','Bosque Astral','bosque','CUSTOM')
    for key, name in [('cod','Bacalao'),('salmon','Salmón'),('tropical_fish','Pez tropical'),('pufferfish','Pez globo')]:
        add(key,name,'pesca','PICKUP',[key.upper()],5)
    add('capturas','Capturas con caña','pesca','FISH_CAUGHT',(),5)
    for key,name in [('rotten_flesh','Carne podrida'),('bone','Huesos'),('string','Hilo'),('gunpowder','Pólvora'),('ender_pearl','Perlas de Ender'),('blaze_rod','Varas de blaze'),('slime_ball','Slime')]:
        add(key,name,'caceria','PICKUP',[key.upper()],5)
    for key,name in [('wheat','Trigo'),('carrot','Zanahoria'),('potato','Papa'),('pumpkin','Calabaza'),('melon_slice','Melón'),('sugar_cane','Caña'),('nether_wart','Verrugas'),('cocoa_beans','Cacao')]:
        add(key,name,'cultivos','PICKUP',[key.upper()])
    # IDs de drops propios desde el registro, nunca por nombre visible del objeto.
    from sets_armadura import registry
    b = registry()
    for iid, it in b.ITEMS.items():
        if any(x in iid for x in ('fragmento','esencia','nucleo')):
            add('astral_'+iid, iid.replace('_',' ').capitalize(), 'caceria','CUSTOM',(),10)
    mobs = {}
    aliases = {}
    for file in sorted((ROOT / 'build/mythicmobs/mobs').glob('*.yml')):
        for mid, row in (yaml.safe_load(file.read_text(encoding='utf8')) or {}).items():
            if not isinstance(row,dict) or mid in MYTHIC_NON_HOSTILE or any(x in mid for x in ('pet_','npc_','vendedor','estatua','montura','invocacion')): continue
            if row.get('Options',{}).get('Invincible') or row.get('Type') in ('VILLAGER','ARMOR_STAND','ITEM_DISPLAY','HORSE','SKELETON_HORSE','PARROT'): continue
            target = canonical_mythic(mid)
            if target is not None:
                aliases['mythic_'+mid] = target
                continue
            disp = str(row.get('Display','') or '')
            import re as _re
            clean_disp = _re.sub(r'&[0-9a-fk-orx]', '', disp, flags=_re.I).strip()
            name = MYTHIC_CLEAN_NAMES.get(mid) or clean_disp or mid.replace('astral_','').replace('_',' ').capitalize()
            mobs['mythic_'+mid] = dict(name=name, internal=mid)
    return rows, mobs, aliases


def ui_assets():
    from PIL import ImageDraw
    from adventure_ui import panel
    from services_ui import outlined, glyph_parts, png, picture_card
    # Marco propio reutilizando el arte del Atlas del proyecto; fuente separada, sin pisar default.json.
    im = panel('principal')
    d = ImageDraw.Draw(im)
    d.rectangle((24,30,199,55),fill='#151f35')
    outlined(im,'COLECCIONES Y BESTIARIO',(112,38))
    d.rectangle((24,56,199,166),fill='#151f35')
    for row in range(1,5):
        for col in range(9):
            x,y = 31+col*18,57+row*18
            d.rectangle((x,y,x+17,y+17),fill=(0,0,0,0),outline='#625233')
    files, providers = {}, []
    advances = {'\ue900':-32,'\ue904':32}
    for n, ((part, ascent),char,back) in enumerate(zip(glyph_parts(im,56),('\ue901','\ue903'),('\ue902','\ue905'))):
        path=f'font/e2/frame_{n}.png'
        files['assets/astral/textures/'+path]=png(part)
        providers.append(dict(type='bitmap',file='astral:'+path,height=part.height,ascent=ascent,chars=[char]))
        advances[back]=-(part.getbbox()[2]+1)
    providers.append(dict(type='space',advances=advances))
    files['assets/astral/font/e2.json']=json.dumps(dict(providers=providers)).encode()
    cards=[('mineria','MINERIA','expediciones_mina'),('bosque','BOSQUE','expediciones_bosque'),('pesca','PESCA','expediciones_cumbre'),('caceria','CACERIA','mazmorras_tumba'),('cultivos','CULTIVOS','expediciones_bosque'),('bestiario','BESTIARIO','mazmorras_santuario')]
    for key,caption,art in cards:
        card=picture_card(caption,'PROGRESO',art,(54,36))
        # Una tarjeta ocupa 3x2 casillas, cada fragmento conserva su posición.
        for r in range(2):
            for c in range(3):
                name=f'{key}_{r}_{c}'
                files[f'assets/astral/textures/e2/{name}.png']=png(card.crop((c*18,r*18,c*18+18,r*18+18)).resize((72,72)))
                files[f'assets/astral/models/item/e2/{name}.json']=json.dumps(dict(parent='minecraft:item/generated',textures={'layer0':f'astral:e2/{name}'})).encode()
                files[f'assets/astral/items/e2/{name}.json']=json.dumps({'model':{'type':'minecraft:model','model':f'astral:item/e2/{name}'}}).encode()
    import io
    from PIL import Image
    preview=im.copy()
    for n,(key,_,_) in enumerate(cards):
        for r in range(2):
            for c in range(3):
                part=Image.open(io.BytesIO(files[f'assets/astral/textures/e2/{key}_{r}_{c}.png'])).resize((18,18))
                preview.alpha_composite(part,(31+(n%3*3+c)*18,57+(n//3*2+1+r)*18))
    private=ROOT/'.local/e2-preview.png';preview.resize((672,840)).save(private)
    return files


def write_zip(path, files):
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for name,data in sorted(files.items()):
            info=zipfile.ZipInfo(name,(2026,12,7,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,data)


def guide_access(body):
    """Variante privada de la primera tarjeta de Guía; conserva todos sus clics normales."""
    import copy
    menu=yaml.safe_load(body)
    for key,value in list(menu['items'].items()):
        if key.endswith('_e2') or key+'_e2' in menu['items']: continue
        if value.get('slot') not in (0,1,2): continue
        v=copy.deepcopy(value);v['priority']=max(0,value.get('priority',1)-1)
        v.setdefault('view_requirement',{}).setdefault('requirements',{})['e2']={'type':'has permission','permission':'astral.colecciones.ver'}
        v.setdefault('lore',[]).append('&aShift + clic izquierdo: colecciones y bestiario.')
        v['shift_left_click_commands']=['[close]','[player] colecciones<delay=3>']
        value.setdefault('priority',1);menu['items'][key+'_e2']=v
    return yaml.safe_dump(menu,allow_unicode=True,sort_keys=False)


def delivery():
    text='# E2 — Colecciones y Bestiario (07/12/2026)\n\nPreparado, privado por defecto. Sin despliegue remoto ni publicación en R2.\n\n'
    text+='| Archivo local | Destino | SHA-256 |\n|---|---|---|\n'
    for name,dest in [('AstralColecciones.jar','plugins/AstralColecciones.jar'),('principal.yml','plugins/DeluxeMenus/gui_menus/principal.yml'),('guia_astral.yml','plugins/DeluxeMenus/gui_menus/guia_astral.yml'),('astral_rankings.sk','plugins/Skript/scripts/astral_rankings.sk'),('astral_colecciones.sk','plugins/Skript/scripts/astral_colecciones.sk')]:
        text+=f'| build/colecciones/{name} | {dest} | `{hashlib.sha256((OUT/name).read_bytes()).hexdigest()}` |\n'
    text+='''
El JAR incluye catálogo/config inicial. No instalar `catalogo.yml` como config sobre un estado existente:
conservar `plugins/AstralColecciones/config.yml` y `players/`. Requiere Java 25, Paper 26.1.2,
Vault con proveedor de economía, Skript, DeluxeMenus, LuckPerms y MythicMobs para sus integraciones.
Conservar los accesos y componentes de E1 existentes.

## Pack y condición previa

`build/colecciones/pack-delta.zip` es un delta propio: **no es un pack instalable**.
No se pudo verificar el SHA-1 remoto desde este proceso. Claude debe leer `resource-pack-sha1`
desde el panel y obtener el FINAL correspondiente, antes de armar el nuevo FINAL:

```text
python datapack-src/colecciones.py --jdk <bin-java25> --base-final <FINAL-instalado.zip> --base-sha1 <SHA1-del-panel>
```

El generador exige que el hash coincida, conserva cada entrada previa fuera del delta, y escribe:
`.local/terceros/AstralRPG-privado/build/entregas/e2-colecciones/AstralRPG-Textures-FINAL.zip`.
Los hashes de base y FINAL quedan en `build/colecciones/pack-base.json` (solo cuando se arma).
Claude sube ese FINAL a R2 según el procedimiento vigente, verifica su descarga pública y recién
entonces actualiza `resource-pack-sha1` al SHA-1 FINAL. No usar el ZIP público como base.

## Instalación pendiente

Confirmar desde el navegador el servidor principal (la documentación actual indica Empower; Aternos es copia).
En Aternos, si no admite instalar el JAR propio, informar ese bloqueo; no usar APIs privadas.
Respaldar solamente los destinos de la tabla y los datos E2 si ya existen. No sustituir mundos.
Nunca usar Worlds > Upload en world. No subir fixtures, logs ni plugins de prueba.

Instalar los cinco archivos y el FINAL coordinando **apagado y reinicio completo** con el dueño,
en el reinicio diario o cuando lo autorice. No usar PlugMan ni `/reload` para el JAR nuevo.
Tras arrancar: revisar consola, `plugins`, `version AstralColecciones`, `colecciones publico no`.
Los YAML/Skript solos admiten `dm reload`, `skript reload astral_rankings` y
`skript reload astral_colecciones`; para la primera instalación usar reinicio completo.

Mantener `/colecciones publico no`. No abrir al público ni anunciar en Discord.
No requiere datapack de juego nuevo, cambios de tier ni reemplazar mapas.

## Probar en /sala

- `/modo admin`, `/sala`, `/colecciones`, `/bestiario`: marco, tarjetas, barras, premios y paginación.
- `/menu`: Shift + clic izquierdo sobre Guía; clic normal y derecho E1 siguen funcionando.
- Guía: Shift + clic izquierdo en la primera tarjeta abre E2; las recetas siguen abriendo normalmente.
- Verificar con otra cuenta sin acceso, incluso OP: no hay menú, premios ni bonus mientras sea privado.
- Comparar menas/drops/bajas históricos; salir y entrar: el total no aumenta por reconectar.
- Romper en Minas/Bosque: colección general aumenta por el ranking exactamente una vez.
- Matar vanilla, criatura Mythic, jefe ancestral y jefe externo: cada ID separado, sin anuncios globales.
- Golpe recibido con Defensa y bestiario: ratio Hypixel; volver a probar con el conjunto remoto de plugins.
- Al máximo, `/titulos` y `/trofeos` muestran enlace para equipar el título; `/titulo quitar` lo retira.
- Vault: reclamar plata abriendo colección y reconectar; no vuelve a cobrar el mismo nivel.

Detalle de fórmulas, API y límites: `docs/COLECCIONES.md`. Ensayo local: `build/colecciones/pruebas.json`.
La prueba local no sustituye el render del cliente ni la revisión del conjunto remoto en /sala.
'''
    (ROOT/'build/deploy/e2-colecciones.md').write_text(text,encoding='utf8')


def build(jdk, server, base_final=None, base_sha1=None):
    if base_final and (not base_sha1 or hashlib.sha1(base_final.read_bytes()).hexdigest()!=base_sha1.lower()):
        raise ValueError('El FINAL base debe coincidir con --base-sha1 leído del panel.')
    OUT.mkdir(parents=True,exist_ok=True)
    rows,mobs,aliases=catalog()
    from minijuegos import arena_worlds, parkour_worlds
    cfg=dict(publico=False,collections=rows,bestiary=mobs,bestiary_aliases=aliases,best_thresholds=BEST,vanilla_names=VANILLA_NAMES,
             excluded_worlds=list(dict.fromkeys((*arena_worlds(),*parkour_worlds()))))
    text=yaml.safe_dump(cfg,allow_unicode=True,sort_keys=False)
    (OUT/'catalogo.yml').write_text(text,encoding='utf8')
    classes=ROOT/'.local/colecciones-classes';classes.mkdir(parents=True,exist_ok=True)
    jars=[*(server/'libraries').rglob('*.jar'),*(server/'plugins').glob('*.jar')]
    subprocess.run([str(jdk/'java.exe' if os.name=='nt' else jdk/'java'),'-m','jdk.compiler/com.sun.tools.javac.Main','-encoding','UTF-8','-nowarn','-classpath',os.pathsep.join(map(str,jars)),'-d',str(classes),str(ROOT/'datapack-src/runtime/AstralColecciones.java')],check=True)
    files={p.relative_to(classes).as_posix():p.read_bytes() for p in (classes/'astral').glob('AstralColecciones*.class')}
    files['config.yml']=text
    files['plugin.yml']="name: AstralColecciones\nversion: 1.0.3\nmain: astral.AstralColecciones\napi-version: '26.1.2'\nsoftdepend: [MythicMobs, Vault, LuckPerms]\ncommands:\n  colecciones: {}\n  bestiario: {}\npermissions:\n  astral.colecciones.admin:\n    default: op\n  astral.colecciones.ver:\n    default: false\n"
    write_zip(OUT/'AstralColecciones.jar',files)
    assets=ui_assets();write_zip(OUT/'pack-delta.zip',assets)
    if base_final:
        with zipfile.ZipFile(base_final) as z: final={n:z.read(n) for n in z.namelist()}
        final.update(assets)
        dest=ROOT/'.local/terceros/AstralRPG-privado/build/entregas/e2-colecciones/AstralRPG-Textures-FINAL.zip'
        dest.parent.mkdir(parents=True,exist_ok=True);write_zip(dest,final)
        (OUT/'pack-base.json').write_text(json.dumps(dict(base_sha1=hashlib.sha1(base_final.read_bytes()).hexdigest(),final_sha1=hashlib.sha1(dest.read_bytes()).hexdigest()),indent=2)+'\n')
    # Regenerar solo los dos archivos propios que tienen hooks E2.
    import rankings
    (OUT/'astral_rankings.sk').write_text(rankings.skript(),encoding='utf8')
    import guia_cofre
    guides=guia_cofre.menus()
    for name in ('guia_astral','guia_astral_n'):
        if name in guides:
            (OUT/(name+'.yml')).write_text(guide_access(guides[name]),encoding='utf8')
    bridge='''# Generado por colecciones.py. El total semanal es un mínimo histórico, no un total de toda la vida.
on join:
    wait 5 seconds
    player has permission "astral.colecciones.ver"
    loop "minas" and "bosque":
        set {_r} to loop-value
        set {_n} to {astral.rk.sem::%{_r}%::%uuid of player%}
        if {_n} is not set:
            set {_n} to 0
        execute console command "colecciones ranking %name of player% %{_r}% semilla %{_n}%"

command /e2titulolimpiar <player>:
    executable by: console
    trigger:
        delete {astral.rk.equipado::%uuid of arg-1%}
'''
    (OUT/'astral_colecciones.sk').write_text(bridge,encoding='utf8')
    from menus import principal_menu
    import copy
    menu=yaml.safe_load(principal_menu())
    # Conservar los accesos E1 usando su salida actual cuando existe.
    e1=ROOT/'build/sets-armadura/principal.yml'
    if e1.exists(): menu=yaml.safe_load(e1.read_text(encoding='utf8'))
    for key,value in list(menu['items'].items()):
        if key!='guia' and not key.startswith('guia_'): continue
        v=copy.deepcopy(value);v['priority']=max(0,value.get('priority',1)-1)
        v.setdefault('view_requirement',{}).setdefault('requirements',{})['e2']={'type':'has permission','permission':'astral.colecciones.ver'}
        v['lore']+=['&aShift + clic izquierdo: colecciones y bestiario.']
        v['shift_left_click_commands']=['[close]','[player] colecciones<delay=3>']
        menu['items'][key+'_e2']=v
    (OUT/'principal.yml').write_text(yaml.safe_dump(menu,allow_unicode=True,sort_keys=False),encoding='utf8')
    delivery()
    print('E2: '+str(OUT))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--jdk',type=Path,required=True);ap.add_argument('--server',type=Path,default=ROOT/'.local/testsrv')
    ap.add_argument('--base-final',type=Path)
    ap.add_argument('--base-sha1')
    a=ap.parse_args();build(a.jdk.resolve(),a.server.resolve(),a.base_final.resolve() if a.base_final else None,a.base_sha1)
