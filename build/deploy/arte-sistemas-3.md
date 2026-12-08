# Tercera vuelta: Retoques puntuales + Arte faltante de sistemas (E4, E5, E9, E10, E13) — 08/12/2026

Sobre el commit `0b49d46e` (y respetando todos los cambios posteriores de Codex en E4/E5/E8/E9/E10/E13). **Solo arte, modelos 3D, iconos y panel ilustrado; sin tocar lógica, plugins, MythicMobs ni modelos viejos, y sin desplegar.** Los demás jefes de caza (`astral_rey_colmena`, `astral_senor_brasas`) y las otras 9 criaturas marinas quedaron byte-idénticos sin tocar.

---

## 1. Los 4 retoques pedidos por el dueño (ANTES -> AHORA)

| # | ID | Cubos (Vuelta 2 -> Vuelta 3) | Dimensiones (`s=1.0`) | Hitbox (`b_astral_hitbox`) | Animaciones (100% conservadas) | Cambio aplicado |
|---|---|---:|---|---|---|---|
| 1 | `astral_npc_maestra_gremio` | `92 -> 92` | `1.14 x 1.84 x 0.79 b` | `0.60 x 1.80 x 0.60 b` | `idle, saludo` | Corregidos los ojos: pupilas centradas/hacia adentro con blanco exterior (`w`), brillo superior (`g`), iris cálido (`i`) y cejas simétricas mirando directo al jugador (verificado en vista frontal recta `yaw=0` en `build/previews/arte-maestra.png`). |
| 2 | `astral_coloso_vacio` | `159 -> 129` | `3.90 x 5.08 x 1.14 b` | `2.25 x 5.25 x 1.50 b` | `idle, walk, attack, pulso_vacio, clones_vacio, death` | Rediseñado fiel a la nueva referencia `.local/coordination/ref-items/coloso-vacio.png` con proporciones más robustas ("no tan largo": piernas `33.5u` = ~41% de la altura total `5.08b`). Bloques violeta casi negro con runas doble-cruz (`‡`) y cruz simple (`†`), cabeza chica cuadrada con 2 ojos magenta, crestas laterales y racimo de amatista, hombreras cuadradas con runas y cristales, gran cristal rombo en pecho con 4 esquirlas y grietas de luz hacia los hombros, cinturón con gema, anillos/brazaletes piedra gris-violeta clara en brazos y piernas, rodillera con gema, franjas de luz verticales, manos y pies con dedos, 8 cubos rúnicos flotando y glow fino. Preview frente / 3/4 / espalda al lado de `coloso-vacio.png` en `build/previews/arte-jefes-caza.png`. |
| 3 | `astral_ahogado_ancestral` | `76 -> 148` (+95%) | `1.70 x 3.36 x 0.76 b` | `1.12 x 2.25 x 0.88 b` | `idle, walk, swim, attack, death` | Reconstruido según `bestiario-marino.png` con mucho más volumen y lectura de silueta: corona/tocado irregular de coral hueso (8 puntas + brotes + gema cian), piel verde-azulada con degradado y sombras de costillas, ojos cian brillantes en cuencas oscuras, ropa púrpura-pizarra rasgada en tiras asimétricas, algas colgando de cabeza/hombros/espalda/tridente, percebes y conchas incrustados, corales rosa/violeta/naranja ramificados y tridente detallado con cruceta de bronce y 3 púas cristalinas cian sujeto firmemente en el puño. Preview frente / 3/4 / espalda en `build/previews/arte-criaturas-marinas.png`. |
| 4 | `astral_lobo_eclipse` | `189 -> 161` | `1.82 x 3.30 x 5.66 b` | `2.25 x 3.00 x 3.50 b` | `idle, walk, attack, aullido, zarpazo_eclipse, death` | Sacada por completo la media luna dorada del lomo (hueso `eclipse` y su canal en `idle`). El resto del modelo quedó exactamente igual. |

> Todos los `.bbmodel` conservan `b_astral_hitbox`, `mtag_nombre` y los mismos nombres exactos de animaciones.

---

## 2. Arte nuevo para reemplazar placeholders de Codex (items 5–8)

### 5. `astral_eco_primer_guardian` (E10 — pelea de memoria del Cronista)
- **Archivo BetterModel:** `build/models/astral_eco_primer_guardian.bbmodel` (`94` cubos, `95` elementos con hitbox, `mtag_nombre` incluido).
- **Generador:** `datapack-src/arte_sistemas_mobs.py` (`eco_primer_guardian`, registrado en `LORE_MOBS` y `ALL_MODEL_MAKERS`).
- **Manifiesto:** `datapack-src/pack-source/arte_sistemas/manifiesto.json` -> clave `jefes_memoria[0]`.
- **Dimensiones (`s=1.0`):** `1.90 x 3.16 x 0.82 b` · **Hitbox (`b_astral_hitbox`):** `1.38 x 3.00 x 1.12 b`.
- **Animaciones exactas:** `idle`, `walk`, `attack`, `eco_astral` (habilidad de 1.3 s: levita, abre brazos y expande halo + núcleo), `death`.
- **Estética:** Guardián antiguo espectral en piedra tallada + oro + núcleo/ojos/runas cian-doradas, halo segmentado rotatorio de 8 piezas, manto espectral y espadón rúnico de piedra y luz.
- **Preview:** `build/previews/arte-eco-guardian.png`.
- **Nota para Codex (E10):** reemplazar el placeholder zombie vanilla en `AstralLore` / MythicMobs por `model{m=astral_eco_primer_guardian}` + `Options: Silent: true` y disparar `state{s=eco_astral}` en su habilidad de memoria.

### 6. `astral_tentaculo_errante` (E5 — criatura normal de pesca)
- **Archivo BetterModel:** `build/models/astral_tentaculo_errante.bbmodel` (`85` cubos, `86` elementos con hitbox, `mtag_nombre` incluido).
- **Generador:** `datapack-src/arte_sistemas_marinos.py` (`tentaculo_errante`, registrado en `MARINE_CREATURES` y `ALL_MODEL_MAKERS`).
- **Manifiesto:** `datapack-src/pack-source/arte_sistemas/manifiesto.json` -> `criaturas_marinas[10]` (ahora son 11 criaturas marinas completas: 8 normales + 2 raras + Leviatán).
- **Dimensiones (`s=1.0`):** `1.89 x 3.17 x 2.07 b` · **Hitbox (`b_astral_hitbox`):** `1.25 x 2.38 x 1.25 b`.
- **Animaciones exactas:** `idle`, `walk`, `swim`, `attack`, `death`.
- **Estética:** Tallo abisal musculoso en curva S pronunciada emergiendo de 6 zarcillos basales enroscados, placas dorsales oscuras, ventosas bioluminiscentes cian, ojo abisal magenta central, percebes/algas y punta látigo con señuelo luminoso.
- **Preview:** `build/previews/arte-criaturas-marinas.png` (banda inferior derecha).
- **Nota para Codex (E5):** reemplazar el placeholder `DROWNED` sin modelo en `build/pesca/pesca.yml` por `model{m=astral_tentaculo_errante}` y sumar este `.bbmodel` al `model-delta.zip` / `pack-delta.zip` de E5.

### 7. Los 6 iconos faltantes de Clanes (E9)
- **Generador:** `datapack-src/items_expansion.py` (`_draw_clan_extra_icons()` + `MENU_ICONS`).
- **Atlas fuente (3x2 de 128x128):** `datapack-src/pack-source/items_expansion/atlases/menu_clanes_extra.png`.
- **Manifiesto:** `datapack-src/pack-source/items_expansion/manifiesto.json` (total `79` entradas; los 6 quedan con `tanda: "E9"`, `categoria: "clanes"`, `tipo: "menu"`).
- **IDs exactos y rutas dentro de `build/AstralRPG-Textures.zip` (72x72, estilo pixel-art idéntico a `clan_estandarte`/`clan_cofre`/`clan_banco`):**

| ID | Uso E9 | `item_model` | Textura 72x72 en pack | Modelo + Item JSON en pack |
|---|---|---|---|---|
| `clan_misiones` | Misiones semanales (slot 27 y filas) | `astral:items_expansion/menu/clan_misiones` | `assets/astral/textures/item/items_expansion/menu/clan_misiones.png` | `assets/astral/models/item/items_expansion/menu/clan_misiones.json` · `assets/astral/items/items_expansion/menu/clan_misiones.json` |
| `clan_nivel` | Nivel de clan (slot 40) | `astral:items_expansion/menu/clan_nivel` | `assets/astral/textures/item/items_expansion/menu/clan_nivel.png` | `assets/astral/models/item/items_expansion/menu/clan_nivel.json` · `assets/astral/items/items_expansion/menu/clan_nivel.json` |
| `clan_ranking` | Ranking semanal (slot 45) | `astral:items_expansion/menu/clan_ranking` | `assets/astral/textures/item/items_expansion/menu/clan_ranking.png` | `assets/astral/models/item/items_expansion/menu/clan_ranking.json` · `assets/astral/items/items_expansion/menu/clan_ranking.json` |
| `clan_anterior` | Página anterior (slot 48) | `astral:items_expansion/menu/clan_anterior` | `assets/astral/textures/item/items_expansion/menu/clan_anterior.png` | `assets/astral/models/item/items_expansion/menu/clan_anterior.json` · `assets/astral/items/items_expansion/menu/clan_anterior.json` |
| `clan_siguiente` | Página siguiente (slot 50) | `astral:items_expansion/menu/clan_siguiente` | `assets/astral/textures/item/items_expansion/menu/clan_siguiente.png` | `assets/astral/models/item/items_expansion/menu/clan_siguiente.json` · `assets/astral/items/items_expansion/menu/clan_siguiente.json` |
| `clan_cerrar` | Cerrar menú (slot 53) | `astral:items_expansion/menu/clan_cerrar` | `assets/astral/textures/item/items_expansion/menu/clan_cerrar.png` | `assets/astral/models/item/items_expansion/menu/clan_cerrar.json` · `assets/astral/items/items_expansion/menu/clan_cerrar.json` |

- **Preview:** `build/previews/items-expansion-iconos.png` (últimas 6 celdas) y atlas directo `datapack-src/pack-source/items_expansion/atlases/menu_clanes_extra.png`.
- **Nota para Codex (E9):** en `clanes.py` / `AstralClanes.java`, reemplazar los placeholders `clan_estandarte` de slots `27/40/45/48/50/53` (y misiones `29..31`) por estos 6 IDs y agregarlos a la lista `ids` del delta `build/clanes/pack-delta.zip`.

### 8. Panel de menú "Armaduras especiales" (E13, fuente `astral:e13`, 54 slots)
- **Generador:** `datapack-src/arte_sistemas_menus.py` (`build_armaduras_especiales()`, registrado en `DEDICATED_MENUS` para NO alterar `minecraft:default` `0xF700..0xF75F`).
- **PNG maestro HD 2x (`448x560`):** `datapack-src/pack-source/arte_sistemas/menus/armaduras_especiales.png`.
- **Fuente dedicada en `build/AstralRPG-Textures.zip`:**
  - Font ID: `astral:e13`
  - Archivo JSON: `assets/astral/font/e13.json`
  - 6 tiles PNG: `assets/astral/textures/font/arte_sistemas/armaduras_especiales_0.png` .. `armaduras_especiales_5.png`
- **Glifos y título (100% idéntico al que ya usa `AstralArmadurasNuevas`):**
  - Glifos bitmap: `\uf750`..`\uf755` · Espacios: `\uf700` (`-32`), `\uf701` (`+32`), `\uf702` (`+112`), `\uf758`..`\uf75d` (retrocesos exactos calculados en `assets/astral/font/e13.json`).
  - String exacto de título (`Component.text(title).font(Key.key("astral:e13"))`):
    `\uf700\uf750\uf758\uf702\uf751\uf759\uf752\uf75a\uf702\uf753\uf75b\uf754\uf75c\uf702\uf755\uf75d\uf701`
- **Posiciones exactas de los 8 sets (2 columnas x 2 filas, idénticas a `AstralArmadurasNuevas.java`):**
  - Fila superior (`10-17` y `19-26`), con placas temáticas en fila 0:
    - `ESCARCHA`: `10, 11, 19, 20`
    - `TORMENTA`: `12, 13, 21, 22`
    - `PALADIN`: `14, 15, 23, 24`
    - `NIGRO`: `16, 17, 25, 26`
  - Fila inferior (`37-44` y `46-53`), con placas temáticas en fila 3:
    - `RELIQUIA`: `37, 38, 46, 47`
    - `GOLEM`: `39, 40, 48, 49`
    - `ESPECTRO`: `41, 42, 50, 51`
    - `DRAGON`: `43, 44, 52, 53`
  - Columna 0 (`0, 9, 18, 27, 36, 45`): columna decorativa de armería con estandarte, escudo y rótulo `SETS T1-10`.
- **Manifiesto:** `datapack-src/pack-source/arte_sistemas/manifiesto.json` -> `menus[5]`.
- **Preview:** `build/previews/arte-e13-menu.png` (izquierda con números de slot; derecha simulada con las 32 piezas reales de E3e encajadas en cada vitrina).
- **Nota para Codex (E13):** en `armaduras_nuevas_runtime.py`, cambiar `art()` para copiar `assets/astral/font/e13.json` y `assets/astral/textures/font/arte_sistemas/armaduras_especiales_0..5.png` desde `build/AstralRPG-Textures.zip` en lugar de reutilizar los tiles de `mazmorras_mods`; el `title` de `config.yml` y el código Java NO necesitan cambiar.

---

## 3. Autoevaluación honesta

- **Aciertos claros:**
  - **Maestra del Gremio:** en la vista frontal exacta (`yaw=0`) mira directo al jugador, con pupilas simétricas centradas/hacia adentro, blanco limpio, brillo superior y cejas equilibradas.
  - **Coloso del Vacío:** el parecido con `coloso-vacio.png` subió muchísimo y las proporciones más robustas (`3.9 x 5.08 x 1.14 b`, piernas ~41%) resuelven el "no tan largo" conservando todos los detalles clave (runas `‡`/`†`, anillos piedra clara, cristal rombo con esquirlas, amatistas, grietas, manos/pies con dedos y cubos orbitando).
  - **Ahogado Ancestral (`76 -> 148` cubos):** ganó mucho volumen, silueta y lectura marina (corona de coral irregular, tridente sujeto con algas colgando, ropa rasgada, percebes y conchas).
  - **Lobo Eclipse:** sin la luna dorada y sin tocar nada más.
  - **Panel E13 (`astral:e13`):** al probarlo con las 32 texturas reales de armaduras puestas en `arte-e13-menu.png`, cada set calza al píxel en su vitrina temática y reutiliza exactamente el mismo string de título que ya programó Codex.
  - **Eco del Primer Guardián, Tentáculo Errante y los 6 iconos de Clanes:** todos quedaron al nivel visual de la vuelta 2 / `items_expansion` y registrados en sus manifiestos listos para que Codex los conecte.
- **Límites / cosas a verificar en cliente real:**
  - Las vistas previas son renders CPU (`preview3d`): el brillo nocturno real, la escala frente a un jugador en primera persona y la fluidez de `eco_astral` / `swim` deben confirmarse en cliente Minecraft 26.1.2 + BetterModel 3.6.0.
  - Los 6 modelos `.bbmodel` (4 retocados + 2 nuevos) requieren compilar sus assets en BetterModel local y sumarlos al pack FINAL privado junto con `build/AstralRPG-Textures.zip` (nunca publicar el pack público ni un delta como pack completo).

---

## 4. Despliegue pendiente (para Claude; nada subido todavía)

> Esta tarea **NO** sube nada a Empower, SFTP, R2 ni Discord, **NO** toca mundos ni usa `Worlds > Upload`.

| Archivo local | Destino en servidor / pipeline | SHA-256 |
|---|---|---|
| `build/models/astral_npc_maestra_gremio.bbmodel` | `plugins/BetterModel/models/astral_npc_maestra_gremio.bbmodel` | `3532bea2da118adc7242ffeb1ae782be2ddd1f4c3420aa20410dfe9d5a2bc621` |
| `build/models/astral_coloso_vacio.bbmodel` | `plugins/BetterModel/models/astral_coloso_vacio.bbmodel` | `8099ab0c22599e1b1917d946433cf6519f56c80109fe03f7e7fc61803df652c5` |
| `build/models/astral_lobo_eclipse.bbmodel` | `plugins/BetterModel/models/astral_lobo_eclipse.bbmodel` | `32caa74faeeaf3abcf30792b2075140a3aaea2d8ebcf1bde63d5a4f3131f3936` |
| `build/models/astral_ahogado_ancestral.bbmodel` | `plugins/BetterModel/models/astral_ahogado_ancestral.bbmodel` | `e1378de96297ee66ec44acfd9ab0b73a05b72fcc7fe96b5012fba91f0059dc8b` |
| `build/models/astral_eco_primer_guardian.bbmodel` | `plugins/BetterModel/models/astral_eco_primer_guardian.bbmodel` | `d4c2c21b1dd8eebf10fa65047dbb790de14e4236d9a0f32e331733f39d6a3a3b` |
| `build/models/astral_tentaculo_errante.bbmodel` | `plugins/BetterModel/models/astral_tentaculo_errante.bbmodel` | `4af4801848670dffb96543933d3bd9a7c342c030d5153e19c17cc7906f012666` |
| `build/AstralRPG-Textures.zip` (público; SHA-1 `a88e4e1e63ce4c0b527534abb23751d991c112bb`) | Base pública para combinar en el pack **FINAL privado** (junto con `plugins/BetterModel/build/assets` compilados y arte privado; nunca subir solo este ZIP a R2 si el servidor usa FINAL privado) | `35c3e388e763113de6d50a401e6483e5233e2067539417bb4ebdcfd2ad097327` |

### Comandos de recarga / pasos para Claude (tras que Codex conecte items 5–8 o al desplegar arte)
1. **Modelos BetterModel:** subir los 6 `.bbmodel` a `plugins/BetterModel/models/` y correr `bettermodel reload` (para compilar también los assets de cliente en Paper local con `pack.use-obfuscation: false` y sumarlos al pack FINAL privado según `docs/TERCEROS.md`).
2. **Resource pack FINAL (R2):** combinar estos assets + `BetterModel/build/assets` sobre el FINAL privado verificado contra el `resource-pack-sha1` remoto, subir el FINAL a R2 con `python tools/subir_pack_r2.py <FINAL.zip>`, verificar descarga pública y actualizar `resource-pack-sha1` en `server.properties` **con el servidor apagado**.
3. **Reinicio:** **sí requiere apagar y reiniciar** para aplicar el nuevo `resource-pack-sha1` del pack FINAL (y cuando Codex conecte E5/E9/E10/E13, instalar sus entregas juntas en el reinicio autorizado/diario; no reiniciar por cuenta propia).

---

## 5. Actualización puntual: Eco del Primer Guardián (`astral_eco_primer_guardian`) fiel a `eco-guardian.png` — 08/12/2026

Rehecho **solo** `astral_eco_primer_guardian` en `datapack-src/arte_sistemas_mobs.py` (`eco_primer_guardian`) siguiendo al detalle la referencia `.local/coordination/ref-items/eco-guardian.png` enviada por el dueño. Ningún otro modelo fue modificado.

- **Antes -> Ahora:** `94 -> 143` cubos (`144` elementos con `astral_hitbox`, textura `128x128`).
- **Dimensiones (`s=1.0`):** `1.97 x 3.38 x 0.71 b` (~3.0 bloques de cuerpo + arco flotante arriba de la cabeza).
- **Hitbox (`b_astral_hitbox`):** `1.38 x 3.00 x 1.12 b` (`[-11, 0, -9] -> [11, 48, 9]`, sin cambios) y `mtag_nombre` conservado.
- **Animaciones (100% conservadas):** `idle`, `walk`, `attack`, `eco_astral`, `death` (el arco flotante sobre la cabeza ahora flota/oscila en `idle`/`walk` y gira sobre el eje Y en `eco_astral` sin cruzarse por el pecho).
- **Cambios visuales aplicados:**
  - Paleta muestreada directo de `eco-guardian.png` (`#363647` / `#5e617a` / `#a0a0ad` piedra gris oscura con degradados y biseles, `#b78032` / `#f0b74d` oro, `#09c8dc` / `#7ff6fd` cian brillante, `#103448` azul petróleo).
  - Espirales cuadradas talladas (meandros geométricos en relieve) en hombreras cuadradas grandes, antebrazos y espinillas.
  - Casco cuadrado de piedra con banda dorada envolvente, cresta dorada con gema cian arriba y visor negro profundo con 2 ojos cian rectangulares brillantes.
  - Hombreras cuadradas grandes con borde dorado escalonado y almenas doradas arriba, más luz cian debajo.
  - Pecho con rombo central en capas (borde cian -> marco dorado -> gema cian brillante) y barras cian verticales con dobles cruces (`╪`) a ambos lados en frente y espalda.
  - Cinturón dorado con hebilla cian brillante, acentos cian/oro en la parte superior interna de los muslos, y **tabardo/faldón largo azul petróleo** adelante (con barra cian vertical y punta escalonada) y atrás (ancho, con borde y símbolo geométrico).
  - Brazaletes dorados con anillo cian fino, rodilleras y tobilleras doradas, y **pies espectrales** que se disuelven hacia abajo en luz cian.
  - **Espada grande dorada con hoja cian brillante** apuntando hacia abajo en la mano derecha (`arm_r`) y **mano izquierda abierta** (`arm_l`) con dedos articulados y palma cian brillante.
  - **Arco flotante** de 5 cubos (dorados y cian rotados 45°) con segmentos de arco cian sobre la cabeza.
- **Preview comparativo (frente / 3/4 / espalda al lado de la referencia):** `build/previews/arte-eco-guardian.png`.

### Despliegue pendiente de esta actualización (para Claude; nada subido todavía)

| Archivo local | Destino en servidor / pipeline | SHA-256 |
|---|---|---|
| `build/models/astral_eco_primer_guardian.bbmodel` | `plugins/BetterModel/models/astral_eco_primer_guardian.bbmodel` | `5085a7b5cd5b9e36db7cf842211f8b7b0bf5649cf9c02da3f6efb02ef1d3e7d7` |

- **Recarga / compilación:** reemplazar `plugins/BetterModel/models/astral_eco_primer_guardian.bbmodel`, correr `bettermodel reload` (y compilar sus assets de cliente en Paper local para incorporarlos al pack **FINAL privado** junto con el resto de modelos pendientes, subir el FINAL a R2 con `python tools/subir_pack_r2.py <FINAL.zip>` y actualizar `resource-pack-sha1` en `server.properties` con el servidor apagado).
- **Reinicio:** **sí requiere apagar y reiniciar** al actualizar el `resource-pack-sha1` del pack FINAL (para solo recargar el `.bbmodel` en el servidor antes del pack se usa `bettermodel reload`, pero los clientes necesitan el pack FINAL nuevo + reinicio para ver la geometría y textura actualizadas).

