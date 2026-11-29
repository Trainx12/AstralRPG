# Nave: Nucleo y Alas del Vacio (28/11/2026)

Preparado localmente. NO instalado, NO subido a R2, NO anunciado en Discord.
Privado por defecto: solo ByTrainx recibe el material y puede planear/impulsarse
con estas alas. `/navepremios publico` (OP) abre botin y uso; `/navepremios privado`
lo cierra. Estado persistente `{navepremios.publico}`; ausencia = privado.
Receta reservada, desactivada y fuera de la Guia incluso en modo publico.

## Archivos exactos

| Local | Destino | SHA-256 |
| --- | --- | --- |
| `build/navepremios/AstralRPG-NavePremios.zip` | `world/datapacks/AstralRPG-NavePremios.zip` | `495d296625a198da6948c0f875965517c57f08e21aca2be44cfdb2185c86be07` |
| `build/navepremios/astral_navepremios.sk` | `plugins/Skript/scripts/astral_navepremios.sk` | `f440686807cd12fb52bfdfae2e97c6ed34edd6f6cdf5c1a246ef4be19cd42f8d` |
| `build/navepremios/astral_puntaje.sk` (generar desde copia remota) | `plugins/Skript/scripts/astral_puntaje.sk` | Calcular despues del parche |
| `.local/terceros/AstralRPG-privado/build/entregas/nave-premios-28-11/AstralRPG-Textures.zip` | FINAL privado para R2, conservar URL fija | SHA-1 abajo |

FINAL nuevo SHA-1: `07c430331d9b1a8923b6218d9cb5dece7e461757`. Base autorizada `gacha-nucleo-28-11`,
SHA-1 `1c8ff48f58255b20cf5954351248c320250d00c8`. Conserva cada entrada previa y agrega SOLO ocho archivos
de `nucleo_vacio` y `alas_vacio` (items, modelos, PNG y equipment/wings).
Arte PIL original provisional; revision visual con cliente y arte final pendientes.
No publicar FINAL ni `.local` en GitHub. Si hay otro FINAL posterior, revisar
la base con Claude antes de instalar para no perder cambios posteriores.

## Parche seguro del cofre

Descargar `plugins/Skript/scripts/astral_puntaje.sk` vigente y ejecutar:
`python datapack-src/deploy_navepremios.py --server-script COPIA_REMOTA.sk`.
Revisar diff: solo el bloque `# navepremios: inicio/fin`, antes de `pz_cofre`,
despues de validar y consumir la victoria pendiente. Repetir es idempotente;
copias ambiguas o sin validacion se rechazan. Conservar variables de Skript.
No subir `build/mazmorras` acumulado ni el ZIP general de Items/Textures.
El menu del cofre permanece intacto: no revela nuevos premios al publico.
Nota S = indice 6 de economia.NOTAS: dos nucleos;
todas las demas notas: uno. No cambia ruleta, tiradas, chispas ni otras mazmorras.
No hay comando publico que otorgue nucleos ni una funcion repetible de recompensa.

## Instalacion y carga

Servidor principal documentado: Empower; Aternos es copia. Confirmar destino con
Claude. No se uso navegador ni API. Nunca sustituir mundos ni Worlds > Upload.
Datapack y FINAL requieren apagado/reinicio completo: preparar en el reinicio
diario de las 05:00 indicado por el plan, comprobar primero horario real del panel
(hay notas historicas de 06:00). NO apagar ni reiniciar por cuenta propia.
Subir los tres archivos de servidor de la tabla juntos y el FINAL por Claude a R2;
tras verificar descarga publica, poner el SHA-1 nuevo en `resource-pack-sha1`
de `server.properties`, conservando URL y demas propiedades. Iniciar.
No usar reload global. Con el datapack ya cargado, futuras correcciones SOLO de
Skript: `skript reload astral_navepremios` y `skript reload astral_puntaje`.

Revisar consola sin errores y `datapack list enabled`. Si hace falta:
`datapack enable "file/AstralRPG-NavePremios.zip" last` (no reemplaza el reinicio).
Confirmar `navepremios privado` antes de pruebas. Dar solo al dueno:
`minecraft:loot give ByTrainx loot astral:item/nucleo_vacio`
`minecraft:loot give ByTrainx loot astral:item/alas_vacio`
La funcion `execute as ByTrainx run function astral:navepremios/identify`
actualiza la etiqueta `astral.alas_vacio` solo si esta equipado en pecho y tiene
custom_data correcto; un objeto renombrado no sirve.

Mundos permitidos: `world`, `world_nether`, `world_the_end`, excluyendo Nether Hub
con las mismas coordenadas de llegada_survival.py. Resto excluido (incluida Nave).
Recarga 4 s, velocidad dirigida 1.6; soltar Shift no impulsa. Si cierra el acceso
durante vuelo, se corta en un maximo de cinco ticks. Elytra no consume durabilidad.
No se agrego requisito de Combate: no existe una elytra Astral previa ni regla
de movilidad T5; las reglas de armas/armaduras no aplican a esta utilidad.

## Verificacion local y pendiente remoto

`python -m unittest test_navepremios test_autoventa test_guia_cofre test_mazmorras_puntaje`
desde datapack-src. `python tools/verificar_terceros.py` antes del commit.
Verificado: 31 pruebas Python; generacion completa aislada (472 items, 366 recetas),
ambos items ausentes de recetas, Guia, Atlas y kits. Paper 26.1.2 / Skript 2.17.1:
27 comprobaciones de botin, identificacion, vuelo e impulso + persistencia tras
reinicio real (28 comprobaciones, cero fallos). El reclamo usa el comando real
con un doble de la ruleta, sin Vault/LP; no sustituye el cofre remoto completo.
Repetir: `python tools/probar_navepremios_paper.py --java JAVA25 --base PAPER_LOCAL --work DIRECTORIO_NUEVO`.
Pendiente Claude: cargar archivos, comprobar consola, cliente (UV de alas/impulso),
cobrar victoria real de Nave con nota S y otra nota y comprobar jugador no autorizado.
Mantener privado hasta prueba y aprobacion del dueno. Sin Discord mientras privado.
