# Retiro completo del terreno E8 — pendiente de instalación

Fuentes de colocación: fc13cace y 0b49d46e (ambas versiones).
Sólo se restauran coordenadas escritas por esas versiones; no se usa relleno supuesto.
Destino: bloques originales de .local/mapas/server, anteriores a E8. Los mapas no se publican.

| Mazmorra | Coordenadas por copia | Copias | Estado final |
|---|---:|---:|---|
| mina | 177 | 6 | 72 air, 14 smooth_stone, 14 dripstone_block, 12 gravel, 11 cracked_stone_bricks, 11 coarse_dirt, 11 andesite, 8 stone_bricks, 6 stone, 6 mossy_stone_bricks, 4 stone_button, 3 moss_block, 3 tuff, 1 smooth_stone_slab, 1 oak_pressure_plate |
| bosque | 203 | 6 | 123 air, 32 stone, 30 coarse_dirt, 9 stripped_dark_oak_log, 2 spruce_log, 2 barrier, 1 grass_block, 1 dirt, 1 short_grass, 1 moss_carpet, 1 fern |
| tumba | 167 | 6 | 62 air, 59 magenta_glazed_terracotta, 15 smooth_sandstone, 13 purpur_block, 8 purpur_pillar, 4 sandstone, 3 sand, 2 snow, 1 crimson_button |
| cumbre_hielo | 168 | 6 | 62 air, 37 white_concrete_powder, 28 diorite, 11 cobblestone, 10 stone, 7 andesite, 4 spruce_stairs, 4 stone_bricks, 2 dark_oak_stairs, 1 snow_block, 1 white_wool, 1 dark_oak_planks |
| forja_volcano | 200 | 6 | 120 air, 35 blackstone, 15 netherrack, 11 basalt, 9 obsidian, 7 magma_block, 3 nether_wart_block |

Se retiran nichos, cámaras, cornisas, pisos, pilares, muretes, escaleras, lámparas y mecanismos.
La pared falsa y la cámara vuelven al mapa original, incluidos los huecos excavados.

## Orden de instalación

1. Respaldar los archivos afectados y los mundos; bloquear entradas. Inspeccionar config.yml, los ocho YAML de posiciones y estado.yml ANTES de instalar el JAR: si hay posiciones adicionales, conservarlas y preparar su retiro antes de borrar datos.
2. Con servidor apagado: build/mazmods/AstralMazmods.jar → plugins/AstralMazmods.jar.
3. build/mazmods/config.yml → plugins/AstralMazmods/config.yml (conservar publico/sign si fueron personalizados).
4. Eliminar configs obsoletas plugins/AstralMazmods/{mina,bosque,tumba,cumbre,forja,fosa,nave,santuario}.yml tras respaldarlas fuera del repo.
5. build/secretos/astral_secretos.sk → plugins/Skript/scripts/astral_secretos.sk.
6. Conservar la instalación del retiro anterior (build/deploy/arreglos-10-12.md). Arrancar; revisar consola.
7. Ejecutar retirar-secretos.txt y después retirar-secretos-2.txt, sin partidas. Son entradas de consola, no archivos para subir a un plugin.
8. Procesar cada chunk tras su carga (al menos un tick entre add y mutaciones). No pegar todo en el mismo tick.
9. Revisar las cinco mazmorras y sus copias con cliente; confirmar paredes cerradas y pisos originales.

Requiere apagado y reinicio por el JAR; no usar /reload. Skript también se puede recargar con `skript reload astral_secretos`.
Sin R2, pack de texturas ni Discord en esta tarea. No usar Worlds > Upload ni reemplazar regiones.

## Límites que requieren evidencia remota

Los prefabs relativos podían colocarse manualmente en cualquier sitio. Git no guarda esas posiciones;
antes de borrar las configs remotas, inspeccionarlas y contrastar con los cinco registros versionados.
Si contienen colocaciones adicionales, guardar esas posiciones y el diario walls de estado.yml:
no se pueden restaurar sin ese registro o una copia previa del lugar. No inventar coordenadas.
Los displays de AstralPuzzleDisplay eran no persistentes y sólo tenían astral.sincombate (compartido con Lore).
El reinicio los retira sin matar entidades de otros sistemas. No existían objetivos de scoreboard exclusivos de secretos E8;
las notas/afijos E8 y el progreso de las ruinas del Survival se conservan.
No se encontraron spawns persistentes de interaction/marker de E8 ni tags exclusivos para esas entidades; no se inventan selectores de borrado.
Hologramas: mundos/clones ausentes pueden responder dimensión desconocida; no crearlos para ejecutar el retiro.

Discord, sólo cuando Claude verifique que está en vivo: “Retiramos las salas secretas y los acertijos de las mazmorras. Las notas S y S+ siguen dependiendo del combate y el tiempo.”
