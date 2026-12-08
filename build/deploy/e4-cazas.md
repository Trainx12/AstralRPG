# E4 — Gremio de Cazadores

Preparado local. Privado por defecto; sin despliegue ni anuncios. Paper 26.1.2 / Java 25.

| Local | Destino | SHA-256 |
|---|---|---|
| `build/cazas/astral_rankings.sk` | `plugins/Skript/scripts/astral_rankings.sk` | `533ef984f5024c0767af2f53d23394746e5e0b6702889b7686246af2f29dc2a3` |
| `build/cazas/AstralCazas.jar` | `plugins/AstralCazas.jar` | `3e69a1bcd0406b72d11e543b73c57ccc64e8d970c5ad79c964ea431a449dade5` |
| `build/cazas/AstralColecciones.jar` | `plugins/AstralColecciones.jar` | `a846f2a3d63b5f2da89b4d3ef09c1212ee2800402269396a1971daea92c9949d` |
| `build/cazas/AstralSets.jar` | `plugins/AstralSets.jar` | `a88d43c00c508495f8bde28c0140ad5a7c4e563986ea01bbe280dd0ba23a0e62` |
| `build/cazas/cazas-skills.yml` | `plugins/MythicMobs/Skills/cazas-skills.yml` | `22360805da5bc81a69ce106d1b41bbff809582460ea5a88dea07eb4a8db9e4ca` |
| `build/cazas/cazas.yml` | `plugins/MythicMobs/Mobs/cazas.yml` | `f79de36f3fd4bfa86e4c86f3165d1909e1fd4c7d6470cdba918e077ac4b68da4` |
| `build/cazas/config.yml` | `plugins/AstralCazas/config.yml (primera instalación)` | `abed42c44679e40d83f86442d7e7e317977f8561091a15ff6b6b984ced094f30` |
| `build/cazas/guia_astral.yml` | `plugins/DeluxeMenus/gui_menus/guia_astral.yml` | `051eda2d8b6c0b48c6c01fe1caf938ac661202ff156dd6a1ff15a06330f91230` |
| `build/cazas/model-delta.zip` | `DELTA, no instalar como pack completo` | `f47e25aa3e6acd1c3fd7660d1c00cb65e3c087c37b5aa403187835f8c76a0e2f` |
| `build/cazas/pack-delta.zip` | `DELTA, no instalar como pack completo` | `be049f94b5f04a3f4022185bd5e955bd276354bf2501c78fb71d334c299e76b7` |
| `build/cazas/principal.yml` | `plugins/DeluxeMenus/gui_menus/principal.yml` | `fe8ebbf431f4b25e8f9faf785cf57ae1f159a4755afc328e1abf45cc054d8747` |
| `build/models/astral_rey_colmena.bbmodel` (Antigravity existente) | `plugins/BetterModel/models/astral_rey_colmena.bbmodel` | `49173def03af890e3f31adc13296bd06a601a808ab494218c8523f73dd8da316` |
| `build/models/astral_lobo_eclipse.bbmodel` (Antigravity existente) | `plugins/BetterModel/models/astral_lobo_eclipse.bbmodel` | `32caa74faeeaf3abcf30792b2075140a3aaea2d8ebcf1bde63d5a4f3131f3936` |
| `build/models/astral_senor_brasas.bbmodel` (Antigravity existente) | `plugins/BetterModel/models/astral_senor_brasas.bbmodel` | `c1408e3aa218fdaffadbf0db636b4f73f9e2363e01a4d1f735255844e3ea32d9` |
| `build/models/astral_coloso_vacio.bbmodel` (Antigravity existente) | `plugins/BetterModel/models/astral_coloso_vacio.bbmodel` | `8099ab0c22599e1b1917d946433cf6519f56c80109fe03f7e7fc61803df652c5` |
| `build/models/astral_npc_maestra_gremio.bbmodel` (Antigravity existente) | `plugins/BetterModel/models/astral_npc_maestra_gremio.bbmodel` | `3532bea2da118adc7242ffeb1ae782be2ddd1f4c3420aa20410dfe9d5a2bc621` |

Ensayo de este JAR: 130 controles de runtime y 13 de entrega, sin fallas.

## Instalación y dependencias

Implementación oculta: `/cazas publico si|no`, permiso `astral.cazas.admin` (OP).
Por defecto solamente ByTrainx, por UUID canónico o nombre. Otro OP no obtiene uso.
No abrir al público ni anunciar Discord hasta prueba y aprobación del dueño.

Generar desde la raíz:

```text
python datapack-src/cazas.py --jdk <bin-java25> --server .local/testsrv
```

Requiere E1 (incluido AstralSets actualizado y su complemento final de Defensa), E2
(AstralColecciones actualizado), E7 (AstralAccesorios, AuraSkills y su complemento
final de daño), MythicMobs y BetterModel. Vault y proveedor económico para contratar;
AstralParty para compartir bajas. Conservar AstralJefesInmunes y AstralTamanos actuales.
Los JAR E1/E2 de esta entrega conservan sus catálogos publicados y agregan API E4;
**instalar los tres JAR de build/cazas juntos**, sin sobrescribir config ni datos E1/E2.

1. Confirmar destino: CLAUDE.md documenta Empower vigente; Aternos es copia. No se
   accedió a ninguno. Si el destino fuera Aternos y no permite JAR propio, informar
   el bloqueo; no usar APIs privadas ni eludir restricciones.
2. Respaldar los destinos de la tabla y plugins/AstralCazas/. Conservar data.yml,
   ubicaciones, cuentas y demás configuraciones. Config E4 sólo en primera instalación.
   Cotejar nombres Bukkit de Survival: `world`, `world_nether`, `world_the_end`.
3. Apagar/subir/arrancar en el reinicio autorizado o diario. **Reinicio completo
   obligatorio** por los JAR; no `/reload`, PlugMan ni reiniciar por cuenta propia.
   Instalar los cinco modelos existentes de Antigravity, ambos YAML de MythicMobs
   y los menús. Si el menú remoto cambió, aplicar sólo el item `e4_cazas` a una
   casilla libre; las salidas se basan en HEAD/E10 y preservan E1–E10.
4. Preparar el FINAL sobre el SHA-1 leído realmente de server.properties:

```text
python tools/preparar_cazas_final.py --base <FINAL-instalado.zip> --sha1 <SHA1-verificado> --out .local/e4-final/AstralRPG-Textures-FINAL.zip
```

   `build/cazas/pack-delta.zip` **NO es un pack instalable**. Sólo trae panel E4,
   materiales/trofeos existentes y las cuatro armaduras de Antigravity. Preserva
   todas las entradas de la base y suma referencia `astral:e4` a la fuente default.
   No se verificó la base instalada: no se generó ni publicó un FINAL supuesto.
   El FINAL debe conservar también las cuatro armas E7 y el resto de expansiones
   que se instalen. Claude publica en R2 al desplegar, verifica descarga y cambia
   `resource-pack-sha1`. Esta tarea no sube a R2.
5. Arranque: revisar consola, `version AstralCazas`, `version AstralSets`,
   `version AstralColecciones`, `cazas publico no`, `dm reload`. Los JAR no admiten
   recarga en caliente. Si después sólo cambia YAML: `mm reload`, `bettermodel reload`
   (según modelos) y `dm reload`, sin repetir recargas innecesarias.
6. En lobby, el dueño elige la posición libre y ejecuta `/cazas maestra` una sola
   vez. Crea `astral_npc_maestra_gremio` con el modelo y saludo de Antigravity,
   guarda UUID y abre la ventana al interactuar. No se inventaron coordenadas ni
   se tocaron construcciones. Conservar WorldGuard `block-plugin-spawning: false`,
   región protegida y excepción ClearLag CUSTOM/clearlag_exclude existentes.
7. `/ranking cazas` es un acceso a `/cazas ranking` agregado en rankings.py.
   Para instalarlo sin pisar el script remoto, agregar al inicio del trigger
   `/ranking` (antes de los otros argumentos) y recargar ese script:

```text
if arg-1 is "cazas":
    execute player command "cazas ranking"
    stop
```

   Salida de integración: `build/cazas/astral_rankings.sk` →
   `plugins/Skript/scripts/astral_rankings.sk`; comparar con remoto y aplicar el
   bloque si difiere. Recarga: `skript:skript reload astral_rankings`.

Nunca sustituir mundos, subir mapas ni usar Worlds > Upload sobre world.
No se modifican bloques, clima/hora global ni archivos de mundos.

## Contratos y balance

Un contrato activo por UUID. Se paga al aceptar, sin devolución al cancelar.
Aceptar exige supervivencia/aventura, el mundo correspondiente, plata suficiente,
Cazador/tier mínimo y haber cobrado el botín anterior. OP no saltea el saldo.
Los encargos de Brasas se progresan en Survival Nether; Vacío en Survival End;
Colmena/Eclipse en Survival overworld. Quedan excluidos lobby, granjas de pruebas,
mazmorras y minijuegos. Las mascotas/invocaciones y auxiliares de jefes no cuentan.

| Nivel | Plata | Bajas | Cazador | Tier mínimo | XP | Vida × VIDA_REF | Daño × DANO_GOLPE_JEFE |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2.500 | 15 | 1 | 1 | 50 | 4 | 1 |
| 2 | 10.000 | 30 | 3 | 3 | 125 | 6 | 1,2 |
| 3 | 40.000 | 50 | 5 | 5 | 300 | 9 | 1,4 |
| 4 | 150.000 | 75 | 7 | 7 | 700 | 13 | 1,6 |
| 5 | 600.000 | 100 | 9 | 8 | 1.500 | 18 | 1,8 |

Cazador 1–9: XP acumulada 0 / 100 / 300 / 700 / 1.500 / 3.000 /
5.500 / 9.000 / 14.000. Tier fijado al contratar (`astral.wt`, 1–10): no permite
contratar con arma débil y cambiar el tier del jefe antes de invocarlo. Vida y daño
salen de escala.py; se mantiene su referencia x5 por tier y vida real de mobs.
Renacimiento: modificador canónico `astral:renac`, vida ×(1+n); daño ×(1+0,5n),
sin duplicar el factor cuando está AstralProgression. Defensa usa el circuito Hypixel.
MythicMobs no lleva campo Damage: E4 asigna el atributo ATTACK_DAMAGE real,
porque las variables numéricas de Mythic requieren Premium en esta edición.

Las kills del jugador se comparten con miembros actuales de AstralParty a hasta
48 bloques, en el mismo mundo, habilitados y con contrato compatible. Cada uno
paga/progresa su propio encargo; no se cobra ni asigna un contrato a otros jugadores.
Al completar, aparece el jefe a ocho bloques si hay piso sólido 5×5 y seis bloques
libres, dentro del borde, sin agua/lava/fuego ni cargar chunks nuevos. Si falta
sitio, `/cazas invocar` reintenta; nunca construye una plataforma.

La bossbar violeta indica bajas y luego vida. Captura los participantes cercanos
al invocar; terceros no pueden pegar ni cobrar. Sale/cambia mundo/muere/se aleja
48 bloques o pasan diez minutos: jefe y auxiliares se retiran, sin premios.
El contrato conserva las bajas completas y permite reintentar con `/cazas invocar`.
No se guardan entidades de encuentros. Al reiniciar no se vuelve a invocar solo.

Cada habilidad tiene título y área de partículas 1,25–2 s antes. Aviso queda por
título aun con efectos apagados. Colmena: red (lentitud sin colocar telarañas),
crías con explosión de veneno sin romper bloques, salto; en segunda fase salto
más alto y cinco crías. Eclipse: marca +50% daño 8 s, tres lobos, furia y noche
**individual** en segunda fase. Brasas: charco temporal, escudo de tres golpes
cuerpo a cuerpo con carga ≥90%, meteoros. Vacío: desplazamiento cercano seguro,
tres clones falsos del mismo modelo (desaparecen sin botín al golpearlos), pulso
con atracción. Coloso de 5,64 bloques según arte, no 40. Animaciones de habilidad,
idle/caminar/ataque/muerte reutilizan los cinco modelos de Antigravity, s=1.

## Botín, equipo y ranking

Cada victoria guarda botín personal; `/cazas cobrar` retira con suficientes casillas.
Material: 2+nivel unidades garantizadas; pieza aleatoria 20%+5%×nivel;
arma propia 5%+nivel; trofeo raro nivel/1.000. Sin anuncios globales.
`/cazas fabricar <colmena|eclipse|brasas|vacio> <casco|pechera|pantalones|botas>`:
32 materiales del tipo producen una pieza. Sólo reconoce materiales PDC E4.
Los trofeos son objetos distintos y no sirven como materiales.

Armas E7 existentes: `aguijon_colmena` (Colmillo de la Colmena), `colmillo_eclipse`
(Garra del Eclipse), `martillo_brasas` (Brasa Eterna), `daga_vacio` (Fragmento del
Vacío). E4 conserva los IDs/PDC canónicos para que E7 aplique daño, habilidades,
maná y cooldown ya implementados. No se registran dos veces en el plugin previo
AstralEspecialesTier: ese archivo es trabajo ajeno sin publicar y duplicaría la
escala. El aspecto y la habilidad vienen de E7; el nombre visible de premio usa E4.

Los dieciséis objetos de armadura usan `armaduras_nuevas`, sus cascos 3D, iconos y
texturas equipadas. No son emblemas. Se registran en AstralSets: base T1 al 90%,
Defensa y vida adaptables al tier al 90%, bonus de 2p/4p por familia. Necesitan E1
habilitado para el jugador, además de E4; arenas/PvP y minijuegos siguen excluidos.

- Colmena 2p: +5% contra arañas; 4p Plaga: tres pulsos de 15% de espada del tier,
  uno por segundo, recarga 8 s. Se interrumpe al quitar piezas/alejarse.
- Eclipse 2p: +5% a enemigos con menos de 50% vida; 4p Sed de sangre: cada golpe
  cura 2% de vida máxima, máximo una vez por segundo, respetando evento de curación.
- Brasas 2p: +5% en Nether; 4p Fénix: evita daño letal excepto vacío, restaura
  30% de vida, recarga 5 min (persistente). No reemplaza el tótem si ya se canceló daño.
- Vacío 2p: +5% en End; 4p Agujero negro: atrae hasta seis enemigos a cinco bloques
  y hace 25% de espada del tier, recarga 20 s. Respeta cancelación de daño.

Los cuatro IDs de jefe se registran en el Bestiario E2 sin reemplazar su config.
El listener E2 cuenta una sola muerte por ID. Ranking E4 persistente por semana
(lunes 00:00 Argentina), top 10 por victorias; semanas previas se conservan. No
inventa premios monetarios semanales; se accede por menú, `/cazas ranking` o
`/ranking cazas`. E9 registra los jefes por sus tags existentes, sin doble notificación.

Persistencia: guardado atómico en data.yml; progreso y cooldowns se consolidan cada
5 s sólo cuando cambiaron; contratos/victorias/cobros/cancelaciones se guardan en el
momento. Corrupción o error de escritura bloquean el sistema sin borrar datos.
Ante caída abrupta pueden perderse hasta cinco segundos de bajas; retiro de botín
se guarda antes de añadir al inventario para evitar duplicación por reconexión.
Si el proceso cae justo entre ese guardado y la entrega, revisar respaldo para
reponer manualmente; no hay transacción atómica con inventario o Vault externos.
No se hacen búsquedas NBT de jugadores por golpe ni barridos globales por tick:
un pulso/segundo sólo de contratos activos, auxiliares acotados a seis, avisos por
encuentro. Perfil de carga real con jugadores remotos pendiente.

## Probar en /sala

1. `/modo admin`, `/sala`, `/cazas publico no`. Comparar con otra cuenta OP: sin
   acceso, NPC/jefes privados ni extracción de ítems. `/menu` y Guía llevan al
   panel ilustrado. Revisar los cuatro pergaminos, selector 1–5, lore/precios,
   trofeos reales en slots; Shift/hotbar/doble clic/arrastre no sacan objetos.
2. En sala, preparar un claro seguro (suelo 5×5, alto 6, a ocho bloques del dueño).
   Pasar a supervivencia en la sala y usar `/cazas prueba <caza> <1..5>` (sólo
   dueño/admin en `sala_dueno`). No paga ni entrega XP/botín/ranking. `/cazas cancelar`
   termina la prueba. `/cazas equipo <caza>` da las cuatro piezas sólo en sala.
3. Equipar 2p/4p de cada familia, sacar piezas, mezclar sets y cambiar tier 1/5/10;
   comparar Defensa/vida x0,9, Protección/gemas y lore E1. Probar Plaga, curación,
   Fénix letal/no vacío/cooldown tras reinicio y Agujero negro con mobs protegidos.
4. Probar cada jefe con cliente: animaciones, cajas AstralTamanos, aviso antes del
   impacto, esquivar fuera del área, segunda fase al 50%, romper escudo con tres
   ataques cargados, distinguir clones y evitar pulso. Jefes sin veneno/fuego/hielo.
5. En Survival correcto: pagar contrato, bajas propias/party cerca/lejos y en otra
   dimensión; falta de plata, nivel, inventario y encargo duplicado. Probar despeje
   insuficiente y reintento seguro. Salir/alejarse/morir/cambiar mundo/timeout retiran
   jefe y auxiliares; reconectar/reiniciar preservan contrato sin entidades duplicadas.
6. Ganar/cobrar sin espacio/con espacio/repetir, fabricar pieza con 31/32 materiales,
   verificar ID/aspecto de las cuatro armas E7, maná/habilidades/tier, materiales y
   trofeo distinto. Bestiario incrementa una vez; ranking semanal y XP exactos.
7. Consola sin errores, medir spark antes/después bajo carga real. No abrir al público.

## Arte faltante para Antigravity y pendientes

No se dibujó, modeló ni regeneró arte. Se usa todo el arte E4 existente, incluidas
armaduras y sus variantes equipadas. Revisión con cliente del marco, glifos,
iconos, hitboxes y animaciones pendiente. No se generaron renders nuevos: revisar
`build/previews/arte-jefes-caza.png`, `arte-maestra.png`, `arte-menus.png` y
`armaduras-nuevas-*.png` existentes. Si se exige una animación distinta de trepar
por pared/lluvia cenital para fase 2 de Colmena, falta ese clip en
`astral_rey_colmena` (hoy usa salto_colmena y crías en el piso); no inventar modelo.
El teletransporte de Vacío prioriza un punto seguro cercano, que puede variar del
punto exacto detrás del jugador. No afirmar que estas dos aproximaciones equivalen
al diseño visual definitivo.

Pendientes: confirmar SHA-1 del FINAL instalado, combinar deltas E7/arte si faltan,
publicación R2 por Claude, instalación, ubicación NPC, consola remota, pruebas con
cliente y aprobación del dueño. No se realizó despliegue en Aternos ni Empower.

## Verificaciones locales

Paper 26.1.2 / Java 25: 128 controles de runtime y 13 de entrega sin fallas,
dos clientes reales, MythicMobs gratuito, BetterModel con los cinco modelos,
Vault/Essentials y AstralParty/PlaceholderAPI. Bajas compartidas cerca/lejos,
cuatro victorias y entradas del Bestiario, cobro/fabricación, escudo y clones
diferidos, vida/atributo de daño T1/T5/T10, reinicio, contrato/botín/XP/ranking y
cooldown persistentes; datos corruptos bloquean sin sobrescribir. Ver hash del
JAR en `build/cazas/pruebas.json`. Además, 28/28 regresiones existentes de
`test_defensa_xp` y `test_gemas`. Sintaxis de seis fuentes Python validada.
No certifica las cuatro habilidades de set con cliente, todos los ataques de
segunda fase, perfil de carga remoto, interfaz visual ni consola de producción.
El script completo de rankings no se cargó en el ensayo aislado; el bloque nuevo
es un desvío a un comando ya verificado de E4, y se debe revisar al recargarlo.
