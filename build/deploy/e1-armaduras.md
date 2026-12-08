# E1 — armaduras (07/12/2026)

Preparado, OCULTO. No desplegado. No necesita cambiar pack ni R2 ni reemplazar mundos.

| Archivo local | Destino | SHA-256 |
|---|---|---|
| build/sets-armadura/AstralSets.jar | plugins/AstralSets.jar | `4c108f4df565a4ddc352f5568917863e5288c1558e84dfe1dedd999db31806a1` |
| build/sets-armadura/zzzzz-AstralRPG-Sets.zip | world/datapacks/zzzzz-AstralRPG-Sets.zip | `843c75e096e20ea6db22fa074966be56c1208619e32799793d56d25ebfaaa217` |
| build/sets-armadura/principal.yml | plugins/DeluxeMenus/gui_menus/principal.yml | `d23d941b7ce510279a9f391420d6a60499b5971abf05ef794c251fcbff183e2c` |
| build/sets-armadura/astral_servicios.sk | plugins/Skript/scripts/astral_servicios.sk | `ced4e17c0c5543fb05810139e3d362f2f49eea04056a7bbdb2f90d003dbe22b8` |

Requiere apagado y reinicio completo coordinado por el dueño (reinicio diario; no reiniciar automáticamente). Copiar solo los cuatro archivos; no copiar configuraciones privadas ni plugins de prueba. Mantener los complementos existentes. El ZIP debe cargar **después** de Stellarity-Compat, ForjarTodo y ReqArmadura: comprobar `datapack list enabled`; si ya existe lista explícita, habilitar este al final con `datapack enable "file/zzzzz-AstralRPG-Sets.zip" last` y reiniciar. No usar Worlds > Upload.

Consola tras arrancar: `version AstralSets`, `datapack list enabled`, `dm reload`, `sets publico no`, `ascender publico no`. Revisar ausencia de errores en consola. Primera instalación genera plugins/AstralSets/config.yml con ambos interruptores false. Si había una versión de prueba, revisar esos dos valores. No abrir al público ni anunciar Discord.

Recarga aislada de interfaces (si hiciera falta después del arranque): `dm reload` y `skript:skript reload astral_servicios`. No usar `/reload` ni recargar JAR en caliente. En Aternos el panel puede impedir instalar JAR propios: en ese caso queda pendiente instalar en el hosting que admita archivos propios; nunca eludir esa restricción ni reemplazar mundos.

Probar en `/modo admin`, `/sala`: equipar/quitar 2p/4p de cada set y mezclar tiers; Mareas/Carnívora/Minero/Talador a T5 y T8; común T1 no escala; cambiar wt sin cambiar equipo, salir/entrar y morir. Comparar `sets ver`, `astraldef`, vida y lore; Protección y Ópalo; fx Bajo/Medio/Alto y categoría armaduras apagada. Probar ondas, flechas y maná con AuraSkills real, invocaciones con AstralClases, jefes inmunes, cancelación WorldGuard. Ascender con encantamientos, gema, reforja, +N, nombre, desgaste y alas; sin plata/materiales, T6 sin renacer/Santuario, doble confirmación y cambio de objeto. Entrar a arenas y salir: estadísticas históricas intactas; sin bonus PvP. Segundo jugador sin acceso privado. Prueba visual real y conjunto remoto pendientes.

Ensayo reproducible: `tools/probar_sets_armadura_paper.py --java <Java25> --base .local/testsrv --node <node> --node-modules .local/asw-test/node_modules`. Resultado y hashes de los archivos ensayados: `build/sets-armadura/pruebas.json`. Usa Paper real y dos clientes, Vault real con proveedor económico simulado; no certifica el render, maná de AuraSkills ni el conjunto remoto completo.

Regresiones ejecutadas: 28/28 de `test_gemas` + `test_defensa_xp`. En `test_forja_renacer` + `test_gemas` + `test_combat_requisitos`: 29/31; dos fallas preexistentes en archivos idénticos a HEAD: Archery T1 se espera 8 pero skill_tiers define 0; el JAR histórico de mesa guarda Archery 8 y mesa.json guarda 0. E1 no modifica ni publica esos archivos.
