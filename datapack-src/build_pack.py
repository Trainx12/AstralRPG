# -*- coding: utf-8 -*-
"""
Arma el resource pack AstralRPG-Textures a partir de tu pack original.
Uso: python build_pack.py <carpeta donde esta descomprimido tu pack (la que tiene assets/)>
Salida: ../build/AstralRPG-Textures.zip
"""
import json
import os
import sys
import zipfile
from pathlib import Path

from textures import MATERIAL_TEX, BLOCK_ITEMS, WEAPON_TEX, BOW_TEX, GEN_WEAPON, GEN_ITEM, ARMOR_SETS_TEX, ARMOR_ITEMS

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1]
OUT = os.path.join(HERE, "..", "build", "AstralRPG-Textures.zip")
RES_FORMAT = 84  # Minecraft 26.1.x

files = {}


def put_json(path, obj):
    files[path] = json.dumps(obj, indent=1).encode("utf-8")


def copy(src_rel, dst_rel=None):
    with open(os.path.join(SRC, src_rel), "rb") as f:
        files[dst_rel or src_rel] = f.read()


def model_ref(m):
    return {"type": "minecraft:model", "model": m}


# Arte final propio de los premios privados de la Nave.
from navepremios import ASSET_PATHS as NAVE_PREMIOS_ASSETS
for _nave_path in NAVE_PREMIOS_ASSETS:
    copy(_nave_path)
# Variantes publicas; los equipment privados se generan solo en deploy_navepremios.
for _nave_variant in sorted(Path(SRC).glob('assets/astral/equipment/*_vacio.json')):
    copy(_nave_variant.relative_to(Path(SRC)).as_posix())


# Materiales
for iid, tex in MATERIAL_TEX.items():
    copy(f"assets/astral/textures/item/{tex}.png")
    put_json(f"assets/astral/models/item/{iid}.json",
             {"parent": "minecraft:item/generated", "textures": {"layer0": f"astral:item/{tex}"}})
    put_json(f"assets/astral/items/{iid}.json", {"model": model_ref(f"astral:item/{iid}")})

# Madera estelar (modelo de bloque)
bm = os.path.join(SRC, "assets/astral/models/block")
for f in os.listdir(bm):
    copy(f"assets/astral/models/block/{f}")
bt = os.path.join(SRC, "assets/astral/textures/block")
for f in os.listdir(bt):
    copy(f"assets/astral/textures/block/{f}")
for iid, m in BLOCK_ITEMS.items():
    put_json(f"assets/astral/items/{iid}.json", {"model": model_ref(m)})

# Armas (en la mano como herramienta)
for iid, tex in WEAPON_TEX.items():
    copy(f"assets/armasrpg/textures/item/{tex}.png")
    put_json(f"assets/astral/models/item/{iid}.json",
             {"parent": "minecraft:item/handheld", "textures": {"layer0": f"armasrpg:item/{tex}"}})
    put_json(f"assets/astral/items/{iid}.json", {"model": model_ref(f"astral:item/{iid}")})

# Bastones de Mago en 3D con brillo animado (varitas3d.py); reemplazan el modelo plano
from varitas3d import assets as wand_assets
files.update(wand_assets())

# Arcos con animacion
for iid, tex in BOW_TEX.items():
    for suf in ("", "_pulling_0", "_pulling_1", "_pulling_2"):
        copy(f"assets/armasrpg/textures/item/{tex}{suf}.png")
        put_json(f"assets/astral/models/item/{iid}{suf}.json",
                 {"parent": "minecraft:item/bow", "textures": {"layer0": f"armasrpg:item/{tex}{suf}"}})
    put_json(f"assets/astral/items/{iid}.json", {"model": {
        "type": "minecraft:condition", "property": "minecraft:using_item",
        "on_false": model_ref(f"astral:item/{iid}"),
        "on_true": {"type": "minecraft:range_dispatch", "property": "minecraft:use_duration", "scale": 0.05,
                    "entries": [{"threshold": 0.65, "model": model_ref(f"astral:item/{iid}_pulling_1")},
                                {"threshold": 0.9, "model": model_ref(f"astral:item/{iid}_pulling_2")}],
                    "fallback": model_ref(f"astral:item/{iid}_pulling_0")}}})

# Texturas generadas (gen_textures.py)
def _reserva(iid):
    """Armadura T6-T10: en el pack publico se ve como el T5 de su clase (el FINAL privado la reemplaza)."""
    if iid in ARMOR_ITEMS:
        s_id, t, piece = iid.split("_")
        if int(t) >= 6:
            return f"{s_id}_5_{piece}"
    return None


for iid in GEN_WEAPON + GEN_ITEM + ARMOR_ITEMS:
    if _reserva(iid):
        put_json(f"assets/astral/items/{iid}.json", {"model": model_ref(f"astral:item/{_reserva(iid)}")})
        continue
    copy(f"assets/astral/textures/item/gen/{iid}.png")
    parent = "minecraft:item/handheld" if iid in GEN_WEAPON else "minecraft:item/generated"
    put_json(f"assets/astral/models/item/{iid}.json", {"parent": parent, "textures": {"layer0": f"astral:item/gen/{iid}"}})
    put_json(f"assets/astral/items/{iid}.json", {"model": model_ref(f"astral:item/{iid}")})
# Guadanas en 3D (guadanas3d.py); van despues de las texturas planas para reemplazarlas
from guadanas3d import assets as scythe_assets
files.update(scythe_assets())
# Espadas, hachas, Guantes de Puno Meteoro y arcos en 3D (armas3d.py)
from armas3d import assets as weapon3d_assets
files.update(weapon3d_assets())
from lanzas3d import assets as spear_assets
files.update(spear_assets())
from special_weapons3d import assets as special_weapon_assets
files.update(special_weapon_assets())
# Taladros y motosierras (texturas de pack-source/drills, las animadas con .mcmeta)
import colorsys
import io as _io
from PIL import Image as _Img
from tools import DRILLS, CHAINSAWS


def _png(im):
    b = _io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def _recolor(im, hue, sat=None, gain=1.0):
    im = im.copy()
    px = im.load()
    for y in range(im.size[1]):
        for x in range(im.size[0]):
            r, g, b, a = px[x, y]
            if not a:
                continue
            h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            if s > 0.15:
                h = hue
                s = sat if sat is not None else max(s, 0.6)
                v = min(1.0, v * gain)
            r, g, b = colorsys.hsv_to_rgb(h, s, v)
            px[x, y] = (int(r * 255), int(g * 255), int(b * 255), a)
    return im


def _tool_tex(tex):
    """Devuelve (imagen 16xN, cantidad de cuadros)."""
    if tex.startswith("gen:"):
        base = _Img.open(os.path.join(SRC, "drills", "industrial_chainsaw.png")).convert("RGBA")
        if tex == "gen:infernal":
            return _recolor(base, 0.05, 0.85), 1
        frames = [_recolor(base, 0.78, 0.55, g) for g in (0.9, 1.1, 1.3, 1.1)]
        strip = _Img.new("RGBA", (16, 16 * len(frames)))
        for i, f in enumerate(frames):
            strip.paste(f, (0, 16 * i))
        return strip, len(frames)
    im = _Img.open(os.path.join(SRC, "drills", tex)).convert("RGBA")
    if im.size[0] > 16:
        im = im.resize((16, 16 * im.size[1] // im.size[0]), _Img.BOX)
        _px = im.load()
        for _y in range(im.size[1]):
            for _x in range(16):
                _r, _g, _b, _a = _px[_x, _y]
                _px[_x, _y] = (_r, _g, _b, 255) if _a >= 110 else (0, 0, 0, 0)
    return im, im.size[1] // 16


for _t in DRILLS + CHAINSAWS:
    _iid = _t["id"]
    _im, _n = _tool_tex(_t["tex"])
    files[f"assets/astral/textures/item/tools/{_iid}.png"] = _png(_im)
    if _n > 1:
        put_json(f"assets/astral/textures/item/tools/{_iid}.png.mcmeta",
                 {"animation": {"frametime": 2 if _n > 4 else 3, "interpolate": False}})
    put_json(f"assets/astral/models/item/{_iid}.json",
             {"parent": "minecraft:item/handheld", "textures": {"layer0": f"astral:item/tools/{_iid}"}})
    put_json(f"assets/astral/items/{_iid}.json", {"model": model_ref(f"astral:item/{_iid}")})

# Como se ven puestas las armaduras
for s_id in ARMOR_SETS_TEX:
    for t in range(1, 11):
        name = f"{s_id}_{t}"
        tex = f"{s_id}_{min(t, 5)}"  # T6-T10: textura del T5 (reserva publica)
        if t <= 5:
            for layer in ("humanoid", "humanoid_leggings"):
                copy(f"assets/astral/textures/entity/equipment/{layer}/{name}.png")
        put_json(f"assets/astral/equipment/{name}.json", {"layers": {
            "humanoid": [{"texture": f"astral:{tex}"}],
            "humanoid_leggings": [{"texture": f"astral:{tex}"}]}})

# Mantener vanilla las capas que se dibujan sobre los items del inventario.
# Version de prueba para aislar desapariciones al arrastrar o mostrar tooltips
# en 26.1.2. No cambia las ventanas, el HUD ni los modelos de herramientas.
VANILLA_GUI_OVERLAYS = {
    f"assets/minecraft/textures/gui/sprites/{sprite}.png"
    for sprite in (
        "container/slot_highlight_front", "container/slot_highlight_back",
        "container/bundle/slot_highlight_front", "container/bundle/slot_highlight_back",
        "tooltip/background", "tooltip/frame",
    )
}

# Modelos de criaturas (generados por BetterModel en el servidor de prueba, misma config que en Aternos)
# y la interfaz estilo RPG (ventanas de piedra y oro, barra de items, vida/comida en barras), de gui_textures.py
from hud_rpg import hud
allowed_hud = {"assets/minecraft/textures/gui/" + path for path in hud()}
for carpeta in ("bettermodel", "gui"):
    BM = os.path.join(SRC, carpeta)
    if not os.path.isdir(BM):
        continue
    for root, _, fs in os.walk(BM):
        for fname in fs:
            full = os.path.join(root, fname)
            rel = os.path.relpath(full, BM).replace(os.sep, "/")
            if rel.removesuffix(".mcmeta") in VANILLA_GUI_OVERLAYS:
                continue
            # Heredar las barras vanilla aunque queden PNG de generaciones viejas.
            # Solo se personalizan los corazones, escudos, comida y aire elegidos.
            if carpeta == "gui":
                if "/sprites/hud/" in rel and rel not in allowed_hud:
                    continue
                if "/sprites/boss_bar/" in rel:
                    continue
            with open(full, "rb") as f:
                files[rel] = f.read()

# Iconos vanilla de la referencia. No sustituir los bloques ni los tiers RPG.
from reference_style import item_sprites
for name, sprite in item_sprites().items():
    files[f"assets/minecraft/textures/item/{name}.png"] = _png(sprite)
    if name.startswith('leather_'):
        # El modelo vanilla aplica tinte marron y otra capa encima. Sin este
        # modelo, el icono no se veria igual a la referencia aunque el PNG si.
        plain = f'astral:item/reference/{name}'
        dyed = f'astral:item/reference/{name}_dyed'
        put_json(f'assets/astral/models/item/reference/{name}.json', {
            'parent': 'minecraft:item/generated', 'textures': {'layer0': f'minecraft:item/{name}'}})
        neutral = sprite.convert('LA').convert('RGBA')
        files[f'assets/astral/textures/item/reference/{name}_dyed.png'] = _png(neutral)
        put_json(f'assets/astral/models/item/reference/{name}_dyed.json', {
            'parent': 'minecraft:item/generated', 'textures': {'layer0': f'astral:item/reference/{name}_dyed'}})
        put_json(f'assets/minecraft/items/{name}.json', {'model': {
            'type': 'minecraft:condition', 'property': 'minecraft:has_component', 'component': 'minecraft:dyed_color',
            'on_true': {'type': 'minecraft:model', 'model': dyed, 'tints': [{'type': 'minecraft:dye', 'default': -6265536}]},
            'on_false': {'type': 'minecraft:model', 'model': plain}}})
# Las armaduras puestas heredan todas las texturas y la geometria vanilla.
# Los iconos de inventario de la referencia se conservan por separado.
from escape_menu import assets as escape_assets
files.update(escape_assets())
from cronista_ui import assets as cronista_assets
cronista_files, cronista_providers = cronista_assets()
files.update(cronista_files)
default_font = json.loads(files['assets/minecraft/font/default.json'])
default_font['providers'] = cronista_providers + default_font['providers']
from services_ui import assets as services_assets
service_files, service_providers = services_assets()
files.update(service_files)
default_font['providers'] = service_providers + default_font['providers']
from market_ui import assets as market_assets
market_files, market_providers = market_assets()
files.update(market_files)
default_font['providers'] = market_providers + default_font['providers']
from adventure_ui import assets as adventure_assets
adventure_files, adventure_providers = adventure_assets()
files.update(adventure_files)
default_font['providers'] = adventure_providers + default_font['providers']
from cofre_mazmorra import assets as cofre_assets
cofre_files, cofre_providers = cofre_assets()
files.update(cofre_files)
default_font['providers'] = cofre_providers + default_font['providers']
from cosmeticos_ui import assets as cosmetic_assets
cosmetic_files, cosmetic_providers = cosmetic_assets()
files.update(cosmetic_files)
# Reservas vanilla reproducibles sin originales privados.
from cosmeticos_catalogo import HATS, BACKS
for key,_,_ in BACKS:
    put_json(f'assets/astral/items/cosmeticos/espalda_{key}.json', {'model':{'type':'minecraft:model','model':'minecraft:item/barrel'}})
for key,_,_,_ in HATS:
    put_json(f'assets/astral/items/cosmeticos/sombrero_{key}.json',
             {'model':{'type':'minecraft:model','model':'minecraft:item/leather_helmet'}})

default_font['providers'] = cosmetic_providers + default_font['providers']
from gorros_ui import assets as hat_assets
hat_files, hat_providers = hat_assets()
files.update(hat_files)
default_font['providers'] = hat_providers + default_font['providers']
from mascotas_ui import assets as pet_ui_assets
pet_ui_files, pet_ui_providers = pet_ui_assets()
files.update(pet_ui_files)
default_font['providers'] = pet_ui_providers + default_font['providers']
from minijuegos_ui import assets as minigame_assets
minigame_files, minigame_providers = minigame_assets()
files.update(minigame_files)
default_font['providers'] = minigame_providers + default_font['providers']
from infinita_ui import assets as infinita_assets
infinita_files, infinita_providers = infinita_assets()
files.update(infinita_files)
default_font['providers'] = infinita_providers + default_font['providers']
from duelos_party_ui import assets as duelparty_assets   # ventanas de Duelos y Party (arte de Gemini, 18/11)
duelparty_files, duelparty_providers = duelparty_assets()
files.update(duelparty_files)
default_font['providers'] = duelparty_providers + default_font['providers']
from guia_cofre import assets as guia_cofre_assets   # Guia Astral en cofre, diseno Atlas (18/11)
guia_cofre_files, guia_cofre_providers = guia_cofre_assets()  # lee build/runtime/guia_fuente.json
files.update(guia_cofre_files)
default_font['providers'] = guia_cofre_providers + default_font['providers']
from gacha_ui import assets as gacha_assets
gacha_files, gacha_providers = gacha_assets()
files.update(gacha_files)
default_font['providers'] = gacha_providers + default_font['providers']
from companero_ui import assets as companero_assets
companero_files, companero_providers = companero_assets()
files.update(companero_files)
default_font['providers'] = companero_providers + default_font['providers']
from menu_ui import assets as menu_assets
menu_files, menu_providers = menu_assets()
files.update(menu_files)
default_font['providers'] = menu_providers + default_font['providers']
from travel_ui import assets as travel_assets
travel_files, travel_providers = travel_assets()
files.update(travel_files)
default_font['providers'] = travel_providers + default_font['providers']
# Ventanas del 19/11 (ventanas_19_11.py): Cavernas (entrada y comisiones), Forja, Efectos, Banco
from ventanas_19_11 import assets as v1911_assets
_v1911_files, _v1911_providers = v1911_assets()
files.update(_v1911_files)
default_font['providers'] = _v1911_providers + default_font['providers']
put_json('assets/minecraft/font/default.json', default_font)

# Arte nuevo de inventario: prevalece sobre las texturas antiguas.
from item_redesign import assets as redesigned_item_assets, IDS as REDESIGN_IDS
files.update(redesigned_item_assets())
# Iconos 19/11 (laminas del dueno): taladros I-V y motosierras en 64x64 (en la mano como pistola),
# materiales y materiales de elites en 32x32. Van despues de todo lo anterior para ganarle.
from iconos_19_11 import assets as iconos_19_11_assets
files.update(iconos_19_11_assets())
# Items del Modo Historia (22/11): lamina del dueno pack-source/art/ref_22_11 (historia_arte.py)
from historia_arte import assets as historia_assets
files.update(historia_assets())
# Modelos 3D del 22/11 (piezas3d.py): taladros y motosierras esculpidos, gomera 3D (3 estados) y libros del
# Invocador. Van al final: reemplazan los modelos planos de iconos_19_11 e historia_arte (las texturas quedan).
from herramientas3d import assets as herramientas3d_assets
from gomera3d import assets as gomera3d_assets
from libros3d import assets as libros3d_assets
files.update(herramientas3d_assets())
files.update(gomera3d_assets())
files.update(libros3d_assets())

# pack.mcmeta y pack.png
files["pack.mcmeta"] = json.dumps({"pack": {
    "description": [{"text": "AstralRPG", "color": "light_purple"}, {"text": " - texturas del servidor", "color": "gray"}],
    "min_format": [RES_FORMAT, 0], "max_format": [999, 0]}}, indent=1).encode("utf-8")
try:
    from PIL import Image
    import io
    im = Image.open(os.path.join(SRC, "assets/astral/textures/item/nucleo_astral.png")).convert("RGBA")
    im = im.resize((128, 128), Image.NEAREST)
    buf = io.BytesIO()
    im.save(buf, "PNG")
    files["pack.png"] = buf.getvalue()
except Exception as e:
    print("sin pack.png:", e)

# Corazones oscuros al pegar (damage_indicator): visibles otra vez (15/11/2026). La cantidad la limita el
# plugin AstralEfectos segun el nivel de efectos del jugador (Bajo 3, Medio 6, Alto 12 por golpe).
# Dibujos de explosion de AstralEfectos (efectos.py, arte propio): cuerpo tenido por dyed_color + brillos.
from efectos import pack_files as _fx_files
for _rel, _obj in _fx_files().items():
    if hasattr(_obj, "save"):
        files["assets/astral/" + _rel] = _png(_obj)
    else:
        put_json("assets/astral/" + _rel, _obj)

# Stellarity (resource pack oficial, con permiso del autor): ver pack-source/terceros/CREDITOS.txt.
# Lo nuestro gana en los choques; la fuente default se junta; sus overlays van al pack.mcmeta.
STELLARITY_RENOMBRES = {  # nombre en el datapack 5.4.2 -> nombre en el pack 6.0.1
    "endermans_hand": "enderman_hand",
    "shepherds_pie": "shepherd_pie",
    "void_locket": "void_pendant",
    "_technical/empress_wing": "empress_wings",
}


def stellarity():
    zpath = os.path.join(SRC, "terceros", "Stellarity-6.0.1-RP.zip")
    if not os.path.exists(zpath):
        print("sin Stellarity:", zpath)
        return
    with zipfile.ZipFile(zpath) as st:
        meta = json.loads(st.read("pack.mcmeta").decode("utf-8"))
        added = 0
        for name in st.namelist():
            if name.endswith("/") or name in ("pack.mcmeta", "pack.png", "README.md") or "/optifine/" in name:
                continue
            data = st.read(name)
            if name == "assets/minecraft/font/default.json" and name in files:
                ours = json.loads(files[name])
                theirs = json.loads(data.decode("utf-8"))
                ours["providers"] = ours.get("providers", []) + theirs.get("providers", [])
                files[name] = json.dumps(ours, ensure_ascii=False).encode("utf-8")
                continue
            if name in files:
                continue
            files[name] = data
            added += 1
    # El server usa el datapack 5.4.2 y el pack es 6.0.1: algunos items cambiaron de nombre.
    # Se agrega el nombre viejo apuntando al modelo nuevo (si no, salen violeta y negro).
    for old, new in STELLARITY_RENOMBRES.items():
        src, dst = f"assets/stellarity/items/{new}.json", f"assets/stellarity/items/{old}.json"
        if src in files and dst not in files:
            files[dst] = files[src]
            added += 1
    pack = json.loads(files["pack.mcmeta"])
    pack["overlays"] = meta.get("overlays", {"entries": []})
    files["pack.mcmeta"] = json.dumps(pack, indent=1).encode("utf-8")
    print(f"Stellarity: {added} archivos agregados")


stellarity()

# Panel de BetterHud (betterhud.py). pack-source/betterhud es la carpeta build/ que arma el plugin con
# la MISMA config que el server (si cambia la config, hay que volver a armarla: docs/BETTERHUD_Y_DUELS.md).
# Su shader de texto (ubica el panel en pantalla) choca con el de Stellarity (colores animados):
# se juntan en uno solo dentro del overlay de 26.1.
OVERLAY_26_1 = "overlay_assets_26_1"
TEXT_VSH = "assets/minecraft/shaders/core/rendertype_text.vsh"
STELLARITY_TEXT = "assets/stellarity/shaders/include/animated_text.glsl"
HSV_TO_RGB = """
vec3 hsvToRgb(float h, float s, float v) {
    vec3 rgb = clamp(abs(mod(h * 6.0 + vec3(0.0, 4.0, 2.0), 6.0) - 3.0) - 1.0, 0.0, 1.0);
    return v * mix(vec3(1.0), rgb, s);
}
"""


def betterhud():
    base = os.path.join(SRC, "betterhud")
    if not os.path.isdir(base):
        print("sin BetterHud:", base)
        return
    vertex, added = None, 0
    for root, _, fs in os.walk(base):
        for fname in fs:
            full = os.path.join(root, fname)
            rel = os.path.relpath(full, base).replace(os.sep, "/")
            with open(full, "rb") as f:
                data = f.read()
            if rel.startswith("betterhud_26_1/"):
                inner = rel.split("/", 1)[1]
                if inner == TEXT_VSH:
                    vertex = data.decode("utf-8")
                    continue
                files[f"{OVERLAY_26_1}/{inner}"] = data
            elif rel.startswith("assets/") and rel not in files:
                files[rel] = data
            else:
                continue
            added += 1
    if vertex is None:
        raise SystemExit("BetterHud: falta betterhud_26_1/" + TEXT_VSH)
    if STELLARITY_TEXT in files:
        assert vertex.count("void main() {") == 1 and vertex.count(" else {}") == 1, "cambio el shader de BetterHud"
        vertex = vertex.replace("void main() {", HSV_TO_RGB + "void main() {", 1).replace(
            " else {}", " else {\nvec4 color = Color;\n#moj_import <stellarity:animated_text.glsl>\n"
            "vertexColor = color * sample_lightmap(Sampler2, UV2);\n}", 1)
    files[f"{OVERLAY_26_1}/{TEXT_VSH}"] = vertex.encode("utf-8")
    pack = json.loads(files["pack.mcmeta"])
    entries = pack.setdefault("overlays", {"entries": []})["entries"]
    if not any(e.get("directory") == OVERLAY_26_1 for e in entries):
        entries.append({"directory": OVERLAY_26_1, "min_format": RES_FORMAT, "max_format": RES_FORMAT})
    files["pack.mcmeta"] = json.dumps(pack, indent=1).encode("utf-8")
    print(f"BetterHud: {added} archivos (shader de texto junto con Stellarity)")


betterhud()

# Fallback vanilla propio; el pack final privado reemplaza esta definicion.
put_json('assets/astral/items/espada_heroe_errante.json',
         {'model': model_ref('minecraft:item/diamond_sword')})

from tanda4b import public_assets as tanda4b_public_assets
files.update(tanda4b_public_assets())
from tanda4b_world import own_textures as tanda4b_own_textures
files.update(tanda4b_own_textures())
from oceano_items import own_textures as oceano_own_textures
files.update(oceano_own_textures())
from oficios import own_textures as oficios_own_textures
files.update(oficios_own_textures())
from pack_audit import relocate_model_textures, audit
# Errata del pack base de Stellarity: la textura existente se llama side_snow.
snow_model='assets/stellarity/models/block/ender_grass_block_snowy.json'
if snow_model in files:
    snow=json.loads(files[snow_model])
    snow['textures']['side']='stellarity:block/ender_grass_block_side_snow'
    files[snow_model]=json.dumps(snow).encode('utf8')
# Armas T6-T10: reserva publica igual al arma T5 de su familia (el modelo elegido esta en el FINAL privado,
# armas_mod.py). Ballestas: se ven como la ballesta vanilla.
from items_t6_10 import FAMILIAS_ARMA, TIERS_NUEVOS, BALLESTAS
for _fam in FAMILIAS_ARMA:
    for _t in TIERS_NUEVOS:
        files[f"assets/astral/items/{_fam}_{_t}.json"] = files[f"assets/astral/items/{_fam}_5.json"]


def _cb(n):
    return model_ref(f"minecraft:item/{n}")


for _t in BALLESTAS:
    put_json(f"assets/astral/items/ballesta_{_t}.json", {"model": {
        "type": "minecraft:select", "property": "minecraft:charge_type",
        "cases": [{"when": "arrow", "model": _cb("crossbow_arrow")}, {"when": "rocket", "model": _cb("crossbow_firework")}],
        "fallback": {"type": "minecraft:condition", "property": "minecraft:using_item", "on_false": _cb("crossbow"),
                     "on_true": {"type": "minecraft:range_dispatch", "property": "minecraft:crossbow/pull",
                                 "entries": [{"threshold": 0.58, "model": _cb("crossbow_pulling_1")},
                                             {"threshold": 1.0, "model": _cb("crossbow_pulling_2")}],
                                 "fallback": _cb("crossbow_pulling_0")}}}})
from tanda_xp import assets as xp_assets
from botones_provisorios import KEYS as XP_BUTTONS
files.update(xp_assets(XP_BUTTONS))
from manzanas import pack_assets as manzanas_assets
files.update(manzanas_assets())  # Manzanas de Mazmorra T2-T10
from arte_1611 import assets as arte_assets
files.update(arte_assets())
# Gemas de la Reforja (gemas.py, 7d): PNG reemplazables en pack-source/assets/astral/textures/item/gemas/
from gemas import pack_assets as gemas_assets
files.update(gemas_assets())
# Cavernas de Cristal (cavernas.py, 7e): vetas e items propios
from cavernas import pack_assets as cavernas_assets
files.update(cavernas_assets())
from ventanas_1611 import assets as ventanas_assets
_vfiles, _vproviders = ventanas_assets()
files.update(_vfiles)
_default = json.loads(files["assets/minecraft/font/default.json"])
_default["providers"].extend(_vproviders)
files["assets/minecraft/font/default.json"] = json.dumps(_default).encode()
# Arte de items nuevos de la Expansion 12/2026 (items_expansion.py, solo suma modelos/texturas bajo items_expansion/)
from items_expansion import assets as items_expansion_assets
files.update(items_expansion_assets())
# Arte de menus ilustrados de sistemas E4/E5/E8/E9/E10 (arte_sistemas.py, bloque PUA 0xF700..0xF75F)
from arte_sistemas import assets as arte_sistemas_assets
_as_files, _as_providers = arte_sistemas_assets()
files.update(_as_files)
_default = json.loads(files["assets/minecraft/font/default.json"])
_default["providers"].extend(_as_providers)
# Rediseño HD 2x de menús de la Expansión + Guía Astral + íconos 72x72 (rediseno_menus.py, 0xF500..0xF5FF + fuentes dedicadas r_*)
from rediseno_menus import assets as rediseno_assets
_rm_files, _rm_providers = rediseno_assets()
files.update(_rm_files)
_default["providers"].extend(_rm_providers)
files["assets/minecraft/font/default.json"] = json.dumps(_default).encode()
relocate_model_textures(files)
from cascos_planos import normalize as normalize_helmets
normalize_helmets(files)
from panorama import assets as panorama_assets
files.update(panorama_assets())
from guia_atlas_arte import complete_assets as atlas_assets
from guia_atlas import ROOT as ATLAS_ROOT
with zipfile.ZipFile(ATLAS_ROOT / 'build/AstralRPG-Items.zip') as _atlas_data:
    _atlas_icons = json.loads(_atlas_data.read('data/astral/atlas/iconos.json'))
    _atlas_rows = json.loads(_atlas_data.read('data/astral/atlas/bestiario.json'))
files.update(atlas_assets(files, _atlas_icons, _atlas_rows, ATLAS_ROOT / 'build/models'))
# Botones de la tienda (shop_ui.py): EconomyShopGUI gratis solo deja elegir material, asi que
# STRUCTURE_VOID (solo creativo) queda sin dibujo y se ve el boton pintado de la ventana.
from shop_ui import BOTON_INVISIBLE
put_json(f'assets/minecraft/items/{BOTON_INVISIBLE.lower()}.json', {"model": {"type": "minecraft:empty"}})
os.makedirs(os.path.dirname(OUT), exist_ok=True)
archive = _io.BytesIO()
with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(files):
        z.writestr(p, files[p])
from pathlib import Path
target = Path(OUT).resolve()
temporary = target.with_suffix('.zip.tmp')
temporary.write_bytes(archive.getvalue())
audit(temporary)
temporary.replace(target)
print(f"{len(files)} archivos -> {OUT}")


def models_for_datapack():
    """Devuelve {id_item: item_model} para el datapack."""
    m = {}
    for iid in list(MATERIAL_TEX) + list(BLOCK_ITEMS) + list(WEAPON_TEX) + list(BOW_TEX) + GEN_WEAPON + GEN_ITEM + ARMOR_ITEMS + REDESIGN_IDS:
        m[iid] = f"astral:{iid}"
    return m
