# E1 — sets y ascender (07/12/2026, oculto, sin desplegar)

`datapack-src/sets_armadura.py --jdk <bin Java25>` genera AstralSets, el complemento
final de Defensa/ascenso y accesos privados sobre las interfaces ilustradas existentes.
Tabla completa y costos: [SETS_ARMADURA.md](SETS_ARMADURA.md).
Entrega exacta y pruebas pendientes en sala: [e1-armaduras](../build/deploy/e1-armaduras.md).
Mantener ambos interruptores privados; no requiere pack, R2 ni reemplazar mundos.
Al cambiar Defensa/Forja en el generador base, regenerar este complemento **al final**.
Importar `build` obtiene el registro sin escribir sus salidas ni versiones.

# Vacio Estelar (7f) y ajustes del 23/11/2026

- Vacio Estelar: fuente `datapack-src/vacio.py`, plugin `runtime/AstralVacio.java` (`/vacio entrar|vender|estado`; admin
  `meteorito|jefe|regenerar|crear`). Vetas = bloque de nota en campanilla (chime 0-15): no usar ese estado para otra cosa.
  Pack: `deploy_vacio.py` encima del ultimo FINAL. Ensayo: `tools/probar_vacio_paper.py`. Mundo creado con `build/vacio/comandos.txt`.
- AstralDueno (`dueno.py`): `/modo admin|jugador` y `/sala` (solo las UUID de `DUENOS`).
- Gachas desde Cosmeticos/Mascotas: copias `gacha_cosmeticos_cos` y `gacha_monturas_mas` (menus.GACHA_DESDE).
- Avisos de "update" apagados con `tools/sin_avisos_update.py` (repetir si se reinstala un plugin). Reinicio diario 06:00 AR:
  Tarea programada del panel (no ClearLag: en Empower un STOP no vuelve a prender solo).
- Ensayo de clases/invocaciones/mobs de mazmorra/modo/sala: `tools/probar_revision_23_11.py`.

# Cavernas de Cristal (7e) - 19/11/2026

Entrega preparada, sin desplegar: [cavernas-cristal](../build/deploy/cavernas-cristal.md).
Fuente unica `datapack-src/cavernas.py`; plugin `runtime/AstralCavernas.java` (generador, campamento, mobs y
guardianes, comisiones, venta, regeneracion). Vetas = bloque de nota en campana (bell 0-15): no usar ese estado para
otra cosa. Ensayo: `tools/probar_cavernas_paper.py` (mide densidad y plata/hora con `/cavernas medir`).

# Reforja de gemas (7d) - 19/11/2026

Entrega preparada, sin desplegar: [reforja-gemas](../build/deploy/reforja-gemas.md).
Fuente unica `datapack-src/gemas.py` (tabla, ranuras por tier, ventana Skript, drop temporal, plugin
AstralGemas); costos en `economia.py`. Cada gema es un encantamiento `astral:gema_<tipo>_<arma|armadura>_<q>`.
Texturas 64x64 de Gemini (`gemas_arte.py` recorta la hoja): `pack-source/assets/astral/textures/item/gemas/<tipo>_<q>.png`.
Marco y botones de Gemini: `pack-source/ref/reforja-frame.png` y `ref/gemini/gem_*.png`.
Herrero: boton GEMAS (51-52). OP: `/astralgema dar`. Ensayo: `tools/probar_gemas_paper.py`.

# Bastones perforantes y golemcitos - 17/11/2026

Entrega preparada: [bastones-golems-17-11](../build/deploy/bastones-golems-17-11.md).
Bastones I-X: tres objetivos distintos, dano 100/70/70; misma regla para fuego IV/VIII.
`escala.HECHIZO_PERFORA`, `spell_perfora.py` y `runtime/AstralSpell.java` conservan
hitboxes BetterModel, exclusiones y eventos normales de dano. Guia/fichas v26.
AstralDecor 1.20.0 y AstralEfectos 1.4.0 requieren reinicio junto al datapack.
Los golemcitos tenian 39 recursos fuera de `assets/`; `deploy_bastones_golems.py`
corrige solo esas rutas sobre el ultimo FINAL. No cambia modelos ni YAML.
Lista exacta, hashes y distincion tarea/acumulado en la entrega y en
[pendiente-17-11](../build/deploy/pendiente-17-11.md). R2 y servidor pendientes.

# Gachas, carteles y doble salto - 17/11/2026

Tanda posterior preparada: [mascotas, oceano y panorama](../build/deploy/mascotas-oceano-panorama-17-11.md).
Generadores `deploy_tanda17.py`, `panorama.py`, `oceano.py`, `mobs/mascotas.py`,
`tanda5a.py`; fuente del panorama propia versionada en `pack-source/panorama/`.
FINAL basado exactamente en 96286fbd; barril plano en todos los contextos.
Guardar barcos/texto con `/oceano decor guardar nombre`: [instrucciones](OCEANO_DECORACIONES.md).
Requiere apagado/reinicio y subir el FINAL a R2. Despliegue pendiente.

Entrega preparada, sin despliegue: [gachas-carteles-17-11](../build/deploy/gachas-carteles-17-11.md).
AstralDecor 1.17.0 evalua el pity premio por premio y conserva los lotes pendientes;
instalar junto a las doce cajas y los tres menus. Parche privado: solo `gui.toggle: false`.
Carteles: ejecutar `build/lobby/carteles-17-11.txt`; no ejecutar el setup completo.
Doble salto desactivado en todos los mini juegos y arenas registrados.
Paradise 3 conserva su largada original: diagnostico remoto y prueba jugando pendientes.
Lista acumulada, hashes y reinicio en [pendiente-17-11](../build/deploy/pendiente-17-11.md).

# Destello y Guia en pausa - 17/11/2026

Lista acumulada vigente: [pendiente-17-11](../build/deploy/pendiente-17-11.md).
Incluye bastones/interruptores, T6/XP/suerte, AstralDecor 1.15.0 y el datapack
privado CNK sin accesos adicionales de pausa. Requiere apagar y reiniciar.
Destello usa la API en el mismo mundo; ensayo local sin RESPAWN en world y lobby.
La causa del cartel remoto no se reprodujo; falta cliente real y conjunto de plugins remoto.
No cambia el resource pack. Despliegue pendiente de Claude con acceso al panel.

# Bastones e interruptores - 17/11/2026

Entrega conjunta pendiente: [efectos-direccion-interruptores](../build/deploy/efectos-direccion-interruptores.md).
Incluye ahora [tier T6, XP y suerte acumulable](../build/deploy/tier6-suerte.md),
AstralDecor 1.14.0 y datapack nuevo. Comparacion real de mass-open pendiente del JAR exacto de CrazyCrates.
Los interruptores apagan solo efectos nuevos de AstralEfectos y particulas de elemento
de Medio/Alto. Las particulas tradicionales permanecen siempre visibles.
El clic derecho de bastones exige Hechiceria antes de gastar mana; Espada de Agua y
Heroe Errante exigen Combate. Generar con `python build.py` o `python special_weapons.py`
(este ultimo tambien reconstruye el datapack para tomar los mismos requisitos PDC).
Instalar datapack, menu, AstralEfectos.jar y una sola copia activa de special_weapons.sk;
apagar y reiniciar. Archivos exactos, hashes y recargas en la entrega conjunta.

# Ventanas y mascotas - 16/11/2026

Entrega acumulada lista para instalar: [deploy-16-11](../build/deploy/deploy-16-11.md).
339 pruebas y ensayos locales aprobados; archivos publicos en GitHub. Empower y R2
siguen pendientes: la revision automatica no autorizo la instalacion por API.
Usar su manifest acumulado y FINAL, no los ZIP historicos de cada tanda.

Arte final posterior preparado, sin desplegar: [cargar-arte-16-11](../build/deploy/cargar-arte-16-11.md).
Items, materiales VI-X, Saltador, botella vanilla y navegacion con arte final;
Manzana de la Suerte conserva el ID `manzana_esmeralda`. Generadores `arte_1611.py`
y `deploy_arte_1611.py`; ITEM_VERSION 25. FINAL basado en mascotas-aurora-botones,
con Crop & Kettle autorizado por el dueno para R2. Instalar antes de mochilas-3d.

Entrega pendiente: [mascotas-aurora-botones](../build/deploy/mascotas-aurora-botones.md).
18 mascotas: Fenix y 17 cubee, en tres paginas de seis; IDs/niveles conservados.
Las cinco retiradas compensan una llave virtual de Monturas por permiso al entrar, una sola vez por UUID y mascota.
AstralOceano 1.4.0 deja de generar Aurora.
Arte final de las seis ventanas: `ventanas_1611.py`; reservas de navegacion con marca P: `navegacion_provisoria.py`.
Vistas publicas usan retratos de reserva; los retratos licenciados quedan solo en el FINAL privado.

# Goblin Mercader e iconos de cascos — 17/11 (pendiente)

Admin OP: `/astralmercader visita [jugador]` trae una visita comerciable de cinco
minutos; `/astralmercader irse` la termina. Desde consola indicar jugador conectado.
El destino debe estar vivo en `world`; creativo sirve para pruebas de OP. No usar
`mm mobs spawn` para comerciar: esa entidad no pertenece a una visita.
Los jugadores comunes no pueden forzar ni despedir visitas. Stock separado por UUID,
sin duplicar el mercader activo; visita natural SURVIVAL cada 40–60 minutos.

Generadores: `cascos_planos.py`, `mobs/mythic.py`, `mobs/mazmorra.py`,
`mobs/tanda3b.py`, `correcciones_goblin.py` y `build_privado.py`.
Regenerar Mythic, mazmorras y Fosa; compilar AstralDecor con `build_runtime.py`.
Armar entrega con `python datapack-src/deploy_cascos_silencio.py --client <cliente-oficial.jar>`.
El cliente, las vistas y los PNG derivados permanecen privados. El FINAL conserva
el panorama/barril de 98156c2; no publicar el arte ni instalar el ZIP público.
La auditoría de `mobs/silencio.py` sigue modelos directos y metaskills indirectas.
Al agregar mobs modelados, incluir `Options: Silent: true`; conservar `sound{...}`.

Archivos exactos, destinos y recargas en
[cascos-silencio-mercader-17-11](../build/deploy/cascos-silencio-mercader-17-11.md),
acumulado en [pendiente-17-11](../build/deploy/pendiente-17-11.md).
AstralDecor 1.18.0 y SHA-1 del pack requieren apagar/reiniciar. Solo YAML:
`mm reload`, sin reinicio, comprobar entidades nuevas. Despliegue pendiente de Claude.

# Guía para agregar cosas a AstralRPG

## Cocina (Crop & Kettle)

Integración preparada, sin desplegar: [entrega](../build/deploy/crop-kettle.md).
Crop & Kettle por maybejake añade cultivos y más de cien recetas en survival;
la olla se fabrica con un caldero y una fogata. Los avances y su recetario guían
la progresión. La Guía Astral incluye el acceso Cocina.
Generador: `datapack-src/crop_kettle.py`; originales y derivados exclusivamente
privados. Leer las restricciones de licencia y economía antes de instalar.

Disenos y retiro de alas preparados, sin desplegar: [disenos-pendientes.md](../build/deploy/disenos-pendientes.md).
Generadores `menus.py`, `menu_ui.py`, `companero_ui.py`, `gorros_ui.py` y `deploy_disenos.py`.
El FINAL parte de ad66e73 instalado y conserva el tren; no instalar el ZIP publico.

Santuario Azeroth preparado, sin desplegar: [santuario-azeroth.md](../build/deploy/santuario-azeroth.md).
Conversion privada: `tools/preparar_santuario_azeroth.py`; dimension y coordenadas:
`datapack-src/santuario_azeroth.py`. No crear este destino con Multiverse: lo registra el datapack.
Requiere reinicio y las dos regiones privadas del nuevo destino; Interstellar queda
como copia. El ensayo Paper no sustituye el combate ni las capturas con cliente real.

Tren lobby → survival preparado, sin desplegar: [tren-lobby.md](../build/deploy/tren-lobby.md).
`tren_lobby.py` genera AstralTrain, configuracion TrainCarts y un FINAL privado sobre
Alas/casco, conservando su contenido. No regenera AstralDecor ni el datapack de Recetas.
Requiere TrainCarts/BKCommonLib 2.0.0 y reinicio completo. Estacion desactivada hasta
confirmar por F3 el hueco de la montaña y espacio libre detras; no va en el pasto.
El Viajero sigue como respaldo hasta decidir su retiro. No subir mapas ni arte al repo publico.

Recetas de mesa preparadas, sin desplegar: [recetas-mesa.md](../build/deploy/recetas-mesa.md).
`build.py` exporta las mismas recetas de la Forja a `build/runtime/mesa.json`; `build_runtime.py`
lo incluye en AstralDecor 1.5.0. La mesa exige ingredientes exactos y niveles del resultado.
El libro verde desbloquea cada receta al tener un ingrediente; las de mas de nueve unidades
siguen solo en la Forja. La guia explica cuales aplican. Para abrirla con una tecla:
Opciones -> Controles -> Acciones rapidas. Regenerar datapack **y JAR** al cambiar recetas;
no requiere cambiar el resource pack. Reinicio completo para instalar ambos archivos.

Correccion de casco Carnivora y seguimiento de alas (sin desplegar):
[alas-casco.md](../build/deploy/alas-casco.md). Entrega posterior a Cosmeticos y tanda5a;
`deploy_alas_casco.py` conserva su FINAL y solo cambia dos wrappers privados.
`build.py` incluye la migracion puntual del casco sin reconstruir sus items.
Ensayo de estado Paper: `tools/probar_alas_casco_paper.py`; validacion visual con dos clientes pendiente.

Tanda 5a (preparada, sin desplegar): [entrega](../build/deploy/tanda5a.md).
Para proteger terreno en survival: pala de oro y clic derecho en dos esquinas. Minimo 6x6;
protege todo de fondo a techo. Se empieza con 36 bloques de area, sin ganar por tiempo.
`/shop` → Proteccion agrega area: 36 + 25 = 61, **no** un cuadrado 11x11.
Puede repartirse entre varias zonas, cada una de al menos 36 bloques.
`/trust jugador` comparte, `/untrust jugador` quita acceso y `/abandonclaim` libera la zona.
`/shop` → Mochilas compra un permiso permanente para 9, 27 o 54 espacios; `/bp` abre.
La mochila es virtual, persiste al morir y su contenido no pasa a AxGraves. No admite shulkers ni bundles.
Balance: `escala.py`; precios/probabilidades/configuraciones: `tanda5a.py`;
versiones verificadas: `tanda5a-versions.json`. Regenerar datapack con `build.py`
y luego `tanda5a.py --java <java25> --server <Paper-local>` para compilar el runtime propio.

NPC Tienda y decoracion: `deploy_tienda.py` prepara la entrega aislada sobre el pack
instalado, `preview_decor.py` renderiza las alas con pechera solo en privado y
`tools/probar_decor_paper.py` prueba AstralDecor con WorldGuard y reinicio local.
Ver [tienda-modelo.md](../build/deploy/tienda-modelo.md); no instalar el plugin de prueba en remoto.

Entrega conjunta posterior (sin desplegar): [yeti-bastones-guia.md](../build/deploy/yeti-bastones-guia.md).
`deploy_yeti.py` conserva el FINAL de Tienda y prepara YAML privados aislados;
`preview_plush.py` deja las vistas de peluches solo en privado. Usar la lista conjunta
para instalar ambas tareas en un reinicio. Lobby no admite colocar peluches, tampoco OP.

Mapa de dónde está cada cosa, cómo se agrega algo nuevo y cómo se sube al servidor (Empower Servers).
La parte de administración (plugins, comandos, problemas conocidos) está en [SERVIDOR.md](SERVIDOR.md).

> Regla de oro: **nada se edita a mano en el servidor si sale de un generador.** Se cambia el `.py` en
> `datapack-src/`, se regenera, se hace commit y push, y recién ahí se sube al servidor. Así el repo siempre
> tiene la versión buena y se puede rearmar todo.

---

## 1. Mapa del repositorio

```
AstralRPG/
├── CLAUDE.md                 Resumen para chats nuevos con Claude (reglas y dónde mirar)
├── README.md                 Qué es el proyecto y cómo se juega
├── BALANCE.md                Números de daño, élites y dificultad
├── docs/
│   ├── SERVIDOR.md           Administración: plugins, lobby, comandos, problemas conocidos
│   ├── GUIA.md               Este archivo
│   ├── IDEAS.md              Ideas pendientes del dueño, ordenadas por trabajo
│   ├── BOSQUE.md             Bosque Astral: tala con árboles que vuelven a crecer
│   └── CREDENCIALES.local.md Claves del servidor (solo en tu PC, Git lo ignora)
├── datapack-src/             TODO lo que se genera sale de acá
│   ├── items.py              Materiales, armas, armaduras, talismanes, lanzas, drops, élites
│   ├── tools.py              Taladros y motosierras
│   ├── textures.py           Qué textura usa cada ítem
│   ├── build.py              Arma el datapack: lógica, recetas, Forja, guía, hechizos, élites
│   ├── build_pack.py         Arma el resource pack
│   ├── gen_textures.py       Texturas generadas (armaduras, recolores)
│   ├── *_skins.py            Skins de armaduras de cada clase (Mago, Berserker, Arquero)
│   ├── cc0_textures.py       Texturas libres (créditos en pack-source/cc0/CREDITOS.txt)
│   ├── lobby.py              Lobby: gachas (CrazyCrates), cobro, panel TAB, spawn, comandos de consola
│   ├── menus.py              Menús de cofre (DeluxeMenus): /menu, /mascotas, gachas, bazar
│   ├── pack-source/          Texturas originales, referencias y modelos de BetterModel ya generados
│   └── mobs/
│       ├── creatures.py      Modelos 3D de las 17 criaturas y los 3 cofres de las gachas
│       ├── bbmodel.py        Motor que arma los .bbmodel (cubos, cajas redondeadas, elipsoides, texturas)
│       ├── build_models.py   Exporta los modelos y hace vistas previas 3D
│       ├── mythic.py         MythicMobs: vida, daño, drops, spawn, monturas, élites, jefes, vendedores (NPCS)
│       ├── mazmorra.py       Mazmorra Minas Olvidadas: salas, oleadas, mini jefes, Guardián, cofre final
│       ├── mascotas.py       Mascotas 3D: /mascotas, seguir al dueño, bonus por nivel, cómo se consiguen
│       └── bettermodel_config.yml  Config de BetterModel usada en el server
└── build/                    SALIDA (se sube al servidor; no se edita a mano)
    ├── AstralRPG-Items.zip         datapack → world/datapacks
    ├── AstralRPG-Textures.zip      resource pack (el servidor lo baja de R2)
    ├── models/*.bbmodel            → plugins/BetterModel/models/
    ├── mythicmobs/mobs/astral.yml  → plugins/MythicMobs/mobs/
    ├── mythicmobs/skills/astral.yml, gachas.yml → plugins/MythicMobs/skills/
    ├── mythicmobs/randomspawns/astral.yml → plugins/MythicMobs/randomspawns/
    └── lobby/
        ├── CrazyCrates/crates/*.yml  → plugins/CrazyCrates/crates/
        ├── TAB/                      → plugins/TAB/ (ver sección 5)
        ├── Essentials/spawn.yml      → plugins/Essentials/
        └── comandos.txt              comandos de consola para rearmar el lobby
```

---

## 2. Cómo agregar cada cosa

| Quiero agregar / cambiar... | Dónde | Después correr | Subir a |
|---|---|---|---|
| Un material, arma, armadura, talismán | `datapack-src/items.py` (y la textura en `textures.py`) | `python build.py` y `python build_pack.py pack-source` | datapack + resource pack |
| Daño por tier, vida de mobs, maná de bastones, vida mostrada | `datapack-src/escala.py` (ver `docs/ESCALA_TIERS.md`) | `python build.py`, `python gameplay.py`, `python lobby.py` | datapack + scripts + TAB |
| Una receta o lógica (hechizos, forja, guía) | `datapack-src/build.py` | `python build.py` | datapack |
| Armas especiales independientes (rayo, saltos, sismo, estallido) | `special_weapons.py`, `special_weapons.sk`, `special_weapons3d.py`; ver `docs/ARMAS_ESPECIALES.md` | `python build.py` y `python build_pack.py pack-source` | datapack + resource pack + script (`special_weapons.sk` en el servidor) |
| Forma 3D o colores de un arma (bastones, guadanas, espadas, hachas, arcos, Guantes Meteoro) | `datapack-src/varitas3d.py` (bastones y motor), `guadanas3d.py` o `armas3d.py` (una funcion por arma; los arcos tienen 4 modelos: quieto y 3 de tensado) | `python varitas3d.py`, `python guadanas3d.py` o `python armas3d.py` (vista previa en `build/previews/`) y `python build_pack.py pack-source` | resource pack |
| Un taladro o motosierra | `datapack-src/tools.py` | `python build.py` y `python build_pack.py pack-source` | datapack + resource pack |
| Una criatura nueva o cambiar su forma | `mobs/creatures.py` (agregarla a `ALL`) | `python mobs/build_models.py` | `build/models/*.bbmodel` + resource pack (ver 4) |
| Vida, daño, drops o dónde aparece una criatura | `mobs/mythic.py` (`MOBS`) | `python mobs/mythic.py` | `plugins/MythicMobs/...` + `mm reload` |
| Una montura nueva | `mobs/creatures.py` (con `saddle()` y en `MOUNTS`) + `mobs/mythic.py` (`kind="montura"`) | los dos de arriba | modelos + MythicMobs |
| Plata que da cada mob | `mobs/mythic.py` (`MONEY`, `ELITE_MONEY`) | `python mobs/mythic.py` | MythicMobs + `mm reload` |
| Un vendedor del lobby | `mobs/mythic.py` (`NPCS`) + posición en `lobby.py` (`NPC_POS`) | `python mobs/mythic.py` y `python lobby.py` | MythicMobs + spawnearlo (ver 5) |
| Premios, precio o probabilidades de una gacha | `lobby.py` (`rpg_rewards`, `mount_rewards`, `cosmetic_rewards`, `GACHAS`, `RARITY_WEIGHT`) | `python lobby.py` | `plugins/CrazyCrates/crates/` + `crates reload`; si cambia el precio también `gachas.yml` + `mm reload` |
| Garantía (pity) de una gacha | `lobby.py` (`PITY`) | `python lobby.py` | `gachas.yml` + `mm reload`, cajas + `crates reload`, y rehacer los carteles flotantes (final de `comandos.txt`) |
| Fases de un jefe | `mobs/mythic.py` (`FASES`) | `python mobs/mythic.py` | MythicMobs + `mm reload` |
| Afijos de élites | `mobs/mythic.py` (`AFIJOS`) | `python mobs/mythic.py` | MythicMobs + `mm reload` |
| Jefes ancestrales (eventos) | `mobs/mythic.py` (`ANCESTRALES`) | `python mobs/mythic.py` | MythicMobs + `mm reload` |
| Bonus de set por piezas | `items.py` (`SET_BONUS`) | `python build.py` | datapack (subir `ITEM_VERSION` si cambia la lore) |
| Costos de la mejora +1..+10 | `items.py` (`MEJORAS`, `MEJORA_DANO`, `MEJORA_VIDA`) | `python build.py` y `python mobs/mythic.py` | datapack + MythicMobs (el Herrero cobra la plata) |
| Cantidades de tiradas del menú (x1, x10...) | `lobby.py` (`TIRADAS`) y `mobs/mythic.py` (`_gacha`) | `python lobby.py` y `python mobs/mythic.py` | `gachas.yml` + `mobs/astral.yml` + `mm reload` |
| Mazmorra: salas, oleadas, mobs, premio | `mobs/mazmorra.py` (`SALAS`, `MOBS`, `PREMIO`) | `python mobs/mazmorra.py` | `plugins/MythicMobs/{mobs,skills}/mazmorra.yml` + `mm reload` (armado inicial: `build/mazmorra/comandos.txt`) |
| Mascotas: bonus, niveles, cómo se consiguen | `mobs/mascotas.py` (`MASCOTAS`); modelos en `mobs/creatures.py` | `python mobs/mascotas.py` (+ `build_models.py` y resource pack si cambia un modelo) | `plugins/MythicMobs/{mobs,skills}/mascotas.yml` + `mm reload` |
| Un menú de cofre (/menu, /mascotas, gachas, bazar) | `menus.py` (funciones `*_menu`) | `python menus.py` | `plugins/DeluxeMenus/gui_menus/` (y la lista en `config.yml`) + `dm reload` |
| Look de ventanas (piedra y oro) o del HUD (barra de ítems, corazones, comida, armadura, barras) | ventanas: `gui_textures.py` (recolorea las de Minecraft, necesita la carpeta `textures/gui` sacada del client.jar como argumento); HUD: `hud_rpg.py` (dibujado de cero, a 4x; **apagado** con `HUD_RPG = False` porque en el juego la barra de ítems salió rosa/negra) | `python gui_textures.py <carpeta gui>` → queda en `pack-source/gui/`, después `python build_pack.py pack-source` | resource pack |
| Panel de la derecha y `/sb` | `lobby.py` (TAB); `betterhud.py` (apagado y toggle) | `python lobby.py`, `python betterhud.py` | TAB y `astral_panel.sk`; ver `build/deploy/tanda1.md` |
| Un título nuevo para la gacha | `lobby.py` (`TITLES`) | `python lobby.py` | igual que arriba |
| Una línea del panel lateral o del tabulador | `lobby.py` (`TAB_SECTIONS`) | `python lobby.py` | `plugins/TAB/config.yml` (reemplazar esa sección) + `tab reload` |
| Rangos (Novato...Leyenda) | `lobby.py` (`RANKS`) | `python lobby.py` | igual que arriba |
| Precios de la tienda vanilla | En el server: `plugins/EconomyShopGUI/shops/*.yml` (no está en el repo) | — | `sreload` |
| Plata inicial, saldo mínimo | En el server: `plugins/Essentials/config.yml` (`starting-balance`, `min-money`) | — | `essentials reload` |

### Tips por tema

**Ítems**
- Todos los ítems de AstralRPG se dan con `loot give <jugador> loot astral:item/<id>`. El `<id>` es la clave en `items.py`.
- Si cambiás un ítem que la gente ya tiene, subí `ITEM_VERSION` en `build.py`: los viejos se actualizan solos al entrar.
- Los ítems usan `item_model` `astral:<id>`; por eso en la ruleta de las gachas se ven con su textura (`Model: Namespace astral, Id <id>`).

**Criaturas y modelos**
- Medidas: 16 unidades = 1 bloque, el frente mira al norte (-Z), el piso es y=0.
- Para dar volumen: `m.rcube(...)` (caja con bordes redondeados), `m.blob(...)` (elipsoide), `taper(...)` en `creatures.py` (colas, cuellos y picos que se afinan).
- Vista previa 3D sin entrar al juego: `python mobs/build_models.py salida_3d.png` (el nombre tiene que terminar en `3d.png`). Para ver solo algunas: `ONLY=chocobo,yeti SC=6 python mobs/build_models.py prev_3d.png`.
- Los huesos que empiezan con `p_` son asientos (`p_seat`) y el hueso `silla` se oculta hasta ensillar. No renombrarlos.
- Si cambian los modelos hay que regenerar los assets de BetterModel (ver sección 4).

**MythicMobs (cosas que ya nos mordieron)**
- En YAML, un skill con `: ` adentro (por ejemplo en un `message`) rompe el archivo. Poné el skill entero entre comillas simples o evitá `: `.
- Condiciones al hacer clic (`~onInteract`): usar `?~condicion` (del jugador que hace clic), no `?condicion`. Ejemplo: `?~hascurrency{a=1000}`, `?~crouching`.
- Para que un vendedor ejecute un comando *como el jugador* (abrir `/shop`, `/sellgui`, la vitrina de CrazyCrates), usar `command{c="sudo <trigger.name> <comando>"} @self`. `asTarget=true` no funcionó.
- Cobrar: `currencytake{a=N} @trigger`. Ver si alcanza: `?~hascurrency{a=N}`.
- Vida en porcentaje: `?healthpercent{p=<0.6}` (escala 0 a 1). `percenthealth` no existe. En `~onDamaged` se mira la vida de *antes* del golpe.
- Vida máxima de un mob: Minecraft la corta en 1024. Para jefes más duros usar Resistencia, no más vida.
- Comandos de plugins con condición: `execute if score <jugador> obj matches 30.. run crates ...` funciona desde MythicMobs. Leer un puntaje en un mensaje: `<trigger.score.obj>`. Condición: `?~score{o=obj;v=>29}`.

**Gachas**
- El vendedor (MythicMobs) cobra y corre `crates forceopen <gacha> <jugador>` → CrazyCrates gira la ruleta y ejecuta los `Commands` del premio.
- Shift + clic → `sudo <jugador> crates preview <gacha>` (la vitrina solo se abre como jugador).
- Las probabilidades se calculan solas: rareza (`RARITY_WEIGHT`) × peso del premio dentro de su rareza. Las 3 cajas suman 100 %.
- Un premio puede ser cualquier comando de consola con `%player%`: `loot give`, `mm egg give`, `give`, `lp user ... meta setprefix`, `eco give`.

---

## 3. Cómo subir cambios al servidor (Empower)

Desde el 07/11/2026 el servidor está en Empower Servers (`103.106.58.173:7004`). Datos y trampas del panel en [SERVIDOR.md](SERVIDOR.md#empower-lo-que-hay-que-saber-07112026).

### Lo básico
1. Regenerar con Python, commit y push a `main` (el resource pack se publica aparte en R2).
2. Entrar al panel https://gp.empowerservers.com/server/44d1ad66 (el dueño inicia sesión).
3. Subir o editar los archivos en Files (ver abajo).
4. Recargar el plugin o reiniciar, y mirar la consola por errores.

### Qué se recarga sin reiniciar
| Cambio | Comando de consola |
|---|---|
| MythicMobs (mobs, skills, gachas.yml) | `mm reload` |
| BetterModel (.bbmodel) | `bettermodel reload` (y además actualizar el resource pack, ver 4) |
| CrazyCrates | `crates reload` |
| TAB | `tab reload` |
| PlaceholderAPI | `papi reload` |
| EssentialsX | `essentials reload` |
| EconomyShopGUI | `sreload` |
| Datapack (`AstralRPG-Items.zip`) | reemplazar en `world/datapacks` y reiniciar |
| Plugins nuevos | subir el `.jar` a `plugins/` y reiniciar |

### Cómo se editan archivos en Empower
- **Files** deja editar, crear, subir (también `.jar`) y descomprimir `.zip` en cualquier carpeta. Para muchos archivos: subir un `.zip` y usar *Unarchive*. También hay SFTP (misma clave que el panel).
- **Plugins:** bajar el `.jar` de Modrinth, Hangar o Spigot y subirlo a `plugins/`. La pestaña Plugins del panel solo tiene versiones viejas. *Pull* desde URL existe, pero corta después de ~5 descargas seguidas.
- **Versions → Install:** dejar apagado **Wipe Server Files** (borra todo el servidor).
- **No tocar Startup → Docker Image:** tiene que quedar en Java 25.
- Para un mundo nuevo: crearlo con Multiverse, o subir su carpeta a `world/dimensions/minecraft/` con el server apagado.
- En Paper 26.1 todos los mundos están en `world/dimensions/minecraft/<overworld|the_nether|the_end|lobby>/`.

### Resource pack
Cada vez que cambia `build/AstralRPG-Textures.zip`:
1. Commit y push.
2. Ejecutar `python tools/subir_pack_r2.py build/AstralRPG-Textures.zip` (boto3). Sube a R2 y compara el SHA-1 de la descarga publica; imprime solo URL + SHA-1. `--dry-run` no usa red ni claves.
3. Guardar la URL fija `https://pub-5e0d1c63a1554ba7b8e33b038e1a06fe.r2.dev/AstralRPG-Textures.zip` en `resource-pack` y el hash verificado en `resource-pack-sha1` de `server.properties`. Mantener el servidor apagado durante la actualizacion del pack y las propiedades.
4. Reiniciar.

---

## 4. Modelos de criaturas → resource pack

Los modelos `.bbmodel` los convierte BetterModel en el servidor. Para que el resource pack los tenga:
1. `python mobs/build_models.py` y `python mobs/mythic.py`.
2. Levantar un servidor de prueba local con BetterModel y los `.bbmodel` (o usar el servidor) para que genere `plugins/BetterModel/build/assets`.
3. Copiar esa carpeta `assets` a `datapack-src/pack-source/bettermodel/assets`.
4. `python build_pack.py pack-source` → nuevo `AstralRPG-Textures.zip` → seguir los pasos de "Resource pack".
5. Subir los `.bbmodel` a `plugins/BetterModel/models/` y `bettermodel reload`.

---

## 5. Lobby: qué vive solo en el servidor

Algunas cosas no son archivos del repo sino estado del servidor. Están todas en `build/lobby/comandos.txt` para volver a armarlas:
- Protección de WorldGuard del lobby (`rg flag -w lobby __global__ ...`).
- Config de Multiverse (`mvsetspawn`, `mv config first-spawn-override true`, etc.).
- Permisos de LuckPerms del grupo `default` (`essentials.spawn`, `balance`, `pay`...).
- Expansiones de PlaceholderAPI (`papi ecloud download ...`).
- Los 6 vendedores (`mm mobs spawn astral_npc_...`). WorldGuard no deja aparecer mobs en el lobby, así que primero `rg flag -w lobby __global__ mob-spawning allow`, después los spawns, después `... deny` (ya está así en el archivo).
- Essentials `config.yml`: `starting-balance: 250`, `min-money: 0`, `newbies.spawnpoint: none`, `newbies.kit: ''`.

Para mover o reemplazar un vendedor: `mm mobs kill astral_npc_<nombre>` y volver a spawnearlo con la línea de `comandos.txt`.

**TAB:** `lobby.py` genera `build/lobby/TAB/secciones-config.yml`. En `plugins/TAB/config.yml` se reemplazan las secciones del archivo y se combinan las claves de `placeholders` y `placeholder-output-replacements` con las que ya existan. El panel usa las expansiones Statistic (tiempo jugado) y ScoreboardObjectives (misiones y minas). Para el panel de minas hay que copiar también el nuevo `astral_minas.sk` y recargarlo antes de ejecutar `tab reload`. `groups.yml` se reemplaza entero. Las animaciones (`astral_titulo`, `astral_ip`) se agregan al final de `animations.yml`.

Placeholders útiles para el panel o el tabulador: `%vault_eco_balance_formatted%`, `%player_health_rounded%`, `%player_max_health_rounded%`, `%player_level%`, `%auraskills_power%`, `%auraskills_<skill>%`, `%luckperms_prefix%`, `%statistic_mob_kills%`, `%server_tps_1_colored%`, `%condition:rango%`. Para probar uno: `papi parse <jugador> %placeholder%`.

---

## 6. Servidor de prueba local

Sirve para probar MythicMobs, BetterModel y el datapack sin tocar el servidor (sin economía ni gachas).
- Hubo uno en la carpeta temporal de Claude (`.../scratchpad/testsrv`, con su propio Java 25 en `jdk/`). Esas carpetas se pueden borrar; si no está, se rearma bajando Paper 26.1.2 y los mismos plugins.
- Arrancarlo, esperar a que cargue, y mirar el log buscando `Loaded N mobs`, `models are loaded` y errores.

---

## 7. Cosas importantes que no hay que olvidar

- **El repo es público.** Nunca commitear contraseñas; van en `docs/CREDENCIALES.local.md` (ignorado por Git). Tampoco subir mapas de terceros al repo.
- **Respaldos:** El dueno contrato el servicio pago **Respaldos Diarios** de Empower: cada 4 horas, fuera del servidor y administrado por Empower. En el panel hay un respaldo manual bueno del 10/11 (558 MB). Los backups del panel fallan con carpetas que cambian; `.pteroignore` en la raiz excluye `logs`, `cache`, `.cache`, `libraries`, `versions`, `crash-reports`. La tarea programada del panel "Backup diario" fallo en la prueba (0 MB); no contar con ella como respaldo valido.
- **El servidor está prendido 24/7** en Empower. Si no conecta, mirar en el panel que diga Running y revisar la consola.
- **AuraSkills necesita el preset `legacy.zip`** para que existan Forja y Hechicería.
- **Versiones fijas:** Paper 26.1.2, Stellarity 5.4.2 (la 6.x crashea), ExcellentEnchants 5.4.3 con NightCore 2.16.7. No usar ExcellentCrates (la 7.x no se puede configurar por archivo y la 6.x no anda con este NightCore).
- **Chat de los OP lleno de "Se ha cambiado la puntuación...":** es la regla `log_admin_commands`; está apagada en los 5 mundos (ver `build/lobby/comandos.txt`). Si se crea un mundo nuevo, apagarla también ahí.
- **Un comando nuevo de DeluxeMenus sale en rojo en el chat pero funciona:** el juego del jugador no lo conoce hasta que vuelve a entrar.
- **Los huevos de monturas y criaturas no funcionan en el lobby**: el lobby tiene `mob-spawning allow` (para los vendedores), así que desde el 25/11 cada montura, Mapache y Pingüino que aparece en `lobby` se borra al instante (`mobs/mythic.py`, `?world{w=lobby}`) y el huevo vuelve al jugador más cercano. Igual no se podrían montar ahí: WorldGuard bloquea `ride` porque `build` está en deny.
- Después de cualquier cambio: revisar la consola. Los avisos `ExampleQuest...` de MythicMobs y los de GeoIP de AuthMe son normales.

## Estrella del Menu (slot 9)

Cada jugador recibe una Estrella del Nether **Menu Astral** en el slot 9 de la barra,
tambien en creativo y en arena. Clic derecho o izquierdo abre `/menu`, un cofre con
iconos vanilla, saldo y accesos a servicios. Ese slot queda reservado: si tenia un
objeto, se mueve a un slot libre del inventario; si el inventario esta lleno,
se suelta a los pies con todos sus componentes y cantidad. No se borra. La estrella se repone al entrar,
reaparecer, cambiar de mundo y cada 5 segundos. No requiere otro resource pack.

Generadores: `datapack-src/estrella_menu.py` y `menus.py`; `build.py` incorpora las
funciones `astral:menu_star/*` al datapack. Desde `datapack-src/`: `python estrella_menu.py`,
`python menus.py`, `python build.py`.

Subir `build/gameplay/astral_estrella.sk` a `plugins/Skript/scripts/astral_estrella.sk`,
`build/AstralRPG-Items.zip` a `world/datapacks/AstralRPG-Items.zip`, y los menus
`principal.yml` y `comandos.yml` de `build/menus/DeluxeMenus/gui_menus/` a la misma
carpeta dentro de `plugins/DeluxeMenus/gui_menus/`. Registrar `portales: {file: portales.yml}`
en `gui_menus` de `plugins/DeluxeMenus/config.yml` conservando las otras entradas.

**Apagar para reemplazar el datapack y volver a iniciar.** Luego `dm reload` y
`skript:skript reload astral_estrella` (usar el nombre completo evita el alias `sk`
de AuraSkills). El arranque ya carga el datapack; `minecraft:reload` solo si hace
falta recargarlo despues. Admin OP: `/estrella [jugador]`. La lista exacta y las
pruebas en juego estan en `build/gameplay/estrella-despliegue.txt`.

La proteccion cubre movimientos, drops, mano secundaria y ventas por inventario.
Las ventas directas `/sell`, `/sellall`, `/sellhand` y `/sellinventory` se redirigen
con un aviso a `/sellgui`, porque algunas variantes incluyen todos los slots.
`/ah sell` con la estrella seleccionada se cancela. La muerte quita la estrella de
los drops y del inventario antes de las tumbas; se entrega otra al reaparecer.
Revisar consola y comprobar estas interacciones en el servidor con AxTrade,
EconomyShopGUI, CrazyAuctions y AxGraves: las pruebas locales no sustituyen esa revision.


## Parkour y Arenas PvP

Los selectores `/parkour` y `/arenas`, sus aldeanos, llegadas OP y reglas salen de
`datapack-src/minijuegos.py` (listas `PARKOURS` y `ARENAS`). Regenerar con
`python menus.py`; incluye el Skript de gameplay actualizado, sin cambiar el resource pack.
Instalación, ZIP privados, coordenadas por revisar y pruebas en
[Parkour y Arenas](PARKOUR_Y_ARENAS.md). Lista exacta para el servidor:
`build/minijuegos/despliegue.txt`. Los mundos se instalan como destinos nuevos;
jamás se reemplaza `world`. Las arenas TFT requieren fijar su punto con OP antes de viajar.

Panel lateral actual: TAB (`lobby.py`), BetterHud apagado por defecto; `/sb` en `betterhud.py` controla TAB. Ver `build/deploy/tanda1.md`.

## Circuito de assets privados y dos packs

La tanda 4a incorpora un circuito separado: [pasos completos y tabla de mascotas](TERCEROS.md). El pack publico se regenera como siempre, sin arte privado. Preparar modelos con `python datapack-src/build_privado.py --prepare`, convertir TODOS los modelos en BetterModel local y combinar con `--assets <build/assets>`. El pack FINAL sale en `<ASTRAL_PRIVADO>/build/AstralRPG-Textures.zip`; ese es el que se pasa a `tools/subir_pack_r2.py` para el servidor. El publico sigue siendo reproducible sin el clon privado. Auditar los archivos versionados con `python tools/verificar_terceros.py` antes de publicar codigo. No copiar estos assets a pack-source ni commitearlos en el repo publico.

Correccion urgente del 11/11: `pack_audit.py` comprueba referencias de todos los modelos,
PNG del atlas y capas de armadura; `build_pack.py` y `build_privado.py --assets` la
ejecutan antes de reemplazar el ZIP. Los PNG reales fuera de item/block se normalizan;
los sprites sinteticos de adornos se validan contra las paletas declaradas del atlas.
`preview_pack_gui.py` renderiza los 31 items afectados desde el ZIP FINAL; su imagen
queda solo en el repositorio privado. `deploy_urgente.py` prepara la entrega aislada
y [la lista de instalacion](../build/deploy/urgente-mascotas-texturas.md).
Las llegadas de mazmorras se mantienen en `mobs/rutas_mazmorras.py`: cambiar esa tabla,
regenerar `mobs/mazmorra.py`, `viajes_mazmorras.py` y `build.py`, y correr `test_urgente`.


## Balance de equipo especial y agua (16/11/2026, pendiente de instalar)

Entrega y destinos: [balance-especiales-agua.md](../build/deploy/balance-especiales-agua.md).
Asura es T4: +10% de daño base frente a Espada del Coloso; el cuarto golpe directo
al mismo enemigo en 5 segundos pega +50% y cura 5% de vida máxima. Carnívora es T3:
+5% de defensa por pieza; con las cuatro piezas cura 3% de vida máxima al matar un mob.
Los talismanes I/II/III dan 5%, 10% y 20%; Roca también multiplica la Defensa Astral.
Las lanzas T1–T10 muestran daño propio del tier (90% de espada), sin multiplicar dos
veces con sus encantamientos antiguos cuando se actualizan.

La Espada de las Mareas dispara agua con clic derecho: 3.186 de daño, 90 de maná,
1,1 segundos de recarga. El Hacha pega +25% bajo el agua; las flechas del Arco de
las Mareas mantienen el rozamiento del aire. El Pico elimina la penalidad de agua.
El set completo permite respirar sin límite y, sumergido, da visión nocturna y nado
horizontal sostenido x1,5 (calibrado en Paper). Se conservan las pociones de visión
ajenas y Gracia del Delfín. La visión propia se retira al salir o quitar una pieza.
Todas las fichas muestran tier, estadísticas, requisitos y habilidades; la migración
conserva encantamientos, mejoras y desgaste. El desgaste queda limitado a 1 por golpe.
Las durabilidades cubren un presupuesto de 12 mazmorras de 200 golpes recibidos
(o 600 usos de arma por partida); Infinita puede superar ese presupuesto.

## Monturas y premios Basura (17/11, pendiente)

Generadores: `mobs/mythic.py`, `lobby.py`, `menus.py`, `build_runtime.py` y `deploy_monturas.py`.
Editar `runtime/AstralMounts.java` para silla/propiedad, nado y frio. Pesos de Monturas separados en
`gacha_balance.py`; conservar los de Armas/Cosmeticos. Regenerar los cinco y seguir
[monturas-17-11](../build/deploy/monturas-17-11.md). Requiere reinicio por AstralDecor 1.16.0;
usar las copias privadas de los dos YAML para conservar los modelos de las entregas anteriores.
El pack FINAL y los mundos no cambian por esta tarea.


## Bazar Astral privado (fase 1, 25/11/2026)

Desde `datapack-src/`: `python bazar.py --jdk <bin Java 25>` genera exclusivamente
`build/bazar/AstralBazar.jar`, `config.yml`, `productos.yml` y la entrega
`build/deploy/bazar-fase1.md`. Especificación vigente: [BAZAR_FASE1.md](BAZAR_FASE1.md).
Solo productos Astrales; equipo únicamente se liquida al servidor. `publico: false`
y permiso default false. No cambia el NPC ni DeluxeMenus. Requiere reinicio;
despliegue pendiente, solo ByTrainx hasta prueba y diseño. Ensayo local:
`python tools/probar_bazar_paper.py --java <bin Java 25>` desde la raíz.
