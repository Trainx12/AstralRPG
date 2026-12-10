# E8 - Semana y puntaje

Generador: `datapack-src/mazmods.py --jdk <bin Java25>`. Entrega aislada:
[e8-mazmorras.md](../build/deploy/e8-mazmorras.md). AstralMazmods 1.0.3,
AstralEstadisticas 1.1.0 y AstralRaros con integración E8. Paper 26.1.2 / Java 25.
Preparado, oculto y sin desplegar; no se aplicaron construcciones, R2 ni cambios remotos.

Retiro del terreno E8: [instrucciones y resumen por mazmorra](../build/deploy/retirar-secretos-2.md).
915 coordenadas reconstruidas desde ambas versiones de colocación y los mapas
locales anteriores a E8, repetidas en las seis copias. El retiro es condicional e
incluye pisos, decoración y cámaras excavadas. Se eliminan los comandos E8 de
creación y sus configs; sólo queda la recuperación del diario viejo de paredes y
la firma vacía de compatibilidad de la Brújula. Antes de instalar, revisar las
posiciones remotas de prefabs manuales: Git no permite reconstruirlas por sí solo.

`/mazmods publico si|no` pide `astral.mazmods.admin` (OP). Apagado de fábrica:
sólo ByTrainx por nombre/UUID puede ver y usar el sistema. OP ajenos siguen afuera.
Una copia compartida con alguien sin acceso no activa E8; si entra después,
se abortan los modificadores y se restauran atributos/paredes. Abrir/cerrar el
interruptor también cancela las partidas E8 activas; no convertir peleas a mitad.
Nada nuevo se anuncia a todos ni a Discord durante el piloto.

## Semana y combate

Lunes **05:00 Argentina**, con detección al arrancar y cada segundo. Se conserva la
semana en disco. La pareja de afijo/bendición usa un sorteo seudoaleatorio reproducible
por fecha, igual para todas las copias, sin reroll al reiniciar. Una partida conserva
su pareja al cruzar el cierre; su ranking se liquida cuando terminan/abandonan las
partidas de esa semana. Si se apaga el servidor, las partidas en curso se cancelan;
no se otorgan victorias ni extras por reiniciar.

Aplica a Bosque, Mina, Tumba, Cumbre, Forja, Santuario, Fosa y Nave, con sus nombres
Bukkit/cantidad de copias canónicos. **Infinita queda excluida**: tiene selección de
tier, velocidad y escalado temporal propios. No se cambia su ranking.

| Afijo | Efecto |
|---|---|
| Explosivos | Al morir un enemigo, círculo de radio 3 y aviso de 1 s; impacto de 6 de daño, sin destruir bloques. |
| Sangrientos | Charco rojo de radio 3, cinco impactos de 2 de daño, uno por segundo; sin modificar terreno. |
| Enjambre | Cola de oleadas ×1,30 redondeada hacia arriba, misma composición/tope vivo; enemigos comunes con 80% de la vida ya escalada. Fosa/Nave/acompañantes sin cola agregan un extra cada vez que sube ceil(apariciones ×0,30), con tags del controlador original. No duplica jefes. |
| Escudados | Los primeros dos golpes de un combo al mismo enemigo hacen 20% de daño. El tercero rompe el escudo. Cortar más de 2 s reinicia el combo. |
| Tormenta | Cada 10 s marca bajo cada integrante un círculo celeste de radio 3. Un segundo después, rayo visual e impacto de 2 de daño a quienes no salieron. |
| Furia del Jefe | +25% de velocidad de movimiento al jefe; se eligió la alternativa de velocidad para conservar las fases actuales. |

| Bendición | Efecto |
|---|---|
| Raros x2 | Probabilidad final de AstralRaros ×2, después de Suerte de E6/E7 y antes de su tope de 25%. No es otra tirada ni duplica el objeto. Requiere que E7 esté habilitado para el jugador. |
| Curación al matar | Recupera 3% de vida máxima al matar un enemigo, con tope en la vida máxima. |
| Prisa | Prisa I mientras esté en una partida elegible; dura como máximo 2 s al salir. |

Se modifican atributos reales sobre la escala existente, sin inventar valores por tier.
Renacimiento y Defensa conservan sus cálculos. Los extras copian atributos/equipo y
etiquetas de la criatura original; no se vuelve a aplicar `mob/roll`. Los enemigos
de reserva invulnerables y mascotas/invocaciones quedan excluidos.
Santuario tiene encuentros de Ancestrales: Enjambre sólo reduce/suma enemigos comunes
cuando existen; no inventa Ancestrales adicionales.

Inicio conectado a `astralstats inicio` después de teleportar la party; fin conectado
a `astralstats fin` antes de descartar sus datos. Un pulso por segundo sólo para copias
activas; apariciones por eventos y dos comprobaciones diferidas acotadas, sin NBT de
jugador ni búsquedas globales por tick. A las dos horas sin victoria se abandona E8.

## Nota y cofre

Se usa el tiempo real desde el ingreso de la party hasta el fin. Objetivos tomados
de `economia.TIEMPO_OBJETIVO`: Bosque/Cumbre 12 min, Mina/Forja/Fosa 10, Tumba 14,
Santuario 15, Nave 18. Caídas y mobs salen de AstralEstadisticas; incluye las caídas
a espectador que AstralParty ya avisa. Los secretos no cuentan ni se requieren para ninguna nota.

`daño_relativo` suma daño final recibido dividido por la vida máxima que tenía el
jugador al recibirlo, promediado entre integrantes originales. Así no se compara daño
bruto entre tiers. No se cuentan golpes cancelados ni exceso sobre vida/absorción.

```text
base = 94 + min(6, mobs × 0,1)
tiempo = min(30, max(0, segundos / objetivo_segundos - 1) × 20)
caidas = min(40, caidas_party × 10)
daño = min(20, daño_relativo × 0,5)
puntos = redondear(limitar(base - tiempo - caidas - daño, 0, 100))
S+ >=95; S >=85; A >=70; B >=50; C <50.
```

El cofre existente conserva su consumo único, fragmento, ruleta, cooldown y tier de
Renacimiento. Para su compatibilidad interna: C→3, B→4, A→5, S/S+→6 en `astral.nota`.
El reporte ilustrado y el título E8 muestran S+ correctamente. La ventana histórica
del cofre sigue mostrando S para S+; el extra/reporte permite distinguirlos.

| Nota E8 | Extra al reclamar, acumulativo |
|---|---|
| C | Sin material extra. |
| B | Gema Lumínica. |
| A | Además Cristal Refinado. |
| S | Además Gema Lumínica Perfecta. |
| S+ | Además Chispa Astral (bonus raro garantizado). |

El extra queda en `estado.yml` por UUID y mazmorra, consumido antes de entregarlo.
Sólo lo dispara el botón de cobro ya validado de `astralcofre` vía consola.
Un nuevo ingreso reemplaza lo pendiente anterior, como el cofre histórico. Reconectar
no duplica el extra ni el ranking. `astral.sincofre` excluye del reporte premiable,
registro y extra. Ante una caída abrupta durante un comando de premio se prefiere
no duplicar: puede requerir revisar manualmente un premio incompleto.

## Ranking semanal

`/mazmods ranking` y botón en slot 37: top tres por mazmorra, primero nota y luego
menor tiempo; una mejor marca por UUID. El orden exacto empatado usa UUID estable.
Piloto privado y resultados persistentes. Cierre separado lunes 05:00; no modifica
el cierre histórico de `rankings.py` a las 00:00. Premios de plata, tiradas, materiales
y multiplicador de XP reutilizan sus mismas tablas (`e8_rewards`). Quedan pendientes
para cuentas offline y se entregan por pasos, guardando avance antes de cada comando.
El ranking E8 no suma títulos nuevos al catálogo `/trofeos`.

## Retiro de secretos y salas (10/12/2026)

El dueno retiro secretos y acertijos de todas las mazmorras. El motor ya no
registra interacciones, pistas, recompensas ni displays. Configuraciones viejas
no los reactivan; los comandos E8 de colocacion ya no están registrados.
La Brujula Astral no devuelve objetivos E8. Las ruinas del Survival siguen intactas.

Los generadores ya no exportan construcciones ni prefabs E8. Los JSON, comandos y
schematics retirados se consultan desde Git en fc13cace y 0b49d46e, para evitar
reinstalaciones accidentales. build/mazmods/retirar-secretos.txt elimina las piezas
interactivas; retirar-secretos-2.txt restaura también el terreno desde el original.
Los prefabs manuales requieren comprobar sus coordenadas remotas antes de instalar.

## Presentación y pendientes remotos

Menú de 54 slots en `/menu` y Guía, con el panel `mazmorras_mods` y 14 iconos reales
de Antigravity. Ocupa sólo casillas libres del manifiesto, sin pintar objetos sobre
el fondo. Arrastre y teclas numéricas bloqueados. TAB: `%astralmazmods_linea%`.
`/mazmods cartel` fija un cartel flotante en el lobby elegido por el dueño, visible
sólo para quienes tienen acceso; no se coloca públicamente durante el piloto.

`pack-delta.zip` copia bytes del pack público ya exportado, sin dibujar arte. La
herramienta de combinación exige el SHA-1 del FINAL confirmado y preserva las
entradas ajenas; salida en el repositorio privado. Falta confirmar base remota,
publicar R2 por Claude, instalar, revisar consola y jugar con cliente real.
Nunca reemplazar mundos ni subir mapas al repo público.
