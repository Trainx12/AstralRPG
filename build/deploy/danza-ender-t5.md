# Danza del Ender ahora es Tier 5

Preparado para todos. Instalacion remota y consola pendientes de Claude con navegador. Empower es el principal documentado; Aternos es copia. Confirmar el panel y las versiones activas antes de instalar.

Daño base y daño por salto: **62.500** (antes 12.500). Requiere **Combate 34** (antes 28). Tier 5 tambien determina Herrero, requisitos de armadura y mobs adaptados al equipo. Velocidad 1,6; durabilidad 7.200; mana y recarga sin cambios.

Receta conservada: 5 shadowsteel, 3 gema umbria y 8 perlas de ender. No hay otras especiales T5 ni una regla uniforme de materiales por tier en las especiales. No cambia el precio de subasta: lo fija el vendedor. Guia y recetas se regeneran con el item T5.

## Archivos a instalar

| Local | Destino | SHA-1 |
|---|---|---|
| `build/AstralRPG-Items.zip` | `world/datapacks/AstralRPG-Items.zip` | `2faffa1e482650bf2c8560d3e9d8963ff670cb2d` |
| `build/runtime/AstralDecor.jar` | `plugins/AstralDecor.jar` | `5a4a110daa4599e204a578a69d34bad2926a4efb` |
| `build/gameplay/astral_armas_especiales.sk` | `plugins/Skript/scripts/special_weapons.sk` | `d329c6d9a25c215fa3f8cb10f098371e51e0f5fa` |

El JAR conserva el codigo compilado y todas sus entradas salvo mesa.json: solo cambia el requisito de Danza en el catalogo de recetas. No hay resource pack nuevo ni cambios de R2/server.properties.

## Reinicio diario de las 05:00

No reiniciar ahora ni usar reiniciopendiente. Preparar los archivos fuera de las carpetas activas y reemplazarlos durante la parada del reinicio diario de las **05:00 (Argentina)**, antes del arranque. El JAR y datapack requieren servidor apagado. Si el panel no permite esa ventana, dejar la instalacion pendiente para Claude; no adelantar un reinicio. Conservar el resto de plugins, configs y datapacks complementarios. Revisar que ninguno de estos ultimos sobrescriba upgrade/check, la Danza o sus fichas. No sustituir mundos ni usar Worlds > Upload en la fila world.

El arranque carga los tres archivos; no hace falta recarga adicional. Para una recarga aislada posterior del Skript: `skript:skript reload special_weapons` (no reemplaza el reinicio necesario del JAR/datapack). Debe quedar una sola copia activa de ese script.

## Migracion y comprobacion

upgrade/check aplica automaticamente la migracion puntual a Danza con tier antiguo, incluso v32. Los cofres se actualizan al retirar la espada al inventario. Se fusionan tier y requisito, se reemplazan solo los atributos propios por ID y se elige el lore segun mejora +0..+10. Se conservan encantamientos/gemas, nombres, datos propios, desgaste y durabilidad. No sube la version global.

Tras el arranque, revisar consola sin errores de funciones, loot modifiers o Skript. Probar una Danza nueva y una antigua +7 renombrada/encantada: Tier 5, Combate 34, daño base 62.500, daño de habilidad 62.500, mejora y nombre conservados; con Combate 33 la habilidad se bloquea. Comprobar astral.wt=5 sin otro equipo superior. Comando OP opcional: `execute as <jugador> run function astral:upgrade/danza_ender`.

## Verificacion local

Build regenerado con build.py. 15 pruebas especificas aprobadas (Danza, balance, especiales, Combat y Guia/Forja). Revision ampliada: 41 de 45 aprobadas; los 3 fallos y 1 error tambien se reproducen usando el ZIP de HEAD anterior a esta tarea: requisitos antiguos de armadura, supuesto components en migracion v32, titulo Cazador de Bugs y 366 recetas de mesa frente a 368 funciones de Forja. No se modifican esos contratos ajenos.

Paper 26.1.2 local: 66 comprobaciones aprobadas, mejoras +0..+10; tier, ficha, atributos propios/ajenos, nombre, desgaste, encantamientos e idempotencia. El entorno aislado sin ExcellentEnchants avisa por recetas antiguas de taladros y tuvo avisos del watchdog al cerrar; no se certifica una consola completa sin errores. No aparecieron errores de carga de Danza. Auditoria verificar_terceros.py aprobada. Falta prueba visual y consola remota al instalar.

## Discord (publicar solo al verificar que entro en vivo)

**Danza del Ender ahora es Tier 5**

- Ahora causa 62.500 de daño, tambien en cada golpe de su Danza.
- Las espadas que ya tenes se actualizan automaticamente y conservan sus mejoras y encantamientos.
- Para usarla necesitas Combate 34.
