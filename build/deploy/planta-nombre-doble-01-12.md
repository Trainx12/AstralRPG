# Planta carnivora: inicio unico (01/12/2026)

Estado: preparada; instalacion y comprobacion remota pendientes de Claude.

## Causa y arreglo

`tanda4b_world.generate()` copiaba `plant()` y reemplazaba `Skills[0]`.
Esa posicion contiene `AST_MUERTE`, no `AST_PLANTA_INICIO`: la salvaje quedaba
con dos skills `~onSpawn`, ambas llamando a `astral:mob/roll` y al modelo.
Ademas recibia etiquetas de sala del Bosque que no le correspondian.
AstralDecor la invoca una sola vez por intento mediante `mm mobs spawn` en
`plants()`; no es necesario cambiar el spawner ni el runtime.

Ahora se reemplaza el inicio por contenido y se conserva la muerte. Ambos
inicios (salvaje y Bosque) comprueban `unless entity @s[tag=astral.hpname]`
antes del roll. Este agrega `astral.seen` y termina agregando `astral.hpname`;
el tick t20 ya omite entidades con `astral.seen`. Una segunda llamada al inicio
no vuelve a aplicar tier, elite, vida ni nombre. La planta del Bosque tenia un
solo inicio; recibe el mismo guard preventivo. No cambia `build.py` ni el datapack.

## Archivos exactos para instalar

| Archivo local | Destino en el servidor |
|---|---|
| `build/mythicmobs/mobs/tanda4b.yml` | `/plugins/MythicMobs/mobs/tanda4b.yml` |
| `build/mythicmobs/skills/tanda4b.yml` | `/plugins/MythicMobs/skills/tanda4b.yml` |
| `build/mythicmobs/skills/tanda3a.yml` | `/plugins/MythicMobs/skills/tanda3a.yml` |

Usar estos tres archivos de la misma entrega. No instalar los `astral.yml`
modificados por otras tareas. No cambia el pack, JAR, mundos ni otros archivos.
El principal documentado es Empower y Aternos queda como copia: Claude debe
confirmar el servidor elegido antes de instalar. Nunca usar Worlds > Upload.

## Instalacion y verificacion remota pendiente

1. Guardar copia de los tres YAML remotos, instalar los tres locales.
2. En consola ejecutar `mm reload`. Alcanza con esa recarga: no requiere apagar
   ni reiniciar, tampoco `/reload` de Bukkit ni recarga del datapack.
3. Revisar que la consola no informe errores de YAML, skills o comandos.
4. Con el dueno en un lugar de prueba autorizado, crear una planta nueva con
   `/mm mobs spawn astral_planta_salvaje 1` y comprobar un solo `[T#]`, como
   maximo un `Elite`, un solo corazon y un solo valor de vida. Esperar mas de
   un segundo para incluir el tick t20. Confirmar ausencia de una segunda
   inicializacion/nombre duplicado en consola.
5. Probar `/mm mobs spawn astral_bosque_planta 1` en la sala de admin y repetir
   la comprobacion. No hacerlo dentro de una oleada real: lleva etiquetas de sala.
6. Conservar evidencia del nombre, vida y consola. Retirar solo las entidades
   creadas para la prueba mediante su UUID; no usar una limpieza global.

Las plantas ya inicializadas con el nombre/elite duplicados no se reparan
automaticamente. Verificar con entidades nuevas; no volver a ejecutar roll
para intentar repararlas ni eliminar plantas de oleadas activas.

Cuando quede en vivo, anuncio propuesto para novedades (pendiente):
"Corregimos las plantas carnivoras: ya no repiten el nombre ni aplican dos veces
sus mejoras al aparecer."

## Regeneracion y pruebas locales

Desde `datapack-src`, con Python y las dependencias del proyecto:

```text
python -c "from mobs.tanda3a import generate; generate(); from tanda4b_world import generate; generate({})"
python -m unittest test_planta_inicio test_tanda3a test_tanda4b test_arreglos_esqueleto_volcano
```

La regresion nueva regenera en un directorio temporal y compara los YAML con
las salidas entregadas; verifica un solo inicio, guard en ambas plantas,
conservacion de muerte/drop y ausencia de etiquetas de sala en la salvaje.
Estas verificaciones locales no certifican el comportamiento visual ni la
consola del servidor remoto.

Resultado: 23 pruebas ejecutadas, 21 aprobadas y dos problemas previos en
`test_arreglos_esqueleto_volcano`: el menu agrega `party` y `guia_0/1/3/4`
fuera de la expectativa historica, y al ZIP existente le falta
`data/astral/dialog/guia/mascotas_1.json`. Se reprodujeron los mismos dos
problemas cargando en memoria las versiones HEAD originales de los dos
generadores modificados, sin reemplazar archivos del usuario. Todas las
pruebas de plantas y de tanda3a/tanda4b aprobaron.
