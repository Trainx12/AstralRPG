# Cronista: tarjetas actuales e historia x5 ? 01/12/2026

Implementado y preparado localmente. Sin subir a R2 ni instalar en Empower/Aternos.
Servidor principal documentado: Empower; Aternos conserva una copia.

## Cambios

Historia: 250.000 / 500.000 / 1.000.000 / 1.500.000 / 2.500.000 / 5.000.000 /
12.500.000 / 30.000.000 / 50.000.000$. Diarias sin cambios (100.000 / 250.000 / 600.000$).
Capitulo 4: mata 15 monstruos hostiles cualquiera y derrota al Chaman; tarjeta 1,5M$.
`corto()` ya conserva decimales. Verificado tambien 12,5M$ y ancho de las nueve cifras.

## FINAL privado

Base exacta: `ASTRAL_PRIVADO/build/entregas/renacer-25-01-12/AstralRPG-Textures.zip`.
SHA-1 base: `ccc1eaeaa69eb25c4a0d5832fa02c8cfad3636d4`.

Nuevo: `ASTRAL_PRIVADO/build/entregas/cronista-plata-01-12/AstralRPG-Textures.zip`.
SHA-1 nuevo: `4376bca2c637528b003dc3f43f2d7351e2ceccaf`.

`ASTRAL_PRIVADO` por defecto: `.local/terceros/AstralRPG-privado`.
Solo reemplaza recursos `assets/astral/{textures/item,models,items}/cronista/story_*`
que difieren de la base. Entradas restantes identicas por bytes; fuentes, Renacer,
diarias, modelos y arte privado conservados. No instalar el pack publico.

## Archivos exactos y destinos (pendiente de Claude)

| Archivo local | Destino |
| --- | --- |
| `ASTRAL_PRIVADO/build/entregas/cronista-plata-01-12/AstralRPG-Textures.zip` | R2, objeto del pack vigente, mediante herramienta oficial del proyecto |
| `ASTRAL_PRIVADO/build/entregas/cronista-plata-01-12/AstralRPG-Items.zip` | `world/datapacks/AstralRPG-Items.zip` |
| `build/menus/DeluxeMenus/gui_menus/misiones.yml` | `plugins/DeluxeMenus/gui_menus/misiones.yml` |

Cambiar solo `resource-pack-sha1` en `server.properties` al SHA-1 nuevo tras verificar
la descarga publica. Conservar URL y restantes propiedades. Ningun otro YAML de men?s cambia.

Datapack preparado sobre `.local/cronista-subir/AstralRPG-Items.zip` (entrega anterior del Cronista).
SHA-1 base: `b40c48c65b08a10b8232d613e0b380d61dce0f77`.
SHA-1 parcheado: `bb235c91b37c93ac74c4f13caa3cfab721397610`.
Cambia 28 entradas: nueve `quest/complete/N`, nueve dialogos `cronista/capitulo_N`
y diez `quest/gui/details/story/N`; todo lo demas se conserva byte por byte.
Antes de instalar, comparar la descarga actual del servidor con ese SHA-1 base.
Si difiere, volver a ejecutar el generador con el ZIP descargado: valida cada entrada
modificada contra la version anterior esperada y rechaza contenido incompatible.
No se verifico en esta tarea el estado remoto actual.

El ZIP compartido `build/AstralRPG-Items.zip` ya tenia cambios previos ajenos: se conserva
su estado inicial y NO se publica ni se propone instalarlo. Se publica exclusivamente
`build/cronista-plata-01-12/AstralRPG-Cronista-parche.zip`, delta propio de 28 entradas,
como salida reproducible y revisable; NO es un datapack independiente para instalar.
No se publica ningun archivo de `.local` ni los ZIP FINAL/servidor privados.

## Reproduccion

Desde `datapack-src/`, con Python, Pillow, NumPy y PyYAML:

```text
python build.py
python menus.py
python deploy_cronista_plata_01_12.py --datapack-base ../.local/cronista-subir/AstralRPG-Items.zip
python -m unittest test_cronista_plata test_misiones test_cronista_deploy test_forge_story test_economia
```

El generador de entrega no regenera el pack publico ni integra otras tareas.
Auditoria desde la raiz: `python tools/verificar_terceros.py`.

## Instalacion y comprobacion remota pendientes

1. Verificar que el FINAL instalado sigue en ccc1eaea y descargar/comparar el datapack actual.
2. Claude publica el FINAL por `python tools/subir_pack_r2.py <ruta-al-FINAL-privado>`;
   comprobar descarga y SHA-1, luego actualizar la propiedad indicada.
3. Preparar el apagado/reinicio completo con el dueno; no reiniciar autonomamente ni activar
   reinicio por servidor vacio. Usar el reinicio diario vigente salvo indicacion expresa.
   Sustituir solo el ZIP de `world/datapacks` con el servidor apagado. Conservar mundos completos.
4. Subir el unico YAML. `dm reload` si se hace con el servidor encendido; el reinicio lo carga tambien.
5. Revisar consola al arrancar, `datapack list enabled` y carga de DeluxeMenus.
   Con cliente, abrir `/misiones` en estados disponible/activo de capitulo 4 y revisar texto y 1,5M$;
   revisar tambien 12,5M$ en capitulo 7. Probar cobro una sola vez con cuenta de prueba autorizada,
   con diferencia real de saldo 1.500.000$ para capitulo 4. No avanzar la historia del dueno por consola.
6. Aviso Discord cuando quede en vivo: ?Las recompensas de dinero de la historia ahora son cinco veces
   mayores. El Cronista muestra el objetivo actualizado del capitulo 4.? Pendiente, no enviado.

No sustituir mundos ni usar Worlds > Upload en la fila world.

## Verificaciones locales

`build.py` y `menus.py` completados. Tarjetas 4 y 7 inspeccionadas visualmente.
Pruebas nuevas: nueve pagos reales y men?s; diarias intactas; decimales y ancho;
parche sin cambios ajenos; reconstruccion pixel por pixel de las dos tarjetas story_4.
La suite ampliada detecto un fallo previo en
`test_misiones.DailySidebar.test_day_format_and_line_budget`: exige playtime en el panel
Infinita, que ya usa sus 15 lineas para combate/party. Reproducido tambien con cifras
anteriores; no corresponde al Cronista. No se modifica ese panel ni su prueba en esta tarea.
Las otras 42 pruebas relacionadas pasan. Revision visual con cliente y consola remota pendiente.
