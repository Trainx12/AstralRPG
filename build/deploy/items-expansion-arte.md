# Arte de Ítems — Expansión 12/2026 y Rediseño Visual E7

Entrega **solo de arte y manifiesto** (sin sistemas nuevos, sin cambios de balance ni plugins).
No desplegado al servidor ni subido a R2; sin anuncios en Discord.

## Resumen generado

- **Rediseño obligatorio de E7 (`datapack-src/accesorios_arte.py` → `build/accesorios/pack-delta.zip`)**:
  - **42 iconos pixel art 72×72** (14 líneas × talismán / anillo / reliquia), reemplazando todos los iconos vectoriales planos anteriores.
  - **Bolsa de Accesorios ilustrada** para los 5 tamaños (2 a 6 filas, `e7_bolsa_2`..`e7_bolsa_6`), inspirada en `menus-ilustrados.png`: marco de piedra, enredaderas, banderines, pergamino limpio con título en dos líneas sin superposición, estantes de madera alineados a 9 columnas, barra inferior de controles diferenciada e inventario del jugador transparente.
  - **7 armas 3D rehechas al nivel del Arsenal** (conservando exactamente sus IDs de E7 en `assets/astral/models/item/e7/<id>.json` y sus texturas animadas en `assets/astral/textures/item/e7_armas/<id>.png`):
    - `aguijon_colmena` → Colmillo de la Colmena (138 pzas)
    - `colmillo_eclipse` → Garra del Eclipse (123 pzas)
    - `martillo_brasas` → Brasa Eterna (352 pzas, espadón de obsidiana y magma)
    - `daga_vacio` → Fragmento del Vacío (298 pzas, hoja cristalina con 6 fragmentos flotando)
    - `arpon_abisal` → Arpón Astral (246 pzas)
    - `cana_batalla` → Caña de Batalla (90 pzas, caña corta con carrete grande y látigo cian)
    - `brujula_astral` → Brújula Astral (133 pzas, sin letras N/S/E/O ilegibles, cubos flotando)
- **Arte nuevo de Expansión (`datapack-src/items_expansion.py` → `build/AstralRPG-Textures.zip`)**:
  - **6 cañas de pescar 3D** con modelo normal y modelo lanzada (`_cast`) + condición `minecraft:fishing_rod/cast`: `cana_t1_t2`, `cana_t3_t4`, `cana_t5_t6`, `cana_t7_t8`, `cana_t9_t10`, `cana_lava`.
  - **1 Atril del Cronista 3D decorativo** (`atril_cronista_display`) para `ItemDisplay` en E10.
  - **38 iconos de ítems** (textura de ítem 32×32 + icono de menú 72×72): Cazas (5), Pesca (8), Lore (3), Trofeos raros de caza (4), Drops marinos (6) y 12 Peces trofeo distintos en silueta y color.
  - **4 overlays transparentes de calidad** (`calidad_bronce`, `calidad_plata`, `calidad_oro`, `calidad_diamante`) en 32×32 y 72×72 para superponer sobre los 12 peces sin duplicar dibujos.
  - **17 iconos exclusivos de menú** (72×72, sin textura 32×32 de ítem): Modificadores de mazmorra (9, con **Curación al matar** corregido a corazón rubí + espada + cruz de curación dorada), Notas (5: S+, S, A, B, C) y Clanes (3).
  - **Manifiesto unificado para Codex**: `datapack-src/pack-source/items_expansion/manifiesto.json` (73 entradas con `id`, `nombre`, `tipo`, rutas de modelo/textura/icono y `tanda`).

## Vistas previas generadas

- `build/previews/accesorios.png`: 42 iconos nuevos, Bolsa de Accesorios en 2/4/6 filas, las 7 armas 3D y comparativa directa ANTES vs DESPUÉS.
- `build/previews/items-expansion-3d.png`: los 13 objetos 3D (6 cañas normal+`_cast` + 7 armas E7) en mano e inventario, junto al Atril 3D y 3 armas actuales del Arsenal (`Espada del Coloso`, `Bastón Astral`, `Lanza Astral`).
- `build/previews/items-expansion-iconos.png`: los 59 iconos de expansión (38 ítems + 4 overlays aplicados de ejemplo + 17 menú) a tamaño real y ×4.
- `build/previews/items-expansion-vs-ref.png`: comparativa lado a lado contra las hojas de referencia del dueño.

## Autoevaluación honesta (qué quedó más flojo y por qué)

1. **Primeras 4 líneas de accesorios (`atlas_1`: `roble`, `hierro`, `amatista`, `trigo`)**:
   - **Qué quedó por debajo**: durante la generación se alcanzó el tope de cuota de imágenes (`HTTP 429`), por lo que las líneas 5–14 (`atlas_2..4`, 30 iconos) salieron de hojas limpias sobre blanco con contorno pixel-art uniforme, mientras que `roble/hierro/amatista/trigo` (12 iconos) se extrajeron desde la hoja original de Gemini del dueño sobre fondo oscuro.
   - **Efecto visible**: en `roble_1`, `hierro_1`, `amatista_1` y `trigo_1` queda un leve resto de la bruma ambiental de colores alrededor del dije, y las reliquias `hierro_3` y `amatista_3` son más apaisadas que cuadradas (al verse a 16 px en la Bolsa pierden algo de altura frente a `dragon_3` o `brasas_3`).
   - **Cómo mejorarlo si el dueño quiere otra vuelta**: regenerar únicamente `atlas_1.png` sobre fondo blanco puro cuando se renueve la cuota.
2. **Halo fino en 2 iconos con brillo neón (`carnada_criaturas` y `mod_enjambre`)**:
   - El brillo verde neón exterior sobre fondo blanco deja un borde claro de ~1 px al componerse sobre fondos muy oscuros; se leen muy claros a 72 px y 32 px, pero merecen recorte manual de alfa si en el juego se nota el borde brillante.
3. **Peces muy alargados a 32×32 (`anguila_aurora`, `pez_espada_solar`, `pez_fantasma`, `pez_cometa`)**:
   - A 72 px (menús) lucen excelentes y bien diferenciados. Al bajar a 32×32 (inventario), su proporción horizontal hace que ocupen ~14–18 px de alto, perdiendo parte de las micro-escamas respecto a los peces más altos (`pez_luna`, `pez_globo_cristal`). Es un compromiso inevitable de respetar siluetas reales variadas sin deformarlas.
4. **Densidad de piezas en `martillo_brasas` (352) y `daga_vacio` (298)**:
   - Están por debajo de `espada_4` (529 piezas), pero conviene revisar en cliente real que el contraste del magma y los fragmentos flotantes no pierda fuerza bajo iluminación nocturna o shaders.
5. **Validación en cliente Minecraft real pendiente**:
   - Las 6 cañas tienen `minecraft:fishing_rod/cast` y poses de mano coherentes, pero **no se probaron dentro de un cliente Minecraft conectado**: falta confirmar visualmente en primera/tercera persona que el hilo de la boya vanilla nazca bien cerca de la punta de la caña y que el `Atril del Cronista` en `ItemDisplay` calce en 1 bloque exacto.
6. **Nombres visibles en E7 (`AstralAccesorios.jar`)**:
   - Como esta tanda no tocó el código Java ni `accesorios.py`, las armas E7 conservan temporalmente sus nombres previos (`Martillo de las Brasas`, `Daga del Vacío`, etc.) hasta que se actualice `accesorios.py` con los nombres de `manifiesto.json`.

## Despliegue pendiente (para Claude; NO ejecutado en esta tarea)

Esta tanda no modifica plugins, datapack, mundos ni configuraciones del servidor; únicamente suma arte al resource pack público y rehace el delta de pack de E7.

| Archivo local | Destino / uso | SHA-256 |
|---|---|---|
| `build/AstralRPG-Textures.zip` | Base pública del resource pack (sumar al FINAL privado antes de subir a R2; nunca reemplazar directo el FINAL privado con el público) | `7f0cbe3629a2bc61858f8846f76a9c08c9c98d20345e083913ec94acbff215b5` |
| `build/accesorios/pack-delta.zip` | Delta de pack E7 (aplicar con `accesorios.py --base-final <FINAL> --base-sha1 <sha1>` sobre el FINAL vigente; NO subir el delta solo como pack) | `38731ba27a1129571eee19533e8e5c145b03dd42dcfa68c7dacc8902ea8c7a7f` |
| `datapack-src/pack-source/items_expansion/manifiesto.json` | Referencia interna de repo para Codex (E4/E5/E7/E8/E9/E10); no va al servidor | `39d537e3007e4f8f2c0d80a55e2db2e2b3ea9b61b4451c35c36dd9ebb5163a95` |

- **Subida a R2 / `server.properties`**: cuando el dueño apruebe las previews y se arme el FINAL privado combinado, subir el FINAL a R2 con `python tools/subir_pack_r2.py <FINAL.zip>`, verificar descarga y actualizar `resource-pack-sha1` en `server.properties`.
- **Reinicio / recargas**: cambiar `resource-pack-sha1` en `server.properties` **requiere apagar y reiniciar el servidor** (coordinado con el dueño o en el reinicio diario; sin activar reinicio por servidor vacío). No requiere recargar plugins ni reemplazar mundos.

## Verificaciones ejecutadas

- `python datapack-src/accesorios_arte.py`: 169 archivos en `build/accesorios/pack-delta.zip`, 56 referencias auditadas por `pack_audit.py`, 0 errores en `varitas3d.check`.
- `python datapack-src/items_expansion.py`: 336 archivos de pack, 73 entradas en `manifiesto.json`, 6 cañas validadas con `minecraft:fishing_rod/cast` y 0 errores en `varitas3d.check`.
- `python datapack-src/build_pack.py datapack-src/pack-source`: 16.703 archivos empaquetados en `build/AstralRPG-Textures.zip`, auditoría `pack_audit.py` aprobada sin errores.
- `python -m unittest test_weapons3d` (desde `datapack-src/`): 5/5 pruebas OK (sin regresiones en el Arsenal existente).
- `python tools/probar_accesorios_paper.py` (Paper 26.1.2 / Java 25 / 2 clientes): 135 controles de runtime, 12 de entrega y 1 de Skript, **0 fallas** (muerte, reconexión y reinicio completos; Vault simulado).
- `python tools/verificar_terceros.py`: aprobado (`Repo publico: sin arte privado en archivos versionados ni ZIP.`).
