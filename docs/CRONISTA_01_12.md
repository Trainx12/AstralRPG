# Cronista: credito compartido y capitulo 4 — 01/12/2026

Arreglo publico de misiones existentes. No agrega contenido ni cambia el combate.
El servidor principal documentado es Empower; Aternos es una copia. Confirmar el destino con Claude antes de instalar.

| Jefe / objetivo | Antes | Despues |
|---|---|---|
| Cangrejo, cap. 3 / f1 | Survival normal, elite y ancestral; Fosa agregada por Claude | Los mismos; Survival comparte a 48 bloques y Fosa a 40 |
| Chaman, cap. 4 / f2 | Survival y final de Bosque | Tambien eco del Santuario; party cercana |
| Momia, cap. 6 / f3 | Survival y final de Tumba | Tambien eco del Santuario; party cercana |
| Minas, cap. 5 / f4 y diaria mine | Limpieza de la sala final de Minas | Conserva ese requisito y tambien suma boss |
| Yeti, cap. 7 / f5 | Survival y final de Cumbre | Tambien eco del Santuario; party cercana |
| Golem de Forja, cap. 8 / f6 | Survival y final de Forja | Tambien eco del Santuario; party cercana |
| Cazador de jefes / boss | Cinco jefes de historia, sin Minas ni ecos | Tambien Minas, Coloso/Trainx y ecos del Santuario, tres golems de Infinita, Inferno/Empress/Shulking |
| Cap. 4 / aq.face | 15 Caras Voladoras | 15 monstruos hostiles cualquiera; conserva bajas antiguas y exige Chaman |

No hay semanales de boss/mine: son diarias 12 y 11. La recompensa de siete dias es una racha de diarias.
Las seis copias de cada mazmorra usan los mismos mobs/controladores; no requieren YAML por copia.
El evento ancestral usa las variantes ancestrales de Survival. Infinita no invoca los cinco jefes de historia:
sus tres golems suman boss sin inventar fragmentos de otros jefes.
El Coloso del Santuario suma boss, pero no completa cuatro salas de Minas ni cuenta como Cangrejo.
Santuario da un credito por muerte de eco/Trainx; su cierre no suma boss otra vez.
Los finales de Bosque/Tumba/Cumbre/Forja siguen dando credito solo desde el controlador, sin hook doble de muerte.
El radio del Santuario es 150; los otros finales conservan el radio de su sala mas 8.
Los espectadores y la dimension arena siguen excluidos.
Actualmente solo Cangrejo tiene una variante `_elite` separada; los otros cuatro tienen normal y ancestral.
No se agregaron variantes nuevas. La marca contra bajas duplicadas se aplica tambien al recibir dano,
para cubrir mobs ya cargados cuando se recarga MythicMobs.

## Preparacion exacta

Desde `datapack-src/`, con Python y dependencias Pillow/PyYAML:

```text
python build.py
python mobs/mythic.py
python mobs/mazmorra.py
python oceano_fosa.py
python menus.py
python jefes_externos.py
python deploy_cronista.py
```

El ZIP principal local contiene otros trabajos previos y no se publica en este commit.
`build/cronista-01-12/AstralRPG-Cronista-parche.zip` contiene solo 177 funciones/dialogos/avances de misiones.
Es un parche, NO un datapack independiente. No habilitarlo como otro datapack.
Para conservar exactamente la version instalada, descargar el ZIP real y los cinco YAML indicados abajo
a `.local/cronista-servidor/` y ejecutar desde `datapack-src/`:

```text
python deploy_cronista.py --base ../.local/cronista-servidor/AstralRPG-Items.zip --output ../.local/cronista-subir/AstralRPG-Items.zip
python deploy_cronista.py --mythic-base ../.local/cronista-servidor/MythicMobs --mythic-output ../.local/cronista-subir/MythicMobs
```

El segundo comando conserva todos los campos privados, modelos y habilidades de combate de los archivos descargados;
solo cambia eventos de misiones y las marcas que evitan duplicar bajas vanilla/MythicMobs.
No subir `build/mythicmobs/mobs/astral.yml` publico encima de la version privada.
Si se elige una regeneracion privada completa en lugar del parche, usar `build_privado.private_configs(models)`
con el catalogo privado existente, como hace `build_privado.prepare()`. No hace falta reconstruir el pack de texturas.
`player/def` no cambia: no se necesita regenerar `AstralStellarity-Compat.zip`.

## Archivos y destinos

| Archivo local | Destino relativo a la raiz del servidor | Activacion |
|---|---|---|
| `.local/cronista-subir/AstralRPG-Items.zip` | `world/datapacks/AstralRPG-Items.zip` | Instalar durante parada programada; entra con reinicio de las 05:00 |
| `.local/cronista-subir/MythicMobs/mobs/astral.yml` | `plugins/MythicMobs/mobs/astral.yml` | `mm reload`; revisar mobs nuevos y persistentes |
| `.local/cronista-subir/MythicMobs/mobs/mazmorra.yml` | `plugins/MythicMobs/mobs/mazmorra.yml` | `mm reload` (puede quedar identico en la version actual) |
| `.local/cronista-subir/MythicMobs/mobs/santuario.yml` | `plugins/MythicMobs/mobs/santuario.yml` | `mm reload` |
| `.local/cronista-subir/MythicMobs/mobs/correcciones-goblin.yml` | `plugins/MythicMobs/mobs/correcciones-goblin.yml` | `mm reload` |
| `.local/cronista-subir/MythicMobs/mobs/fosa.yml` | `plugins/MythicMobs/mobs/fosa.yml` | `mm reload`; evento de Cangrejo ya instalado segun Claude |
| `build/gameplay/astral_jefes_externos.sk` | `plugins/Skript/scripts/astral_jefes_externos.sk` | `skript reload astral_jefes_externos` |
| `build/menus/DeluxeMenus/gui_menus/misiones.yml` | `plugins/DeluxeMenus/gui_menus/misiones.yml` | `dm reload` |

Coordinar YAML/Skript/menu con la carga del datapack: `event/boss` es nuevo y no existe hasta entonces.
No activar los hooks nuevos antes del reinicio programado. No ejecutar `/reload`, `stop`, reinicio manual
ni `reiniciopendiente`. Nunca sustituir mundos ni usar Worlds > Upload sobre world.
Si Aternos no permite reemplazar el ZIP, dejar ese paso pendiente; no usar APIs privadas ni atajos.

### Fosa y jefes duros

La regeneracion de `fosa.yml` incluye cuatro lineas existentes del sistema de jefes duros del 30/11:
`AST_JEFE_DURO_CHECK` en spawn/load/timer y `AST_JEFE_DASH_astral_cangrejo`.
Son coherentes con el generador comun de jefes, no cambios de pelea de esta tarea.
Ambas skills existen en `build/mythicmobs/skills/astral.yml` y en
`.local/deploy-jefes-30-11/subir/skills_astral.yml`. La captura anterior `live/skills_astral.yml` no las contiene.
Los logs locales muestran una recarga posterior, pero no certifican el contenido remoto actual: Claude debe comprobarlo.
El parche sobre los YAML descargados conserva las skills de combate que YA tenga Fosa y no agrega esas cuatro lineas.
No subir skills/astral.yml publico para resolver esa duda.

## Comprobacion remota pendiente

Revisar consola tras la carga: sin funciones desconocidas, errores de MythicMobs, Skript o DeluxeMenus.
Probar con dos jugadores cercanos: Cangrejo de Fosa con cap. 3 aceptado; Chaman de Bosque/Santuario con cap. 4;
15 hostiles cualesquiera, incluida una Cara Voladora sin doble suma; Minas suma mine y boss una vez;
una copia `_2` o posterior; Inferno/Shulking/Empress al morir (Empress al terminar su animacion).
No se ha instalado ni reiniciado el servidor remoto desde esta tarea.

## Verificaciones locales

- Regenerados build.py, MythicMobs, mazmorras, Fosa, menus y jefes externos.
- Forja/historia: 2 pruebas; mazmorras: 5; copias: 4, aprobadas.
- Pruebas de menus/transiciones del Cronista y entrega aislada: comando
  `python -m unittest test_misiones.MissionMenus test_misiones.AcceptanceTransitions test_misiones.DailySidebar.test_paid_active_and_ready_states_for_all_dailies test_cronista_deploy`.
- Paper 26.1.2 + Skript: seis comprobaciones del arreglo aprobadas (f1, f2, baja vanilla,
  quince sin doble Cara, completar capitulo 4 y credito de Inferno). Script cargado sin errores.
  Prueba local guardada en `.local/cronista-01-12/probar_paper.py`; consola en `paper-check-3/paper.log`.
- Avisos fuera del alcance: `DailySidebar.test_day_format_and_line_budget` falla tambien ejecutando el test
  original de HEAD (exige tiempo jugado en el panel Infinita). El harness de balance externo obtiene
  5,6 de dano en vez de 7 y falla sus dos aserciones asociadas; las seis comprobaciones nuevas pasan.
  El servidor minimo tampoco tiene ExcellentEnchants y avisa sobre modificadores existentes de Tunnel.
- No se certifica combate completo de MythicMobs ni la interfaz con cliente real desde este ensayo.

## Texto para Discord, publicar cuando este en vivo

Corregimos las misiones del Cronista: ahora tambien cuentan los jefes de las mazmorras y los companeros cercanos reciben el avance.
En el capitulo 4 podes derrotar a 15 monstruos hostiles de cualquier tipo, ademas del Chaman. Las bajas que ya tenias se conservan.

No se envio ningun mensaje a Discord: el despliegue sigue pendiente.
