# Arte y construcciones de sistemas (E4, E5, E8, E9, E10) — solo arte, sin logica ni despliegue

Entrega preparada el 08/12/2026 por Antigravity siguiendo la decision del dueno: **todo el arte, modelos 3D, menus ilustrados y construcciones quedan listos con su manifiesto** para que Codex los conecte en las tandas E4, E5, E8, E9 y E10 sin dibujar ni construir nada.

- **Generador maestro:** `datapack-src/arte_sistemas.py` (orquesta `arte_sistemas_mobs.py`, `arte_sistemas_marinos.py`, `arte_sistemas_menus.py`, `arte_sistemas_ruinas.py` y `arte_sistemas_mazmorras.py`).
- **Manifiesto unificado para Codex:** `datapack-src/pack-source/arte_sistemas/manifiesto.json`.
- **Integracion no destructiva:** `datapack-src/mobs/build_models.py` (suma los 15 `.bbmodel` nuevos al flujo de modelos) y `datapack-src/build_pack.py` (inyecta los 5 menus ilustrados HD en el bloque PUA `0xF700..0xF75F` sin colisiones).

---

## 1. Resumen de entregables

### 1.1 Jefes de caza (E4) — 4 modelos `.bbmodel` en `build/models/`
Tamanos **jugables** (3,0 a 5,3 bloques a `s=1.0`, NO 40 bloques), con `b_astral_hitbox`, `mtag_nombre` y 6 animaciones cada uno:

| ID | Dimensiones (s=1.0) | Hitbox | Animaciones para Codex |
|---|---|---|---|
| `astral_rey_colmena` | 5,69 x 3,18 x 4,01 b | 3,25 x 2,75 x 3,00 b | `idle`, `walk`, `attack`, `telarana`, `salto_colmena`, `death` |
| `astral_lobo_eclipse` | 2,00 x 3,38 x 5,54 b | 2,25 x 3,00 x 3,50 b | `idle`, `walk`, `attack`, `aullido`, `zarpazo_eclipse`, `death` |
| `astral_senor_brasas` | 3,88 x 4,53 x 1,33 b | 3,00 x 4,12 x 2,00 b | `idle`, `walk`, `attack`, `golpe_magma`, `escudo_brasas`, `death` |
| `astral_coloso_vacio` | 4,41 x 5,33 x 1,24 b | 2,25 x 5,25 x 1,50 b | `idle`, `walk`, `attack`, `pulso_vacio`, `clones_vacio`, `death` |

Preview comparativo (junto a `jefes-de-caza.png` y 3 jefes actuales): `build/previews/arte-jefes-caza.png`.

### 1.2 Criaturas marinas (E5) — 10 modelos `.bbmodel` en `build/models/`
Todas con `idle`, `walk`, `swim`, `attack`, `death`, `b_astral_hitbox` y `mtag_nombre` (el Leviatan agrega `rugido_astral`):
`astral_calamar_abisal`, `astral_anguila_electrica`, `astral_cangrejo_acorazado`, `astral_serpiente_marina`, `astral_medusa_tormenta`, `astral_ahogado_ancestral`, `astral_tiburon_astral`, `astral_salamandra_magma`, `astral_golem_magma_marino`, y **`astral_leviatan_astral`** (legendario, largo sinuoso en S de 8,12 b con hitbox compacta `2,38 x 2,62 x 4,50 b` para nadar en el agua del Oceano Astral sin trabarse).

Preview comparativo: `build/previews/arte-criaturas-marinas.png`.

### 1.3 Maestra del Gremio (E4, NPC del lobby) — `build/models/astral_npc_maestra_gremio.bbmodel`
Mismo rig 3D chibi-heroico que los NPCs actuales de `npc_tanda3c.py` (hitbox jugador `0,6 x 1,8 b`, animaciones `idle` y `saludo`). Lista para un `VILLAGER` NoAI con `model{m=astral_npc_maestra_gremio}` y `state{s=saludo} @self ~onInteract`.

Preview comparativo (junto a `astral_npc_mago`, `astral_npc_herrero` y referencia): `build/previews/arte-maestra.png`.

### 1.4 Menus ilustrados HD 2x (6 filas, 54 slots) — `datapack-src/pack-source/arte_sistemas/menus/`
Grilla exacta de 9 columnas (`x=31+18*c`, `y=57+18*r`), huecos interiores transparentes para items reales (cero iconos pintados dentro de los slots), tira clara de `Inventario` y bloques Unicode PUA libres `0xF700..0xF75F` (63 glifos sin colisiones):

| ID | Sistema | Bloque PUA | Slots libres | Uso rapido (DeluxeMenus / Paper) |
|---|---|---|---|---|
| `gremio_cazadores` | E4 | `0xF710..0xF71F` | 22 | 4 pergaminos verticales (cols 1,3,5,7; filas 1-3) + 4 escudos fila 4 + nav |
| `pesca` | E5 | `0xF720..0xF72F` | 40 | 3 estantes marinos completos (`9..35`), pestanas (`37,39,41,43`), Pez del Dia (`1`) |
| `clanes` | E9 | `0xF730..0xF73F` | 35 | Filas etiquetadas `BANCO` (`9` + `11..17`), `MIEMBROS` (`18` + `20..26`), `MISIONES` (`27` + `29..35`) |
| `libro_cronista` | E10 | `0xF740..0xF74F` | 21 | Pagina izq. ilustrada sin slots; pag. der. nav (`5..8`) + grilla 3x3 (`14-16,23-25,32-34`) + hitos (`41..43`) |
| `mazmorras_mods` | E8 | `0xF750..0xF75F` | 19 | Izq. `SEMANA` (`10,19,28,37`); Der. `REPORTE` con laurel en nota (`15`) y stats (`22..25,31..34`) |

El titulo exacto (`&f\uf700...`) y el desglose completo de slots por zona estan en `manifiesto.json` (`menus[*].titulo_deluxemenus` y `slots_libres`).
Preview comparativo: `build/previews/arte-menus.png`.

### 1.5 Ruinas Astrales (E10) — `datapack-src/pack-source/arte_sistemas/ruinas/`
6 estructuras vanilla con huella fiel a la referencia, exportadas en `.schem` (Sponge v2 WorldEdit), `_comandos.txt` (comandos `setblock ~x ~y ~z` relativos) y `.json` con coordenadas relativas de cada pieza y cofre:
- `observatorio` (`9x8x11`, 158 blq): 3 pedestales estelares + cofre.
- `cripta` (`7x7x9`, 198 blq): 3 tablillas runicas + cofre.
- `pozo_mareas` (`9x7x9`, 197 blq): 3 compuertas/palancas de canales de agua + cofre.
- `santuario_brasas` (`7x8x11`, 155 blq): 3 braseros (`campfire[lit=false]`) + cofre.
- `jardin_eco` (`11x8x11`, 230 blq): 4 campanas colgantes + cofre.
- `umbral_vacio` (`9x9x13`, 159 blq): nucleo central + 3 cristales rotables + cofre.

Preview isometrico: `build/previews/arte-ruinas.png`.

### 1.6 Secretos y Salas de Acertijo de Mazmorras (E8) — `datapack-src/pack-source/arte_sistemas/mazmorras/`
Leidos en **solo lectura** de `.local/mapas/server/<mundo>/region/*.mca` (ningun bloque ni region de terceros entra al repo):
- **5 mazmorras reales** (`mina`, `bosque`, `tumba`, `cumbre`, `forja`): cada una con **3 secretos** (`palanca_escondida`, `pared_falsa` usando el bloque exacto de esa pared real, `cofre_parkour`) + **1 sala de acertijo** (`mina`/`forja`: `palancas_orden`, `bosque`: `placas_simultaneas`, `tumba`: `memoria_bloques`, `cumbre`: `piso_prohibido`). Incluye `<id>_comandos.txt` (comandos absolutos listos para consola/funcion y replicables en copias `_2.._6`) y `<id>.json` (posiciones y estados inicial/abierto para reinicio por copia en `mazmorras_copias`).
- **4 mazmorras sin mapa local** (`santuario`, `fosa`, `nave`, `infinita`): cubiertas con **7 prefabs relativos** en `mazmorras/prefabs/` (`prefab_palanca_escondida`, `prefab_pared_falsa`, `prefab_cofre_parkour`, `prefab_acertijo_palancas`, `prefab_acertijo_placas`, `prefab_acertijo_memoria`, `prefab_acertijo_piso`), listos para `/secreto poner` y `/acertijo poner` de Codex.

Previews antes/despues y prefabs: `build/previews/arte-mazmorras-secretos.png` y `build/previews/arte-mazmorras-prefabs.png`.

---

## 2. Autoevaluacion honesta

**Lo que salio muy bien:**
- **Maestra del Gremio (`astral_npc_maestra_gremio`)** encaja al milimetro con `astral_npc_mago` y `astral_npc_herrero` (proporciones, paleta, carcaj, pergamino, trofeo de craneo, mechon blanco sin tapar ojos).
- **Los 4 jefes de caza** tienen siluetas muy reconocibles (las 8 patas arqueadas de la arana con panal dorado, la melena plateada y runas del lobo, el torso en V con grieta de magma y cuernos curvos del golem, y el Coloso Vacio con cristal central y 6 cubos flotando a una altura jugable de 5,3 b). Todos traen 6 animaciones claras y hitbox dedicada.
- **Las 10 criaturas marinas** se diferencian al instante (tridente cian del ahogado, constelaciones del tiburon y del Leviatan, rayos de la medusa, corales del golem marino).
- **Los 5 menus ilustrados HD** tienen alineacion pixel-exacta con la grilla 9x6, cero iconos pintados dentro de los slots y cero colisiones de Unicode (`0xF700..0xF75F`).
- **Las 6 ruinas y los 20 lugares reales de mazmorras** se validaron contra bloques solidos reales (incluyendo filtro para impedir que una pared falsa use puertas, escaleras o agua).

**Limites y puntos a revisar en juego con cliente real:**
1. **Modelos BetterModel en vivo:** las vistas previas CPU (`preview3d`) no certifican el render final de BetterModel 3.6.0 dentro de Minecraft 26.1.2 (iluminacion emisiva de ojos/magma/cristales, suavizado de keyframes catmullrom en `telarana`/`rugido_astral`, y colision real del `astral_leviatan_astral` bajo el agua). Conviene que Codex agregue `brightness` en MythicMobs para los huesos/piezas brillantes si quiere brillo maximo de noche.
2. **Menus ilustrados:** estan hechos 100% por pixel-art procedural HD 2x para garantizar alineacion exacta y reproducibilidad sin arte externo. Comparados con `ventanas_20_11` (basados en ilustraciones Gemini de 2000px), son mas nitidos en la grilla y mas livianos, pero menos pictoricos en los bordes externos; si el dueno quiere bordes mas organicos en alguno, se puede re-exportar solo ese PNG en `arte_sistemas/menus/` sin cambiar ni un glifo ni una coordenada de slot.
3. **Etiquetas de Clanes (`MIEM/BROS`, `MISI/ONES`):** al ir dentro de 1 columna (36 px HD) junto al boton de col 0, se partieron en dos lineas para no recortarse; en cliente real conviene revisar legibilidad a escala GUI 2x/3x.
4. **Mazmorras reales:** aunque cada punto fue verificado contra los `.mca` locales (piso solido, aire libre, pared de bloque completo, distancia minima a `centro`/`llegada`), el dueno debe recorrer los 4 puntos de cada mazmorra en `/modo admin` antes de aplicar los comandos en las 6 copias, en particular `bosque` (terreno natural con desniveles y agua cerca de `sala2`) y `forja` (verificar visibilidad del mini parkour sobre la roca volcanica).

---

## 3. Despliegue pendiente (para Claude despues de que Codex conecte E4/E5/E8/E9/E10)

> Esta tanda NO despliega nada ni sube a R2 ni modifica mundos. Lista exacta para cuando se instale:

1. **Modelos BetterModel (`.bbmodel`) -> `plugins/BetterModel/models/`** (15 archivos nuevos de `build/models/`):
   - `astral_rey_colmena.bbmodel`, `astral_lobo_eclipse.bbmodel`, `astral_senor_brasas.bbmodel`, `astral_coloso_vacio.bbmodel`, `astral_npc_maestra_gremio.bbmodel`
   - `astral_calamar_abisal.bbmodel`, `astral_anguila_electrica.bbmodel`, `astral_cangrejo_acorazado.bbmodel`, `astral_serpiente_marina.bbmodel`, `astral_medusa_tormenta.bbmodel`, `astral_ahogado_ancestral.bbmodel`, `astral_tiburon_astral.bbmodel`, `astral_salamandra_magma.bbmodel`, `astral_golem_magma_marino.bbmodel`, `astral_leviatan_astral.bbmodel`
   - **Recarga:** `bettermodel reload` **Y** recompilar `plugins/BetterModel/build/assets` en Paper local para incorporarlos al pack FINAL privado (`docs/TERCEROS.md`).
2. **Resource pack FINAL (R2):**
   - `build/AstralRPG-Textures.zip` publico ya incluye los 5 menus ilustrados HD (`font/arte_sistemas/*.png` + `assets/minecraft/font/default.json` con PUA `0xF700..0xF75F`).
   - Al armar el FINAL privado con los assets compilados de BetterModel, subir el ZIP FINAL a R2 con `python tools/subir_pack_r2.py <FINAL.zip>`, actualizar `resource-pack-sha1` en `server.properties` con el servidor apagado y **reiniciar**.
3. **Schematics de Ruinas (E10) y Prefabs (E8) -> `plugins/WorldEdit/schematics/`** (opcional si se colocan con WorldEdit; tambien existen `_comandos.txt`):
   - `datapack-src/pack-source/arte_sistemas/ruinas/*.schem` (6 archivos)
   - `datapack-src/pack-source/arte_sistemas/mazmorras/prefabs/*.schem` (7 archivos)
4. **Secretos y acertijos en mazmorras (E8):**
   - No aplicar todavia en vivo; esperar a que Codex conecte la logica y el reinicio por copia en E8, y luego ejecutar los comandos de `datapack-src/pack-source/arte_sistemas/mazmorras/<mazmorra>_comandos.txt` (en cada copia `_1.._6`) tras revision del dueno. No requiere reemplazar mundos ni usar `Worlds > Upload`.
