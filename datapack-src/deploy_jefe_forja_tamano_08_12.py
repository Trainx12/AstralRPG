"""Entrega 08/12: tamano sincrono del jefe de la Forja (y todos los hostiles 3D),
AstralTamanos 1.4.0 y vida/tier de ayudantes del Santuario. Sin despliegue remoto."""
import hashlib
import shutil
from pathlib import Path

import yaml
from terceros import ROOT, privado

NAME = 'jefe-forja-tamano-08-12'


def generate():
    from mobs import mythic, mazmorra, capitan_vacio, trainx, tanda3a, tanda3b, santuario_invocaciones
    import cavernas, vacio, oceano_fosa, correcciones_goblin, nave, cazas

    mm = ROOT / 'build/mythicmobs'
    outputs = {}

    def put(sub, name, text):
        path = mm / sub / (name + '.yml')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf8')
        outputs[f'plugins/MythicMobs/{sub}/{name}.yml'] = path

    def dump(data):
        return yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=10000)

    # Skills/mobs con preset_skills/spawn_skills (ahora con model{...;sync=true})
    put('skills', 'astral', mythic.metaskills())
    put('skills', 'mazmorra', mazmorra.skill_yml())
    put('skills', 'trainx', trainx.skills_yaml())
    put('skills', 'tanda3a', '# Generado por mobs/tanda3a.py (mythic.py)\n' + dump(tanda3a.plant_skills()))
    put('skills', 'tanda3b', '# Generado por mobs/tanda3b.py\n' + dump(tanda3b.definitions()[1]))
    put('mobs', 'correcciones-goblin', dump(correcciones_goblin.definitions()[0]))
    put('mobs', 'nave', f'# Generado por nave.py: {nave.NOMBRE} (tier 5).\n' + capitan_vacio.mobs_yaml() + nave.premio_block())
    put('skills', 'nave', capitan_vacio.skills_yaml())
    put('mobs', 'cavernas', cavernas.mythic_yaml())
    put('mobs', 'vacio', vacio.mythic_yaml())
    put('mobs', 'fosa', '# Generado por oceano_fosa.py: jefe de la Fosa del Crustaceo (tier 3).\n' + oceano_fosa.boss_block() + oceano_fosa.premio_block())

    # Ayudantes del Santuario (vida y tier real) + SAN_MODELO_* con sync=true
    san_mobs, san_skills = santuario_invocaciones.definitions()
    put('mobs', 'santuario_invocaciones', yaml.safe_dump(san_mobs, allow_unicode=True, sort_keys=False))
    put('skills', 'santuario_invocaciones', yaml.safe_dump(san_skills, allow_unicode=True, sort_keys=False))

    # Jefes de caza E4 (privado): escala final sincronica desde el spawn (sin tocar JAR ni menus E4)
    cazas_yml = ROOT / 'build/cazas/cazas.yml'
    cazas_yml.parent.mkdir(parents=True, exist_ok=True)
    cazas_yml.write_text(cazas.mythic(cazas.config()), encoding='utf8')

    # Base privada de build_privado: conservar NPC y todas las skills ajenas (igual que 02/12).
    base = privado() / 'build/mythicmobs'
    skills = yaml.safe_load((base / 'skills/astral.yml').read_text(encoding='utf8'))
    public = yaml.safe_load((mm / 'skills/astral.yml').read_text(encoding='utf8'))
    private_ids = ('astral_goblin', 'astral_abejorro', 'astral_abejorro_elite')
    for key, value in public.items():
        if key.startswith('AST_MODEL_') and key.removeprefix('AST_MODEL_') not in private_ids:
            skills[key] = value
    from mobs import tamanos
    old = tamanos.ROOT
    try:
        tamanos.ROOT = privado()
        tamanos.bounds.cache_clear()
        for mid, entity, s in [('astral_goblin', 'ZOMBIE', 1), ('astral_abejorro', 'VEX', 1), ('astral_abejorro_elite', 'VEX', 1.35)]:
            rows = skills['AST_MODEL_' + mid]['Skills']
            rest = [v for v in rows if not v.startswith('model{') and 'minecraft:scale base set' not in v and 'minecraft:step_height base set' not in v]
            skills['AST_MODEL_' + mid]['Skills'] = tamanos.preset_skills(mid.removesuffix('_elite'), s, entity) + rest
    finally:
        tamanos.ROOT = old
        tamanos.bounds.cache_clear()

    dest = privado() / 'build/entregas' / NAME
    (dest / 'skills').mkdir(parents=True, exist_ok=True)
    (dest / 'mobs').mkdir(parents=True, exist_ok=True)
    (dest / 'skills/astral.yml').write_text(dump(skills), encoding='utf8')
    shutil.copy2(base / 'mobs/astral.yml', dest / 'mobs/astral.yml')
    outputs['plugins/MythicMobs/skills/astral.yml'] = dest / 'skills/astral.yml'

    jar = ROOT / 'build/tamanos/AstralTamanos.jar'
    log = ROOT / '.local/jefe-forja-probe/paper.log'

    rows = [
        '# Jefe de la Forja (tamano sincrono) y ayudantes del Santuario (vida/tier) — 08/12/2026',
        '',
        'Entrega generada por `datapack-src/deploy_jefe_forja_tamano_08_12.py`. **Sin despliegue remoto.**',
        'Confirmar instancia: Empower (`103.106.58.173:7004`) como principal y Aternos como copia. Claude continua esa parte.',
        '',
        '## Causa raiz',
        '',
        '### 1. Jefe de la Forja (y resto de hostiles 3D) chico para jugadores presentes al spawn',
        '- En MythicMobs 5.13.0, los disparadores `~onSpawn` y `~onLoad` ejecutan las metaskills (`AST_MODEL_*`, `MINA_MODELO_*`, `NAVE_CAP_MODELO`, `TRAINX_MODELO`, `spawn_skills`) en un hilo asincrono (`lumine-scheduler-*`).',
        '- `command{c="... attribute <caster.uuid> minecraft:scale base set 5.876446"}` es `SYNC_ONLY` (se encola al hilo principal), mientras que `model{m=astral_golem_forja;s=0.869664}` de BetterModel 3.6.0 declara `setAsyncSafe(true)` (`ThreadSafetyLevel.EITHER`) y se ejecutaba de inmediato en el hilo asincrono.',
        '- En carrera (especialmente bajo carga en 1 nucleo), `model{...;s=0.869664}` creaba el `EntityTracker` mientras `minecraft:scale` seguia en `1.0`. Quien ya estaba en la sala (Matute_85) recibia el primer frame con escala `0.87` (~6 veces mas chico), mientras quien llegaba despues (ByTrainx) recibia el spawn con `scale=5.876446` (`total=5.11`, tamano normal).',
        '- Ademas, `AstralTamanos` 1.3.0 tenia dos fallas en su red de seguridad: (a) en `CreateEntityTrackerEvent` no capturaba la escala inicial antes de saltar al hilo principal, por lo que no detectaba cambios ocurridos entre tick 0 y tick 1; (b) `volverAMandar()` llamaba `t.hide(pp)`/`t.show(pp)`, que en BetterModel 3.6.0 solo reenvia `ModelDisplay.sendEntityData` sin recalcular `BoneStateHandler` ni reenviar `DisplayTransformer.sendTransformation`.',
        '- Ademas, tres de los cuatro jefes de caza E4 (`astral_rey_colmena`, `astral_senor_brasas`, `astral_coloso_vacio` en `build/cazas/cazas.yml`) nacian con `model{...;s=1.0}` sin `preset_skills`, por lo que `AstralTamanos` les cambiaba la escala a los 3 s.',
        '',
        '**Correccion aplicada:**',
        '1. `datapack-src/mobs/tamanos.py` (`preset_skills` y `spawn_skills`), `santuario_dificultad.py` (`SAN_MODELO_*`) y `cazas.py` agregan `sync=true` tanto a `command{...}` (escala y `step_height`) como a `model{...}`. En metaskills (`AST_MODEL_*`, `MINA_MODELO_*`, `NAVE_CAP_MODELO`, `TRAINX_MODELO`), MythicMobs encola todo en orden FIFO al hilo principal. En lineas directas `~onSpawn`/`~onLoad` (`spawn_skills`: `correcciones-goblin`, `nave` ojo, `cavernas`, `vacio`, `fosa`, `cazas`), `model{...;delay=1;sync=true}` corre 1 tick despues en el hilo principal, garantizando que `minecraft:scale` ya se aplico antes de crear el `EntityTracker`.',
        '2. `AstralTamanos` **1.4.0** (`datapack-src/runtime/AstralTamanos.java`): captura `t.scaler().scale(t)` en el instante de `CreateEntityTrackerEvent`, marca `updateCurrent=true` en todos los huesos (global y por jugador) cuando detecta un cambio real de escala, y tras 2 ticks hace `registry.remove(pp)` + `registry.spawn(pp)` (paquetes reales de borrado y reaparicion con la transformacion recalculada) para todos los espectadores.',
        '',
        '### 2. Ayudantes de los jefes del Santuario sin `[T#] Nombre ♥ vida`',
        '- `astral_santuario_add_{guardian,momia,arquero,rescoldo,nigromante}` (`datapack-src/mobs/santuario_invocaciones.py`) ponen `astral.seen` y `astral.mt5` en `~onSpawn` para que `mob/roll` no les multiplique otra vez la vida, pero nunca llamaban a `astral:mob/nombre` ni recibian `astral.hpname`.',
        '- Se agregaron las metaskills `SAN_ADD_NOMBRE` (`sync=true` en `~onSpawn`, que pone `#mt` en `5` o `10` segun `<copia> astral.renmaz matches 1` de la copia del Santuario actual y ejecuta `astral:mob/nombre`) y `SAN_ADD_VIDA` (`~onDamaged` con `Cooldown: 0.25` y `delay 1`, que refresca `astral:mob/vida` al pegarles, sumado al pulso de 1 s de `loop/t20` y al cartel flotante `❤` de `astral_gameplay.sk`).',
        '- No se modifico su vida (`VIDA_REF[5] * 0.6/0.8`) ni su dano (`Damage: 3`, tag `astral.mt5`).',
        '',
        '## Revision de otros mobs con `astral.seen`',
        '- **Minis del Invocador (`astral_*_mini` en `mobs/mythic.py`):** OK — llaman `astral:mob/mini` -> `astral:mob/nombre` y muestran `[T#] Mini ... ❤ vida` (verificado en Paper).',
        '- **Adds de mazmorras (`tanda2`, `tanda3a` Planta, `tanda3b` Esqueletos, `correcciones-goblin` Golems e Infinita):** OK — pasan por `astral:mob/roll` o `astral:inf/apply/tN` -> `astral:mob/nombre`.',
        '- **Invocaciones de la clase Invocador (`AstralClases`):** aliados con cartel `TextDisplay` propio (dueno + vida + tiempo); intencionalmente sin `[T#]` de enemigo.',
        '- **Hallazgos informados fuera de esta tanda (no modificados por cambios previos ajenos / expansion privada):**',
        '  - `astral_nave_ojo` y `astral_nave_timonel` (`mobs/capitan_vacio.py` / `mobs/nave.yml`): ponen `astral.seen` + `astral.mt5` sin `astral:mob/nombre` (archivo con cambios previos del dueno; no se mezclo).',
        '  - `astral_arana`, `astral_arana_elite`, `astral_cara`, `astral_cara_elite` (`mobs/mythic.py` / `mobs/astral.yml` privado): `AST_MODEL_*` pone `astral.seen` y faltan las llamadas a `mob/roll`/`mob/mini` que se agregaron el 01/12 para `abejorro` y `espantapajaros` (`mobs/astral.yml` remoto es privado).',
        '  - Criaturas de Pesca E5 (`AstralPesca.java` pone `astral.seen` sin `astral:mob/nombre`) y jefes de Caza E4 (`cazas.yml` privado, sin `astral.seen` pero con BossBar propia): pertenecen a la expansion privada en curso; solo se corrigio la escala en `build/cazas/cazas.yml`.',
        '',
        '## Archivos publicos a subir (solo YAML: `mm reload`, sin reiniciar)',
        '',
        '| Archivo local | Destino del servidor | SHA-256 |',
        '|---|---|---|',
    ]
    for server, local in outputs.items():
        rows.append(f'| `{local.relative_to(ROOT).as_posix()}` | `{server}` | `{hashlib.sha256(local.read_bytes()).hexdigest()}` |')

    rows += [
        '',
        '## Archivo privado E4 (solo si E4 ya esta instalado en pruebas; `mm reload`)',
        '',
        '| Archivo local | Destino del servidor | SHA-256 |',
        '|---|---|---|',
        f'| `build/cazas/cazas.yml` | `plugins/MythicMobs/mobs/cazas.yml` | `{hashlib.sha256(cazas_yml.read_bytes()).hexdigest()}` |',
        '',
        '## Plugin de respaldo (requiere reinicio diario; `mm reload` NO carga JARs)',
        '',
        '| Archivo local | Destino del servidor | SHA-256 |',
        '|---|---|---|',
        f'| `build/tamanos/AstralTamanos.jar` (v1.4.0) | `plugins/update/AstralTamanos.jar` | `{hashlib.sha256(jar.read_bytes()).hexdigest()}` |',
        '',
        '## Comandos de recarga y aplicacion',
        '',
        '1. **Con solo los YAML (arregla ambos bugs publicos en vivo sin reiniciar):**',
        '   - Respaldar los destinos existentes. Conservar la capitalizacion `mobs`/`skills` (o `Mobs`/`Skills`) que usa el servidor; no crear carpetas duplicadas.',
        '   - Usar **el `skills/astral.yml` privado** de la tabla (`.local/terceros/AstralRPG-privado/build/entregas/jefe-forja-tamano-08-12/skills/astral.yml`), NO el publico. No reemplazar `mobs/astral.yml`.',
        '   - Esperar salas vacias y ejecutar en consola: `mm reload` (no hace falta `skript reload` ni reiniciar).',
        '   - Revisar consola: sin errores de YAML, modelos, skills o atributos.',
        '   - Comprobar con `tamanos` antes y 6 s despues de spawnear el jefe de la Forja (`ajustados` no debe subir), y comprobar con dos clientes en la sala desde el spawn.',
        '   - Comprobar en el Santuario que los "Eco del Santuario: ..." muestren `[T5] Eco del Santuario: ... ❤ vida` (o `[T10]` en copia renacida) y actualicen su vida al pegarles.',
        '2. **Plugin `AstralTamanos.jar` 1.4.0 (respaldo si alguna entidad cambia de escala despues del spawn):**',
        '   - Subir a `plugins/update/AstralTamanos.jar` (no borrar el actual mientras corre; entra en el reinicio diario de las 05:00).',
        '   - No apagar ni reiniciar por cuenta propia (regla vigente). No cambiar mundos, datapacks, modelos ni resource pack. Nunca `Worlds > Upload` en `world`.',
        '3. **Aviso en Discord (pendiente hasta que quede en vivo):**',
        '   - Preparar anuncio simple para jugadores cuando Claude lo suba: arreglo del tamano del jefe de la Forja (y otros jefes) para todos los jugadores del grupo, y barra de vida/tier visible en los ayudantes del Santuario.',
        '',
        '## Verificaciones',
        '',
        '- Regenerar: `python datapack-src/deploy_jefe_forja_tamano_08_12.py`.',
        '- Unit tests: `python -m unittest test_jefes_tamano_final test_santuario_invocaciones test_santuario_dificultad test_esqueletos_tamano test_tanda3a.Tanda3aTests.test_guardian_keeps_health_phases_and_four_companions` (desde `datapack-src/`).',
        '- Paper aislado (dos clientes simulados + 19 jefes/mobs + rescale dinamico + ayudantes del Santuario T5/T10 + mini golem): `python tools/probar_jefe_forja_tamano_paper.py --java .local/jdk25-win/jdk-25.0.5.1+2/bin/java.exe`.',
    ]
    if log.exists():
        txt = log.read_text(encoding='utf8', errors='replace')
        for line in txt.splitlines():
            if 'FORJA_PROBE RESULT ' in line:
                rows += ['', f'Resultado Paper local registrado: `{line.strip()}` (log privado `.local/jefe-forja-probe/paper.log`). No certifica render de clientes reales ni consola remota.']
                break
    rows.append('')
    (ROOT / 'build/deploy' / f'{NAME}.md').write_text('\n'.join(rows), encoding='utf8')
    return outputs


if __name__ == '__main__':
    generate()
