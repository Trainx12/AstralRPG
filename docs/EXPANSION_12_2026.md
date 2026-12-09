# Expansión de diciembre 2026: menos repetición

Pedido del dueño (07/12/2026): el juego se siente repetitivo (matar mobs, subir tier y farmear plata).
Además, las armaduras de menor tier nunca son opción. Claude diseña y Codex implementa por tandas
(`.local/coordination/cola-e*.md`). **Todo entra OCULTO** (solo ByTrainx, cada sistema con su
interruptor `/<sistema> publico si`). Se abre solo cuando el dueño lo prueba en `/sala` y da el OK.
Al abrir se avisa en Discord.

## Estado E1 (07/12/2026)

Implementación local preparada: AstralSets, diez familias con bonus 2p/4p, especiales
adaptables a `astral.wt`, ascender T→T+1 donde existe la pieza siguiente, accesos en
Guía de `/menu` y Herrero. Ambos interruptores apagados, solo ByTrainx.
Tabla de bonus, costos, decisiones y límites: [SETS_ARMADURA.md](SETS_ARMADURA.md).
Entrega: [e1-armaduras](../build/deploy/e1-armaduras.md).
No desplegado, no anunciado en Discord; revisión visual y pruebas del dueño en `/sala`
pendientes. Se preservan requisitos actuales de habilidad de clase; no se reintroduce
Defensa antigua. E1 específico da bonus también a comunes, aclarando el resumen anterior.
Las clases con tiers salteados conservan las recetas históricas para esos saltos.

## Estado E2 (07/12/2026)

Preparado AstralColecciones: categorías, diez niveles, siembra vanilla idempotente,
ranking disponible como mínimo retroactivo de Minas/Bosque, bestiario por ID,
Defensa Hypixel y daño hasta +15%, plata/títulos, API para E3–E7 y menús ilustrados.
Privado por defecto; `/colecciones publico si|no` solo admin. No desplegado ni anunciado.
Fórmulas y límites históricos: [COLECCIONES.md](COLECCIONES.md).
Entrega y prueba en sala: [e2-colecciones](../build/deploy/e2-colecciones.md).
Pack FINAL pendiente de verificar el SHA-1 remoto y aplicar el delta propio sobre esa base.

## Estado E3 (07/12/2026)

Preparado AstralArbolMinero separado, usando API E2: progreso ponderado retroactivo
sin sumar contadores solapados, Corazón 1–10, polvo inicial con tope 10.000, 21 nodos,
tres activas excluyentes y reinicio por plata. Acceso privado en `/menu` y Guía.
Mantiene recorte de Minas, taladros, AstralMinasLimite, /subir y renacer.
Privado por defecto; `/arbolminero publico si|no` solo admin y también requiere E2 activo.
No desplegado ni anunciado. Balance y límites: [ARBOL_MINERO.md](ARBOL_MINERO.md).
Entrega: [e3-arbol-minero](../build/deploy/e3-arbol-minero.md).
FINAL pendiente de confirmar base instalada; no publicar el delta como pack completo.
Verificado en Paper 26.1.2: 34 controles de runtime, tres de Skript y tres de entrega
correctos. Regresiones: 26/27, con una diferencia previa de economía ajena a E3.

## Idea central

Cada actividad tiene que dar **algo que solo se consigue ahí**, no solo plata y XP:

| Actividad | Premio único |
|---|---|
| Matar mobs | Bestiario (bonus contra ese mob), drops raros, materiales de sets |
| Cazas por encargo | Jefes propios, armas y piezas de set únicas |
| Minar | Colección + Árbol de Minería (puntos retroactivos) |
| Pescar | Criaturas marinas, peces trofeo, cañas y set del Abismo |
| Cocinar y hacer alquimia | Comidas y pociones con bonus temporales para pelear |
| Mazmorras | Modificadores semanales, puntaje S/A/B, cofre según puntaje |
| Explorar | Páginas de lore, cofres ocultos, títulos y un accesorio final |
| Clanes | Banco, nivel de clan, misiones de clan y beneficios |

Todo se conecta con lo que ya existe: tier del jugador (`astral.wt`), escala x5 por tier
(`escala.py`), Defensa estilo Hypixel, renacimiento, Cronista, Bazar, Subasta, Guía, `/menu`, TAB y rankings.

## 1. Armaduras de menor tier (el problema principal)

Así lo resuelven otros servers:
- **Hypixel SkyBlock:** el poder no depende solo del número. Cada set tiene un **bonus de set**
  (efecto único con las 4 piezas) y las piezas viejas se **mejoran** (estrellas y esencias) en vez de tirarse.
  Mucha gente usa un set "viejo" porque su bonus le sirve para una actividad (pesca, minería, un jefe).
- **Wynncraft:** el equipo tiene **identificaciones** (bonus propios). Un ítem de menor nivel puede ser mejor
  para un estilo de juego.
- **MMO en general:** los sets especiales **escalan al nivel del jugador**. Los comunes se pueden
  **ascender** al tier siguiente conservando encantamientos y gemas.

**Diseño AstralRPG (tanda E1):**
1. **Sets con bonus.** Cada set (las armaduras de clase por tier y los sets especiales nuevos) da un bonus
   con 2 y con 4 piezas, por ejemplo "4 piezas: cada 8 golpes, onda de escarcha que congela 1 s".
2. **Armaduras especiales que escalan al tier**, como las armas especiales. Sets especiales
   (Mareas, Carnívora, Ender y los nuevos de Cazas, Pesca y Exploración) dan Defensa y vida
   **del tier del jugador x0,9**, más su bonus único. La armadura común del tier da 100% de los
   números y no tiene bonus. Así se elige entre más números o un bonus útil.
3. **Ascender en la Forja.** Una armadura común de tier T pasa a T+1 conservando encantamientos,
   gemas, reforja y mejoras +N. Cuesta el material del tier siguiente más un poco de plata.
   No se pierde lo invertido.

## 2. Colecciones y Bestiario (E2)
- Colecciones por material (minerales, madera, peces, drops de mobs, cultivos), cada una con 10 niveles.
  Cada nivel da una receta, un bonus chico permanente, plata o un título.
- **Retroactivas:** se leen las estadísticas de Minecraft (`mined:*`, `killed:*`, `picked_up:*`,
  `fished`), que ya guardan todo lo hecho desde el principio. También la XP de AuraSkills y los rankings.
- Bestiario: cada tipo de mob (vanilla, astrales de MythicMobs, jefes) con niveles por kills. Cada
  nivel da +% de daño y +% de Defensa contra ese mob, y al máximo un título.
- Menú propio dentro de `/menu`, con el arte de los menús actuales.

## 3. Árbol de Minería (E3)
- "Corazón de la Montaña" propio: puntos por nivel de Minería. El nivel sale de **todo lo minado hasta hoy**
  (estadística `mined:*` de minerales + bloques de las Minas Astrales + XP de AuraSkills Mining).
- Árbol de unos 20 nodos en ramas: Velocidad, Fortuna, Taladros, Plata de minas y Habilidad activa
  (Pulso Minero, Lluvia de Gemas y Bloque Dorado). Se puede reiniciar pagando plata.
- Los Polvos de Minas se ganan minando y se gastan en subir nodos.

## 4. Cazas por encargo (E4)
- NPC "Gremio de Cazadores" en el lobby. Pagás un encargo, matás X mobs del tipo y aparece el **jefe del encargo**.
- 4 cazas con 5 niveles cada una (nivel 1 a T1-T2 hasta nivel 5 a T8+, escalando con el tier):
  - **Rey de la Colmena** (arañas): veneno, crías y telarañas.
  - **Lobo Eclipse** (lobos y zombis): fases de luna y aullido que te marca.
  - **Señor de las Brasas** (Nether): charcos de fuego y escudos que hay que romper.
  - **Coloso Vacío** (Enderman y End): teletransportes y clones falsos.
- Cada jefe tiene modelo 3D propio (BetterModel, mismo nivel que los jefes actuales) y drops únicos:
  un arma con habilidad, piezas del set de esa caza y un ítem raro.
- XP de Cazador por jugador (nivel 1-9). El nivel desbloquea encargos más altos.

## 5. Pesca de verdad (E5)
- Criaturas marinas: al pescar hay chance de que aparezca una criatura, que escala con el tier.
  Hay 8 normales, 2 raras y 1 legendaria ("Leviatán Astral"), cada una distinta en lava (Nether) y en el agua del Océano Astral.
- Peces trofeo: 12 peces raros (bronce, plata y oro) con colección, más un pez del día con premio.
- Carnadas (más velocidad, más criaturas o más trofeos) y 5 cañas por tier con Velocidad de Pesca.
- **Set del Abismo** (especial, escala al tier): +chance de criaturas y bonus de daño contra ellas.

## 6. Cocina y Alquimia (E6)
- Olla de Cocina (bloque decorativo con menú): recetas con ingredientes de pesca, cultivos y drops.
  Comidas de 30 min (+vida, +maná, +plata de mobs, +Fortuna minera...). Una a la vez, como Hypixel.
- Mesa de Alquimia: pociones de pelea con niveles (Fuerza Astral, Piel de Piedra, Furia, Regeneración Mayor).
  Se apilan con la comida pero no entre sí. Duran de 3 a 10 min.
- Usan los ingredientes nuevos de las colecciones, así todo lo que se junta tiene uso.

## 7. Accesorios, drops raros y armas nuevas (E7)
- **Bolsa de Accesorios** (`/accesorios`): talismanes, anillos y reliquias. Cada uno da poco, pero juntar
  muchos da **Poder Mágico** (bonus total según cantidad y rareza). No se repiten. Se mejoran combinando.
- Salen de cazas, pesca, exploración, colecciones, bestiario, mazmorras y drops raros.
- **Drops raros:** cada mob y jefe tiene una tabla de raros (1/500 a 1/10.000). Al salir: aviso a todo
  el server, título, sonido y efecto. La Suerte Mágica (accesorios y comida) sube la chance.
- **Armas nuevas:** una por caza (4), dos de pesca (arpón y caña de batalla) y una de exploración.
  Especiales que escalan al tier (como AstralEspecialesTier), con habilidad propia y modelo 3D al
  nivel del Arsenal actual.

## 8. Mazmorras con modificadores y puntaje (E8)
- Cada lunes, 2 modificadores al azar para todas las mazmorras (un Afijo y una Bendición).
  Afijos: Explosivos, Sangrientos, Enjambre, Escudados, Tormenta y Furia del Jefe.
  Bendiciones: Botín Doble de Raros, Curación al Matar y Prisa.
- Puntaje al terminar: tiempo, caídas, secretos encontrados y daño recibido. Nota **S+ / S / A / B / C**.
  El cofre da más según la nota. Las mejores notas van al ranking semanal. Usa AstralEstadisticas.
- **Secretos:** 3 por mazmorra (palanca escondida, pared rompible, cofre en parkour) con premio y conteo.

## 9. Clanes (E9)
- `/clan crear|invitar|salir|banco|chat|menu`: tag en el chat y en TAB, hasta 20 miembros, rangos
  (Líder, Oficial, Miembro), banco de plata compartido con registro y cofre de clan.
- Nivel de clan con XP de lo que hacen sus miembros. Los niveles dan beneficios chicos (+% plata, +1 encargo diario, color del tag).
- Misiones semanales de clan (matar N jefes, pescar N criaturas, minar N bloques) y ranking de clanes.
- **Guerra de territorios (fase 2, solo con OK del dueño):** ver abajo.

## 10. Lore y exploración (E10)
- 40 **Páginas del Cronista** escondidas en el Survival, el Nether, el End, el Océano y las mazmorras.
  Cuentan la historia del mundo Astral. Se juntan en un libro (`/lore`). Cada 10 páginas hay premio y la última da un accesorio legendario.
- 6 **Ruinas Astrales** (estructuras chicas generadas en el Survival) con acertijo y cofre.
  Al encontrarlas por primera vez, aviso y entrada en el Atlas.
- Misiones con historia del Cronista (cadena nueva), con diálogo y decisiones, no solo "matá X".

## Guerra de territorios (para explicar al dueño; no se implementa aún)
- El Survival se divide en regiones (por ejemplo 8 zonas alrededor del spawn). Cada una tiene un **Cristal de Territorio**.
- Una vez por día a una hora fija (por ejemplo 21:00) la zona queda "en disputa" 30 min. Los clanes
  atacan el cristal, que tiene vida y defensas que invocan mobs. El dueño actual lo defiende.
- El clan dueño de una zona gana un bonus ahí (+10% plata de mobs, +Fortuna, más criaturas marinas) y
  una parte de la plata que se gana en la zona va a su banco.
- No se rompen construcciones (WorldGuard sigue protegiendo). La pelea es solo alrededor del cristal.

## Puzzles y raids
- **Con las mazmorras de hoy:** se agregan salas de acertijo entre oleadas, sin rearmar los mapas: palancas en orden
  (pistas en carteles), placas de presión que hay que pisar a la vez (obligan a separarse en party),
  sala de memoria (bloques que se iluminan) y "no pises el piso rojo". Los secretos de E8 usan el mismo sistema.
- **Raid nueva (para 4-6 jugadores):** mapa propio de 3 alas más un jefe final con mecánicas de rol.
  Uno aguanta mientras el jefe mira hacia él, otros apagan pilares de energía, si alguien muere el
  jefe se cura y hay una fase donde el grupo se divide en dos salas. Se puede hacer con un mapa
  armado por el dueño o generado con WorldEdit y schematics. Va después de E1-E10.

## Armaduras nuevas (propuesta 07/12, solo si el dueño aprueba el dibujo; si no, Emblemas)
Todas especiales: 90% de Defensa/vida del tier del jugador + habilidad. Abismo NO: sus bonus de pesca van a Mareas.
| Set | Sale de | 4 piezas |
|---|---|---|
| Colmena | caza de arañas | a elegir: Plaga / Red de seda / Madre de la Colmena |
| Eclipse | caza de lobos | a elegir: Sed de sangre / Manada / Luna llena |
| Brasas | caza del Nether | a elegir: Furia ardiente / Escudo de magma / Fenix |
| Vacio | caza del End | a elegir: Paso sombrio / Eco del Vacio / Agujero negro |
| Escarcha Eterna | jefe de la Cumbre | cada 6 golpes congela 1,5 s y +30% dano al congelado |
| Tormenta | caza de tormenta / lluvia | cada 5to golpe rayo que salta a 3 (6 con lluvia) |
| Paladin Solar | Santuario | golpes curan 1% a vos y party; aura +10% Defensa |
| Nigromante | Tumba / Minas Olvidadas | cada 3 kills un esqueleto aliado (max 3, 20 s) |
| Reliquia Antigua | exploracion | +1% de todo por pagina de lore (max +40%) |
| Golem de Hierro | coleccion Mineria | +30% Defensa, -15% velocidad, 20% devolver mitad del dano |
| Espectro | raro de noche | invisible agachado quieto 2 s; primer golpe x2 |
| Dragon Estelar | jefe del End (raro) | aliento en cono cada 40 s; +10% en el End |

## Estado E6 (07/12/2026)

Preparado AstralCocina: 12 comidas de 30 min, 10 pociones en seis familias,
muebles con recetas, menús ilustrados, persistencia al morir/reconectar, TAB y /buffs.
Privado por defecto; /cocina publico si|no sólo admin, uso privado sólo ByTrainx.
Sigue el plan E6 específico: una poción por tipo; tipos distintos se combinan.
Integra pagos individuales, Fortuna E3, AuraSkills y Defensa Hypixel; sin otra escala de tier.
E5/E7 aún no existen: ingredientes actuales y APIs preparadas, conexión real pendiente.
No desplegado ni anunciado. FINAL pendiente de confirmar base instalada.
Balance y límites: [COCINA.md](COCINA.md). Entrega: [e6-cocina](../build/deploy/e6-cocina.md).
Verificado localmente en Paper 26.1.2: 86 controles de runtime, diez de entrega y dos de Skript sin fallas; muerte, reconexion y reinicio conservan vencimientos. Cliente visual y conjunto remoto pendientes.

## Estado E7 (08/12/2026)

Preparados AstralAccesorios y AstralRaros: 42 piezas en 14 líneas, Bolsa ilustrada
2–6 filas, combinaciones, afinaciones, Poder Mágico y recompensas únicas E2.
Tablas raras por especie/ID Mythic con Suerte de Bolsa + Cocina, hover y protección
de dueño 60 s. Siete armas pendientes con modelos/habilidades y escala canónica;
fuentes E4/E5/E10 preparadas por API, aún sin esas actividades implementadas.
Ambos interruptores apagados, sólo ByTrainx; sin anuncios globales durante piloto.
No desplegado ni anunciado. FINAL requiere verificar la base instalada; cliente
visual y Subasta real pendientes. Balance/API: [ACCESORIOS.md](ACCESORIOS.md).
Entrega: [e7-accesorios](../build/deploy/e7-accesorios.md).
Verificado en Paper 26.1.2 / Java 25: 135 controles de runtime, 12 de entrega y
uno de Skript sin fallas. Dos clientes, muerte, reconexión y reinicio completos;
suerte E6 y disparo de Brújula en aire, maná y recarga. Economía Vault simulada.

## Estado E8 (08/12/2026)

Preparado AstralMazmods: pareja semanal lunes 05:00 AR, seis afijos y tres bendiciones,
nota S+/S/A/B/C sobre AstralEstadisticas, extras al cobrar cofre y ranking persistente
por mazmorra con premios de las tablas actuales. Infinita conserva su ritmo y queda excluida.
Tres secretos por cada mapa local y salas reutilizables conectadas al arte de Antigravity;
registro admin de prefabs sin inventar coordenadas en Santuario/Fosa/Nave. Reinicio por copia.
Privado por defecto, sólo ByTrainx; `/mazmods publico si|no` sólo admin. Copias mixtas no activan E8.
No desplegado ni anunciado. Pendientes base FINAL instalada, prefabs, cliente visual y consola remota.
Fórmula, decisiones y límites: [MAZMODS.md](MAZMODS.md). Entrega: [e8-mazmorras](../build/deploy/e8-mazmorras.md).
Verificado en Paper 26.1.2 / Java 25: 82 controles de runtime, 12 de entrega, dos de Skript y uno de privacidad; dos clientes y reinicio. Regresiones: 15/17, con dos diferencias previas comprobadas sin E8. Límites de integración en la entrega.

## Estado E9 (08/12/2026)

Preparado AstralClanes: membresía/rangos, banco Vault con registro, cofre compartido
serializado, nivel 1–20, tres misiones y ranking semanales, chat y placeholders para
TAB/nonchat sin reemplazar prefijos. Menú con arte existente de Antigravity.
E2 aporta deltas nuevos de minería/pesca; Estadisticas entrega finalizaciones únicas;
jefes por tags y API para E4/E5 aún pendientes de esas actividades.
Privado por defecto, sólo ByTrainx; `/clanes publico si|no` sólo admin. Sin despliegue
ni anuncios. Guerra territorial queda en diseño. Journal bloquea ante transacciones
interrumpidas; reconciliación manual, sin rollback automático sobre Vault/playerdata.
Balance y límites: [CLANES.md](CLANES.md). Entrega: [e9-clanes](../build/deploy/e9-clanes.md).
Pendientes FINAL remoto verificado, formatos reales TAB/nonchat y prueba visual del dueño.
Verificado en Paper 26.1.2 / Java 25: 85 controles de runtime, 12 de entrega y uno
de Skript sin fallas; dos clientes, Essentials/Vault, reconexión, reinicios y journal.
La exclusión de arena se verifica en el listener E9, separada de la protección
temporal de Essentials; conjunto remoto y revisión visual siguen pendientes.

## Estado E10 (08/12/2026)

Preparado AstralLore: 40 páginas originales, libro con panel de Antigravity, pistas,
Atlas, seis sellos y cofres individuales sobre sus schematics existentes, premios
idempotentes mediante E7 (40 páginas: cronista_3 legendario) y cinco misiones nuevas
con decisiones, NPC registrados y duelo del Eco. Conserva historia y diarias anteriores.
Privado por defecto, sólo ByTrainx; `/lore publico si|no` sólo admin. No desplegado
ni anunciado. Entrega: [e10-lore](../build/deploy/e10-lore.md); detalles: [LORE.md](LORE.md).
Ubicaciones sin activar: el dueño registra páginas, seis ruinas, NPC y arena. FINAL
remoto sin verificar; sólo delta propio. Sin cambios a mundos, R2 ni servidor.
El Eco usa placeholder zombie hasta BetterModel de Antigravity; estados de acertijo
por chat/sonido sin animar bloques compartidos. Títulos de pantalla/Atlas persistente,
sin alta nueva en la galería equipable. Revisión visual y prueba del dueño pendientes.
Verificado en Paper 26.1.2 / Java 25: 72 controles de runtime, 15 de entrega y siete
accesos generados correctos; dos clientes, E7 real, reinicios y datos corruptos.

## Estado E4 (08/12/2026)

Preparado AstralCazas: cuatro encargos con cinco niveles, pagos Vault, kills propias/
party cercana, invocación segura y retiro, cuatro jefes Mythic/BetterModel con avisos,
XP Cazador 1–9, botín pendiente, fabricación y ranking semanal. Cuatro sets nuevos
registrados en AstralSets (x0,9, Plaga/Sed de sangre/Fénix/Agujero negro) y jefes en
Bestiario E2. Armas usan IDs/habilidades/escala canónicos E7, evitando doble escalado.
Arte existente de Antigravity, sin dibujar/modelar. Accesos en /menu y Guía.
Privado por defecto; `/cazas publico si|no` sólo admin. Sin despliegue ni anuncios.
Entrega: [e4-cazas](../build/deploy/e4-cazas.md). Balance/límites: [CAZAS.md](CAZAS.md).
Pendientes FINAL remoto verificado, instalación, ubicación de Maestra, consola remota,
cliente y OK del dueño. Trepar por pared requiere clip adicional de Antigravity;
Vacío usa punto detrás sólo si es seguro y, si no, otro cercano. No se tocaron mundos.
Verificado en Paper 26.1.2 / Java 25: 128 controles de runtime, 13 de entrega y
28 regresiones de Defensa/gemas sin fallas. Dos clientes, economía real Vault/Essentials,
party, Bestiario, clones, tier y persistencia; alcance exacto en la entrega.

## Estado E5 (08/12/2026)

Preparado AstralPesca: seis cañas nativas con animación cast existente, carnadas,
doce peces con cuatro calidades, pez del día y colección propia E2; once criaturas
por zona con escala canónica, renacimiento y drops; diez modelos existentes y un
tentáculo provisional. Mareas E1 recibe 2p respirar/nadar y 4p +3 puntos de criatura/
+20% daño marino. Arpón lanzado con regreso y caña que atrae mediante armas E7.
Privado por defecto, sólo ByTrainx; `/pesca publico si|no` admin. Sin Set del Abismo,
sin anuncios ni despliegue. Entrega: [e5-pesca](../build/deploy/e5-pesca.md),
detalles: [PESCA.md](PESCA.md). FINAL remoto por verificar; delta propio, sin R2.
Cliente visual, consola remota y prueba del dueño en sala pendientes.
Verificado en Paper 26.1.2 / Java 25: 147 controles de runtime y 12 de entrega sin
fallas; seis cañas nativas, Océano sumergido, lava, Mareas, armas, E2 y reinicio.
Auditorías de terceros y referencias del delta aprobadas; alcance en la entrega.

## Estado E13 (08/12/2026)

Preparadas las ocho armaduras especiales fuera de Cazas: 32 piezas con arte E3e
existente de Antigravity, requisitos y escala x0,9 mediante AstralSets. Bonus 2p/4p,
loot por pieza con tablas E7, hitos de Hierro/páginas y tirada única por ruina E10;
orígenes en Bestiario/Colecciones, catálogo ilustrado y accesos en /menu y Guía.
Privado por defecto; `/armadurasnuevas publico si|no` sólo admin, uso sólo ByTrainx.
Se conserva la recarga del aliento al cambiar equipo/reconectar/reiniciar; aliados
sin persistencia y sin premios. No se aplica ascender a estas piezas.
Verificado en Paper 26.1.2 / Java 25: 149 controles de runtime y 9 de entrega sin
fallas, dos clientes y reinicio; 28 regresiones de Defensa/gemas aprobadas.
No desplegado ni anunciado. FINAL remoto sin confirmar: delta preparado y unión
con SHA-1 obligatorio; pendiente R2, servidor, consola remota y prueba visual.
Panel E8 reutilizado: panel propio pendiente de Antigravity. Fuentes, límites y
arte pendiente: [ARMADURAS_NUEVAS.md](ARMADURAS_NUEVAS.md).
Entrega: [e13-armaduras-nuevas](../build/deploy/e13-armaduras-nuevas.md).

## Estado E14 (08/12/2026)

Conectados Eco del Primer Guardián y Tentáculo Errante, seis iconos de Clanes y
panel propio Armaduras especiales (astral:e13) de la tercera vuelta de Antigravity.
Se reutiliza todo el arte sin dibujar/modelar. BetterModel compilado para los
17 modelos de E4/E5/E10, incluidos Maestra, Coloso, Lobo y Ahogado retocados.
E7 muestra los siete nombres aprobados, conserva IDs/UUID y migra sólo nombres
antiguos originales; respeta nombres personalizados. Todo privado por defecto.
Menús y versiones compatibles acumulados, todos los deltas y candidato FINAL
privado sobre la base del respaldo 2/12 (vigencia remota sin confirmar). El
combinador corrige rutas de atlas E2/E3 conservando los PNG byte a byte.
Pruebas Paper E4/E5/E9/E10/E13/E7 y comprobaciones de combinación en sus reportes.
Lista única: [expansion-entrega-final](../build/deploy/expansion-entrega-final.md).
No desplegado, sin R2 ni Discord; pendientes confirmación de base/hosting, formatos
TAB/nonchat actuales, ubicaciones, consola remota y revisión visual del dueño.
E11/E12 son las tandas del puente E4/E5, sin otros plugins. Se conservan los
pendientes de diseño anteriores del Atlas/puzzles E10 y clip de trepar E4.
