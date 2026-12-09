# Entrega: Mascotas urgente (Punto 2/2b/2c) + Correcciones de la Expansión — Tanda 2 (08/12/2026)

> [!IMPORTANT]
> **ORDEN DE DESPLIEGUE:** Desplegar **PRIMERO** el bloque **A — Mascotas (Urgente y Público)**, que vive en su propio commit (`c60ef24c2c2a6e2d61e4c27b3291dd0b70a1087a`). Todo lo de **2b/2c** y la **Tanda 2** permanece **OCULTO (solo ByTrainx)**; nada se anuncia en Discord salvo el ajuste público del ritmo de XP de mascotas cuando quede en vivo (decisión del dueño).
> **No se desplegó nada al servidor ni a R2 ni a Discord**; Claude continúa esa parte. Nunca sustituir mundos ni usar `Worlds > Upload` en `world`.

---

## A. URGENTE Y PÚBLICO — Mascotas (Puntos 2, 2b y 2c)

- **Commit propio:** `c60ef24c2c2a6e2d61e4c27b3291dd0b70a1087a`
- **Requiere reinicio completo** por el JAR nuevo (`AstralMascotas.jar`) y el complemento de datapack (`zzzz-AstralRPG-Mascotas.zip`). Para cambios futuros solo de `config.yml` se agregó `/mascotasnuevas recargar`.
- **IMPORTANTE en el servidor vivo:** conservar `publico: true` en `plugins/AstralMascotas/config.yml` (ya está abierto al público desde el 07/12) y mantener **`ui_nueva_publica: false`** y **`balance-nuevo-publico: false`**. **NO tocar** `plugins/AstralMascotas/jugadores/` ni bajar niveles ganados por jugadores (Matute conserva Honguito 100, Encapuchado 100, Bombardero 96).

> [!CAUTION]
> **AVISO GRANDE — MIGRACIÓN ÚNICA A COMÚN AL ABRIR `balance-nuevo-publico`:**
> Mientras `balance-nuevo-publico: false`, **solo ByTrainx** usa el balance 2b, las rarezas variables 2c, la fusión de 4 iguales y la migración a Común. Los demás jugadores conservan sus rarezas, niveles y estadísticas actuales, pero **YA tienen activo el tope de XP por minuto y el peso por skill** (urgente y público).
> **ANTES de ejecutar `/mascotasnuevas balance si` cuando el dueño apruebe abrirlo a todos:**
> 1. **Hacer respaldo manual de toda la carpeta `plugins/AstralMascotas/jugadores/`** (además el plugin crea un respaldo automático en `plugins/AstralMascotas/respaldo-pre-rarezas-<fecha>/`).
> 2. Al abrir, todas las mascotas existentes pasan **una sola vez a Común**, convirtiendo su XP total a la curva Común **sin bajar jamás de su nivel actual**.

### Archivos exactos (Bloque A — Mascotas)

| Local | Destino | SHA-256 |
|---|---|---|
| `build/mascotas-hypixel/AstralMascotas.jar` | `plugins/AstralMascotas.jar` | `7594a0eb86a1a61d319cd996ffb1ce7da5e5a28ad6e96a15d50f442ee9fee04f` |
| `build/mascotas-hypixel/config.yml` | `plugins/AstralMascotas/config.yml` *(conservar `publico: true` en vivo)* | `af7ba98f4094dd12bdb47966651f2559b3f790e54acb69daaf84a74924cc9404` |
| `build/mascotas-hypixel/zzzz-AstralRPG-Mascotas.zip` | `world/datapacks/zzzz-AstralRPG-Mascotas.zip` | `64691dad9cf97f45f79093e7ce996aefe01ffd38165d173c112afd4eb78af2c5` |
| `build/minas/Skript/scripts/astral_minas.sk` | `plugins/Skript/scripts/astral_minas.sk` | `ba49632f51dd3814fdea8a00f685cce02eb7bc59549c0a8c8c77886057aea201` |
| `build/lobby/CrazyCrates/crates/gacha_monturas.yml` | `plugins/CrazyCrates/crates/gacha_monturas.yml` | `779d3b9f8e50f1179243e7da086b1be415763a4b641b29be5217a103a8efacfd` |
| `build/lobby/CrazyCrates/crates/gacha_monturas_suerte.yml` | `plugins/CrazyCrates/crates/gacha_monturas_suerte.yml` | `ee697d2a30a6a950dd417eaa7cad63d540376f6b2f6d94416d69d5db313cba0b` |
| `build/lobby/CrazyCrates/crates/gacha_monturas_garantia.yml` | `plugins/CrazyCrates/crates/gacha_monturas_garantia.yml` | `903546478b04e7f4a95ab64110e3a6d901e2451a996a78bee2f3984cd8dbdf06` |
| `build/lobby/CrazyCrates/crates/gacha_monturas_garantia_suerte.yml` | `plugins/CrazyCrates/crates/gacha_monturas_garantia_suerte.yml` | `903546478b04e7f4a95ab64110e3a6d901e2451a996a78bee2f3984cd8dbdf06` |
| `build/mythicmobs/mobs/astral.yml` | `plugins/MythicMobs/mobs/astral.yml` | `abb090986102f77cda4610cffb95622995dc640e07e0e0c5d701ffb36b0a976f` |

### Resumen técnico de Mascotas (2, 2b, 2c)
- **Punto 2 (PÚBLICO YA):**
  - Tope por minuto por jugador con presupuesto fraccional compartido entre todas las skills y fuentes (`xp-tope-por-minuto-viejo: 3749.86` para modo clásico 25 h; `xp-tope-por-minuto: 9374.64` para modo nuevo 10 h Común / 22 h Rara / 50 h Épica / 110 h Legendaria con `rareza-xp` 1 / 2.2 / 5 / 11).
  - Peso por fuente (`xp-peso-skill`) aplicado **antes** del tope y reduciendo también el tope: combate/arquería/defensa/magia **1.0**, minería/excavación (Minas Astrales y bloques compactos) **0.4** (sin margen extra, tarda al menos `tiempo ÷ 0.4`), tala/agricultura/pesca/otras **0.6**.
  - Aviso sutil en barra de acción (máx. 1 vez por minuto) y línea en el lore dentro de `/mascotas` cuando se alcanza el tope del minuto.
- **Punto 2b (OCULTO tras `balance-nuevo-publico: false`):**
  - **Defensa en %** (`pet.defpct` en `player/def.mcfunction`, también incluido en `zzzzz-AstralRPG-Sets.zip`): Desierto +3%, Cañonero +4%, Nieve +5%, Bombardero +6%, Fénix +8% (Nv 100 en rareza nativa). Lore `+X% Defensa`.
  - **Escala temprana:** atributos y habilidades arrancan en **20%** de su valor final al nivel de desbloqueo (1/25/50) y suben linealmente al **100%** en Nv 100. Tope de 15% mantenido en daño/vida/magia/flechas (25% en velocidad).
  - **Valores subidos (al Nv 100 en rareza nativa):** Plata Sabana 3→8%, Saqueador 5→10%, Botín 8→15%; Frío (Nieve) 1 s Lentitud I → 2 s Lentitud II (25% chance, sin jefes); Escarcha (Nieve) 5→10%; **Esporas curativas (Honguito) → Esporas de oro** (+10% plata al vender minerales de minas en venta manual, tienda `/shop`/`/sellgui` y Núcleo de Venta Automática); Llama (Fénix) 2→4 s; Cosecha (Pradera) 10→25%; Paso firme (Llamita) 30→50%; Esporas (Micelio) 3→5 s.
  - **Otras habilidades débiles subidas con el mismo criterio:** Sol de la sabana (Sabana) 5→12% XP de día; Fotosíntesis (Frondoso) 1→2.5% vida/5 s; Raíces (Frondoso) 10→25% empuje; Munición (Cañonero) 5→10% daño a jefes; Ojo de saqueador (Saqueador) 5→10%; Tiro certero (Hondero) 10→15%; Pantano (Pantano) 10→15%; Hongo minero (Honguito) 8→12%; Lágrima (Ghastito) 10→15% y recarga 120→90 s.
  - **Lore con proyección:** muestra valor actual y proyección Nv 25 / 50 / 100.
- **Punto 2c (OCULTO tras `balance-nuevo-publico: false`):**
  - Cada una de las 18 especies existe en Común, Rara, Épica y Legendaria; Gacha sortea **80% / 17% / 2.9% / 0.1%**.
  - Quitados el `eco give` fijo y texto viejo de `lobby.py` `mascota()`: `mascotaadmin premio` entrega siempre la mascota para fusionar, salvo si ya tenés esa especie en Legendaria (compensa `$100.000`).
  - **Criadora de Mascotas** (botón en `/mascotas` + NPC `astral_npc_criadora`, sin comandos ni plata): fusiona **4 mascotas iguales**, toma la de mayor nivel y convierte su XP total a la curva de la rareza siguiente con ventana de confirmación previa.
  - **18 habilidades especiales únicas de Legendaria** (Nv 50, solo Legendaria):
    1. `llamita` — **Caravana Astral**: escudo 20% vida (45 s) y +15% velocidad al moverse 20 s.
    2. `hondero` — **Ráfaga de Guijarros**: cada 4º proyectil pega +60% extra y da velocidad 4 s.
    3. `desierto` — **Tormenta de Arena**: 20% al recibir golpe (12 s) refleja 25% daño y ciega mobs cercanos.
    4. `pradera` — **Bendición de la Pradera**: 8% al cosechar/talar da triple botín, saciedad llena y +5% vida.
    5. `sabana` — **Cenit Eterno**: bonus solares activos siempre (noche/mazmorras) y +20% vel. 3 s al matar.
    6. `ghastito` — **Flotación Celestial**: cada 25 s próximo hechizo gratis (0 maná) + onda arcana.
    7. `canonero` — **Salva de Cañón**: cada 5º golpe dispara explosión segura de +50% daño en área (6 s).
    8. `saqueador` — **Bóveda del Saqueador**: 6% bonus de oro al matar mobs (+25% garantizado en jefes).
    9. `jungla` — **Frenesí de la Selva**: hasta 5 cargas al matar (8 s), +20% daño y +15% velocidad máx.
    10. `frondoso` — **Corazón del Bosque**: bajo 50% vida cura +3% cada 2 s en combate y reduce 10% daño.
    11. `nieve` — **Ventisca Cristalina**: +35% daño con explosión helada contra ralentizados (o jefes c/8 s).
    12. `pantano` — **Señor del Pantano**: +20% pesca doble y +15% reducción de daño en agua/océano.
    13. `bombardero` — **Detonación en Cadena**: bajo 25% vida (60 s) explota y cura 15% vida.
    14. `encapuchado` — **Ejecución Fantasma**: +30% daño bajo 35% vida (+15% jefes) y 3 s invis. al matar por espalda.
    15. `micelio` — **Nube de Micelio**: 20% en hechizos (6 s) propaga +30% daño mágico y recupera 15% maná.
    16. `honguito` — **Fortuna del Honguito** *(decidida por el dueño)*: **+10% de TODA la plata que gana el jugador** (mobs, ventas, minas, mazmorras, misiones; excluye `/pay`, subastas, trade, retiros de banco/bazar; se suma a Esporas de oro).
    17. `brujita` — **Grimorio Estelar**: cada 3º hechizo pega +35% extra y reduce 5 s la recarga de Poción Estelar.
    18. `fenix` — **Renacer**: salva de golpe letal bajo 30% vida, cura 35%, 3 s inmune y activa Cenizas (10→4 min).

---

## B. Correcciones de la Expansión — Tanda 2 (Puntos 0 a 10, OCULTO solo ByTrainx)

### Qué cambió por punto
- **0. Preservación de lo público:** `principal.yml` (Menú Astral) y `guia_astral.yml` (Guía) quedan idénticos para los jugadores (botón Mascotas con `[close]` + `[player] mascotas<delay=3>`); `principal_nuevo.yml` y `guia_astral_exp.yml` se redirigen solo a `ByTrainx`. `AstralMascotas` mantiene `ui_nueva_publica: false` y `balance-nuevo-publico: false`.
- **1. BossBars sin colgarse:** limpieza exhaustiva en muerte, desaparición (`EntityRemoveEvent`), descarga de chunk, `/cazas cancelar`, cambio de mundo/modo de juego, desconexión, apagado y barrido periódico en `AstralCazas`, `AstralPesca`, `AstralLore` y `AstralMazmods`. Además corregida `ConcurrentModificationException` en `AstralCazas.removed`/`retreat` y `Despawn: false` en `cazas.yml` para evitar retiros prematuros por el `DespawnTask` de MythicMobs.
- **2. Cascos E13 con volumen 3D:** modelos 3D con volumen trasero/lateral y texturas dedicadas para los 8 cascos de armaduras especiales (`build/previews/cascos-e13-antes-despues.png`, incluidos en `FINAL-correcciones-2.zip`).
- **3. Retiro de ASCENDER y blindaje de clics:** eliminado `/ascender`, ventana y textos en `AstralSets`, `sets_armadura.py` y Guía (la Forja normal sigue subiendo de tier conservando mejoras). Blindados los `PlayerInteractEvent` con `setUseItemInHand(DENY)`.
- **4. Bestiario unificado:** variantes de mazmorra/santuario/oleada se mapean y migran automáticamente a su mob base en español en `AstralColecciones` sin perder conteos; jefes con nombre propio conservan su entrada.
- **5. Brújula Astral de exploración (sin daño):** clic derecho marca el secreto/página/ruina más cercano con partículas/estrella y barra de acción direccional; agachado + clic derecho lista hasta 3 cercanos. Lore claro en 3 líneas.
- **6. Pesca con usos claros:** cada ítem de pesca muestra `Sirve para: ...` en el lore, materiales vinculados a recetas y trofeos con venta por plata acorde a la economía / colección / canje; explicado en la Guía.
- **7. Cronista con misiones claras y premios útiles:** elección desde ventana entre historia/diarias y las 5 misiones nuevas con premios reales (plata 500k–5M$, materiales, Chispas y llaves `gacha_rpg`/`gacha_monturas`, corregido manejo seguro de loot tables y `crates give virtual`).
- **8. Secretos de mazmorra con pistas y Palancas Mastermind:** pista corta por barra de acción al acercarse a ~8 bloques (1 vez por entrada) y acertijo de palancas con combinación aleatoria por copia e indicador de cuántas están bien; acertijo de sangre intacto.
- **9. Guía Astral con categorías reales:** sin doble "Novedades" ni fila suelta abajo en página 1; cada sistema es categoría propia en el índice con recetas reales y Clanes con botones Crear/Ver sin comandos (`build/previews/guia-indice-exp-*.png`).
- **10. Gólem de Hierro aislado:** verificado que ningún jugador fuera de `ByTrainx` puede recibir piezas de E13 mientras esté oculto.

### Archivos exactos (Bloque B — Tanda 2)

| Local | Destino | SHA-256 |
|---|---|---|
| `build/sets-armadura/AstralSets.jar` | `plugins/AstralSets.jar` | `c477c8670038a60851d487c15bd4efb677a9b142a908e53f103ae4e978d8f339` |
| `build/sets-armadura/zzzzz-AstralRPG-Sets.zip` | `world/datapacks/zzzzz-AstralRPG-Sets.zip` | `53f421f774564998e00429dcebb262dce3435862072d1bc33d33d716456578e7` |
| `build/sets-armadura/astral_servicios.sk` | `plugins/Skript/scripts/astral_servicios.sk` | `29c73f6d2f33d5c0fee4067cc58e537ac22eb86e949ca68cf85149927602e5ec` |
| `build/colecciones/AstralColecciones.jar` | `plugins/AstralColecciones.jar` | `8309eea8f3813bf18018d0ff0010bea359471c274dca436ac27a4d8574d0c883` |
| `build/colecciones/catalogo.yml` | `plugins/AstralColecciones/catalogo.yml` | `cad7721d7446c15a87e59af7edd1d1fe494d616593706edc4ec7c223a14afab0` |
| `build/colecciones/astral_rankings.sk` | `plugins/Skript/scripts/astral_rankings.sk` | `533ef984f5024c0767af2f53d23394746e5e0b6702889b7686246af2f29dc2a3` |
| `build/arbol-minero/AstralArbolMinero.jar` | `plugins/AstralArbolMinero.jar` | `a1101d2a6484f7a077d90263f997a5cad0fa93e6b84cb67d45e214af002f25ec` |
| `build/cazas/AstralCazas.jar` | `plugins/AstralCazas.jar` | `7f4543e2d177eea663cf526c837433ec2600af99203029f7d29faeaa0d1045dc` |
| `build/cazas/cazas.yml` | `plugins/MythicMobs/mobs/cazas.yml` | `e8ad76b9170ceeebcc8a691272714d2fb791c1ca1e96c98bff4ab3532fe443cc` |
| `build/pesca/AstralPesca.jar` | `plugins/AstralPesca.jar` | `0223a323af9f5006a39f26dd270854a0ad5292000efb4e86e0e02e28ce21cadf` |
| `build/pesca/config.yml` | `plugins/AstralPesca/config.yml` | `acfccffb2d027527a4fdbdf85da2f325c6f1c217358624b586627d053a8ccfd5` |
| `build/cocina/AstralCocina.jar` | `plugins/AstralCocina.jar` | `544be7d435c458622221c3581b06e6871a53accf732306348593beddc7f3f5e2` |
| `build/accesorios/AstralAccesorios.jar` | `plugins/AstralAccesorios.jar` | `51933a9dd33e64669aca8402f66be83866c86a7d3cc202f6aceba61e8d355170` |
| `build/mazmods/AstralMazmods.jar` | `plugins/AstralMazmods.jar` | `215135fc05224c4fe0421458f7e53a6cb82985853d6be3c315d692e051b82bdd` |
| `build/clanes/AstralClanes.jar` | `plugins/AstralClanes.jar` | `3fb31a7efbf5459631d6f73cc405a38cffc459a4c22896ab229a0fb721f4f8ee` |
| `build/lore/AstralLore.jar` | `plugins/AstralLore.jar` | `9a2a6445effc327b4b9e9c0e8803e9ff09ba9fecbea21f404f586a8bec87e1e1` |
| `build/lore/misiones.yml` | `plugins/AstralLore/misiones.yml` | `a454db9483335aaec37ed3efd16de04c166f72973b23811a40d36dbf1d271535` |
| `build/armaduras-nuevas/AstralArmadurasNuevas.jar` | `plugins/AstralArmadurasNuevas.jar` | `c5e4b7081d31791dc8bd1d46d612fcfa74de8a1caf31796d2d828a0d4629cde8` |
| `build/armaduras-nuevas/config.yml` | `plugins/AstralArmadurasNuevas/config.yml` | `4800fd2d3ffc3255eaaa03a8ec8846a15298fe78aaea859179adff04190729d3` |
| `build/menus/DeluxeMenus/config-gui_menus.yml` | `plugins/DeluxeMenus/config.yml` *(combinar `gui_menus:`)* | `758de7d1143aa8ed89db16c834be231319b46abcd75c543615b2a172aff9c67a` |
| `build/menus/DeluxeMenus/gui_menus/principal.yml` | `plugins/DeluxeMenus/gui_menus/principal.yml` | `549bfabfb87f5f55fd6cca26e729323d4335545ed0c4c97a4544373f862ef787` |
| `build/menus/DeluxeMenus/gui_menus/principal_nuevo.yml` | `plugins/DeluxeMenus/gui_menus/principal_nuevo.yml` | `71a426f5a6c1b79e738ac77aebb90cd1130ba9f7eda9d8ec22082e5bd94f94c9` |
| `build/menus/DeluxeMenus/gui_menus/guia_astral_exp*.yml`, `g_guia_exp_*.yml`, `g_guia_exp_rec_*.yml`, `misiones*.yml`, `comandos.yml`, `bazar.yml` | `plugins/DeluxeMenus/gui_menus/` | *(ver directorio `build/menus/DeluxeMenus/gui_menus/`)* |

### Pack FINAL privado (para R2 + `server.properties`)
- **Archivo local (NO commiteado al repo público):** `.local/terceros/AstralRPG-privado/build/entregas/expansion-final/FINAL-correcciones-2.zip` (68.522.647 bytes, sobre `FINAL-rediseno-menus.zip` SHA-1 `6fa7263e58273318c0b62feaad6ef1df792e3db5`)
- **SHA-1 (para `resource-pack-sha1`):** `da6500442b69cbfc20f780db807cfa3514c3d80d`
- **SHA-256:** `5dd3a0f599f92999ee495b89e6bad6e2ce8596471c02ec03bc64f3f115fe4d4a`
- Subir a R2 con `python tools/subir_pack_r2.py .local/terceros/AstralRPG-privado/build/entregas/expansion-final/FINAL-correcciones-2.zip`, actualizar `resource-pack-sha1=da6500442b69cbfc20f780db807cfa3514c3d80d` con el servidor apagado y reiniciar.

### Reinicio y comandos de recarga
- **Requiere apagar y reiniciar** por los 12 JARs actualizados, los complementos de datapack (`zzzz-AstralRPG-Mascotas.zip` y `zzzzz-AstralRPG-Sets.zip`, que deben quedar últimos en `datapack list enabled`) y el cambio de `resource-pack-sha1`.
- Si después se retocan solo YAML/menús/Skript: `dm reload`, `mm reload`, `crates reload`, `skript:skript reload astral_minas`, `skript:skript reload astral_servicios`, `skript:skript reload astral_rankings`.

---

## C. Verificaciones locales ejecutadas (todas aprobadas)

1. **12 de 12 suites reales en Paper 26.1.2 (Java 25, corridas de a una):**
   - `probar_mascotas_hypixel_paper.py` (+ CrazyAuctions, Essentials, Vault): **OK** (61+ checks base/combate + tope XP minería vs combate + jugador común + balance 2b + rarezas/fusión 2c + migración con respaldo + subastas + journal + reinicio, 0 fallos).
   - `probar_sets_armadura_paper.py` (E1): **OK** (`checks=75 failures=0`).
   - `probar_colecciones_paper.py` (E2): **OK** (`checks=34 failures=0`).
   - `probar_arbol_minero_paper.py` (E3): **OK** (`checks=34 output=3 skript=3 failures=0`).
   - `probar_cazas_paper.py` (E4): **OK** (`runtime=166 outputs=13 failures=0`, seed + restart + blocked).
   - `probar_pesca_paper.py` (E5): **OK** (`runtime=218 outputs=12 failures=0`, seed + restart).
   - `probar_cocina_paper.py` (E6): **OK** (`runtime=86 outputs=10 skript=2 failures=0`).
   - `probar_accesorios_paper.py` (E7): **OK** (`runtime=145 outputs=12 skript=1 failures=0`).
   - `probar_mazmods_paper.py` (E8): **OK** (`runtime=87 outputs=12 skript=2 privacy=1 failures=0`).
   - `probar_clanes_paper.py` (E9): **OK** (`runtime=85 outputs=12 skript=1 failures=0`).
   - `probar_lore_paper.py` (E10): **OK** (`runtime=110 outputs=15 failures=0`, seed + restart + blocked).
   - `probar_armaduras_nuevas_paper.py` (E13): **OK** (`runtime=151 outputs=9 failures=0`).
2. **Tests unitarios Python y auditorías:**
   - `test_mascotas_hypixel`, `test_autoventa`, `test_monturas_1711`, `test_guia_cofre`, `test_mascotas_ui`, `test_guia_atlas`: **OK** (0 fallos).
   - `build_pack.py pack-source`: **OK** (17.417 archivos, `pack_audit` limpio).
   - `tools/verificar_terceros.py`: **OK** (`Repo publico: sin arte privado en archivos versionados ni ZIP.`).
3. **Pendiente de verificación remota (cliente real / Empower):** revisión visual de los 8 cascos 3D E13, ventanas rediseñadas en cliente real, subida a R2 y prueba del dueño en `/sala`.

---

## D. Pendientes anotados para Tanda 3 (`.local/coordination/pendientes-correcciones-3.md`)

1. **Brújula Astral:** conectar detección real de secretos de mazmorra (E8), páginas y ruinas (E10) — actualmente `AstralAccesorios` busca entidades con `astral.secreto` + `astral.secreto.descubrible` que ningún sistema crea todavía.
2. **Ruinas — pista al llegar:** mostrar cartel o pista en barra de acción explicando el acertijo al llegar, como los secretos de mazmorra.
3. **Ruinas — cómo encontrarlas:** pistas de zona/coordenadas aproximadas en el lore/Atlas al juntar páginas o misiones del Cronista + Brújula apuntando a la ruina no descubierta más cercana.
4. **Texturas faltantes (cuadrados violetas/grises):** revisar `item_display`/`block_display` del Pozo de Mareas (palancas/compuertas del sello) y Bosque Sombrío (displays del acertijo de placas) contra el pack FINAL vivo.
5. **Atlas — Descubierta vs Resuelta:** distinguir claramente "Descubierta" (por cercanía) de "Sello resuelto ✓" en Observatorio y Santuario de Brasas.
6. **Guía Astral — explicaciones mucho más detalladas:** ampliar propósito, paso a paso, ubicaciones y premios concretos de cada sistema (especialmente Lore/Cronista: 40 páginas, 6 ruinas, 5 misiones, duelo del Eco, títulos y `cronista_1..3`).
