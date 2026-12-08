# Rediseño de Ventanas: Expansión 12/2026 + Menú Astral + Guía Astral + Mascotas

Todo sigue **OCULTO (sólo `ByTrainx` / `publico: false`)**; no desplegado en Empower, sin SFTP, sin subida a R2 y sin anuncio en Discord. Paper 26.1.2, Java 25, DeluxeMenus y dependencias actuales. No se modificó el daño de jefes/mobs ni la colocación de ruinas.

## Resumen de lo implementado

1. **Pipeline de arte e íconos HD 2× (`datapack-src/rediseno_menus.py`)**:
   - Convierte las 31 referencias activas del dueño (`.local/coordination/ref-menus/*.webp`, usando v2 donde pidió: `25`, `27`, `32b`, `33`, `18`) en fondos HD 2× de 448×560 px partidos en 6 tiles (`astral:font/r_<wid>.json`, PUA dedicado `0xF700..0xF71D` sin colisiones contra `FINAL-correcciones-1.zip`).
   - Limpia números de ejemplo y texto hardcodeado del arte fuente, mantiene ilustraciones estáticas clave (libro abierto, mapa del Atlas, líneas doradas del Árbol Minero, olla de Cocina, cañerías de Alquimia, corona de Mascotas, observatorio, biblioteca/balanza/portal, gráficos de 10 y 8 filas de bonus de sets, cartel ancho de Guía Astral) y deja casillas oscuras limpias para los **ítems reales** (`item_model`).
   - Conserva intactos los 17 íconos actuales de 72×72 del Menú Astral y genera 12 íconos nuevos del Menú Astral (`astral:menu/icon_*`) + 76 íconos compartidos de interfaz (`astral:rediseno/*`) a exactamente 72×72 px.
   - Genera 31 vistas previas comparativas lado a lado en `build/previews/rediseno-*.png`.
2. **Menú Astral (`01-menu-astral.webp`)**:
   - Marco HD 2× en `datapack-src/menu_ui.py` (`0xEA02`, `0xEA20..0xEA2D`) y layout exacto en `datapack-src/menus.py` (`build/menus/DeluxeMenus/gui_menus/principal.yml`).
   - Conserva `/mascotas` apuntando al plugin `AstralMascotas`. Todos los accesos nuevos de la Expansión quedan ocultos con `view_requirement` sólo para `ByTrainx`.
3. **Guía Astral sin "Novedades / Lo nuevo" (`21-guia-sets-ascender.webp` + reemplazo de `34`)**:
   - Renombrada la entrada pública `"Novedades"` a `"Vacio y Alas"` (`short: Vacio`) en `datapack-src/guia_nuevo.py`.
   - Eliminado el submenú `"Lo nuevo: Expansión"` (`g_guia_exp`). En su lugar, `datapack-src/guia_expansion.py` arma un índice expandido privado de 4 páginas (`guia_astral_exp`..`_4`, PUA `0xE380..0xE3FF`) que reparte los 11 sistemas de la Expansión en sus secciones temáticas; `guia_astral` redirige automáticamente a `ByTrainx` mientras el público sigue viendo el índice de 3 páginas (`guia_astral`..`_3`).
   - Cada uno de los 11 sistemas tiene su página ilustrada HD 2× (`g_guia_exp_<sistema>`, PUA `0xF500..0xF5FF`) estilo `21-guia-sets-ascender` con etiqueta `"Solo ByTrainx"`, tarjetas *Qué es / Cómo se consigue / Cómo se usa* (sin depender de comandos) y botón **"Abrir sistema"**.
4. **100 % operable por ventanas interactivas (sin comandos)** en los 13 plugins Java compilados con JDK 25:
   - Se mantuvieron los comandos de consola/chat existentes por compatibilidad y pruebas, pero todo el flujo del jugador funciona por clic en ventanas (ascender armaduras, mejorar accesorios, fabricar cañas/carnadas/arpones, misiones/atlas/decisiones del Cronista, invocar/cobrar/cancelar contratos de caza, banco del clan con montos fijos + Mitad + Todo + Otra cantidad hasta tope `1.000.000.000`, crear clan, invitar jugadores conectados por cabeza, aceptar/rechazar invitaciones, gestionar miembros, ver efectos activos `/buffs`).

## Detalle ventana por ventana (referencias `01` a `34`)

| Ref | Ventana | Plugin / Menú | Fuente / Fondo | Cambios de código e interacción | Preview |
|---|---|---|---|---|---|
| `01` | Menú Astral (`/menu`) | DeluxeMenus `principal.yml` | `minecraft:default` (`0xEA20..0xEA2D`) | Marco HD 2× fiel; fila 3 Equipo/Clanes/Fragmentos/Efectos/Duelos/Cazas/Pesca; fila 4 Colecciones/Árbol Minero/Accesorios/Cocina/Mazmorras/Alquimia/Cronista + Armaduras (slot 45); fila 5 cartel Guía Astral + Cerrar; botones de expansión ocultos (`ByTrainx`). | `build/previews/rediseno-menu-astral.png` |
| `02` | Libro del Cronista | `AstralLore` | `astral:r_libro_cronista` | Libro abierto, páginas 40/40 navegables, Hallazgos, Premios, acceso directo al Atlas, Misión y Decisión sin comandos. | `build/previews/rediseno-libro-cronista.png` |
| `03` | Atlas de Ruinas | `AstralLore` (`openAtlas`) | `astral:r_atlas_ruinas` | Ventana nueva sobre el mapa pergamino con las 6 ruinas, estado descubierta/bloqueada con candado, pistas y Volver/Cerrar. | `build/previews/rediseno-atlas-ruinas.png` |
| `04` → `25` | Gremio de Cazadores (v2) | `AstralCazas` | `astral:r_gremio_cazadores` | Adopta `25-gremio-cazadores-v2`: 4 jefes (Colmena, Eclipse, Brasas, Coloso), selector único I–V, fila `− / Nivel / +`, Cobrar, Forjar armadura, Ranking, Volver/Cerrar. | `build/previews/rediseno-gremio-cazadores.png` |
| `05` | Pesca | `AstralPesca` | `astral:r_pesca` | Hub marino con Cañas, Carnadas, Arpón, Fabricar (yunque), Peces, Criaturas y Trofeos usando ítems reales. | `build/previews/rediseno-pesca.png` |
| `06` | Mi Clan | `AstralClanes` | `astral:r_mi_clan` | Panel con Banco, Cofre, Misiones, Nivel, Miembros (ascender/degradar/expulsar por clic), Ranking, Invitar y Volver/Cerrar. | `build/previews/rediseno-mi-clan.png` |
| `07` | Mazmorras de la Semana | `AstralMazmods` | `astral:r_mazmorras_semana` | Título Adventure con los 4 modificadores semanales, Secretos, Acertijos y nueva subventana interactiva `openRanking`. | `build/previews/rediseno-mazmorras-semana.png` |
| `08` | Catálogo de Accesorios | `AstralAccesorios` | `astral:r_catalogo_accesorios` | Grilla 3×7 paginada con los ítems reales, tilde verde/candado, contador y Anterior/Siguiente/Volver/Cerrar. | `build/previews/rediseno-catalogo-accesorios.png` |
| `09` | Accesorios (Bolsa) | `AstralAccesorios` | `astral:r_accesorios_bolsa` | Siempre 54 casillas ilustradas; casillas bloqueadas muestran candado y permiten expandir por clic; botones Mejorar y Catálogo. | `build/previews/rediseno-accesorios-bolsa.png` |
| `10` | Clanes (Lista) | `AstralClanes` | `astral:r_clanes` | Lista paginada de clanes con escudos/tags, botón Crear Clan / Invitar, Siguiente, Volver y Cerrar. | `build/previews/rediseno-clanes.png` |
| `11` | Árbol Minero | `AstralArbolMinero` | `astral:r_arbol_minero` | Disposición en árbol 9-7-5 con líneas doradas y Corazón Astral central (slot 31), 3 habilidades activas (slots 38/40/42), Volver/Reiniciar/Cerrar. | `build/previews/rediseno-arbol-minero.png` |
| `12` | Colecciones | `AstralColecciones` | `astral:r_colecciones` | 7 colecciones en 2 filas con materiales reales, barra de progreso y acceso directo al Bestiario. | `build/previews/rediseno-colecciones.png` |
| `13` | Bestiario | `AstralColecciones` | `astral:r_bestiario` | Grilla 3×7 paginada sólo con mobs hostiles, huevos/iconos reales, nivel romano, contador y Anterior/Siguiente/Volver/Cerrar. | `build/previews/rediseno-bestiario.png` |
| `14` | Cocina | `AstralCocina` | `astral:r_cocina` | Ingredientes reales evitando la olla central ilustrada, resultado, botones Cocinar, Recetas y Efectos Activos. | `build/previews/rediseno-cocina.png` |
| `15` | Alquimia | `AstralCocina` | `astral:r_alquimia` | Ingredientes y poción real respetando la cañería ilustrada, botones Fórmulas, Preparar y Efectos Activos. | `build/previews/rediseno-alquimia.png` |
| `16` | Drops Raros | `AstralRaros` | `astral:r_drops_raros` | Grilla 3×7 paginada con ítems reales, probabilidad (`1/X`), botón Filtros (ciclo por fuente/rareza), Anterior/Siguiente/Volver/Cerrar. | `build/previews/rediseno-drops-raros.png` |
| `17` | Efectos Activos | `AstralCocina` (`openBuffs`) | `astral:r_efectos_activos` | Nueva ventana interactiva (`/buffs` y botón desde Cocina/Alquimia/Menú) con efectos activos, tiempo restante y origen (comida o poción). | `build/previews/rediseno-efectos-activos.png` |
| `18` | Mascotas | `AstralMascotas` | `astral:r_mascotas` | Mascota activa destacada en la corona central (slot 13), 2×7 mascotas guardadas (slots 19..25 y 28..34) con ítems reales, Volver/Guardar/Gacha/Anterior/Siguiente/Cerrar. | `build/previews/rediseno-mascotas.png` |
| `19` → `27` | Armaduras Especiales (v2) | `AstralArmadurasNuevas` | `astral:r_armaduras_especiales` | Adopta `27-armaduras-especiales-v2`: 8 sets en bloques 2×2 (32 piezas de cuero/modelos reales en filas 0–1 y 3–4), fila 2 separadora libre, fila 5 Volver / Tabla de sets / Cerrar. | `build/previews/rediseno-armaduras-especiales.png` |
| `20` | Sets y Ascender (Hub) | `AstralSets` (`openHub`) | `astral:r_sets_ascender` | Nueva ventana principal de `/sets` con las 4 piezas equipadas reales, medallones de bonus 2p y 4p, Tabla de sets y botón Ascender. | `build/previews/rediseno-sets-ascender.png` |
| `21` | Páginas de Guía (×11) | DeluxeMenus `g_guia_exp_*.yml` | `minecraft:default` (`0xF500..0xF5FF`) | 11 páginas HD 2× con viñeta propia del sistema, etiqueta `"Solo ByTrainx"`, tarjetas sin comandos y botón **"Abrir sistema"**. | `build/previews/rediseno-guia-sets-ascender.png` |
| `22` | Ascender | `AstralSets` (`openAscender`) | `astral:r_ascender` | Ventana interactiva: clic en armadura del inventario del jugador, vista en vivo *Ahora / Después*, materiales, costo y botón Confirmar (mantiene `/ascender` como respaldo). | `build/previews/rediseno-ascender.png` |
| `23` | Misión del Cronista | `AstralLore` (`openMission`) | `astral:r_mision_cronista` | Ventana nueva con observatorio, progreso actual, premios y botones Comprobar / Invocar duelo / Abrir Atlas sin comandos. | `build/previews/rediseno-mision-cronista.png` |
| `24` | Mejorar Accesorio | `AstralAccesorios` (`openUpgrade`) | `astral:r_mejorar_accesorio` | Ventana nueva: elegís el accesorio de tu inventario, valida 3 copias iguales + vista del siguiente grado y botón Mejorar. | `build/previews/rediseno-mejorar-accesorio.png` |
| `26` | Fabricar en Pesca | `AstralPesca` (`openCraft`) | `astral:r_fabricar_pesca` | Ventana nueva con pestañas Caña / Carnada / Arpón, ingredientes reales → flecha → resultado y botón Fabricar por clic. | `build/previews/rediseno-fabricar-pesca.png` |
| `28` | Decisión del Cronista | `AstralLore` (`openDecision`) | `astral:r_decision_cronista` | Rediseñada con biblioteca (`Conservar`) vs portal (`Revelar`), balanza central y vista previa de Premio A y Premio B. | `build/previews/rediseno-decision-cronista.png` |
| `29` | Contrato de Caza | `AstralCazas` (`openContract`) | `astral:r_contrato_caza` | Ventana nueva con jefe y nivel activo, barra de bajas, Invocar jefe, Cobrar (con candado hasta completar) y Cancelar. | `build/previews/rediseno-contrato-caza.png` |
| `30` | Banco del Clan | `AstralClanes` (`openBank`) | `astral:r_banco_clan` | Ventana nueva con el mismo patrón que el banco personal: Depositar/Retirar `10k / 100k / 1M` + **Mitad** + **Todo** + **Otra cantidad** (tope `1.000.000.000` por operación) + candado según rango + Registro en ventana. | `build/previews/rediseno-banco-clan.png` |
| `31` | Crear Clan / Invitar | `AstralClanes` (`openCreate`) | `astral:r_crear_clan` | Ventana nueva: ingresar Nombre y Tag por prompt, botón Crear Clan, grilla de cabezas (`PLAYER_HEAD`) de jugadores conectados para invitar con 1 clic, y Aceptar/Rechazar invitaciones pendientes. | `build/previews/rediseno-crear-clan.png` |
| `32b` | Bonus de Sets · Clases | `AstralSets` (`openTabla`) | `astral:r_bonus_sets_clases` | Usa la versión `32b` (pico+reloj en Minero 4p): tabla ilustrada completa de las 10 clases + ítems invisibles con tooltips detallados y botón para alternar a Especiales. | `build/previews/rediseno-bonus-sets-clases.png` |
| `33` | Bonus de Sets · Especiales | `AstralSets` (`openTabla`) | `astral:r_bonus_sets_especiales` | Tabla ilustrada de los 8 sets especiales con tooltips completos y botón para alternar a Clases. | `build/previews/rediseno-bonus-sets-especiales.png` |
| `34` | (Reemplazada por regla del dueño) | DeluxeMenus `guia_astral_exp*.yml` | `minecraft:default` (`0xE380..0xE3FF`) | No se creó apartado `"Novedades / Lo nuevo"`; los 11 sistemas quedaron integrados en las secciones correspondientes del índice expandido privado de la Guía Astral. | *(índice 4 páginas)* |

## Verificaciones realizadas

- **Paper 26.1.2 + Java 25 (12 suites reales con clientes simulados, 0 fallos)**:
  - `tools/probar_sets_armadura_paper.py`: 88 checks, 0 fallos.
  - `tools/probar_colecciones_paper.py`: 34 checks, 0 fallos.
  - `tools/probar_arbol_minero_paper.py`: 34 runtime + 3 output + 3 skript, 0 fallos.
  - `tools/probar_cazas_paper.py`: 166 runtime + 13 output, 0 fallos.
  - `tools/probar_pesca_paper.py`: 220 runtime + 12 output, 0 fallos.
  - `tools/probar_cocina_paper.py`: 86 runtime + 10 output + 2 skript, 0 fallos.
  - `tools/probar_accesorios_paper.py`: 144 runtime + 12 output + 1 skript, 0 fallos.
  - `tools/probar_mazmods_paper.py`: 86 runtime + 12 output + 2 skript + 1 privacidad, 0 fallos.
  - `tools/probar_clanes_paper.py`: 85 runtime + 12 output + 1 skript, 0 fallos.
  - `tools/probar_lore_paper.py`: 110 runtime + 15 output, 0 fallos.
  - `tools/probar_armaduras_nuevas_paper.py`: 150 runtime + 9 output, 0 fallos.
  - `tools/probar_mascotas_hypixel_paper.py`: 37 + público/privado/diario/reinicio, 0 fallos.
- **Pruebas unitarias y auditorías**:
  - `datapack-src/test_guia_cofre.py`: 10/10 OK.
  - `tools/test_expansion_final.py`: 4/4 OK.
  - `datapack-src/test_mascotas_hypixel.py`: 4/4 OK.
  - `datapack-src/test_mascotas_ui.py`: 5/5 OK.
  - `pack_audit.audit()` sobre `build/AstralRPG-Textures.zip` (17.424 entradas) y `FINAL-rediseno-menus.zip` (25.088 entradas, 640 actualizadas, 228 glifos PUA nuevos, 0 colisiones): 0 errores.
  - `python tools/verificar_terceros.py`: `Repo publico: sin arte privado en archivos versionados ni ZIP.`

## Pasos de despliegue (para Claude / dueño)

> **Requiere apagado y reinicio completo** del servidor porque actualiza 13 JARs de plugins y cambia `resource-pack-sha1` en `server.properties`. No usar `/reload` ni PlugMan. Nunca sustituir mundos ni usar `Worlds > Upload`.

1. **Confirmar `resource-pack-sha1` vigente** en el panel de Empower:
   - Base usada para construir este FINAL: `FINAL-correcciones-1.zip` (SHA-1 `cb04c36c9ff279b87301e173f078a78419457608`).
   - Si en el servidor está activo otro FINAL más nuevo, volver a combinar ejecutando:
     ```text
     python datapack-src/rediseno_menus.py --final <ruta-final-vigente> <ruta-final-salida>
     ```
2. **Publicar el pack FINAL en R2**:
   - Archivo local privado (no versionado en git):
     `.local/terceros/AstralRPG-privado/build/entregas/expansion-final/FINAL-rediseno-menus.zip`
   - **SHA-1 FINAL:** `6fa7263e58273318c0b62feaad6ef1df792e3db5`
   - **SHA-256 FINAL:** `3abcd6dd651b65d691dbb159dae0047df21729cdc5439a25c613164a1722cd50`
   - Comando (desde Claude):
     ```text
     python tools/subir_pack_r2.py .local/terceros/AstralRPG-privado/build/entregas/expansion-final/FINAL-rediseno-menus.zip
     ```
   - Verificar descarga pública y coincidencia exacta del SHA-1 antes de tocar `server.properties`.
3. **Respaldar destinos afectados** (los 13 JARs actuales, `plugins/DeluxeMenus/config.yml` y los menús listados abajo). Conservar `config.yml`, `data.yml`, `estado.yml`, `players/` y `journal` de cada plugin.
4. **Subir los archivos de las tablas** (todos los JARs juntos; usar `plugins/update/` si está encendido o `plugins/` con el servidor apagado):
   - Los 13 JARs autoritativos de la tabla 1.
   - Los 20 YAML de menús de la tabla 2 a `plugins/DeluxeMenus/gui_menus/`.
   - Registrar en `plugins/DeluxeMenus/config.yml` (sección `gui_menus:`) las 15 entradas nuevas al final de `build/menus/DeluxeMenus/config-guia.yml` (`guia_astral_exp`..`_4` y los 11 `g_guia_exp_*`). Si existía `g_guia_exp` del borrador viejo ("Lo nuevo"), retirarlo de `config.yml`.
5. **Con el servidor apagado**:
   - Actualizar `resource-pack-sha1=6fa7263e58273318c0b62feaad6ef1df792e3db5` (y `resource-pack` si cambió la URL en R2) en `server.properties`.
   - Iniciar el servidor (reinicio completo).
6. **Después del arranque**:
   - Verificar en consola que los 13 plugins arrancaron sin errores ni conflictos de clases.
   - Ejecutar `dm reload` en consola y verificar que `guia_astral`, `guia_astral_exp`..`_4`, `g_guia_exp_*` y `principal` cargan sin advertencias.
   - Confirmar que todo sigue oculto (`publico: false` en los plugins; botones de expansión y `guia_astral_exp` restringidos a `ByTrainx`). No anunciar en Discord ni abrir al público hasta aprobación visual en cliente.

## Archivos exactos a subir

### 1. Plugins Java (13 JARs autoritativos)

| Local | Destino en servidor | SHA-256 |
|---|---|---|
| `build/armaduras-nuevas/AstralSets.jar` | `plugins/AstralSets.jar` | `acbacfd90700c87df8071c87de96e7b30eeca11012dd52fbacc1c2bc2775f95d` |
| `build/armaduras-nuevas/AstralColecciones.jar` | `plugins/AstralColecciones.jar` | `fe9048a4e0bf8da756c0586ba640c08324c458d4d2ae9eec5b5de0d8a2ca42b8` |
| `build/arbol-minero/AstralArbolMinero.jar` | `plugins/AstralArbolMinero.jar` | `b75c237e59b77635e69dac111c5e9fb1d8904245f72ab9b7faa8ad73e56658bd` |
| `build/cazas/AstralCazas.jar` | `plugins/AstralCazas.jar` | `86d9318750295f016b4222c9514cf960fa3e116577d736fde50f63ad7b112b22` |
| `build/pesca/AstralPesca.jar` | `plugins/AstralPesca.jar` | `b71a16645d2732b21812978e41642b6882a8f6ebcc07911f2d138a24d4fdd9ed` |
| `build/cocina/AstralCocina.jar` | `plugins/AstralCocina.jar` | `6acd8438062a96fd8dc4568a78ba0f5a3d67f02239b81fb5bbdb975cf60b8d6c` |
| `build/pesca/AstralAccesorios.jar` | `plugins/AstralAccesorios.jar` | `e3d60cb7afbb5f587dd438fbe8fa4e45e2443844ba36b3be1a0b0a6530752818` |
| `build/armaduras-nuevas/AstralRaros.jar` | `plugins/AstralRaros.jar` | `2ee2399743e3ba72314b5d5e473132073ba1718abc9bdb2883daf2f42fec5436` |
| `build/mazmods/AstralMazmods.jar` | `plugins/AstralMazmods.jar` | `eabfe8c61625413bc473a819dc97076e92c6e84c683bb07d6364cbd9a2b5306b` |
| `build/clanes/AstralClanes.jar` | `plugins/AstralClanes.jar` | `39201684a226b7a74255ce3ecb4bf470f1aba3c37c6b6869abc34b929cc61eef` |
| `build/armaduras-nuevas/AstralLore.jar` | `plugins/AstralLore.jar` | `d44aa88797943087c32e1be0b61cd04968554d2565ded0bc57e4d21b97f6893a` |
| `build/armaduras-nuevas/AstralArmadurasNuevas.jar` | `plugins/AstralArmadurasNuevas.jar` | `6e07dea786c904b1b987a09feaeaec904946cd4260f66b3c42340107c91bbf3c` |
| `build/mascotas-hypixel/AstralMascotas.jar` | `plugins/AstralMascotas.jar` | `4481b303754286cd335f6acdbb57c0d65497ce0c1f34ee74337232d438c8614e` |

### 2. DeluxeMenus (20 menús + registro en `config.yml`)

| Local | Destino en servidor | SHA-256 |
|---|---|---|
| `build/menus/DeluxeMenus/config-guia.yml` | Fusionar bloque `guia_astral_exp*` y `g_guia_exp_*` en `plugins/DeluxeMenus/config.yml` | `de24a5a5f976dc1f2e941ef204e60735df1746894b473f4414eb2b6f48eb5b94` |
| `build/menus/DeluxeMenus/gui_menus/principal.yml` | `plugins/DeluxeMenus/gui_menus/principal.yml` | `a805a0da43655a643f052e8ad0e83492b6e7379c743d36dcc27f0a13315c809f` |
| `build/menus/DeluxeMenus/gui_menus/guia_astral.yml` | `plugins/DeluxeMenus/gui_menus/guia_astral.yml` | `d52615d3c01a88c4256c264585d084d555515fa6cae67c25c083637b811e41dc` |
| `build/menus/DeluxeMenus/gui_menus/guia_astral_2.yml` | `plugins/DeluxeMenus/gui_menus/guia_astral_2.yml` | `1d11323344431d5fe7db6d4b4a04477170cb518ec840f8ad2659cb1bdc6328d3` |
| `build/menus/DeluxeMenus/gui_menus/guia_astral_3.yml` | `plugins/DeluxeMenus/gui_menus/guia_astral_3.yml` | `4802132548d9e500ff607ee3acc6f3f3df94c31dc541a653f05a79d7e19bfa80` |
| `build/menus/DeluxeMenus/gui_menus/guia_astral_exp.yml` | `plugins/DeluxeMenus/gui_menus/guia_astral_exp.yml` | `a00d79f6288f4b913df583bcf458f8195b7abc4ec7df3352a9357da3db31f23c` |
| `build/menus/DeluxeMenus/gui_menus/guia_astral_exp_2.yml` | `plugins/DeluxeMenus/gui_menus/guia_astral_exp_2.yml` | `3eff647833c492b7d0b45742b29e20f8c6b1920b89820588f54623973d1ed85f` |
| `build/menus/DeluxeMenus/gui_menus/guia_astral_exp_3.yml` | `plugins/DeluxeMenus/gui_menus/guia_astral_exp_3.yml` | `2b86d43f794e0ff37fdb91646e519e80a30c903741b731c6a30309b24d4175bf` |
| `build/menus/DeluxeMenus/gui_menus/guia_astral_exp_4.yml` | `plugins/DeluxeMenus/gui_menus/guia_astral_exp_4.yml` | `12659edb41ca1cbfcf788bfe9aa0fbe06346861d04f7c0c28467a9250a7d27d2` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_novedades.yml` | `plugins/DeluxeMenus/gui_menus/g_guia_novedades.yml` | `bc4b5b4d3260e123ac39ee96111be2ee140932e9e38f3b1efa3988ff95c3ffd5` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_exp_accesorios.yml` | `plugins/DeluxeMenus/gui_menus/g_guia_exp_accesorios.yml` | `cc94b96be2b03b4ad5a11842fa6bed05541477d189e39f3686341477444c23bb` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_exp_arbol.yml` | `plugins/DeluxeMenus/gui_menus/g_guia_exp_arbol.yml` | `ccab6ddcd7f0f6e23f7105a8f464d20cc790491180483171ee4eb17147b68d13` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_exp_armaduras.yml` | `plugins/DeluxeMenus/gui_menus/g_guia_exp_armaduras.yml` | `34505e9b4d633f4a091e188cde1fd44561c0cb294620b4e2a6f91daf1f011421` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_exp_cazas.yml` | `plugins/DeluxeMenus/gui_menus/g_guia_exp_cazas.yml` | `17b5edb29ceb9b8dfba5ecd00ce35089473e12fe869ea94c79629c804b31d6d1` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_exp_clanes.yml` | `plugins/DeluxeMenus/gui_menus/g_guia_exp_clanes.yml` | `a514a495b487b0f8c99f79386d14dd04b70ae4daf04a0e44825c65e5a0d2d073` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_exp_cocina.yml` | `plugins/DeluxeMenus/gui_menus/g_guia_exp_cocina.yml` | `5f9b07b1ab6f60babb7d7be64aff980236bb1414dd01a1f9b13a1da2d4875457` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_exp_colecciones.yml` | `plugins/DeluxeMenus/gui_menus/g_guia_exp_colecciones.yml` | `fe5efec06f4f39ecf285e43b6ad02783a3b7ad98be962b2c26ae5a04dbad59bf` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_exp_lore.yml` | `plugins/DeluxeMenus/gui_menus/g_guia_exp_lore.yml` | `df91ab6ceaa4824b7ae6205915f93401e1e4bb6fd56bcac980a383fb61f3be22` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_exp_mazmods.yml` | `plugins/DeluxeMenus/gui_menus/g_guia_exp_mazmods.yml` | `d1fecea0c61ce3fdd9f076334c0cf5f4fa0fc9cb8e17ab34720ccc4aa0c294af` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_exp_pesca.yml` | `plugins/DeluxeMenus/gui_menus/g_guia_exp_pesca.yml` | `3a7bcd987f0a7184d785c2a03feff9e44a13b3a9b8673cb3847279558a60d617` |
| `build/menus/DeluxeMenus/gui_menus/g_guia_exp_sets.yml` | `plugins/DeluxeMenus/gui_menus/g_guia_exp_sets.yml` | `27f64638f695f7ee689cbc033c3eba5adf5c84d1eaeed645c72df3076b9a62be` |

### 3. Resource Pack FINAL privado

| Local (privado) | Destino | SHA-1 | SHA-256 |
|---|---|---|---|
| `.local/terceros/AstralRPG-privado/build/entregas/expansion-final/FINAL-rediseno-menus.zip` | R2 + `server.properties` (`resource-pack-sha1`) | `6fa7263e58273318c0b62feaad6ef1df792e3db5` | `3abcd6dd651b65d691dbb159dae0047df21729cdc5439a25c613164a1722cd50` |

## Evaluación honesta: límites frente a las referencias ImageGen

Conviene tener en cuenta estos límites técnicos reales de Minecraft vanilla (sin mods de cliente) antes del playtest visual:

1. **Sin textos dinámicos pintados fuera de tooltips**: en las referencias de ImageGen aparecen contadores, nombres de ítems, tiempos (`08:24`), saldos (`$250.000`), barras de progreso y probabilidades (`1/200`) impresos debajo de cada casilla. En un inventario de cofre vanilla sin mod de cliente, esos valores viven en el **lore/tooltip** y en el nombre del ítem (o en la línea del título); el fondo sólo puede llevar el arte fijo y marcos limpios para evitar números de ejemplo desactualizados.
2. **Escala real de casillas (16×16 GUI) vs ilustraciones de referencia**: los ítems reales (`item_model`) ocupan 16×16 px lógicos (32×32 en HD 2×) dentro de cada casilla del cofre. Por eso no se ven "a sangre completa" como los dibujos de ImageGen, aunque sí muestran exactamente el modelo real del arma, armadura, accesorio, caña o mascota.
3. **Tablas densas `32b` (10 filas) y `33` (8 filas)**: al comprimir una tabla vertical de 10 clases en 5 filas de cofre (180 px lógicos), las letras del fondo ilustrado quedan chicas en escalas de GUI bajas (GUI Scale 1–2). Se colocaron ítems interactivos en las filas correspondientes con el texto completo del bonus 2p y 4p en el tooltip para asegurar legibilidad total.
4. **Entrada de texto libre (Banco "Otra cantidad", Nombre y Tag de Clan)**: Minecraft vanilla no tiene un cuadro de texto incrustado dentro de un cofre 6×9; al pulsar esos botones se cierra momentáneamente la ventana y se captura la siguiente línea del chat del jugador (con opción de cancelar escribiendo `cancelar`) para volver a abrir la ventana automáticamente.
5. **Menú Astral fila 4 (`01-menu-astral`)**: la referencia ubicaba sólo 3 botones en la fila 4 (Árbol Minero, Cocina, Alquimia), pero la Expansión tiene 11 sistemas que deben abrirse sin comandos; por eso se mantuvieron Árbol Minero (col 2), Cocina (col 4) y Alquimia (col 6) en sus columnas exactas de la referencia y se colocaron los demás accesos en las casillas contiguas de la misma fila (Colecciones, Accesorios, Mazmorras, Cronista) más Armaduras Especiales en slot 45.
6. **Sin captura en cliente Minecraft en vivo todavía**: todos los fondos se validaron mediante las 31 previews 2× (`build/previews/rediseno-*.png`) y `pack_audit.audit()`, y los 12 plugins se validaron en Paper 26.1.2 real; falta la revisión visual final dentro del cliente Minecraft una vez que Claude suba el pack a R2.
