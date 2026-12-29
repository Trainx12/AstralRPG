# Gachas y lobby - 17/11/2026 (sin desplegar)

AstralDecor 1.17.0, doce cajas y tres menus nuevos se instalan juntos con reinicio.
Pity en orden por premio, carteles del lobby corregidos y sin doble salto en mini juegos/arenas.
`gui.toggle: false` retira Menu de las vitrinas (parche sobre el config vigente, `crates reload`).
Archivos, comandos de limpieza y diagnostico pendiente de Paradise 3:
[gachas-carteles-17-11](../build/deploy/gachas-carteles-17-11.md), incluido en la entrega acumulada.
No se certifica despliegue ni reparacion del boton sin revisar el servidor con cliente.

# Efectos: direccion e interruptores - 17/11/2026

AstralEfectos 1.2.0 preparado, sin desplegar: [entrega y archivos exactos](../build/deploy/efectos-direccion-interruptores.md).
Corrige la orientacion del rayo y agrega cinco preferencias por espectador en
`/efectos` y Configuraciones (45 casillas). Las particulas nativas de MythicMobs
y los avisos de ataque siguen visibles. Los interruptores solo apagan efectos nuevos
(AstralEfectos y particulas de elemento de Medio/Alto); las particulas de siempre
de los bastones se ven siempre, incluso con Bastones=false.
El clic de bastones I-X exige el nivel de Hechiceria del item antes de cobrar mana;
tambien se controla Combate en Espada de Agua y Heroe Errante. Si falta la lectura
de AuraSkills, no lanza ni cobra. Requiere JAR, menu, Skript y datapack nuevos,
con apagado y reinicio completo; no cambia el resource pack ni los mundos.

# Retiro de mascotas, Aurora y ventanas - 16/11/2026

Estado acumulado vigente: [deploy-16-11](../build/deploy/deploy-16-11.md).
Base instalada y R2 comprobados: `4322b8ca706b692d7d0d4f750312d079a5e7653a`.
Respaldo remoto y paquete de instalacion preparados; ninguna mutacion remota ejecutada.
El FINAL nuevo `6421c6d38ec1303051a44b3f42b52a2b3f3dcb42` y los 108 archivos
requieren instalacion y reinicio completo; ver manifest, comandos y bloqueo de API en la entrega.

Implementacion preparada, sin despliegue remoto. Lista exacta y limpieza limitada al Oceano:
[entrega](../build/deploy/mascotas-aurora-botones.md). Requiere apagar y reiniciar por AstralOceano 1.4.0,
datapack y resource pack. Conservar `config.yml` del Oceano y las variables de Skript.
Instalar `astral_mascotas_retiro.sk` junto a CrazyCrates y LuckPerms; nunca borrar sus marcadores de compensacion.
El FINAL conserva Crop & Kettle y hereda su condicion pendiente de distribucion.

# AstralRPG: cómo está armado el servidor

Disenos y cosmeticos preparados, sin desplegar: [archivos, SHA-1 y reinicio](../build/deploy/disenos-pendientes.md).
AstralDecor 1.6.0 retira las alas (tambien de segunda mano) y muestra gorros mediante
equipo visual HEAD, sin ocupar el casco. Permisos antiguos de alas habilitan Carnivora/Diablo.
La comprobacion visual remota con dos clientes sigue pendiente.

Santuario Azeroth preparado, sin instalar: [lista de archivos y comandos](../build/deploy/santuario-azeroth.md).
Dimension `minecraft:santuario_azeroth`; nombre Bukkit con el mundo principal `world`:
`world_minecraft_santuario_azeroth`. Dimension del datapack con cielo End y sin dragon;
no crear/importar por Multiverse. Se mantiene Interstellar como copia.
Reinicio completo obligatorio. Faltan prueba con cliente real y revision remota.

Tren lobby → survival preparado, **sin desplegar**: [archivos, ubicacion pendiente,
comandos y reinicio](../build/deploy/tren-lobby.md). TrainCarts 2.0.0-1720,
BKCommonLib 2.0.0-2018 y AstralTrain 1.0.0; tres plazas, espera de 5 s, recorrido de
8 bloques y destino individual cama/punto valido en `world`, o spawn de `world`.
Requiere confirmar el hueco y el anden dentro de la montaña antes de activarlo.
El Viajero conserva su comando actual `mvtp <jugador> w:world` como respaldo.

Tanda 5a preparada, **sin desplegar**: [lista exacta de archivos, versiones y pruebas](../build/deploy/tanda5a.md).
Generadores: `datapack-src/tanda5a.py`, `escala.py`, `runtime/AstralProgression.java`.
GriefPrevention 16.18.7 permite proteger terrenos en Survival (`world`) y el End (`world_the_end`), 36 bloques iniciales, minimo 6x6, sin ganancia por hora,
proteccion completa de fondo a techo. EconomyShopGUI suma paquetes de area mediante consola;
`/buyclaimblocks` y venta directa quedan desactivados. Respeta WorldGuard; Bolt conserva sus candados.
Oceano Astral (`oceano.py`, plugin `AstralOceano`): mundo `oceano` de Multiverse con generador propio
(`mv create oceano normal -g AstralOceano`). Todo agua entre el fondo y un techo de roca con bedrock en y=116:
no hay superficie. Al poblar chunks, romper bloques o caer arena, el aire pasa a agua. No se pueden poner bloques
que dejen aire (puertas, trampillas, carteles, camas, antorchas, esponjas, conductos, hielo...) ni usar baldes o botes.
Sirven pociones de respiracion, casco con Respiracion y de tortuga. Mobs tier 2 (`escala.TIER_FIJO`).
Entrada: Portales (casilla 49) -> ventana `oceano_aviso` -> `/oceano entrar`. Cada 72 h reales se regenera solo
(avisos 10/5/1 min, manda a todos al lobby, borra regiones y el generador las vuelve a crear con la misma semilla).
OP: `/oceano estado`, `/oceano regenerar`, `/oceano plantilla` (opcional: copia limpia fija). Prueba: `tools/probar_oceano_paper.py`.

Fosa del Crustaceo (`oceano_fosa.py`, tanda C): mazmorra acuatica escondida, tier 3, mundos `fosa`, `fosa_2`, `fosa_3`
(`mv import <mundo> normal -g AstralOceano:vacio`). Arena: mapa Underwater Mob Arena (PvPqnda, TERCEROS) recortado y
lleno de agua; sus regiones solo en `.local/acuatico/fosa-mundo` (nunca al repo). Entrada escondida: fondo de obsidiana
llorona bajo un arco de prismarina oscura en el Oceano Astral (x -430, z 470), llama a `mazentrar <jugador> fosa`
(party, 3 copias, 8 min tras el jefe). Oleadas y jefe (`astral_fosa_cangrejo`, MythicMobs `mobs/fosa.yml`) las maneja
AstralOceano (`fosa:` en su config). Adentro SOLO respira el set de agua completo. Recompensa: pendiente del dueno.
Prueba: `tools/probar_fosa_paper.py`.

Mesa de encantamientos: **AstralMesa 1.3.1** (nuestro, `datapack-src/mesa_encantamientos.py`; reemplaza a LynExp desde el 20/11/2026).
LynExp cortaba la lista en 48 libros y con ExcellentEnchants los vanilla quedaban afuera (una espada tiene 117).
AstralMesa ofrece todo encantamiento que acepte el objeto (vanilla primero, despues ExcellentEnchants, maldiciones al final),
con paginas, salvo el namespace `astral` (mejoras del Herrero; ademas usan el tag vacio `#astral:sin_mesa`).
Mismo cobro que LynExp: nivel N de maximo M cuesta la XP de ceil(N/M*30) niveles (el maximo, 1395 puntos).
Botella de vidrio en la mesa embotella XP; items de mobs en un conducto dan XP. Config en `plugins/AstralMesa/config.yml` (`astralmesa reload`).
Cada libro explica que hace el encantamiento (textos en `mesa_encantamientos.py`, VANILLA y ESPECIALES; si se agrega un encantamiento nuevo, sumarle su texto).
Bastones de mago (carrot_on_a_stick, `w:"staff"`): ademas de los que el juego permite, la lista `BASTONES` (Botin, Wisdom, Nimble, Decapitator, Thrifty, Soulbound, Restore y maldiciones): son los que actuan al matar o son pasivos, porque el hechizo es dano magico.
Descripciones de ExcellentEnchants en espanol: `datapack-src/ee_descripciones.py <carpeta con enchants/*.yml del server>` -> `build/excellentenchants/enchants/`; subir a `plugins/ExcellentEnchants/enchants/` y reiniciar. Solo cambia `Description`. Excepcion: `AJUSTES` cambia numeros puntuales (25/11: Temple de EE en 0; el Temple real es `astral_temple.sk` de `encantamientos_balance.py`, +10% por nivel x vida que falta / vida maxima, porque el de EE no tenia tope con la vida escalada).
Tambien ofrece los de datapacks (Stellarity, Dungeons and Taverns: `DATAPACKS`); los internos (jefes, jinetes, `_technical`) se excluyen con `EXCLUIR_CONTIENE`.
Precio segun calidad (`costos`): normal 30 niveles (1395 XP), Bueno 40 (2920), Muy bueno 50 (5345), maldiciones 10. No hay limite de cuantos encantamientos lleva un objeto (solo los que chocan entre si).
Lista estilo Hypixel (por paquetes, con packetevents): en el objeto se ocultan los encantamientos vanilla y arriba del lore va la lista; hasta 4 con su descripcion (numeros en verde), mas de 4 en azul, 3 por linea. Nombres en espanol (`NOMBRES`). Lo que vuelve del cliente en creativo se limpia (marca `astralmesa:tt`). ExcellentEnchants con `Modules.EnchantTooltip: false` (`ee_descripciones.py --config`) para que no se dupliquen.
`astralmesa faltan` lista en consola los encantamientos sin descripcion (los textos salen del jar aunque el config.yml del server sea viejo).
Prueba local: `tools/probar_mesa_paper.py` (avisa si alguno queda sin descripcion).

Mochilas: **ExpendableBackpacks 1.2.0** (unico plugin de mochilas; BlzdBackpacks se descarto el 12/11/2026).
La mochila es un item (cabeza): clic derecho la abre; `/bp` muestra recetas. Niveles cuero 9, cobre 18, hierro 27,
oro 36, diamante 45, netherite 54 (herreria). La tienda Mochilas (slot 42, menu propio de AstralProgression) cobra y
ejecuta `backpack give <jugador> <nivel>` por consola; pide un lugar libre antes de cobrar. Precios en `tanda5a.py`
(`MOCHILAS`). `allow-backpack-inception: false`. Al morir la mochila cae a la tumba de AxGraves con su contenido.
Se instala con servidor apagado y reinicio; no usar recarga general para JAR nuevos.
Los cuatro packs de estructuras van solo a `world/datapacks`, generan en chunks nuevos;
AstralProgression restringe sus estructuras fuera del survival y agrega loot sin sustituir tablas vanilla.

## Cosmeticos y SkinsRestorer preparados (11/11/2026)

**Sin desplegar.** [Entrega exacta, descarga, SHA-1 y reinicio](../build/deploy/cosmeticos-skins.md).
AstralDecor 1.3.0 agrega 20 sombreros y 2 alas a la coleccion permanente de
`/cosmeticos`; la gacha conserva titulos, pesos por rareza y garantia. Los
sombreros solo se muestran sin casco, sin ocuparlo ni modificar sus estadisticas.
La seleccion persiste en datos del jugador; los displays no generan items al morir.
Carnivora aporta sombrero y alas; Asura aporta alas. El arte queda en el circuito privado.

SkinsRestorer **15.12.6**, compatible con Paper 26.1.2 segun su version oficial,
queda preparado para reinstalar conservando `plugins/SkinsRestorer` y sus datos.
Su JAR no se publica en el repo. Desactivar la aplicacion automatica al entrar
(`advanced.disableOnJoinSkins: true`, `advanced.enablePaperJoinListener: false`)
y `server.resourcePackFix`; AstralDecor ejecuta `sr applyskin <jugador>` despues
de que AuthMe confirme autenticacion y al terminar de cargar el pack. Conserva
la seleccion de skin; sin seleccion usa la cuenta. Mantener `online-mode=false`
y el `/premium` de AuthMe. Permisos limitados a cambiar/quitar la skin propia,
sin comandos para otros jugadores; claves y comandos exactos en la entrega.
No modifica los prefijos de LuckPerms ni el formato de TAB/nonchat.

Verificado: compilacion con Java 25; regeneracion lobby/menus/pack publico y
`build_privado.py --prepare`; suite Python completa de 221 pruebas y luego
5 pruebas focalizadas (incluye la nueva conservacion byte a byte de Tienda/Yeti).
Pack FINAL privado auditado: 5239 referencias, sin reemplazar texturas vanilla
de aldeanos/illagers. Paper 26.1.2 con SkinsRestorer y jugador NMS simulado:
13 comprobaciones correctas de permiso, display unico, manos/casco libres,
persistencia en playerdata, ocultacion con casco, quitar y muerte sin drops.
SkinsRestorer cargo y respondio a applyskin; sin errores en la ejecucion final.
Reproducir con `tools/probar_cosmeticos_paper.py --java <Java25> --base <Paper-local>`;
no subir CosmeticsProbe.jar. Evidencia local en `.local/cosmeticos-probe/paper.log`.

**Pendientes:** medicion spark ANTES/DESPUES en Empower (sin cifras remotas
disponibles), cliente real y segundo jugador, gacha en CrazyCrates, reconexion
real, muerte con AxGraves y cuentas premium/no premium con AuthMe/TAB/nonchat.
La prueba local no carga esos plugins ni certifica el render del cliente.
Instalar exige apagar y reiniciar por los JAR. No hubo subida a R2 ni cambios
en Empower/Aternos; nunca reemplazar mundos.

Entrega Tienda y decoracion del 11/11 preparada, **sin desplegar**:
[archivos, SHA-1, reinicio y comprobaciones](../build/deploy/tienda-modelo.md).
AstralDecor 1.1 recupera los modelos de NPC al terminar de cargar BetterModel y
activa su indicador propio de nombre siempre visible. Guardianes escondidos sin nombre.
Alas en segunda mano con cualquier pechera; peluches con mensajes y bypass oficial de WorldGuard.
La entrega privada esta aislada para conservar los derivados previos sin publicar.

Documento de referencia para administrar el servidor. Actualizado el 07/11/2026 (mudanza a Empower Servers).
Para saber dónde está cada cosa en el repo y cómo agregar cosas nuevas, ver [GUIA.md](GUIA.md).

## Defensa proporcional y por nivel (02/12/2026, pendiente)

AstralDefensaXP 1.0.0, solo ByTrainx hasta `defensaxp publico si` (solo con OK del dueno).
Un unico interruptor abre XP por fraccion de vida recibida y Defensa Astral por nivel:
+1 hasta el 14, +2 desde el 15 (nivel 50 = 86, nivel 100 = 186). Se suma una vez a
barra y formula; compensa por jugador solo el toughness ganado por esa habilidad,
conservando health y las recompensas de todos los que siguen fuera del circuito.
No cambiar las fuentes/recompensas globales de AuraSkills. `defensaxp publico no` revierte
al modo privado. Requiere AuraSkills 2.4.0 y reinicio con JAR nuevo y complemento de
datapack cargado despues de Stellarity-Compat. Archivos, comandos, hashes, pruebas y
limites de Aternos: [entrega Defensa](../build/deploy/defensa-xp-02-12.md).
No desplegado ni anunciado en Discord mientras siga privado.

## Fichas de armas y barra de Defensa (08/11/2026)

La barra sobre la hotbar es de **AuraSkills**, no de `hud_rpg.py` (apagado).
Se edita el bloque `action_bar` de `plugins/AuraSkills/messages/global.yml` y se
recarga con `skills reload`. El bloque completo sale de `gameplay.py` en
`build/gameplay/AuraSkills/global-action_bar.yml`; reemplazar solo ese bloque.
Conservar `action_bar.placeholder_api: true` en `plugins/AuraSkills/config.yml`
y la expansión ScoreboardObjectives de PlaceholderAPI. El datapack actualiza
`astraldef` con el atributo real `minecraft:armor` cada 10 ticks. Defensa aparece
en reposo; XP, habilidades y boss bars conservan sus formatos para evitar saturar la barra.
Se inserta el placeholder directamente, sin depender de una clave nueva de mensajes.
Referencia: [configuración oficial de AuraSkills](https://wiki.aurelium.dev/auraskills/main-config/).

Las fichas salen de `ficha.py`; `ITEM_VERSION = 11` migra armas viejas conservando
mejora, encantamientos añadidos y desgaste. El Herrero aplica nombre/lore de +0 a +10.
Se dejan visibles los encantamientos nativos, además de listar los propios en azul:
así siguen apareciendo los añadidos por yunque/mesa sin depender de addons de Skript.
El daño mostrado es el atributo base con el multiplicador del Herrero; efectos
condicionales, armadura y otros bonus pueden modificar el golpe. Arcos y lanzas
sin atributo propio no anuncian un daño fijo inventado. Los bastones muestran el
daño base efectivo de `spell/cast`, sin bonus de armadura; la ficha anterior mostraba
una escala que esa función no aplicaba. No se cambió su balance.

Instalación exacta y comprobaciones: `build/gameplay/fichas-despliegue.txt`.
Apagar, reemplazar el ZIP dentro de `world/datapacks` y volver a iniciar.
El script se instala como `plugins/Skript/scripts/special_weapons.sk` (una sola copia).
Para recargarlo: `skript:skript reload special_weapons`. Resource pack sin cambios.

> **Contraseñas:** este repositorio es público, así que acá no va ninguna contraseña.
> Las claves van en `docs/CREDENCIALES.local.md`. Ese archivo existe solo
> en la PC del dueño y Git lo ignora, así que no se sube a GitHub.
> La contraseña de Aternos se compartió con el soporte de Empower para la migración: cambiarla.

## Servidor

| Dato | Valor |
|---|---|
| Dirección | `103.106.58.173:7004` |
| Hosting | Empower Servers, nodo AR01 (Argentina). Panel: https://gp.empowerservers.com/server/44d1ad66 · Facturación: https://billing.empowerservers.com |
| Plan | 8 GB de RAM, 200 GB de disco, respaldos diarios (complemento). Trimestral, se renueva solo |
| Software | Paper 26.1.2, build 74 (Java 25) |
| Modo | No premium (`online-mode=false`): entran cuentas cracked y originales |
| Login | AuthMe: los no premium hacen `/register <clave> <clave>` la primera vez y `/login <clave>` después. Los premium escriben `/premium` una vez (estando logueados) y desde ahí entran sin contraseña. Es el modo premium propio de AuthMe (`settings.enablePremium: true` en `plugins/AuthMe/config.yml`), que usa PacketEvents para confirmar la cuenta con Mojang. `/freemium` lo desactiva |
| Mods | Ninguno. Se entra desde Minecraft vanilla 26.1.2 |
| Repositorio | https://github.com/Trainx12/AstralRPG (público) |

El servidor queda prendido las 24 horas. Tarda unos 3 minutos en arrancar (`Done (177s)`) y usa ~2 GB al prender.

### Empower: lo que hay que saber (07/11/2026)
- **Java 25 elegido a mano:** Startup → Docker Image → **Java 25**. La imagen "Java Universal" detecta Java 17 y Paper 26.1 no arranca ("requires Java 25").
- **El panel reescribe `server.properties` al arrancar:** pone `server-port`, `query.port` y `management-server-port` en 7004. Por eso `management-server-enabled=false` (si no, choca con el puerto del juego: "FAILED TO BIND TO PORT"). Dejar `resource-pack-prompt=` vacío: con comillas el panel rompe la línea siguiente (`resource-pack-sha1`).
- **Versions → Install:** el interruptor **Wipe Server Files** borra todo el servidor. Tiene que quedar apagado.
- **Archivos:** Files permite subir cualquier cosa, también `.jar`, y hay SFTP (misma clave que el panel). Sin tope de Metaspace (Aternos tenía 350 MB): Java arranca con `-Xmx6400M`.
- **Soporte:** el chat de la esquina del panel (el formulario de tickets no tiene departamentos).
- **Migración (07/11/2026):** el soporte pasó los 24 mundos, los datapacks y las configs de la raíz. La carpeta `plugins/` (configs y datos, sin los `.jar`) y `config/` (Paper) se bajaron de Aternos y se subieron a mano. Los 29 `.jar` se bajaron de Modrinth, Spigot (SleepMost) y GitHub (Vault) con las mismas versiones. El servidor de Aternos queda como copia hasta confirmar jugando que no falta nada.

**Reglas al cambiar archivos:**
- **Criaturas astrales que aparecen solas (27/11/2026):** `/plugins/MythicMobs/config/config-spawning.yml` vive solo en
  el server. Necesita `Generator: CLUSTER` **y** `GenerateSpawnPoints: true` (sin esto ultimo las reglas ADD de
  `randomspawns/astral.yml` nunca corren). `SpawningLimit: 250` porque los NPCs y controles de salas (~110) cuentan
  para el tope; el freno real es `LocalSpawningLimit: 6` por jugador y `MaxGenerationTime: 2`.
  `randomspawns/ExampleRandomSpawns.yml` quedo vacio (solo comentario): sus SkeletalKnight/SkeletonKing de ejemplo
  reemplazaban mobs del Survival. Respaldo en `.local/respaldos/ExampleRandomSpawns-27-11.yml`.
- **ClearLag y mascotas:** el limitador de apariciones (`optimizations.mob-spawn-limiter`) cancela todo mob nuevo cuando
  hay 20 pasivos cada 4 chunks, y eso incluye las mascotas que invoca MythicMobs (desaparecian al invocarlas en el spawn y
  en el lobby). En `plugins/ClearLag/config.yml`, `exempt-spawn-reasons` tiene que incluir `CUSTOM` ademas de `CURED`.
  Las mascotas llevan la etiqueta `clearlag_exclude` para que las otras limpiezas no las toquen.
- El datapack nuevo se toma al reiniciar: reemplazarlo en `world/datapacks` y reiniciar (o apagar, reemplazar, prender).
- Cada vez que cambia `AstralRPG-Textures.zip`, hay que actualizar `resource-pack-sha1` en `server.properties` con el sha1 nuevo. Si no se actualiza, los jugadores no bajan la versión nueva o el pack falla al cargar.
- **Nunca usar Upload en la fila world de Worlds: reemplaza el mundo entero.** Asi se perdio el mundo original en Aternos el 28/10/2026.
- **Respaldos:** El dueno contrato el servicio pago **Respaldos Diarios** de Empower: cada 4 horas, fuera del servidor y administrado por Empower. En el panel hay un respaldo manual bueno del 10/11 (558 MB). Los backups del panel fallan con carpetas que cambian; `.pteroignore` en la raiz excluye `logs`, `cache`, `.cache`, `libraries`, `versions`, `crash-reports`. La tarea programada del panel "Backup diario" fallo en la prueba (0 MB); no contar con ella como respaldo valido.
- En Paper 26.1 todos los mundos viven dentro de `world/`: `world/dimensions/minecraft/<overworld|the_nether|the_end|lobby>/region`.

## Plata de mobs vanilla del survival (24/11/2026)

`economia.py` (`PLATA_VANILLA_TIER`): un zombi (20 de vida base) paga 500$ en T1, el doble por tier (8.300$ en T5,
266.600$ en T10). Los demas mobs pagan en proporcion a su vida base (arana 0,8x, enderman 2x; elites con su vida extra),
con un tope de 10x. Solo pagan los que aparecen solos: la marca `astral.vpaga` se pone al aparecer. No pagan los de spawner,
las crias, los de comandos ni los MythicMobs. Las mazmorras siguen con su pago de oleada. Subido el 24/11 a las 01:03 para que entre en el
reinicio de las 05:00. Los mobs que ya estaban vivos antes del reinicio no tienen la marca y no pagan.

## Curacion fuera de pelea (24/11/2026)

`datapack-src/regen_fuera_pelea.py` -> `build/gameplay/astral_regen.sk`. Despues de 20 s sin pegar ni recibir dano, cura
el 4% de la vida maxima por segundo (se llena en unos 25 s). Mientras tanto la comida no cura ni se gasta.
En pelea sigue la curacion por comida de `gameplay.py` (`REGEN_COMIDA`). Por la regla del dueno arranca solo para ByTrainx:
`/regenfuera publico` lo abre a todos y `/regenfuera privado` lo vuelve a cerrar. Subido con `skript reload astral_regen.sk`, sin reinicio. **Abierto a todos el 24/11 a las 01:05 con el OK del dueno** (la variable es persistente: sigue despues de reiniciar).
Mismo script: si te pegaron hace menos de 5 s, `/spawn` (y `essentials:spawn`/`espawn`) se cancela con un aviso en el chat
(`SPAWN_ESPERA`). Subido el 24/11 a las 01:16 para que entre en el reinicio de las 05:00 (sin `skript reload` antes).
`/home` tambien queda bloqueado en pelea, con su propio aviso.

**/sethome y /home (24/11/2026):** antes nadie tenia permiso (solo los OP), aunque el panel de TAB lo anunciaba. Se dio
`essentials.sethome`, `essentials.home` y `essentials.delhome` al grupo `default` de LuckPerms (en vivo, una casa por jugador).
`llegada_survival.py`: si entras al Survival con `/home`, te deja en tu casa y no en el "ultimo lugar donde estabas" (en vivo con
`skript reload astral_llegada.sk` el 24/11 a las 01:25). El bloqueo de `/home` en pelea vive en `astral_regen.sk`, junto con el de `/spawn`, y entra a las 05:00.

## Tope de memoria de Java en Empower (24/11/2026)

El arranque del panel fija `-Xmx6400M` (8000 menos 1/5) y Java se quedaba con casi 8 GB, asi que el panel
mostraba el cartel de pocos recursos, aunque el juego usaba 3,1 GB despues de cada limpieza (spark). Si en la raiz del
servidor existe `unix_args.txt`, el panel arranca con `@unix_args.txt` y no con `-jar server.jar`. Los flags de ese archivo van
despues de los del panel, y el ultimo `-Xmx` es el que vale. Fuente: `build/servidor/unix_args.txt`
(5,5 GB de tope y devuelve al sistema la memoria que no usa). Tiene que terminar en `-jar` / `server.jar`. Si algun dia
el server no arranca, borrar `/unix_args.txt` y vuelve al arranque normal. Subido el 24/11 a las 00:10, entra en el reinicio de las 05:00.

## CPU: un solo nucleo (24/11/2026)

spark (`systemStatistics.cpu.threads`) muestra que Empower le da **1 hilo de CPU**; con 3-4 jugadores en el Survival el
proceso queda al ~85% y el TPS baja a 12-16 (perfil https://spark.lucko.me/BzIDee1cbj). Ajustes:
- `/bukkit.yml` (se edita en el server, no hay fuente en el repo): `spawn-limits` monsters 70 -> 55, water-ambient 20 -> 10,
  ambient 15 -> 5; `ticks-per.monster-spawns` 1 -> 2. Entra al reiniciar.
- Creeper Nuclear: `NUCLEAR_CHANCE` 30 -> 10 (`mobs/tanda3b.py`, `astral_tanda3b.sk`, en vivo).
- AstralOceano 1.5.1: mira `isUnderWater()` antes de leer la armadura y no toca el atributo de nado fuera del agua
  (antes leia las 4 piezas como texto 20 veces por segundo por jugador: 4% del hilo principal).
- Minijuegos (`minijuegos_datapack.py`): el tick de parkour/battleship solo corre si hay alguien en ese mundo.

## Memoria y lag (revision 02/11/2026, en Aternos)

> Desde el 07/11/2026 el server está en Empower, sin tope de Metaspace y con 8 GB. Lo de abajo explica por qué
> se sacaron plugins en Aternos. Ahora se pueden volver a poner, pero conviene medir con spark antes y después.

- **Cuelgue del 02/11 18:25:** `java.lang.OutOfMemoryError: Metaspace`. Metaspace es la memoria donde Java guarda
  el codigo de los plugins. Aternos arranca Java con `-XX:MaxMetaspaceSize=350M -Xmx2300M` (visto en el informe
  de spark, pestana JVM Flags) y no deja cambiarlo. Con ~35 plugins se usan ~300-325 MB de esos 350 a los pocos
  minutos de prender (el "Non-heap" de spark suma ademas la cache de codigo, por eso marca ~430 MB). El server arranca en ~420 MB
  ("Non-heap" en `spark health --memory`) y crece cuando se usan cosas nuevas (entrar a mundos, mobs nuevos) y con
  cada recarga: medido +2-3 MB por `skript reload all` o `mm reload`, que no se liberan hasta reiniciar.
- **Lag:** los elites del datapack eran persistentes y se acumulaban (se mataron 115 brujas cerca del spawn); el
  rescate de caidas escribia variables de Skript a disco cada tick. Las dos cosas se corrigieron.
- **Plugins sacados por memoria (03/11/2026):** QuickShop-Hikari, Duels (volvió en Empower el 08/11/2026), SkinsRestorer, DonutOrders y AxShulkers
  (y despues LevelledMobs y DamageIndicator por la escala por tier). No reinstalarlos sin medir. En Aternos, borrar un jar hay que confirmarlo con un clic real en "Yes" y revisar
  la lista despues: si no, el jar sigue ahi y vuelve a cargar. Resultado: Non-heap al prender 421 -> 395 MB.
- **Reglas:** despues de una sesion con muchas recargas, reiniciar. Antes de sumar un plugin, medir Non-heap antes y
  despues. Estado sano sin jugadores: 20 TPS, ~420 MB Non-heap, ~1 GB de 2,2 GB de memoria normal.

## Plugins

| Plugin | Para qué está |
|---|---|
| AuraSkills 2.4.0 | Skills y niveles (Forja, Hechicería, Arquería, Combate, Minería, Tala...). **Tiene cargado el preset `legacy.zip`** (sin él no existen Forging ni Sorcery) |
| LevelledMobs | Sube el nivel de los mobs según la distancia al spawn |
| MythicMobs 5.13.0 | Criaturas custom: fauna, hostiles, monturas, élites y jefes |
| BetterModel 3.6.0 | Modelos 3D de esas criaturas (sin mods) |
| BetterHud 2.0.0 | Panel dibujado de la derecha (`/sb`). Ver [BETTERHUD_Y_DUELS.md](BETTERHUD_Y_DUELS.md) |
| Duels Optimised | Duelos 1 contra 1 en la arena `Astral` (`/duel <jugador>`), sin perder ítems |
| ExcellentEnchants 5.4.3 + NightCore + PacketEvents | Encantamientos extra (el Taladro Infernal fue retirado; los taladros usan el area del datapack) |
| Bolt | Protege cofres, shulkers y puertas |
| WorldGuard + WorldEdit | Zonas protegidas y edición |
| AuthMe | Login con contraseña (necesario en modo no premium). Modo premium activado: los premium con `/premium` entran sin contraseña. **No instalar FastLogin**: choca con el `/premium` de AuthMe 6 |
| AxGraves | Tumba con tus cosas al morir |
| ClearLag++ 2.0.1 | Limpia ítems tirados para que no haya lag (auto-restart apagado) |
| TAB | Tabulador y panel lateral de las Minas Astrales (ver Lobby) |
| nonchat | Filtro y formato de chat |
| RHLeafDecay | Las hojas se caen rápido al talar |
| LuckPerms | Permisos |
| PlaceholderAPI | Variables para otros plugins (con la expansión LuckPerms para los títulos en el chat) |
| Multiverse-Core 5.8.2 | Mundo aparte `lobby` (la isla de spawn) |
| EssentialsX 2.22.0 + EssentialsX Spawn + Vault | Monedas (`/balance`, `/pay`), `/spawn` al lobby |
| EconomyShopGUI 7.3.3 | Tienda (`/shop`) y venta rápida (`/sellgui`) de ítems vanilla |
| CrazyCrates (26.1.2) | Ruleta animada tipo CS:GO de las gachas del lobby |
| DeluxeMenus 1.14.1 | Menús de cofre: `/menu`, `/mascotas`, gachas y bazar (los genera `datapack-src/menus.py`) |
| CrazyAuctions (26.1.2) | Subastas entre jugadores (`/ah`), 5% de impuesto por venta |
| GrimAC 2.3.74 | Anti-trampas en **solo avisa** (ver abajo). Trae su propio PacketEvents adentro: no choca con el nuestro |

### Anti-trampas: GrimAC en solo avisa (22/11/2026)

- Revisa volar, correr de más, killaura, golpear de lejos, nofall, timer, etc. **No echa, no banea, no tira para
  atrás y no cancela golpes ni bloques** hasta que el dueño pida castigos.
- Config: `python datapack-src/anticheat.py <carpeta GrimAC que genera Grim al primer arranque>` -> `build/anticheat/GrimAC/`
  (se sube a `plugins/GrimAC/`). Además `lp group default permission set grim.nosetback true` (`build/anticheat/comandos.txt`).
- Avisos: los OP los ven en el chat con prefijo `[AntiTrampas]` y quedan en consola. `/grim alerts` prende/apaga
  para uno (`/grim` lista el resto de los comandos).
- Las mecánicas del server (armadura de arquero, Transmisión, doble salto, gancho, empujes de jefes, elytras) en
  teoría no dan aviso porque Grim calcula con los atributos y empujes que manda el server. Las que pueden dar
  avisos falsos: **monturas que nadan** (AstralMounts) y **elytras con encantamientos de Stellarity**. Anotar qué
  avisa las primeras semanas antes de activar castigos.
- Activar castigos (solo cuando el dueño lo pida): sacar `grim.nosetback` del grupo default, volver a los valores
  de Grim en config.yml (correr Grim sin nuestro config) y agregar comandos `kick`/`ban` en punishments.yml.
- Pendiente del plan `docs/planes/anticheat.md` (rama `claude/gifted-ramanujan-hir9nd`): anti-xray de Paper y
  aviso de minado sospechoso. **No** instalados todavía.

## Lobby (mundo `lobby`)

Isla de "Parrot Spawn" (solo la isla grande, sin la torre del loro). Es un mundo vacío aparte, en modo aventura, sin mobs, sin PvP ni daño, y protegido con WorldGuard (`__global__`).

- **Spawn:** centro de la plaza (180.5, 98, 190.5). Los jugadores nuevos aparecen ahí la primera vez; después entran donde salieron. `/spawn` vuelve al lobby, y si morís sin cama reaparecés en el lobby.
- **Vendedores** (de MythicMobs, quietos e invulnerables). Tienda, Venta y Viajero son aldeanos; las 3 gachas son cofres 3D (BetterModel, modelos `astral_cofre_*`) que abren la tapa cuando cobran la tirada. Arriba de cada cofre hay un cartel flotante (text_display con tag `astral_holo`) con el nombre, el precio y cada cuántas tiradas sale un Épico seguro; se rehacen con las líneas del final de `comandos.txt` (primero el `kill`):

| Edificio | Vendedor | Qué hace |
|---|---|---|
| Norte (grande) | Tienda | Abre `/shop` |
| Noroeste | Venta rápida | Abre `/sellgui` |
| Cofre violeta (sobre el cristal del medio, lado este) | Gacha de Armas (1000$) | Materiales, armas, talismanes |
| Cofre verde (cristal del norte, lado este) | Gacha de Monturas (2500$) | Monturas con silla y mascotas |
| Cofre rosa (cristal del sur, lado este) | Gacha de Cosméticos (500$) | Títulos para el chat y moldes de adorno |
| Junto al banco del sur | Viajero (respaldo conservado) | Te lleva al mundo normal; retiro pendiente de decidir tras validar el tren |
| Dentro de la montaña, acceso por el hueco (XYZ pendientes) | Tren al survival (preparado, sin instalar) | Tres plazas, cama/punto valido del survival o spawn de world; ver entrega |

  En las gachas: clic para tirar (el vendedor cobra y abre la ruleta de CrazyCrates con `crates forceopen`), shift + clic para ver la vitrina de premios (común 60%, poco común 25%, raro 11%, épico 3,5%, legendario 0,5%).
- **Tiradas x1 / x10 / x25 / x50:** clic al cofre muestra en el chat un botón por cantidad (con el precio). El botón hace `/trigger gachatirar set <código>` (gacha × 100 + tiradas: 1xx Armas, 2xx Monturas, 3xx Cosméticos) y el cofre, cada 1/4 de segundo, cobra a los jugadores cercanos que lo apretaron. Con más de una tirada gira la ruleta **una vez** (con animación; si toca la garantía, es esa) y unos 7 segundos después llegan los demás premios juntos: CrazyCrates les da llaves virtuales y las abre con `crates mass-open` (necesita `crazycrates.massopen` en el grupo `default` y `Max-Mass-Open: 50` en las cajas). En tiradas múltiples, si sale un Épico el contador de garantía vuelve a 0.
- **Garantía (pity):** cada tirada suma 1 a un contador por jugador y por gacha (scoreboard `pity_rpg`, `pity_monturas`, `pity_cosmeticos`). Al llegar a 50 (Armas) / 40 (Monturas) / 20 (Cosméticos) tiradas sin Épico, esa tirada sale de la caja `<gacha>_garantia` (solo Épico o Legendario). Sacar Épico o Legendario vuelve el contador a 0. El vendedor le dice al jugador cuánto lleva (también con shift + clic). Los objetivos se crean con las líneas `scoreboard objectives add pity_...` de `comandos.txt` (una sola vez). Para ver o tocar el contador de alguien: `scoreboard players get <jugador> pity_rpg` / `... set <jugador> pity_rpg 0`.
- **Jefes con fases:** los 5 jefes cambian al 60% y al 25% de vida (avisan en el chat): invocan ayudantes, hacen ondas en el piso con 1 segundo de aviso para alejarse, se cubren con escudo un rato o se curan. Está en `FASES` de `mobs/mythic.py`.
- **Afijos de élites:** cada élite de MythicMobs sale con uno al azar, que se ve en el nombre: Vampírico (se cura al pegar), Explosivo (pega en área al morir), Blindado (Resistencia), Veloz, Invocador (llama a la versión normal) y Maldito (Debilidad cerca). Está en `AFIJOS`. Los élites del datapack (mobs vanilla) no tienen afijos.
- **Eventos mundiales (jefes ancestrales):** cada jefe tiene una versión *Ancestral* (más grande, otro color, 1000 de vida con Resistencia, fases y un afijo). Aparece muy rara vez en los mismos biomas, se anuncia a todo el servidor con las coordenadas y si nadie la mata en 10 minutos se va. Da 3000$, Chispas y Almas. Para lanzar un evento a mano: `mm mobs spawn astral_yeti_ancestral` (o `momia`, `golem_forja`, `cangrejo`, `chaman`). Está en `ANCESTRALES` de `mobs/mythic.py`.
- **Herrero (mejora +1 a +10):** aldeano del lobby. Con un arma o pieza de armadura de AstralRPG en la mano: clic = te dice cuánto cuesta la siguiente mejora; shift + clic = mejorar. Armas: +3% a +40% de daño. Armaduras: +0,25 a +3 de vida por pieza. Cuesta plata y materiales de élite y jefe (`MEJORAS` en `items.py`); de +5 en adelante puede fallar: se pierden los materiales, pero no la plata ni el ítem. Los bastones de Mago no se mejoran. La mejora es un encantamiento (`astral:mejora_arma` / `astral:mejora_armadura`) y se conserva cuando se actualizan los ítems. Para ponerlo: parate donde lo quieras y `/mm mobs spawn astral_npc_herrero` (con `mob-spawning allow`, ver `comandos.txt`).
- **Bonus de set por piezas:** además de los stats del set, llevar 2 o 4 piezas de la misma clase (de cualquier tier) da un extra: Berserker +5% daño / Fuerza al matar; Mago +2 armadura / Regeneración y Velocidad al matar; Arquero +5% velocidad / Velocidad II y Salto al matar. Está en `SET_BONUS` de `items.py` (es del datapack: hay que apagar para subirlo).
- **Monedas:** se empieza con 250$. Se gana vendiendo en la tienda y matando: 15$ por hostil de AstralRPG, 150$ por élite y 750$ por jefe.
- **Archivos:** `datapack-src/lobby.py` genera `build/lobby/CrazyCrates/crates/*.yml` (premios y probabilidades), `build/mythicmobs/skills/gachas.yml` (cobro), `build/lobby/Essentials/spawn.yml` y `build/lobby/comandos.txt` (todos los comandos de consola para armarlo de nuevo). Los vendedores están en `datapack-src/mobs/mythic.py` (`NPCS`).
- Si falta un vendedor: correr las líneas `mm mobs spawn astral_npc_...` de `comandos.txt` (con el `mob-spawning allow`/`deny` de alrededor). Para borrar uno: `mm mobs kill astral_npc_<nombre>`.
- **Panel anterior (BetterHud, 08/11/2026; reemplazado en la tanda 1 preparada por TAB):** panel dibujado con vida, defensa, poder, oro, lugar, conectados, rango, diarias, historia y monstruos (`/sb` lo oculta o muestra). Sale de `datapack-src/betterhud.py`; ver [BETTERHUD_Y_DUELS.md](BETTERHUD_Y_DUELS.md). En las Minas Astrales se ve el panel de TAB de las minas.
- **Tabulador (TAB):** en el tabulador: encabezado animado, corazones de vida, título de la gacha y poder de cada jugador. Rango según el poder de AuraSkills: Novato, Aventurero (150), Veterano (400), Héroe (800), Leyenda (1500). Lo genera `datapack-src/lobby.py` en `build/lobby/TAB/` (las secciones de `config.yml` se reemplazan una por una; `groups.yml` entero; las animaciones se agregan a `animations.yml`). Después: `tab reload`. Usa las expansiones de PlaceholderAPI LuckPerms, Vault, Player, Server y Statistic.
- Los huevos de mascotas y monturas no funcionan en el lobby (ahí no aparecen mobs): hay que usarlos en el mundo.
- Si cambian los premios: subir los `.yml` a `plugins/CrazyCrates/crates/` y correr `crates reload`.
- Las gachas no usan ExcellentCrates: la 7.x guarda todo en base de datos (solo se edita dentro del juego) y la 6.x no anda con el NightCore que necesita ExcellentEnchants.

## Mascotas

23 mascotas 3D que siguen al jugador, tambien entre mundos y en el lobby o la arena. Una a la vez.
Sus efectos solo se activan en mina, bosque, tumba, cumbre, forja y santuario. Al salir, los efectos
ya aplicados caducan naturalmente: hasta 3,5 segundos, o 20 segundos para la absorcion del Fenix.
En lobby y arena se permiten invocaciones con WorldGuard; `spawn_mobs=false` impide apariciones naturales.

| Mascota | Nivel 1 | + Nivel 10 | + Nivel 20 | Como se consigue |
|---|---|---|---|---|
| Lobo del Bosque | Fuerza I | + Velocidad I | + Resistencia I | Espantapajaros y Armored Grubs (raro) |
| Cuervo Arcano | Vision nocturna y marca a los mobs cercanos | + Suerte | + Velocidad I | Gacha de Monturas |
| Golem de Piedra | Resistencia I | + Regeneracion I | + 2 corazones de absorcion | Mazmorra Minas Olvidadas (raro) |
| Zorro Espectral | Velocidad I | + Salto I | Velocidad II | Yeti de las Cumbres y Caras Voladoras (raro) |
| Dragoncito de Fuego | Resistencia al fuego | + Fuerza I | + Prisa I | Gacha de Monturas (epico) |
| Fenix | Te salva con poca vida (cada 10 min) | cada 7 min | cada 5 min | Gacha de Monturas (legendario) |
| Ghastito de Nube | Caida lenta | + Regeneracion I | + Suerte | Gacha de Monturas |
| Bombardero Musgoso | Resistencia I | + Fuerza I | + Prisa I | Gacha de Monturas |
| Canonero de Bolsillo | Fuerza I | + Prisa I | + Suerte | Gacha de Monturas |
| Zorro Encapuchado | Velocidad I | + Vision nocturna | + Fuerza I | Gacha de Monturas |
| Llamita Viajera | Salto I | + Suerte | + Resistencia I | Gacha de Monturas |
| Pequeno Hondero | Prisa I | + Velocidad I | + Suerte | Gacha de Monturas |
| Saqueador Elegante | Suerte | + Fuerza I | + Resistencia I | Gacha de Monturas |
| Brujita Estelar | Regeneracion I | + Resistencia al fuego | + Suerte | Gacha de Monturas |
| Cubito del Desierto | Resistencia al fuego | + Prisa I | + Resistencia I | Gacha de Monturas |
| Cubito de la Jungla | Salto I | + Velocidad I | + Fuerza I | Gacha de Monturas |
| Cubito Frondoso | Regeneracion I | + Prisa I | + Resistencia I | Gacha de Monturas |
| Cubito de Micelio | Regeneracion I | + Suerte | + 2 corazones de absorcion | Gacha de Monturas |
| Cubito de Pradera | Velocidad I | + Suerte | + Regeneracion I | Gacha de Monturas |
| Cubito de Sabana | Prisa I | + Resistencia al fuego | + Velocidad I | Gacha de Monturas |
| Cubito de Nieve | Velocidad I | + Resistencia I | + Suerte | Gacha de Monturas |
| Cubito de Pantano | Respiracion acuatica | + Regeneracion I | + Resistencia I | Gacha de Monturas |
| Honguito Errante | Regeneracion I | + Resistencia I | + Prisa I | Gacha de Monturas |

- **Uso:** `/mascotas` (alias en `commands.yml` → `/trigger mascota set 99`) abre un menú con botones *Invocar* y *Guardar*.
- **Niveles:** 1 nivel cada 25 mobs que mata el dueño con la mascota afuera, hasta 30. Nivel 30: más grande y con partículas.
- **Por dentro:** tener la mascota = permiso `astral.mascota.<id>` (23 IDs en `datapack-src/mobs/mascotas.py`); la elegida está en el puntaje `petsel`; los niveles en `plv_<id>`. Un controlador invisible (`astral_mascotas_control`) en un chunk del lobby siempre cargado atiende los pedidos de todos.
- Dar una mascota a mano: `lp user <jugador> permission set astral.mascota.<id> true`. Armado: `build/mascotas/comandos.txt`.

## Menús, bazar y subastas

- **Menú de comandos:** `/comandos` (o el libro abajo a la izquierda de `/menu`) lista los comandos para jugadores por tema, con para qué sirve y cómo se usa; los que no piden datos se usan con un clic. Se edita en `COMANDOS` de `datapack-src/menus.py`.
- **Menús de cofre (DeluxeMenus):** `/menu` (principal), `/mascotas`, y los que abren los vendedores: cada cofre de gacha (`dm open gacha_<x> <jugador>`: tirar x1/x10/x25/x50 y ver premios) y el aldeano *Bazar* (`dm open bazar <jugador>`: mercado, venta rápida, subastas e intercambio). Shift + clic al cofre de gacha sigue mostrando la vitrina. La garantía se ve en el menú con `%objective_score_{pity_rpg}%` (expansión ScoreboardObjectives de PlaceholderAPI).
- **Mercado y venta rápida:** EconomyShopGUI (`/shop`, `/sellgui`), con precios fijos.
- **Subastas (CrazyAuctions, `/ah`):** ítems únicos entre jugadores; publicar con `/ah sell <precio>` y el ítem en la mano. Aldeano *Subastas* (`astral_npc_subastas`).
- **Intercambio (AxTrade, `/trade <jugador>`):** cambio de objetos y oro cara a cara. Es la cuarta tarjeta del Bazar (antes era Órdenes de DonutOrders).
- EzAuction y RoyalBazaar (los que se habían elegido) no están en el catálogo de plugins de Aternos.
- Los 4 puestos con cofres y alquiler que hubo antes se sacaron (regiones `puesto1-4`, grupos y cofres borrados).

## Mazmorra: Minas Olvidadas (mundo `mina`)

Mundo vacío de Multiverse con el mapa `dungeon1-endlessxl.schem` (de terceros: **no está en el repo**, se sube directo a `plugins/WorldEdit/schematics/`) pegado con `//paste -o` (la esquina queda en -73 -55 -290). Dificultad difícil, sin mobs naturales, `keep_inventory` activado, protegido con WorldGuard.

- **4 salas** que se recorren con teletransporte: 1) Campamento Minero (mineros corruptos y esqueletos), 2) Lago Subterráneo (ahogados + mini jefe Capataz Ahogado), 3) Túneles de Soporte (arañas, esqueletos + mini jefe Gólem de Piedra Antiguo), 4) Salón del Guardián (jefe final con fases).
- Cada sala tiene un controlador invisible (`astral_mina_control_salaN`): al llegar un jugador larga las oleadas, cuando no quedan mobs pasa a la siguiente, y si la sala se queda vacía se reinicia sola. Con 2 o más jugadores aparecen mobs extra.
- **Cofre final:** materiales de élite, 2500$ y 25% de Chispa Astral. Se cobra una vez cada 30 minutos por jugador (permiso temporal `astral.mina.cd` de LuckPerms; el grupo default lo tiene en false para que funcione con OP, ver docs/MAZMORRAS.md); se puede volver a entrar sin premio. Después de 15 segundos vuelven al lobby.
- **Entrada:** vendedor `astral_npc_mina` en el lobby. Salir: `/spawn`.
- Todo sale de `datapack-src/mobs/mazmorra.py`; el armado (crear el mundo, pegar el mapa, poner los controladores) está en `build/mazmorra/comandos.txt`.

## Datapacks (`world/datapacks`)

Tienen que estar antes de generar un mundo nuevo, si no, no aparecen sus estructuras. Se suben con Files → `world/datapacks` → Upload → Files.

- **AstralRPG-Items.zip**: el nuestro. Tiene ítems, recetas, Forja Astral, guía, élites, taladros y motosierras.
- Dungeons and Taverns 5.2.0 y DnT Stronghold Overhaul 2.4.0: estructuras.
- Incendium 5.4.12: Nether.
- Stellarity 5.4.2: End. La 6.0.1 crasheaba en 26.1.2, por eso quedó la 5.4.2.

## Resource pack

- Hosting nuevo preparado: URL fija R2 `https://pub-5e0d1c63a1554ba7b8e33b038e1a06fe.r2.dev/AstralRPG-Textures.zip`. El servidor seguia usando GitHub raw segun la comprobacion de Claude, SHA-1 `19dddebabccf78aaa1518084f166b66139277003`; no se cambio en esta tanda.
- Es obligatorio (`require-resource-pack=true`).
- Incluye las texturas originales del dueño (`assets/astral`, `assets/armasrpg`), las armaduras de Mago, Berserker y Arquero, las texturas CC0 (créditos en `datapack-src/pack-source/cc0/CREDITOS.txt`), los taladros y motosierras, y los modelos de BetterModel.
- Despues de cambiarlo: commit y push, `python tools/subir_pack_r2.py` (boto3 y credenciales locales), verificar descarga publica, guardar URL fija R2 y SHA-1 devuelto en `server.properties` y reiniciar. `--dry-run` calcula el hash sin subir.

## Cómo cambiar cosas

Todo se genera con Python desde `datapack-src/`:

```
cd datapack-src
python gen_textures.py
python build.py
python build_pack.py pack-source
```

`gen_textures.py` solo hace falta si cambiaron texturas generadas (armaduras, recolores, CC0).

| Qué querés cambiar | Archivo |
|---|---|
| Materiales, drops de mobs, armaduras, armas, talismanes, lanzas, élites | `items.py` |
| Taladros y motosierras (niveles, velocidad, área, recetas) | `tools.py` |
| Qué textura usa cada ítem | `textures.py` |
| Lógica: hechizos, arcos, forja, guía, élites, área de taladros | `build.py` |
| Criaturas: modelos | `mobs/creatures.py` → `python mobs/build_models.py` |
| Criaturas: vida, drops, spawn | `mobs/mythic.py` |

Salida:
- `build/AstralRPG-Items.zip` (datapack).
- `build/AstralRPG-Textures.zip` (resource pack).
- `build/models/*.bbmodel` va a `plugins/BetterModel/models/`.
- `build/mythicmobs/{mobs,skills,randomspawns}/astral.yml` va a `plugins/MythicMobs/...`.

**Para subir cambios al servidor:**
1. Apagá el servidor.
2. Reemplazá los archivos.
3. Actualizá el sha1 si cambió el resource pack.
4. Prendé el servidor y mirá la consola por errores.

Si cambia un ítem que los jugadores ya tienen, subí `ITEM_VERSION` en `build.py`: los ítems viejos se actualizan solos al entrar.

## Comandos útiles (como OP o desde la consola, sin `/`)

| Comando | Qué hace |
|---|---|
| `op <jugador>` | Dar OP |
| `skills skill setlevel <jugador> <skill> <nivel>` | Poner nivel de AuraSkills (`mining`, `foraging`, `forging`, `sorcery`, `archery`, `fighting`) |
| `skills preset load legacy.zip` y `skills reload` | Volver a cargar Forging/Sorcery si se resetea AuraSkills |
| `function astral:admin/todo` | Te da todas las cajas de shulker con todos los ítems |
| `function astral:admin/kit_<nombre>` | Una caja: `materiales`, `berserker`, `mago`, `arquero`, `armas`, `especiales`, `herramientas` |
| `function astral:admin/materiales` | Dos de cada material |
| `trigger astral.guia` | Abre la guía (también Esc → Guía AstralRPG) |
| `mm mobs spawn astral_<id>` | Spawnear una criatura (ej. `astral_chocobo`, `astral_yeti`) |
| `mm mobs list` | Lista de criaturas cargadas (tienen que ser 34: 27 criaturas + 7 vendedores) |
| `bettermodel reload` | Recargar modelos (catalogo propio mas modelos privados; ver docs/TERCEROS.md) |
| `bolt edit add <amigo>` y clic en la caja | Compartir un cofre o shulker protegido |
| `bolt trust` | Confiar todas tus protecciones a un amigo |
| `bolt info` y clic | Ver de quién es una protección |

## Sistemas del juego (resumen)

- **Forja Astral:** abrí la guía al lado de una mesa de herrería (a 3 bloques o menos) y apretá Forjar. Saca los materiales del inventario y, si falta algo, avisa todo lo que falta junto.
- **Clases:** Berserker (Forja), Mago (Hechicería) y Arquero (Arquería). Cada una tiene 5 tiers de armadura y armas, y cada tier se hace con el anterior. Las armaduras tienen skins propias.
- **Arcos:** manteniendo clic derecho disparan solos.
- **Élites:** la dificultad sube con tu equipo y con los días (ver `BALANCE.md`).
- **Criaturas (MythicMobs):**
  - Hostiles con tier: Mapache Rabioso y Pinguino de Hielo (Lentitud, copos y frio visual sin dano extra).
  - Hostiles: espantapájaros, Armored Grub, araña y cara voladora.
  - Monturas, que nacen sin silla y se ensillan: chocobo, grillo, escarabajo, lagarto, ave y pterodáctilo.
  - Jefes: momia, yeti, gólem de forja, cangrejo y chamán.
  - Hay élites de 5 hostiles, con 2,5 veces la vida.
- **Taladros (Minería 5 → 40):** 9 niveles. Rompen 1x1, 2x1, 2x2, 3x3 y 4x4. Del nivel 3 en adelante son indestructibles.
- **Motosierras (Tala 5 → 32):** 5 niveles. Cortan 1, 2, 3 y 6 troncos, o el árbol entero.
- El área del taladro y la tala solo afectan bloques naturales. Esos bloques extra no dan experiencia de AuraSkills.

## Problemas conocidos y soluciones

- Avisos de MythicMobs sobre `ExampleQuest...`: son de los ejemplos que trae el plugin, no afectan nada.
- Aviso de Paper "4 releases behind": se queda en 26.1.2 a propósito, porque los plugins están probados ahí.
- Errores de GeoIP de AuthMe: no afectan.
- "Excediste la cantidad de registros" (AuthMe): limite de cuentas por IP. Subido de 1 a 3 el 08/11/2026 (`restrictions.maxRegPerIp: 3` en `plugins/AuthMe/config.yml`, luego `authme reload`) para amigos en la misma red.
- Contraseña rechazada en `/register` (AuthMe): el 30/11/2026 se aflojaron las reglas en `plugins/AuthMe/config.yml`: `minPasswordLength: 3` (antes 5), `allowedPasswordCharacters: '.*'` (antes solo ASCII: no dejaba tildes ni ñ) y `unsafePasswords` solo `help` (antes rechazaba 12345, qwerty, etc.). Luego `authme reload`. AuthMe igual no deja usar el propio nombre como clave.
- Error al entrar `Failed to decode packet 'clientbound/minecraft:cookie_request'`: era la sala de espera de Aternos con el server apagado. En Empower no pasa; si no conecta, revisar en el panel que diga Running y la consola.
- Si alguien no ve texturas: que acepte el resource pack al entrar. Si sigue igual, revisar que el sha1 coincida.
- Si aparece "Unknown skill": cargar el preset legacy de AuraSkills (ver comandos).
- El área de los taladros puede romper bloques dentro de una zona de WorldGuard si picás justo en el borde.
- WorldEdit: su "varita de navegacion" es la brujula (clic derecho teletransporta a los OP). Se probo cambiarla para el Tower Defence y no alcanzo; se dejo como estaba (`navigation-wand.item: minecraft:compass`).
- Consola y `execute console command` de Skript: `clear` es el de nonchat (borra el chat de todos) y `tp` el de Essentials. Usar `minecraft:clear` y `minecraft:tp`. Las funciones de datapacks si usan los de Minecraft.

## Servidor de prueba local

Para probar sin tocar el servidor hubo una copia del servidor (mismos plugins, sin economía) en la carpeta temporal de Claude. Esas carpetas se pueden borrar; se rearma bajando Paper 26.1.2 y los mismos plugins. El mundo de prueba es plano. Detalles en [GUIA.md](GUIA.md#6-servidor-de-prueba-local).

## Comandos de admin del lobby y la economía

| Comando | Qué hace |
|---|---|
| `eco give <jugador> <monto>` | Dar plata (`eco take` / `eco set` para sacar o fijar) |
| `lp user <jugador> meta setprefix 100 &b&l«ASTRAL»` | Dar un título (`meta removeprefix 100` lo saca) |
| `loot give <jugador> loot astral:item/<id>` | Dar cualquier ítem de AstralRPG |
| `mm egg give <jugador> astral_<montura> 1` | Huevo de montura o mascota (usar en el mundo, no en el lobby) |
| `crates forceopen <gacha_rpg\|gacha_monturas\|gacha_cosmeticos> <jugador>` | Tirada gratis |
| `mvtp <jugador> w:world` / `spawn` | Ir al mundo / al lobby |
| `mm mobs kill astral_npc_<nombre>` | Borrar un vendedor (se vuelve a poner con `build/lobby/comandos.txt`) |

## Estrella del Menu (slot 9)

Cada jugador recibe una Estrella del Nether **Menu Astral** en el slot 9 de la barra,
tambien en creativo y en arena. Clic derecho o izquierdo abre `/menu`, un cofre con
iconos vanilla, saldo y accesos a servicios. Ese slot queda reservado: si tenia un
objeto, se mueve a un slot libre del inventario; si el inventario esta lleno,
se suelta a los pies con todos sus componentes y cantidad. No se borra. La estrella se repone al entrar,
reaparecer, cambiar de mundo y cada 5 segundos. No requiere otro resource pack.

Generadores: `datapack-src/estrella_menu.py` y `menus.py`; `build.py` incorpora las
funciones `astral:menu_star/*` al datapack. Desde `datapack-src/`: `python estrella_menu.py`,
`python menus.py`, `python build.py`.

Subir `build/gameplay/astral_estrella.sk` a `plugins/Skript/scripts/astral_estrella.sk`,
`build/AstralRPG-Items.zip` a `world/datapacks/AstralRPG-Items.zip`, y los menus
`principal.yml` y `comandos.yml` de `build/menus/DeluxeMenus/gui_menus/` a la misma
carpeta dentro de `plugins/DeluxeMenus/gui_menus/`. Registrar `portales: {file: portales.yml}`
en `gui_menus` de `plugins/DeluxeMenus/config.yml` conservando las otras entradas.

**Apagar para reemplazar el datapack y volver a iniciar.** Luego `dm reload` y
`skript:skript reload astral_estrella` (usar el nombre completo evita el alias `sk`
de AuraSkills). El arranque ya carga el datapack; `minecraft:reload` solo si hace
falta recargarlo despues. Admin OP: `/estrella [jugador]`. La lista exacta y las
pruebas en juego estan en `build/gameplay/estrella-despliegue.txt`.

La proteccion cubre movimientos, drops, mano secundaria y ventas por inventario.
Las ventas directas `/sell`, `/sellall`, `/sellhand` y `/sellinventory` se redirigen
con un aviso a `/sellgui`, porque algunas variantes incluyen todos los slots.
`/ah sell` con la estrella seleccionada se cancela. La muerte quita la estrella de
los drops y del inventario antes de las tumbas; se entrega otra al reaparecer.
Revisar consola y comprobar estas interacciones en el servidor con AxTrade,
EconomyShopGUI, CrazyAuctions y AxGraves: las pruebas locales no sustituyen esa revision.


## Parkour y Arenas PvP

Los selectores `/parkour` y `/arenas`, sus aldeanos, llegadas OP y reglas salen de
`datapack-src/minijuegos.py` (listas `PARKOURS` y `ARENAS`). Regenerar con
`python menus.py`; incluye el Skript de gameplay actualizado, sin cambiar el resource pack.
Instalación, ZIP privados, coordenadas por revisar y pruebas en
[Parkour y Arenas](PARKOUR_Y_ARENAS.md). Lista exacta para el servidor:
`build/minijuegos/despliegue.txt`. Los mundos se instalan como destinos nuevos;
jamás se reemplaza `world`. Las arenas TFT requieren fijar su punto con OP antes de viajar.

## Tanda 1 instalada (10/11/2026)

Tanda 1 instalada por el responsable del despliegue, commit `0c4bb1b` (estado comunicado en el plan de Claude). Panel general en TAB, BetterHud apagado (`default-hud: []`); `/sb` persistente. Copias locales: `.local/deploy-backups/tanda1-20261110-1422/`. Lista: `build/deploy/tanda1.md`.

El resource pack se sirve desde R2: `https://pub-5e0d1c63a1554ba7b8e33b038e1a06fe.r2.dev/AstralRPG-Textures.zip`. SHA-1 instalado: `7a99922fb1734f4f80c64cee3f363a7b4d2404cb`.

La Galeria de Expediciones de la terraza fue borrada a pedido del dueno (3 aldeanos y 8 rotulos). `ambiente.py` ya no la recrea; se conservan los modulos de Expediciones, Bazar, Subastas y Herrero.

Tanda 2 preparada localmente, sin desplegar: `build/deploy/tanda2.md`. Requiere apagar para cambiar el datapack y comprobar el tope `settings.attribute.maxHealth.max` de `spigot.yml` (recomendado 1.000.000.000, minimo 13.125.000). No usar configs de servidores de prueba completas. Yeti de Cumbre corregido a 28 bloques de alto (`s=8`, `scale=12,727273`); chequeo de terreno en `build/deploy/tanda2.md`.

El dueno contrato el servicio pago **Respaldos Diarios** de Empower: cada 4 horas, fuera del servidor y administrado por Empower. En el panel hay un respaldo manual bueno del 10/11 (558 MB). Los backups del panel fallan con carpetas que cambian; `.pteroignore` en la raiz excluye `logs`, `cache`, `.cache`, `libraries`, `versions`, `crash-reports`. La tarea programada del panel "Backup diario" fallo en la prueba (0 MB); no contar con ella como respaldo valido.

Tanda 4a preparada, sin desplegar: [circuito privado y catalogo de las 17 mascotas nuevas](TERCEROS.md). Lista exacta de archivos, reinicio y reposicion de vendedores en `build/deploy/tanda4a.md`. El pack FINAL se toma del repositorio privado; no reemplazarlo por el ZIP publico al subir a R2.

## Correccion urgente del 11/11 (preparada, despliegue pendiente)

Mascotas: `<global.pet_owner>` no se resuelve en MythicMobs 5.13; dejaba la mascota
sin dueno y `ownerIsOnline` la retiraba. La invocacion ahora corre como el jugador
con `sudoskill` y `summonerIsOwner=true`, asignando su UUID sin un nombre global.
Los bonus usan los mundos reales `cumbre_hielo`, `forja_volcano` y `santuario_interstellar`.

En `plugins/WorldGuard/worlds/lobby/config.yml`, dentro de `mobs`, conservar
`block-plugin-spawning: false`. Claude ya aplico ese ajuste en el servidor segun
el diagnostico del pedido; comprobarlo al desplegar. Permite invocaciones de plugins
con la region protegida. `spawn_mobs=false` sigue evitando mobs naturales.
Una edicion con el servidor encendido requiere `wg reload`; el reinicio tambien la carga.
ClearLag debe conservar `CUSTOM` en `exempt-spawn-reasons` y la exclusion `clearlag_exclude`.

La Cumbre llega a `-25.6 33 -23.4` (yaw 49.9); el jefe recibe al grupo en
`-54.9 30 6.5` (yaw 45.7). Y30 tiene piso firme en el mapa local; Y52.7 era la
posicion de observacion del dueno. Yeti y cofre: `-101.8 30 56.9`.
El Yeti usa `s=4`, el doble del Ancestral, con `minecraft:scale=6.363636` y 14 bloques
de alto. Esto reemplaza el tamano de 28 bloques indicado en la nota historica de Tanda 2.
No instalar el apoyo antiguo propuesto a Y32 sobre esa ubicacion.

Entrega posterior preparada, sin desplegar: [yeti-bastones-guia.md](../build/deploy/yeti-bastones-guia.md),
con Tienda incluida en un solo reinicio. Sustituye el tamano anterior por 10 bloques
(`s=20/7`), frente a 7 del Ancestral. La caja conservadora de Cumbre usa
`minecraft:scale=6.199573`, cubre brazos y alto y deja altura sobrante por el
escalado uniforme vanilla. Bastones intersectan cajas completas. Los cinco guias
finales aparecen a 2 bloques del cofre; los seis peluches se corrigen al cargar.
Lobby sigue sin permitir colocarlos, incluso con OP/bypass.

El espadachin ya no forma parte de las apariciones; se conserva el modelo.
La muerte de criaturas usa `death` de BetterModel 3.6.0 (0.8 s, sin repeticion),
mas tinte y humo. NPC, mascotas, cofres y monturas conservan sus animaciones.
Archivos exactos, SHA-1 FINAL, tabla de todas las llegadas y reinicio:
[urgente-mascotas-texturas.md](../build/deploy/urgente-mascotas-texturas.md).
Las vistas CPU y el jugador NMS simulado no sustituyen la revision visual con cliente
ni la consola del servidor remoto.


Ajuste posterior del mismo 11/11: se anula la propuesta de apoyos en Tumba/Cumbre.
Los mobs y cofres usan piso natural, con rangos por sala en `mobs/salas_seguras.py`.
`arreglos-apoyos.txt` se elimina; no agregar bloques. Menu Astral conserva 14 accesos
mas Fragmentos y Duelos. Intercambio esta en Comandos y Peluches dentro de la Tienda.
El panel TAB reemplaza diarias por sala/oleada/restantes en las cinco mazmorras;
se elimina Rango del panel general. La bossbar PURPLE es independiente por sala,
cuenta vivos y pendientes, y se oculta durante el jefe o al salir. Los scores `ad.*`
se crean al cargar el datapack. Integrar las secciones de TAB conservando el resto.
Entrega unica vigente: `build/deploy/urgente-mascotas-texturas.md`; requiere un reinicio.

## Copias de mazmorras y parties (12/11/2026)

### Bordes de pelea (18/11/2026)

AstralParty **1.2.0** reemplaza los cuadrados de 1.1.0 (05173b7, no desplegada)
por rectangulos medidos en las copias de solo lectura del 18/11. Los controladores
conservan centro y activacion; el JSON versionado permite compilar sin mapas locales.
Cuadrados casi iguales (diferencia <=4): borde fijo de lado menor. Rectangulos
alargados: cuadrado del lado corto, centro acotado que sigue al jugador en el eje
largo, misma instancia y actualizacion desde 0,5 bloques. La recuperacion usa
siempre el rectangulo completo. Aviso a tres bloques, dano y buffer cero.

Bosque sala 1: **X1411..1495 / Z1512..1603**. Jefe: **X1543..1649 / Z1356..1425**.
Son cuatro bloques mas por lado que la envolvente interior de cada cerco real,
no respecto del controlador. El conteo cubre las esquinas y +70 Y con radios
**108 / 103**; la entrada/arranque siguen en 44. Las demas salas conservan el
radio previo cuando no se identifica un cerco cerrado claro. No confundir con
`spawn_bounds`, que solo define apariciones. Tabla completa y ocho diagramas:
[entrega](../build/deploy/party-bordes-18-11.md) y [medicion](../build/deploy/zonas-pelea-medicion-18-11.md).

Se conservan los controladores `.on` sin `.fin` entre oleadas; Infinita/Fosa usan
enemigos etiquetados vivos y ocultan el borde durante pausas sin enemigos.
Los caidos conservan camara y borde. Salir/cambiar mundo/morir/apagar libera el
borde; movimientos, perlas, empujes y desincronizacion recuperan el ultimo interior.

**Sin desplegar.** Requiere apagar y reiniciar para AstralParty.jar, ambos bosque.yml
y el complemento de tres funciones, con prioridad sobre el datapack principal.
No cambia resource pack ni scripts de Skript. Los TXT de WorldEdit retiran solo
las paredes de ambos cercos del Bosque y tienen inverso exacto con `set barrier`.
**Retiro pendiente de decision de Claude/dueno:** se detecto piso transitable fuera
del +4 y vacio, sobre todo al norte del jefe. No hay cierre natural certificado;
el borde protege durante la pelea, pero no evita caer ni protege entre combates.
No tocar barreras de otras mazmorras ni sustituir mundos.

Cada mazmorra tiene **6 copias** (`datapack-src/instancias.py`): `mina`, `mina_2` ... `mina_6`; igual `bosque`, `tumba`,
`cumbre_hielo`, `forja_volcano` (clones de Multiverse) y `santuario_azeroth`..`_6` (dimensiones del datapack, misma region).
- Entrada: los NPC y `/mazmorras` corren `mazentrar <jugador> <mazmorra>` (Skript `astral_mazmorras_copias.sk`, generado por
  `mazmorras_copias.py`). Si un companero de party ya esta en una copia, va ahi; si no, la primera copia vacia (hace 15 s o mas)
  y se lleva a los companeros de party que esten en el lobby. Sin copias libres: "Mazmorra ocupada".
- `/party invitar|aceptar|rechazar|salir|echar <jugador>`, `/party` para ver el grupo (hasta 6; solo memoria).
- Al ganar, el controlador corre `mazfin <mundo>`: 8 minutos despues los que sigan en esa copia vuelven al spawn.
- Las oleadas de tanda2 guardan su avance en el controlador de cada copia (`ad.q`/`ad.qm`/`ad.w`) y sus selectores usan
  `distance=0..` para no tocar otras copias. Pasos entre salas: `execute as <jugador> at @s run tp` (mundo propio).
- Prueba: `python tools/probar_copias_paper.py --java <java25> --base .local/testsrv`.

## Mazmorra Infinita (12/11/2026)

`datapack-src/infinita.py` -> `build/infinita/astral_infinita.sk`, `build/infinita/comandos.txt` y funciones `inf/*` del datapack.
- `/infinita` (o boton en /mazmorras, casilla 47): ventana de tier (I..V y V+) y de velocidad (Facil 4 s, Normal 3 s,
  Dificil 2 s, Pesadilla 1 s). Party junta; 6 salas `infinita` .. `infinita_6`; sin sala libre: "Mazmorra ocupada".
- 20 min en el tier elegido, despues +1 tier cada 10 min; aviso 5 min antes ("Te veo muy tranquilo, creo que podes dar
  mas pelea"). En V+ sigue: +25% vida y dano por subida. Un mob por jugador en cada aparicion; tope 10 + 8 por jugador.
- Mobs vanilla con el tier del datapack (`inf/apply/tN` = `mob/tN`): dano x tier en Skript, XP y nombre con vida.
  Creepers (algunos nucleares) con `mob_griefing false`; ningun mob lastima a otro. Morir = volver al spawn.
- Mapa: `doubledungeonspawn.schem` del dueno (privado en `.local/infinita-mapa`), pegado en (0,64,0) con
  `tools/pegar_infinita.py`; se suben sus 4 regiones a cada sala con el server apagado. Antorchas flotantes conservadas.
- Panel lateral por mundo (`panel_mundos.py`): infinita, mini juegos, arenas y survival; lobby con diarias.
- Prueba: `python tools/probar_infinita_paper.py --java <java25> --base .local/testsrv` (tiempos acortados).


Tren del lobby: AstralTrain 1.2.0 preparado, despliegue pendiente. Espera junto al
muro norte, cuenta 3 s, sale a 0.16 bloques/tick y teletransporta al llegar el frente
al muro sur; reaparece quieto sin regreso vacio. Actualizar solo JAR y train.yml,
conservar config de estacion y reiniciar. Valores del JAR salvo `viaje.manual: true`.
Lista exacta y verificaciones: [tren-lobby.md](../build/deploy/tren-lobby.md).
# Goblin Mercader: visitas de administrador (17/11, pendiente)

AstralDecor 1.18.0: `/astralmercader visita [jugador]` fuerza una visita real cerca
del jugador vivo en `world`, incluso en creativo. Solo OP; desde consola hay que
indicar un jugador conectado. Busca piso seguro, dura cinco minutos y conserva
stock individual por UUID. Si ya hay uno activo, avisa sin duplicarlo.
`/astralmercader irse` lo despide y limpia el stock de esa visita.

La visita natural sigue cada 40–60 minutos cerca de un jugador SURVIVAL en `world`.
`/mm mobs spawn astral_goblin_vendedor` crea una entidad sin visita: no habilita
comercio. Al hacer clic un OP recibe el comando correcto. La limpieza de entidades
viejas al cargar chunks anuncia el retiro a OP cercanos antes de borrarlas.

Entrega: [cascos, silencio y mercader](../build/deploy/cascos-silencio-mercader-17-11.md).
Incluye 48 iconos privados nuevos y mobs modelados silenciosos; los sonidos de
skills se conservan. Solo YAML: `mm reload`, sin reinicio, probar entidades nuevas.
JAR y FINAL requieren apagar/reiniciar; R2, servidor y cliente pendientes de Claude.
No reemplazar mundos. El principal documentado es Empower; Aternos es copia.

# Mascotas y decoraciones del oceano — 17/11/2026 (pendiente)

Entrega: [mascotas-oceano-panorama-17-11](../build/deploy/mascotas-oceano-panorama-17-11.md).
AstralProgression 1.1.0 protege mascotas por tag/ID, cancela dano y empujes,
y excluye mascotas y monturas con dueno de XP de combate y contadores de bajas.
Las monturas conservan su vulnerabilidad. AstralOceano 1.5.0 guarda barcos/texto
por volumen, fuera del mundo: [comandos](OCEANO_DECORACIONES.md).
AstralEfectos 1.3.0 ignora mascotas en el trazado del rayo.
FINAL con panorama propio y barril plano; requiere apagar y reiniciar.
Pendientes R2, instalacion y comprobacion visual/remota por Claude.

# Tanda XP y armas — 16/11/2026 (pendiente de despliegue)

Entrega exacta: [tanda-xp-cuchillo.md](../build/deploy/tanda-xp-cuchillo.md).
Generadores: `tanda_xp.py`, `build.py`, `build_pack.py`, `build_runtime.py`,
`lobby.py`, `menus.py`, `deploy_tanda_xp.py`. Requiere reinicio completo con
AstralDecor 1.11.0, datapack y FINAL privado nuevos; no reemplazar mundos.

Frasco Gigante da 550 puntos vanilla; Barril da 5.500. Clic derecho usa uno y
Shift + clic todos los de esa mano; stack máximo 16. No lanza botellas ni orbes.
Tienda: 25.000$, 220.000$ y Manzana de la Suerte 60.000$.
EconomyShopGUI gratuito abre `consumibles` de DeluxeMenus por el título reservado
`Astral - Consumibles`; registrar ese menú y comprobar libre el slot 43 de sección.

La manzana se come incluso con hambre llena. AstralDecor guarda el vencimiento
real en PDC `astral:suerte_hasta`, actualiza `astral.suerte` y la barra de acción.
Cada manzana suma cinco minutos al tiempo restante, incluso si el jugador sale, sin tope.
El maximo restante de la racha se conserva en `astral:suerte_total` para la barra.
AstralDecor 1.14.0 muestra porcentajes calculados y solo informa XP por chat a OP.
CrazyCrates usa cajas separadas `_suerte`: pesos raros, épicos y legendarios ×1,5
antes de normalizar. Resultan 15,34884%, 4,88372% y 0,69767% respectivamente;
comunes 55,81395% y poco comunes 23,25581%. La garantía sigue 87,5% épico y
12,5% legendario. No intervienen permisos ni el efecto Suerte de Minecraft.
La consola ejecuta `astralgacha jugador gacha cantidad garantia` internamente;
toma el efecto al comprar el lote y conserva la misma caja para sus llaves
diferidas. Las llaves antiguas y premios de ranking que abren CrazyCrates
directamente conservan su tabla normal: el beneficio aplica a compras del menú.

Cuchillos I–X: Combate, velocidad 3,0 y daño 53% de espada para DPS apenas menor.
Ballestas I–X: Puntería por tier y carga de 1,20 a 0,10 segundos; recetas encadenadas.
Lobby con Velocidad II. Mochilas: modelo común 3D y texturas por material;
se cambia solo `item_model`, conservando UUID y contenido del plugin.
Las texturas provisorias y su tamaño están listadas en la entrega; reemplazar PNG
en `datapack-src/pack-source/provisorias/` y regenerar ambos packs.

## Cocina (Crop & Kettle)

Crop & Kettle 1.3.12 por maybejake: integración preparada para Paper 26.1.2,
**sin desplegar**. Nuevos cultivos y más de cien recetas; olla = caldero + fogata.
Avances y recetario propios, más una entrada Cocina en la Guía Astral.
Los triggers y jugadores se filtran al survival (`minecraft:overworld`).
Es obligatorio mantener AstralProgression activo y añadir `cnk` a
`structure-namespaces` para cancelar sus estructuras fuera de survival.
Los tags load/tick se suman a Astral, sin `replace`. El parche del 17/11 retira
los accesos CNK/Smithed de pausa y acciones rapidas: solo queda Guia Astral.
Lista acumulada vigente: [pendiente-17-11](../build/deploy/pendiente-17-11.md),
con AstralDecor 1.15.0 y Destello por API en el mismo mundo. Despliegue y
confirmacion visual pendientes; causa del cartel remoto todavia no reproducida.
No copiar el datapack por cada mundo: en Paper 26.1 se instala una sola vez
en `world/datapacks/`. Requiere apagado y reinicio completo.
Archivos, hashes, pruebas, licencia y condiciones previas:
[crop-kettle.md](../build/deploy/crop-kettle.md). El FINAL es privado;
su publicación en R2 queda pendiente de permiso para redistribuir los assets.

## Monturas y Basura — 17/11/2026 (despliegue pendiente)

Entrega: [monturas-17-11](../build/deploy/monturas-17-11.md), acumulada en
[pendiente-17-11](../build/deploy/pendiente-17-11.md). AstralDecor 1.16.0 requiere reinicio.
Grillo, Chocobo, Escarabajo y Lagarto usan caballo nativo domado con silla real y propietario UUID.
Los huevos usados sobre bloques o lanzados al aire asignan el usuario exacto del evento;
las naturales nacen domadas sin dueno, y se reclaman al interactuar. No se usa NearestPlayer.
Las sillas virtuales anteriores se migran al primer uso. Gran Ave/Pterodactilo conservan BetterModel.
Lagarto permanece pacifico: WASD bajo agua, mirada para subir/bajar, espacio para subir y
respiracion acuatica durante la monta sumergida. Velocidad solicitada maxima: 0,65 bloques/tick;
falta medir desplazamiento real con cliente y revisar asiento/controles en el servidor remoto.
Mapache y Pinguino son hostiles; se conservan drops y apariciones. Probar con huevos nuevos:
las entidades ya existentes no cambian de especie base al recargar MythicMobs.

Solo Monturas: Basura 55%, Comun 20%, Poco comun 10%, Raro 11%, Epico 3,5%, Legendario 0,5%.
Basura es gris oscuro, sin estrellas llenas, al final de la vitrina; diez premios vanilla equiprobables.
Con suerte: 51,16279% / 18,60465% / 9,30233% / 15,34884% / 4,88372% / 0,69767%.
Garantia cada 40: 87,5% Epico y 12,5% Legendario; Basura no reinicia el contador.
Animales/mascotas: 35,81596% por tirada normal, 17,90798 esperados en 50 antes del pity.
Cuenta: 20×70/92 + 10×20/34 + 11×60/60 + 3,5×34/37 + 0,5×22/22.
Armas y Cosmeticos conservan sus pesos y archivos. La tabla historica comun 60%/poco comun 25%
de otras secciones ya no aplica a Monturas. No requiere cambiar el resource pack ni reemplazar mundos.

Estatuas del Santuario: correccion preparada en `mobs/tanda3a.yml`, instalable sola con
`mm reload`, sin reinicio. Las cinco bases pasan a IRON_GOLEM; el cangrejo se reemplaza
por `astral_estatua_coloso_musgoso` (modelo y escala 2.0 del jefe de Minas).
Conservar la Forja existente. Archivos y comandos de retiro/spawn en la entrega acumulada;
detalle en [MAZMORRAS.md](MAZMORRAS.md#estatuas-de-los-jefes-tanda-3a).

## Plugins en español (20/11/2026)

Todo lo que los plugins le dicen a los jugadores sale en español. Lo arma `datapack-src/traducciones.py`:

- **Traducidos por nosotros** (archivo entero en `datapack-src/traducciones/<Plugin>/`, se copia a
  `build/traducciones/plugins/` y se sube a `plugins/`): ClearLag (`messages.yml`), AxGraves (tumbas),
  AxTrade (intercambios), CrazyAuctions, CrazyCrates, Duels (`lang.yml`: desafíos, rondas, menús; la parte
  de kits personalizados, repeticiones y comandos de admin quedó en inglés), GriefPrevention, Sleep-Most y
  TrainCarts (boletos y destinos).
- **Ya traían español, solo se eligió el idioma** (parche sobre la config del servidor): AuthMe
  (`messagesLanguage: es`, `perPlayerLocale: false`), EssentialsX (`locale: es`), Bolt, nonchat,
  AuraSkills (`default_language: es`, más 38 textos de menús que le faltaban al español) y SkinsRestorer.
  EconomyShopGUI ya estaba en español.
- **Textos dentro de configs**: menús de CrazyAuctions y CrazyCrates, nombre de mundos y prefijo de AxGraves,
  títulos AFK de ClearLag. ClearLag usa `countdown-use-formatted-time: true` para decir "10 minutos".
- **WorldGuard**: `deny-message`, `entry-deny-message` y `exit-deny-message` en el `__global__` de cada mundo
  (`build/traducciones/comandos.txt`). Un mundo nuevo necesita esas tres líneas.

Para rehacerlo: bajar las configs del servidor a `.local/traduccion/orig/<Plugin>/...` (misma ruta que en
`plugins/`), correr `python traducciones.py --parchar` y subir `build/traducciones/plugins` y
`.local/traduccion/subir` (esta última fuera del repo porque las configs pueden tener claves). Reiniciar.
Si se actualiza un plugin y trae textos nuevos, aparecen en inglés hasta sumarlos al archivo traducido.
Respaldo de los originales del 20/11: `.local/traduccion/orig/`.


## Mascotas comerciables ? 07/12/2026 (privado, sin desplegar)

AstralMascotas 1.0.0: objetos con UUID, rareza, nivel 1..100 y XP en PDC; menu `/mascotas`
con hasta 54 mascotas, una activa. Izquierdo invoca/guarda; derecho o Shift devuelve
el objeto para `/ah sell`. Atributos en todos los mundos; XP de AuraSkills (tipo 100%,
otros 33%), habilidades al 1/25/50 y evolucion visual al 100. Conserva modelos y seguimiento.

Privado por defecto, solo ByTrainx. OP: `/mascotasnuevas privado|publico`,
`/mascotaadmin dar <id> <nivel> [jugador]`, `/mascotaadmin xp <cantidad>`.
Abrir solo con OK del dueno. La migracion por permiso ocurre una vez al habilitarse
para cada jugador y conserva su numero anterior de nivel (maximo 30), con XP 0.
Los demas siguen con el sistema anterior durante el piloto.

Generar `mascotas_hypixel.py --jdk <bin Java25>`, `build.py`, `mobs/mascotas.py`,
`lobby.py`, `regen_fuera_pelea.py` y `deploy_mascotas_hypixel.py`.
Ensayo: `tools/probar_mascotas_hypixel_paper.py` (Paper local, dos clientes y subastas
con `--auctions <CrazyAuctions.jar>`). Las horas 25/112.5 usan una referencia de
1 XP Aura/s: calibracion de ritmo real y revision visual/remota pendientes.
Entrega, hashes, diferencias de balance y pasos: [mascotas-hypixel-07-12](../build/deploy/mascotas-hypixel-07-12.md).
Requiere reinicio y complemento de Defensa/suerte con prioridad final. No cambia
pack de texturas ni mundos. No desplegado ni anunciado en Discord.
