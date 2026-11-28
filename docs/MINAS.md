# Minas Astrales

## Diamante III mas grande (27/11/2026)

Ampliacion preparada, **sin desplegar**: solo mina 19, misma abertura de 31x31,
ahora 56 bloques de profundidad. Pozo absoluto X 9298–9328, Y 37–92, Z 78–108:
53.816 bloques (2,8 veces). Piso de bedrock Y 36; se prolongan las paredes de bedrock
hasta el piso. No cambia la superficie, la plataforma, vendedores ni carteles.
Las otras 19 minas conservan sus limites, mezclas, tiempos y progresion.

`PIT_OVERRIDES` en `minas.py` y limites por mina en el Skript cubren protecciones,
taladros, conteo, minutos activos, evacuacion y `/subir` (aviso ahora Y < 40 en la 19).
Caida al vacio Y < 30 solo en la 19. Moldes de esa mina: X 9298–9328 y 9362–9392,
ambos Y −20–35 / Z 78–108, sin superposicion; el viejo molde inferior queda sin uso.
Cada reset ejecuta dos clones de 32.674 y 21.142 bloques, alternando molde.
No cambia TAB, precios, metas ni horas requeridas. No requiere reiniciar.

Entrega generada con `python minas.py`: [pasos de consola y respaldo WorldEdit](../build/deploy/mina-diamante3-27-11.md).
Aplicar tambien esa ampliacion tras un pegado nuevo o una migracion del mapa comun,
antes de reabrir la mina 19: el schematic historico conserva el piso antiguo.
Requiere mantenimiento, inspeccion del recorte en vivo y prueba del dueno antes de abrir.
La plantilla privada confirma bedrock en los bordes; no sustituye revisar el mapa actual.

Todo sale de `datapack-src/minas.py` (números, precios, instalación, panel de TAB) y `datapack-src/minas.sk`
(lógica). Correr `python minas.py` y `python lobby.py` desde `datapack-src/`.

**Solo usa Skript + Vault (EssentialsX).** La primera versión necesitaba skript-reflect, que Aternos no tiene en su
catálogo (y no se pueden subir `.jar` a mano), así que se reescribió entera en Skript puro (03/11/2026).

## Las 20 minas

| # | Mina | Mezcla | Para abrirla: bloques en la anterior | Oro |
|---|---|---|---:|---:|
| 1 | I · Carbón | piedra + 22 % mena | — | — |
| 2-6 | I · Cobre, Hierro, Oro, Esmeralda, Diamante | piedra + 22 % mena | 400 → 1.300 | 80 → 1.300 |
| 7-12 | II · Carbón … Diamante | mena + 30 % bloque compacto | 1.700 → 4.500 | 2.500 → 60.000 |
| 13 | II · Restos ancestrales | netherrack + 8 % restos | 5.500 | 120.000 |
| 14-19 | III · Carbón … Diamante | solo bloques compactos | 7.000 → 20.000 | 250.000 → 700.000 |
| 20 | III · Netherita | solo bloques de netherita | 500.000 | 25.000.000 + 4 h de minería activa en Diamante III |

- Los bloques solo cuentan en **la mina más alta que abriste** (la que lleva a la siguiente). Se cuentan en memoria
  y se guardan cada 30 s y al salir (no se escribe el disco en cada bloque).
- "Minería activa" = estar en Diamante III habiendo picado en los últimos 10 segundos.
- Precios de venta en `PRICES` (piedra y roca 0,1; carbón 0,6; diamante 8; bloque de diamante 72; restos 600;
  bloque de netherita 4.000…). Ojo: Tier III Carbón paga menos por bloque que Restos ancestrales (los bloques de
  carbón valen poco); se compensa con que son 100 % bloques y con el costo bajo de las siguientes.

## Cómo funciona

- **Lobby:** aldeano *Minas Astrales* (`astral_npc_minas`, MythicMobs) 4 bloques al oeste de Expediciones. Abre
  el menú (`/minas` también, desde el lobby o las minas): verde = abierta (clic viaja), amarilla = la siguiente
  (muestra bloques, oro y ✔/✘; clic la desbloquea si cumple), barrera = bloqueada.
- **Cada mina:** aldeano *Venta rápida* (`astral_npc_mina_venta`) junto a la plataforma, con el botón
  **"Vender todos mis minerales"** (muestra cuánto te pagan). Vende minerales, piedra y roca del inventario; no
  toca nada con nombre o descripción (equipo y objetos Astral).
- **Viajes:** en cada mina, del otro lado de la plataforma, el aldeano *Viajes* (`astral_npc_mina_viaje`) abre el
  mismo menú: volver al lobby o ir a otra mina abierta.
- **Protección:** en el mundo `astral_minas` solo se pueden romper los bloques de la mezcla, dentro del pozo, y
  en una mina abierta. No se puede poner bloques, ni explotar, ni recibir daño. Si alguien entra por `/tp` a una
  mina que no abrió, vuelve al spawn. Si cae al vacío, vuelve a la plataforma.
- **Taladros:** el datapack no pica en este mundo (tag `astral.mines`); el script rompe el área del taladro
  (se reconoce por el nombre del ítem) solo dentro del pozo, y esos bloques también cuentan. Con Shift pica uno.
- **Auto-recolectado:** lo que se pica (a mano o con taladro) va directo al inventario, respetando Fortuna. Si el
  inventario está lleno, cae a los pies del jugador.
- **Regeneración:** cada mina tiene dos moldes ya rellenos debajo del pozo (y −20..−1 y −45..−26, tapados por la
  isla). Regenerar es un solo `/clone` del molde al pozo, alternando moldes. Solo se regenera una mina con gente
  adentro, cada 9 minutos (aviso 10 s antes; los que están en el pozo suben a la plataforma).
- **Panel lateral (TAB):** en el mundo de minas el panel es el mismo, pero en lugar de las misiones diarias muestra
  la mina actual, la siguiente, bloques picados / necesarios, el costo y (en Diamante III) los minutos.

## Mapas

Las 20 minas usan el schematic de Hierro, `astral-mina-hierro.schem`. Cada copia conserva la mezcla de su rango, el vendedor y el aldeano de viajes.

El pozo ocupa X local 82–112, Y 73–92 y Z 78–108. En Hierro I equivale a X 1106–1136. El punto de pegado es X base + 7, Y 64 y Z 2 para alinear la plantilla con ese pozo.

Para migrar un mundo existente, seguir [reemplazar-mapas.txt](../build/minas/reemplazar-mapas.txt). El procedimiento limpia las construcciones anteriores antes de pegar, conserva las entidades y vuelve a preparar los moldes con los límites corregidos. Hacer una copia del mundo antes de ejecutar la limpieza.

## Instalación en Aternos

Seguir [instalacion.txt](../build/minas/instalacion.txt) en orden:

1. Crear el mundo `astral_minas` con Multiverse y sus reglas.
2. Pegar las 20 copias del mapa de Hierro en el juego (creativo, OP) con `//schem load` + `//paste -a`.
3. Invocar los 20 aldeanos de venta y el del lobby (`mm mobs spawn ...`). Antes subir el `astral.yml` nuevo de
   MythicMobs y `mm reload`.
4. Subir `build/minas/Skript/scripts/astral_minas.sk` a `plugins/Skript/scripts/` y la sección de TAB
   (`build/lobby/TAB/secciones-config.yml`: `scoreboard`, `conditions`, `placeholders` y
   `placeholder-output-replacements`). Combinar las claves de las dos últimas secciones
   con las que ya existan en TAB. Copiar el Skript generado antes de ejecutar
   `skript reload astral_minas` y `tab reload`. La barra de bloques muestra el avance y los
   bloques restantes; la de minutos solo aparece al preparar la última mina.
5. `/minasmoldes` (rellena los moldes, unos segundos por mina; se puede de a una: `/minasmoldes 5`) y `/minasactivar`.

El datapack ya tiene el cambio del taladro (no hace falta volver a subirlo).

La presentación de `/minas` y de venta rápida usa el marco propio del resource
pack. Generación, vistas previas y despliegue: [Interfaces de Portales y Minas](INTERFACES_PORTALES_MINAS.md).

Comandos de admin (`astral.minas.admin`): `/minasmoldes [n]`, `/minasactivar`, `/minasreset <n>`,
`/minasrango <jugador> <n>`. Con creativo + ese permiso se puede editar el mundo libremente.

## Probado

En el Paper local (Skript 2.17.1, sin skript-reflect): el script carga sin errores, los moldes salen con la mezcla
correcta, el `clone` regenera el pozo alternando moldes, los precios, la detección de mina/pozo y el área del
taladro. **No probado con un jugador real** (menú, cobro, venta y picar): probarlo en Aternos al instalar.

## Estado en Aternos (03/11/2026)

Instalado y activado: mundo `astral_minas`, los 20 mapas pegados (verificado el piso de cada pozo), 20 aldeanos de
venta, aldeano del lobby, script cargado sin errores, panel de TAB y moldes rellenos.
- `//schem load` necesita el nombre **con `.schem`** (sin la extensión WorldEdit dice "Invalid value for <schematic>").
- Los pegados se hicieron con `sudo <jugador> /paste -a` estando el jugador en la esquina de cada mina: WorldEdit
  desde la consola no puede elegir dónde pegar.

## Migración al mapa común en Aternos

Se copiaron los bloques de Hierro I al resto de las minas por chunks con `astral_minas_migracion.sk`. Se verificaron las esquinas de los pozos, se reconstruyeron los moldes y se reactivó la regeneración. La prueba en Hierro I clonó 19.220 bloques. La consola confirmó que las veinte minas conservan un aldeano en cada uno de los dos puntos previstos. El mundo se guardó al finalizar.

## Tanda 1: acceso al menu

`/minas` abre la interfaz desde cualquier mundo, incluidas mazmorras y expediciones. La restriccion anterior aparecio en `8771e8f` al quitar skript-reflect, sin motivo de combate documentado; se retiro sin agregar bloqueos de duelos. Regenerar con `python minas.py`; salida `build/minas/Skript/scripts/astral_minas.sk`.

## Decoracion con el mineral de cada mina (20/11/2026)

El 18/11 cada tier copio la decoracion de su mina de Carbon. `datapack-src/minas_decor.py` genera
`build/minas/decor-menas.txt`: comandos de WorldEdit para consola que cambian SOLO el carbon de la decoracion
(mena y bloque) por el mineral de la mina (cobre encerado, hierro, oro, esmeralda, diamante; Netherita usa restos
ancestrales y bloque de netherita). Las minas de Carbon no se tocan. En los tiers I y II queda igual el monton de
minerales mezclados detras del aldeano de venta rapida (mascara `//gmask`). Aplicado en el server el 20/11; respaldo
de las regiones previas en `.local/minas/respaldo-decor-20-11`. Si algun dia se vuelve a copiar la decoracion de
las minas de Carbon, hay que correr de nuevo estos comandos.

## Recorte de plata (25/11/2026)

Pedido del dueño: con la plata de las minas altas se compraba toda la tienda y cientos de gachas.
Números en `datapack-src/economia.py` (`MINAS_SUBA`, `MINAS_FORTUNA`, `MINAS_COSTO_FACTOR`, `PAGO_*`) y la cuenta en
`minas.py` (`MINAS_VALOR`, `mult()`).

- Lo que paga la Venta rápida depende de la **mina más alta abierta** del jugador (`{-am.mult::rango}`), no de la
  mina donde se pica. Tier I (minas 1-6, con Esmeralda I como referencia) paga igual que antes. De la 7 a la 20
  sube poquito por mina, hasta 2 veces lo de Diamante I en Netherita III (con Fortuna III): ~415 en II·Carbón,
  ~560 en Restos II (antes 4.818), ~790 en Netherita III (antes 15.000). Lo fuerte del progreso son los taladros.
- Los bloques compactos, restos y netherita tienen un valor interno que crece de mina en mina (con y sin Fortuna),
  así nunca conviene volver a una mina vieja. `test_economia.test_recorte_minas_25_11` lo controla.
- Costos de apertura recalculados con el pago nuevo (85 %). Netherita III: 250M (antes 2.500M) + 25 h igual.
  El deseo de plata de Renacimiento sigue al costo de Netherita III: tope 250M (lite 62,5M).
- Interruptor: `/minasrecorte publico|privado` (`{am.recorte}`). En privado (al subir) solo ByTrainx tiene el
  recorte; el resto cobra y paga exactamente lo de antes (`{-am.pricev}`, `{-am.valuev}`, `{-am.costv}`).
- `/pay` (en `astral_economia.sk`): si el que paga tiene una mina más alta que el que recibe, al que recibe le
  pueden pasar como mucho 100.000 (una tirada del Gacha de Armas) por hora entre todos. `/astralpago
  publico|privado|apagado`, `/astralpago ver <jugador>`; privado = solo cuando paga ByTrainx. Log `astral-pagos`.

Abierto a todos el 25/11 ~05:05 UTC (`minasrecorte publico`, `astralpago publico`). En la misma tanda se ajustó todo
lo demás que da plata (`economia.py`, `rankings.py`):
- Cavernas de Cristal: Cristal 8.500 y Geoda 76.000 (antes 45.000/400.000, ~8M/h), comisiones 400k/750k/1,5M.
- Vacío Estelar: Fragmento 18.000 y Núcleo 500.000 (antes 110.000/3M, ~12M/h). Las dos leen su `config.yml` al
  arrancar: se editaron solo los precios en el server y entran en el próximo reinicio.
- Rankings semanales: 3M/1,5M/750k (antes 50M/25M/12,5M), menos tiradas y frascos.
- Cofre de mazmorras (ruleta): multiplicador por tier 1/3/5/8/12 y Santuario 18 (antes 1/3/8/18/40 y 60).
- Sin cambio (revisados): mobs, jefes de mazmorra, Cronista (historia 50k-10M una vez, diarias 100k/250k/600k),
  Bosque, Banco. Secretos: 26/11 mejorados (plata siempre por tier, ~1 h de farmeo; economia.py).

## Renacer de minas (25/11/2026, privado)

Solo ByTrainx hasta `/minasrenacer publico` (permiso `astral.minas.admin`);
`/minasrenacer privado` vuelve a ocultarlo y desactiva el bonus para los demas.
Con la ultima mina abierta, `/minas` (casilla 47) o `/minasrenacer` abre una
confirmacion. Solo el boton verde ejecuta y vuelve a comprobar rango y limite.
Vuelve a Carbon I, reinicia bloques persistentes/en memoria y minutos; si esta
en otra mina lo lleva a Carbon I. Conserva oro, inventario, habilidades y ranking.
Cada renacimiento suma 10% de plata permanente en Venta rapida de Minas, hasta
10 (+100%). No afecta al Bosque. El renacer general conserva `am.renac`.
El primero otorga `astral.cosmetico.titulo.minero_renacido`; se equipa en `/titulos`.
Numeros en `minas.py`: RENACER_BONUS y RENACER_MAX. La insignia usa FINAL privado.
Entrega y pruebas: `build/deploy/renacer-minas.md`. Despliegue pendiente.

- 25/11: la subasta (CrazyAuctions) no tiene precio maximo (dueno): `Max-Beginning-Sell/Bid-Price` = 9223372036854775807 (el mayor numero que acepta), sale de `traducciones.py`. Impuesto 5% sin cambio.

## Salir del pozo (25/11/2026, privado)

Mejora preparada; despliegue y prueba del dueno pendientes. `/subir` vuelve a la
plataforma desde el pozo de una mina abierta, con 3 segundos entre usos. A menos de 3 bloques del fondo
(`PIT.y1 + 3`, hoy Y < 76), aparece un aviso en la barra de accion
como maximo cada 5 minutos por jugador. Por defecto solo ByTrainx
tiene comando y aviso (`{am.subir}` privado).

Solo tras el OK del dueno, `/minassubir publico` habilita comando y avisos para
todos. `/minassubir privado` vuelve a limitarlos a ByTrainx.
Entrega: [minas-subir.md](../build/deploy/minas-subir.md).

El panel lateral agrega `⬆ Salir del pozo /subir` despues de Regeneracion,
con el objetivo `am_subir` y la condicion TAB `am_subir_row`. Solo aparece
para ByTrainx en privado; al abrirlo, para todos los jugadores de Minas.
Se retira el encabezado redundante Minas para respetar las 15 filas con Party.
Cada 10 minutos, quienes estan en `astral_minas` y pueden usar el comando
reciben un unico aviso de chat para volver a la plataforma con `/subir`.
Fuera del mundo no se envia. Requiere combinar las claves de TAB indicadas
en la entrega y ejecutar `tab reload`, ademas de recargar el Skript.
