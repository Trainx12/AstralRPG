# Lag parte 2: entrega sin desplegar (02/12/2026)

Servidor vigente: Empower (Aternos es copia). No se hicieron escrituras remotas,
recargas ni reinicios. No cambiar server.properties ni reemplazar mundos.

## Archivos exactos

| Local | Destino remoto | SHA-256 |
|---|---|---|
| `build/lag-parte2/zzzzz-AstralRPG-Copias.zip` | `world/datapacks/zzzzz-AstralRPG-Copias.zip` | `1bc7150685e4134d03e22c8d9fb92d1c5b6996806e6d67d03c9d69d6fdfa5586` |
| `build/runtime/AstralDecor.jar` | `plugins/AstralDecor.jar` | `495867cf7d93b1e608bbcf99f82f732fa1556d730fde4d766976be57bae336bb` |
| `build/mazmorras/astral_mazmorras_copias.sk` | `plugins/Skript/scripts/astral_mazmorras_copias.sk` | `6bf40773aa35ca9140441a2b2fff79d7acff619c00c8aa5c76b53bcf5b8f764f` |

Instalar los tres juntos con el servidor apagado durante la ventana del reinicio
programado de las 05:00. Requiere reinicio completo por AstralDecor 1.25.5 y el
datapack; no basta `mm reload` ni `skript reload`. No instalar el Items acumulado,
otros JAR, mapas, regiones, packs de recursos ni archivos de configuracion.
No usar Worlds > Upload. No descargar mundos con Multiverse.

El overlay sustituye SOLO `astral:santuario/load`; dejarlo despues de Items y de
cualquier pack que sustituya esa funcion. No comparte funciones con el overlay
Lag de la parte 1: no necesita regenerar ese overlay ni el Compat de Stellarity.
No sustituye ni retira los otros overlays existentes.
Verificar `datapack list enabled` al iniciar. Si no queda habilitado, durante la
ventana de mantenimiento: `datapack enable "file/zzzzz-AstralRPG-Copias.zip" last`;
comprobar consola y reiniciar antes de abrir al publico. No usar `/reload` global.
El reinicio carga Skript. Para corregir SOLO su instalacion, la recarga exacta es
`skript reload astral_mazmorras_copias`. Mythic no cambia: no necesita `mm reload`.

## Comportamiento

Monturas naturales: Grillo, Chocobo, Escarabajo, Lagarto, Gran Ave y Pterodactilo.
AstralDecor revisa solo UUID registrados cada 600 ticks (30 s a 20 TPS), sin
comandos ni busquedas globales por tick. Retira con Mythic `remove`, sin botin ni XP,
despues de 300 s observados sin jugadores a 128 bloques en `world`. La proximidad
se muestrea cada 30 s; al descargar el chunk se reinicia el periodo al cargarlo.
Nunca carga chunks para limpiar. Los antiguos se registran al iniciar/cargar chunks.
Despawn vanilla sigue desactivado para que no alcance monturas adoptadas.

Protege propietario nativo, PDC `astral:mount_owner` (tambien desconectados), nombre/
modo persistido, pasajeros nativos/BetterModel, propietario/padre/spawner Mythic y
tag `astral.dueno`. Las nuevas apariciones no naturales quedan marcadas como
exentas (huevos, comandos, invocaciones). Para las antiguas sin marca se usa la
lista positiva de seis IDs en `world`, con esas protecciones; los datos viejos no
guardan el motivo original y no permiten distinguir un spawn manual sin propietario
de uno natural. No afecta mascotas con otros IDs, vendedores ni monturas del lobby.

Santuario: reserva antes de esperar, agrega los 25 tickets de la copia elegida,
espera 40 ticks antes del teletransporte. Cancela si alguien del grupo se desconecta
o cambia de mundo durante la carga. La reserva bloquea otra asignacion simultanea.
Al vaciarse conserva tickets 300 ticks para el RESET existente (cada 200 ticks);
revisa ocupacion/reserva antes de quitar exclusivamente el rectangulo administrado.
No borra controladores. Al cargar/recargar Skript hace un ciclo inicial de limpieza:
las seis copias vacias pueden cargarse unos 15-20 s antes de quedar sin tickets.
Al vencer los ocho minutos, el sistema existente devuelve jugadores al spawn y
el mismo ciclo libera la copia. Permite volver a entrar y cargar el controlador.

Minas, Bosque, Tumbas, Cumbre y Forja usan controladores/tickets separados por salas;
Fosa, Nave e Infinita tienen gestores y ciclos distintos. Se revisaron sus fuentes,
pero no se extiende este cambio a ellas: requieren verificar reset y registro de
sus propios tickets. No se retiran tickets de otras mazmorras ni mundos.

## Verificacion en produccion pendiente

Con las seis copias vacias, esperar al menos 25 s y consultar para cada dimension
`minecraft:santuario_azeroth` y sufijos `_2` hasta `_6`:
`execute in minecraft:santuario_azeroth run forceload query` (cero tickets).
Entrar por el menu con una party: la elegida debe tener 25, iniciar la primera
oleada y conservar recompensas. Salir todos o morir: esperar 25 s, cero tickets;
volver a entrar, comprobar nueva pelea. Tras ganar, verificar salida a los ocho
minutos y liberacion. No crear ni matar controladores para actualizar esta tarea.

Monturas: dejar una natural sin adoptar en un chunk que ya siga cargado, alejar
jugadores mas de 128 bloques y observar 5-6 minutos. Repetir con propietario
desconectado y pasajero: deben conservarse. Los chunks descargados no se fuerzan.
Comparar spark/chunkinfo con la misma escena antes/despues; no se promete mejora
de MSPT sin perfil remoto. Revisar consola sin errores de carga de Skript/Mythic.
Prueba visual y combate con cliente real pendientes. Avisar en Discord solo cuando
quede instalado y verificado; no se publico anuncio de algo aun no desplegado.

## Reproduccion local

Verificacion de esta tarea: 29 pruebas Python aprobadas y 36 comprobaciones en
Paper 26.1.2 / MythicMobs 5.13 / BetterModel 3.6 / Skript 2.17.1, con cero fallos.
Incluye seis copias vacias, reserva simultanea, pelea, reset, reentrada, vencimiento,
las seis especies naturales, ejemplar antiguo y protecciones de propietario/pasajero.
El JAR conserva byte a byte todas las otras clases y recursos frente al HEAD de
partida. Auditoria `verificar_terceros.py` aprobada. Los avisos de los tres dialogos
de ejemplo de MythicMobs y las consultas de actualizacion HTTP 403 son del entorno
de prueba. No se ejecuto la suite completa del repositorio ni un cliente real.

Desde la raiz (Python con Pillow/PyYAML y JDK 25):
`python datapack-src/build_runtime.py --mounts-only --jdk <bin-JDK25> --server .local/testsrv`
(parte del JAR existente, conserva las otras clases/recursos),
`python datapack-src/mazmorras_copias.py`, `python datapack-src/deploy_lag_parte2.py`.
La compilacion completa de `build_runtime.py` tambien incluye el cambio.
`santuario_azeroth.py` ya genera la funcion correcta para futuros `build.py`.
Desde datapack-src: `python -m unittest test_lag_parte2 test_mazmorras_copias
test_monturas_1711 test_santuario_mapa test_santuario_dificultad test_santuario_invocaciones`.
Paper: `python tools/probar_lag_parte2_paper.py --java <java25> --base .local/testsrv`.
El ensayo inyecta tiempo en la limpieza real; usa jugadores NMS sin cliente y
controladores reales sobre vacio, no certifica balance ni combate visual.
