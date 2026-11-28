# Mochilas sin perdida de la ultima fila — 28/11/2026

## Problema y cambio

Dos objetos de distinto tier pueden compartir UUID (por una copia/restauracion antigua o por el acceso
administrativo). El gestor instalado abria el mismo almacen con el tamano pedido y descartaba los slots
que no entraban. Se confirmaron reducciones 36 → 27 en el servidor el 28/11, incluso a las 13:02 AR.

`mochilas_seguras.py` agrega una proteccion al inicio de `BackpackManager.getInventory`: utiliza el mayor
tamano entre el solicitado, la cache y la lista guardada en YAML. Nunca reduce la capacidad. Una mejora
cierra las vistas anteriores antes de copiar su contenido, evitando que queden inventarios abiertos
desconectados del almacen nuevo. Rechaza tamanos invalidos antes de guardar.

Se parchea el JAR instalado, con verificacion de hash de la clase, conservando todas sus demas clases y
los arreglos anteriores de recetas/Ender. El binario de terceros y los datos de jugadores quedan privados.
No cambia AstralDecor, otros JAR, mundos, texturas ni configuracion de inception.

## Generacion

```text
python datapack-src/mochilas_seguras.py --java <java25> --server <paper-local> --upstream <jar-descargado-del-servidor>
```

Salida privada: `.local/mochilas-seguras-entrega/ExpendableBackpacks-1.2.0.jar`.
Version interna del original: `1.0.0` (aunque el archivo se llama 1.2.0); parche: `1.0.0-astral.1`.
SHA-256 de esta entrega: `82331125472c2e61fc12919c223ab2f10b338838406226c4c08cf38ad8bdc7e7`.

Solo difieren `BackpackManager.class`, la version en `plugin.yml` y el nuevo helper propio
`astral/backpacks/BackpackSafety.class`. El compilador y ASM son dependencias locales de build;
no se agregan dependencias al servidor.

## Reparacion puntual

`reparar_mochila_duplicada.py` genera un Skript parametrizado por jugador, UUID antiguo y nuevo.
Actua sobre la mochila de hierro que comparte identidad con otra mejorada: cambia SOLO el UUID
mediante `minecraft:set_custom_data`, conservando todos los demas componentes. El almacen original
queda vinculado a la de oro; la copia de hierro pasa a tener un almacen independiente inicialmente vacio.
No se duplica contenido. Es idempotente y corre al conectarse; tambien existe el comando de consola
`astralrepararmochila` (permiso administrativo). No genera objetos de reemplazo para las armas perdidas.

La operacion requiere respaldar antes el JAR, el `.dat` del jugador y `backpacks.yml`, y comprobar que
el UUID nuevo no exista. Los respaldos y el script personalizado permanecen en `.local/`.

## Validacion

Ensayo en Paper 26.1.2-74 con Java 25, el JAR real parcheado y Skript 2.17.1:

**Resultado: `MOCHILAS RESULT checks=16 failures=0`.**

```text
python tools/probar_mochilas_seguras_paper.py --java <java25> --skript <Skript-2.17.1.jar>
```

Se prueban cache, alternancia hierro/oro, carga desde YAML, acceso administrativo, 54 → 9 slots,
conservacion exacta de nombre/encantamientos/desgaste, mejora con una vista real abierta, cambio de
identidad preservando todos los componentes, idempotencia, mano secundaria y reparacion al conectarse.
Se usa un mundo local descartable y un jugador de prueba; el probe nunca se instala en produccion.

## Instalacion y estado comprobado

- Respaldos privados tomados antes de subir archivos.
- JAR subido a `/plugins/update/ExpendableBackpacks-1.2.0.jar` y vuelto a descargar: hash coincidente.
- Script puntual subido a `/plugins/Skript/scripts/astral_mochila_reparar_28_11.sk` y contenido cotejado.
- Recarga puntual exitosa en consola a las 18:03:46 AR. No se hizo recarga general de plugins.
- Comando de reparacion ejecutado a las 18:04:13 AR. El servidor estaba vacio: la reparacion del
  inventario de PepeMega312 queda preparada para su proxima conexion; todavia no se afirma realizada.
- Proteccion general pendiente del reinicio diario de las 05:00 AR del 29/11, salvo autorizacion
  explicita del dueno para adelantarlo. No se activo `reiniciopendiente` ni se programaron reinicios nuevos.

Tras arrancar, comprobar `ExpendableBackpacks v1.0.0-astral.1`, ausencia de errores de carga y el hash
del JAR activo; revisar la consola y la proxima conexion del jugador. Nunca sustituir el mundo.

## Activacion comprobada en reinicio autorizado

El dueno autorizo adelantar el reinicio. Empower reiniciado sin jugadores el 28/11;
arranque completado a las 19:00:22 Argentina. Consola confirma
`Enabling ExpendableBackpacks v1.0.0-astral.1`. El JAR activo fue descargado nuevamente:
SHA-256 82331125472c2e61fc12919c223ab2f10b338838406226c4c08cf38ad8bdc7e7.
La cola plugins/update quedo vacia y no hay entradas ERROR en el arranque revisado.
La restitucion de objetos anteriores y la reparacion al conectar siguen siendo cuestiones
separadas: no se afirma que el jugador haya conectado durante esta verificacion.
Detalle: `build/deploy/reinicio-28-11.md`.

## Discord pendiente de autorizacion

El parche general ya esta activo; no se envio mensaje sin autorizacion explicita. Texto preparado:

```text
Mochilas mas seguras
Corregimos un fallo por el que algunas mochilas podian perder la ultima fila al abrirse desde una copia de menor capacidad.
El contenido guardado ahora conserva su espacio y las mejoras mantienen los objetos.
```

Publicar con `tools/discord_novedades.py --yes` cuando la correccion general este verificada en vivo,
segun la regla de `CLAUDE.md`. La restitucion de las armas exactas requiere un respaldo anterior al incidente.
