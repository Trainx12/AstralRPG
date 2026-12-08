# Animaciones de la Expansión 12/2026 y Arte Menor Pendiente

Entrega **solo de arte y animaciones** (sin cambios de mecánicas, MythicMobs ni plugins).
Referencia de tiempos (20 ticks = 1,0 s) para que Codex (`cola-e15`) conecte y sincronice los ataques, avisos y displays en MythicMobs / plugins.

- Todos los modelos conservan exactamente sus IDs, `b_astral_hitbox`, `mtag_nombre`, tamaños jugables y nombres de animaciones previos.
- Convención BetterModel: `idle`, `walk` y `swim` usan `loop=loop`; todos los ataques, `hurt`, `spawn`, `enrage`, `trepar`, `saludo`, `hablar` y `death` usan `loop=once` (reproducibles con `state{s=<clip>} @self` sin quedarse trabados).
- Las rotaciones animadas son deltas sobre la pose base del hueso (igual que `astral_capitan_vacio`), evitando doble rotación en BetterModel.
- Vista previa de fotogramas clave de ataques de jefes: `build/previews/arte-animaciones.png`.

## 1. Catálogo de Animaciones por Mob (17 modelos)

### `astral_rey_colmena` (E4 · jefe_caza)
- Archivo: `build/models/astral_rey_colmena.bbmodel` | Cubos: 261 | Huesos: 23 | Modelo: 5.97×3.07×4.69b | Hitbox: 3.25×2.75×3.0b

| Animación | Loop | Duración (s) | Duración (ticks) | Tick de impacto | Uso / descripción |
|---|---|---:|---:|---:|---|
| `idle` | `loop` | 2.60 | 52 | — | Respiracion corporal, abdomen de panal pulsante, cabeza escaneando y queliceros alternos. |
| `walk` | `loop` | 1.00 | 20 | — | Marcha aracnida pesada en 8 patas de 2 tramos, rebote corporal y contrapeso de abdomen. |
| `attack` | `once` | 0.90 | 18 | t10 | Levanta patas delanteras y cuerpo (wind-up) y aplasta mordiendo con queliceros. |
| `hurt` | `once` | 0.40 | 8 | — | Retroceso brusco hacia atras, cabeza hundida y patas delanteras replegadas. |
| `spawn` | `once` | 1.60 | 32 | — | Emerge desde el suelo desplegando las 8 patas, se alza y chasquea mandibulas. |
| `trepar` | `once` | 1.40 | 28 | t16 | Se incorpora vertical en pose de trepar muro, patalea rapido subiendo y lanza lluvia desde arriba. |
| `telarana` | `once` | 1.20 | 24 | t13 | Agacha el cefalotorax, infla el abdomen de panal y lanza rafaga de telarana. |
| `salto_colmena` | `once` | 1.30 | 26 | t17 | Se agazapa comprimiendo patas, salta alto en arco y cae aplastando en area. |
| `enjambre` | `once` | 1.50 | 30 | t16 | Eleva e infla el abdomen temblando y se abre de golpe soltando crias. |
| `enrage` | `once` | 1.60 | 32 | t15 | Fase 2: se agazapa temblando, se yergue agitando las 4 patas frontales y ruge abriendo queliceros. |
| `death` | `once` | 1.20 | 24 | — | Se encoge en espasmo, curva las 8 patas hacia adentro y cae boca arriba. |

### `astral_lobo_eclipse` (E4 · jefe_caza)
- Archivo: `build/models/astral_lobo_eclipse.bbmodel` | Cubos: 161 | Huesos: 11 | Modelo: 1.82×3.3×5.66b | Hitbox: 2.25×3.0×3.5b

| Animación | Loop | Duración (s) | Duración (ticks) | Tick de impacto | Uso / descripción |
|---|---|---:|---:|---:|---|
| `idle` | `loop` | 2.80 | 56 | — | Respiracion profunda del pecho, cabeza acechando, mandibula jadeante y cola ondeando. |
| `walk` | `loop` | 0.95 | 19 | — | Trote lupino depredador con rebote de hombros, balanceo y cola fluida. |
| `attack` | `once` | 0.85 | 17 | t9 | Se retrae sobre cuartos traseros abriendo fauces y se lanza en mordida con zarpazo. |
| `hurt` | `once` | 0.40 | 8 | — | Sacudida lateral hacia atras con gruñido breve y cola replegada. |
| `spawn` | `once` | 1.60 | 32 | — | Surge desde agazapado de sombra, sacude la melena y lanza un gruñido inicial. |
| `aullido` | `once` | 1.50 | 30 | t12 | Se sienta atras, eleva pecho y cabeza al cielo abriendo mandibula en aullido eclipse. |
| `zarpazo_eclipse` | `once` | 1.15 | 23 | t10, t15 | Doble zarpazo cruzado: se para en dos patas, desgarra con izquierda (t10) y remata con derecha (t15). |
| `embestida` | `once` | 1.10 | 22 | t13 | Se agazapa como resorte, acelera en carrera baja y embiste con impacto frontal. |
| `enrage` | `once` | 1.60 | 32 | t16 | Fase 2: tiembla agazapado, se alza rugiendo con garras abiertas y golpea el suelo. |
| `death` | `once` | 1.10 | 22 | — | Tambalea hacia atras, ceden las patas delanteras y cae de costado con fauces abiertas. |

### `astral_senor_brasas` (E4 · jefe_caza)
- Archivo: `build/models/astral_senor_brasas.bbmodel` | Cubos: 167 | Huesos: 8 | Modelo: 4.33×4.83×1.48b | Hitbox: 3.0×4.12×2.0b

| Animación | Loop | Duración (s) | Duración (ticks) | Tick de impacto | Uso / descripción |
|---|---|---:|---:|---:|---|
| `idle` | `loop` | 3.00 | 60 | — | Respiracion pesada de horno, nucleo de magma latiendo y puños colosales balanceando. |
| `walk` | `loop` | 1.30 | 26 | — | Marcha sismica de golem con rebote fuerte, giro de torso y brazos pesados. |
| `attack` | `once` | 0.95 | 19 | t10 | Carga el puño derecho girando el torso hacia atras y descarga un derechazo aplastante. |
| `hurt` | `once` | 0.45 | 9 | — | Retroceso macizo de roca con brazos abriendose brevemente por el golpe. |
| `spawn` | `once` | 1.80 | 36 | — | Erupciona saliendo desde abajo, se endereza y choca los puños incandescentes. |
| `golpe_magma` | `once` | 1.25 | 25 | t15 | Alza ambos puños sobre la cabeza (wind-up) y los estrella contra el suelo (t15, igual a SLAM_IMPACTO). |
| `escudo_brasas` | `once` | 1.35 | 27 | t8, t20 | Cruza ambos brazos cubriendo el nucleo (escudo activo t8) y los abre en onda de fuego (t20). |
| `lluvia_magma` | `once` | 1.55 | 31 | t16, t21 | Planta piernas, alza ambos brazos al cielo invocando meteoros volcanicos en dos pulsos. |
| `enrage` | `once` | 1.65 | 33 | t16 | Fase 2: se encoge temblando, explota hacia arriba abriendo brazos en rugido volcanico. |
| `death` | `once` | 1.30 | 26 | — | Tambalea hacia atras, cae de rodillas y se desploma de frente con peso. |

### `astral_coloso_vacio` (E4 · jefe_caza)
- Archivo: `build/models/astral_coloso_vacio.bbmodel` | Cubos: 129 | Huesos: 11 | Modelo: 3.9×5.08×1.14b | Hitbox: 2.25×5.25×1.5b

| Animación | Loop | Duración (s) | Duración (ticks) | Tick de impacto | Uso / descripción |
|---|---|---:|---:|---:|---|
| `idle` | `loop` | 3.20 | 64 | — | Levitacion sutil, cristal del pecho pulsando y 8 cubos runicos orbitando en contrafase. |
| `walk` | `loop` | 1.20 | 24 | — | Paso pesado de obsidiana con balanceo y cubos flotantes acompañando la inercia. |
| `attack` | `once` | 0.90 | 18 | t10 | Abre brazo derecho y cubos hacia atras y barre con golpe de vacio girando torso. |
| `hurt` | `once` | 0.40 | 8 | — | Retroceso seco; el cristal se contrae y los cubos se dispersan un instante. |
| `spawn` | `once` | 1.80 | 36 | — | Se materializa girando desde una singularidad diminuta mientras los cubos entran en orbita. |
| `pulso_vacio` | `once` | 1.35 | 27 | t15 | Absorbe energia juntando brazos y cubos; luego libera pulso de vacio con cristal a 1.85x y giro 720°. |
| `clones_vacio` | `once` | 1.25 | 25 | t14 | Eleva ambos brazos y los cubos sobre la cabeza canalizando la division de clones ilusorios. |
| `teletransporte` | `once` | 1.10 | 22 | t11 | Gira comprimiendose en una grieta fina hasta desaparecer (TP en t11) y reaparece expandiendose. |
| `enrage` | `once` | 1.60 | 32 | t16 | Fase 2: se eleva con cristal a 1.9x, abre brazos y los cubos orbitan ultra-rapido (1080°). |
| `death` | `once` | 1.20 | 24 | — | El cristal colapsa, los cubos pierden levitacion cayendo al suelo y el cuerpo se desploma atras. |

### `astral_eco_primer_guardian` (E10 · jefe_memoria)
- Archivo: `build/models/astral_eco_primer_guardian.bbmodel` | Cubos: 143 | Huesos: 10 | Modelo: 1.97×3.38×0.71b | Hitbox: 1.38×3.0×1.12b

| Animación | Loop | Duración (s) | Duración (ticks) | Tick de impacto | Uso / descripción |
|---|---|---:|---:|---:|---|
| `idle` | `loop` | 2.80 | 56 | — | Flotacion espectral, nucleo dorado/cian pulsando y arco de 5 cubos orbitando sobre el casco. |
| `walk` | `loop` | 1.10 | 22 | — | Avance firme ligeramente inclinado con espada en guardia y halo oscilando. |
| `attack` | `once` | 0.85 | 17 | t10 | Tajo vertical de espada dorada/cian con preparacion de hombro y paso adelante. |
| `hurt` | `once` | 0.40 | 8 | — | Retroceso etereo; el halo se desestabiliza brevemente y el nucleo parpadea. |
| `spawn` | `once` | 1.60 | 32 | — | Desciende levitando desde arriba mientras el halo de cubos se ensambla girando y la espada baja a guardia. |
| `eco_astral` | `once` | 1.35 | 27 | t15 | Se eleva cargando palma izquierda y espada; el halo gira 720° y libera onda de memoria astral. |
| `tajo` | `once` | 1.10 | 22 | t11 | Gran tajo horizontal amplio con giro completo de torso y estela de espada cian. |
| `death` | `once` | 1.20 | 24 | — | Cae de rodillas, el arco de cubos se apaga cayendo y el guardian se desploma hacia adelante. |

### `astral_npc_maestra_gremio` (E4 · npc_lobby)
- Archivo: `build/models/astral_npc_maestra_gremio.bbmodel` | Cubos: 92 | Huesos: 8 | Modelo: 1.14×1.84×0.79b | Hitbox: 0.6×1.8×0.6b

| Animación | Loop | Duración (s) | Duración (ticks) | Tick de impacto | Uso / descripción |
|---|---|---:|---:|---:|---|
| `idle` | `loop` | 4.00 | 80 | — | Respiracion natural, mirada amable mirando alrededor y pergamino firme en mano derecha. |
| `saludo` | `once` | 1.50 | 30 | — | Levanta el brazo izquierdo hacia afuera saludando con dos vaivenes y cabeza inclinada. |
| `hablar` | `once` | 2.20 | 44 | — | Adelanta el pergamino sellado gesticulando al explicar un contrato, asiente dos veces y gesticula con mano izquierda. |

### `astral_calamar_abisal` (E5 · criatura_marina)
- Archivo: `build/models/astral_calamar_abisal.bbmodel` | Cubos: 77 | Huesos: 11 | Modelo: 1.94×1.12×3.79b | Hitbox: 1.38×1.25×2.12b

| Animación | Loop | Duración (s) | Duración (ticks) | Tick de impacto | Uso / descripción |
|---|---|---:|---:|---:|---|
| `idle` | `loop` | 2.20 | 44 | — | Flotacion bioluminiscente con 8 tentaculos ondulando desfasados. |
| `walk` | `loop` | 1.25 | 25 | — | Propulsion de manto con barrido ritmico de los 8 tentaculos. |
| `swim` | `loop` | 1.25 | 25 | — | Nado a chorro con inclinacion de manto y ondulacion amplia de tentaculos. |
| `attack` | `once` | 0.85 | 17 | t10 | Contrae manto atras abriendo tentaculos y embiste cerrandolos sobre la presa. |
| `hurt` | `once` | 0.40 | 8 | — | Contrae el manto en sacudida corta abriendo los tentaculos en abanico. |
| `spawn` | `once` | 1.20 | 24 | — | Asciende girando suavemente desde lo profundo desplegando los 8 tentaculos. |
| `tinta` | `once` | 1.15 | 23 | t11 | Infla el manto abriendo tentaculos y se propulsa atras expulsando nube de tinta abisal. |
| `death` | `once` | 0.90 | 18 | — | Gira boca arriba con tentaculos flojos y se hunde. |

### `astral_anguila_electrica` (E5 · criatura_marina)
- Archivo: `build/models/astral_anguila_electrica.bbmodel` | Cubos: 67 | Huesos: 9 | Modelo: 1.02×0.78×4.38b | Hitbox: 0.88×0.69×2.75b

| Animación | Loop | Duración (s) | Duración (ticks) | Tick de impacto | Uso / descripción |
|---|---|---:|---:|---:|---|
| `idle` | `loop` | 2.00 | 40 | — | Flotacion sinuosa suave a lo largo de sus 5 segmentos electricos. |
| `walk` | `loop` | 0.80 | 16 | — | Serpenteo agil de 5 segmentos con cabeza estabilizada. |
| `swim` | `loop` | 0.80 | 16 | — | Nado rapido en S con ondulacion creciente hacia la cola. |
| `attack` | `once` | 0.80 | 16 | t9 | Se repliega en S y dispara mordida electrica hacia adelante. |
| `hurt` | `once` | 0.40 | 8 | — | Latigazo nervioso hacia un costado recorriendo los segmentos. |
| `spawn` | `once` | 1.15 | 23 | — | Brota serpenteando desde abajo con arco electrico y cabeza alzada. |
| `descarga` | `once` | 1.20 | 24 | t12 | Se enrolla cargando voltaje y estalla en vibracion electrica rapida estirando el cuerpo. |
| `death` | `once` | 0.90 | 18 | — | Se voltea boca arriba quedando rigida tras una ultima sacudida. |

### `astral_cangrejo_acorazado` (E5 · criatura_marina)
- Archivo: `build/models/astral_cangrejo_acorazado.bbmodel` | Cubos: 84 | Huesos: 11 | Modelo: 2.58×1.16×2.29b | Hitbox: 2.0×1.12×1.75b

| Animación | Loop | Duración (s) | Duración (ticks) | Tick de impacto | Uso / descripción |
|---|---|---:|---:|---:|---|
| `idle` | `loop` | 2.40 | 48 | — | Respiracion baja con las dos pinzas blindadas en guardia alterna. |
| `walk` | `loop` | 0.85 | 17 | — | Marcha acorazada de 6 patas en 2 fases con rebote de caparazon. |
| `swim` | `loop` | 0.85 | 17 | — | Avance submarino rapido impulsando patas y pinzas. |
| `attack` | `once` | 0.80 | 16 | t10 | Alza ambas pinzas en tijera y cierra golpeando hacia adelante. |
| `hurt` | `once` | 0.40 | 8 | — | Se repliega bajo el caparazon cubriendose con las pinzas. |
| `spawn` | `once` | 1.25 | 25 | — | Emerge de la arena sacudiendo el caparazon y chasqueando ambas pinzas en alto. |
| `pinza` | `once` | 1.10 | 22 | t11 | Alza el caparazon y ambas pinzas bien arriba y las estrella aplastando contra el piso. |
| `death` | `once` | 0.90 | 18 | — | Se voltea boca arriba agitando brevemente las patas. |

### `astral_serpiente_marina` (E5 · criatura_marina)
- Archivo: `build/models/astral_serpiente_marina.bbmodel` | Cubos: 65 | Huesos: 9 | Modelo: 1.27×1.93×4.83b | Hitbox: 1.38×1.88×2.75b

| Animación | Loop | Duración (s) | Duración (ticks) | Tick de impacto | Uso / descripción |
|---|---|---:|---:|---:|---|
| `idle` | `loop` | 2.40 | 48 | — | Cuello draconico alzado balanceando mientras la cola en S ondula. |
| `walk` | `loop` | 1.00 | 20 | — | Deslizamiento serpentino con cuello equilibrado. |
| `swim` | `loop` | 1.00 | 20 | — | Nado en S rapido de los 4 segmentos traseros. |
| `attack` | `once` | 0.85 | 17 | t10 | Arquea el cuello hacia atras y lanza estocada con la cabeza. |
| `hurt` | `once` | 0.40 | 8 | — | Retrae cuello y cabeza en reflejo rapido hacia atras. |
| `spawn` | `once` | 1.35 | 27 | — | Sube desenroscando el cuello y despliega aletas en pose amenazante. |
| `enroscar` | `once` | 1.35 | 27 | t14 | Enrosca los 4 segmentos en espiral tensa girando y descarga golpe constrictor. |
| `death` | `once` | 0.90 | 18 | — | El cuello se desploma y el cuerpo cae de costado. |

### `astral_medusa_tormenta` (E5 · criatura_marina)
- Archivo: `build/models/astral_medusa_tormenta.bbmodel` | Cubos: 67 | Huesos: 11 | Modelo: 1.6×2.42×1.6b | Hitbox: 1.5×2.12×1.5b

| Animación | Loop | Duración (s) | Duración (ticks) | Tick de impacto | Uso / descripción |
|---|---|---:|---:|---:|---|
| `idle` | `loop` | 2.00 | 40 | — | Pulso suave de la campana translucida con 8 tentaculos de rayo flotando. |
| `walk` | `loop` | 1.10 | 22 | — | Impulso ritmico de campana con arrastre electrico de rayos. |
| `swim` | `loop` | 1.10 | 22 | — | Propulsion pulsante amplia de campana y latigueo de los 8 rayos. |
| `attack` | `once` | 0.85 | 17 | t10 | Comprime campana y dispara los 8 rayos hacia adelante en latigazo. |
| `hurt` | `once` | 0.40 | 8 | — | Contrae la campana en sacudida electrica corta. |
| `spawn` | `once` | 1.20 | 24 | — | Desciende chispeando desde arriba abriendo campana y rayos. |
| `pulso` | `once` | 1.25 | 25 | t12 | Aplasta la campana absorbiendo rayos y estalla en anillo electrico expandiendo los 8 tentaculos. |
| `death` | `once` | 0.90 | 18 | — | La campana se desinfla y cae disipandose hacia abajo. |

### `astral_ahogado_ancestral` (E5 · criatura_marina)
- Archivo: `build/models/astral_ahogado_ancestral.bbmodel` | Cubos: 148 | Huesos: 8 | Modelo: 1.7×3.36×0.76b | Hitbox: 1.12×2.25×0.88b

| Animación | Loop | Duración (s) | Duración (ticks) | Tick de impacto | Uso / descripción |
|---|---|---:|---:|---:|---|
| `idle` | `loop` | 2.80 | 56 | — | Respiracion pesada con tridente en guardia y cabeza escaneando. |
| `walk` | `loop` | 1.00 | 20 | — | Marcha de guerrero marino con piernas alternas y tridente en alto. |
| `swim` | `loop` | 1.00 | 20 | — | Avance submarino inclinado impulsando piernas y brazo libre. |
| `attack` | `once` | 0.85 | 17 | t10 | Alza el tridente hacia atras girando el torso y estoca con peso hacia adelante. |
| `hurt` | `once` | 0.40 | 8 | — | Tambalea hacia atras protegiendose con el brazo izquierdo. |
| `spawn` | `once` | 1.30 | 26 | — | Emerge de las profundidades clavando el tridente y alzando la corona de coral. |
| `tridente` | `once` | 1.15 | 23 | t11 | Pose de lanzamiento: gira el cuerpo atras apuntando con mano libre y arroja/estoca el tridente. |
| `death` | `once` | 0.90 | 18 | — | Suelta la postura, cae de lado con el tridente extendido. |

### `astral_tiburon_astral` (E5 · criatura_marina)
- Archivo: `build/models/astral_tiburon_astral.bbmodel` | Cubos: 74 | Huesos: 6 | Modelo: 2.95×1.81×4.66b | Hitbox: 1.5×1.12×3.25b

| Animación | Loop | Duración (s) | Duración (ticks) | Tick de impacto | Uso / descripción |
|---|---|---:|---:|---:|---|
| `idle` | `loop` | 2.20 | 44 | — | Planeo depredador suave con movimiento continuo de cola en 2 tramos. |
| `walk` | `loop` | 0.90 | 18 | — | Deslizamiento rapido con batido firme de aleta caudal. |
| `swim` | `loop` | 0.90 | 18 | — | Nado hidrodinamico potente con balanceo de cuerpo y latigueo caudal. |
| `attack` | `once` | 0.80 | 16 | t9 | Toma impulso con la cola, abre mandibula dentada y muerde embistiendo. |
| `hurt` | `once` | 0.40 | 8 | — | Vira bruscamente de costado agitando la cola en reflejo. |
| `spawn` | `once` | 1.25 | 25 | — | Irrupcion ascendente en arco desde abajo abriendo las fauces. |
| `mordida` | `once` | 1.05 | 21 | t10 | Acelera con latigazo caudal, abre fauces a 52° y muerde sacudiendo lateralmente la presa. |
| `death` | `once` | 0.90 | 18 | — | Se voltea panza arriba con la mandibula floja. |

### `astral_salamandra_magma` (E5 · criatura_marina)
- Archivo: `build/models/astral_salamandra_magma.bbmodel` | Cubos: 85 | Huesos: 10 | Modelo: 1.7×1.09×3.84b | Hitbox: 1.38×0.94×2.62b

| Animación | Loop | Duración (s) | Duración (ticks) | Tick de impacto | Uso / descripción |
|---|---|---:|---:|---:|---|
| `idle` | `loop` | 2.20 | 44 | — | Respiracion calida del vientre de magma con cola en S lenta. |
| `walk` | `loop` | 0.85 | 17 | — | Paso de lagarto volcanico de 4 patas con meneo de cuerpo y cola. |
| `swim` | `loop` | 0.85 | 17 | — | Nado en lava con patas replegadas y batido rapido de cola flameante. |
| `attack` | `once` | 0.80 | 16 | t9 | Se impulsa hacia atras y lanza cabezazo ardiente hacia adelante. |
| `hurt` | `once` | 0.40 | 8 | — | Se encoge siseando con cabeza atras y cola azotando. |
| `spawn` | `once` | 1.20 | 24 | — | Salta emergiendo de la lava aterrizando agazapada con branquias encendidas. |
| `fuego` | `once` | 1.25 | 25 | t12 | Infla el pecho inhalando fuego con cabeza atras y exhala chorro volcanico hacia adelante. |
| `death` | `once` | 0.90 | 18 | — | Cae de espaldas con las patas encogidas. |

### `astral_golem_magma_marino` (E5 · criatura_marina)
- Archivo: `build/models/astral_golem_magma_marino.bbmodel` | Cubos: 79 | Huesos: 8 | Modelo: 3.1×3.01×1.13b | Hitbox: 2.25×2.75×1.5b

| Animación | Loop | Duración (s) | Duración (ticks) | Tick de impacto | Uso / descripción |
|---|---|---:|---:|---:|---|
| `idle` | `loop` | 2.80 | 56 | — | Respiracion pesada de prismarina con nucleo de lava y brazos macizos. |
| `walk` | `loop` | 1.20 | 24 | — | Marcha pesada de golem submarino con rebote corporal y brazos alternos. |
| `swim` | `loop` | 1.20 | 24 | — | Avance pesado empujando el agua con brazadas amplias. |
| `attack` | `once` | 0.90 | 18 | t10 | Carga el puño derecho atras y golpea girando el torso de prismarina. |
| `hurt` | `once` | 0.45 | 9 | — | Retroceso rigido de piedra con cabeza echada atras. |
| `spawn` | `once` | 1.40 | 28 | — | Se alza pesadamente desde el fondo marino sacudiendo los hombros de coral. |
| `golpe` | `once` | 1.25 | 25 | t15 | Alza ambos puños de lava sobre la cabeza y los estrella contra el suelo (t15). |
| `death` | `once` | 1.00 | 20 | — | Se inclina lentamente y cae de frente con impacto sordo. |

### `astral_leviatan_astral` (E5 · criatura_marina_legendaria)
- Archivo: `build/models/astral_leviatan_astral.bbmodel` | Cubos: 147 | Huesos: 10 | Modelo: 3.58×2.79×8.79b | Hitbox: 2.38×2.62×4.5b

| Animación | Loop | Duración (s) | Duración (ticks) | Tick de impacto | Uso / descripción |
|---|---|---:|---:|---:|---|
| `idle` | `loop` | 2.60 | 52 | — | Ondulacion majestuosa en S por los 5 segmentos cosmicos, respiracion y mandibula sutil. |
| `walk` | `loop` | 1.15 | 23 | — | Desplazamiento serpentino propagando ondas de cabeza a cola (alias terrestre de swim). |
| `swim` | `loop` | 1.15 | 23 | — | Nado serpentino potente con ondas progresivas en los 5 segmentos y cabeza estabilizada. |
| `attack` | `once` | 0.95 | 19 | t10 | Repliega el cuello en S abriendo fauces y lanza mordida rapida hacia adelante. |
| `hurt` | `once` | 0.45 | 9 | — | Sacudida brusca de cabeza hacia un costado propagando onda de retroceso por el lomo. |
| `spawn` | `once` | 1.80 | 36 | — | Emerge del abismo elevandose arqueado, despliega toda la cola y ruge abriendo las fauces. |
| `rugido_astral` | `once` | 1.50 | 30 | t12 | Se alza arqueando cabeza y cuello atras y suelta un rugido cosmico con mandibula a 58°. |
| `mordida` | `once` | 1.10 | 22 | t11 | Mordida abisal pesada: se enrosca atras con mandibula a 62°, embiste profundo y cierra sacudiendo. |
| `coletazo` | `once` | 1.20 | 24 | t13 | Enrolla los 5 segmentos de la cola a un costado y azota en barrido amplio de 180°. |
| `torbellino` | `once` | 1.50 | 30 | t14 | Se enrosca en anillo cosmico y gira 720° en remolino ascendente antes de desplegarse. |
| `enrage` | `once` | 1.65 | 33 | t16 | Fase 2: se hunde y estalla hacia arriba en espiral draconica rugiendo con cola agitada. |
| `death` | `once` | 1.30 | 26 | — | Se arquea en convulsion final, gira boca arriba y se hunde relajando los segmentos. |

### `astral_tentaculo_errante` (E5 · criatura_marina)
- Archivo: `build/models/astral_tentaculo_errante.bbmodel` | Cubos: 85 | Huesos: 7 | Modelo: 1.89×3.17×2.07b | Hitbox: 1.25×2.38×1.25b

| Animación | Loop | Duración (s) | Duración (ticks) | Tick de impacto | Uso / descripción |
|---|---|---:|---:|---:|---|
| `idle` | `loop` | 2.20 | 44 | — | Ondulacion hipnotica en S de los 4 tramos con punta señuelo balanceando. |
| `walk` | `loop` | 1.00 | 20 | — | Desplazamiento sinuoso con base girando y tallo ondulando. |
| `swim` | `loop` | 1.00 | 20 | — | Ondulacion marina amplia propagada de seg1 a la punta. |
| `attack` | `once` | 0.85 | 17 | t10 | Se arquea atras abriendo el ojo abisal y golpea de frente con la punta. |
| `hurt` | `once` | 0.40 | 8 | — | Se encoge en espiral rapida hacia atras protegiendo el ojo. |
| `spawn` | `once` | 1.30 | 26 | — | Brota verticalmente desde el piso desenrollando los 4 tramos hacia el cielo. |
| `latigo` | `once` | 1.15 | 23 | t11 | Enrolla todo el tallo hacia atras como un latigo y descarga chasquido secuencial al frente. |
| `death` | `once` | 0.90 | 18 | — | Se desploma flacido hacia adelante colapsando el tallo. |

## 2. Iconos de Navegación del Libro del Cronista (E10)

Reemplazan los placeholders `libro_cronista`/`pagina_cronista` en el panel `libro_cronista` (estilo pixel-art `items_expansion`, 72×72 para menú).
Definidos en `datapack-src/items_expansion.py`, empaquetados en `build/AstralRPG-Textures.zip` y registrados en `datapack-src/pack-source/items_expansion/manifiesto.json`.

| ID | Nombre | `item_model` | Textura | Uso sugerido en `/lore` |
|---|---|---|---|---|
| `lore_atlas` | Atlas de Ruinas | `astral:items_expansion/menu/lore_atlas` | `assets/astral/textures/item/items_expansion/menu/lore_atlas.png` | Botón Atlas de las 6 Ruinas Astrales en /lore (reemplaza placeholder libro_cronista). |
| `lore_anterior` | Hoja anterior | `astral:items_expansion/menu/lore_anterior` | `assets/astral/textures/item/items_expansion/menu/lore_anterior.png` | Botón navegar a la hoja anterior del Libro del Cronista (slot 45/46). |
| `lore_siguiente` | Hoja siguiente | `astral:items_expansion/menu/lore_siguiente` | `assets/astral/textures/item/items_expansion/menu/lore_siguiente.png` | Botón navegar a la hoja siguiente del Libro del Cronista (slot 49/53). |
| `lore_hito` | Hito de recompensa | `astral:items_expansion/menu/lore_hito` | `assets/astral/textures/item/items_expansion/menu/lore_hito.png` | Indicador de hitos 10/20/30/40 páginas descubiertas (slots 41..43). |
| `lore_cerrar` | Cerrar libro | `astral:items_expansion/menu/lore_cerrar` | `assets/astral/textures/item/items_expansion/menu/lore_cerrar.png` | Botón cerrar ventana del Libro del Cronista (slot 53). |

## 3. Modelos de Display para Acertijos (E8 y Ruinas E10)

Se entregan **dos formatos complementarios** con los mismos IDs `acertijo_*` para dar máxima flexibilidad a Codex:
1. **3D `item_model` (`astral:items_expansion/acertijo_*`)** en `build/AstralRPG-Textures.zip` (con texturas emisivas animadas `.mcmeta`): ideales para `ItemDisplay` **individuales por jugador** (`player.showEntity`/`hideEntity` + interpolación `Transformation`), como requiere E10 sin alterar bloques compartidos.
2. **`.bbmodel` chicos animados (`build/models/acertijo_*.bbmodel`)** para BetterModel: incluyen clips de animación listos (`idle`, acción y estado activo) si Codex prefiere reproducirlos vía BetterModel.
Preview visual: `build/previews/arte-acertijos.png`.

| ID | Sistema / Ruina | `item_model` (ItemDisplay por jugador) | `.bbmodel` (BetterModel) | Animaciones `.bbmodel` (ticks / pico) | Transformación recomendada en `ItemDisplay` |
|---|---|---|---|---|---|
| `acertijo_pedestal` | E10 — Observatorio Astral | `astral:items_expansion/acertijo_pedestal` | `build/models/acertijo_pedestal.bbmodel` | `idle` (48t); `girar_90` (12t, pico t9); `alineado` (40t) | Rotar `leftRotation` alrededor de Y en pasos de 90° (interpolación 8–12 ticks) según el estado individual del jugador. |
| `acertijo_cristal` | E10 — Umbral del Vacío | `astral:items_expansion/acertijo_cristal` | `build/models/acertijo_cristal.bbmodel` | `idle` (48t); `rotar_90` (11t, pico t8); `alineado` (40t) | Rotar `leftRotation` en Y cada 90° apuntando la lente emisora hacia el núcleo (interpolación 8–10 ticks). |
| `acertijo_compuerta` | E10 — Pozo de Mareas | `astral:items_expansion/acertijo_compuerta` | `build/models/acertijo_compuerta.bbmodel` | `idle` (40t); `subir` (17t, pico t14); `abierta` (40t); `bajar` (13t, pico t10) | Interpolar `translation.y` de `0.0` a `+0.88` en 14–16 ticks al abrir la compuerta del jugador. |
| `acertijo_brasa` | E10 — Santuario de Brasas | `astral:items_expansion/acertijo_brasa`, `astral:items_expansion/acertijo_brasa_encendida` | `build/models/acertijo_brasa.bbmodel` | `idle` (40t); `encender` (14t, pico t8); `encendida` (28t); `apagar` (9t) | Alternar `item_model` de `acertijo_brasa` a `acertijo_brasa_encendida` (con llama animada `.mcmeta` + escala pop 1.15→1.0). |
| `acertijo_campana` | E10 — Jardín del Eco | `astral:items_expansion/acertijo_campana` | `build/models/acertijo_campana.bbmodel` | `idle` (60t); `oscilar` (24t, pico t4); `resonando` (20t) | Aplicar oscilación amortiguada en `leftRotation` eje Z (+35° → -28° → +16° → 0°) al sonar la nota del jugador. |
| `acertijo_memoria` | E8 — Mazmorras (memoria_bloques) | `astral:items_expansion/acertijo_memoria`, `astral:items_expansion/acertijo_memoria_activa` | `build/models/acertijo_memoria.bbmodel` | `idle` (40t); `brillar` (18t, pico t4); `acierto` (32t); `error` (11t) | Alternar a `acertijo_memoria_activa` con `translation.y = +0.12` durante la secuencia luminosa o acierto. |

## 4. Despliegue pendiente (para Claude; NO ejecutado en esta tanda)

- Subir los 17 `.bbmodel` de mobs actualizados (y los 6 `acertijo_*.bbmodel` si Codex elige BetterModel) a `plugins/BetterModel/models/`.
- Compilar assets de BetterModel en Paper local y combinar junto a los nuevos iconos `lore_*` y displays `acertijo_*` de `build/AstralRPG-Textures.zip` sobre el FINAL privado verificado (respetando `resource-pack-sha1` vigente).
- Subir el FINAL resultante a R2 con `python tools/subir_pack_r2.py <FINAL.zip>`, actualizar `resource-pack-sha1` en `server.properties` y reiniciar en el reinicio autorizado/diario (cambiar pack + BetterModel requiere reinicio; recarga de modelos en caliente solo tras pack actualizado: `bettermodel reload`).
- No desplegado ni anunciado en Discord.
