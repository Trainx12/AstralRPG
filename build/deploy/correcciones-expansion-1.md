# Correcciones post-playtest de la Expansión (tanda 1)

Todo sigue **OCULTO (sólo ByTrainx)**; no desplegado, sin R2, sin SFTP y sin anuncio
en Discord. Paper 26.1.2, Java 25, BetterModel 3.6.0 y dependencias actuales.

Esta tanda aplica 11 correcciones de usabilidad, arte, modelos y visibilidad de cascos
detectadas en el playtest del dueño, sin modificar el daño de jefes/mobs al jugador ni
rediseñar menús completos.

## Resumen de cambios incluidos

1. **Cascos E13 y Cazas E4 visibles al equipar**: se quitó `asset_id` únicamente en el
   componente `minecraft:equippable` de los 12 cascos nuevos (8 de E13 + 4 de E4) para
   que Minecraft renderice sus modelos 3D (`*_helmet_3d.json`) en lugar de una capa 2D
   vacía. `AstralArmadurasNuevas` y `AstralCazas` migran automáticamente `config.yml` al
   arrancar y reparan cascos ya existentes en el inventario al entrar el jugador.
2. **Bestiario E2 sólo mobs hostiles**: excluidos pasivos, neutrales y monturas (39
   hostiles/jefes vanilla + Mythic hostiles; excluidos `astral_grillo`, `astral_chocobo`,
   `astral_escarabajo`, `astral_lagarto`, `astral_ave`, `astral_pterodactilo`). El
   filtro aplica también sobre un `config.yml` previo sin borrar historial en `players/`.
3. **Colecciones y errores claros (E1–E13)**: el lore explica que las colecciones suben
   solas al juntar recursos/bajas y muestra cuánto falta exacto; se quitó el texto viejo
   de hooks futuros. Todos los errores de los sistemas afectados indican exactamente qué
   falta (ítems, nivel, plata, maná o espacio).
4. **Árbol Minero E3**: lore y botones reescritos para explicar qué es el **Corazón
   Astral** (nivel del Árbol Minero, +3 puntos por nivel, sube minando/Minas/XP de
   Minería), puntos faltantes exactos y motivos precisos si no se puede comprar/reiniciar.
5. **Brújula Astral E7**: lore reescrito con controles claros (*Clic derecho: rayo
   estelar 24 bloques, daño x1,2, 20 maná, 2 s* y *Agachado + clic derecho: revela
   secretos/páginas a 24 bloques, 20 maná, 10 s*) y migración automática de brújulas
   existentes al usar/actualizar.
6. **Bolsa de accesorios E7**: costos de expansión ajustados a
   `250.000$ / 1.000.000$ / 3.000.000$ / 8.000.000$` (mismos niveles de colección
   `5 / 15 / 30 / 50`). `AstralAccesorios` migra automáticamente los valores viejos
   (`2.500..150.000`) en `config.yml` al arrancar.
7. **Títulos no invasivos**: avisos de combate de Cazas E4, subidas de Colecciones E2 y
   alertas de pesca/combate pasaron a `ActionBar` con color; presentaciones de jefes,
   ruinas E10, mazmorras E8 y drops raros usan sólo subtítulo breve (1,5–2 s) sin título
   grande en el centro de la pantalla.
8. **Rey de la Colmena (`astral_rey_colmena`)**: cabeza reducida y encajada al tórax,
   ojos/pedipalpos/quelíceros proporcionados; mismo ID, huesos, hitbox y las 11
   animaciones. Recompilado en BetterModel y fusionado al pack FINAL.
9. **Comida E6 sin píxeles verdes/neón**: limpieza de semitransparencias y sangrado de
   celdas en `cocina.py` (0 píxeles semitransparentes en los 25 PNG de E6).
10. **Cañas y equipo de Pesca E5**: nombres de ingredientes en español, stats + lista de
    materiales `✓/✗` directo en `/pesca` → **Equipo** con fabricación por clic, y
    `/pesca fabricar` sin ID abre la pestaña de equipo.
11. **Cronista E10**: nueva ventana visual de decisión (`/lore decision`) con las dos
    opciones explicadas y botón clickeable desde el chat (se conservan `/lore elegir` y
    `/lore final`).

## Pasos de despliegue (para Claude / dueño)

> **Requiere apagado y reinicio completo** del servidor porque actualiza 11 JARs de
> plugins y cambia el `resource-pack-sha1` en `server.properties`. No usar `/reload` ni
> PlugMan. No sustituir mundos ni usar `Worlds > Upload`.

1. **Confirmar `resource-pack-sha1` actual** en el panel de Empower:
   - Base esperada de esta tanda: `FINAL-e15.zip` (SHA-1 `2c8e9aa3054cc8a499a0f01431dfb9709d0e9705`).
   - Si en el panel difiere, volver a combinar con `tools/preparar_expansion_final.py`
     sobre el FINAL real vigente antes de subir a R2.
2. **Publicar el nuevo pack FINAL en R2**:
   - Archivo local privado:
     `.local/terceros/AstralRPG-privado/build/entregas/expansion-final/FINAL-correcciones-1.zip`
   - SHA-1 FINAL: `cb04c36c9ff279b87301e173f078a78419457608`
   - SHA-256 FINAL: `03f6d0a88de547e618607c38befacdedc3222ec85b4512b5c2d2d046b2457c9a`
   - Comando de subida (desde Claude):
     `python tools/subir_pack_r2.py .local/terceros/AstralRPG-privado/build/entregas/expansion-final/FINAL-correcciones-1.zip`
   - Verificar descarga pública y coincidencia de SHA-1 antes de editar `server.properties`.
3. **Respaldar destinos afectados** (los 11 JARs actuales y `astral_rey_colmena.bbmodel`).
   Conservar todos los `config.yml`, `data.yml`, `estado.yml`, `players/` y `journal`
   existentes: las migraciones de config de E4, E7 y E13 corren solas en `onEnable()`.
4. **Subir los archivos de la tabla** (todos los JARs van juntos; `AstralCocina.jar`
   depende de `AstralColecciones.jar` actualizado):
   - Con el servidor andando o apagado, subir los 11 JARs a `plugins/update/` con sus
     mismos nombres (en primera instalación sin JAR previo, subir directo a `plugins/`
     con el servidor apagado).
   - Subir `build/models/astral_rey_colmena.bbmodel` a
     `plugins/BetterModel/models/astral_rey_colmena.bbmodel`.
   - No hace falta volver a subir `AstralClanes.jar`, `AstralEstadisticas.jar`,
     `AstralEfectos.jar`, datapacks, Skripts ni menús DeluxeMenus (no cambiaron).
5. **Con el servidor apagado**:
   - Actualizar `resource-pack-sha1=cb04c36c9ff279b87301e173f078a78419457608` en
     `server.properties` (y `resource-pack` si cambió la URL en R2).
   - Iniciar el servidor (reinicio completo autorizado).
6. **Después del arranque**:
   - Revisar consola: los 11 plugins habilitados sin errores ni warnings de dependencias.
   - Ejecutar recargas de modelos/mobs:
     ```text
     bettermodel reload
     mm reload
     ```
   - Confirmar que todo sigue oculto (por defecto `publico: false` en todos los JARs):
     `sets`, `ascender`, `colecciones`, `arbolminero`, `cocina`, `accesorios`, `raros`,
     `mazmods`, `lore`, `cazas`, `pesca`, `armadurasnuevas` todos en `publico no`.
   - No anunciar en Discord ni abrir público hasta el OK visual del dueño.

## Archivos exactos a subir (12 archivos)

| Local | Destino en servidor | SHA-256 |
|---|---|---|
| `build/armaduras-nuevas/AstralSets.jar` | `plugins/update/AstralSets.jar` | `86de1d7c64f248e141985bb2d8245c1775a862bd79a217ebf90c38b9c2dc3f7c` |
| `build/armaduras-nuevas/AstralColecciones.jar` | `plugins/update/AstralColecciones.jar` | `b8e1685d343601ce6b24dd6fe08c4985e06c7bb3fcf368e1ff109b169395d6b5` |
| `build/armaduras-nuevas/AstralRaros.jar` | `plugins/update/AstralRaros.jar` | `d2c420345099e18e22d9a08de407072302a6841c361639b334c5669a19e09d28` |
| `build/armaduras-nuevas/AstralLore.jar` | `plugins/update/AstralLore.jar` | `d5344886ef587f9fc144e609a421c0d7720c4cb4ff372f024db8382ee1e20fec` |
| `build/armaduras-nuevas/AstralArmadurasNuevas.jar` | `plugins/update/AstralArmadurasNuevas.jar` | `1bddfc8755d854446feceae621094e7dbcc99a9991ca6af22979de87be3c583b` |
| `build/pesca/AstralAccesorios.jar` | `plugins/update/AstralAccesorios.jar` | `6c2177318922e7dd1f75894f76784d678e25296d183f16869cdfeaec3c85c696` |
| `build/pesca/AstralPesca.jar` | `plugins/update/AstralPesca.jar` | `85fcbd5235ec8b9a713473e4b210e091bb54d64155a13ab28fbcb380663c398f` |
| `build/cazas/AstralCazas.jar` | `plugins/update/AstralCazas.jar` | `a9256fb395ccb1508bc72a04c4b847a44fa02069ad3fedf9d3f59e2be433aec9` |
| `build/arbol-minero/AstralArbolMinero.jar` | `plugins/update/AstralArbolMinero.jar` | `bc0b9fb8fbea3d58f17669012e15d1122605b029696670c7784dfae2b4f82562` |
| `build/cocina/AstralCocina.jar` | `plugins/update/AstralCocina.jar` | `df0b68449a4d8b014442315c198410535623466d01a64a441d9d5b7d2838f1d6` |
| `build/mazmods/AstralMazmods.jar` | `plugins/update/AstralMazmods.jar` | `aff3a90e7080b3ed1dd2ad4eeec5f7e4560db654aafbd4d1e8b2f2521f87e36b` |
| `build/models/astral_rey_colmena.bbmodel` | `plugins/BetterModel/models/astral_rey_colmena.bbmodel` | `5412fc3edf0a9a087833b5846bbdf9fe7c8a89dbc0585464b45f3231b9fefc88` |

## Pack FINAL privado (no versionado en GitHub)

- **Salida local**: `.local/terceros/AstralRPG-privado/build/entregas/expansion-final/FINAL-correcciones-1.zip`
- **Base utilizada**: `.local/terceros/AstralRPG-privado/build/entregas/expansion-final/FINAL-e15.zip` (SHA-1 `2c8e9aa3054cc8a499a0f01431dfb9709d0e9705`)
- **SHA-1 FINAL**: `cb04c36c9ff279b87301e173f078a78419457608`
- **SHA-256 FINAL**: `03f6d0a88de547e618607c38befacdedc3222ec85b4512b5c2d2d046b2457c9a`
- **Verificación de contenido**: 24.469 entradas; 93 archivos recompilados de `astral_rey_colmena`; 25 PNG de E6 (`assets/astral/textures/item/e6/*.png`) con 0 píxeles semitransparentes.

## Pruebas locales ejecutadas

Todas las suites Paper reales (Paper 26.1.2 + Java 25 + dos clientes) y auditorías pasaron con 0 fallas:

- `probar_sets_armadura_paper.py` (E1): 88 checks, 0 fallas.
- `probar_colecciones_paper.py` (E2): 34 checks, 0 fallas.
- `probar_arbol_minero_paper.py` (E3): 34 runtime, 3 output, 3 skript, 0 fallas.
- `probar_cazas_paper.py` (E4): 166 runtime, 13 entrega, 0 fallas.
- `probar_pesca_paper.py` (E5): 218 runtime, 12 entrega, 0 fallas.
- `probar_cocina_paper.py` (E6): 86 runtime, 10 output, 2 skript, 0 fallas.
- `probar_accesorios_paper.py` (E7): 144 runtime, 12 output, 1 skript, 0 fallas.
- `probar_mazmods_paper.py` (E8): 85 runtime, 12 output, 2 skript, 1 privacidad, 0 fallas.
- `probar_lore_paper.py` (E10): 110 runtime, 15 entrega, 0 fallas.
- `probar_armaduras_nuevas_paper.py` (E13): 149 runtime, 9 entrega, 0 fallas.
- `python tools/verificar_terceros.py`: 0 hallazgos (sin arte privado en repo ni ZIP públicos).
- Comparativa visual antes/después del Rey de la Colmena guardada en `build/previews/rey-colmena-antes-despues.png`.

## Revisión visual recomendada para el dueño en `/sala`

- Equipar los 12 cascos nuevos (8 de `/armadurasnuevas` + 4 de `/cazas equipo <id>`) en 3ra persona (F5) para confirmar que todos los modelos 3D se ven puestos en la cabeza.
- Abrir `/colecciones` → Bestiario y confirmar que sólo aparecen mobs hostiles y los textos explican cómo subir de nivel.
- Abrir `/arbolminero` y verificar la explicación del Corazón Astral.
- Inspeccionar la Brújula Astral y los nuevos costos de la Bolsa en `/accesorios`.
- Probar `/cazas prueba colmena 1` en `/sala` para ver la nueva cabeza del Rey de la Colmena y confirmar que los avisos de habilidades salen en ActionBar sin tapar la pantalla.
- Abrir `/cocina` y revisar los iconos de comidas/pociones sin píxeles verdes/neón.
- Abrir `/pesca` → **Equipo** y probar `/pesca fabricar` sin argumentos.
- Probar `/lore decision` con el Cronista.
