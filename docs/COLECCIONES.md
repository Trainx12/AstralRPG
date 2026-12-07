# Colecciones y Bestiario — E2

AstralColecciones 1.0.0, Paper 26.1.2 / Java 25. Preparado localmente; instalación y
prueba del dueño pendientes. Privado para ByTrainx por nombre (cuenta offline existente)
hasta `/colecciones publico si`; solo permiso `astral.colecciones.admin` (OP por defecto)
puede cambiar el interruptor. Un OP distinto no obtiene acceso durante el piloto.
El interruptor se guarda en config. No anuncia al servidor ni a Discord.

Fuente: `datapack-src/colecciones.py`, `runtime/AstralColecciones.java`.
Generar con `python datapack-src/colecciones.py --jdk <bin-java25>`.
Los cambios de E2 se superponen al final de E1. El generador conserva el menú de E1
existente y exporta su variante a `build/colecciones/principal.yml`. La Guía también
conserva su hook al regenerarse con `guia_cofre.py`. No se regeneran datapacks ajenos.

## Contadores y retroactividad

El catálogo entregado está en `build/colecciones/catalogo.yml`: minerales (menas normal
y profunda sumadas; oro también Nether), escombros, amatista y obsidiana; doce familias
de madera; cuatro peces y capturas; siete drops vanilla; fragmentos/esencias/núcleos
del registro Astral; ocho cultivos. Criaturas de pesca específicas quedan para E5.

Al cargar al jugador habilitado, cada ID vanilla sin marca de migración recibe
`max(contador previo, suma de Statistic Bukkit correspondiente)`. Se guarda la marca
por ID junto con el contador, sin volver a sembrar al reconectar. Mineral/madera usan
MINE_BLOCK, peces/drops/cultivos PICKUP, capturas FISH_CAUGHT y bestiario KILL_ENTITY.
Las bajas históricas vanilla pueden incluir mobs que plugins crearon con esa especie:
Minecraft no guardó su ID Mythic histórico y no permite separarlos después.

En vivo se agregan deltas `newValue - previousValue` de eventos de estadística sin
cancelar, sin volver a sumar el total. Las bajas se cuentan exclusivamente por muerte,
identificando el ID Mythic antes de que se retire su registro; no se cuenta también
el evento KILL_ENTITY. Los drops propios se identifican por `astral.id` en los datos
del objeto recogido, no por el nombre visible. No se inspecciona NBT de jugadores en golpes.
PICKUP mide recogidas, como la estadística histórica: incluye objetos soltados y recogidos
otra vez. No es un registro de procedencia de recursos ni de producción neta.

Para Minas/Bosque se usa el ranking disponible, no una equivalencia inventada de XP:
`semilla = max(0, astral.rk.sem::<minas|bosque>::<uuid>)`, una sola vez, en las colecciones
generales `minas_astrales` y `bosque_astral`. Es un **mínimo** de la semana que aún existe,
no un total desde el inicio. No se reparte entre materiales porque no existe ese desglose.
El puente se ejecuta cinco segundos después de entrar; `rk_sumar` también siembra el
valor anterior antes del primer bloque vivo y luego agrega exactamente su cantidad.
Las colecciones generales y las de materiales son logros distintos; no sumarlas para
estimar un total global (pueden representar el mismo bloque).

Mythic, ancestrales y jefes externos cuentan desde la instalación. Los rankings no
conservan bajas históricas individuales de estos IDs: no se convierten tiempos de
Trainx ni récords de grupo en bajas inventadas. Empress, Shulking y Hovering Inferno
usan tags existentes; monturas, mascotas, NPC e invocaciones no dan progreso del bestiario.

## Niveles, premios y combate

Diez niveles de colección: 50, 100, 250, 1.000, 2.500, 5.000, 10.000, 25.000, 50.000,
100.000; diamante/esmeralda dividen por 10; escombros por 50; amatista/obsidiana,
peces, capturas y drops vanilla por 5; drops propios por 10. Se entrega plata
`100 × nivel` en cada nivel nuevo, también retroactivo (5.500 al completar una colección).
En esta tanda se elige plata como premio de nivel; no se acumula otro bonus genérico
de Fortuna/daño. Las recetas específicas se conectan con E5–E7 mediante API/evento;
no se implementan esas tandas ahora. Al nivel 10 se desbloquea «Coleccionista de X».
La plata pendiente se acumula, Vault la paga al abrir o cada minuto; si falta proveedor
queda pendiente. La subida en vivo avisa con título breve, sonido y chat solo al jugador.

Bestiario: 1, 10, 50, 100, 250, 500, 1.000, 2.500, 5.000, 10.000, 15.000, 25.000,
50.000, 75.000 y 100.000 bajas. Cada nivel suma 1% de daño y 1% de Defensa contra
ese tipo, hasta 15%; al máximo, «Azote de X». No cambia tier, x5, renacimiento ni
vida de mobs. Daño saliente `× (1 + nivel/100)`; Defensa efectiva
`D' = D × (1 + nivel/100)`, con D del scoreboard `astraldef`.
Para conservar la curva Hypixel se multiplica el golpe entrante por
`(100+D)/(100+D')`, que conmuta con el factor defensivo actual `100/(100+D)`.
Defensa cero no obtiene reducción gratis. PvP, eventos cancelados y mundos registrados
de arenas/parkour quedan fuera del bonus. No se escala una segunda vez por tier.

El mapa de estados por UUID contiene contadores y niveles cacheados: el golpe consulta
el nivel en O(1), sin recalcular umbrales. La identidad de entidades se cachea y se retira al morir
o descargar chunks. No hay recorrido global por tick; un guardado cada minuto.

## Menús, títulos, API y persistencia

`/colecciones` abre seis categorías ilustradas; `/bestiario` abre su lista paginada.
El marco reutiliza arte propio del Atlas, fuente independiente `astral:e2`, tarjetas
recortadas en modelos de 72px y barras de progreso con premios en cada ficha.
Shift + clic izquierdo en Guía dentro de `/menu` y en la primera tarjeta de Guía
abre E2. No habilita acceso mediante permisos de OP mientras el interruptor esté privado.

`/titulos`, `/titulo` y `/trofeos` agregan enlaces personales para títulos desbloqueados;
`/colecciones titulo <id>` o `/titulo e2_<id>` equipa mediante LuckPerms, prioridad 100,
retirando prioridad 110 y el marcador de título semanal. `/titulo quitar` existente
lo retira. No crea permisos permanentes que pudieran dejar E2 visible al cerrar el piloto.

API pública estática (hilo principal): `AstralColecciones.add(Player, id, cantidad)`
devuelve false si no está disponible; `count(Player,id)` y `level(Player,id)` consultan
el estado conectado. IDs iguales al catálogo. No sumar por API un evento vanilla ya
cubierto por el runtime. `UnlockEvent` expone player, collection, level y se emite por
cada nivel ganado, incluida siembra. Consumidores tardíos deben consultar `level`,
no depender únicamente del evento. No incluye clases de E3–E7 ni recetas ficticias.

Datos `plugins/AstralColecciones/players/<uuid>.yml`: carga asíncrona; hasta que termina
no se concede acceso. Si un archivo está corrupto se bloquea ese jugador y se registra
el error, sin sobrescribirlo con cero. Guardado con snapshot en hilo principal,
escritura en un ejecutor único y reemplazo atómico, al salir/cerrar, cada minuto y al
sembrar. Se espera al ejecutor al apagar. Conservar backups de estos datos.
Un cierre abrupto puede perder el último minuto; Vault y YAML no comparten una
transacción: un fallo eléctrico justo entre pago y guardado puede repetir ese pago.
La reconexión y el apagado normales guardan el contador y los premios pendientes.

Entrega, destinos, comandos y prueba manual: [e2-colecciones](../build/deploy/e2-colecciones.md).

Ensayo local final: Paper 26.1.2, MythicMobs 5.13.0, Skript 2.17.1 y Vault real
con proveedor simulado; dos clientes y reconexión. 34 comprobaciones sin fallas;
1.000 eventos en 10 ms. Incluye siembra con estadísticas falsas, contador exacto
al reconectar, privacidad/admin, daño/Defensa/tope 15%, ID Mythic separado, menú,
ranking idempotente y pagos exactos sin repetir. Los hooks E2 de Skript cargaron
sin errores. Reporte y hash del JAR en `build/colecciones/pruebas.json`.
