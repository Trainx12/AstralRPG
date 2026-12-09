# Corrección borde oscuro en ventanas rediseñadas + retiro de «Solo ByTrainx» + generadores públicos (09/12/2026)

> **Estado:** preparado y auditado localmente; **NO subido a R2 ni al servidor** (continúa Claude antes de un reinicio). Sin cambios en JARs de plugins, datapack ni mundos. No sustituir mundos ni usar `Worlds > Upload`.

## 1. Diagnóstico y causa real del borde oscuro

Se midió la geometría exacta de `ContainerScreen` (`generic_54.png`, 176×222 px GUI) frente a los glifos HD 2× (224×280 px GUI = 448×560 px, `START = -32`, `ascent = 53`):
- El glifo cubre `[-24..200, -40..240]` respecto a `(leftPos, topPos)`, envolviendo por completo el rectángulo `generic_54.png` (`[0..176, 0..222]`, equivalente a `[48..400, 80..524]` en coordenadas 2× del panel).
- El borde oscuro marrón/gris/violeta de ~8–12 px visto en cliente (`.local/coordination/capturas-borde-09-12/cocina.webp` y las demás ventanas rediseñadas) **NO provenía de `generic_54.png`**: provenía de **píxeles de fondo opacos horneados en el exterior de los 40 paneles HD 2×** (`1` Menú Astral HD + `28` ventanas de plugins + `11` páginas de Guía Astral) por una doble falla en `datapack-src/rediseno_menus.py`:
  1. `_strip_outer_black()` creaba la máscara con `Image.fromarray(..., 'L')` (imagen marcada `readonly = 1` en Pillow), y `ImageDraw.floodfill()` atrapa internamente `ValueError: image is readonly` y retorna sin modificar nada: **limpiaba 0 píxeles** en los 40 paneles, incluso en bordes negro puro `[0, 0, 0]`.
  2. El umbral fijo `lum_thr=16` tampoco cubría los fondos exteriores oscuros de las referencias `.webp` (marrón `[27, 9, 4]` en Cocina, pizarra `[30, 30, 44]` en Menú Astral, marrón cálido `[49, 29, 21]` en Gremio de Cazadores, violeta `[30, 27, 43]` en Mejorar Accesorio, etc.).

### Solución general aplicada (`datapack-src/rediseno_menus.py`)
- Se reemplazó `_strip_outer_black()` por `_strip_outer_bg()` con BFS propio (sin `ImageDraw.floodfill`), estimación adaptativa del color del fondo exterior desde los bordes laterales y esquinas suaves de cada panel, limpieza de halo exterior de 1 px y retiro de motas aisladas desconectadas.
- Zona interior protegida `[48..400, 80..524]` (y relleno de la franja interior de fila 5 en `table_full` de `bonus_sets_clases` / `bonus_sets_especiales`): **0 píxeles transparentes dentro del área de `generic_54.png`** en los 40 paneles.
- `assets/minecraft/textures/gui/container/generic_54.png` **no se modificó** (100 % idéntico byte a byte): los cofres vanilla del Survival siguen exactamente iguales y el inventario del jugador permanece legible.
- Se actualizaron en sitio los `advances` (`space`) en `assets/astral/font/r_*.json` y `assets/minecraft/font/default.json` (rango `0xEA02`/`0xEA20..0xEA2D` y `0xF500..0xF5FF`) para reflejar el ancho exacto (`getbbox()[2]`) tras el recorte transparente sin desfasar ningún tile (verificado con 0 px de desvío).

## 2. Retiro de «Solo ByTrainx» del arte y textos
- En `datapack-src/rediseno_menus.py` (`_remove_solo_bytrainx_badge()` dentro de `build_guia_system_panel()`), se eliminó la placa `🔒 Solo ByTrainx` del encabezado de `21-guia-sets-ascender.webp` antes del warp, reemplazándola de forma continua por el muro de piedra superior y la viga de madera inferior en las **11 páginas de Guía Astral** (`guia_sys_*.png`).
- Se verificaron los 30 encabezados restantes del rediseño: ninguna otra ventana tenía la marca dibujada.
- Cero menciones o requisitos de `ByTrainx` en los menús públicos regenerados (`principal.yml`, `principal_nuevo.yml`, `guia_astral*.yml`, `g_guia_exp_*.yml`).

## 3. Generadores alineados al estado público en vivo
- `datapack-src/menus.py`: `MENU_NUEVO_PUBLICO = True` y retiro del `view_requirement` de `ByTrainx` en los 12 botones de expansión de `_principal_expansion_items()`. Ahora `principal.yml` sale con diseño HD, `open_command: menu`, `register_command: true` y 0 requisitos de dueño.
- `datapack-src/guia_expansion.py`: `PUBLICA = True`, registro de páginas de retorno (`registrar_paginas_volver`) antes de `dialog_menus()` en `datapack-src/guia_cofre.py`, y generación de las 4 páginas públicas `guia_astral.yml`..`guia_astral_4.yml` (`open_command: guiaastral`, `register_command: true`, 0 requisitos) más los alias compatibles `guia_astral_exp.yml`..`guia_astral_exp_4.yml` sin requisitos ni `open_command` duplicado.

## 4. Verificaciones realizadas

- **Render exacto de cliente Minecraft (`generic_54` + `BitmapProvider` + `SpaceProvider`)** leyendo directamente `FINAL-correcciones-2.zip` (ANTES) y `FINAL-borde-ventanas-09-12.zip` (DESPUÉS), guardado en privado (`.local/terceros/AstralRPG-privado/build/entregas/expansion-final/previews-borde-09-12/`):
  - `antes-despues-menu_astral.png` — Menú Astral (`/menu`): 6 tiles alineados exactos, borde pizarra eliminado.
  - `antes-despues-guia_sets.png` — Guía Astral (`g_guia_exp_sets`): borde oscuro y placa «Solo ByTrainx» eliminados.
  - `antes-despues-guia_indice.png` — Guía Astral (índice 4 págs): limpio y sin borde.
  - `antes-despues-cocina.png` — Cocina (`AstralCocina`): borde marrón eliminado, marco de madera y hojas intactos.
  - `antes-despues-mascotas.png` — Mascotas (`/mascotas`): borde oscuro eliminado.
  - `antes-despues-sets_ascender.png` — Sets de Armadura (`AstralSets`): borde negro eliminado.
  - `antes-despues-clanes.png` — Clanes (`AstralClanes`): borde oscuro eliminado.
  - `antes-despues-cofre_vanilla.png` — Cofre común vanilla (`generic_54.png`): idéntico byte a byte, sin roturas.
- **Pruebas unitarias y auditorías**:
  - `datapack-src/test_guia_cofre.py`: 10/10 OK.
  - `datapack-src/test_mascotas_ui.py`: 5/5 OK.
  - `datapack-src/test_mascotas_hypixel.py`: 4/4 OK.
  - `tools/test_expansion_final.py`: 4/4 OK.
  - `pack_audit.audit()` sobre `build/AstralRPG-Textures.zip` (17.417 entradas) y `FINAL-borde-ventanas-09-12.zip` (25.088 entradas, 633 actualizadas, 0 colisiones PUA): 0 errores.
  - `python tools/verificar_terceros.py`: sin arte privado en el repo público.

## 5. Pasos de despliegue (para Claude)

> **Requiere reinicio** para aplicar el nuevo `resource-pack-sha1` en `server.properties` (los menús de DeluxeMenus pueden recargarse en vivo con `dm reload`, pero el cambio del pack entra al reiniciar). No hace falta reemplazar JARs ni datapack.

1. **Subir el pack FINAL nuevo a R2** (partiendo de `FINAL-correcciones-2.zip`, SHA-1 `da6500442b69cbfc20f780db807cfa3514c3d80d`):
   ```text
   python tools/subir_pack_r2.py .local/terceros/AstralRPG-privado/build/entregas/expansion-final/FINAL-borde-ventanas-09-12.zip
   ```
   Confirmar que la descarga pública devuelve exactamente:
   - **SHA-1:** `fa315139bdabf2fee5edff8a3db7103b59e84f36`
   - **SHA-256:** `3c5596cbce488dd41498910efead16e9e58bb515994d45e9fb6f20acd11ec14a`
   - **Tamaño:** `68.461.328` bytes
2. **Subir menús DeluxeMenus actualizados** (opcional si ya coinciden con los editados a mano en vivo, recomendado subir para dejar `guia_astral_4.yml`, enlaces `Volver` de 4 páginas y alias limpios sincronizados con los generadores):
   - Subir los archivos de la tabla 2 a `plugins/DeluxeMenus/gui_menus/`.
   - Registrar `guia_astral_4: {file: guia_astral_4.yml}` en `gui_menus:` de `plugins/DeluxeMenus/config.yml` (ver `build/menus/DeluxeMenus/config-guia.yml`).
   - Recargar menús en consola: `dm reload`.
3. **Con el servidor apagado (o antes del reinicio programado)**:
   - Actualizar en `server.properties`:
     `resource-pack-sha1=fa315139bdabf2fee5edff8a3db7103b59e84f36`
   - Iniciar el servidor (reinicio completo).
4. **Post-reinicio**:
   - Reconectar con cliente Minecraft 26.1.2 y verificar visualmente `/menu`, `/guiaastral` (páginas de sistemas sin «Solo ByTrainx»), `/cocina`, `/mascotas`, `/sets` o `/clan menu` y un cofre común del Survival.
   - Publicar aviso corto en Discord cuando quede en vivo (mejora visual de ventanas y limpieza de la Guía Astral).

## 6. Archivos exactos y destinos

### 1. Resource Pack FINAL privado

| Local (privado, no versionado en git) | Destino | SHA-1 | SHA-256 |
|---|---|---|---|
| `.local/terceros/AstralRPG-privado/build/entregas/expansion-final/FINAL-borde-ventanas-09-12.zip` | R2 (`AstralRPG-Textures.zip`) + `server.properties` (`resource-pack-sha1`) | `fa315139bdabf2fee5edff8a3db7103b59e84f36` | `3c5596cbce488dd41498910efead16e9e58bb515994d45e9fb6f20acd11ec14a` |

### 2. Menús DeluxeMenus públicos (sincronizados con generadores)

| Local | Destino en servidor | SHA-256 |
|---|---|---|
| `build/menus/DeluxeMenus/config-guia.yml` | Asegurar `guia_astral_4` registrado en `plugins/DeluxeMenus/config.yml` (`gui_menus:`) | `aacce1bddf877ba85f0baed17f0ecb57826645390db40b873b28099d9684235c` |
| `build/menus/DeluxeMenus/gui_menus/principal.yml` | `plugins/DeluxeMenus/gui_menus/principal.yml` | `0751cd085dcb04deb1eabc841993036ae8a3b8357384b82d82e2fc5c690be0db` |
| `build/menus/DeluxeMenus/gui_menus/principal_nuevo.yml` | `plugins/DeluxeMenus/gui_menus/principal_nuevo.yml` | `e515461eae9b393f0d9a8655bfb00c10a0275066ba234dd1b1b0a26c4530f680` |
| `build/menus/DeluxeMenus/gui_menus/guia_astral.yml` | `plugins/DeluxeMenus/gui_menus/guia_astral.yml` | `981d079b53c5bfcae80117fec87d08891b770b4b0424cc5bb3d6b7cdc0972ff6` |
| `build/menus/DeluxeMenus/gui_menus/guia_astral_2.yml` | `plugins/DeluxeMenus/gui_menus/guia_astral_2.yml` | `23087d186dc7523abbae11eae02d7e5b56a290f03b46dc8d91b6b1a6e3fb420c` |
| `build/menus/DeluxeMenus/gui_menus/guia_astral_3.yml` | `plugins/DeluxeMenus/gui_menus/guia_astral_3.yml` | `cce48378dbf06a221826ef78d02a86160196a549f7e66df435c70ee592c45065` |
| `build/menus/DeluxeMenus/gui_menus/guia_astral_4.yml` | `plugins/DeluxeMenus/gui_menus/guia_astral_4.yml` | `83c7f0d48f655433ee0234f71bcb6e67582d77c919b14f974547e911ac10f578` |
| `build/menus/DeluxeMenus/gui_menus/guia_astral_exp.yml` | `plugins/DeluxeMenus/gui_menus/guia_astral_exp.yml` | `7ddce989cd6cc1f674a4f6fdcd34f805c3503510225828eb9ee84314a1e8e3ef` |
| `build/menus/DeluxeMenus/gui_menus/guia_astral_exp_2.yml` | `plugins/DeluxeMenus/gui_menus/guia_astral_exp_2.yml` | `23087d186dc7523abbae11eae02d7e5b56a290f03b46dc8d91b6b1a6e3fb420c` |
| `build/menus/DeluxeMenus/gui_menus/guia_astral_exp_3.yml` | `plugins/DeluxeMenus/gui_menus/guia_astral_exp_3.yml` | `cce48378dbf06a221826ef78d02a86160196a549f7e66df435c70ee592c45065` |
| `build/menus/DeluxeMenus/gui_menus/guia_astral_exp_4.yml` | `plugins/DeluxeMenus/gui_menus/guia_astral_exp_4.yml` | `83c7f0d48f655433ee0234f71bcb6e67582d77c919b14f974547e911ac10f578` |
| `build/menus/DeluxeMenus/gui_menus/g_atlas_seccion_stellarity.yml` | `plugins/DeluxeMenus/gui_menus/g_atlas_seccion_stellarity.yml` | `62d95daf8dbd4b480466540a9c982985014b1184cfd5daea195df844aa9d928e` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_gemas.yml` | `plugins/DeluxeMenus/gui_menus/g_guia_gemas.yml` | `536fb1b472f2c557bdcf2a50390c85846fb2579909f5ef29638ecabe62a0de4e` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_novedades.yml` | `plugins/DeluxeMenus/gui_menus/g_guia_novedades.yml` | `0c8fe6b4ab1294ab7ce8e56ff869f2c7e061ae24f76ca89e700935e531639e80` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_exp_accesorios.yml` | `plugins/DeluxeMenus/gui_menus/g_guia_exp_accesorios.yml` | `e64ab147b5c65f701111ab761418fb123ec12212040ac9b6162a7a7d6758e250` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_exp_arbol.yml` | `plugins/DeluxeMenus/gui_menus/g_guia_exp_arbol.yml` | `b5415a8a82db8f7aa8cfd47a2a365cc2eaed34345252175d50cc5cf2cd4a3e31` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_exp_armaduras.yml` | `plugins/DeluxeMenus/gui_menus/g_guia_exp_armaduras.yml` | `adf9f888a45690283867093c1ab12db85235867e1e96b94b00b8f35e025f0b17` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_exp_cazas.yml` | `plugins/DeluxeMenus/gui_menus/g_guia_exp_cazas.yml` | `ffddda3e7630eee88e00c9de70359da640c3dcbda3e45cc2afe17687c7fcc819` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_exp_clanes.yml` | `plugins/DeluxeMenus/gui_menus/g_guia_exp_clanes.yml` | `fafb5c52a1615114dd6cc9582cd7354e328eb056d8096104867c7f3e03fd7af8` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_exp_cocina.yml` | `plugins/DeluxeMenus/gui_menus/g_guia_exp_cocina.yml` | `51d87751a74219d2988d141e2430c52f0ad7b48b755501daa3e73a32ebb6aede` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_exp_colecciones.yml` | `plugins/DeluxeMenus/gui_menus/g_guia_exp_colecciones.yml` | `ed5cf6960fa34fd2a249c40f20b3ca5979cebe44bbf0b13261ba51457ccde6c7` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_exp_lore.yml` | `plugins/DeluxeMenus/gui_menus/g_guia_exp_lore.yml` | `7b8470053a40db0554fe91870b6661229ce8d24f7bc0fc63a439c3899540611b` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_exp_mazmods.yml` | `plugins/DeluxeMenus/gui_menus/g_guia_exp_mazmods.yml` | `6659e514dbb8d1096d5d6031cd026be53433f5ecb644075d8f66501ecc4ecc1d` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_exp_pesca.yml` | `plugins/DeluxeMenus/gui_menus/g_guia_exp_pesca.yml` | `edb6f87d39a9cf4236e72461774b50a214ec26b2e3532e06516eb50b58a56fc7` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_exp_sets.yml` | `plugins/DeluxeMenus/gui_menus/g_guia_exp_sets.yml` | `12e7962a0f884cb799eeca043835f1bc9629b577abd12e721ae491f113c281f1` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_exp_rec_*.yml` (20 recetas) | `plugins/DeluxeMenus/gui_menus/g_guia_exp_rec_*.yml` | *(sin `open_requirement` de `ByTrainx`)* |
