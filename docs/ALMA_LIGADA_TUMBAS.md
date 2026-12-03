# Alma Ligada y tumbas — correccion vigente del 03/12/2026

Arreglo local preparado. Despliegue y comprobacion remota pendientes de Claude.
El servidor vigente es Empower; Aternos es una copia. No se modifico ninguno.

## Causa exacta de las tumbas vacias

Se leyeron el listado completo de plugins, los scripts de Skript, las configuraciones
reales de AxGraves/ClearLag/GriefPrevention y el registro de arranque del servidor.
Los originales y JAR de terceros permanecen privados en `.local/tumbas-03-12/`.

- **ClearLag 2.0.1**, clase `com.fernsehheft.clearlag.ClearLag`, metodo
  `onPlayerDeath(PlayerDeathEvent)`, prioridad **HIGH**. Su opcion real
  `death-item-protection.enabled` estaba en `true` (duracion 600 segundos).
- Ese listener copia los objetos de `getDrops()`, limpia la lista y programa
  `World.dropItem(...)` para el tick siguiente. Les agrega la marca
  `clearlag_death_drop_time`. Su proteccion evita la limpieza de ClearLag durante
  ese plazo; no los guarda en una tumba.
- **ExcellentEnchants 5.4.3**, `EnchantListener.onEntityDeath`, tambien usa **HIGH**.
  `SoulboundEnchant.onDeath` conserva Alma Ligada mediante `getItemsToKeep()` y
  retira esos objetos de los drops, respetando `keepInventory`.
- **AxGraves 1.32.2**, `com.artillexstudios.axgraves.listeners.DeathListener`,
  estaba efectivamente configurado en **HIGHEST**, con `store-items: true`.
  Recibe la lista ya vacia por ClearLag: puede guardar XP pero no objetos.

El cambio del 02/12 desde LOW a HIGHEST corrigio el duplicado de Alma Ligada,
pero expuso este conflicto. El ensayo anterior no incluia ClearLag.
El control local confirma que los objetos normales quedan **tirados en el piso**,
fuera de la tumba y del inventario. Para medirlo se mantiene cargado el chunk de
muerte con un ticket: el jugador NMS simulado no envia los tickets de un cliente.
Se observaron las entidades Item de arma, diamantes, casco y antorchas diez ticks
despues. No se garantiza recuperacion de muertes remotas pasadas: esos objetos
pudieron recogerse, desaparecer naturalmente o perderse despues.

## Arreglo y generacion

Desactivar **solo** `death-item-protection.enabled` de ClearLag. AxGraves sigue
en HIGHEST para copiar despues de ExcellentEnchants. Asi los objetos normales
quedan protegidos dentro de la tumba, y Alma Ligada vuelve una sola vez al inventario.
No se modifican JAR, Skript, permisos, mundos ni datos de tumbas existentes.

```text
python datapack-src/tumbas_compat.py --clearlag .local/tumbas-03-12/clearlag-real.yml --graves .local/tumbas-03-12/config-real.yml
```

Requiere PyYAML y Pillow, esta ultima por las dependencias del generador gameplay.
`tumbas_compat.py` conserva los bytes y comentarios del config real de ClearLag,
cambia una sola opcion y verifica que los demas valores YAML sean identicos.
Rechaza publicar un webhook o token de dashboard configurado.
Invoca el modo puntual de `gameplay.py` para regenerar AxGraves sobre el config
real: el resultado es identico al archivo ya instalado y versionado.
No se ejecuta la generacion general de gameplay ni se incluyen sus cambios previos.
Al regenerar traducciones desde respaldos antiguos, aplicar este parche al final.

## Pruebas del conflicto ClearLag

Paper **26.1.2**, muertes y respawns reales de jugadores NMS sin cliente.
`tools/probar_alma_tumba_paper.py` admite plugins adicionales, scripts reales,
config de ClearLag y una segunda config para ensayar `clearlag reload`.
La sonda registra que plugin altera los drops y verifica tambien entidades Item
en el mundo diez ticks despues: una lista de drops vacia no prueba que no haya
objetos tirados por una tarea diferida.

Control inicial con ClearLag real y configuracion original: **8 fallos de 54**,
incluyendo espada, baston, mesa y muerte normal con arma, diamantes, casco y
antorchas. La traza identifica a ClearLag HIGH vaciando los objetos normales.
El control final con chunk cargado y XP reproduce **12 fallos de 66**:
ademas de faltar los objetos en las tumbas, aparecen las entidades Item en el piso;
la XP sigue guardada. Los fallos son deliberados al usar el config defectuoso.
Los controles con Essentials/GriefPrevention/AstralMinasLimite/gameplay
y con AstralDecor/Clases/Nave/Progression/MythicMobs pasaron 44 comprobaciones cada uno.

**Regresion ampliada con el arreglo: 78 comprobaciones, cero fallos.** Incluye
verificacion de XP en las tumbas, todos los objetos normales (arma, diamantes,
casco y mano secundaria), espada/baston Alma Ligada una sola vez en inventario,
mesa con sus tres esmeraldas solo en tumba y party con keepInventory sin tumba.
No aparecen objetos sueltos tras diez ticks. La prueba arranca con la opcion
conflictiva activada, instala el config corregido local y ejecuta `clearlag reload`:
el campo interno queda desactivado sin reiniciar y todas las muertes pasan.

El script de gameplay real carga sus 57 estructuras sin errores. Hubo HTTP 403
en chequeos externos de actualizaciones. AstralDecor aviso que falta la tabla
`astral:item/gancho`, porque este ensayo no instala el datapack de recetas;
el plugin y sus listeners permanecieron activos. No hubo errores de muerte.

Para reproducir el conflicto (termina con error deliberadamente):

```text
python tools/probar_alma_tumba_paper.py --java <java25.exe> --base .local/testsrv --graves .local/alma-tumba-original/AxGraves-1.32.2.jar --papi .local/tumbas-03-12/jars/PlaceholderAPI-2.12.3.jar --axapi-cache .local/alma-tumba-original/axapi-cache --extra-plugin .local/tumbas-03-12/jars/ClearLag-2.0.1.jar --clearlag-config .local/tumbas-03-12/clearlag-real.yml --priorities HIGHEST
```

Para probar el arreglo y su recarga, agregar:

```text
--clearlag-reload-from build/gameplay/ClearLag/config.yml
```

En la regresion ampliada se agregan tambien con `--extra-plugin`: Essentials 2.22.0,
GriefPrevention 16.18.7, AstralMinasLimite 1.0.0, AstralDecor 1.25.7,
AstralClases 1.3.4, AstralNave 1.2.3, AstralProgression 1.8.0,
MythicMobs 5.13.0-aad3f1c9, BetterModel 3.6.0 y Vault 1.7.3-b131.
`--scripts .local/tumbas-03-12/test-scripts` carga el `astral_gameplay.sk` real
descargado. Las dependencias base incluyen AuraSkills 2.4.0, Skript 2.17.1,
PacketEvents 2.14.0, NightCore 2.16.7, AstralMesa 1.6.8 y AstralParty 1.5.1.
Los JAR de Mesa y Party coinciden por SHA256 con los descargados del servidor.
La sonda comprueba nombre, version y estado activo de cada plugin adicional.
No se afirma haber clonado los 66 plugins y toda la configuracion del servidor.

## Instalacion vigente pendiente para Claude

**Subir un solo archivo** tras respaldar el config vigente:

| Archivo local | Destino | SHA256 | Apagado/reinicio |
|---|---|---|---|
| `build/gameplay/ClearLag/config.yml` | `/plugins/ClearLag/config.yml` | `a01ea80185dc68cc0e00390302ae52691a5d5783613d00bb137338bd01e7f89c` | No: `clearlag reload` |

Referencia regenerada sin diferencias, **no hace falta subirla**:
`build/gameplay/AxGraves/config.yml`, destino `/plugins/AxGraves/config.yml`,
SHA256 `53592be0fc5d1a1c486737d045bd2494e9f352f085aec34007b93026bdbc7f27`.
Ya tiene HIGHEST en el servidor. Cambiar esa prioridad requiere reinicio completo;
`axgraves reload` no vuelve a registrar su listener. Esta entrega no la cambia.

1. Si ClearLag cambio desde la descarga, bajar otra copia y regenerar sobre ella;
   actualizar el hash de entrega. No reemplazar otras opciones con un respaldo viejo.
2. Subir el config de ClearLag y ejecutar **`clearlag reload`** desde consola.
   Revisar confirmacion y ausencia de errores. No usar `/reload` ni PlugMan.
3. Probar con objetos desechables: muerte normal en Survival, tumba con todos
   los objetos y XP; espada Alma Ligada una vez en inventario y resto en tumba;
   mesa abierta y mazmorra con party conservan su comportamiento.
   Mirar tambien el piso despues de al menos diez ticks.
4. No modificar `data.json`, reemplazar mundos ni usar Worlds > Upload.
   El arreglo previene el problema futuro; no recupera automaticamente objetos
   de muertes anteriores. No ejecutar limpieza de items durante la comprobacion.

Aviso preparado para publicar solo despues de verificar el arreglo en vivo:
«Se corrigio el error que dejaba objetos fuera de las tumbas al morir.
Alma Ligada sigue conservando tus objetos ligados sin duplicarlos.»

---

# Historico del 02/12/2026 (instalacion sustituida por la entrega anterior)

Se conserva como antecedente del arreglo del duplicado. Esta prueba no incluia
ClearLag y por eso no detecto el conflicto de los objetos fuera de la tumba.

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
