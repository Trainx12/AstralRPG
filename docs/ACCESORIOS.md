# E7 — Bolsa, Poder Mágico, raros y armas

Preparado en privado. No desplegado ni anunciado. Generación:
`python datapack-src/accesorios.py --jdk <bin Java25>`.
Entrega: [e7-accesorios](../build/deploy/e7-accesorios.md).

AstralAccesorios y AstralRaros tienen interruptores independientes
`/accesorios publico si|no` y `/raros publico si|no`, sólo permiso admin
(OP por defecto). Ambos apagados inicialmente. Uso sólo ByTrainx por nombre o
UUID autorizado; ser OP no concede acceso al piloto. Raros también requiere
Accesorios habilitado. Arenas y minijuegos suspenden ambos sistemas.

## Bolsa y comercio

42 accesorios: 14 líneas × talismán/anillo/reliquia. Cada objeto tiene UUID PDC,
una unidad por pila y modelo propio. Se guardan los objetos completos en PDC del
jugador: no se convierten en permisos ni se pierde el objeto al morir. Persisten
filas, afinación e hitos de recompensa. Un dato corrupto bloquea esa Bolsa y se
conserva para reparación; no se borra silenciosamente.

`/accesorios` abre estantes ilustrados. Clic simple en inventario deposita; clic
en Bolsa retira si hay espacio. Teclas numéricas, arrastre, doble clic, shift y
offhand no mueven objetos del menú. No es un cofre real ni acepta tolvas.

De 2 a 6 filas totales: una de controles, 9/18/27/36/45 espacios para objetos.
Se permiten piezas repetidas guardadas pero **sólo suma la mejor etapa de cada
línea**, incluido su Poder Mágico. Así las piezas inferiores pueden conservarse
para combinar o vender, sin aumentar stats.

| Ampliación | Plata | Niveles de colección sumados |
|---|---:|---:|
| 2 → 3 | 250.000 | 5 |
| 3 → 4 | 1.000.000 | 15 |
| 4 → 5 | 3.000.000 | 30 |
| 5 → 6 | 8.000.000 | 50 |

Suma niveles E2 de `oak`, `iron`, `amethyst`, `wheat`, `cod`, `vanilla_zombie`.
El pago usa Vault y sólo amplía después de una transacción exitosa.
Combinar usa tres objetos idénticos del inventario (no Bolsa) y da una etapa
siguiente. No permite reliquia → otra etapa; no consume otros objetos PAPER.
`/accesorios mejorar` o botón de combinar sosteniendo una pieza.

Retirar permite `/ah sell`: UUID/meta completos se conservan. Son objetos
singulares: **sólo Subasta**, no se agregan al Bazar de productos fungibles.
La compatibilidad efectiva con el JAR remoto de CrazyAuctions requiere prueba
en sala. No se alteró su configuración ni se promete una subasta ya verificada.

## Bonus y afinaciones

| Línea | Bonus por etapa (1/2/3) | Origen |
|---|---|---|
| Roble | Vida 1/2/3% | colección Roble |
| Hierro | Defensa 1/2/3% | colección Hierro |
| Amatista | Maná 1/2/3% | colección Amatista |
| Cosecha | Fortuna 1/2/3% | colección Trigo |
| Coral | Velocidad pesca 1/2/3% | colección Bacalao |
| Estrella | Suerte Mágica 1/2/3% | bestiario Zombi y raro |
| Colmena | Daño artrópodos 2/4/6% | caza y raro araña |
| Eclipse | Daño 0,5/1/1,5% | caza E4 |
| Brasas | Daño Nether 2/4/6% | caza y raro blaze |
| Vacío | Velocidad 0,5/1/1,5% | caza y raro enderman |
| Perla | Velocidad pesca 1/2/3% | criaturas E5 y guardianes |
| Dragón | Daño 0,5/1/1,5% | Wither/dragón |
| Cripta | Daño no muertos 2/4/6% | mazmorra/momia/esqueleto |
| Cronista | Suerte Mágica 1/2/3% | páginas E10 |

Poder por rareza: común 3, raro 8, épico 12, legendario 16, mítico 22.
Las seis líneas de colecciones empiezan común y terminan épico. Las demás,
raro→legendario; Dragón épico→mítico. Catálogo exacto generado:
`build/accesorios/accesorios-catalogo.yml`.

Cada PM (hasta 400) agrega los siguientes puntos porcentuales:

| Afinación | Daño | Defensa | Vida | Maná |
|---|---:|---:|---:|---:|
| Ofensiva | 0,060 | 0 | 0 | 0,040 |
| Defensiva | 0 | 0,080 | 0,040 | 0 |
| Equilibrada | 0,025 | 0,035 | 0,025 | 0,025 |

Daño porcentual sobre el daño vigente, sin otra escala por tier ni efecto PvP.
Vida/velocidad modificadores transitorios propios; maná por TraitModifier de
AuraSkills. Defensa usa la fórmula Hypixel vigente: factor
`(100+D)/(100+D*(1+pct/100))`, componiendo aditivamente con E6 si está presente.
El complemento se registra después del gameplay existente; verificar el conjunto
remoto, que puede tener otros complementos de Defensa. No escribe `astraldef`.
Fortuna se aplica a drops de menas vanilla y al hook explícito de Minas E3/E6.
E5 puede leer velocidad de pesca; no debe aplicarla por segunda vez a una boya
que ya pasó por PlayerFishEvent.

## Obtención y API

Las seis colecciones/bestiario actuales permiten reclamar una pieza por etapa
en nivel 3/6/10 desde `/accesorios catalogo`. Cada hito queda marcado una vez;
inventario lleno no consume el hito. No hay recompensas retroactivas repetibles.

E4/E5/E10 aún no están implementados en este árbol. Hooks públicos para integrar
desde esos plugins con `softdepend: [AstralAccesorios, AstralRaros]`:

```java
boolean reward(Player player, String milestone, String itemId);
// Ejemplo: reward(p, "exploracion:paginas40", "cronista_3");
// La fuente debe validar progreso y marcar su hito, no exponer un comando gratis.
ItemStack item(String id); // crea una unidad nueva con UUID; sólo administración/fuente
double bonus(Player player, String stat);
static double magicLuck(Player player);
static double fishingSpeed(Player player);
// En AstralRaros:
boolean roll(Player player, String exactTableId, Location location);
```

`reward` valida acceso, espacio e idempotencia por hito; no valida por su cuenta
un progreso externo aún inexistente. E10 usa además marcadores en chunks cargados
con `astral.secreto` y `astral.secreto.descubrible` para revelar señales, sin cargar
terreno ni modificar estructuras. No registra páginas/ruinas por su cuenta.

## Drops raros

Tablas exactas en `build/accesorios/raros-catalogo.yml`, por especie vanilla o ID
Mythic `mythic:<id>`. Un Mythic sin tabla no hereda accidentalmente la especie
base. La momia tiene tabla propia existente; se mantienen sus drops anteriores.
Probabilidades base 1/500–1/10.000. Chance =
`min(0,25, (1 + (suerte_Bolsa + suerte_Cocina)/100) / denominador)`.
Cada fila tira independientemente. No duplica una misma muerte por listeners
externos: E4/E5 no deben llamar roll si usan ya el Death de un mob con tabla.

Aviso con hover del objeto real, title, sonido y partículas. Sólo el dueño recibe
el aviso durante el piloto. El aviso global requiere ambos sistemas públicos.
`/efectos bajo` suprime partículas; Medio 8, Alto 24; sonido/title son premio.
Protección por UUID y fecha PDC: sólo dueño recoge 60 s, ni otro mob ni tolva.
Tras 60 s queda libre incluso si hubo reinicio. No existe tarea por item/tick.

## Armas pendientes y Brújula

E4/E5 no habían agregado sus seis armas: E7 deja las seis como objetos/habilidades
y hooks de fuente, además de Brújula. No implementa las cazas ni criaturas.
Cada arma tiene modelo Java 3D propio. Clic derecho 20 maná y 8 s, objetivo con
línea de visión hasta 16 bloques, sólo mobs de combate sin dueño. Las seis:

| ID | Daño base / espada del tier | Activa |
|---|---:|---|
| aguijon_colmena | 1,05 | Picadura: golpe + veneno 3 s |
| colmillo_eclipse | 1,15 | golpe + cura 2% de vida |
| martillo_brasas | 1,20 | golpe ×1,5 y fuego 3 s |
| daga_vacio | 0,90 | golpe ×1,8 a distancia |
| arpon_abisal | 1,10 | golpe + Lentitud II 3 s |
| cana_batalla | 0,95 | golpe + Debilidad II 3 s |

Brújula Astral, `brujula_astral`: bastón con astrolabio/cristal. Estrella a 24
bloques, daño espada ×1,2, 20 maná, 2 s. Agachado: detecta hasta tres secretos
marcados a 24 bloques (20 maná, 10 s). No atraviesa paredes, no pega a jugadores.

Los siete usan DANO de `escala.py` y `astral.wt`, x5 por tier; no multiplican
otra vez por Renacimiento. Los mobs conservan su escala/dificultad vigente.
Revisión AstralEspecialesTier: los 18 IDs previos siguen en su catálogo; estas
siete usan PDC propio y escalan en E7, de modo que no reciben el multiplicador
de los IDs antiguos. No se editó ni publicó el trabajo previo sin versionar de
AstralEspecialesTier. No agregar estos IDs a su config: se escalarían dos veces
si se les incorporara también la marca antigua `astral:{id,tier}`.
Admin de prueba: `/accesorios dar <id> ByTrainx`. Fuentes externas pueden usar
`reward` para entregas únicas; armas de E4/E5 sin fuente hasta esas tandas.

## Arte y límites

42 iconos de 72 px con siluetas diferentes por línea, sin recolores de una
plantilla única. Fondo propio ImageGen en `pack-source/art/e7/estantes.png`;
resto reproducible en `accesorios_arte.py`, usando motores de menús/render actuales.
Prompt: gabinete frontal de nogal, seis estantes vacíos, herrajes de latón,
terciopelo azul y ornamentos astrales, sin texto ni controles. Herramienta integrada.
Vistas: `build/previews/accesorios.png`. El delta sólo añade espacio E7;
la entrega exige confirmar el último FINAL instalado antes de armar pack final.

Ensayo: `tools/probar_accesorios_paper.py`. El proveedor económico es simulado.
Inspección visual en Minecraft, subasta real, integración E4/E5/E10 y servidor
remoto pendientes; el render local no acredita esas pruebas.
