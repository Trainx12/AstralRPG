# E10 — Lore y exploración · 08/12/2026

Preparado, privado por defecto, no desplegado ni anunciado. Paper 26.1.2 / Java 25.
Principal documentado: Empower; Aternos es copia. Confirmar con el dueño el destino.
Aternos no admite instalar este JAR propio por el flujo habitual: si ése es el destino,
Claude debe informar esa limitación, sin APIs privadas ni eludir restricciones.

| Local | Destino | SHA-256 |
|---|---|---|
| `build/lore/AstralLore.jar` | `plugins/AstralLore.jar` | `21717804dd4bd2a9afa6d06caa6e3bc1c7bfd2018999ddf07840e194c9a41054` |
| `build/lore/config.yml` | `plugins/AstralLore/config.yml (sólo primera instalación)` | `d50cb4f89303ce85e923e1fc131104b92744ccb46c3682e6417d01f3e6fecd31` |
| `build/lore/guia_astral.yml` | `plugins/DeluxeMenus/gui_menus/guia_astral.yml` | `ec725c4e6ce3a4ace01b4958696350615e941254bd05531a3c4d3ef09bd984dd` |
| `build/lore/misiones.yml` | `plugins/DeluxeMenus/gui_menus/misiones.yml` | `13ee27fa17d9b2d859efae386f3a8260a14b65272439bb2d6af703294bf2bea6` |
| `build/lore/pack-delta.zip` | `DELTA, combinar sobre FINAL verificado` | `e5c6351e15cdd4da209fdfeacec7d771f475d8b2370aae45d5b24ae9922dc869` |
| `build/lore/principal.yml` | `plugins/DeluxeMenus/gui_menus/principal.yml` | `1aac70f9ecc3207d594ab8d8de6d3f86cfbc1c34e5f082929c8eaf8dc3d8d058` |
| `datapack-src/pack-source/arte_sistemas/ruinas/observatorio.schem` | `plugins/WorldEdit/schematics/observatorio.schem` | `e49a5a6e7c585679be432f7778c41c46b9855e4f422bdcfef783ac539138ad6a` |
| `datapack-src/pack-source/arte_sistemas/ruinas/cripta.schem` | `plugins/WorldEdit/schematics/cripta.schem` | `62e635c331946fcef4a9a9fd9d45667c521128eb0399ebb3df28644e82ab3a80` |
| `datapack-src/pack-source/arte_sistemas/ruinas/pozo_mareas.schem` | `plugins/WorldEdit/schematics/pozo_mareas.schem` | `75d8fbad710792592cd57d6e867c2a967b9b53e25ed5802aadd69ab10107c84b` |
| `datapack-src/pack-source/arte_sistemas/ruinas/santuario_brasas.schem` | `plugins/WorldEdit/schematics/santuario_brasas.schem` | `77b7678cba20d2aea8a4af51e984ab9cc3b60631e0c6387a963a28eb0b7073ef` |
| `datapack-src/pack-source/arte_sistemas/ruinas/jardin_eco.schem` | `plugins/WorldEdit/schematics/jardin_eco.schem` | `1d69bd69bec0dcb74f73222776b4be4301318e668824467e6e1a20f5f5552169` |
| `datapack-src/pack-source/arte_sistemas/ruinas/umbral_vacio.schem` | `plugins/WorldEdit/schematics/umbral_vacio.schem` | `bae2651326c00d9b6c81eca8b9bfbfff6b2eaad926f22aae45ef2f69ceb604ec` |

## Instalación por Claude

1. Verificar versión y respaldar los archivos afectados y plugins/AstralLore/.
   Mantener E7 activo para ByTrainx: los premios usan su API idempotente y su registro.
2. Detener durante el reinicio autorizado/diario; instalar AstralLore.jar. Config sólo
   en primera instalación; conservar data.yml y ubicaciones posteriores. Reinicio completo
   obligatorio: no /reload ni PlugMan. No reiniciar por cuenta propia.
3. Los cuatro menús se basan en HEAD/E9, sin trabajo previo ajeno. Compararlos con
   los del servidor; si tienen cambios posteriores, aplicar sólo el item e10_lore
   conservando el resto y eligiendo una casilla libre. Registrar los mismos nombres
   existentes en DeluxeMenus; `dm reload` carga YAML, no el JAR.
4. Verificar resource-pack-sha1 de server.properties contra el FINAL instalado.
   `python tools/preparar_lore_final.py --base <FINAL-instalado> --sha1 <SHA1-real> --out .local/e10-final/FINAL.zip`.
   El delta no es un pack completo. Claude publica el FINAL en R2 y verifica descarga
   sólo al desplegar; actualizar resource-pack-sha1 y reiniciar. No hay FINAL supuesto.
5. Reiniciar y revisar consola: AstralLore 1.0.0 habilitado sin excepciones, E7 disponible,
   `lore publico no`; comprobar ByTrainx y una cuenta OP ajena.
6. Usar los seis schematics de Antigravity ya existentes (tabla en docs/LORE.md).
   El dueño elige terreno seguro en world a más de 512 bloques del spawn y coloca
   cada estructura con WorldEdit, sin rotación. Registrar el origen local 0,0,0 mediante
   `/lore ruina <id>` estando exactamente allí. El plugin no pega ni sustituye terreno.
   Proteger el volumen completo con WorldGuard antes de habilitarlo; E10 protege puntos.
7. `/lore npc cronista` y `/lore npc herrero` mirando al NPC existente (no recrearlos).
   `/lore arena` en una sala de prueba despejada y protegida, sin público alrededor.
   `/lore poner <1..40>` mirando un atril/cartel/cabeza existente a 5 bloques o menos.
   `/lore quitar <n>` retira sólo el marcador, nunca el bloque ni el progreso.
   Después de editar config manualmente, reiniciar: no hay recarga parcial de ubicaciones.

## Probar en /sala

- /menu y Guía → Libro; acceso desde misiones del Cronista; otra cuenta OP excluida.
- Página encontrada, lectura, ??? y pista, nueve páginas por hoja, cinco hojas,
  progreso 40/40, Shift/hotbar/doble clic/arrastre no extraen iconos. Cliente visual pendiente.
- Repetir clic/reconectar/reiniciar conserva páginas y estados individuales.
- Resolver las seis ruinas según sus pistas, error de orden reinicia secuencia;
  cofre antes/después, dos jugadores independientes, inventario lleno y E7 apagado.
- Premios 10/20/30/40 una sola vez por UUID en E7; 40 = cronista_3 legendario.
  10 = cronista_1; 20 y 30 = cronista_2 (dos copias sirven para combinar).
  Cada ruina resuelta da cronista_1 una vez. Reintentar con /lore premios si E7 no estaba listo.
- Atlas y títulos privados al descubrir una ruina y las seis. Son logros persistentes
  y títulos de pantalla; no agregan un título equipable a la galería de cosméticos.
- Cadena nueva: elegir recordar/proteger → tres páginas → resolver ruina → Herrero
  → duelo del Eco → volver al Cronista y guardar/compartir. No toca aq.* ni diarias.
- Duelo: salud/daño de escala.py y renacimiento canónico; supervivencia, un duelo a la vez,
  timeout 180 s, muerte/salida/cambio de mundo y reinicio limpian el eco; terceros no cobran.
- Mantener /lore publico no. Nada de anuncios globales ni Discord durante piloto.

## Arte faltante para Antigravity

Se reutilizan las seis construcciones, panel libro_cronista y cuatro items E10.
No se dibujó ni modeló. Falta `astral_eco_primer_guardian` (BetterModel, pelea de memoria):
placeholder mínimo zombie vanilla, sin nuevo modelo/textura. Navegación/Atlas/hitos usan
libro_cronista/pagina_cronista como placeholders en slots 5..8/41..43/45/46/49/53.
Los acertijos muestran estado por chat/sonido por jugador: no rotan bloques compartidos
ni prenden fuego/agua global. Animación individual de pedestales/canales/brasas/cristales
pendiente de diseño y cliente; la lógica de sellos y cofres sí es individual.

## Pendientes

Sin acceso ni cambios al servidor. Ubicar 40 páginas, seis ruinas, dos NPC y arena;
base FINAL instalada y SHA-1 sin verificar, R2, consola remota, cliente y OK del dueño.
El Océano regenera cada 72 h: no dejar marcadores allí sin plantilla persistente de E5/Océano;
elegir Fosa u otra estructura estable para sus páginas. No copiar mundos ni Worlds > Upload.
Verificado localmente: 72 controles de runtime, 15 de entrega y siete accesos de
generadores correctos. Dos clientes, E7 real, reinicios y bloqueo sin borrar datos
corruptos. No certifica cliente visual, timeout de tres minutos ni consola remota.
