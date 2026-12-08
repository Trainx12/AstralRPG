# Expansión completa E1–E15 + arte — entrega final

Todo OCULTO para ByTrainx; no desplegado, sin R2 ni Discord. Paper 26.1.2,
Java 25, BetterModel 3.6.0 y dependencias actuales (MythicMobs, Skript,
AuraSkills, Vault/Essentials, DeluxeMenus, PlaceholderAPI, TAB, LuckPerms).
E11/E12 fueron las tandas del puente que completaron E4/E5; E15 conecta el
combate sincronizado con animaciones, fases 66%/33%, enrage, `astralfx` privado,
iconos `lore_*` y displays `acertijo_*` sobre los plugins existentes (sin
agregar plugins nuevos). Guerra territorial y raid nueva siguen fuera de implementación.

Seguir esta única lista en orden; no instalar después JAR/menús de entregas
anteriores. Los cinco JAR de E13 y Accesorios de E5 incluyen las APIs acumuladas.

1. Con navegador, confirmar hosting y `resource-pack-sha1` actual del panel. El
   principal documentado es Empower; Aternos conserva copia. Respaldar sólo destinos
   afectados y datos/config de plugins. No sustituir mundos ni Worlds > Upload.
   Si Aternos no admite JAR propios, informar bloqueo del hosting sin eludirlo.
2. Preparar el FINAL privado con TODOS los deltas y los 17 modelos compilados:

   ```text
   python tools/preparar_expansion_final.py --base <FINAL-actual.zip> --sha1 <SHA1-del-panel> --out .local/terceros/AstralRPG-privado/build/entregas/expansion-final/FINAL.zip
   ```

   El combinador corrige las rutas históricas E2/E3 fuera del atlas copiando los
   mismos PNG a item/ y cambiando sólo referencias JSON (sin dibujar ni cambiar píxeles).
   El comando exige SHA correcto y salida nueva en `.local`, conserva las entradas
   ajenas, añade fuentes separadas y rechaza modelos ausentes. No usar el ZIP público
   ni un delta como pack completo. La base del candidato local y su SHA se detallan
   abajo; **confirmar en panel antes de considerarlo listo para instalar**.
   Claude publica el FINAL con `python tools/subir_pack_r2.py <FINAL.zip>`, verifica
   descarga pública/SHA-1 y anota el SHA FINAL para `server.properties`.
3. Instalar todos los JAR de la tabla en `plugins/update/` con sus mismos nombres
   actuales; Paper los mueve a `plugins/` en el siguiente arranque. En primera
   instalación poner los JAR nuevos directamente en `plugins/` durante el apagado
   (Paper sólo actualiza desde update los plugins ya presentes). No dejar duplicados.
   No copiar JAR de prueba. Si hay otro update pendiente, comparar y no sobreescribirlo.
4. Durante el apagado/reinicio diario o autorizado subir los demás archivos de la
   tabla. Requiere **apagado y reinicio completo** por JAR, datapack y SHA del pack.
   No reiniciar automáticamente ni activar reinicio por servidor vacío. Nunca /reload
   ni PlugMan. Poner `resource-pack-sha1=<SHA1-FINAL>` con el servidor apagado.
   Conservar `data.yml`, `estado.yml`, `players/`, journal, PDC, ubicaciones y configs
   existentes. Los catálogos iniciales de E1/E2/E3/E6/E7 están dentro de los JAR.
   En una prueba previa de E5, actualizar sólo `creatures.astral_tentaculo_errante.model`
   a `astral_tentaculo_errante`; no reemplazar el resto de config.
5. Menús: subir sólo los acumulados `build/expansion/`, más misiones de Lore. Comparar
   con cambios remotos posteriores y conservarlos. No regenerar desde menus.py sucio.
   TAB: usar el resumen de E6 en `build/cocina/tab.yml` sólo como referencia y añadirlo
   al formato real actual sin reemplazar la configuración completa. Clanes:
   `python tools/preparar_clanes_formatos.py --tab .local/remoto/TAB/groups.yml --nonchat .local/remoto/nonchat/config.yml --chat-path <ruta-YAML-del-formato> --out .local/expansion-formatos`, usando las copias actuales
   privadas y repitiendo --chat-path por canal público; añadir `%astralclan_tag%` sin perder
   LuckPerms, títulos ni Dueño. Conservar originales. Salidas exactas:
   `.local/expansion-formatos/groups.yml` → `plugins/TAB/groups.yml` y
   `.local/expansion-formatos/config.yml` → `plugins/nonchat/config.yml`;
   estos dos archivos requieren copias remotas actuales y no están preparados aquí.
6. Arrancar y revisar consola: 14 plugins Astral de esta tabla habilitados (13 de la
   expansión + `AstralEfectos` 1.6.0), sin errores
   de dependencias, eventos o Skript. `version <nombre>` por cada JAR de la tabla.
   Mantener estos interruptores (consola, uno por línea):

   ```text
   sets publico no
   ascender publico no
   colecciones publico no
   arbolminero publico no
   cocina publico no
   accesorios publico no
   raros publico no
   mazmods publico no
   clanes publico no
   lore publico no
   cazas publico no
   pesca publico no
   armadurasnuevas publico no
   ```

   Recargas de configuración después del reinicio: `mm reload`, `bettermodel reload`,
   `dm reload`, `papi reload`, `tab reload`; para los seis Skript de la tabla:
   `skript:skript reload <nombre-sin-.sk>`. Comprobar ausencia de errores después
   de cada comando; no usar recargas para instalar JAR nuevos.
   `datapack list enabled`: Sets debe cargar después de Stellarity-Compat,
   ForjarTodo y ReqArmadura; E8 después de Sets. Si hay lista explícita:
   `datapack enable "file/zzzzz-AstralRPG-Sets.zip" last` y después
   `datapack enable "file/zzzzzzzz-AstralRPG-E8.zip" last`, y reinicio autorizado.
   `papi parse ByTrainx %astralclan_tag%`. Otra cuenta OP no debe tener acceso.
7. En `/modo admin`, `/sala`, probar E1 conjuntos/ascender; E2 colecciones y Bestiario;
   E3 nodos/retroactivo; E4 contrato, Maestra, cuatro jefes y armas; E5 seis cañas,
   once criaturas (Tentáculo y Ahogado nuevo), agua/lava/Océano y Mareas;
   E6 comida/poción/buffs; E7 Bolsa, siete nombres/modelos y objetos viejos sin perder
   UUID; E8 modificadores, puntaje, secretos y puzzle individual; E9 banco/cofre,
   misiones y seis iconos; E10 páginas/ruinas/Cronista y Eco con `eco_astral`;
   E13 catálogo “Armaduras especiales”, 32 piezas, bonus y premios retroactivos.
   Probar muerte, reconexión y reinicio, inventario lleno y segunda cuenta OP excluida.
   Revisar escala y animación con cliente real; las pruebas de protocolo no la certifican.
8. Ubicaciones: Maestra según `docs/CAZAS.md`; los 40 marcadores, seis ruinas, dos NPC
   y arena de `docs/LORE.md` siguen a cargo del dueño. Pegar schematics sólo en terreno
   elegido/protegido, no importar mapas ni mundos; conservar las construcciones actuales.
   E8: registrar secretos/prefabs seguros siguiendo `docs/MAZMODS.md`, también por copia.
   No abrir público ni anunciar Discord hasta revisión visual y OK explícito del dueño.

## Archivos exactos (una sola versión por destino)

Los schematics de esta tabla son arte local preexistente conservado, **no publicado
por E14**. Comparar sus hashes locales antes de subir; no incluirlos en su commit.

| Local | Destino | SHA-256 |
|---|---|---|
| `build/armaduras-nuevas/AstralSets.jar` | `plugins/update/AstralSets.jar` | `a88d43c00c508495f8bde28c0140ad5a7c4e563986ea01bbe280dd0ba23a0e62` |
| `build/armaduras-nuevas/AstralColecciones.jar` | `plugins/update/AstralColecciones.jar` | `a846f2a3d63b5f2da89b4d3ef09c1212ee2800402269396a1971daea92c9949d` |
| `build/armaduras-nuevas/AstralRaros.jar` | `plugins/update/AstralRaros.jar` | `8d6dc5cd527f53daf88c4682156b533e3ace13a7de1547d9c7bf9dbb84dda59a` |
| `build/armaduras-nuevas/AstralLore.jar` | `plugins/update/AstralLore.jar` | `4972a5154ee7445fb9b4a024ebc9e7f517e2d66db06be09262bb1c7c32fb131f` |
| `build/armaduras-nuevas/AstralArmadurasNuevas.jar` | `plugins/update/AstralArmadurasNuevas.jar` | `131144d91c73852f763fffaec70982088bd2b03c8f7dc3fb3aeaafa39b2987f8` |
| `build/pesca/AstralAccesorios.jar` | `plugins/update/AstralAccesorios.jar` | `cf67e1af27c5410ce7b2c14af7d0abf424e2e3b09ee87d4d10ab6a590e13d9e1` |
| `build/pesca/AstralPesca.jar` | `plugins/update/AstralPesca.jar` | `a49e870a1fa3089641af1d03c03977a63408209de03cb9af2f8d218a99da4775` |
| `build/clanes/AstralClanes.jar` | `plugins/update/AstralClanes.jar` | `e0858fdba4ae79ea58466c8af5bc2b49f849e6fb310aae78aaec57a2f84e7f41` |
| `build/clanes/AstralEstadisticas.jar` | `plugins/update/AstralEstadisticas.jar` | `999ec959418cbb28e652b870f6e42c3019bc5fe30366764e34d67aebdf5de986` |
| `build/cazas/AstralCazas.jar` | `plugins/update/AstralCazas.jar` | `8a6f3419b50335a53b15152b566a1af82c844ecdd0c3f659a24751a5e015900f` |
| `build/arbol-minero/AstralArbolMinero.jar` | `plugins/update/AstralArbolMinero.jar` | `2ede35e782a4692cb372a9feea0ea223f9ee8e49aabc7c4621c46c60d2baf305` |
| `build/cocina/AstralCocina.jar` | `plugins/update/AstralCocina.jar` | `93160fe2c82b20392c37d62ce142d92b630d94ef85ca840af5b4f5e61cb8af8e` |
| `build/mazmods/AstralMazmods.jar` | `plugins/update/AstralMazmods.jar` | `fdda6d63193411815ab1bc89b478687bfa2226a9a34808282c338a7455beaafd` |
| `build/runtime/AstralEfectos.jar` | `plugins/update/AstralEfectos.jar` | `140bdbea75fcea4e18b6d5e71ff5cc5a5c7a3728b2e50e5b6e4cf79331c6c431` |
| `build/expansion/principal.yml` | `plugins/DeluxeMenus/gui_menus/principal.yml` | `37e5d9246f2adaacde655e8876b67d0d28459a7e1c4ef81210f75de0edf7e8a0` |
| `build/expansion/guia_astral.yml` | `plugins/DeluxeMenus/gui_menus/guia_astral.yml` | `9b2d77d1292501c8c11f83a3ba2cfa636acae0d6cb29e6223c1ff0b212b4fc9e` |
| `build/lore/misiones.yml` | `plugins/DeluxeMenus/gui_menus/misiones.yml` | `13ee27fa17d9b2d859efae386f3a8260a14b65272439bb2d6af703294bf2bea6` |
| `build/sets-armadura/astral_servicios.sk` | `plugins/Skript/scripts/astral_servicios.sk` | `ced4e17c0c5543fb05810139e3d362f2f49eea04056a7bbdb2f90d003dbe22b8` |
| `build/colecciones/astral_colecciones.sk` | `plugins/Skript/scripts/astral_colecciones.sk` | `ba50f375506263c5e7edb368b294ddc80cf833b3fd0f165bac30de06d7fd6de7` |
| `build/cazas/astral_rankings.sk` | `plugins/Skript/scripts/astral_rankings.sk` | `533ef984f5024c0767af2f53d23394746e5e0b6702889b7686246af2f29dc2a3` |
| `build/accesorios/astral_minas.sk` | `plugins/Skript/scripts/astral_minas.sk` | `6a8b9434226c8246cd29dd95c6b2c359c8c51ac614f2174b8760307ed3e2e262` |
| `build/clanes/astral_economia.sk` | `plugins/Skript/scripts/astral_economia.sk` | `a18c63125b815163ed318a16057b4bc53d63796d0bd5666be9063fef31042ddd` |
| `build/mazmods/astral_puntaje.sk` | `plugins/Skript/scripts/astral_puntaje.sk` | `0f4a5d1c3d82b533a6b39fded34fe1d3274bd816213ca1ecc4145ac82f2bd2bd` |
| `build/sets-armadura/zzzzz-AstralRPG-Sets.zip` | `world/datapacks/zzzzz-AstralRPG-Sets.zip` | `48d7fd23ed065ab2d8f76663ecb0c02f552a37968cbb4d723dfa35ea59142daf` |
| `build/mazmods/zzzzzzzz-AstralRPG-E8.zip` | `world/datapacks/zzzzzzzz-AstralRPG-E8.zip` | `ac21945eed306298cd023c73900235d1b0099f8d17aa4e46bbc414ea7179f285` |
| `build/cazas/cazas.yml` | `plugins/MythicMobs/Mobs/cazas.yml` | `92f5d7ac2c582837ef75cdd3758650143496a964301b12b90b0046f1cc9216dd` |
| `build/cazas/cazas-skills.yml` | `plugins/MythicMobs/Skills/cazas-skills.yml` | `42e1e0542b6f21b7973172ffc755927036f6ccf707b0699405c77ddd351b6d86` |
| `build/pesca/pesca.yml` | `plugins/MythicMobs/Mobs/pesca.yml` | `dad24073ce1a9105809c568ef6cea9d90805a75de2bbf527843cbfb47d59d2c6` |
| `build/pesca/pesca-skills.yml` | `plugins/MythicMobs/Skills/pesca-skills.yml` | `68a33dd893a74366fb80591e9e8fcfed568c3b1fdf8e062edb8ef1b43da05899` |
| `build/lore/lore-skills.yml` | `plugins/MythicMobs/Skills/lore-skills.yml` | `99d4874d5de9e4e52b066e6aea6e60bd783f58c6b176603b9e4b08ec7104c6e0` |
| `build/models/astral_rey_colmena.bbmodel` | `plugins/BetterModel/models/astral_rey_colmena.bbmodel` | `273364ebbe09da74ddf83171a1e23366f756148880d5c2938252ca7500589640` |
| `build/models/astral_lobo_eclipse.bbmodel` | `plugins/BetterModel/models/astral_lobo_eclipse.bbmodel` | `ce72b097f75164f474f035529bcaed0da9550e81f4d4680ddf6dcee5d5727aba` |
| `build/models/astral_senor_brasas.bbmodel` | `plugins/BetterModel/models/astral_senor_brasas.bbmodel` | `152de215b363708a7bd936e36fda3988a8221715c575961cf1de59ce2493fd47` |
| `build/models/astral_coloso_vacio.bbmodel` | `plugins/BetterModel/models/astral_coloso_vacio.bbmodel` | `5389e093b2ea15231443ae3bfdf5fd874f7a65b2a00a477933c5f3f1fd28255b` |
| `build/models/astral_npc_maestra_gremio.bbmodel` | `plugins/BetterModel/models/astral_npc_maestra_gremio.bbmodel` | `0655a7a5a053990b81d4e82ff5ee72f5c670ff76f6c3c07f0492e4138126d628` |
| `build/models/astral_calamar_abisal.bbmodel` | `plugins/BetterModel/models/astral_calamar_abisal.bbmodel` | `0c8c45c2088cdaa83e9a4b659b93b39b0ec7069351d1cd4825aecf041497f5cc` |
| `build/models/astral_anguila_electrica.bbmodel` | `plugins/BetterModel/models/astral_anguila_electrica.bbmodel` | `46459288ace1e98c792745bc7278f5b52d0c8d3403a94882d405261882413f5c` |
| `build/models/astral_cangrejo_acorazado.bbmodel` | `plugins/BetterModel/models/astral_cangrejo_acorazado.bbmodel` | `dad74ff88e2d9a87baa63a270e567206af42e2be7f6ce0ea8c5f71107187694b` |
| `build/models/astral_serpiente_marina.bbmodel` | `plugins/BetterModel/models/astral_serpiente_marina.bbmodel` | `4a0cc08dee00863b05e6ac3e5ba4560467cb81bbce2340314273377895e6c500` |
| `build/models/astral_medusa_tormenta.bbmodel` | `plugins/BetterModel/models/astral_medusa_tormenta.bbmodel` | `bcec254fcb0df5f8cd0d715d0bac5905d044d9a5d1e25cbef0e2b3ef15c79ba4` |
| `build/models/astral_ahogado_ancestral.bbmodel` | `plugins/BetterModel/models/astral_ahogado_ancestral.bbmodel` | `a4658aecbc4f79facb2211fde7b1f4b1ba65d650e856cc72753385f7d3e69584` |
| `build/models/astral_tiburon_astral.bbmodel` | `plugins/BetterModel/models/astral_tiburon_astral.bbmodel` | `f7fe3fcfeaa23ed68ac395968e96bb48c88d623e79eafdc7793184119be1f699` |
| `build/models/astral_salamandra_magma.bbmodel` | `plugins/BetterModel/models/astral_salamandra_magma.bbmodel` | `c67b861dc0f8e054ad76916596cef064ef608246fe2aaace176bf7b5d0e3df13` |
| `build/models/astral_golem_magma_marino.bbmodel` | `plugins/BetterModel/models/astral_golem_magma_marino.bbmodel` | `070578c033f266c1441cb16d9e9d4b88042a36ee89aa7cb2e3420d9093f96440` |
| `build/models/astral_leviatan_astral.bbmodel` | `plugins/BetterModel/models/astral_leviatan_astral.bbmodel` | `1aeab418d6a9da8eba9aad77f7a0db223042c091e434e37e598afc6a62600dc9` |
| `build/models/astral_tentaculo_errante.bbmodel` | `plugins/BetterModel/models/astral_tentaculo_errante.bbmodel` | `1989f21f78704903aca903dc2753887116da78e8e6efb973bb67c6675cac4169` |
| `build/models/astral_eco_primer_guardian.bbmodel` | `plugins/BetterModel/models/astral_eco_primer_guardian.bbmodel` | `e0bf8b608580ef67b470fdb43b08b1ec9b68dd76b5b360bc9e26a59ca6c64dde` |
| `datapack-src/pack-source/arte_sistemas/ruinas/cripta.schem` | `plugins/WorldEdit/schematics/cripta.schem` | `68b24758bf3aca7bb0cb0203c6af0220a8ccbfcf422fefb8ee49a54a60f155d7` |
| `datapack-src/pack-source/arte_sistemas/ruinas/jardin_eco.schem` | `plugins/WorldEdit/schematics/jardin_eco.schem` | `20c73ff0753ba87f650e0905ef8dcb39bf91eaa385089f5a429b8ece4f65749c` |
| `datapack-src/pack-source/arte_sistemas/ruinas/observatorio.schem` | `plugins/WorldEdit/schematics/observatorio.schem` | `3d22415fcad3c0a476ee58e08c5ddea0c0e8fbed62fdd0473bf5a5ba3ad63241` |
| `datapack-src/pack-source/arte_sistemas/ruinas/pozo_mareas.schem` | `plugins/WorldEdit/schematics/pozo_mareas.schem` | `fbb80a4ff241f440ce61eda59f60a131d28c2ea60fbdaeda777dd495dff59c55` |
| `datapack-src/pack-source/arte_sistemas/ruinas/santuario_brasas.schem` | `plugins/WorldEdit/schematics/santuario_brasas.schem` | `66235952b135aff30a8eb1125a748b29930e7270cdf27858b5964e41b17e2fa0` |
| `datapack-src/pack-source/arte_sistemas/ruinas/umbral_vacio.schem` | `plugins/WorldEdit/schematics/umbral_vacio.schem` | `7c6e8cdb27de9c1939005440fcdb75c4c34568252d8ad5989d367b7f62b17349` |
| `datapack-src/pack-source/arte_sistemas/mazmorras/prefabs/prefab_acertijo_memoria.schem` | `plugins/WorldEdit/schematics/prefab_acertijo_memoria.schem` | `c1761eea594c2d27afa23dde6cca899ad0b8b00b91b0feefc2a112ed07061f36` |
| `datapack-src/pack-source/arte_sistemas/mazmorras/prefabs/prefab_acertijo_palancas.schem` | `plugins/WorldEdit/schematics/prefab_acertijo_palancas.schem` | `f9dcac08a1f445f6015d3ab642954f291f3144d8fca1cca77fbe7e099b73803a` |
| `datapack-src/pack-source/arte_sistemas/mazmorras/prefabs/prefab_acertijo_piso.schem` | `plugins/WorldEdit/schematics/prefab_acertijo_piso.schem` | `5fe0bda603cc0eab488f48d527e56a6197a5c1c7e7a76107dacb470ffa266825` |
| `datapack-src/pack-source/arte_sistemas/mazmorras/prefabs/prefab_acertijo_placas.schem` | `plugins/WorldEdit/schematics/prefab_acertijo_placas.schem` | `bc9acd94b8f4d7d15bf3a60625b294e69b7ef627015f78d15b91e0c6fd9d6c48` |
| `datapack-src/pack-source/arte_sistemas/mazmorras/prefabs/prefab_cofre_parkour.schem` | `plugins/WorldEdit/schematics/prefab_cofre_parkour.schem` | `0e74d5d70f260f8a702f71a090a2c36cbc8948452bb5fa95bc95d390cab74c62` |
| `datapack-src/pack-source/arte_sistemas/mazmorras/prefabs/prefab_palanca_escondida.schem` | `plugins/WorldEdit/schematics/prefab_palanca_escondida.schem` | `bd55907e2c5ab66bcf2275054a5b741f638cad44b097bff06bea9f522abe1f4e` |
| `datapack-src/pack-source/arte_sistemas/mazmorras/prefabs/prefab_pared_falsa.schem` | `plugins/WorldEdit/schematics/prefab_pared_falsa.schem` | `f5534c48607c068e4b27c6e1542ccd3349eaddc2897c8d9422c6740fed57c17e` |
| `build/cazas/config.yml` | `plugins/AstralCazas/config.yml (sólo primera instalación)` | `abed42c44679e40d83f86442d7e7e317977f8561091a15ff6b6b984ced094f30` |
| `build/pesca/config.yml` | `plugins/AstralPesca/config.yml (sólo primera instalación)` | `adf6dd88827ca0b4325c34b48cb49053f7913c460ec206684098035094a58f08` |
| `build/clanes/config.yml` | `plugins/AstralClanes/config.yml (sólo primera instalación)` | `465d9707f128c6ef3f40c0197b3ae5831f1a1e3edf10fe7764d8853af377a7d4` |
| `build/lore/config.yml` | `plugins/AstralLore/config.yml (sólo primera instalación)` | `d50cb4f89303ce85e923e1fc131104b92744ccb46c3682e6417d01f3e6fecd31` |
| `build/mazmods/config.yml` | `plugins/AstralMazmods/config.yml (sólo primera instalación)` | `78f366e34b79bf4a3a4bfbbdb0adcdb94352cf7d1eb0542400da1fe01fa1e583` |
| `build/armaduras-nuevas/config.yml` | `plugins/AstralArmadurasNuevas/config.yml (sólo primera instalación)` | `bca912bd3e63d3cae4c956ec4a5bceb22702b9b7290c30e2ecca9c9aecf217c7` |
| `build/mazmods/bosque.yml` | `plugins/AstralMazmods/posiciones/bosque.yml (sólo primera instalación)` | `f93617c328d6339528965b96f1bb6b1721b0b2b1c4c80c92cd271670393a100d` |
| `build/mazmods/mina.yml` | `plugins/AstralMazmods/posiciones/mina.yml (sólo primera instalación)` | `e5564f94bed2a479cf36e9e7da5fd51960be1fb896ab84747b1b7d89d5de45a2` |
| `build/mazmods/tumba.yml` | `plugins/AstralMazmods/posiciones/tumba.yml (sólo primera instalación)` | `c5e4f58a9d3d6c51fe3480b2cb175f782484c873bc9e88489eceaf25d4543083` |
| `build/mazmods/cumbre.yml` | `plugins/AstralMazmods/posiciones/cumbre.yml (sólo primera instalación)` | `62647799bb7c3fa3610b0ea84d1a0a4eba19e1a14b44e0c2fba95d6107d5c821` |
| `build/mazmods/forja.yml` | `plugins/AstralMazmods/posiciones/forja.yml (sólo primera instalación)` | `5bf32768bfc8a4922d088e0fee40755a155b7b117e1beb4314fb2fc8d9a2709d` |
| `build/mazmods/santuario.yml` | `plugins/AstralMazmods/posiciones/santuario.yml (sólo primera instalación)` | `636b802d98dab30cd4c18a1056befe7e371582db927fa4309d27921318e1cb3e` |
| `build/mazmods/fosa.yml` | `plugins/AstralMazmods/posiciones/fosa.yml (sólo primera instalación)` | `4430754d117bf949c5b748852446f005ce4f788aeb258c066b6cdcf9bdf1ffa7` |
| `build/mazmods/nave.yml` | `plugins/AstralMazmods/posiciones/nave.yml (sólo primera instalación)` | `97f4e5236ffbc019ecd973f34514107153455089161d0ad6923b18b336242b33` |

## Pack FINAL local

Candidato privado: `.local/terceros/AstralRPG-privado/build/entregas/expansion-final/FINAL-e15.zip`.
Base SHA-1 `60ddc4df035f8b81a92c09b98b05044ecc356655`; FINAL SHA-1 `2c8e9aa3054cc8a499a0f01431dfb9709d0e9705`.
Base coincide con respaldo local de propiedades del 2/12, sin verificar vigencia remota.
No publicado en GitHub/R2 ni instalado. Si panel difiere, volver a combinar sobre
el FINAL real y escribir otra salida nueva. No usar este SHA antes de confirmarlo.

## Pruebas locales de esta entrega

- `build/cazas/pruebas.json`: 166 runtime, 13 entrega, fallas 0; cotejar hash con JAR.
- `build/pesca/pruebas.json`: 218 runtime, 12 entrega, fallas 0; cotejar hash con JAR.
- `build/clanes/pruebas.json`: 85 runtime, 12 entrega, fallas 0; cotejar hash con JAR.
- `build/lore/pruebas.json`: 110 runtime, 15 entrega, fallas 0; cotejar hash con JAR.
- `build/mazmods/pruebas.json`: 85 runtime, 12 entrega, fallas 0; cotejar hash con JAR.
- `build/armaduras-nuevas/pruebas.json`: 149 runtime, 9 entrega, fallas 0; cotejar hash con JAR.
- `build/accesorios/pruebas.json`: 144 runtime, 12 entrega, fallas 0; cotejar hash con JAR.

Sin acceso ni acciones remotas. Pendientes: confirmar base/hosting, R2, subida,
consola, ubicaciones y prueba visual del dueño. Arte, animaciones de los 17 modelos,
combate sincronizado E15 (jefes de caza, Leviatán, criaturas marinas, Tentáculo y Eco),
iconos `lore_*` y displays `acertijo_*` conectados y ocultos.
