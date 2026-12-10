# E10: Libro del Cronista y ruinas

AstralLore 1.1.3, Paper 26.1.2 / Java 25. Generador:
`python datapack-src/lore_exploracion.py --jdk <bin Java25>`.
Entrega: [e10-lore](../build/deploy/e10-lore.md). No desplegado.

`/lore` abre el panel de Antigravity en seis filas: ilustración izquierda libre,
nueve páginas por hoja a la derecha, cinco hojas. Un clic abre un libro vanilla
de lectura con el texto corto; las páginas desconocidas muestran ??? y una pista.
`/lore atlas`, `/lore historia`, `/lore comprobar` y `/lore premios` completan el acceso.
El fondo no contiene los iconos: son objetos reales con item_model en los slots
del manifiesto E10. No se generó arte nuevo.

Privado por defecto, sólo ByTrainx por UUID configurado/nombre. Ser OP no habilita
el juego a otras cuentas. `/lore publico si|no` requiere `astral.lore.admin` (OP).
La apertura no cambia el interruptor de Accesorios E7: hay que habilitar ambos
para que otras cuentas cobren. No hay anuncios globales ni Discord en piloto.

El estado vive en `plugins/AstralLore/data.yml`, por UUID: páginas, Atlas, acertijos,
etapa y decisiones. Guardado sincrónico con reemplazo atómico cuando el filesystem
lo permite. Una falla de lectura/escritura bloquea E10; no reinicia datos corruptos.
Respaldar esa carpeta antes de instalar. No toca scores aq.*, diarias ni renacimiento.

## Páginas y ubicaciones

Las 40 páginas originales están en `datapack-src/lore_paginas.json`, basadas en
HISTORIA.md, CRONISTA.md/CRONISTA_01_12.md y los nombres vigentes de jefes.
Es un relato complementario, sin cambiar capítulos ni atribuir una derrota no ocurrida.
Los nombres de zona son orientación editorial: los mundos reales se registran al instalar.

No se activan coordenadas supuestas. `/lore poner <n>` registra el bloque que el admin
mira (atril, cartel o cabeza, alcance cinco bloques); no crea ni consume bloques.
`/lore quitar <n>` borra sólo esa ubicación. La misma página se replica por coordenada
en las seis copias conocidas de cada mazmorra: `copies` usa instancias.py, incluido
el nombre Bukkit `world_minecraft_santuario_azeroth`. Reindexa cuando carga un mundo.
Para los marcadores de mazmorra, registrar el mundo base. Los bloques decorativos
correspondientes deben existir en todas las copias: el plugin no construye.

Propuestas iniciales de **sectores**, no bloques certificados para instalar a ciegas:

| Páginas | Sector conocido / referencia | Trabajo del dueño |
|---|---|---|
| 1–7 | Refugio/lobby; NPC de Portales documentado cerca de `124.472 100 193.529` | Elegir siete atriles/carteles alrededor de los NPC, sin moverlos |
| 17–19 | Bosque Sombrío, salas existentes | Elegir tres rincones transitables fuera de los combates |
| 20–22 | Tumba del Rey de Arena, salas existentes | Elegir tres bloques decorativos accesibles |
| 23–25 | Minas; Campamento `10.5 -45 -124.5`, Lago `19.5 -39 -158.5` (mobs/mazmorra.py) | Revisar esas zonas y elegir tres bloques seguros |
| 26–28 | Cumbre; llegada `-25.6 33 -23.4`, final `-101.8 30 56.9` (SERVIDOR.md) | Elegir tres puntos fuera del área del Yeti/cofre |
| 29–30 | Corazón de la Forja, mapa existente | Elegir dos puntos sin lava ni mecánicas |
| 33–35 | Santuario Azeroth, cinco ecos y final | Revisar recorrido vigente y elegir tres bloques; no usar Interstellar viejo |

Quedan **para ubicación del dueño**: 8–12 (Survival), 13–16 (costa/Océano/Fosa),
31–32 (Nether), 36–37 (End), 38–40 (Survival junto a ruinas).
El Océano regenera cada 72 h y prohíbe carteles/aire: preferir Fosa estable o una
cabeza/atril de plantilla persistente autorizada; no desactivar sus restricciones.
No mover marcadores al publicar sin conservar los datos de quienes ya los encontraron.

## Las seis ruinas existentes

Se usan los schematics propios de Antigravity, sin regenerar construcciones.
Las rutas locales exactas son `datapack-src/pack-source/arte_sistemas/ruinas/<id>.schem`.
Destino de cada una: `plugins/WorldEdit/schematics/<id>.schem`.
Para colocarlas, el dueño elige terreno en **world**, a más de 512 bloques del spawn,
sin claims, caminos ni construcciones existentes. Copiar el schematic y usar
`//schem load <id>`, `//paste -a` **sin rotación**, atendiendo al origen del archivo;
verificar primero su JSON y el origen que WorldEdit muestra. Registrar el bloque
que corresponde al local `(0,0,0)` con `/lore ruina <id>`. No se pega desde el plugin.
La colocación es manual y debe respetar WorldGuard/GriefPrevention. Proteger todo
el volumen con WorldGuard: E10 sólo protege los puntos indexados frente a romper,
explosiones y pistones. No constituye un plugin general de protección de terrenos.

| ID | Huella X/Y/Z | Sello individual |
|---|---|---|
| observatorio | 13/11/13 | Tres pedestales, estado 2 de 0–3 |
| cripta | 11/10/13 | Tablillas R → G → K; error reinicia |
| pozo_mareas | 13/10/13 | Tres compuertas abiertas (1) |
| santuario_brasas | 11/11/13 | Tres brasas encendidas (1) |
| jardin_eco | 15/11/15 | Cuatro campanas 1 → 2 → 3 → 4; error reinicia |
| umbral_vacio | 13/12/15 | Cristales 1 este, 2 norte, 3 oeste |

Los puntos vienen de `arte_sistemas/manifiesto.json`. Los clics simulan el estado
individual por chat/sonido; no cambian agua, fuego, orientación ni inventario de
un cofre compartido. Los acertijos de secuencia siguen la misma mecánica de E8,
sin tocar ni exigir la activación pública de AstralMazmods.
Un cofre paga a cada jugador que abrió su sello una sola vez por UUID mediante E7.
Descubrir por cercanía (20 bloques del origen, máximo una revisión por segundo de
movimiento) o por interacción agrega la ruina al Atlas. Primera: título de pantalla
Explorador; las seis: Cartógrafo Astral. Persisten como logros del Atlas; falta su
integración opcional a la galería de títulos equipables (no se reemplazan prefijos).
No hay tarea por tick ni recorrida global de entidades/jugadores.

## Premios y E7

Se usa la línea `cronista` **ya registrada** en E7, origen `exploracion:paginas`:

| Requisito | Item E7 | Clave de reclamo E7 |
|---|---|---|
| 10 páginas | cronista_1 | lore:paginas:10 |
| 20 páginas | cronista_2 | lore:paginas:20 |
| 30 páginas | cronista_2 | lore:paginas:30 |
| 40 páginas | cronista_3, legendario | lore:paginas:40 |
| Cada ruina resuelta | cronista_1 | lore:ruina:<id> |

Las dos copias de etapa 2 son intencionales: E7 admite combinarlas. E10 no modifica
los bonus, Poder Mágico ni rarezas del catálogo. Su API pública `reward` conserva
el registro idempotente y rechaza inventario lleno/sistema deshabilitado. No se
marca como perdido un premio pendiente. `/lore premios` vuelve a comprobar los
cuatro hitos; el cofre vuelve a comprobar el suyo. El mensaje de rechazo agrupa
las causas porque la API existente devuelve booleano. La durabilidad del premio
hereda el guardado PDC/playerdata de E7, sin prometer transacciones distribuidas
ante cortes en medio de un guardado de Minecraft.

## Cinco misiones nuevas del Cronista

Acceso desde su menú existente y `/lore historia`, independiente de capítulos/diarias.
Registrar los dos NPC ya existentes mirando a cada uno: `/lore npc cronista` y
`/lore npc herrero`. Se guardan UUID exactas y se conserva su interacción original.
Si MythicMobs recrea el NPC con otro UUID, repetir el registro; no buscar por nombre.

1. **Tinta dispersa**: decisión recordar/proteger en diálogo con opciones clicables,
   encontrar tres páginas y comprobar.
2. **La voz de las piedras**: resolver una ruina y comprobar.
3. **Metal con memoria**: hablar con el Herrero registrado; diálogo del margen sin firma.
4. **El primer Guardián**: usar `/lore duelo` en supervivencia en un lugar despejado.
   El centro se guarda donde se invoca; la arena antigua no determina la distancia.
5. **La página que sigue**: vencer el Eco, volver a seis bloques del Cronista y decidir
   guardar el original/compartir copias. Ambas decisiones quedan registradas y tienen respuesta propia.

Eco del primer Guardián usa el modelo `astral_eco_primer_guardian` de Antigravity
sobre su entidad zombie silenciosa. Instalar `build/lore/lore-skills.yml` en
`plugins/MythicMobs/Skills/lore-skills.yml`: aplica el modelo y anima `eco_astral`
cada ocho segundos, sin alterar la escala ni las reglas individuales del duelo. Salud `escala.VIDA_REF[tier]`, daño `DANO_GOLPE_JEFE[tier]`; tier de
`astral.wt`, 1..10. Renacimiento máximo a 32 bloques: vida ×(1+N), misma clave/modificador
`astral:renac` de AstralProgression para evitar duplicarlo. El daño de renacimiento
lo aplica AstralProgression; sin ese plugin se aplica ×(1+0,5N) en E10.
No inventa otra curva ni suma cinco tiers. Topes de atributos en spigot.yml como
el resto de Astral: si la vida queda recortada se cancela el duelo.

Sólo un duelo activo por jugador, hasta 180 s. El Eco sólo ve/ataca al dueño del encuentro,
se oculta con hideEntity a las demás cuentas y no permite daño de terceros.
No da drops ni XP vanilla. Morir, salir, alejarse más de 48 bloques del origen o apagar limpia
la entidad; al cargar chunks también se retiran ecos huérfanos. No cambia el mundo,
no genera otra dimensión ni obliga a renacer. Tras retirarse puede reintentarse.
El duelo actual debe probarse en una sala aislada: modelo, coreografía y cliente
visual siguen pendientes. No representa una nueva mazmorra pública terminada.

Desde 1.1.3 los puntos indexados consumen el clic en prioridad LOWEST, antes del uso
vanilla protegido, sin activar bloques compartidos. Las seis regiones pueden usar
los comandos de `build/mazmods/ruinas-worldguard.txt`; no se habilita construcción.
El Eco conserva exclusión de ClearLag, no desaparece por distancia vanilla y la
limpieza de ChunkLoad sólo elimina ecos huérfanos. El servidor debe conservar
CUSTOM en ClearLag y permitir apariciones de plugins en WorldGuard.

## Verificación

`python tools/probar_lore_paper.py --java <java25.exe> --base .local/testsrv --node <node.exe> --node-modules .local/asw-test/node_modules`

El harness usa Paper 26.1.2, dos clientes de protocolo, Accesorios/Colecciones reales,
Vault/Essentials, Skript, AuraSkills y MythicMobs locales. Comprueba privacidad, GUI,
páginas, seis sellos, premios E7 y no duplicación, cinco misiones, duelo, retirada,
reinicio y datos corruptos. El cliente visual, WorldEdit real y el servidor remoto
requieren revisión del dueño. Resultado final local: **72 controles de runtime,
15 de entrega y siete accesos de generadores, sin fallas**. Incluye dos reinicios,
persistencia de E7, UUID de página/ruina, privacidad y rechazo de YAML corrupto sin
sobrescribirlo. El timeout de 180 s se revisó en código; no se esperó ese plazo
en el harness. No certifica el combate del conjunto remoto ni su consola.

El FINAL remoto no está verificado: sólo se genera un delta público propio. La
herramienta `tools/preparar_lore_final.py` exige SHA-1 de base y salida nueva en .local,
conserva todas sus entradas y añade una referencia `astral:e10` a la fuente. No sube a R2.
