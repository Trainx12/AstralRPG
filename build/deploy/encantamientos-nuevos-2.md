# Segunda tanda de encantamientos — entrega para Claude

**Implementación local, sin despliegue remoto.** La tabla del plan enumera 14 nuevos (no 15):
28 contando la tanda anterior. Abiertos a todos, sin nuevos requisitos de skill, sin resource pack.
Usan el mismo catálogo `encnuevos.py`, módulo AstralMesaNuevos y score `#pub astral.encnuevos`.

## Archivos locales acumulados (ambas tandas)

| Archivo local | Destino exacto | SHA-256 acumulado |
|---|---|---|
| `build/AstralRPG-Items.zip` | `world/datapacks/AstralRPG-Items.zip` | `e1c385389d58e9c40513bc78e2874438ce1028860dbe82d085130e18963175a5` |
| `build/mesa/AstralMesa.jar` | `plugins/update/AstralMesa.jar` | `6c927cb85a01ed5eef1df38e05499ce80b77c011fd81b1dc7575ba508ada38a1` |
| `build/mesa/config.yml` | `plugins/AstralMesa/config.yml: integrar nombres/descripciones astral de ambas tandas` | `2507f775b919d7ef1f0a3a93e4aac1c47b538069afd689636ffb65df96350d87` |
| `build/clases/AstralClases.jar` | `plugins/update/AstralClases.jar` | `9bd5c6819589e564106d51be25157769898fbd766d54e7da7e8c28aba0513180` |
| `build/gomera/AstralGomera.jar` | `plugins/update/AstralGomera.jar` | `e4797321821fe15dee0c67d881d9167337a43117ffc80ddbdcc68733e6c3c064` |
| `build/economia/Skript/scripts/astral_economia.sk` | `plugins/Skript/scripts/astral_economia.sk` | `cf7dde59cce935364245adf43523246dbafc418439270dfaad6d925cb5f7f086` |
| `build/minas/Skript/scripts/astral_minas.sk` | `plugins/Skript/scripts/astral_minas.sk` | `07e9f6516346bc46660d2f7594b905b05c4aba0fe7dabf1e0be8865ca5dde434` |
| `build/gameplay/astral_armas_especiales.sk` | `plugins/Skript/scripts/special_weapons.sk` | `5a6d43d276544e65d9600d2238cb6bee5edee03d7d83b6e7ab6314559337b9b7` |
| `build/gameplay/astral_temple.sk` | `plugins/Skript/scripts/astral_temple.sk` | `614c5f2d25223e56adb66c3f046b7c78894fb02940ef365ede10159979527e7d` |
| `build/gameplay/astral_regen.sk` | `plugins/Skript/scripts/astral_regen.sk` | `60cc5dae4f84e8fb42ca51e0d0aedc1dd230fd9f1e2af9e47abee2a25dd25727` |

## Publicación aislada

El ZIP publicado parte de cb6ccf70 y modifica solo 14 registros y un tag de armas.
JAR/config de Mesa publicados conservan los precios de esa base. El árbol local conserva los cambios previos.
No instalar a ciegas el acumulado: incluye minis y otros pendientes previos del dueño.
| Ruta publicada | SHA-256 aislado |
|---|---|
| `build/AstralRPG-Items.zip` | `245de9c1aca62debc942e16580de121f8dcbe9c6ec8429ac344a9b432e4c9167` |
| `build/mesa/AstralMesa.jar` | `fc289404b760e07844afbbd1afaa235ffb62908743ac38196b68d634a4b2a03b` |
| `build/mesa/config.yml` | `bbcf11df93f8bcff0a003bc5dbda28a1fc6e9a4510e1f5330074ef1421d19955` |
| `build/economia/Skript/scripts/astral_economia.sk` | `85f15b6cd9d19c136f8f92b833156486d60806fd1a7cf22ea27f65bab63018a7` |

## Instalación conjunta a las 05:00

AstralMesa **1.6.5**, AstralClases **1.3.3**, AstralGomera **1.0.1**.
Confirmar el destino: la documentación señala Empower como principal y Aternos como copia.
Preparar los JAR en plugins/update usando el nombre exacto de cada JAR instalado; no dejar duplicados.
Si el panel no admite update, sustituir los JAR en plugins durante la parada programada.
Instalar datapack y todos los scripts de la tabla durante esa misma parada; conservar una sola copia
activa de special_weapons.sk. Integrar solo las claves de nombres/descripciones en el config remoto.
Conservar AstralMinasLimite, sus datos y su interruptor actuales; no actualizar su JAR en esta tarea.

**Requiere apagar y arrancar: entra en el reinicio diario de las 05:00. No recargar antes.**
No ejecutar reiniciopendiente, /reload ni PlugMan. Nunca sustituir mundos ni usar Worlds > Upload.
No cambiar permisos/interruptores de contenido previo. No publicar Discord antes de confirmar que está en vivo.
Después del arranque: comprobar versiones, datapack habilitado y consola sin errores nuevos.
Solo para correcciones posteriores, con todo el conjunto instalado:
`astralmesa reload` (descripciones), `skript:skript reload astral_economia`,
`skript:skript reload astral_minas`, `skript:skript reload special_weapons`,
`skript:skript reload astral_temple`, `skript:skript reload astral_regen`.
Esas recargas no sustituyen el reinicio inicial.

## Decisiones

- Francotirador captura origen y encantamientos al disparar. Cuenta tramos completos de 10 bloques, tope tres.
- Rebotes: blancos distintos, ordenados por distancia, con línea de visión; fuente de proyectil y protecciones normales.
  No encadenan ni disparan efectos de golpe cuerpo a cuerpo. Jugadores solo en mundos de arena/duelo con PvP activo.
- Nudillos: cuenta el mayor nivel entre manos; no suma ambas. Ráfaga se corta a los 40 ticks y no cuenta barridos internos.
  Puño de Hierro consulta AstralJefesInmunes/astral.sinestados como Escarcha.
- Sombra consume el primer golpe efectivo de cualquier arma por jugador y enemigo, aunque sea frontal;
  guarda la marca en el enemigo. No depende de invisibilidad y no agrega Sangrado.
- Barrido Amplio amplía el radio de AstralClases; Cosecha suma su cura porcentual con recarga de diez ticks.
- Prospector agrega una unidad, no un stack de Fortuna, en picado normal, taladro y Minero de Vetas.
  Comprueba pozo/rango/bloque y entrega todo mediante am_give/AstralMinasLimite; conserva recorte y autoventa.
- Saqueo aumenta solo pagos de mobs; el bono del que mata se aplica antes de repartir a la party.
  Admite nudillos de secundaria; usa el mayor nivel entre armas, sin sumarlas.
  La función de premios de jefes de mazmorra queda intacta, igual que minas, cofres y rankings.
- Experto cuenta solo la pechera. En Tala suma sus puntos porcentuales con Leñador Veloz; no modifica XP vanilla.
- Agilidad usa el atributo Bukkit para poder retirarlo al apagar el interruptor compartido; no modifica la velocidad base.
- No existe tabla de pesca por tier ni tier de Pesca en AstralProgression. Se usa el mayor tier entre
  Combate/Arquería/Hechicería, consultado al pescar. Agrega un material al pez, sin reemplazarlo:
  T1 fragmento_cristal; T2 cristal_arcano; T3 cristal_refinado; T4 netherita_reforzada; T5 nucleo_astral;
  T6 fragmento_ocaso; T7 esquirla_eclipse; T8 nucleo_supernova; T9 esencia_vacio; T10 corazon_fin.
  Son materiales existentes; la caña y el nivel se capturan al lanzar, incluida mano secundaria.

## Catálogo nuevo

- **Francotirador I–3:** +2% de daño por nivel cada 10 bloques al disparar; máximo +6/12/18%.
- **Rebote I–2:** 15/25% de saltar al enemigo más cercano a 5 bloques con 50% del daño. No vuelve a rebotar.
- **Ráfaga I–3:** Cada quinto golpe seguido hace +10/20/30% de daño. Se corta tras 2 s sin pegar.
- **Puño de Hierro I–2:** 5/10% de aturdir durante 0,5 s. Nunca a jefes.
- **Cosecha de Almas I–3:** Matar un mob cura 1/2/3% de vida máxima. Máximo una vez cada 0,5 s.
- **Barrido Amplio I–2:** +0,5 bloques por nivel al radio del tajo de la guadaña.
- **Sombra I–3:** +5% de daño por nivel al primer golpe a un enemigo si le pegás por la espalda.
- **Rebote de Piedra I–2:** La piedra pega a 1/2 enemigos adicionales a 4 bloques con 50% del daño.
- **Prospector I–3:** +2% por nivel de chance de un mineral extra en las Minas Astrales. No sale de las minas.
- **Leñador Veloz I–3:** +5% de XP de Tala por nivel con hacha o motosierra.
- **Suerte del Pescador Astral I–3:** +2% por nivel de chance de pescar un material de tu tier (Combate, Arquería o Hechicería: el mayor).
- **Agilidad I–3:** +2% de velocidad de movimiento por nivel.
- **Saqueo Astral I–3:** +3% de plata por nivel al matar mobs. No aumenta cofres, minas, rankings ni jefes de mazmorra.
- **Experto I–5:** +2% de XP de habilidades por nivel. Solo cuenta la pechera.

## Verificación y pendientes

52 pruebas de contrato/regresión aprobadas. Paper 26.1.2/JDK25: 101 comprobaciones aprobadas
con ZIP/JAR/config aislados de publicación; scripts de Economía, Minas, Rankings y ambas tandas cargados.
Incluye Ráfaga en secundaria, Sombra con AstralClases real, Francotirador por distancia,
Agilidad/retiro, Saqueo principal/secundaria/sin sumar manos, XP real por comandos de AuraSkills,
Cosecha/recarga, radio de Barrido, pesca de material T10 y ambos rebotes al 50% sin encadenar.
Las probabilidades se controlan en el ensayo; no se midió su frecuencia estadística.
La auditoría `tools/verificar_terceros.py` pasó sin arte privado en archivos versionados/ZIP.
`test_mesa`: dos aprobados y los mismos dos fallos previos documentados en la tanda 1:
366 filas frente a 368 funciones; espera AstralDecor 1.20.0 frente a 1.25.3 existente.
No se modificó AstralDecor ni su catálogo. No hay fallos nuevos de esas pruebas.
Sigue pendiente probar Prospector picando con cliente, autoventa/inventario lleno en el servidor real,
el PvP con jugadores y la presentación/controles. No se afirma instalación ni revisión de consola remota.

Pruebas reproducibles desde la raíz (JDK25/Python con PyYAML, Pillow y NumPy):
`python -m unittest discover -s datapack-src -p "test_encnuevos*.py"`
`python tools/probar_encnuevos_paper.py --java <java25.exe>`
Para las copias aisladas: agregar `--artifacts .local/encnuevos-tanda2-publicacion` al ensayo Paper.
El ensayo NMS sin cliente no sustituye la prueba visual del dueño ni la revisión de consola remota.
No instalar EncMagiaProbe.jar ni los scripts de prueba.
Generadores: build.py, mesa_encantamientos.py, clases.py, gomera.py, minas.py y economia.py;
los tres plugins requieren `--jdk <java25-bin>`. `deploy_encnuevos_tanda2.py` prepara las variantes aisladas
y regenera este manifiesto. `encnuevos.py` también dirige a esta entrega vigente;
el documento de la tanda 1 queda como antecedente histórico.

## Discord (texto listo; publicar tras confirmar en vivo)

Llegan 14 encantamientos nuevos a la Mesa Astral, disponibles para todos: mejoras para arcos,
nudillos, guadañas, cuchillos y Gomera, más oportunidades de minerales y materiales de pesca,
XP de habilidades, velocidad y plata al derrotar mobs. Todos usan porcentajes pequeños;
los rebotes no se encadenan y Puño de Hierro no aturde jefes. No hay requisitos nuevos de habilidad para encantar.
