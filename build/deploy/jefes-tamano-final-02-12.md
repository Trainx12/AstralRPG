# Jefes y criaturas: tamano final desde la aparicion

Entrega generada por `datapack-src/deploy_jefes_tamano_final.py`. Sin despliegue remoto.

Confirmar instancia: docs actuales indican Empower como principal y Aternos como copia. Claude continua desde el navegador.

| Archivo local | Destino del servidor | SHA-256 |
|---|---|---|
| `.local/terceros/AstralRPG-privado/build/entregas/jefes-tamano-final-02-12/skills/astral.yml` | `plugins/MythicMobs/skills/astral.yml` | `91d861c4dae9f4e70f48cf96d4fd85feb526c1390c7a72d00ebb4ef9b097cc6a` |
| `build/mythicmobs/skills/mazmorra.yml` | `plugins/MythicMobs/skills/mazmorra.yml` | `e4474d818da9c60eac8f96064254f884d3002fe299c6fccb805cda686d1ada68` |
| `build/mythicmobs/skills/trainx.yml` | `plugins/MythicMobs/skills/trainx.yml` | `a4a5dc54aa1c8fc826cfc5abc8d8480691891ea6fca1b8715b7b6b97f8562b31` |
| `build/mythicmobs/skills/tanda3a.yml` | `plugins/MythicMobs/skills/tanda3a.yml` | `2f13cb0a4ee07373eafc03733ace4f1a44389f92f9bfabdeb6470d34526a7757` |
| `build/mythicmobs/skills/tanda3b.yml` | `plugins/MythicMobs/skills/tanda3b.yml` | `d8eac34789f8a9bc6d28f51dd08d89eaf630d01a7c0f17a265ca9c85ccc6f245` |
| `build/mythicmobs/mobs/correcciones-goblin.yml` | `plugins/MythicMobs/mobs/correcciones-goblin.yml` | `1c59752a7f8db9469c2a18445c68ef820095c6081af9ccaf22c26ac78cfc6dd3` |
| `build/mythicmobs/mobs/nave.yml` | `plugins/MythicMobs/mobs/nave.yml` | `9f9c1efc96195ee33bccd5f233f09e8f0bbba68936f92b69d2d40698bac762c1` |
| `build/mythicmobs/skills/nave.yml` | `plugins/MythicMobs/skills/nave.yml` | `c8f30180963d2e4eca82f636107d3bbe28f4156c89c55642a3ad16a0087a9c34` |
| `build/mythicmobs/mobs/cavernas.yml` | `plugins/MythicMobs/mobs/cavernas.yml` | `062a6ad19bea34494835bd3b488f7ecd1f4d8fcbaf937dceb3694212c2b47e2b` |
| `build/mythicmobs/mobs/vacio.yml` | `plugins/MythicMobs/mobs/vacio.yml` | `4e6bf7a875d3757a9fb45f98ad16cd476d9210e1a9b0cca17b21c1ada5344655` |
| `build/mythicmobs/mobs/fosa.yml` | `plugins/MythicMobs/mobs/fosa.yml` | `7111701541b918d8bcc5f888206dba156ddbb549385bb7b87091cffcca57b50a` |

## Aplicacion

1. Respaldar esos YAML y comparar con los instalados para conservar ajustes posteriores. Esperar salas vacias.
2. Subir solamente los YAML listados. El astral.yml de skills sale del build privado (base build_privado); no usar el publico. No reemplazar mobs/astral.yml: conservar la version privada instalada.
3. Ejecutar `mm reload` una vez y revisar consola: sin errores de YAML, modelos, skills o atributos. Los YAML no requieren apagar ni reiniciar.
4. Probar entidades nuevas y onLoad en chunks descargados/cargados. No garantiza corregir mobs que ya estaban cargados; esperar el ciclo normal de las salas.
5. Consultar `tamanos` antes de aparecer cada jefe y a los 5 segundos: ajustados no debe aumentar para esos mobs. Revisar con dos clientes: uno presente desde spawn y otro que llega despues.

## Plugin de respaldo

`build/tamanos/AstralTamanos.jar` version 1.3.0 incluye el reenvio hide/show de Claude. Segun el plan, YA estaba subido a `plugins/update/AstralTamanos.jar` para el reinicio diario 03/12 05:00; esta ejecucion no verifica el remoto. No duplicar otra version. Si falta, subir ese JAR a ese destino y esperar el reinicio diario; el JAR requiere reinicio, `mm reload` no lo carga.
SHA-256 del JAR: `7c69e2a4629b50a25c9a1ff52d709d19dcaf3d9abff16ff4121b403e37a74464`.

No apagar ni reiniciar por cuenta propia. No cambiar mundos, datapacks, modelos o resource pack. Nunca Worlds > Upload sobre world.

El Coloso mantiene su alto visible anterior con caja final compensada. Santuario conserva el modelo anterior; Trainx y Capitan conservan ademas su escala especial dentro del Santuario. NPC, mascotas, cofres, monturas, invocaciones y FX quedan fuera.

La entrega no certifica la apariencia con clientes reales ni la consola remota. Al quedar en vivo, preparar/anunciar la correccion a jugadores segun CLAUDE.md; no se envia ningun mensaje desde esta tarea.

## Verificaciones

Regenerar: `python datapack-src/deploy_jefes_tamano_final.py` (requiere los modelos privados locales para medir sus alturas).
Pruebas de tamanos: desde datapack-src, `python -m unittest test_jefes_tamano_final test_esqueletos_tamano test_tanda3a.Tanda3aTests.test_guardian_keeps_health_phases_and_four_companions`.
Paper aislado: `python tools/probar_jefes_tamano_final_paper.py --java .local/jdk25-win/jdk-25.0.5.1+2/bin/java.exe`. No instalar JefesFinalProbe.jar en remoto.

Ensayo local registrado: Paper 26.1.2, BetterModel 3.6.0, MythicMobs 5.13.0, AstralTamanos 1.3.0. Siete mobs, 28 comprobaciones aprobadas: Coloso de Minas, Trainx, Capitan, Guardian de Amatista, Cangrejo de Fosa, Ojo del Vacio y Arana de Cristal. Escala al nacer = escala seis segundos despues, displays presentes y ajustados 0 -> 0 en todos. Log privado: `.local/jefes-final-probe/paper.log`.
