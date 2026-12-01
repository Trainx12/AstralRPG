# Santuario y dificultad — 01/12/2026

Entrega generada por `datapack-src/santuario_dificultad.py`. Instalacion remota **pendiente**.
No se accedio al servidor, no se publico R2 ni se cambiaron mundos. Claude continua desde el navegador.
El repo identifica Empower como principal y Aternos como copia: confirmar el destino y los archivos
instalados antes de aplicar. Esta entrega necesita poder instalar dos JAR propios; si el panel de
Aternos no los admite, queda bloqueada alli, sin usar APIs privadas ni eludir esa restriccion.

## Comportamiento

Para todos: agarre del baston; cofres con los minimos vigentes (Santuario 36.000$, pago sin cambio);
Forja inicia con dos, agrega uno por segundo con punto valido, maximo doce vivos, 8–18 bloques de
jugadores y cinco bloques de separacion; conserva la cola cuando no hay punto. Ayudantes del Santuario:
participantes reales de la copia, 36 puntos de vidrio con piso/cabeza libres, tope compartido cuatro;
se retiran las invocaciones MINI heredadas que eludian ese tope. Colision de proyectiles hR/vR=1,
solo jugadores, y correccion de escala en monitor independiente de jefesduros, sin repetir multiplicadores.
Tamanos del Santuario: modelo x2, atributo 1, sin ajuste tardio de AstralTamanos; nombres Bukkit reconocidos.

Oculto por encuentro/copia, habilitado solo si esta ByTrainx: balance solo/dos/tres participantes,
+15% al dano de Coloso/Chaman/Momia/Yeti del Santuario y Trainx (espada 40, tajo 31, barrido 79,
rayo 50, estrella 33). No cambia el Golem salvo el balance general del grupo. Embestida comun sin
tope artificial de distancia, marca de posicion de 18 ticks, trayectoria calculada de 20 ticks y un
impacto al aterrizar sobre los participantes de esa copia. Chaman del Bosque conserva su excepcion.
Los jefes con embestida comun conservan su dash anterior fuera del circuito oculto si astral.duro_ok
esta activo. Trainx conserva su alternativa anterior independiente de ese tag.

| Grupo al inicio del encuentro | Vida jefe | Dano | Vida oleada |
| --- | --- | --- | --- |
| Solo, astral.wt <= tier mazmorra | x2 | x1,4 | x1,5 |
| Dos | x1,2 | x1,1 | x1 |
| Tres o mas | x1 | x1 | x1 |
| Solo, tier >= mazmorra + 1 | x1 | x1 | x1 |

Constantes al principio de `santuario_dificultad.py`. Se captura el grupo al empezar cada oleada/jefe;
no se vuelve a escalar ni curar una entidad ya aplicada. Se conserva la composicion extra desde tres jugadores.
`mazmorras_copias.py` avisa al entrar solo, contando despues de que la party se teletransporta completa.

## Archivos directos

Respaldar exactamente cada destino antes de reemplazarlo. Conservar la capitalizacion real Mobs/Skills
del servidor; no crear arboles duplicados. El JAR existente se coloca en update para el proximo arranque.

| Archivo local | Destino en servidor |
| --- | --- |
| `build/santuario-dificultad/AstralEncuentros.jar` | `plugins/AstralEncuentros.jar` |
| `build/tamanos/AstralTamanos.jar` | `plugins/update/AstralTamanos.jar` |
| `build/santuario-dificultad/zz-AstralRPG-Encuentros.zip` | `world/datapacks/zz-AstralRPG-Encuentros.zip` |
| `build/santuario-dificultad/astral_gameplay.sk` | `plugins/Skript/scripts/astral_gameplay.sk` |
| `build/santuario-dificultad/astral_mazmorras_copias.sk` | `plugins/Skript/scripts/astral_mazmorras_copias.sk` |
| `build/santuario-dificultad/astral_santuario_adds.sk` | `plugins/Skript/scripts/astral_santuario_adds.sk` |
| `.local/terceros/AstralRPG-privado/build/entregas/santuario-dificultad-01-12/models/astral_trainx.bbmodel` | `plugins/BetterModel/models/astral_trainx.bbmodel` |

No subir `build/AstralRPG-Items.zip`: tiene trabajo de otra tarea. El complemento de esta entrega
cambia solamente funciones de oleadas; habilitarlo con prioridad superior al pack principal.
Si ya hay complementos que reemplazan esas mismas funciones, revisar el orden antes de continuar.
Los archivos `build/santuario-dificultad/menus/*.yml` quedan excluidos de esta entrega:
Claude parchea solamente el lore de plata sobre los menus remotos, conservando todos sus item_model.

## MythicMobs privado: parche, nunca YAML completo del repo

Descargar los YAML actuales de `plugins/MythicMobs/mobs` y `skills` a
`.local/santuario-r2-remoto-1796167717/MythicMobs/`. Ejecutar desde la raiz:

```text
py tools/parche_santuario_dificultad.py --origen .local/santuario-r2-remoto-1796167717/MythicMobs --salida .local/deploy-santuario-01-12-r3
```

La herramienta imprime cada archivo exacto a subir: `.local/deploy-santuario-01-12-r3/subir/<ruta>`
va a `plugins/MythicMobs/<ruta>` y deja los originales en `respaldo/`.
Modifica solo bloques de embestida, lineas de colision/dano, condiciones de mundo de AST_MODEL,
los disparadores de ayudantes y las cinco referencias de modelo en mobs/santuario.yml.
Conserva modelos privados, texturas, NPC y demas configuracion. Rechaza bases incompletas.
Lista exacta r3, relativa a `.local/deploy-santuario-01-12-r3/subir/`; cada ruta conserva el mismo
destino relativo dentro de `plugins/MythicMobs/`:

```text
mobs/astral.yml
mobs/cumbre.yml
mobs/forja.yml
mobs/mazmorra.yml
mobs/santuario.yml
mobs/tumba.yml
skills/astral.yml
skills/santuario_invocaciones.yml
skills/trainx.yml
skills/santuario_dificultad.yml
```

Los ocho cuerpos AST_JEFE_DASH_BASE conservan las Skills remotas originales; veinte mobs mantienen
AST_JEFE_DURO_CHECK. Se excluyen el YAML vacio de bazar y ExampleSkills.yml (solo cambiaba el salto final).
No subir `skills-parche.yml`: es un insumo local del parche.

## FINAL privado y reinicio

FINAL preparado: `.local/terceros/AstralRPG-privado/build/entregas/santuario-dificultad-01-12/AstralRPG-Textures.zip`.
SHA-1 `60ddc4df035f8b81a92c09b98b05044ecc356655`, sobre base privada `ded3bebfb88a09da9475f0ebd4986a50850e6062` (deseo-pedido-01-12).
Conserva byte por byte todas las entradas ajenas a Trainx. Las seis poses CPU estan en la misma
carpeta privada (`poses-trainx.png`); no publicar el modelo, el ZIP ni sus vistas en GitHub publico.
**Cotejar el SHA-1 de la base con el pack realmente instalado**. Si no coincide, reconstruir con el
FINAL vigente mediante `deploy_santuario_dificultad_privado.py --base <FINAL-vigente> --assets <banco>/plugins/BetterModel/build`.

Durante el despliegue autorizado, subir el FINAL con:

```text
py tools/subir_pack_r2.py .local/terceros/AstralRPG-privado/build/entregas/santuario-dificultad-01-12/AstralRPG-Textures.zip
```

Verificar descarga publica y poner ese SHA-1 en resource-pack-sha1 de server.properties.
Requiere **apagado/reinicio completo** por los JAR, el datapack y resource pack. Coordinar con el
dueno o el reinicio diario; no programar ni forzar un reinicio. Instalar con copias vacias y sin
peleas activas. No usar /reload del servidor. Tras arrancar, revisar versiones y consola.
Si se repite solo el YAML despues de instalar los JAR: `mm reload`; scripts: `skript reload
astral_gameplay`, `skript reload astral_mazmorras_copias`, `skript reload astral_santuario_adds`;
menus: `dm reload`. El reinicio ya carga todo; no hace falta repetir esas recargas por rutina.

Comprobar por consola:

```text
datapack list enabled
version AstralEncuentros
version AstralTamanos
astralencuentro estado
scoreboard players set #pub astral.solo 0
```

Abrir el balance nuevo al publico **solo despues de la prueba y OK del dueno**:

```text
scoreboard players set #pub astral.solo 1
```

Volver a ocultarlo: `scoreboard players set #pub astral.solo 0`. El interruptor afecta encuentros
nuevos; los ya iniciados conservan sus valores. `santuarioadds` informa ahora el arreglo publico;
su interruptor historico deja de gobernar las invocaciones. `jefesduros` conserva su balance anterior.

## Verificacion y limites

Paper: 190 comprobaciones; fallos: 0. Ronda 3 sobre YAML remotos parcheados: 34 comprobaciones; fallos: 0.
Pruebas reproducibles: `tools/probar_santuario_dificultad_paper.py` (Java 25, Paper 26.1.2,
MythicMobs 5.13.0, BetterModel 3.6.0, Skript 2.17.1). Regresiones: `py -m unittest
test_santuario_dificultad test_santuario_invocaciones test_trainx_deseos test_mazmorras_copias`
desde datapack-src. El banco usa pisos sinteticos propios, jugadores NMS simulados y mobs reales;
no certifica recorrido, paredes, desniveles, animacion vista en cliente ni consola remota.
Reproducir la regresion r3 (Python con PyYAML/Pillow y Java 25 disponibles):

```text
py tools/probar_santuario_dificultad_paper.py --java <java25.exe> --base .local/santuario-r2-paper-13/paper --work .local/santuario-r3-paper-nuevo --dash-patch .local/deploy-santuario-01-12-r3/subir --dash-source .local/santuario-r2-remoto-1796167717/MythicMobs
```

La prueba mantiene #pub astral.solo=0 y #pub astral.jefesduros=1. Observa el timer real de 240 ticks
de Momia del Santuario y Coloso de Minas, primero sin ByTrainx (dash viejo) y luego con el dueno
(salto nuevo). Aisla otros ataques en el banco para medir exclusivamente la embestida. Comprueba
tambien astral.solo.activo en los once jefes principales y la excepcion del Chaman del Bosque.
Forja: se congelan los enemigos para medir posiciones y se apartan tras cada muestra para
liberar puntos; se comprueba tambien que sin jugadores no consuma cola y reintente al volver.
Pendiente: prueba del dueno T5/T6 con su equipo real, revision visual en cliente, comparar YAML
privados y SHA remoto, subir R2/archivos, reiniciar coordinadamente y revisar consola.

- `build/santuario-dificultad/AstralEncuentros.jar`: SHA-256 `0ac00b021d26f2d6813f3c4239dc3ae63e56e028a5f46e490b5db099835234b1`
- `build/tamanos/AstralTamanos.jar`: SHA-256 `642fe9c10231ce9d6d862d82a56383d783e6392bf9e3fcac28c730da3b35658f`
- `build/santuario-dificultad/zz-AstralRPG-Encuentros.zip`: SHA-256 `c42f7c858c21c217fc64f9ebb1bf1a7af2442dc5399e20976e71f948a5601805`

## Volver atras

Con servidor apagado y copias vacias: restaurar los YAML desde el respaldo del parche y los scripts,
menus, modelo y JAR anteriores; retirar solo `zz-AstralRPG-Encuentros.zip` y `AstralEncuentros.jar`,
y restaurar el FINAL anterior en R2 con su SHA-1 anterior. Quitar tambien cualquier JAR pendiente
en plugins/update para que no se reinstale al iniciar. Reiniciar y revisar consola. No sustituir
mundos, regiones ni usar Worlds > Upload en world. No borrar variables de Skript ni inventarios.

Aviso preparado para Discord al quedar en vivo (sin publicar todavia):
"Corregimos los tamanos y ayudantes del Santuario, la colision de los ataques a distancia,
el agarre del baston de Trainx y el ritmo de aparicion en la Forja. Los cofres muestran
el minimo real de plata." No anunciar el balance oculto hasta que se abra con autorizacion.
