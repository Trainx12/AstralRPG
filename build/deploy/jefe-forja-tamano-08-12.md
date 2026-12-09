# Jefe de la Forja (tamano sincrono) y ayudantes del Santuario (vida/tier) — 08/12/2026

Entrega generada por `datapack-src/deploy_jefe_forja_tamano_08_12.py`. **Sin despliegue remoto.**
Confirmar instancia: Empower (`103.106.58.173:7004`) como principal y Aternos como copia. Claude continua esa parte.

## Causa raiz

### 1. Jefe de la Forja (y resto de hostiles 3D) chico para jugadores presentes al spawn
- En MythicMobs 5.13.0, los disparadores `~onSpawn` y `~onLoad` ejecutan las metaskills (`AST_MODEL_*`, `MINA_MODELO_*`, `NAVE_CAP_MODELO`, `TRAINX_MODELO`, `spawn_skills`) en un hilo asincrono (`lumine-scheduler-*`).
- `command{c="... attribute <caster.uuid> minecraft:scale base set 5.876446"}` es `SYNC_ONLY` (se encola al hilo principal), mientras que `model{m=astral_golem_forja;s=0.869664}` de BetterModel 3.6.0 declara `setAsyncSafe(true)` (`ThreadSafetyLevel.EITHER`) y se ejecutaba de inmediato en el hilo asincrono.
- En carrera (especialmente bajo carga en 1 nucleo), `model{...;s=0.869664}` creaba el `EntityTracker` mientras `minecraft:scale` seguia en `1.0`. Quien ya estaba en la sala (Matute_85) recibia el primer frame con escala `0.87` (~6 veces mas chico), mientras quien llegaba despues (ByTrainx) recibia el spawn con `scale=5.876446` (`total=5.11`, tamano normal).
- Ademas, `AstralTamanos` 1.3.0 tenia dos fallas en su red de seguridad: (a) en `CreateEntityTrackerEvent` no capturaba la escala inicial antes de saltar al hilo principal, por lo que no detectaba cambios ocurridos entre tick 0 y tick 1; (b) `volverAMandar()` llamaba `t.hide(pp)`/`t.show(pp)`, que en BetterModel 3.6.0 solo reenvia `ModelDisplay.sendEntityData` sin recalcular `BoneStateHandler` ni reenviar `DisplayTransformer.sendTransformation`.
- Ademas, tres de los cuatro jefes de caza E4 (`astral_rey_colmena`, `astral_senor_brasas`, `astral_coloso_vacio` en `build/cazas/cazas.yml`) nacian con `model{...;s=1.0}` sin `preset_skills`, por lo que `AstralTamanos` les cambiaba la escala a los 3 s.

**Correccion aplicada:**
1. `datapack-src/mobs/tamanos.py` (`preset_skills` y `spawn_skills`), `santuario_dificultad.py` (`SAN_MODELO_*`) y `cazas.py` agregan `sync=true` tanto a `command{...}` (escala y `step_height`) como a `model{...}`. En metaskills (`AST_MODEL_*`, `MINA_MODELO_*`, `NAVE_CAP_MODELO`, `TRAINX_MODELO`), MythicMobs encola todo en orden FIFO al hilo principal. En lineas directas `~onSpawn`/`~onLoad` (`spawn_skills`: `correcciones-goblin`, `nave` ojo, `cavernas`, `vacio`, `fosa`, `cazas`), `model{...;delay=1;sync=true}` corre 1 tick despues en el hilo principal, garantizando que `minecraft:scale` ya se aplico antes de crear el `EntityTracker`.
2. `AstralTamanos` **1.4.0** (`datapack-src/runtime/AstralTamanos.java`): captura `t.scaler().scale(t)` en el instante de `CreateEntityTrackerEvent`, marca `updateCurrent=true` en todos los huesos (global y por jugador) cuando detecta un cambio real de escala, y tras 2 ticks hace `registry.remove(pp)` + `registry.spawn(pp)` (paquetes reales de borrado y reaparicion con la transformacion recalculada) para todos los espectadores.

### 2. Ayudantes de los jefes del Santuario sin `[T#] Nombre ♥ vida`
- `astral_santuario_add_{guardian,momia,arquero,rescoldo,nigromante}` (`datapack-src/mobs/santuario_invocaciones.py`) ponen `astral.seen` y `astral.mt5` en `~onSpawn` para que `mob/roll` no les multiplique otra vez la vida, pero nunca llamaban a `astral:mob/nombre` ni recibian `astral.hpname`.
- Se agregaron las metaskills `SAN_ADD_NOMBRE` (`sync=true` en `~onSpawn`, que pone `#mt` en `5` o `10` segun `<copia> astral.renmaz matches 1` de la copia del Santuario actual y ejecuta `astral:mob/nombre`) y `SAN_ADD_VIDA` (`~onDamaged` con `Cooldown: 0.25` y `delay 1`, que refresca `astral:mob/vida` al pegarles, sumado al pulso de 1 s de `loop/t20` y al cartel flotante `❤` de `astral_gameplay.sk`).
- No se modifico su vida (`VIDA_REF[5] * 0.6/0.8`) ni su dano (`Damage: 3`, tag `astral.mt5`).

## Revision de otros mobs con `astral.seen`
- **Minis del Invocador (`astral_*_mini` en `mobs/mythic.py`):** OK — llaman `astral:mob/mini` -> `astral:mob/nombre` y muestran `[T#] Mini ... ❤ vida` (verificado en Paper).
- **Adds de mazmorras (`tanda2`, `tanda3a` Planta, `tanda3b` Esqueletos, `correcciones-goblin` Golems e Infinita):** OK — pasan por `astral:mob/roll` o `astral:inf/apply/tN` -> `astral:mob/nombre`.
- **Invocaciones de la clase Invocador (`AstralClases`):** aliados con cartel `TextDisplay` propio (dueno + vida + tiempo); intencionalmente sin `[T#]` de enemigo.
- **Hallazgos informados fuera de esta tanda (no modificados por cambios previos ajenos / expansion privada):**
  - `astral_nave_ojo` y `astral_nave_timonel` (`mobs/capitan_vacio.py` / `mobs/nave.yml`): ponen `astral.seen` + `astral.mt5` sin `astral:mob/nombre` (archivo con cambios previos del dueno; no se mezclo).
  - `astral_arana`, `astral_arana_elite`, `astral_cara`, `astral_cara_elite` (`mobs/mythic.py` / `mobs/astral.yml` privado): `AST_MODEL_*` pone `astral.seen` y faltan las llamadas a `mob/roll`/`mob/mini` que se agregaron el 01/12 para `abejorro` y `espantapajaros` (`mobs/astral.yml` remoto es privado).
  - Criaturas de Pesca E5 (`AstralPesca.java` pone `astral.seen` sin `astral:mob/nombre`) y jefes de Caza E4 (`cazas.yml` privado, sin `astral.seen` pero con BossBar propia): pertenecen a la expansion privada en curso; solo se corrigio la escala en `build/cazas/cazas.yml`.

## Archivos publicos a subir (solo YAML: `mm reload`, sin reiniciar)

| Archivo local | Destino del servidor | SHA-256 |
|---|---|---|
| `.local/terceros/AstralRPG-privado/build/entregas/jefe-forja-tamano-08-12/skills/astral.yml` | `plugins/MythicMobs/skills/astral.yml` | `7151db96d50e5578b437acc008ea9fbf64f452260a9de9a7ab93b5da5ed4bb0b` |
| `build/mythicmobs/skills/mazmorra.yml` | `plugins/MythicMobs/skills/mazmorra.yml` | `fbe003c5ea04b6abaafa4cdae2e4560a90206ff57de3f341c7d0de255493c71a` |
| `build/mythicmobs/skills/trainx.yml` | `plugins/MythicMobs/skills/trainx.yml` | `3eb3e344041183862d14cb68173917874f2bbff060b5b5af9a20ff71d84f1417` |
| `build/mythicmobs/skills/tanda3a.yml` | `plugins/MythicMobs/skills/tanda3a.yml` | `e8fd44a1c5545a73f0259587c9b6222f49fade1b24be3bc88928274a61fe2187` |
| `build/mythicmobs/skills/tanda3b.yml` | `plugins/MythicMobs/skills/tanda3b.yml` | `69f1b483a8d971411750029fc2097c9d5a57c6baaf8458ef0757ab875cf2a497` |
| `build/mythicmobs/mobs/correcciones-goblin.yml` | `plugins/MythicMobs/mobs/correcciones-goblin.yml` | `fb8ae2c221ff83d6e0ed8f73a9d04794a380be5265a9bd658de4a1a616054200` |
| `build/mythicmobs/mobs/nave.yml` | `plugins/MythicMobs/mobs/nave.yml` | `fab4ccc2eae54fc09e4dc43dec8934a32e41ee41f15abd166d5ed442d76659dd` |
| `build/mythicmobs/skills/nave.yml` | `plugins/MythicMobs/skills/nave.yml` | `0cbe98c5d1eed3cf538d48fcbb4bc31eb4b37e70fe34c1b48271ffed47402dc9` |
| `build/mythicmobs/mobs/cavernas.yml` | `plugins/MythicMobs/mobs/cavernas.yml` | `7a763b96817cf15587f9431970e20e6e547b733334f9c772e2703aa97f5a4f2c` |
| `build/mythicmobs/mobs/vacio.yml` | `plugins/MythicMobs/mobs/vacio.yml` | `530f268eaa210fdb9277eccb162792d8583355c78228fc99e2d52ad58730da91` |
| `build/mythicmobs/mobs/fosa.yml` | `plugins/MythicMobs/mobs/fosa.yml` | `1af809fac415bd4abb8f9a6fdd3c72a0336edb0a623050855499ce8c93c5154b` |
| `build/mythicmobs/mobs/santuario_invocaciones.yml` | `plugins/MythicMobs/mobs/santuario_invocaciones.yml` | `17109cfd9fddfb433cb0216002d00c736a1fa3ee664899bafe0dac8eb4dfa382` |
| `build/mythicmobs/skills/santuario_invocaciones.yml` | `plugins/MythicMobs/skills/santuario_invocaciones.yml` | `362eb8a988c764154fcdaa9c67387f69a143705f4ad2d4d07efb74f20f645a19` |

## Archivo privado E4 (solo si E4 ya esta instalado en pruebas; `mm reload`)

| Archivo local | Destino del servidor | SHA-256 |
|---|---|---|
| `build/cazas/cazas.yml` | `plugins/MythicMobs/mobs/cazas.yml` | `d22bf0b6a47b65f39551046883e8f3bafb25dda71a915fbcefb9585e72bd1a62` |

## Plugin de respaldo (requiere reinicio diario; `mm reload` NO carga JARs)

| Archivo local | Destino del servidor | SHA-256 |
|---|---|---|
| `build/tamanos/AstralTamanos.jar` (v1.4.0) | `plugins/update/AstralTamanos.jar` | `0875cacd52367ded6e160a00f41be300413b2037d7b6a97ea2ef8a5a7f4e4815` |

## Comandos de recarga y aplicacion

1. **Con solo los YAML (arregla ambos bugs publicos en vivo sin reiniciar):**
   - Respaldar los destinos existentes. Conservar la capitalizacion `mobs`/`skills` (o `Mobs`/`Skills`) que usa el servidor; no crear carpetas duplicadas.
   - Usar **el `skills/astral.yml` privado** de la tabla (`.local/terceros/AstralRPG-privado/build/entregas/jefe-forja-tamano-08-12/skills/astral.yml`), NO el publico. No reemplazar `mobs/astral.yml`.
   - Esperar salas vacias y ejecutar en consola: `mm reload` (no hace falta `skript reload` ni reiniciar).
   - Revisar consola: sin errores de YAML, modelos, skills o atributos.
   - Comprobar con `tamanos` antes y 6 s despues de spawnear el jefe de la Forja (`ajustados` no debe subir), y comprobar con dos clientes en la sala desde el spawn.
   - Comprobar en el Santuario que los "Eco del Santuario: ..." muestren `[T5] Eco del Santuario: ... ❤ vida` (o `[T10]` en copia renacida) y actualicen su vida al pegarles.
2. **Plugin `AstralTamanos.jar` 1.4.0 (respaldo si alguna entidad cambia de escala despues del spawn):**
   - Subir a `plugins/update/AstralTamanos.jar` (no borrar el actual mientras corre; entra en el reinicio diario de las 05:00).
   - No apagar ni reiniciar por cuenta propia (regla vigente). No cambiar mundos, datapacks, modelos ni resource pack. Nunca `Worlds > Upload` en `world`.
3. **Aviso en Discord (pendiente hasta que quede en vivo):**
   - Preparar anuncio simple para jugadores cuando Claude lo suba: arreglo del tamano del jefe de la Forja (y otros jefes) para todos los jugadores del grupo, y barra de vida/tier visible en los ayudantes del Santuario.

## Verificaciones

- Regenerar: `python datapack-src/deploy_jefe_forja_tamano_08_12.py`.
- Unit tests: `python -m unittest test_jefes_tamano_final test_santuario_invocaciones test_santuario_dificultad test_esqueletos_tamano test_tanda3a.Tanda3aTests.test_guardian_keeps_health_phases_and_four_companions` (desde `datapack-src/`).
- Paper aislado (dos clientes simulados + 19 jefes/mobs + rescale dinamico + ayudantes del Santuario T5/T10 + mini golem): `python tools/probar_jefe_forja_tamano_paper.py --java .local/jdk25-win/jdk-25.0.5.1+2/bin/java.exe`.

Resultado Paper local registrado: `[22:59:19 INFO]: [JefeForjaProbe] FORJA_PROBE RESULT checks=145 failures=0` (log privado `.local/jefe-forja-probe/paper.log`). No certifica render de clientes reales ni consola remota.
