# Alma Ligada y tumbas — 02/12/2026

Implementado y probado localmente. Instalacion y comprobacion remota pendientes de Claude.

## Causa confirmada

Bytecode de ExcellentEnchants 5.4.3 y AxGraves 1.32.2 reales:

- `EnchantListener.onEntityDeath` corre en `HIGH`. `SoulboundEnchant.onDeath` quita el objeto de
  `PlayerDeathEvent.getDrops()` y lo agrega a `getItemsToKeep()`; respeta `keepInventory`.
- AxGraves copia `getDrops()` a la tumba y limpia los drops. Con la prioridad instalada `LOW`,
  copia la espada antes de que EE la conserve: tumba e inventario reciben una copia cada uno.
- Con `HIGHEST`, AxGraves copia los drops despues de EE. No hace falta modificar plugins Astral.
- `DeathListener` registra su prioridad en el constructor. Su metodo `reload()` y el comando
  `axgraves reload` no vuelven a registrar el listener: este cambio requiere reinicio completo.

## Archivos y regeneracion

`datapack-src/gameplay.py`: prioridad compartida `GRAVES_DEATH_PRIORITY = HIGHEST` y modo puntual:

```text
python datapack-src/gameplay.py --graves-only .local/alma-tumba-original/config.yml
```

La entrada es el `/plugins/AxGraves/config.yml` real descargado el 02/12/2026, conservado solo
en `.local`. La salida conserva exactamente todos sus valores excepto `death-listener-priority`.
Se mantienen traducciones, mundos deshabilitados, `store-items: true`,
`override-keep-inventory: false` y `auto-equip-armor: false`.
El modo puntual no genera Skript, datapack ni otras configuraciones.

## Verificacion local

```text
python tools/probar_alma_tumba_paper.py --java <java25.exe> --base .local/testsrv --graves .local/alma-tumba-original/AxGraves-1.32.2.jar --papi <placeholderapi.jar> --axapi-cache .local/alma-tumba-original/axapi-cache
```

PyYAML debe estar disponible. `--axapi-cache` es opcional; permite reutilizar las bibliotecas
auxiliares originales de AxAPI si sus repositorios tardan en responder. No se publican JAR de terceros.

Paper 26.1.2, ExcellentEnchants 5.4.3, NightCore 2.16.7, AxGraves 1.32.2,
AstralMesa 1.6.8 y AstralParty 1.5.1 reales. El ensayo Java
`datapack-src/test_runtime/AlmaTumbaProbe.java` crea jugadores NMS sin cliente y ejecuta
muertes y respawns reales, pasando por la cadena real de listeners.

- Control `LOW`: 11 comprobaciones aprobadas; duplicado reproducido (espada: inventario 1, tumba 1).
- Arreglo `HIGHEST`: 44 comprobaciones aprobadas, cero fallos.
- Espada y baston con Alma Ligada: inventario 1, tumba 0; otros siete diamantes solo en tumba.
- Inventario con solo Alma Ligada: objeto conservado una vez, sin perdidas ni drops sueltos.
- Mesa abierta: sus tres esmeraldas llegan una sola vez a la tumba; espada conservada.
- Mazmorra `mina`, con party: `keepInventory` activado por AstralParty, inventario conservado y sin tumba.

Los chequeos de actualizaciones de Skript y PacketEvents recibieron HTTP 403; no impidieron
la carga de los plugins ni las pruebas. No hubo errores de los listeners de muerte.
Queda pendiente la revision con cliente y consola del servidor remoto.

## Instalacion pendiente

Un solo archivo:

| Archivo local | Destino del servidor | SHA256 |
|---|---|---|
| `build/gameplay/AxGraves/config.yml` | `/plugins/AxGraves/config.yml` | `53592be0fc5d1a1c486737d045bd2494e9f352f085aec34007b93026bdbc7f27` |

1. Conservar una copia del config vigente. Si cambio desde la descarga, regenerar sobre la copia nueva
   y actualizar el hash antes de instalar.
2. Instalar el archivo y cargarlo mediante un reinicio completo. Puede quedar preparado mientras
   esta encendido para el reinicio diario; no reiniciar por cuenta propia fuera de lo autorizado.
   `axgraves reload` no aplica la prioridad nueva. No usar `/reload` ni recargadores de plugins.
3. Tras arrancar, verificar AxGraves y EE sin errores en consola. Probar con objetos de prueba:
   muerte en Survival, respawn y recuperacion de tumba; espada Alma Ligada una vez en inventario,
   otros objetos en tumba. Verificar tambien mesa y party.

No se instalan JAR nuevos ni se modifican mundos o tumbas guardadas. El arreglo previene duplicados
futuros; no retira los ya existentes. No se subio ningun archivo ni se ejecuto consola remota.

Aviso para publicar solo cuando quede en vivo: «Se corrigio un error por el que Alma Ligada podia
duplicar objetos al morir. Tus objetos ligados se conservan y el resto queda en tu tumba.»
