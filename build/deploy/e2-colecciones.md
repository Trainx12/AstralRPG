# E2 — Colecciones y Bestiario (07/12/2026)

Preparado, privado por defecto. Sin despliegue remoto ni publicación en R2.

| Archivo local | Destino | SHA-256 |
|---|---|---|
| build/colecciones/AstralColecciones.jar | plugins/AstralColecciones.jar | `74b9a53c61bb7a8b6bc3a1b32096c3b9661fbe9db21f1376ffcc0f2b4722f1d2` |
| build/colecciones/principal.yml | plugins/DeluxeMenus/gui_menus/principal.yml | `cd2b8ce014671c0f251f3211f5639ce689299908fb36614e2e958238d05b1d5d` |
| build/colecciones/guia_astral.yml | plugins/DeluxeMenus/gui_menus/guia_astral.yml | `da436ef8a47f6a756ff2df93f6f0caf6679481cc5dd63ef57d7b51f390d2ea3a` |
| build/colecciones/astral_rankings.sk | plugins/Skript/scripts/astral_rankings.sk | `bc41c1aab2b233ee49902c841a2ea1c17659d530aa68dcc261e4e9db60138434` |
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
