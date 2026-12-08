# Árbol Minero — E3

AstralArbolMinero 1.0.0, Paper 26.1.2 / Java 25. Privado por defecto para ByTrainx
(UUID offline conocido o nombre). Un OP distinto tampoco accede. Admin:
`/arbolminero publico si|no`; el estado se guarda en config. Además requiere que E2
esté habilitado para ese jugador; abrir E3 no abre E2. No anuncia nada al servidor.

Generador: `datapack-src/arbol_minero.py --jdk <bin-java25>`; runtime independiente
`runtime/AstralArbolMinero.java`. Usa la API pública de AstralColecciones.
Entrega exacta y controles manuales: [e3-arbol-minero](../build/deploy/e3-arbol-minero.md).

## Progreso retroactivo

`progreso = max(suma ponderada E2, colección minas_astrales E2) + XP total Mining / 10`.
Se conserva el máximo alcanzado: bajar XP o renacer no quita puntos comprados.
Se usa el mayor de minerales y Minas porque el ranking general puede representar
los mismos bloques. No se suman dos contadores solapados como si fueran distintos.
AuraSkills aporta XP del nivel actual más los requisitos de niveles anteriores,
leídos de su API/config vigente. No se inventa un equivalente de nivel o una escala de combate.

| Colección E2 | Peso por bloque |
|---|---:|
| Carbón, cobre, redstone, cuarzo | 1 |
| Hierro, lapislázuli | 2 |
| Oro | 3 |
| Amatista, obsidiana | 5 |
| Diamante, esmeralda | 10 |
| Escombros ancestrales | 50 |

| Corazón Astral | Progreso mínimo | Puntos totales |
|---|---:|---:|
| 1 | 0 | 3 |
| 2 | 1.000 | 6 |
| 3 | 5.000 | 9 |
| 4 | 15.000 | 12 |
| 5 | 40.000 | 15 |
| 6 | 100.000 | 18 |
| 7 | 250.000 | 21 |
| 8 | 600.000 | 24 |
| 9 | 1.500.000 | 27 |
| 10 | 4.000.000 | 30 |

La retroactividad hereda los límites de E2: estadísticas vanilla desde su comienzo,
pero Minas sólo tiene el mínimo del ranking disponible y el conteo desde E2.
No existe un total histórico íntegro de bloques de los taladros anterior a esos registros.
El primer polvo se calcula después de cargar E2/Aura y esperar diez segundos de sesión,
para permitir la siembra del ranking de E2. `min(10.000, floor(progreso/20))`, una sola vez.
Los bloques durante esa espera contribuyen al histórico; después dan polvo vivo.
Reconectar, reiniciar, renacer y reiniciar el árbol no renuevan esa semilla.

## Nodos y balance

18 pasivos con tres rangos y tres activas de un rango: 21 nodos. Cada rango usa
un punto y `100 × rango²` polvo: 100, 400 y 900. Los pasivos de cada rama requieren
el nodo anterior aprendido; sus tres escalones piden Corazón 1, 4 y 7.
Las activas piden Corazón 3; aprenderlas no permite usarlas simultáneamente.
Los nombres, casillas y efectos individuales salen de `build/arbol-minero/catalogo.yml`.

| Rama (tres nodos) | Efecto por rango |
|---|---|
| Velocidad | +1 carga de Prisa en cada nodo; 1–3 cargas dan Prisa I, 4–6 II y 7+ III |
| Fortuna | +2% de probabilidad de duplicar los drops en cada nodo |
| Taladros | Motor: +1 carga Prisa; Filtro: +5% polvo; Broca: +2% duplicar drops, usando taladro |
| Plata | +1% por rango en cada nodo sobre la venta rápida vigente de Minas; máximo +9% |
| Polvo | +5% por rango en cada nodo |
| Reserva | Primer nodo: +1 carga Prisa; segundo: +1% duplicar; tercero: +5% polvo |

Los puntos limitan la combinación; no se pueden completar todas las ramas a la vez.
Fortuna pasiva como máximo teórico +27% con taladro; Lluvia la lleva a 100% de
probabilidad de duplicar, nunca a triple drop. Conserva Fortuna vanilla, herramienta,
Silk Touch y el cálculo de cobre existente. Polvo: 1 por bloque aceptado más bonus
acumulado en fracciones, sin azar ni pérdida por redondear bloques individuales.
No da polvo en creativo, lobby, arenas o mazmorras. Prisa dura tres segundos tras
minar y tiene tope III; no se rebajan pociones mejores de otras fuentes.

| Activa elegida | Duración | Enfriamiento compartido |
|---|---:|---:|
| Pulso Minero | 3×3 por 5 s | 180 s |
| Lluvia de Gemas | Doble drop por 10 s | 180 s |
| Ojo del Topo | Resalta hasta 32 minerales dentro de 9×9×9 por 15 s | 120 s |

Agacharse + clic derecho con pico activa la elegida. Clic derecho sobre una activa
aprendida la elige sin pagar de nuevo; comprar una también la selecciona.
Cambiar la elección no reinicia el cooldown; éste se persiste al desconectar.
Cambiar de mundo corta el efecto. Las marcas de Ojo son BlockDisplay no persistentes,
visibles sólo para quien lo usó; se retiran al vencer, salir, cambiar mundo o cerrar el plugin.
Se inspecciona una sola región pequeña al activarlo, sin cargar chunks nuevos.

Reinicio: Shift + clic en el botón inferior cobra `1.000 × nivel` plata mediante Vault,
devuelve exactamente el polvo gastado, libera puntos y deselige la activa. No devuelve
el pago en plata ni borra el cooldown. Si falta saldo o proveedor no cambia el árbol.

## Integración, interfaz y datos

`/arbolminero` abre la constelación ilustrada sobre el marco propio del Atlas;
fuente independiente `astral:e3`, iconos de 72 px. `/menu` → Guía y primera tarjeta
de Guía ofrecen Shift derecho, condicionado al permiso temporal de E3. Se conservan
clic normal, derecho de E1 y Shift izquierdo de E2, con sus requisitos particulares.
El generador entrega variantes acumuladas de E2; regenerar E3 después de cambiar E1/E2.

Minas: la variante de E3 conserva el script generado de `minas.sk`, que sigue
validando pozo, rango y material. El efecto de conteo agrega
polvo sólo desde `am_count`; Fortuna modifica `am_drops`, y todo pasa después por
`am_give`/AstralMinasLimite, incluida autoventa y sobrantes. Pulso usa el área existente
3×3 sin achicar un taladro 4×4. No toca `/subir`, renacer, limpiar piso ni regeneración.
Plata multiplica al final de `am_sell_value`: conserva el recorte 25/11, rango y renacer;
no afecta Bosque ni precios de apertura. Las extensiones de Skript se registran desde E3,
por lo que la variante E3 requiere el JAR cargado: instalar juntos. `minas.py` conserva
su salida base sin esta dependencia; regenerar E3 al final tras cambios de Minas.

Survival (world, world_nether, world_the_end): drops por BlockDropItemEvent y polvo
tras confirmar el bloque roto; Pulso rompe vecinos mediante `Player.breakBlock`,
que vuelve a pasar por eventos y protecciones. No llama a setType para romperlos.
No cambia daño, Defensa, tier x5 ni dificultad de renacimiento.

Estado por UUID en `plugins/AstralArbolMinero/players/`: carga asíncrona, guardado
serializado con reemplazo atómico cada minuto, al comprar/elegir/reiniciar y al salir.
Un YAML inválido bloquea ese jugador y se conserva sin sobrescribir con cero.
No se inspecciona NBT de jugadores por golpe; no hay bucle global por tick.
Progreso se consulta cada cinco segundos y al abrir/comprar. Un cierre abrupto puede
perder hasta un minuto de polvo; Vault/YAML no forman una transacción única frente
a corte eléctrico justo durante reinicio del árbol. Conservar respaldos de players/.

No desplegado. Revisión visual con cliente, base FINAL vigente y prueba del dueño
con las protecciones del servidor siguen pendientes; ver entrega.

## Verificación local

Paper 26.1.2 con dos clientes: 34 comprobaciones de runtime sin fallas, tres de
Skript (doble drop, límites y Pulso sin achicar taladro 4×4) y tres de entrega
(menús E1/E2 conservados, regeneración idempotente e iconos 72 px).
AstralMinasLimite real conserva el PDC de los drops; Vault real usa proveedor de
prueba. Mil eventos de minado: 5 ms en este ensayo. Reconectar conserva polvo,
elección y semilla; el cooldown no se reinicia. Hash y resultados en
`build/arbol-minero/pruebas.json`.

La duplicación en Survival divide los excedentes en pilas válidas: 48 unidades
dan 96, sin perder el sobrante al superar 64. Los colores del menú se convierten
a componentes Adventure; la vista generada se revisó, falta validarla en cliente.

Las regresiones existentes dieron 26/27: falla previa en
`test_economia.Skript.test_generado_al_dia` porque la salida de economía ya difiere
de su generador (bonus de mascotas). Ninguno de esos dos archivos cambia en E3.
No se regeneró ni publicó esa salida ajena como parte de esta tanda.
