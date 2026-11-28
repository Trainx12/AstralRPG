# Diamante III mas grande — 27/11/2026

Generado por `datapack-src/minas.py`. Estado: **pendiente de despliegue**.
Servidor vigente: Empower (Aternos es copia historica). No subir mundos ni schematics del repo.

## Archivo a instalar

`build/minas/Skript/scripts/astral_minas.sk` -> `plugins/Skript/scripts/astral_minas.sk`.
No requiere TAB, datapack, resource pack, JAR nuevo, apagado ni reinicio: solo recarga del Skript.
El archivo local conserva cambios previos (4 h y renacer +15%) que no forman parte del commit
de esta tarea. La version del commit aislado conserva los valores de su base Git (25 h y +10%).
Claude debe comparar con el script EN VIVO y usar el archivo local acumulado solo si esos cambios
previos corresponden al servidor; no instalar el archivo del commit aislado sobre un servidor de 4 h/+15%.

## Forma y limites

Solo mina 19: X 9298..9328, Y 37..92, Z 78..108, 53.816 bloques (2,8x).
Misma abertura 31x31 y mismo borde superior; piso de bedrock Y 36, paredes nuevas de bedrock
Y 37..72, continuando las originales. No toca superficie, vendedores ni carteles.
Moldes: X 9298..9328 y X 9362..9392, ambos Y -20..35 / Z 78..108.
No se superponen; segundo molde al este para respetar el minimo Y -64 del mundo.
El molde antiguo Y -45..-26 se deja enterrado sin uso. Caida al vacio: Y < 30 solo en la 19.
Clone/fill por tandas de 32.674 y 21.142 bloques, sin subir gamerules.

## 1. Mantenimiento y respaldo

Cerrar temporalmente el acceso al servidor para otros jugadores y evacuar las minas.
Solo ByTrainx conectado, OP y creativo, para la copia WorldEdit. Los comandos siguientes son
DE CONSOLA (sin slash inicial; sudo envia /pos1 etc. a WorldEdit como //pos1).
Guardar antes una copia del script en vivo y de `plugins/Skript/variables.csv` fuera del repo.
No continuar si falla el respaldo o si quedan jugadores: al descargar el script se retira su proteccion.
El respaldo WorldEdit incluye todo el volumen que se modifica (pozo, paredes y ambos moldes).
El schematic es privado: descargarlo del panel y conservarlo fuera de Git.

```text
execute in minecraft:astral_minas run minecraft:tp ByTrainx 9305.5 93 70.5
sudo ByTrainx /pos1 9297,-45,77
sudo ByTrainx /pos2 9392,92,109
sudo ByTrainx /copy
sudo ByTrainx /schem save mina-diamante3-antes-27-11
save-all flush
execute in minecraft:astral_minas run minecraft:tp ByTrainx 89.5 93 70.5
```

Confirmar en consola que WorldEdit guardo `plugins/WorldEdit/schematics/mina-diamante3-antes-27-11.schem`.
Antes de cavar, inspeccionar ese recorte EN VIVO: la plantilla privada local confirma bedrock en piso
y paredes, pero no demuestra que no hubo construcciones nuevas desde esa copia.

## 2. Instalar y ampliar

Subir el script indicado, manteniendo mantenimiento. Ejecutar uno por uno, esperar cada respuesta.
Tras forceload esperar al menos 1 segundo antes del primer fill.

```text
skript unload astral_minas
execute in minecraft:astral_minas run forceload add 9297 77 9392 109
execute in minecraft:astral_minas run fill 9297 36 77 9329 36 109 minecraft:bedrock
execute in minecraft:astral_minas run fill 9297 37 77 9297 72 109 minecraft:bedrock
execute in minecraft:astral_minas run fill 9329 37 77 9329 72 109 minecraft:bedrock
execute in minecraft:astral_minas run fill 9298 37 77 9328 72 77 minecraft:bedrock
execute in minecraft:astral_minas run fill 9298 37 109 9328 72 109 minecraft:bedrock
execute in minecraft:astral_minas run fill 9298 37 78 9328 70 108 minecraft:air
execute in minecraft:astral_minas run fill 9298 71 78 9328 72 108 minecraft:air
skript reload astral_minas
minasmoldes 19
```

Detenerse si hay errores de carga, fill o clone. Esperar **Moldes listos** antes de seguir.
La mina 19 tiene dos clones por reset; el resto conserva uno.

```text
minasreset 19
save-all flush
execute in minecraft:astral_minas run forceload remove 9297 77 9392 109
```

Esperar la regeneracion (incluye 10 ticks para cargar chunks). Verificar en consola dos clones
exitosos (32.674 y 21.142 bloques) y ausencia de errores. Repetir `minasreset 19` para probar ambos moldes.
Con ByTrainx: bajar hasta Y 37, picar a mano y con taladro 4x4 cerca de piso/paredes,
confirmar conteo y minutos activos, /subir si esta habilitado y evacuacion al regenerar.
Comprobar vendedor/plataforma/carteles y una mina distinta (limite viejo Y 73).
Mantener cerrado a otros hasta la prueba y OK del dueno; despues restablecer el acceso anterior.
Anuncio pendiente al quedar publico: "Diamante III ahora tiene 2,8 veces mas bloques para minar."

## Recuperacion

Si falla, mantener mantenimiento, descargar el Skript, restaurar el script anterior y usar la copia
privada con WorldEdit (`sudo ByTrainx /schem load mina-diamante3-antes-27-11.schem`,
`sudo ByTrainx /paste -o`, desde consola con ByTrainx OP). Pegar con aire, sin -a ni entidades.
Restaurar solo el recorte, nunca un mundo entero. Recargar el script anterior; volver a verificar
antes de reabrir. Si hiciera falta recuperar region de un respaldo del panel, detener el servidor
y coordinar esa recuperacion puntual; no sobreescribir regiones mientras el mundo esta cargado.
