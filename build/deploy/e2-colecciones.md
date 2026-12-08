# E2 — Colecciones y Bestiario (07/12/2026)

Preparado, privado por defecto. Sin despliegue remoto ni publicación en R2.

| Archivo local | Destino | SHA-256 |
|---|---|---|
| build/colecciones/AstralColecciones.jar | plugins/AstralColecciones.jar | `1b87f794d0be445dec24d8a5c39b8f0a2f47f92e081737295331c977026ef909` |
| build/colecciones/principal.yml | plugins/DeluxeMenus/gui_menus/principal.yml | `00a797be227e82bcbe85fb3977ea54210231482bf8a4fb0ce7eb228d1c330c48` |
| build/colecciones/guia_astral.yml | plugins/DeluxeMenus/gui_menus/guia_astral.yml | `41b44c69088b35adac89befb6e4dffb5757a3ec5167b9a9514c3c02cc5888985` |
| build/colecciones/astral_rankings.sk | plugins/Skript/scripts/astral_rankings.sk | `533ef984f5024c0767af2f53d23394746e5e0b6702889b7686246af2f29dc2a3` |
| build/colecciones/astral_colecciones.sk | plugins/Skript/scripts/astral_colecciones.sk | `ba50f375506263c5e7edb368b294ddc80cf833b3fd0f165bac30de06d7fd6de7` |

El JAR incluye catálogo/config inicial. No instalar `catalogo.yml` como config sobre un estado existente:
conservar `plugins/AstralColecciones/config.yml` y `players/`. Requiere Java 25, Paper 26.1.2,
Vault con proveedor de economía, Skript, DeluxeMenus, LuckPerms y MythicMobs para sus integraciones.
Conservar los accesos y componentes de E1 existentes.

## Pack y condición previa

`build/colecciones/pack-delta.zip` es un delta propio: **no es un pack instalable**.
No se pudo verificar el SHA-1 remoto desde este proceso. Claude debe leer `resource-pack-sha1`
desde el panel y obtener el FINAL correspondiente, antes de armar el nuevo FINAL:

```text
python datapack-src/colecciones.py --jdk <bin-java25> --base-final <FINAL-instalado.zip> --base-sha1 <SHA1-del-panel>
```

El generador exige que el hash coincida, conserva cada entrada previa fuera del delta, y escribe:
`.local/terceros/AstralRPG-privado/build/entregas/e2-colecciones/AstralRPG-Textures-FINAL.zip`.
Los hashes de base y FINAL quedan en `build/colecciones/pack-base.json` (solo cuando se arma).
Claude sube ese FINAL a R2 según el procedimiento vigente, verifica su descarga pública y recién
entonces actualiza `resource-pack-sha1` al SHA-1 FINAL. No usar el ZIP público como base.

## Instalación pendiente

Confirmar desde el navegador el servidor principal (la documentación actual indica Empower; Aternos es copia).
En Aternos, si no admite instalar el JAR propio, informar ese bloqueo; no usar APIs privadas.
Respaldar solamente los destinos de la tabla y los datos E2 si ya existen. No sustituir mundos.
Nunca usar Worlds > Upload en world. No subir fixtures, logs ni plugins de prueba.

Instalar los cinco archivos y el FINAL coordinando **apagado y reinicio completo** con el dueño,
en el reinicio diario o cuando lo autorice. No usar PlugMan ni `/reload` para el JAR nuevo.
Tras arrancar: revisar consola, `plugins`, `version AstralColecciones`, `colecciones publico no`.
Los YAML/Skript solos admiten `dm reload`, `skript reload astral_rankings` y
`skript reload astral_colecciones`; para la primera instalación usar reinicio completo.

Mantener `/colecciones publico no`. No abrir al público ni anunciar en Discord.
No requiere datapack de juego nuevo, cambios de tier ni reemplazar mapas.

## Probar en /sala

- `/modo admin`, `/sala`, `/colecciones`, `/bestiario`: marco, tarjetas, barras, premios y paginación.
- `/menu`: Shift + clic izquierdo sobre Guía; clic normal y derecho E1 siguen funcionando.
- Guía: Shift + clic izquierdo en la primera tarjeta abre E2; las recetas siguen abriendo normalmente.
- Verificar con otra cuenta sin acceso, incluso OP: no hay menú, premios ni bonus mientras sea privado.
- Comparar menas/drops/bajas históricos; salir y entrar: el total no aumenta por reconectar.
- Romper en Minas/Bosque: colección general aumenta por el ranking exactamente una vez.
- Matar vanilla, criatura Mythic, jefe ancestral y jefe externo: cada ID separado, sin anuncios globales.
- Golpe recibido con Defensa y bestiario: ratio Hypixel; volver a probar con el conjunto remoto de plugins.
- Al máximo, `/titulos` y `/trofeos` muestran enlace para equipar el título; `/titulo quitar` lo retira.
- Vault: reclamar plata abriendo colección y reconectar; no vuelve a cobrar el mismo nivel.

Detalle de fórmulas, API y límites: `docs/COLECCIONES.md`. Ensayo local: `build/colecciones/pruebas.json`.
La prueba local no sustituye el render del cliente ni la revisión del conjunto remoto en /sala.
