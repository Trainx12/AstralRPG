# Retiro 3 — preparado, sin ejecutar en el servidor

## Evidencia y límite

Respaldo local del 10/12: posiciones/fosa.yml, nave.yml y santuario.yml. Sólo se exportan
sus coordenadas de secretos/acertijos; no datos de jugadores ni configuraciones privadas.
estado.yml no contiene walls: no hay paredes abiertas adicionales registradas en ese respaldo.
Los .bak-0812 están vacíos; esto no demuestra cuándo se colocaron físicamente los prefabs.

Contradicción del plan: AstralMazSecrets.command sólo registraba posiciones para todas las copias;
no escribía bloques ni clonaba prefabs. El origen se deduce verificando TODOS los triggers,
paredes, nodos, cofres, inicio y rojos contra la plantilla respaldada.
La huella candidata procede de los comandos de prefab anteriores a 7a65b1c8 (14792f32),
incluido el fill inicial de aire. No demuestra que se haya pegado en cada copia.

GitHub: sesión Trainx12 con acceso al repo privado verificada el 10/12/2026.
La consulta de mundos-2026-12-05 devolvió release not found; la lista de releases está vacía.
El árbol completo de main tampoco contiene esos archivos tar.gz/part-* ni regiones de estos mundos.
No es un problema de credenciales. No se descargaron mapas ni se inventaron bloques originales.
Por eso TODOS los mundos quedan con restauración de terreno pendiente; sólo se retiran palancas,
cofres, botones, placas y carteles presentes en la huella y del material esperado.
No se retiran pisos, paredes, lámparas, pilares ni nodos sólidos sin su original.

## Archivos y alcance

- build/mazmods/retirar-secretos-3.txt → consola de Empower, comandos sin /. No tiene destino en plugins.
- build/mazmods/retiro-manuales-inventario.json → revisión local, no se sube al servidor.
- build/deploy/retirar-secretos-3.md → instrucciones locales.

El JSON enumera cada coordenada candidata (incluidos los huecos de fill), material esperado y acción.
pending_original significa que NO existe comando para modificarla. dimensions enumera las copias
a las que se aplica cada lista de coordenadas; remove_piece significa retiro condicional a aire.

| Mazmorra | Coordenadas/copia | Piezas/copia | Pendientes/copia | Copias candidatas |
|---|---:|---:|---:|---:|
| fosa | 532 | 5 | 527 | 3 |
| nave | 532 | 5 | 527 | 3 |
| santuario | 532 | 12 | 520 | 6 |

## Orígenes y dimensiones

- fosa: minecraft:fosa, minecraft:fosa_2, minecraft:fosa_3.
  - admin_palanca_escondida: origen [15, 109, 100]; huella 36 coordenadas.
  - admin_pared_falsa: origen [48, 106, 36]; huella 125 coordenadas.
  - admin_cofre_parkour: origen [-48, 106, 38]; huella 126 coordenadas.
  - admin_memoria_bloques: origen [-12, 97, 85]; huella 245 coordenadas.
- nave: minecraft:nave, minecraft:nave_2, minecraft:nave_3.
  - admin_palanca_escondida: origen [-22, 71, 78]; huella 36 coordenadas.
  - admin_pared_falsa: origen [-31, 78, 65]; huella 125 coordenadas.
  - admin_cofre_parkour: origen [-34, 78, 57]; huella 126 coordenadas.
  - admin_piso_prohibido: origen [-56, 74, 50]; huella 245 coordenadas.
- santuario: minecraft:santuario_azeroth, minecraft:santuario_azeroth_2, minecraft:santuario_azeroth_3, minecraft:santuario_azeroth_4, minecraft:santuario_azeroth_5, minecraft:santuario_azeroth_6.
  - admin_palanca_escondida: origen [244, 63, 286]; huella 36 coordenadas.
  - admin_pared_falsa: origen [266, 63, 283]; huella 125 coordenadas.
  - admin_cofre_parkour: origen [234, 63, 279]; huella 126 coordenadas.
  - admin_palancas_orden: origen [277, 63, 271]; huella 245 coordenadas.

Santuario: instancias.py y docs/SERVIDOR.md identifican santuario_azeroth.._6 como dimensiones;
Bukkit las llama world_minecraft_santuario_azeroth.._6. No usar ese prefijo en execute in.
El config respaldado ya excluye Santuario de E8; posiciones/santuario.yml es un registro residual.
Confirmar las copias realmente intervenidas con inspección remota antes de ejecutar sus secciones.

## Ejecución por Claude (pendiente)

1. Conservar respaldo de mundos, posiciones y estado. Cerrar entradas y confirmar que no hay partidas.
2. Confirmar que el JAR del retiro anterior está instalado y el servidor reiniciado: no debe quedar
   AstralMazSecrets restaurando paredes. No repetir cambios de JAR/config si ya se instalaron.
3. Inspeccionar las huellas y copias, especialmente Santuario; una coincidencia de material no prueba autoría.
4. Consultar `execute in minecraft:<mundo> run forceload query`. Si un chunk ya estaba forzado,
   omitir su add/remove para conservarlo. Procesar sólo dimensiones existentes y comprobadas.
5. Ejecutar retirar-secretos-3.txt por chunk: add, esperar carga efectiva (mínimo un tick),
   condiciones/setblock, remove. No pegar todo en un mismo tick. Revisar errores de consola.
6. Revisar con cliente cada copia intervenida; los sólidos y huecos seguirán pendientes.

Esta tanda sólo usa comandos: no requiere apagar, reiniciar ni recargar por sí misma.
Si falta instalar el JAR anterior, cumplir su apagado/reinicio antes de esta tanda. No usar /reload.
No sustituir mundos, regiones ni Worlds > Upload. Sin R2 ni Discord. No se ejecutó nada remoto.

## Completar la restauración

Claude debe localizar/publicar la release privada correcta o proporcionar otra copia verificable anterior a E8.
Descargar sólo fosa, nave y la carpeta que contiene las dimensiones santuario_azeroth afectadas
a .local/mapas/server/<mundo>, nunca al repo público. Si hay originales distintos por copia, leer cada uno.
Cruzar TODAS las filas pending_original con esos bloques, incluidos estados de bloque y huecos,
antes de preparar una tanda adicional. No convertir pendientes a aire ni rellenar por paleta supuesta.
