# Segunda vuelta: Arte y construcciones de sistemas (E4, E5, E8, E9, E10) — 08/12/2026

Segunda pasada completa de calidad sobre el commit `fc13cace`, aplicando la revision de Claude y la opinion directa del dueno (08/12 manana). **Solo arte, modelos 3D, menus ilustrados y construcciones; sin tocar logica, plugins, MythicMobs ni modelos viejos, y sin desplegar.**

---

## 1. Que cambio (ANTES -> AHORA)

### 1.1 Jefes de Caza (E4) — `datapack-src/arte_sistemas_mobs.py`
Se reemplazo el sombreado con manchas/ruido al azar por un sistema de **degradados suaves con desplazamiento de tono** (luz arriba, sombra abajo, oclusion en bordes, brillos nitidos y pelaje por mechones limpios sin ruido moteado) y geometria biselada (`rbox`, placas superpuestas, articulaciones y piezas chicas):

| ID | Cubos (Antes -> Ahora) | Dimensiones (s=1.0) | Hitbox | Animaciones (conservadas 100%) | Cambios clave |
|---|---:|---|---|---|---|
| `astral_rey_colmena` | `83 -> 261` (+214%) | `5.97 x 3.07 x 4.69 b` | `3.25 x 2.75 x 3.00 b` | `idle, walk, attack, telarana, salto_colmena, death` | Cefalotorax y abdomen separados por pedicelo, abdomen aracnido con celdas hexagonales legibles + costillas de quitina + gotas de miel, 8 ojos verdes + pedipalpos + queliceros, 8 patas en 3 tramos con rodillas de miel y espinas. |
| `astral_lobo_eclipse` | `62 -> 189` (+205%) | `1.82 x 3.57 x 5.66 b` | `2.25 x 3.00 x 3.50 b` | `idle, walk, attack, aullido, zarpazo_eclipse, death` | Eliminados los bloques blancos tipo "ropa/botas". Pelaje real en capas degradado violeta oscuro -> gris humo -> puntas plateadas, silueta agazapada, runas violetas limpias en costados/patas y media luna dorada continua detras de la melena. |
| `astral_senor_brasas` | `44 -> 167` (+280%) | `4.33 x 4.83 x 1.48 b` | `3.00 x 4.12 x 2.00 b` | `idle, walk, attack, golpe_magma, escudo_brasas, death` | Eliminada la "T" pintada del pecho. Nucleo volcanico hundido con degradado blanco-amarillo-naranja rodeado de rocas basalticas biseladas y grietas radiales, cuernos curvos en 6 tramos, punos colosales con dedos articulados y magma goteando. |
| `astral_coloso_vacio` | `35 -> 159` (+354%) | `4.49 x 5.64 x 1.29 b` | `2.25 x 5.25 x 1.50 b` | `idle, walk, attack, pulso_vacio, clones_vacio, death` | Eliminadas las piernas beige. Gigante del End alto y oscuro con patas/brazos articulados de obsidiana, rodilleras con amatista, vetas violetas, caja toracica rodeando un cristal estelar 3D multifacetado, cabeza coronada y 6 cubos runicos con nucleo brillante. |

**Total Jefes de Caza:** `224 -> 776` cubos. Preview: `build/previews/arte-jefes-caza.png`.

### 1.2 Maestra del Gremio (E4, NPC Lobby) — `datapack-src/arte_sistemas_mobs.py`
- **`astral_npc_maestra_gremio`:** `40 -> 92` cubos (+130%), misma hitbox jugador `0.6 x 1.8 b` y animaciones `idle`, `saludo`.
- **Siguiendo exactamente el pedido del dueno:** se **saco el mechon blanco y la cicatriz**. Cara simple y linda (ojos nitidos con brillo, rubor suave, sonrisa limpia), cabello castano oscuro en capas con rodete y horquilla dorada, **abrigo largo en capas** con solapas y faldones, **panuelo/capucha turquesa** doblada atras, **cinturon de cuero con hebilla y 2 bolsitas**, **guantes ajustados**, **botas con doblez**, **carcaj con correa diagonal y 5 flechas con plumas** y pergamino sellado en mano.
- Preview: `build/previews/arte-maestra.png`.

### 1.3 Criaturas Marinas + Leviatan Astral (E5) — `datapack-src/arte_sistemas_marinos.py`
Todas conservan 100% sus IDs, hitboxes (incluida la hitbox compacta `2.38 x 2.62 x 4.50 b` del Leviatan) y animaciones (`idle, walk, swim, attack, death` + `rugido_astral`):

| ID | Cubos (Antes -> Ahora) | Mejoras principales |
|---|---:|---|
| `astral_calamar_abisal` | `31 -> 77` | Manto aerodinamico biselado, ojos cian en cuencas, 8 tentaculos largos en 4 tramos con ventosas y puntas brillantes. |
| `astral_anguila_electrica` | `20 -> 67` | Cabeza dentada con bigotes y aletas pectorales, 5 segmentos biselados con cresta dorsal electrica serrada y cola en abanico. |
| `astral_cangrejo_acorazado` | `26 -> 84` | Caparazon azul acero en capas con placas plateadas, visera con ojos cian, pinzas dentadas y 6 patas blindadas en 3 tramos. |
| `astral_serpiente_marina` | `27 -> 65` | Cabeza draconica con colmillos y aletas de mejilla, cuello con escamas ventrales, cuerpo en S con cresta serrada y cola abanico. |
| `astral_medusa_tormenta` | `28 -> 67` | Campana abovedada translucida en 5 anillos concentricos con borde festoneado (no una caja), estrella interior, 4 brazos orales y 8 tentaculos ondulados en 4 tramos. |
| `astral_ahogado_ancestral` | `25 -> 76` | Corona de coral de 5 puntas, hombreras con corales rosa/violeta ramificados, barba y tiras de algas/kelp, coraza cruzada y tridente ornamentado con algas. |
| `astral_tiburon_astral` | `16 -> 74` | Cuerpo hidrodinamico con branquias, hocico afilado, mandibula con hileras de dientes, constelaciones limpias (sin ruido) y aleta caudal semilunar. |
| `astral_salamandra_magma` | `27 -> 85` | Placas volcanicas con vientre incandescente, branquias triples de fuego, dedos con lava y cresta flameante continua. |
| `astral_golem_magma_marino` | `22 -> 79` | Prismarina esculpida, corales rosa y azules ramificados en hombros, tiras de algas colgando, nucleo de magma hundido y punos con dedos de basalto. |
| `astral_leviatan_astral` | `49 -> 147` | Dragon marino serpentino con cabeza detallada, astas doradas estilizadas ramificadas, bigotes, colmillos y aliento cian, grandes aletas pectorales tipo ala en 3 radios, escamas con constelaciones limpias y aleta caudal cosmica. |

**Total Criaturas Marinas:** `271 -> 821` cubos (+203%). Preview: `build/previews/arte-criaturas-marinas.png`.

### 1.4 Menus Ilustrados HD 2x (E4, E5, E8, E9, E10) — `datapack-src/arte_sistemas_menus.py`
- **Marcos esculpidos con profundidad real:** piedra/madera biselada con sombras proyectadas, esquineras metalicas con remaches, luz radial de faroles/velas/braseros de alma, cristales de amatista en esquinas, enredaderas, olas con espuma y canas/corales/red en Pesca, silueta de castillo con almenas y corona en Clanes, arco de portal violeta en Mazmorras e ilustracion rica de isla flotante/ruinas/cascada/luna en Libro del Cronista.
- **Titulos de alto contraste** sobre carteles oscuros ornamentados (legibles al instante).
- **Clanes sin etiquetas cortadas:** se reemplazaron `MIEM/BROS` y `MISI/ONES` por un icono miniatura + etiqueta en **1 sola linea** (`BANCO`, `MIEMBROS`, `MISIONES`) dentro de la columna 1.
- **Compatibilidad 100% intacta:** mismos 5 IDs, mismos bloques PUA `0xF700..0xF75F`, mismos `titulo_deluxemenus` exactos y exactamente los mismos slots libres. Preview: `build/previews/arte-menus.png`.

### 1.5 Ruinas Astrales (E10) — `datapack-src/arte_sistemas_ruinas.py`
Rehechas con huellas amplias (`11x13` a `15x15`), mayor altura (`10-12` bloques) y detalle arquitectonico real (arcos rotos, escaleras invertidas, losas, contrafuertes, vegetacion, faroles/velas, estandartes, agua/corales, magma/piedra negra, amatista/End stone y soportes de campanas):

| Ruina | Huella nueva | Bloques (Antes -> Ahora) |
|---|---|---:|
| `observatorio` | `13 x 11 x 13` | `158 -> 306` |
| `cripta` | `11 x 10 x 13` | `198 -> 419` |
| `pozo_mareas` | `13 x 10 x 13` | `197 -> 495` |
| `santuario_brasas` | `11 x 11 x 13` | `155 -> 344` |
| `jardin_eco` | `15 x 11 x 15` | `230 -> 518` |
| `umbral_vacio` | `13 x 12 x 15` | `159 -> 384` |

**Total Ruinas Astrales:** `1097 -> 2466` bloques (+125%). Renders isometricos grandes en `build/previews/arte-ruinas.png`.

### 1.6 Secretos y Salas de Acertijo en Mazmorras (E8) — `datapack-src/arte_sistemas_mazmorras.py`
- Se verifico en los `.mca` locales que ninguna de las 5 salas de acertijo flota en el aire (`air_y-1 = 0` en las 5 mazmorras).
- Se mejoro la integracion arquitectonica de las 5 salas de acertijo (y los 4 prefabs de acertijo): pilares esquineros robustos de 4 bloques de alto con brazos de arco y linternas colgantes, muretes bajos en L dejando entradas abiertas de 3 bloques por lado, y escalones/losas de transicion perimetrales con la paleta exacta de cada mazmorra (`711 -> 915` bloques colocados).
- **Cero cambios de coordenadas en E8:** todos los secretos y piezas de acertijo mantienen las mismas posiciones exactas. Previews: `build/previews/arte-mazmorras-secretos.png` y `arte-mazmorras-prefabs.png`.

---

## 2. Codex: revisar

- **E4 (Jefes de caza y Maestra) y E5 (Criaturas marinas):** **sin cambios de contrato.** Mismos 15 IDs, nombres de archivo, animaciones, `b_astral_hitbox` y `mtag_nombre`.
- **E8 (Mazmorras) y E9 (Clanes) — menus y secretos:** **sin cambios de contrato** (mismos codigos PUA `0xF700..0xF75F`, mismos `titulo_deluxemenus`, mismos slots libres y 0 cambios de coordenadas en `mazmorras/*.json` y `prefabs/*.json`).
  - **Codex: revisar** al rearmar `build/mazmods/pack-delta.zip` y `build/clanes/pack-delta.zip`: regenerar los deltas desde el nuevo `build/AstralRPG-Textures.zip` para tomar las texturas nuevas de `mazmorras_mods_*.png` y `clanes_*.png` (y sus nuevos `advances` en `default.json`).
  - **Codex: revisar** en E8 si ya copio los comandos de `mazmorras/*_comandos.txt`: los archivos actualizados suman la integracion arquitectonica de pilares y bordes sin mover ninguna pieza interactiva.
- **E10 (Ruinas Astrales) — `Codex: revisar` nuevas coordenadas relativas:** se conservaron todos los IDs de ruinas y los nombres exactos de cada marcador, pero al agrandar las ruinas cambiaron las coordenadas relativas en `datapack-src/pack-source/arte_sistemas/ruinas/*.json` y `manifiesto.json`:
  - `observatorio` (`13x11x13`): `pedestal_1=[3,3,5]`, `pedestal_2=[6,3,3]`, `pedestal_3=[9,3,5]`, `cofre=[6,3,1]`, `entrada=[6,2,11]`
  - `cripta` (`11x10x13`): `tablilla_1=[4,2,3]`, `tablilla_2=[5,2,3]`, `tablilla_3=[6,2,3]`, `cofre=[5,1,6]`, `entrada=[5,1,11]`
  - `pozo_mareas` (`13x10x13`): `canal_1=[5,4,3]`, `canal_2=[3,4,5]`, `canal_3=[9,4,5]`, `cofre=[6,4,1]`, `entrada=[6,3,11]`
  - `santuario_brasas` (`11x11x13`): `brasa_1=[3,3,6]`, `brasa_2=[5,3,4]`, `brasa_3=[7,3,6]`, `cofre=[5,3,2]`, `entrada=[5,2,11]`
  - `jardin_eco` (`15x11x15`): `campana_1=[5,5,3]`, `campana_2=[9,5,3]`, `campana_3=[3,5,7]`, `campana_4=[11,5,7]`, `cofre=[7,3,3]`, `entrada=[7,2,13]`
  - `umbral_vacio` (`13x12x15`): `nucleo_central=[6,6,4]`, `cristal_1=[3,3,8]`, `cristal_2=[6,3,10]`, `cristal_3=[9,3,8]`, `cofre=[6,3,2]`, `entrada=[6,2,13]`

---

## 3. Autoevaluacion honesta

**Lo que subio fuertemente de nivel:**
- **Maestra del Gremio** paso de ser el punto mas flojo a quedar al nivel (o por encima) de `astral_npc_mago` y `astral_npc_herrero`: cara limpia y expresiva, sin mechon blanco ni cicatriz, abrigo largo en capas muy legible, bolsitas, carcaj con 5 flechas y panuelo/capucha.
- **Los 4 Jefes de Caza** (`224 -> 776` cubos) ahora tienen sombreado limpio sin ruido, siluetas fuertes y fieles a `jefes-de-caza.png` (especialmente el nucleo volcanico real de Señor de las Brasas sin "T", el pelaje real + eclipse dorado de Lobo Eclipse, la arana de 8 patas en 3 tramos de Rey de la Colmena y el Coloso Vacio oscuro sin piernas beige).
- **Las 10 Criaturas Marinas** (`271 -> 821` cubos) ganaron muchisima lectura: la Medusa ahora tiene campana organica abovedada translucida en vez de caja, el Tiburon tiene constelaciones limpias y boca dentada, el Ahogado y el Golem Marino llevan corales y algas con volumen, y el Leviatan luce como un dragon marino cosmico.
- **Los 5 Menus Ilustrados** resolvieron los carteles planos y las palabras partidas de Clanes (`BANCO`, `MIEMBROS`, `MISIONES` en 1 linea), manteniendo intactos PUA y slots.
- **Las 6 Ruinas Astrales** (`1097 -> 2466` bloques) ahora se ven como estructuras verdaderas a explorar.

**Que sigue teniendo margen de mejora (honestamente):**
1. **Densidad numerica de criaturas marinas (65-85 cubos vs 103-199 de cangrejo/lagarto/pinguino):** visualmente ya compiten bien gracias a los degradados limpios y las siluetas articuladas, pero en cantidad bruta de cubos algunas especies alargadas (`serpiente_marina` 65c, `anguila_electrica` 67c, `medusa_tormenta` 67c) siguen por debajo de `astral_lagarto` (199c). Si el dueno pide una tercera vuelta en alguna puntual, es facil sumar mas sub-segmentos de aletas/escamas.
2. **Menus procedurales HD 2x vs marcos pintados de 2000px (`Comisiones`):** nuestros 5 menus ya tienen luz radial, sombras, cristales, olas y relieve muy nitido a 2x pixel-art, pero al ser 100% generados por codigo sin arte ilustrado externo de 2000px, sus bordes siguen siendo un poco mas geometricos que los de `ventanas_20_11` (`Comisiones`). Si el dueno quisiera bordes organicos pintados a mano para alguno, basta reemplazar su PNG en `pack-source/arte_sistemas/menus/` sin tocar codigos PUA ni slots.
3. **Render en cliente real de Minecraft 26.1.2 + BetterModel 3.6.0:** las vistas previas CPU confirman silueta, proporciones y texturas, pero no prueban transparencia exacta de la campana de `astral_medusa_tormenta`, brillo emisivo nocturno ni colisiones bajo el agua en Paper real.

---

## 4. Despliegue pendiente (para Claude; nada subido todavia)

> Esta tanda NO sube nada a Empower, SFTP, R2 ni Discord, ni reemplaza mundos.

1. **Modelos BetterModel (15 `.bbmodel`) -> `plugins/BetterModel/models/`** (mismos nombres, sobrescribir):
   - `build/models/astral_rey_colmena.bbmodel`
   - `build/models/astral_lobo_eclipse.bbmodel`
   - `build/models/astral_senor_brasas.bbmodel`
   - `build/models/astral_coloso_vacio.bbmodel`
   - `build/models/astral_npc_maestra_gremio.bbmodel`
   - `build/models/astral_calamar_abisal.bbmodel`
   - `build/models/astral_anguila_electrica.bbmodel`
   - `build/models/astral_cangrejo_acorazado.bbmodel`
   - `build/models/astral_serpiente_marina.bbmodel`
   - `build/models/astral_medusa_tormenta.bbmodel`
   - `build/models/astral_ahogado_ancestral.bbmodel`
   - `build/models/astral_tiburon_astral.bbmodel`
   - `build/models/astral_salamandra_magma.bbmodel`
   - `build/models/astral_golem_magma_marino.bbmodel`
   - `build/models/astral_leviatan_astral.bbmodel`
   - **Recarga / compilacion:** `bettermodel reload` y recompilar `plugins/BetterModel/build/assets` en Paper local para sumarlos al pack FINAL privado (`docs/TERCEROS.md`).
2. **Resource pack FINAL (R2):**
   - `build/AstralRPG-Textures.zip` publico ya incluye los 5 menus actualizados (`font/arte_sistemas/*.png` + `assets/minecraft/font/default.json` PUA `0xF700..0xF75F`).
   - Combinar sobre el pack FINAL privado (junto con los assets de BetterModel compilados), subir el FINAL a R2 con `python tools/subir_pack_r2.py <FINAL.zip>`, actualizar `resource-pack-sha1` en `server.properties` **con el servidor apagado** y **reiniciar**.
3. **Schematics de Ruinas (E10) y Prefabs (E8) -> `plugins/WorldEdit/schematics/`** (opcional junto a `_comandos.txt`):
   - `datapack-src/pack-source/arte_sistemas/ruinas/*.schem` (6 archivos)
   - `datapack-src/pack-source/arte_sistemas/mazmorras/prefabs/*.schem` (7 archivos)
4. **Comandos de secretos y salas de acertijo (E8):**
   - `datapack-src/pack-source/arte_sistemas/mazmorras/<mina|bosque|tumba|cumbre|forja>_comandos.txt` (aplicar en las copias `_1.._6` tras revision del dueno en `/modo admin`; nunca reemplazar mundos ni usar `Worlds > Upload`).
