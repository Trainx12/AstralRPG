# Rendimiento de datapacks — 02/12/2026

Base: `42ecb85c` (Defensa proporcional conservada). Diagnostico privado y perfil
`K5UqDcGxYH`, consultados localmente. Ninguna instalacion, recarga, reinicio,
eliminacion de entidades ni cambio de configuracion remota en esta tarea.

## Alcance y limite de la correccion

No es seguro convertir todos los bucles de Incendium a Nether ni todos los de
Stellarity a End: `incendium:entity/other/main` procesa armas transportables,
`kohara:main` procesa objetos/efectos en cualquier dimension y el altar de
Stellarity permite invocar Shulking fuera del End. Tampoco es equivalente saltar
esos procesos cuando no hay jugadores: hay proyectiles, temporizadores y objetos
en chunks retenidos. Se conservan esos casos. **Esta entrega reduce busquedas,
pero no elimina todos los barridos globales del diagnostico.** Para eliminarlos
hace falta registrar altas/bajas de entidades por mundo y cubrir carga de chunks,
teletransportes y entidades ya existentes; no basta agregar un radio arbitrario.

Cambios propios:

- `jext/loop` programa primero su siguiente ejecucion y sale inmediatamente si
  esta apagado. En privado solo busca a 128 bloques de ByTrainx, en su dimension.
  En publico conserva la asignacion T1 sin jugadores, pero descubre los tres tipos
  con un unico barrido global y verifica tags sobre cada candidato.
- Los nombres de vida se descubren a 32 bloques de jugadores. Una marca temporal
  evita repetir la actualizacion cuando dos jugadores ven al mismo mob.
- Sangrado, remate y descubrimiento de mobs sin escalar conservan alcance: el
  remate debe terminar sin el atacante cerca; `mob/roll` asigna T1 aun sin jugadores
  y aplica tiers fijos de mazmorra. Reducir sus radios cambiaria el resultado.
- Stellarity: se elimina el segundo barrido global del cuerpo del Shulking para
  limpiar la barra del jefe. La primera pasada registra si encontro cuerpos y
  conserva el mismo orden de actualizacion. No se limita `exit_portal_crystal`:
  su predicado original solo comprueba coordenadas, no dimension. Efectos,
  objetos y bosses portables intactos. Se descarto localizar el barrido de
  dragones con `distance=0..` porque no mejoro en el ensayo.
- Incendium: una sola consulta encuentra portadores de escudos y limpia los efectos
  sobre cada `@s`, incluso mobs, sin ejecutar el comando con un selector vacio.
  Los dos conteos 7s que ya exigen Nether pasan a selectores locales en Nether.
  Los clocks 1s/2t conservan sus mecanismos transportables.

Los generadores validan SHA-256 del texto original antes de aplicar parches y
fallan si cambia. Incendium original y derivado permanecen en `.local/incendium/`.
El Compat de Stellarity sigue el circuito existente en `build/stellarity/`.

## Instalacion futura

No reemplazar el mundo. No hace falta cambiar resource pack ni plugins.

| Archivo local | Destino remoto |
|---|---|
| `build/lag-02-12/zzzz-AstralRPG-Lag.zip` | `/world/datapacks/zzzz-AstralRPG-Lag.zip` |
| `build/stellarity/AstralStellarity-Compat.zip` | `/world/datapacks/AstralStellarity-Compat.zip` |
| `.local/incendium/AstralIncendium-Compat.zip` | `/world/datapacks/AstralIncendium-Compat.zip` |

El overlay propio contiene solo `loop/t20`, `mob/vida_tick`, las funciones `jext/*`
y su tag de tipos. Evita instalar o publicar el Items acumulado con cambios de
otras tareas. Se regenera tambien el overlay historico JefesExternos, pero el
nuevo overlay final tiene las mismas funciones y mayor prioridad; no es necesario
reemplazar ambos para esta entrega.

Orden consultado en consola: Items, Incendium, Stellarity, otros packs, Compat de
Stellarity, otros overlays y finalmente JefesExternos/Encuentros (29 habilitados).
El nombre del ZIP no demuestra prioridad: verificar `datapack list enabled`.
Incendium-Compat debe quedar despues del Incendium original. El overlay Lag debe
quedar despues de Items, JefesExternos y cualquier overlay que pise `loop/t20`.
Conservar la prioridad relativa del Compat de Stellarity frente a DefensaNivel.

Activar con el reinicio programado de las 05:00 segun el plan recibido; no se
programo ni solicito un reinicio adicional. Si un ZIP nuevo no queda habilitado,
definir su orden explicitamente durante la ventana de instalacion, comprobando
despues consola y lista de packs. No usar `/reload` en produccion.

Reproducir desde `datapack-src`: `build.py`, `stellarity_balance.py`,
`incendium_compat.py`, `deploy_jefes_externos_01_12.py`, `deploy_lag_02_12.py`.
Los originales requeridos deben existir en las rutas privadas indicadas en codigo.

## Caballos y chunks: solo investigacion

Actualizacion de implementacion (parte 2, todavia sin desplegar):
[entrega aislada de monturas y copias](../build/deploy/lag-parte2.md).
AstralDecor 1.25.5 retira monturas naturales sin adoptar tras cinco minutos lejos
de jugadores, con proteccion de propietarios y pasajeros. El Santuario conserva
los tickets durante el uso y el reset, y libera sus seis copias vacias. El detalle
que sigue documenta la consulta previa; no prueba que estos cambios esten en vivo.

Consulta de consola 03:36 UTC: **45 skeleton_horse**, todos `astral_lagarto`,
originados en `world`; `SkeletonTrap:0b`, sin Owner, sin propietario Astral y sin
Passengers. Son Lagartos de Pantano de MythicMobs/BetterModel, no trampas de rayo
vanilla. La diferencia con los 42 del perfil es otra instantanea. El costo historico
de `AbstractHorse.tick` es compatible con estas monturas, pero no demuestra el
tiempo individual de cada ejemplar.

El generador `mobs/mythic.py` asigna `Despawn: false` a todas las monturas y
`Tame:1b` al aparecer/cargar. Los ejemplares consultados tienen
`PersistenceRequired:1b` y `NoAI:1b`, sin dueno. Esto permite acumular monturas
naturales sin adoptar. **No se borro ninguna ni se cambio su persistencia.**

Propuesta para una tarea posterior: registrar monturas naturales no adoptadas;
retirarlas tras 300 segundos continuos sin jugador a 128 bloques, solo si no tienen
propietario persistido ni pasajeros. Una montura con propietario queda exenta,
incluso con el dueno desconectado. No resolverlo con `kill` por tipo ni cambiando
`Despawn` para todas las monturas: se perderian mascotas legitimas. Validar primero
con dos jugadores, desconexion, reinicio y descarga/carga de chunks.

`paper chunkinfo` a 03:36 UTC: **5.924 chunks**, 2.289 inactivos, 2.078 Full,
1.008 Block Ticking y 549 Entity Ticking. No confundir el total con los chunks que
estan simulando entidades. Principales retenciones: lobby 678 (502 inactivos),
mina 702 (632 inactivos), bosque 558 (508 inactivos), bosque_2 503 (453 inactivos).
Las seis copias de Santuario suman 486 chunks, incluidos 150 Entity Ticking.

`forceload query` por los **78 mundos**: **271 chunks forzados**, incluidos 150 de
Santuario (25 por copia), lobby 31, Minas 24, Forja 18, Tumbas 18, Bosque 12,
Cumbre 12 y seis entradas de un chunk (arena, fosa_3, infinita_6, nave_3 y dos
parkours). Esos tickets tambien cargan anillos vecinos: 271 no es el total de
chunks retenidos por ellos. No se quitaron tickets: contienen controladores.

Configuracion descargada, sin modificaciones:

- `server.properties`: `view-distance=8`, `simulation-distance=5`.
- Paper: `chunks.delay-chunk-unloads-by: 10s`; despawn-ranges en `default`.
- Spigot: activacion animals/monsters/villagers 32, raiders 64, misc/water 16.

Propuesta conservadora para que Claude evalue/aplique en una ventana posterior:
`view-distance=6`, `simulation-distance=4`, conservar inicialmente activacion y
despawn; repetir medicion con tres jugadores en los mismos mundos. Si persisten
muchos chunks inactivos por viajes, probar `chunks.delay-chunk-unloads-by: 5s` y
vigilar generacion/carga al volver. Gestionar los tickets de copias de mazmorra
segun presencia de party/pelea, con restauracion antes de entrar; no eliminar
controladores ni descargar mundos a ciegas.

En la consulta actual spark informo ~19,85 TPS a un minuto, **antes de instalar
estos parches**. No se atribuye esa mejora frente al perfil historico al codigo.

## Verificacion

Diez pruebas Python de parches/Stellarity aprobadas. Paper 26.1.2 / Java 25,
17 mundos (ocho adicionales, 240 armor_stands): ocho comprobaciones aprobadas,
incluidos item transportable, temporizador Dragonblade, congelamiento de Incendium
en Nether y fuera de el, escudo en un mob fuera del Nether y jefe con tier T1
sin jugadores. Packs habilitados y ninguna funcion con error de carga.

Comparacion final: 100 pares de calentamiento y mediana de 500 pares intercalados,
misma JVM, llamadas nativas con salida suprimida para no medir escritura de consola.
Baseline Stellarity conserva el parche de animales que ya existia, y usa el
`entity/main` previo; no se compara contra el bucle NBT antiguo sin corregir.

| Funcion | Antes, ms/llamada | Despues, ms/llamada |
|---|---:|---:|
| Incendium clocks/main | 0,6240 | 0,6347 |
| Stellarity main | 0,8843 | 0,8540 |

La diferencia es pequena: **no queda demostrada una reduccion general de MSPT ni
la resolucion del lag de produccion**. Las variantes previas de medicion variaron
con logging/JIT; no se usa su mejor resultado como promesa. Falta una escena real
comparable con jugadores y perfil spark tras una eventual instalacion. El grueso
de las busquedas transportables queda pendiente del registro por mundo descrito
al principio. No se declara cumplido el objetivo de eliminar todos esos barridos.

Conteos estructurales: jext privado pasa de tres barridos globales por segundo a
cero (tres locales alrededor de ByTrainx); publico pasa de tres globales a uno.
La barra Shulking pasa de dos barridos globales por tick a uno. Los nombres de
vida pasan de un barrido global a dos consultas de 32 bloques por jugador, con
deduplicacion. Los conteos 7s de Incendium dejan de consultar otros mundos.

La suite completa existente termino con 614 pruebas: 160 fallos, 20 errores y una
omitida, en modulos de UI/recursos y otras tareas. No se corrigieron ni ocultaron;
la suite completa **no esta aprobada**. Registros privados en `.local/lag-02-12/`.
`tools/verificar_terceros.py` aprobo la auditoria de archivos versionados y ZIP.

No se incluye en el commit el `build/AstralRPG-Items.zip` acumulado. Se regenero
localmente y sus unicas diferencias frente al ZIP inicial son las siete entradas
propias de esta tarea. Los cambios previos de Bazar/economia/renacimiento y archivos
privados permanecen en el arbol, fuera del commit.
