# Lag parte 5 — 02/12/2026

Implementado y probado localmente. **Sin despliegue remoto. La reduccion fuerte
del costo total solicitada no se alcanzo.** No se uso consola/panel del servidor.

## Cambios

- `player/lvl`: calcula los mismos cuatro maximos (lvl/ht/wt/at), revisando
  tiers de mayor a menor y terminando al primer acierto. No cachea el equipo.
- `upgrade/check`: conserva migraciones especiales y orden exacto. Si no existe
  objeto de version vieja, evita las 82 comprobaciones individuales de version.
  Cuando existe, ejecuta intacto el bloque original, con sus mismos predicados.
- `loop/t5`: filtra presencia de PDC con `if items` antes de la lectura NBT
  exacta del UUID de mochila. Un casco con otro PDC sigue sin ser mochila.
  En equipo Astral con PDC el beneficio es pequeno o nulo; no se declara mejora.
- `build.py` aplica las mismas transformaciones al final de la generacion.
  Items pendiente permanece intacto; regeneracion de fuente hecha en copia privada
  aislada: 472 items, 368 recetas, 18.843 archivos.

No cambian cadencias, timers, dano, DefensaNivel, Proteccion/Filo, Temple,
encantamientos, sets, elites, jefes, sangrado, remate, Asura, endstone ni desgaste.
Salvo las tres funciones anteriores, los recursos efectivos permanecen iguales
byte a byte. No se incorporan las modificaciones pendientes de economia/Bazar,
Minas, renacimiento, tamanos, rankings ni tanda5a.

## Medicion

Paper 26.1.2-74, Java 25, 78 mundos, tres jugadores NMS sin cliente, 1.000 zombis
sin IA/invulnerables distribuidos entre mundos (120 cerca del grupo). Equipo real
generado por loot: Berserker y espada T1/T5/T9, con 26 stacks vanilla en inventario.
Se usan nombres de dimensiones de la copia de worlds.yml; no mapas de terceros.
Indice por eventos de parte 3 activo. Misma JVM, 50 pares de calentamiento y 200
pares alternados antes/despues. Se cede al scheduler entre lotes. Los schedules
se retiran **solo en el ensayo** para no duplicar relojes.

**Total propio reconstruido: 0.391577 -> 0.384830 ms/tick
(1.7% menor).**
El total ejecuta ciclos de 20 ticks: tick y atlas cada tick; t5 cuatro veces;
t10 dos; t20/jext/jvan una. Se divide el ciclo por 20 y se suma Asura/100.
No se suman las filas anidadas del ranking: duplicarian costos. Son medias de
microbenchmarks; diferencias pequenas en rutas intactas son ruido/JIT/GC,
no mejoras. No equivalen a TPS/MSPT remoto ni certifican una mejora perceptible.

**Correccion de unidades de parte 4:** su ruta `own` invocaba `loop/t20` diez
veces y dividia por diez. Los ~2,2 ms eran costo por llamada de ese loop,
que en el juego corre una vez cada 20 ticks; no el total propio por tick.
La nueva carga simulada tampoco es directamente comparable a aquella cifra.

Ranking por llamada (las rutas de jugador agrupan los tres jugadores):

| Funcion | Antes ms/llamada | Despues ms/llamada |
|---|---:|---:|
| `loop/t20` | 5.21442 | 4.56700 |
| `loop/t5` | 1.61830 | 1.62619 |
| `loop/t10` | 1.52897 | 1.53148 |
| `player/def` | 1.19101 | 1.14553 |
| `player/lvl` | 0.65876 | 0.34840 |
| `tanda2/tick` | 0.60676 | 0.60556 |
| `player/hp` | 0.56538 | 0.55380 |
| `tanda2/ui_tick` | 0.53950 | 0.49563 |
| `load` | 0.36707 | 0.35575 |
| `elite/fx` | 0.35058 | 0.34476 |
| `upgrade/check` | 0.26139 | 0.18805 |
| `jvan/loop` | 0.11009 | 0.10087 |
| `set/check` | 0.04310 | 0.04064 |
| `tick` | 0.04132 | 0.03870 |
| `cadence/vanilla_dragon` | 0.03270 | 0.02813 |
| `oficios/check` | 0.02542 | 0.02328 |
| `quest/tick` | 0.01301 | 0.01142 |
| `mine/endstone` | 0.00761 | 0.00637 |
| `tanda4b/asura/tick` | 0.00477 | 0.00393 |
| `jvan/load` | 0.00462 | 0.00384 |
| `atlas/tick` | 0.00446 | 0.00339 |
| `mob/vida` | 0.00423 | 0.00327 |
| `jext/load` | 0.00367 | 0.00300 |
| `jext/loop` | 0.00342 | 0.00276 |

Frecuencias: `tick`/`atlas/tick` cada tick; `loop/t5`/`player/hp` cada 5;
`loop/t10`/`player/def` cada 10; `loop/t20` y sus hijos cada 20;
`jext/loop` y `jvan/loop` cada 20; Asura cada 100. `load`/`jext/load`/
`jvan/load` no son ticks: se muestran como diagnostico, no se suman al total.
`mine/endstone` es por evento; `mob/vida` es una llamada sobre un mob,
no todos los mobs. Los efectos por golpe y numeros de dano no se midieron
en combate activo. No adjudicarles un costo cero.

## Fuentes y limites

Funciones efectivas reconstruidas en el orden observado en `datapack list enabled`
de q1-1796229418.log a partir de ZIP descargados del servidor, nunca Items local.
El manifest lista hashes de originales y de cada funcion reemplazada. La copia
de Compat de parte 4 es posterior al estado activo informado; las tres funciones
reemplazadas proceden de Items, TierSoporte y Desgaste; Compat no las reemplaza.
Reparacion-Minas no esta entre las copias remotas disponibles: su ZIP local solo
tiene reparaciones manuales, sin tag tick/load. Esto no certifica la copia viva.
Los otros packs propios descargados y sus entradas/schedules quedan inventariados
en el inventory.json privado del ensayo. No se incluyeron los plugins completos
de produccion ni los datapacks originales de terceros. El ensayo registra errores
conocidos por ExcellentEnchants/Stellarity ausentes; ninguna de las funciones
optimizadas ni sus helpers fallo al cargar. Hubo avisos de watchdog durante la
creacion sin pausas de 78 mundos, antes de medir; el ensayo termino sin fallos.
El perfil spark indicado por el plan no fue accesible desde la herramienta web;
no se presentan conclusiones nuevas sobre ese perfil remoto.

Pruebas: **29 Python y 88 comprobaciones Paper aprobadas**. Incluyen
tiers T1-T10 en armadura/manos/inventario, bastones, exclusion de varita, sin
equipo, conservacion de tags ht, cuatro migraciones reales que efectivamente
cambiaron un objeto viejo y tres casos de PDC de mochila. Igualdad byte a byte
para las rutas de combate intactas. No se ensayo una pelea completa con los
plugins de Proteccion/Temple/nudillos: queda pendiente esa validacion y cliente
real. Auditoria de arte privado: aprobada sobre los archivos versionados.

## Archivo exacto para Claude

| Local | Destino | SHA-256 |
|---|---|---|
| `build/lag-parte5/zzzzzz-AstralRPG-Rendimiento.zip` | `/world/datapacks/zzzzzz-AstralRPG-Rendimiento.zip` | `08b92cf0ddf1ee71436629a491b2bd86497ce6ec400c045f690004c8234314bb` |

Overlay nuevo, **despues de Copias y de todos los overlays existentes**, incluido
Lag/Desgaste/ForjarTodo/DefensaNivel/Stellarity-Compat. No reemplaza Lag.
Reemplaza/agrega exclusivamente estas ocho funciones `astral:`:

- `loop/t5`
- `performance/lvl/at`
- `performance/lvl/ht`
- `performance/lvl/lvl`
- `performance/lvl/wt`
- `player/lvl`
- `upgrade/check`
- `upgrade/versions_fast`

Antes de instalar, descargar/comparar las tres funciones reemplazadas con
`antes_sha256` de manifest.json. Si cambiaron, rebasar sobre las nuevas copias;
no subir una funcion vieja sobre cambios posteriores. No subir Items ni otros
archivos pendientes. No se requiere resource pack, JAR ni recarga de plugins.

Con reinicio autorizado: **apagar, subir solo este ZIP, iniciar**. Conservar
los ZIP actuales. Comprobar `datapack list enabled` y que quede ultimo. Si no
esta habilitado, Claude puede ejecutar
`datapack enable "file/zzzzzz-AstralRPG-Rendimiento.zip" last`; comprobar consola y volver
a verificar el orden. No ejecutar `/reload` general ni reiniciar por cuenta
propia. No se programo reinicio. Nunca sustituir mundos ni Worlds > Upload.

Despues de activar: descargar el ZIP y comprobar SHA-256; consola sin errores
nuevos; `spark tps`, `spark health` y perfil comparable; prueba de combate,
mochila, migracion, tier, Asura/endstone y desgaste por Claude/dueno. El anuncio
de Discord queda pendiente hasta la activacion verificada; no se envio ninguno.
Reversion: apagar, retirar solamente este overlay nuevo e iniciar cuando se
autorice; los originales anteriores permanecen en sus ZIP.

Para futuras regeneraciones: Compat y Desgaste/ForjarTodo/DefensaNivel pueden
pisar funciones. Revisar el manifest; rearmar esta entrega sobre las nuevas
funciones efectivas o retirar sus overrides ya integrados. No conservar un
overlay viejo sobre cambios de jugabilidad. Defensa no se modifico aqui.

Reproduccion (originales privados disponibles y Python con dependencias):

```text
python -m unittest discover -s datapack-src -p test_own_performance.py
python tools/probar_own_paper.py --java <java25.exe>
python datapack-src/deploy_lag_parte5.py --log <paper.log-del-ensayo>
```
