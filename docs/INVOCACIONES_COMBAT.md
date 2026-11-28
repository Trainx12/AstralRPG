# Invocaciones y requisitos de Combat — 28/11/2026

Pedido aprobado por el dueno: T1 y T2 mantienen los requisitos existentes de cada
objeto; tabla final T3..T10: Combat 22, 28, 34, 40, 47, 54, 61 y 70.
Hechiceria y Arqueria mantienen sus niveles. Incluye especiales que piden Combat,
sets y recetas de mesa/Forja. Los libros del Invocador siguen pidiendo Hechiceria.

`items.py` centraliza la progresion y `build.py` completa las excepciones de los
especiales. ITEM_VERSION 32 activa la migracion habitual del equipo existente;
los materiales conservan sus versiones individuales. `combat_migration.py` fusiona
solo version y requisitos, conservando gemas/PDC, atributos propios, encantamientos,
desgaste y nombres. El runtime corrige solo la linea de Combat de la ficha existente.
`skill_tiers.py` genera el
mismo limite de tiers para AstralProgression 1.6.6.

## Combate de las invocaciones

La prueba anterior usaba husks. Al repetirla con zombis comunes, la invocacion
perdia el objetivo y no recibia golpes. AstralClases 1.3.0 usa un golem creado
por jugador como cuerpo invisible para el modelo de esqueleto existente. El
golpe sigue controlado por el plugin, con los mismos valores, recarga y eventos
de dano; no usa el golpe aleatorio del golem.

El objetivo de combate se conserva fuera del selector vanilla (que descarta
ciertas especies, por ejemplo los creepers para un golem). Se comprueba linea
de vision y se respetan los eventos cancelados de objetivo y dano. Un objetivo
temporal de Paper permite que los enemigos con selector exclusivo de jugadores
contraataquen a la invocacion; se retira al desaparecer esta o apagar el plugin.
Los esqueletos de cuerpo a cuerpo reciben el atributo de ataque que falta en su
entidad base; los arqueros conservan sus proyectiles. La vida/dano de la invocacion
se sincronizan tambien con el registro de Mythic para evitar restablecimientos.
Se mantienen la proteccion de jugadores/mascotas y las reglas de jefes.

## Entrega y conservacion

Los archivos locales anteriores de otras tareas no se reemplazan. La generacion
se hizo en `.local/invocaciones-combat-28/`, leyendo los mapas solo para calcular
las salas; ningun mundo forma parte de la entrega.

`deploy_combat_28_11.py` compara dos generaciones iguales salvo esta tarea y
reconcilia el delta con el datapack descargado del servidor. Conserva los cambios
remotos divergentes (por ejemplo libros y varita), omite catalogo aun no instalado
y mantiene 5831 entradas ajenas byte por byte. El manifiesto guarda hashes.

`build/combat-28-11/Combat-actualizacion.zip` contiene solo las entradas propias
regeneradas: **no es un datapack independiente ni debe subirse directamente**.
La entrega completa conservadora queda en `.local/invocaciones-combat-28/instalar`.
AstralDecor conserva sus clases y recursos instalados, cambiando solo los
requisitos de mesa; AstralProgression conserva los recursos instalados.

Instalar juntos, en el servidor activo Empower:

| Archivo | Destino |
|---|---|
| AstralClases.jar | plugins/update/AstralClases.jar |
| AstralProgression.jar | plugins/update/AstralProgression.jar |
| AstralDecor.jar | plugins/update/AstralDecor.jar |
| AstralNudillos.jar | plugins/update/AstralNudillos.jar |
| astral_clases.yml | plugins/MythicMobs/mobs/astral_clases.yml |
| AstralRPG-Items.zip completo reconciliado | world/datapacks/AstralRPG-Items.zip |
| 247 menus de guia modificados | plugins/DeluxeMenus/gui_menus/ |

Requiere reinicio completo para cargar los cuatro JAR y el datapack juntos; no usar
PlugMan, recarga general ni reemplazar mundos. Conservar los originales como
respaldo. Los assets del resource pack no cambian.

## Verificacion

Combat: `python -m unittest test_combat_requisitos test_skill_tiers` desde `datapack-src`;
`ASTRAL_TEST_PACK` permite revisar el pack completo reconciliado. Tambien se
ejecutaron las pruebas de ficha y balance sobre la generacion aislada.

Combate real: `tools/probar_invocacion_paper.py --java <bin-JDK25> --pack <pack-completo>
--progression <AstralProgression.jar>`; usa Paper, MythicMobs, BetterModel, AuraSkills
y GriefPrevention. La matriz comprueba survival y creativo, world y bosque,
zombi, esqueleto, arana, creeper, enderman, Guardian, Mapache y Arquero con sus
definiciones y modelos reales. Ningun plugin de prueba se instala en remoto.
La matriz de IA da vida adicional a ambos bandos solo durante el ensayo, para
no confundir una muerte temprana con falta de objetivo. La vida real T1 (220),
su golpe (167), resistencia, recarga y duracion se comprueban por separado.
Tambien comprueba Nudillos T3 en Combat 21/22 y la migracion real de una espada
con nombre, desgaste, encantamiento, modificador y PDC de gema propios.

La prueba visual del dueno y la comprobacion del arranque remoto se registran
por separado del ensayo local. Avisar en Discord cuando el cambio quede activo.

Resultado local final: 120 comprobaciones Paper sin fallos, incluidas ambas
direcciones de dano por eventos no cancelados y victima exacta. 16 pruebas
unitarias aprobadas. La matriz fija los tiers de prueba y protege al jugador
simulado para aislar el combate entre criaturas.

## Despliegue verificado: 28/11/2026

Instalado en Empower mediante `invocaciones-combat-final.zip` (253 archivos),
SHA256 `005260f38f8a746e500f8f0496f986244e964da186c30641baec14792ba8ee01`.
Se extrajeron unicamente plugins, menus, YAML de clases y el datapack de items;
ningun mundo completo se reemplazo. El paquete anterior Combat 80 quedo renombrado
como `.zip.no-usar`.

Reinicio realizado sin jugadores conectados. El arranque termino a las 17:52:52
de Argentina: `Done (258.175s)`. Consola y log confirmaron AstralClases 1.3.0,
AstralProgression 1.6.6, AstralNudillos 1.1.0 y AstralDecor 1.24.10 habilitados.
El registro no contiene errores de habilitacion ni de carga de funciones del
datapack. El servidor quedo online. Los originales y la evidencia permanecen
locales, fuera del repositorio publico.

Pendientes: prueba visual del dueno dentro del servidor y anuncio en Discord
cuando el dueno autorice su envio. Las 120 comprobaciones de combate corresponden
al servidor Paper local de ensayo, no a una sesion de juego en produccion.
