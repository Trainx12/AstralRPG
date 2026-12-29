# -*- coding: utf-8 -*-
"""
Lobby de AstralRPG (isla de Parrot Spawn, mundo 'lobby' de Multiverse).

Genera en ../build/lobby/:
  Essentials/spawn.yml                    /spawn y reaparicion sin cama -> plaza del lobby
  comandos.txt                            comandos de consola para dejar todo armado

  CrazyCrates/crates/<gacha>.yml         las 3 gachas: ruleta tipo CS:GO con los premios girando
y en ../build/mythicmobs/skills/gachas.yml lo que hace el vendedor: cobra con Vault y abre la ruleta
('crates forceopen'). Shift + clic abre la vitrina de premios. Vendedores: NPCS en mobs/mythic.py.
"""
import os

from minas import sidebar as mines_sidebar, LOBBY_NPC
from sidebar import (MUTED, PURPLE, TEXT, board, condition, location_conditions,
                     meter, ref, score, section, steps, bar, weekday_replacements, playtime_conditions, TITLE, DIVIDER, SERVER_ROWS)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "build", "lobby")
WORLD = "lobby"

# Plaza: el piso del centro esta en y=97, el anillo de edificios en y=99.
SPAWN = (178.268, 99, 191.602, 0)        # x, y, z, yaw. 20/11/2026: centro nuevo, mirando al domo del sur
AYUDA_POS = (178.473, 102.237, 191.5)     # cartel "¿Estás perdido...?" delante del spawn (antes arriba del Viajero)

# id: (x, y, z, yaw)  -> yaw 0 = sur, 90 = oeste, -90 = este, 180 = norte
NPC_POS = {
    "astral_npc_bazar": (178.637, 101, 152.678, -1.7),
    "astral_npc_subastas": (205.466, 100, 175.476, 2.7),
    "astral_npc_herrero": (198.657, 100, 181.429, 92.1),
    "astral_npc_expediciones": (178.492, 103, 237.476, 180.4),
    "astral_npc_tienda": (182.5, 101, 152.678, 0),        # edificio grande del norte
    "astral_npc_venta": (174.5, 101, 152.678, 0),       # noroeste
    # gachas: cofres sobre los 3 cristales celestes del lado este (los cristales se sacan, ver commands())
    "astral_npc_gacha_rpg": (211.5, 101, 191.5, 90),          # el del medio
    "astral_npc_gacha_monturas": (208.5, 101, 185.5, 90),     # el del norte
    "astral_npc_criadora": (205.5, 100, 185.5, 90),           # Criadora de Mascotas (junto a Gacha de Monturas)
    "astral_npc_gacha_cosmeticos": (208.5, 101, 197.5, 90),   # el del sur
    "astral_npc_viajero": (178.0, 98, 190.0, 180),      # union de los cuatro bloques marcados
    "astral_npc_cronista": (189.454, 102, 218.495, 90.7),
    "astral_npc_minas": LOBBY_NPC,
    "astral_npc_arena": (167.548, 102, 218.504, -89.6),
    # 09/12/2026 (pedido del dueno): Guardian de los Portales sacado del lobby; ahi queda la Maestra del Gremio (AstralCazas).
}

from gacha_balance import RARITY_WEIGHT, MOUNT_RARITY_WEIGHT, FACTOR_SUERTE, RAREZAS_SUERTE
# Pity (garantia): cada tirada suma 1 al contador del jugador (scoreboard 'pity_<gacha>').
# Al llegar al numero, esa tirada sale de la caja "<gacha>_garantia" (solo Epico o Legendario).
# Sacar Epico o Legendario (con o sin garantia) vuelve el contador a 0.
# Mas tiradas para la garantia cuanto mas fuerte es lo que da la gacha (armas > monturas > cosmeticos)
PITY = {"gacha_rpg": 50, "gacha_monturas": 40, "gacha_cosmeticos": 20}
PITY_RARITIES = ("epic", "legendary")


def pity_obj(gid):
    return "pity_" + gid.replace("gacha_", "")
def loot(item, n=1):
    return [f"loot give %player% loot astral:item/{item}"] * n


def nice(item):
    return item.replace("_", " ").title()


# ------------------------------------------------------------------ gacha RPG (materiales, armas, talismanes)
def rpg_rewards():
    R = []
    common = [("cuero_tratado", 4), ("palo_reforzado", 2), ("fragmento_cristal", 4), ("gema_umbria_fragmentada", 2),
              ("polvo_astral", 2), ("fragmento_umbrio", 3), ("netherita_fundida", 1), ("esencia_nether", 2)]
    for it, n in common:
        R.append(("common", 10, f"{nice(it)} x{n}", loot(it, n)))
    uncommon = [("cristal_arcano", 1), ("gema_umbria", 1), ("esencia_elite", 2), ("nucleo_furia", 1),
                ("fragmento_astral", 3), ("nucleo_eolico", 1), ("madera_estelar", 4), ("shadowsteel", 2)]
    for it, n in uncommon:
        R.append(("uncommon", 10, f"{nice(it)} x{n}", loot(it, n)))
    for t in ("vida", "furia", "roca", "viento"):
        R.append(("uncommon", 6, f"Talisman de {t.title()} I", loot(f"talisman_{t}_1")))
    rare = [("cristal_refinado", 1), ("gema_luminica", 1), ("corazon_shulker", 1), ("alma_corrupta", 1),
            ("netherita_reforzada", 1)]
    for it, n in rare:
        R.append(("rare", 10, f"{nice(it)} x{n}", loot(it, n)))
    for w in ("espada", "baston", "arco", "hacha", "lanza", "guadana"):
        R.append(("rare", 6, f"{nice(w)} II", loot(f"{w}_2")))
        R.append(("rare", 3, f"{nice(w)} III", loot(f"{w}_3")))
    for t in ("vida", "furia", "roca", "viento"):
        R.append(("rare", 5, f"Talisman de {t.title()} II", loot(f"talisman_{t}_2")))
    for it in ("nucleo_astral", "gema_umbria_perfecta", "gema_luminica_perfecta"):
        R.append(("epic", 10, nice(it), loot(it)))
    for w in ("espada", "baston", "arco", "hacha", "lanza", "guadana"):
        R.append(("epic", 6, f"{nice(w)} IV", loot(f"{w}_4")))
    for t in ("vida", "furia", "roca", "viento"):
        R.append(("epic", 5, f"Talisman de {t.title()} III", loot(f"talisman_{t}_3")))
    for w in ("espada", "baston", "arco", "hacha", "lanza", "guadana"):
        R.append(("legendary", 10, f"{nice(w)} V", loot(f"{w}_5")))
    R.append(("legendary", 10, "Chispa Astral x2", loot("chispa_astral", 2)))
    R.append(("legendary", 8, "Nucleo de Furia Pura", loot("nucleo_furia_pura")))
    R.append(("legendary", 6, "Guadana Umbria", loot("guadana_umbria")))
    return R


# ------------------------------------------------------------------ gacha de monturas y mascotas
def mascota(pid):
    # 08/12 (dueno): AstralMascotas entrega la mascota con rareza sorteada y maneja mensajes;
    # solo da 100.000$ si ya tenes esa especie en Legendaria (o repetida en modo clasico).
    return [f"mascotaadmin premio {pid} %player%"]


def mount_rewards():
    def egg(mob, saddle=True):
        c = [f"mm egg give %player% {mob} 1"]
        if saddle:
            c.append("give %player% minecraft:saddle 1")
        return c
    from terceros import PETS
    return [(rarity, 6, "Mascota 3D: " + name, mascota(pid)) for pid, name, rarity, *_ in PETS] + [
        ("common", 20, "Criatura: Mapache Rabioso", egg("astral_mapache", False)),
        ("common", 20, "Criatura: Pinguino de Hielo", egg("astral_pinguino", False)),
        ("common", 10, "Montura extra (silla)", ["give %player% minecraft:saddle 2"]),
        ("uncommon", 10, "Montura: Lagarto (nada)", egg("astral_lagarto")),
        ("uncommon", 10, "Montura: Escarabajo Azul", egg("astral_escarabajo")),
        ("rare", 10, "Montura: Grillo Saltarin", egg("astral_grillo")),
        ("rare", 8, "Montura: Chocobo", egg("astral_chocobo")),
        ("epic", 10, "Montura voladora: Gran Ave", egg("astral_ave")),
        ("legendary", 10, "Montura voladora: Pterodactilo", egg("astral_pterodactilo")),
        # mascotas que te siguen (mobs/mascotas.py): se guardan como permiso; si ya la tenias, igual te llevas 1000$
        ("legendary", 6, "Mascota 3D: Fenix", mascota("fenix")),
    ]


# ------------------------------------------------------------------ gacha de cosmeticos (titulos y adornos)
TITLES = [
    ("common", "Aventurero", "&7"), ("common", "Explorador", "&a"), ("common", "Lenador", "&6"), ("common", "Minero", "&8"),
    ("uncommon", "Cazador", "&2"), ("uncommon", "Herrero", "&c"), ("uncommon", "Alquimista", "&d"),
    ("rare", "Domador", "&e"), ("rare", "Arcano", "&5"), ("rare", "Berserker", "&4"), ("rare", "Arquero", "&a"),
    ("epic", "Campeon", "&6&l"), ("epic", "Senor del Abismo", "&5&l"),
    ("legendary", "ASTRAL", "&b&l"),
]


def cosmetic_rewards():
    R = []
    for rar, name, col in TITLES:
        key=name.lower().replace(' ','_')
        R.append((rar, 10, f"Titulo «{name}»", [f'lp user %player% permission set astral.cosmetico.titulo.{key} true',
                    f'tellraw %player% {{"text":"Titulo {name} desbloqueado. Puedes elegirlo con /cosmeticos sin perder los anteriores.","color":"light_purple"}}']))
    from cosmeticos_catalogo import catalog
    for kind,key,name,rarity,model in catalog():
        R.append((rarity, 6, name, [f'lp user %player% permission set astral.cosmetico.{kind}.{key} true',
            f'tellraw %player% {{"text":"{name} desbloqueado. Equipalo desde /cosmeticos.","color":"light_purple"}}']))
    R.append(("common", 8, "Cohetes x16", ["give %player% minecraft:firework_rocket 16"]))
    R.append(("common", 6, "Etiquetas x3", ["give %player% minecraft:name_tag 3"]))
    for t in ("coast", "dune", "wild", "sentry"):
        R.append(("uncommon", 4, f"Molde de adorno: {t}", [f"give %player% minecraft:{t}_armor_trim_smithing_template 1"]))
    for t in ("vex", "tide", "ward", "eye"):
        R.append(("rare", 4, f"Molde de adorno: {t}", [f"give %player% minecraft:{t}_armor_trim_smithing_template 1"]))
    R.append(("epic", 6, "Molde de adorno: silence", ["give %player% minecraft:silence_armor_trim_smithing_template 1"]))
    R.append(("legendary", 6, "Cabeza de Dragon", ["give %player% minecraft:dragon_head 1"]))
    return R


# El catalogo publico y las probabilidades usan exactamente los mismos premios.
from tanda_xp import rewards as xp_rewards
_rpg_rewards, _mount_rewards, _cosmetic_rewards = rpg_rewards, mount_rewards, cosmetic_rewards

def rpg_rewards():
    return _rpg_rewards()+xp_rewards()

def mount_rewards():
    trash = [('dirt',4,'Un punado de tierra'), ('stick',3,'Ramitas sueltas'),
             ('rotten_flesh',2,'Comida dudosa'), ('bone',1,'Un hueso viejo'),
             ('feather',2,'Plumas sueltas'), ('wheat_seeds',5,'Semillas al azar'),
             ('leather',1,'Retazo de cuero'), ('leather_boots[damage=64]',1,'Bota perdida'),
             ('glass_bottle',1,'Botella vacia'), ('hay_block',1,'Paja de consuelo')]
    return _mount_rewards()+xp_rewards()+[
        ('trash',1,f'{name} x{n}',[f'give %player% minecraft:{mat} {n}']) for mat,n,name in trash]

def cosmetic_rewards():
    return _cosmetic_rewards()+xp_rewards(apple=True)

from economia import GACHA_TIRADA  # noqa: E402
GACHAS = {
    "gacha_rpg": dict(name="<gradient:#B07CFF:#4FD1FF><b>Gacha de Armas</b></gradient>", cost=GACHA_TIRADA["gacha_rpg"],
                      desc=["<gray>Materiales de forja, armas,", "<gray>talismanes y premios legendarios."],
                      rewards=rpg_rewards),
    "gacha_monturas": dict(name="<gradient:#F4D24A:#E07A2A><b>Gacha de Monturas</b></gradient>", cost=GACHA_TIRADA["gacha_monturas"],
                           desc=["<gray>Monturas y mascotas de AstralRPG.", "<gray>Las monturas traen silla."],
                           rewards=mount_rewards, rarity_weight=MOUNT_RARITY_WEIGHT),
    "gacha_cosmeticos": dict(name="<gradient:#FF7BD5:#7EC8FF><b>Gacha de Cosmeticos</b></gradient>", cost=GACHA_TIRADA["gacha_cosmeticos"],
                             desc=["<gray>Titulos y gorros.", "<gray>Equipalos desde /cosmeticos."],
                             rewards=cosmetic_rewards),
}


def q(s):
    """Texto entre comillas simples para YAML."""
    return "'" + str(s).replace("'", "''") + "'"


RARITY_MINI = {"trash": "<dark_gray>Basura", "common": "<white>Comun", "uncommon": "<green>Poco comun", "rare": "<aqua>Raro",
               "epic": "<light_purple>Epico", "legendary": "<gold><bold>Legendario"}
RARITY_AMP = {"trash": "&8Basura", "common": "&fComun", "uncommon": "&aPoco comun", "rare": "&bRaro", "epic": "&dEpico",
              "legendary": "&6&lLegendario"}
GACHA_MINI = {"gacha_rpg": "<#B07CFF><bold>Gacha de Armas", "gacha_monturas": "<#7ED957><bold>Gacha de Monturas",
              "gacha_cosmeticos": "<#FF7BD5><bold>Gacha de Cosmeticos"}
GACHA_AMP = {"gacha_rpg": "&5Gacha de Armas", "gacha_monturas": "&aGacha de Monturas", "gacha_cosmeticos": "&dGacha de Cosmeticos"}
GACHA_FRAME = {"gacha_rpg": ("purple_stained_glass_pane", "amethyst_shard"),
               "gacha_monturas": ("yellow_stained_glass_pane", "saddle"),
               "gacha_cosmeticos": ("light_blue_stained_glass_pane", "name_tag")}
EGG_ICON = {"astral_mapache": "fox_spawn_egg", "astral_pinguino": "chicken_spawn_egg", "astral_lagarto": "frog_spawn_egg",
            "astral_escarabajo": "endermite_spawn_egg", "astral_grillo": "silverfish_spawn_egg",
            "astral_chocobo": "camel_spawn_egg", "astral_ave": "parrot_spawn_egg", "astral_pterodactilo": "phantom_spawn_egg"}


def icon(cmds):
    """(material, modelo astral o None, cantidad) que se muestra en la ruleta."""
    c0 = cmds[0]
    if c0.startswith('lp user %player% permission set astral.cosmetico.'):
        from cosmeticos_catalogo import catalog
        for kind,key,name,rarity,model in catalog():
            if f'astral.cosmetico.{kind}.{key} true' in c0:
                return 'paper', model, 1
    if c0.startswith('lp user %player% permission set astral.mascota.') or c0.startswith('mascotaadmin premio '):
        from mobs.mascotas import MASCOTAS
        pid = c0.split()[2] if c0.startswith('mascotaadmin premio ') else c0.split('astral.mascota.', 1)[1].split()[0]
        return MASCOTAS[pid].get('icono', 'PAPER').lower(), 'mascotas/catalogo_' + pid, 1
    if "loot astral:item/" in c0:
        return "paper", c0.split("astral:item/")[1], len(cmds)
    if c0.startswith("mm egg give"):
        return EGG_ICON.get(c0.split()[4], "egg"), None, 1
    if c0.startswith("give "):
        p = c0.split()
        return p[2].replace("minecraft:", "").split("[")[0], None, int(p[3]) if len(p) > 3 else 1
    return "name_tag", None, 1


def dq(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def prize_id(name):
    """Identificador estable de un premio dentro de su gacha (independiente del orden)."""
    import re
    import unicodedata
    clean = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", "_", clean).strip("_")
    if not slug:
        raise ValueError(f"Premio sin identificador valido: {name!r}")
    return slug


def prize_slots(cmds):
    """Espacios de inventario que puede necesitar un premio si NO se auto-elimina."""
    slots = 0
    for cmd in cmds:
        if cmd.startswith(("loot give ", "give ", "mm egg give ")):
            slots += 1
    return slots


def _broadcast_cmd(gid, rar, name):
    if rar not in ("epic", "legendary"):
        return ""
    def t(txt_, col, bold=False):
        return "{text:'%s',color:'%s'%s}" % (txt_.replace("\\", "\\\\").replace("'", "\\'"), col, ",bold:true" if bold else "")
    rcol, rname = {"epic": ("light_purple", "Epico"), "legendary": ("gold", "Legendario")}[rar]
    return "minecraft:tellraw @a ['',%s]" % ",".join([
        t("(!) ", "gold", True), t("%player%", "yellow"), t(" saco ", "gray"), t(rname, rcol, rar == "legendary"),
        t(" en la ", "gray"), t(HOLO_NAME[gid], HOLO_COLOR[gid]), t(": ", "gray"), t(name, "white")])


def gacha_catalog():
    """Catalogo completo de premios por gacha para AstralDecor (filtro auto-eliminar y entrega)."""
    order = ["legendary", "epic", "rare", "uncommon", "common", "trash"]
    out = {}
    for gid, g in GACHAS.items():
        rewards = sorted(g["rewards"](), key=lambda r: order.index(r[0]))
        base_w = g.get("rarity_weight", RARITY_WEIGHT)
        luck_w = {r: w * (FACTOR_SUERTE if r in RAREZAS_SUERTE else 1) for r, w in base_w.items()}
        scale_n = 100 / sum(base_w.values())
        scale_l = 100 / sum(luck_w.values())
        tot = {}
        for rar, w, _, _ in rewards:
            tot[rar] = tot.get(rar, 0) + w
        seen = set()
        prizes = []
        for rar, w, name, cmds in rewards:
            pid = prize_id(name)
            if pid in seen:
                raise ValueError(f"Premio duplicado en {gid}: {pid} ({name})")
            seen.add(pid)
            mat, model, amount = icon(cmds)
            prizes.append({
                "id": pid,
                "name": name,
                "rarity": rar,
                "material": mat,
                "model": model or "",
                "amount": max(1, min(64, amount)),
                "weight": round(base_w[rar] * w / tot[rar] * scale_n, 4),
                "weight_luck": round(luck_w[rar] * w / tot[rar] * scale_l, 4),
                "commands": list(cmds),
                "broadcast": _broadcast_cmd(gid, rar, name),
                "slots": prize_slots(cmds),
            })
        out[gid] = {
            "name_mini": GACHA_MINI[gid],
            "title": HOLO_NAME[gid],
            "color": HOLO_COLOR[gid],
            "cost": g["cost"],
            "pity": PITY[gid],
            "need": max((p["slots"] for p in prizes), default=1),
            "prizes": prizes,
        }
    return out


def crate_yml(gid, g, garantia=False, suerte=False):
    """Caja de CrazyCrates tipo CSGO: la ruleta gira en un inventario y frena en el premio.
    garantia=True: misma caja pero solo con Epicos y Legendarios (la tirada garantizada del pity)."""
    from gacha_ui import title as spin_title, SOUNDS
    cycle_sound, stop_sound = SOUNDS[gid]
    rewards = g["rewards"]()
    if garantia:
        rewards = [r for r in rewards if r[0] in PITY_RARITIES]
    weights = {r:w*(FACTOR_SUERTE if suerte and r in RAREZAS_SUERTE else 1) for r,w in g.get("rarity_weight", RARITY_WEIGHT).items()}
    scale = 100 / sum(weights[r] for r in (PITY_RARITIES if garantia else weights))
    tot = {}
    for rar, w, _, _ in rewards:
        tot[rar] = tot.get(rar, 0) + w
    glass, frame = GACHA_FRAME[gid]
    L = ["# " + gid + " (generado por datapack-src/lobby.py). Lo abre el vendedor del lobby con 'crates forceopen'.",
         "Crate:", "  CrateType: CSGO", "  StartingKeys: 0", "  RequiredKeys: 0", "  Max-Mass-Open: 50",
         "  InGUI: false", "  Slot: 0", "  OpeningBroadCast: false", "  BroadCast: " + dq(""),
         "  opening-command:", "    toggle: false", "    commands: []",
         "  sound:",
         "    cycle-sound:", "      toggle: true", "      value: " + dq(cycle_sound), "      volume: 0.6", "      pitch: 1.4",
         "    click-sound:", "      toggle: true", "      value: " + dq("ui.button.click"), "      volume: 1.0", "      pitch: 1.0",
         "    stop-sound:", "      toggle: true", "      value: " + dq(stop_sound), "      volume: 1.0", "      pitch: 1.0",
         "  Prize-Message: []",
         "  Prize-Commands: []",
         "  Settings:", "    Tracking-Crate-Opening: false", "    Knock-Back: false", "    Disabled-Worlds: []",
         "    Border:", "      Glass-Border:", "        Toggle: false", "        Air: true",
         "    CSGO:", "      Finished-Material: " + dq("air"), "      Cycle-Material: " + dq("air"),
         "    Broadcast:", "      Toggle: false", "      Messages: []", "      Permission: " + dq(""),
         "    Rewards:", "      Re-Roll-Spin: false", "      Permission:", "        Toggle: false", "        Persist: false",
         "        Max-Cap: 20",
         "  Item: " + dq(frame), "  Hide-Flags: false", "  Components: []", "  Custom-Model-Data: -1",
         "  Model:", "    Namespace: " + dq(""), "    Id: " + dq(""), "  Glowing: " + dq("add_glow"),
         "  Name: " + dq(GACHA_MINI[gid]), "  Lore:", "    - " + dq("<gray>Tirada: <yellow>" + money(g["cost"])),
         "  Preview:", "    Name: " + dq(GACHA_MINI[gid] + "<reset><gray> - premios"), "    Toggle: true", "    Rows: 6",
         "    Glass:", "      Toggle: true", "      Name: " + dq(" "), "      Item: " + dq(glass), "      Custom-Model-Data: -1",
         "      Model:", "        Namespace: " + dq(""), "        Id: " + dq(""),
         "  Animation:", "    Name: " + dq(spin_title(gid)),
         "    Glass-Frame:", "      Toggle: false", "      Items: {}",
         "      Random:", "        Toggle: false", "        Items: {}",
         "  PhysicalKey:", "    Name: " + dq(GACHA_MINI[gid] + " - llave"), "    Lore: []", "    Item: " + dq("tripwire_hook"),
         "    Custom-Model-Data: -1", "    Model:", "      Namespace: " + dq(""), "      Id: " + dq(""),
         "    Glowing: " + dq("add_glow"), "    flags:", "      components: []",
         "  Hologram:", "    Toggle: false", "    Height: 1.5", "    Range: 8", "    Update-Interval: -1",
         "    Color: " + dq("transparent"), "    TextShadow: false", "    Message: []",
         "  buttons: {}",
         "  Prizes:"]
    order = ["legendary", "epic", "rare", "uncommon", "common", "trash"]      # la vitrina arranca por lo mas raro
    stars = {"trash": 0, "legendary": 5, "epic": 4, "rare": 3, "uncommon": 2, "common": 1}
    color = {"trash": "<dark_gray>", "legendary": "<gold>", "epic": "<light_purple>", "rare": "<aqua>", "uncommon": "<green>", "common": "<white>"}
    ranked = sorted(rewards, key=lambda r: order.index(r[0]))
    seen_ids = set()
    for i, (rar, w, name, cmds) in enumerate(ranked):
        pid = prize_id(name)
        if pid in seen_ids:
            raise ValueError(f"Premio duplicado en {gid}: {pid} ({name})")
        seen_ids.add(pid)
        mat, model, amount = icon(cmds)
        weight = round(weights[rar] * w / tot[rar] * scale, 4)
        cm = [f"astralgacha %player% {gid} deliver {pid}"]
        if rar in PITY_RARITIES:
            cm.append(f"scoreboard players set %player% {pity_obj(gid)} 0")
        c = color[rar]
        st = "<dark_gray>☆☆☆☆☆" if rar == "trash" else c + "★" * stars[rar] + "<dark_gray>" + "★" * (5 - stars[rar])
        # barra de probabilidad (escala logaritmica: 0,1% = 1 cuadradito, 10% o mas = 10)
        import math
        n = max(1, min(10, round(4 + 2 * math.log10(max(weight, 0.01)) * 1.5)))
        bar = c + "▮" * n + "<dark_gray>" + "▮" * (10 - n)
        L += ["    \"%d\":" % (i + 1), "      DisplayName: " + dq(c + "<bold>" + name),
              "      DisplayItem: " + dq(mat), "      Settings:", "        Custom-Model-Data: -1", "        Model:",
              "          Namespace: " + dq("astral" if model else ""), "          Id: " + dq(model or ""),
              "      DisplayAmount: %d" % max(1, min(64, amount))]
        if rar in ("epic", "legendary"):
            L += ["      DisplayEnchantments:", "        - " + dq("unbreaking:1")]   # brillo
        L += ["      DisplayLore:",
              "        - " + dq("<dark_gray>━━━━━━━━━━━━━━━━━━"),
              "        - " + dq("<gray>Rareza: " + RARITY_MINI[rar]),
              "        - " + dq(st),
              "        - " + dq(""),
              "        - " + dq("<gray>Probabilidad: <yellow><bold>" + ("%.2f" % weight).rstrip("0").rstrip(".") + "%"),
              "        - " + dq(bar),
              "        - " + dq("<dark_gray>━━━━━━━━━━━━━━━━━━"),
              "        - " + dq("<dark_gray>Clic al vendedor para tirar (" + str(g["cost"]) + "$)"),
              "        - " + dq("<dark_purple>Garantia: <light_purple>Epico seguro cada " + str(PITY[gid]) + " tiradas"),
              "      Weight: %s" % weight, "      Commands:"] + ["        - " + dq(c2) for c2 in cm + [f"astralgacha %player% {gid} ack false"]]
    return "\n".join(L) + "\n"


# Tiradas: clic al cofre -> menu en el chat con botones x1/x10/x25/x50. Cada boton hace /trigger gachatirar set <codigo>
# (codigo = numero de gacha * 100 + tiradas) y el cofre, cada 1/4 de segundo, mira a los jugadores cercanos con ese codigo.
# Varias tiradas: gira la ruleta UNA vez (con animacion) y cuando termina llegan los demas premios juntos (mass-open).
TIRADAS = [1, 10, 25, 50]
GACHA_NUM = {"gacha_rpg": 1, "gacha_monturas": 2, "gacha_cosmeticos": 3}
RULETA_TICKS = 140          # cuanto se espera a que termine la ruleta antes de dar el resto


def tirada_code(gid, n):
    return GACHA_NUM[gid] * 100 + n


def money(n):
    return f"{n:,}".replace(",", ".") + "$"


def sk(s):
    """Linea de skill de MythicMobs entre comillas simples (las comillas de adentro se duplican)."""
    return "  - " + q(s)


def gacha_skills():
    """Shift + clic al cofre: vitrina de premios / auto-eliminar y tu garantia. El clic normal abre el menu de tiradas (menus.py)."""
    L = ["# Gachas del lobby (generado por datapack-src/lobby.py)", ""]
    for gid, g in GACHAS.items():
        G = gid.upper()
        o, n = pity_obj(gid), PITY[gid]
        L += [f"AST_{G}_INFO:", "  Skills:",
              sk(f'command{{c="astralgacha <trigger.name> {gid} preview none"}} @self'),
              sk(f'message{{m="&7Tu garantia en esta gacha: &e<trigger.score.{o}>&7/{n}"}} @trigger'), ""]
    return chr(10).join(L) + chr(10)


# ------------------------------------------------------------------ TAB: panel lateral, tabulador y nombres
# Rango segun el poder total de AuraSkills (suma de niveles de skills)
RANKS = [(1500, "<gradient:#FFD24A:#FF7A2A><bold>Leyenda</bold></gradient>"), (800, "<light_purple><bold>Heroe</bold>"),
         (400, "<aqua>Veterano"), (150, "<green>Aventurero"), (0, "<gray>Novato")]

def daily_sidebar_conditions():
    from misiones import DAILIES
    lines = []

    for tier in range(3):
        missions = [d for d in DAILIES if d[1] == tier]
        lines.append(condition(f'diaria{tier}', f'{score(f"aq.done{tier}")}=1',
                               f'{PURPLE}✓ Cobrada', ref(f'diaria{tier}_activa')))
        lines.append(condition(f'diaria{tier}_activa', f'{score(f"aq.active{tier}")}=1',
                               ref(f'diaria{tier}_id{missions[0][0]}'), f'{MUTED}Sin aceptar'))
        for index, (did, _, _, counter, goal, _) in enumerate(missions):
            following = ref(f'diaria{tier}_id{missions[index+1][0]}') if index+1 < len(missions) else f'{PURPLE}Activa'
            status = f'{PURPLE}Activa: entrega'
            if counter:
                status, rules = meter(f'diaria{tier}_lista{did}', score(f'aq.{counter}'), goal,
                                      ' cm' if counter == 'ride' else '', f' {PURPLE}· Por cobrar')
                lines.append(rules)
            lines.append(condition(f'diaria{tier}_id{did}', f'{score(f"aq.d{tier}")}={did}',
                                   status, following))
    return "".join(lines)


def story_sidebar_conditions():
    from misiones import CHAPTERS
    total = len(CHAPTERS)
    states = [(0, f"{bar(0)} {TEXT}0/{total}")]
    states += [(done + 1, f"{bar(8 * done // total)} {TEXT}{done}/{total}")
               for done in range(1, total + 1)]
    return steps("historia", score("aq.state"), states)[1]


# Panel general de TAB; Minas Astrales conserva su tablero especifico.
def daily_count_conditions():
    lines = []
    for mask in range(8):
        name = f"daily_count_{mask}"
        checks = [f'{score(f"aq.done{t}")}{">=" if mask >> t & 1 else "<"}1' for t in range(3)]
        lines.append(f"  {name}:\n    type: AND\n    conditions:\n" + "".join(f'      - "{check}"\n' for check in checks)
                     + f'    true: "{mask.bit_count()}/3"\n    false: "{ref(f"daily_count_{mask+1}") if mask < 7 else "0/3"}"\n')
    return "".join(lines)

ASTRAL_ROWS = [
    ref("sidebar_world"), DIVIDER,
    f"{section('♟ Jugador')} {TEXT}%player%",
    f"{PURPLE}◷ {MUTED}Tiempo jugado {TEXT}{ref('playtime')}",
    f"{section('✦ Stats')} {PURPLE}❤ {TEXT}%player_health_rounded%/%player_max_health_rounded%",
    f"{PURPLE}⛃ {MUTED}Oro {TEXT}%vault_eco_balance_formatted%  {PURPLE}⚡ {MUTED}Poder {TEXT}%auraskills_power%",
    f"{PURPLE}☠ {MUTED}Monstruos {TEXT}%statistic_mob_kills%",
    DIVIDER,  # separa stats de diarias e historia (pedido 12/11/2026)
    f"{section('✎ Diarias')} {MUTED}· 00:00 ARG",
    *(f"{PURPLE}{icon} {MUTED}{label} {ref(f'diaria{i}')}"
      for i, (icon, label) in enumerate((("✦", "Fácil"), ("✧", "Media"), ("✶", "Difícil")))),
    f"{PURPLE}✎ {MUTED}Historia {ref('historia')}",
]  # Fecha e IP solo en el TAB (pedido 12/11/2026).
assert len(ASTRAL_ROWS) <= 15
from mobs.progreso_oleadas import sidebar_conditions
DUNGEON_ROWS = ASTRAL_ROWS[:8] + [
    f"{section('Mazmorra')} {TEXT}%condition:ad_room_1%",
    f"{PURPLE}%condition:ad_active%",
    f"{MUTED}Restantes {TEXT}%objective_score_{'{ad.left}'}%",
    *ASTRAL_ROWS[12:],
]
ASTRAL_BOARD = ('    mazmorra:\n      title: "'+TITLE+'"\n'
                '      display-condition: "%condition:ad_dungeon%=true"\n      lines:\n'
                + ''.join(f'        - "{row}"\n' for row in DUNGEON_ROWS)
                + f'    astral:\n      title: "{TITLE}"\n      lines:\n'
                + ''.join(f'        - "{row}"\n' for row in ASTRAL_ROWS))


# Los mismos colores, titulo y separadores que el panel lateral.
TAB_HEADER = [DIVIDER, TITLE, f"{section('♟ Jugador')} {TEXT}%player% {MUTED}· %condition:rango%", DIVIDER]
TAB_FOOTER = [
    DIVIDER,
    f"{section('✦ Stats')} {PURPLE}❤ {TEXT}%player_health_rounded%/%player_max_health_rounded%  {PURPLE}⛃ {MUTED}Oro {TEXT}%vault_eco_balance_formatted%  {PURPLE}⚡ {MUTED}Poder {TEXT}%auraskills_power%",
    f"{PURPLE}♟ {MUTED}Jugadores {TEXT}%online%/%server_max_players%  {PURPLE}· {MUTED}Ping {TEXT}%ping%ms  {PURPLE}· {MUTED}TPS {TEXT}%server_tps_1%",
    f"{PURPLE}⌖ {TEXT}%condition:mundo%  {PURPLE}· {MUTED}/spawn vuelve al lobby",
    *SERVER_ROWS, DIVIDER,
]
TAB_SECTIONS = ('header-footer:\n  enabled: true\n  designs:\n    default:\n      header:\n'
                + ''.join(f'        - "{row}"\n' for row in TAB_HEADER)
                + '      footer:\n' + ''.join(f'        - "{row}"\n' for row in TAB_FOOTER)) + r'''playerlist-objective:
  enabled: true
  value: "%player_health_rounded%"
  fancy-value: "<#F0E6FF>%player_health_rounded% <#D6B4FF>❤"
  title: "Vida"
  render-type: INTEGER
  disable-condition: ''
belowname-objective:
  enabled: true
  value: "%player_health_rounded%"
  fancy-value: "<red>❤ <white>%player_health_rounded% <dark_gray>| <aqua>⚡%auraskills_power%"
  fancy-value-default: ""
  title: "<red>❤"
  disable-condition: '%world%=lobby'
  view-distance: 10
scoreboard:
  enabled: true
  toggle-command: /sbtab
  remember-toggle-choice: true
  hidden-by-default: false
  delay-on-join-milliseconds: 1500
  scoreboards:
''' + ASTRAL_BOARD + "conditions:\n" + "".join(
    "  rango%d:\n    conditions:\n      - \"%%auraskills_power%%>=%d\"\n    true: \"%s\"\n    false: \"%s\"\n" % (
        i, th, txt, ("%%condition:rango%d%%" % (i + 1)) if i + 1 < len(RANKS) - 1 else RANKS[-1][1])
    for i, (th, txt) in enumerate(RANKS[:-1])).replace("rango0", "rango") + r'''  titulo:
    conditions:
      - "%luckperms_prefix%="
    true: "<dark_gray>ninguno"
    false: "%luckperms_prefix%"
'''

TAB_SECTIONS += sidebar_conditions()
TAB_SECTIONS += (playtime_conditions() + location_conditions() + location_conditions(centered=True) + daily_count_conditions() + daily_sidebar_conditions() + story_sidebar_conditions()
                 + weekday_replacements()) + '''placeholders:
  date-format: "EEEE"
  time-format: "HH:mm"
  time-offset: -3
  locale: "es-AR"
'''

TAB_SECTIONS = mines_sidebar(TAB_SECTIONS)
# Paneles por mundo: infinita, mini juegos, arenas y survival (panel_mundos.py).
from panel_mundos import apply as panel_por_mundo
TAB_SECTIONS = panel_por_mundo(TAB_SECTIONS)
from party import tab_sections as party_tab_sections
TAB_SECTIONS = party_tab_sections(TAB_SECTIONS)


TAB_GROUPS = r'''# Nombres en el tabulador y arriba de la cabeza (generado por datapack-src/lobby.py)
_DEFAULT_:
  tabprefix: "%luckperms-prefix% "
  tagprefix: "%luckperms-prefix% "
  customtabname: "<#F0E6FF>%player%"
  tabsuffix: " <#AA96C5>[<#D6B4FF>⚡ <#F0E6FF>%auraskills_power%<#AA96C5>]"
  tagsuffix: ""
'''

# Compatibilidad con configs que referencian las animaciones anteriores.
TAB_ANIMATIONS = ('astral_titulo:\n  change-interval: 1000\n  texts:\n'
                  f'    - "{TITLE}"\n'
                  'astral_ip:\n  change-interval: 1000\n  texts:\n'
                  f'    - "{SERVER_ROWS[-1]}"\n')


def spawn_yml():
    x, y, z, yaw = SPAWN
    return "\n".join(["spawns:", "  default:", f"    world-name: {WORLD}", f"    world: {WORLD}",
                      f"    x: {x}", f"    y: {float(y)}", f"    z: {z}", f"    yaw: {float(yaw)}", "    pitch: 0.0"]) + "\n"


# Carteles flotantes (text_display de Minecraft) arriba de cada cofre, con el color del cofre.
HOLO_COLOR = {"gacha_rpg": "#B07CFF", "gacha_monturas": "#7ED957", "gacha_cosmeticos": "#FF7BD5"}
HOLO_NAME = {"gacha_rpg": "Gacha de Armas", "gacha_monturas": "Gacha de Monturas", "gacha_cosmeticos": "Gacha de Cosmeticos"}
HOLO_DESC = {"gacha_rpg": "Armas, materiales y talismanes", "gacha_monturas": "Monturas con silla y mascotas",
             "gacha_cosmeticos": "Titulos y gorros"}


# NPC con modelo alto: (titulo, color, subtitulo, altura del cartel sobre los pies).
# 15/11/2026: Venta, Subastas, Tienda y Forja mas grandes (ESCALA_GRANDE), como los de Mini Juegos y Survival.
ESCALA_GRANDE = 1.7
# 23/11/2026: los 5 de adentro (techo a 4 bloques) chocaban con el techo. Ahora van donde estaba el nombre de
# MythicMobs (justo arriba de la cabeza; modelos de hasta 2,13 bloques) y ese nombre se saco (mythic.NOMBRE_EN_CARTEL).
ALTO_TECHO = 2.2
NAME_HOLOS = {
    "astral_npc_venta": ("Venta Rápida", "#55FF55", "Vendé tus objetos", ALTO_TECHO),
    "astral_npc_subastas": ("Subastas y Banco", "#FFAA00", "Comprá, vendé y guardá tu plata", ALTO_TECHO),
    "astral_npc_herrero": ("Forja", "#FF8A3D", "Mejorá y repará tu equipo", ALTO_TECHO),
    "astral_npc_minas": ("Minas Astrales", "#55FFFF", "Elegí una mina", 2.1),
    "astral_npc_arena": ("Arena PvP", "#FF5555", "Peleá sin perder tu equipo", 3.1),
    "astral_npc_cronista": ("Cronista", "#55FFFF", "Misiones diarias e historia", 2.8),
    "astral_npc_bazar": ("Bazar del Refugio", "#55FF55", "Mercado y subastas", ALTO_TECHO),
    "astral_npc_tienda": ("Tienda", "#FFAA00", "Comprá lo que necesites", ALTO_TECHO),
}
GRANDES = {"astral_npc_bazar", "astral_npc_venta", "astral_npc_subastas", "astral_npc_tienda", "astral_npc_herrero"}
# 23/11/2026 (pedido del dueno): el cartel grande (titulo + subtitulo) va AFUERA, en la entrada de cada puesto,
# donde estaba el rotulo chico (astral.amb.*, hecho a mano: se borra). Arriba del aldeano queda solo un nombre corto.
ENTRADA = {  # npc: (rotulo viejo, x, y, z de la entrada)
    "astral_npc_venta": ("astral.amb.venta", 174.5, 105.5, 163.5),
    "astral_npc_bazar": ("astral.amb.bazar", 178.637, 105.5, 163.5),
    "astral_npc_tienda": ("astral.amb.tienda", 182.5, 105.5, 163.5),
    "astral_npc_subastas": ("astral.amb.subastas", 204.198, 104.4, 186.552),  # donde lo pidio el dueno
    "astral_npc_herrero": ("astral.amb.herrero", 196.5, 104.3, 181.5),
}
NOMBRE_CORTO = {"astral_npc_venta": "Venta rápida", "astral_npc_bazar": "Bazar", "astral_npc_tienda": "Tienda",
                "astral_npc_subastas": "Subastas y Banco", "astral_npc_herrero": "Forja"}
# Carteles sueltos (sin NPC), donde los pidio el dueno: (titulo, color, subtitulo, x, y, z).
CARTELES_SUELTOS = {
    "gremio": ("Gremio de Cazadores", "#FFAA00", "Contratos de caza", 211.434, 107.9, 237.492),  # arriba de la Maestra (donde estaba Portales)
    "expediciones": ("Expediciones Astrales", "#FF7BD5", "Habla con el guardian", 178.699, 109.727, 225.649),
    "minijuegos": ("Mini Juegos", "#55FF55", "Parkour, droppers y Color Escape", 136.7, 109.4, 161.7),
    "survival": ("Mundo Survival", "#7ED957", "Tomá el tren", 109.0, 109.8, 191.9),
}
# 23/11/2026: textos sueltos pedidos por el dueno: (lineas [(texto, color, negrita)], x, y, z, escala).
TEXTOS_SUELTOS = {
    # arriba de las 2 maquinas (arcade y capsulas, MythicMobs puestos a mano en 134.5/138.6, 146.6)
    "maquinas": ([("Minijuegos", "#55FF55", True)], 136.53, 103.3, 146.58, 1.7),
    # frente al ranking de la Mazmorra Infinita, donde lo marco el dueno
    "rankings": ([("Los demás rankings están en sus respectivos lugares:", "#FFD24A", True),
                  ("Bosque Astral - Mina Astral - Parkour Spiral - Parkour Spiral2 - Parkour Paradise3", "aqua", False),
                  ("Podés ir a esos lugares y ver el top y sus recompensas semanales", "gray", False)],
                 139.7, 103.0, 137.974, 0.8),
}


def holo_cmds():
    import json
    out = ["# --- carteles flotantes arriba de los cofres (para rehacerlos: primero el kill)",
           f"execute in minecraft:{WORLD} run minecraft:kill @e[type=minecraft:text_display,tag=astral_holo]",
           f'execute in minecraft:{WORLD} run minecraft:kill @e[type=minecraft:text_display,tag=astral.amb.expediciones]']
    out += [f'execute in minecraft:{WORLD} run minecraft:kill @e[type=minecraft:text_display,tag={e[0]}]' for e in ENTRADA.values()]
    for gid, g in GACHAS.items():
        x, y, z, _ = NPC_POS["astral_npc_" + gid]
        col = HOLO_COLOR[gid]
        NL = chr(10)
        text = [{"text": "✦ " + HOLO_NAME[gid] + " ✦", "color": col, "bold": True},
                {"text": NL + HOLO_DESC[gid], "color": "gray"},
                {"text": NL + money(g["cost"]) + " por tirada", "color": "gold"},
                {"text": NL + "Epico garantizado cada ", "color": "white"},
                {"text": str(PITY[gid]) + " tiradas", "color": col, "bold": True},
                {"text": NL + "Clic: tirar  -  Shift+clic: premios", "color": "dark_gray"}]
        comp = json.dumps({"text": "", "extra": text})   # XXXX: la estrella llega bien por cualquier consola
        out.append(f"execute in minecraft:{WORLD} run summon minecraft:text_display {x} {y + 1.55} {z} "
                   f"{{Tags:[\"astral_holo\"],billboard:\"center\",shadow:1b,background:1073741824,"
                   f"line_width:220,text:{comp}}}")
    # Nombres arriba de los NPC cuyo modelo 3D tapa la etiqueta de MythicMobs (pedido 12/11/2026).
    NL = chr(10)
    for npc, (title, color, sub, height) in NAME_HOLOS.items():
        x, y, z, _ = NPC_POS[npc]
        if npc in ENTRADA:
            # nombre corto arriba del aldeano (escala normal) + cartel grande afuera, en la entrada
            corto = json.dumps({"text": "", "extra": [{"text": NOMBRE_CORTO[npc], "color": color, "bold": True}]},
                               ensure_ascii=False)
            out.append(f"execute in minecraft:{WORLD} run summon minecraft:text_display {x} {y + height} {z} "
                       f"{{Tags:[\"astral_holo\"],billboard:\"center\",shadow:1b,background:1073741824,"
                       f"line_width:200,text:{corto}}}")
            _, x, y, z = ENTRADA[npc]
            height = 0
        text = [{"text": title, "color": color, "bold": True}, {"text": NL + sub, "color": "gray"}]
        comp = json.dumps({"text": "", "extra": text}, ensure_ascii=False)
        esc = ESCALA_GRANDE if npc in GRANDES else 1
        tr = (f"transformation:{{translation:[0f,0f,0f],left_rotation:[0f,0f,0f,1f],scale:[{esc}f,{esc}f,{esc}f],"
              f"right_rotation:[0f,0f,0f,1f]}}," if esc != 1 else "")
        offset = 0   # 23/11: sin subida extra (los grandes estan bajo techo)
        out.append(f"execute in minecraft:{WORLD} run summon minecraft:text_display {x} {y + height + offset} {z} "
                   f"{{Tags:[\"astral_holo\"],billboard:\"center\",shadow:1b,background:1073741824,{tr}"
                   f"line_width:200,text:{comp}}}")
    for key, (title, color, sub, x, y, z) in CARTELES_SUELTOS.items():
        text = [{"text": "✦ " + title + " ✦", "color": color, "bold": True}, {"text": NL + sub, "color": "gray"}]
        comp = json.dumps({"text": "", "extra": text}, ensure_ascii=False)
        esc = ESCALA_GRANDE
        out.append(f"execute in minecraft:{WORLD} run summon minecraft:text_display {x} {y} {z} "
                   f"{{Tags:[\"astral_holo\",\"astral_holo_{key}\"],billboard:\"center\",shadow:1b,background:1073741824,"
                   f"transformation:{{translation:[0f,0f,0f],left_rotation:[0f,0f,0f,1f],scale:[{esc}f,{esc}f,{esc}f],right_rotation:[0f,0f,0f,1f]}},"
                   f"line_width:200,text:{comp}}}")
    for key, (lineas, x, y, z, esc) in TEXTOS_SUELTOS.items():
        text = [{"text": (NL if i else "") + t, "color": c, "bold": b} for i, (t, c, b) in enumerate(lineas)]
        comp = json.dumps({"text": "", "extra": text}, ensure_ascii=False)
        out.append(f"execute in minecraft:{WORLD} run summon minecraft:text_display {x} {y} {z} "
                   f"{{Tags:[\"astral_holo\",\"astral_holo_{key}\"],billboard:\"center\",shadow:1b,background:1073741824,"
                   f"transformation:{{translation:[0f,0f,0f],left_rotation:[0f,0f,0f,1f],scale:[{esc}f,{esc}f,{esc}f],right_rotation:[0f,0f,0f,1f]}},"
                   f"line_width:260,text:{comp}}}")
    # Cartel de ayuda arriba del Viajero (por encima de su nombre)
    x, y, z = AYUDA_POS
    NL = chr(10)
    text = [{"text": "¿Estás perdido y no sabes por dónde empezar?", "color": "#FFD24A", "bold": True},
            {"text": NL + "Puedes revisar el menú de opciones usando ", "color": "white"},
            {"text": "/menu", "color": "aqua", "bold": True},
            {"text": NL + "o los comandos para cada situación usando ", "color": "white"},
            {"text": "/comandos", "color": "aqua", "bold": True},
            {"text": NL + "Si no entiendes algo, ¡puedes pedir ayuda a un administrador!", "color": "gray"},
            {"text": NL + "¡Que tengas una gran aventura!", "color": "#B07CFF", "bold": True}]
    comp = json.dumps({"text": "", "extra": text})
    out.append(f"execute in minecraft:{WORLD} run summon minecraft:text_display {x} {y} {z} "
               f"{{Tags:[\"astral_holo\"],billboard:\"center\",shadow:1b,background:1073741824,"
               f"line_width:320,text:{comp}}}")
    return out


def commands():
    x, y, z, yaw = SPAWN
    C = ["# Comandos de consola (sin /) para dejar armado el lobby. Se pueden repetir sin problema.",
         "# El mundo se crea una sola vez con:",
         f"#   mv create {WORLD} normal --world-type FLAT --no-structures --no-adjust-spawn "
         "--generator-settings {\"layers\":[{\"block\":\"minecraft:air\",\"height\":1}],\"biome\":\"minecraft:the_void\"}",
         f"#   y despues se reemplaza world/dimensions/minecraft/{WORLD}/region/r.0.0.mca por el de la isla (con el server apagado).",
         "# --- mundo lobby: sin mobs, sin hambre, protegido",
         f"mvsetspawn {WORLD}:{x},{y},{z},{yaw},0",
         f"mv modify {WORLD} set difficulty peaceful",
         f"mv modify {WORLD} set pvp false",
         f"mv modify {WORLD} set hunger false",
         f"mv modify {WORLD} set gamemode adventure",
         f"mv modify {WORLD} set allow-weather false",
         f"mv gamerule set minecraft:advance_time false {WORLD}",
         f"mv gamerule set minecraft:spawn_mobs false {WORLD}",
         f"execute in minecraft:{WORLD} run minecraft:time set noon",
         f"execute in minecraft:{WORLD} run worldborder center 178 192",
         f"execute in minecraft:{WORLD} run worldborder set 360",
         f"rg flag -w {WORLD} __global__ build deny",
         f"rg flag -w {WORLD} __global__ pvp deny",
           "# WorldGuard worlds/lobby/config.yml: mobs.block-plugin-spawning: false; luego wg reload.",
           f"rg flag -w {WORLD} __global__ mob-spawning allow",
         f"rg flag -w {WORLD} __global__ fall-damage deny",
         f"rg flag -w {WORLD} __global__ invincible allow",
         f"rg flag -w {WORLD} __global__ item-drop deny",
         f"rg flag -w {WORLD} __global__ interact allow",
         f"rg flag -w {WORLD} __global__ chest-access deny",
         "# --- primera vez que entra alguien: aparece en el lobby",
         "# --- que a los OP no les llegue al chat cada comando que corre el server (mascotas, gachas...)",
         ] + [f"mv gamerule set minecraft:log_admin_commands false {w}" for w in ("lobby", "mina", "world", "world_nether", "world_the_end")] + [
         "mv config first-spawn-override true",
         f"mv config first-spawn-location {WORLD}",
         "mv config enforce-respawn-at-world-spawn false",
         "# --- titulos de la gacha en el chat (%luckperms_prefix%)",
         "papi ecloud download LuckPerms",
         "papi ecloud download Vault",
         "papi ecloud download Player",
         "papi ecloud download Server",
         "papi ecloud download Statistic",
         "papi ecloud download LocalTime",
         "papi reload",
         "# --- contadores de garantia (pity) de las gachas",
         ] + [f"scoreboard objectives add {pity_obj(gid)} dummy" for gid in GACHAS] + [
         "# --- tiradas x1/x10/x25/x50: botones del chat (/trigger) y apertura en masa de CrazyCrates",
         "scoreboard objectives add gachatirar trigger",
         "scoreboard objectives add gachaflag dummy",
         "lp group default permission set crazycrates.massopen true",
         "# shift + clic al cofre: ver premios (sudo crates preview); sin esto CrazyCrates dice 'No tenes permiso'",
         "lp group default permission set crazycrates.preview true",
         "# --- permisos de jugador",
         "lp group default permission set essentials.spawn true",
         "lp group default permission set essentials.balance true",
         "lp group default permission set essentials.balancetop true",
         "lp group default permission set essentials.pay true",
         "lp group default permission set essentials.worth true",
         "lp group default permission set essentials.help true",
         "# --- vendedores (MythicMobs). WorldGuard no deja aparecer mobs en el lobby: se habilita un momento",
         "# --- los cofres de las gachas van donde estaban los 3 cristales celestes",
         f"execute in minecraft:{WORLD} run setblock 208 101 185 minecraft:air",
         f"execute in minecraft:{WORLD} run setblock 211 101 191 minecraft:air",
         f"execute in minecraft:{WORLD} run setblock 208 101 197 minecraft:air",
         f"rg flag -w {WORLD} __global__ mob-spawning allow"]
    # Borrar antes de crear: si esta lista se corre dos veces no quedan NPC repetidos (pasaba el 11/11).
    # El lobby tiene que estar cargado (estar cerca o forceload) para que mm mobs kill los encuentre.
    for mid, (nx, ny, nz, nyaw) in NPC_POS.items():
        C.append(f"mm mobs kill {mid}")
        C.append(f"mm mobs spawn {mid} 1 {WORLD},{nx},{ny},{nz},{nyaw},0")
    C.append("# Herrero (mejora +1..+10): no tiene lugar fijo. Parate donde lo quieras, y como jugador (con OP):")
    C.append("#   /mm mobs spawn astral_npc_herrero   (con el mob-spawning allow de arriba todavia puesto)")
    C.append(f"rg flag -w {WORLD} __global__ mob-spawning allow")
    C += holo_cmds()
    C += bazar_cmds()
    return "\n".join(C) + "\n"


# ------------------------------------------------------------------ bazar y subastas
# El bazar ahora son menus (datapack-src/menus.py): mercado del servidor (RoyalBazaar) y subastas/ordenes (EzAuction).
# Los 4 puestos con cofres y alquiler se sacaron (ver docs/SERVIDOR.md, "Bazar y subastas").
def bazar_cmds():
    return ["# ============================== BAZAR Y SUBASTAS ==============================",
            "# menus de DeluxeMenus (build/menus/): los abre el aldeano 'astral_npc_bazar' con 'dm open bazar <jugador>'",
            "#   /mm mobs spawn astral_npc_bazar      /mm mobs spawn astral_npc_subastas   (con mob-spawning allow en el lobby)"]


def movement_mob():
    """Renueva Velocidad II solo en lobby; caduca tres segundos despues de salir."""
    return '''# Generado por datapack-src/lobby.py
astral_lobby_movimiento:
  Type: ARMOR_STAND
  Display: 'Control de velocidad del lobby'
  Health: 100
  Options:
    Invisible: true
    Marker: true
    Invincible: true
    Silent: true
    NoGravity: true
    Despawn: false
    Persistent: true
    Collidable: false
  Skills:
  - 'potion{type=SPEED;duration=60;level=1;hasParticles=false} @PlayersInWorld{targetcreative=true;targetinvulnerable=true;targetspectator=false} ~onTimer:20'
'''


def movement_commands():
    x, _, z, _ = SPAWN
    return ["# Velocidad II en todo el lobby. Instalar build/mythicmobs/mobs/lobby.yml y hacer mm reload.",
            "# Crear UNA sola vez el controlador invisible (no volver a spawnearlo si ya existe):",
            f"execute in minecraft:{WORLD} run forceload add {int(x)} {int(z)}",
            f"mm mobs spawn astral_lobby_movimiento 1 {WORLD},{x},98,{z}"]


def main():
    os.makedirs(os.path.join(OUT, "Essentials"), exist_ok=True)
    mm = os.path.join(HERE, "..", "build", "mythicmobs", "skills")
    os.makedirs(mm, exist_ok=True)
    with open(os.path.join(mm, "gachas.yml"), "w", encoding="utf-8") as f:
        f.write(gacha_skills())
    tab = os.path.join(OUT, "TAB")
    os.makedirs(tab, exist_ok=True)
    for name, txt in (("secciones-config.yml", TAB_SECTIONS), ("groups.yml", TAB_GROUPS), ("animations.yml", TAB_ANIMATIONS)):
        with open(os.path.join(tab, name), "w", encoding="utf-8") as f:
            f.write(txt)
    cc = os.path.join(OUT, "CrazyCrates", "crates")
    os.makedirs(cc, exist_ok=True)
    for gid, g in GACHAS.items():
        with open(os.path.join(cc, f"{gid}.yml"), "w", encoding="utf-8") as f:
            f.write(crate_yml(gid, g))
        with open(os.path.join(cc, f"{gid}_garantia.yml"), "w", encoding="utf-8") as f:
            f.write(crate_yml(gid, g, garantia=True))
        for guaranteed in (False, True):
            suffix = '_garantia' if guaranteed else ''
            with open(os.path.join(cc, f"{gid}{suffix}_suerte.yml"), "w", encoding="utf-8") as f:
                f.write(crate_yml(gid, g, garantia=guaranteed, suerte=True))
    with open(os.path.join(OUT, "Essentials", "spawn.yml"), "w", encoding="utf-8") as f:
        f.write(spawn_yml())
    with open(os.path.join(OUT, "comandos.txt"), "w", encoding="utf-8") as f:
        f.write(commands() + "\n".join(movement_commands()) + "\n")
    mob_dir = os.path.join(HERE, "..", "build", "mythicmobs", "mobs")
    os.makedirs(mob_dir, exist_ok=True)
    with open(os.path.join(mob_dir, "lobby.yml"), "w", encoding="utf-8") as f:
        f.write(movement_mob())
    from rankings import comandos as ranking_commands
    ranking = next(line for line in ranking_commands().splitlines() if 'astral_rank_minas' in line)
    with open(os.path.join(OUT, 'carteles-17-11.txt'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(holo_cmds() + [
            'execute in minecraft:lobby run minecraft:kill @e[type=minecraft:text_display,tag=astral_rank_minas]', ranking]) + '\n')
    with open(os.path.join(OUT, 'CrazyCrates', 'config-cambios.md'), 'w', encoding='utf-8') as f:
        f.write('# CrazyCrates: retirar Menu de las vitrinas\n\n'
                'Aplicar solo `gui.toggle: false` sobre el config vigente del servidor.\n'
                'Conservar todas las demas claves y las flechas de paginacion.\n\n'
                'Desde la raiz: `python tools/configurar_crazycrates.py <copia-config-vigente> '
                '--output .local/crazycrates-server/config-sin-menu.yml`.\n'
                'Subir esa copia a `plugins/CrazyCrates/config.yml` y ejecutar `crates reload`.\n'
                'El config completo y el JAR de terceros permanecen privados.\n')
    n = sum(len(g["rewards"]()) for g in GACHAS.values())
    print(f"lobby: {len(GACHAS)} gachas ({n} premios), {len(NPC_POS)} vendedores -> {os.path.abspath(OUT)}")


if __name__ == "__main__":
    main()
