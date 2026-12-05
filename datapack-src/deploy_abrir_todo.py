"""Entrega de apertura autorizada el 05/12. No conecta al servidor ni a Discord.

Regenera solamente la tarjeta del Bazar y este manifiesto, sin ejecutar menus.main
ni tocar salidas compartidas que contienen trabajo previo.
"""
from pathlib import Path
import hashlib

ROOT = Path(__file__).resolve().parents[1]


def ref(file, needle):
    path = ROOT / 'datapack-src' / file
    lines = path.read_text(encoding='utf-8').splitlines()
    line = next(i for i, text in enumerate(lines, 1) if needle in text)
    return f'[`{file}:{line}`](../../datapack-src/{file}#L{line})'


# funcion, estado LOCAL antes de esta tanda, consola (sin /), fuente, ancla, aviso.
ROWS = [
    ('Mazmorras renacidas (+5 tiers)', 'Privado por defecto; exige al menos un renacimiento', 'renmaz publico si', 'renacer_mazmorras.py', "'                set {renmaz.publico} to true'", 'Los grupos con un renacido pueden jugar mazmorras cinco tiers mas altas: Bosque T6 hasta Forja T10.'),
    ('XP y Defensa por nivel', 'Config privada por defecto', 'defensaxp publico si', 'runtime/AstralDefensaXP.java', 'getConfig().set("publico", publico)', 'Los golpes fuertes dan mas XP de Defensa y sus niveles aportan Defensa.'),
    ('Resumen de mazmorras / Estadisticas', 'Config privada por defecto', 'mazstats publico si', 'runtime/AstralEstadisticas.java', 'if (sub.equals("publico"))', 'Al ganar una mazmorra podes ver tu dano, bajas, caidas y curacion.'),
    ('Comandos en mayusculas', 'Config privada por defecto', 'minusculas publico si', 'runtime/AstralMinusculas.java', 'case "publico"', 'Tambien podes escribir los nombres de los comandos en mayusculas.'),
    ('Curacion fuera de pelea', 'Variable privada por defecto', 'regenfuera publico', 'regen_fuera_pelea.py', 'command /regenfuera', 'Tras veinte segundos sin recibir dano recuperas un 4% de vida por segundo sin gastar comida.'),
    ('Temple proporcional', 'Variable privada por defecto', 'temple publico', 'encantamientos_balance.py', 'command /temple', 'Temple aumenta el dano segun la vida que te falta.'),
    ('Trueno proporcional', 'Variable privada por defecto', 'rayo publico', 'encantamientos_balance.py', 'command /rayo', 'Trueno vuelve a funcionar con un golpe proporcional al arma.'),
    ('Requisito de Santuario T6+', 'Solo el dueno por defecto', 'scoreboard players set #pub astral.reqsant 1', 'build.py', 'execute unless score #pub astral.reqsant matches 1 unless entity @s', 'Para forjar equipo T6 o superior tenes que vencer el Santuario.'),
    ('Jefes duros', 'Variable y scoreboard privados', 'jefesduros publico', 'gameplay.py', 'command /jefesduros', 'Los jefes activan sus ataques y fases de combate nuevas.'),
    ('Santuario: balance solo/duo y encuentros', 'Solo copias con ByTrainx por defecto', 'scoreboard players set #pub astral.solo 1', 'runtime/AstralEncuentros.java', 'getObjective("astral.solo")', 'El Santuario ajusta el combate para grupos pequenos.'),
    ('Stellarity: equipo y tiers', 'Config privada por defecto', 'stellarity publico si', 'runtime/AstralStellarity.java', 'args[0].equalsIgnoreCase("publico")', 'El equipo de Stellarity usa los tiers de Astral.'),
    ('Stellarity: spawners y bovedas', 'Config privada por defecto', 'stellarity spawners si', 'runtime/AstralStellarity.java', 'args[0].equalsIgnoreCase("spawners")', 'Los spawners y las bovedas compatibles dan premios Astral.'),
    ('Stellarity y Trial Chambers: cofres', 'Config privada por defecto', 'stellarity cofres si', 'runtime/AstralStellarity.java', 'args[0].equalsIgnoreCase("cofres")', 'Los cofres compatibles de Stellarity y Trial Chambers tienen premios Astral.'),
    ('Jefes externos (Incendium/Stellarity)', 'Solo cerca del dueno por defecto', 'scoreboard players set #pub astral.jext 1', 'build.py', 'fn("jext/publico"', 'Los jefes de Incendium y Stellarity se adaptan a los tiers Astral.'),
    ('Wither y Warden', 'Solo cerca del dueno por defecto', 'scoreboard players set #pub astral.jvan 1', 'build.py', 'fn("jvan/publico"', 'Wither y Warden usan dificultad por tier.'),
    ('Evento ancestral', 'Variable privada por defecto', 'ancestral publico', 'ancestral_evento.py', 'command /ancestral', 'Los jefes ancestrales pueden aparecer cerca de cualquier jugador del Survival.'),
    ('Bazar: acceso al plugin', 'publico=false o permiso individual', 'lp group default permission set astral.bazar.usar true', 'runtime/AstralBazar.java', 'boolean allowed(Player p)', 'El Bazar permite comprar y vender materiales entre jugadores mediante ordenes.'),
    ('Nucleo de Venta Automatica', 'Uso privado; receta de Forja ya registrada (367)', 'autoventa publico', 'minas.sk', 'command /autoventa', 'El Nucleo de Venta Automatica vende minerales cuando se llena tu inventario en las Minas Astrales; requiere Mineria 100.'),
    ('Renacer de Minas', 'Variable privada por defecto', 'minasrenacer publico', 'minas.sk', 'command /minasrenacer', 'Renacer de Minas esta disponible al completar su progresion.'),
    ('Salida del pozo /subir', 'Variable privada por defecto', 'minassubir publico', 'minas.sk', 'command /minassubir', 'Podes volver a la plataforma de tu mina con /subir.'),
    ('Recorte de economia de Minas', 'Variable privada por defecto', 'minasrecorte publico', 'minas.sk', 'command /minasrecorte', 'Las Minas Astrales aplican la economia y los costos de desbloqueo actualizados.'),
    ('Limpieza de objetos al entrar a Minas', 'Variable privada por defecto', 'minaslimpiar publico', 'minas.sk', 'command /minaslimpiar', 'Las minas limpian los objetos del piso al entrar.'),
    ('Inventario lleno en Minas', 'Variable privada por defecto', 'invlleno publico', 'minas.sk', 'command /invlleno', 'Recibis un aviso cuando se llena tu inventario en las minas.'),
    ('Proteccion como Defensa', 'Scoreboard privado por defecto', 'scoreboard players set #pub astral.protdef 1', 'build.py', 'fn("protdef/publico"', 'Proteccion aporta Defensa acorde al equipo Astral.'),
    ('Armadura vanilla como Defensa', 'Scoreboard privado por defecto', 'scoreboard players set #pub astral.vandef 1', 'build.py', 'fn("vandef/publico"', 'La armadura vanilla tambien aporta Defensa Astral.'),
    ('Filo porcentual', 'Scoreboard privado por defecto', 'scoreboard players set #pub astral.filo 1', 'build.py', 'fn("filo/publico"', 'Filo mejora el dano en porcentaje.'),
    ('Encantamientos del Libro del Invocador', 'Config privada por defecto', 'astralmesa libro publico', 'runtime/AstralMesa.java', 'getConfig().set("libro-invocador.publico"', 'El Libro del Invocador puede recibir sus encantamientos compatibles en la mesa.'),
    ('Arreglo de objetos fantasma en el cursor', 'Config privada por defecto', 'astralmesa cursor publico', 'runtime/AstralMesa.java', 'getConfig().set("cursor.publico"', 'Se corrige el objeto que quedaba dibujado en el cursor despues de soltarlo.'),
    ('Precios de subastas en objetos', 'Config privada por defecto', 'astralmesa precios publico', 'runtime/AstralMesa.java', 'getConfig().set("precio-subasta.publico"', 'Los objetos compatibles muestran referencias de precios de subastas.'),
    ('Encantamientos magicos', 'Config privada por defecto', 'encmagia publico', 'runtime/AstralMesaMagia.java', 'plugin.getConfig().set("encmagia.publico"', 'Los bastones y libros compatibles pueden aprovechar los encantamientos magicos.'),
    ('Mejoras del Herrero para taladros', 'Scoreboard privado por defecto', 'scoreboard players set #pub astral.mejtal 1', 'services.py', 'if score #pub astral.mejtal matches 1', 'Podes mejorar tus taladros en el Herrero.'),
    ('Mochila de Ender: guardar mochilas normales', 'Scoreboard privado por defecto', 'scoreboard players set #pub astral.mochender 1', 'runtime/AstralDecor.java', 'getObjective("astral.mochender")', 'La mochila de Ender admite mochilas normales; nunca otra mochila de Ender.'),
    ('Forjar todo desde la Guia', 'Boton ya publico; ejecucion privada por scoreboard', 'scoreboard players set #pub astral.forjatodo 1', 'build.py', 'execute if score #ft astral.tmp matches 1 unless score #pub astral.forjatodo', 'Desde la Guia podes forjar una unidad o todas las que alcancen sin cerrar la ventana.'),
    ('Premios, alas y combinacion con pechera de la Nave', 'Uso y botin privados; receta de alas 368 ya registrada', 'navepremios publico', 'navepremios.py', 'command /navepremios', 'Ganar la Nave otorga Nucleos del Vacio para fabricar alas y el Nucleo de Venta; las alas se pueden combinar con pechera.'),
    ('Nave del Vacio: entrada', 'estado.yml cerrada por defecto', 'nave abrir', 'runtime/AstralNave.java', 'abierta = a[0].equals("abrir")', 'La Nave del Vacio esta disponible desde Portales, pagina dos.'),
    ('Mascota al reconectar', 'Variable privada por defecto', 'mascotavuelve publico', 'mobs/mascotas.py', "'command /mascotavuelve", 'Tu mascota activa vuelve al reconectarte.'),
    ('Avisos de caida en mazmorras', 'Variable privada por defecto', 'avisocaida publico', 'mazmorras_puntaje.py', "'command /avisocaida", 'Tu grupo recibe un aviso cuando caes en una mazmorra.'),
    ('Vida al salir y volver', 'Variable privada por defecto', 'vidasalida publico', 'llegada_survival.py', 'command /vidasalida', 'Tu vida se conserva al salir y volver al Survival.'),
    ('Minijefes / copias del Invocador', 'Scoreboard; overlay historico puede haberlo abierto ya', 'scoreboard players set #pub astral.mini 1', 'mobs/mythic.py', 'if score #pub astral.mini matches 1', 'Las criaturas compatibles pueden activar sus variantes mini.'),
    ('Plata por mobs de mazmorra', 'Permiso optativo', 'lp group default permission set astral.eco.mazmorras true', 'economia.py', "MAZMORRA_PLATA_PERMISO =", 'Los mobs de mazmorra aplican el pago actualizado segun su tier.'),
    ('XP por enfrentar tiers superiores', 'Permiso optativo; default false', 'lp group default permission set astral.xp.tierbonus true', 'runtime/AstralProgression.java', 'tier-bonus-permission', 'Enfrentar tiers superiores activa el bonus de experiencia correspondiente.'),
    ('Reparto de XP y plata con party', 'Permiso optativo; default false', 'lp group default permission set astral.xp.partysplit true', 'runtime/AstralProgression.java', 'party-split-permission', 'Los grupos aplican el reparto de experiencia y plata en los mundos compatibles.'),
    ('Limite de pagos hacia minas menores', 'Variable privada por defecto', 'astralpago publico', 'economia.py', 'command /astralpago', 'Los pagos hacia jugadores con minas menores respetan el limite de progresion.'),
    ('Encantamientos nuevos de combate', 'Ya publico por defecto; -1 lo apaga', 'scoreboard players set #pub astral.encnuevos 1', 'encnuevos.py', 'run scoreboard players set #pub astral.encnuevos 1', 'Los encantamientos nuevos compatibles quedan habilitados para todos.'),
    ('Gomera', 'Ya publica por defecto', 'gomera publico si', 'runtime/AstralGomera.java', 'getConfig().set("publico"', 'La Gomera del Refugio esta habilitada para todos.'),
    ('Inmunidad de jefes a estados', 'Ya publica por defecto', 'jefesinmunes publico si', 'runtime/AstralJefesInmunes.java', 'case "publico"', 'Los jefes conservan su inmunidad a veneno, fuego, congelamiento y estados negativos.'),
]


def generate():
    import menus
    menu = ROOT / 'build/menus/DeluxeMenus/gui_menus/bazar.yml'
    menu.write_text(menus.bazar_menu(), encoding='utf-8', newline='\n')
    digest = hashlib.sha256(menu.read_bytes()).hexdigest()
    lines = ['# Abrir todo — 05/12/2026', '',
        'Generado con `python datapack-src/deploy_abrir_todo.py`. Apertura autorizada por el dueno sin prueba previa en /sala para esta tanda. **Preparado localmente; no instalado ni anunciado.**', '',
        'El servidor principal documentado es Empower (Paper 26.1.2 / Java 25); Aternos es copia. Claude debe confirmar el destino y las versiones instaladas desde su navegador. No se uso navegador, API remota ni webhook.', '',
        '## Alcance y comprobacion previa', '',
        'Inventario revisado en generadores Python, runtime Java, Skript fuente/generado, YAML de build, docs y entregas historicas. "Estado hoy" significa estado local/valor inicial del codigo, **no lectura del servidor**. No hay export actual de LuckPerms: falta comprobar permisos efectivos individuales, grupos, contextos y negaciones. No se puede certificar un inventario del estado remoto sin esa lectura.', '',
        'Antes de ejecutar el bloque: revisar `plugins`, `version`, `datapack list enabled`, `scoreboard objectives list`, `lp user ByTrainx permission info` y `lp group default permission info`. Confirmar que estan los componentes que implementan cada comando; si falta uno, detener esa fila y usar su entrega vigente, sin instalar paquetes historicos por fecha ni sobrescribir trabajos ajenos.', '',
        'Los interruptores no eliminan requisitos de nivel, materiales, progresion, propiedad de mascotas/monturas, enfriamientos ni restricciones de mundo. No conceder wildcards, OP ni permisos de administrador. `astral.solo` es el objetivo scoreboard de encuentros; no hay un permiso LuckPerms homonimo que abra este codigo.', '',
        '## Inventario de interruptores', '',
        'Todos los comandos se ejecutan **en consola, sin /**. No necesitan reinicio si ya esta instalada la implementacion correspondiente. Las variables Skript son persistentes; los comandos Java guardan config/estado; los scoreboards se guardan con el servidor.', '',
        '| Funcion | Estado hoy (local) | Como se abre / evidencia | Reinicio | Linea para Discord |',
        '|---|---|---|---|---|']
    for name, state, cmd, file, needle, notice in ROWS:
        lines.append(f'| {name} | {state} | `{cmd}` — {ref(file, needle)} | No | {notice} |')
    lines += ['', '## Funciones ya abiertas y cierres historicos', '',
        '| Funcion | Estado y evidencia actual | Accion / reinicio | Linea para Discord |',
        '|---|---|---|---|',
        f'| Guia: Stellarity, Comida y Crafteos | `PRIVATE_SECTIONS = set()`; las paginas no agregan requisitos: {ref("guia_ampliacion.py", "PRIVATE_SECTIONS = set()")} y {ref("guia_ampliacion.py", "out[name] =")} | Ninguna si ya tiene los menus actuales; no usar la copia privada antigua de build/guia-stellarity | Consulta Comida, Crafteos y Stellarity en la Guia. |',
        f'| Guia: Gemas, Novedades, T6–10, Mochilas y alas | `PUBLICO=True`, `NAVE_PRIVADA=False`, `ENDER_PUBLICO=True`: {ref("guia_nuevo.py", "PUBLICO = True")}, {ref("guia_nuevo.py", "NAVE_PRIVADA = False")}, {ref("guia_cofre.py", "ENDER_PUBLICO = True")} | Ninguna; verificar menus remotos frente a build/menus/DeluxeMenus/gui_menus | La Guia incluye Gemas, Novedades, materiales T6 a T10 y Mochilas. |',
        f'| Ayudantes del Santuario / santuarioadds | Ya publicos; comando informativo, sin interruptor: {ref("mobs/santuario_invocaciones.py", "command /santuarioadds")} | Ninguna. El balance nuevo usa astral.solo, fila separada | Los ayudantes del Santuario funcionan en todas las copias. |',
        f'| Nombrar monturas y seguir/quedarse | `enabled(Player p)` acepta cualquier jugador: {ref("runtime/AstralMounts.java", "private boolean enabled(Player p)")} | Ninguna si el JAR actual esta instalado; build/deploy/monturas-26-11.md describe un cierre antiguo | Podes nombrar tu montura y alternar entre seguirte o quedarse. |',
        f'| Gemas / Reforja | Entrada publica: {ref("gemas.py", "command /astralreforja")}; dar gemas es admin | Ninguna; no abrir astralgema dar a jugadores | Las gemas y la Reforja estan disponibles con sus requisitos normales. |',
        f'| Recetas Nucleo de Venta y Alas | Ya agregadas al final de RECIPES: {ref("build.py", "RECIPES += [_RECETA_AUTOVENTA, _RECETA_ALAS]")} | No activar ASTRAL_SIN_RECETAS_NUEVAS; receta-desactivada.json es una reserva historica, no un interruptor de runtime | La Guia muestra las recetas del Nucleo de Venta y de las Alas del Vacio. |',
        f'| Tarjeta Bazar del Refugio | Antes privada en menus.py; ahora BAZAR_PUBLICO=True: {ref("menus.py", "BAZAR_PUBLICO = True")} | Subir el unico YAML de esta tarea y `dm reload`; sin reinicio. Abrir tambien permiso del plugin | El Bazar aparece para todos en el menu del Refugio. |', '',
        'No copiar `build/guia-stellarity/gui_menus/` sobre la Guia actual: esa entrega antigua todavia exige nombre ByTrainx y astral.guia.ampliacion. Dar ese permiso a default **no elimina** un filtro por nombre. Las notas de Guia nueva, mochila Ender, monturas, premios de Nave y recetas reservadas describen versiones anteriores; prevalece el codigo citado. Si el servidor conserva esas versiones viejas, su actualizacion es un pendiente de despliegue previo, no se afirma que esten instaladas.', '',
        '## Excluidos expresamente', '',
        '- Titulo Dueño y sus UUID; /modo admin, /sala, reiniciopendiente, edicion de mundos, dar objetos, moldes/resets de minas, gestion de visitas del mercader, diagnosticos y herramientas de staff.',
        '- Permisos de posesion/recompensa (mascotas, cosmeticos, titulos ganados, descubrimientos y victorias), bypass de requisitos, anticheat y protecciones. Abrir funciones no regala sus premios ni salta el Santuario.',
        '- Arte/modelos/mapas privados o de terceros. No cambia el pack ni R2. No subir mundos ni usar Worlds > Upload en world.', '',
        '## Archivo de ESTA tarea para instalar', '',
        '| Local exacto | Destino relativo al servidor | Recarga | Apagar / reiniciar |',
        '|---|---|---|---|',
        '| `build/menus/DeluxeMenus/gui_menus/bazar.yml` | `plugins/DeluxeMenus/gui_menus/bazar.yml` | `dm reload` | No / No |', '',
        f'SHA-256 del YAML: `{digest}`. Ya esta registrado el menu bazar; no reemplazar config.yml de DeluxeMenus. No hay JAR, datapack ni resource pack nuevo en esta tarea. No subir los otros archivos modificados del arbol como parte de esta entrega.', '',
        '## Condiciones de version antes de abrir', '',
        'La apertura depende de las versiones locales actuales, no de un nombre de archivo solamente. En particular: renmaz necesita el conjunto de build/deploy/renacer-mazmorras.md (Skript, datapack/complemento, Progression, party y mobs compatibles); DefensaXP su complemento posterior a Stellarity-Compat; Santuario los encuentros de la ronda 3. Verificar carga y orden de los complementos con datapack list enabled. Si hay que instalar un JAR o cambiar datapacks, coordinar apagado/reinicio y seguir la entrega especifica; no usar /reload global ni reiniciar por esta apertura de interruptores.', '',
        '**Precondicion para T6–T10:** comprobar `settings.attribute.maxHealth.max` en spigot.yml: `1.0E15` recomendado en build/deploy/renacer-mazmorras.md. El jefe Forja T10 solo llega a 31.250.000.000; el tope viejo de 1.000.000.000 no alcanza. Si esta bajo, ajustar solo ese campo y esperar el reinicio coordinado antes de abrir renmaz. En Aternos, si no se admiten los JAR propios necesarios, esa parte queda bloqueada; no eludir restricciones.', '',
        'Las fuentes gameplay.py, minas.py, bazar.py y AstralBazar.java tienen trabajo previo local; no se modificaron ni se publican en esta tanda. La evidencia refleja ese estado local. Claude debe comparar las ramas de comandos con la version remota antes de ejecutarlas. El Bazar se abre con el permiso de uso de default, sin reescribir config privada ni tocar journal/ordenes/saldos; una pausa por transacciones pendientes se resuelve mediante la administracion existente, sin forzarla.', '',
        '## Bloque de consola, en orden', '',
        'Ejecutar una linea por vez, comprobar la respuesta y detener ante comando/objetivo inexistente o errores. Subir primero el YAML indicado. No ejecutar un bloque que dependa de componentes aun no instalados.', '',
        '```text', 'dm reload']
    lines += [r[2] for r in ROWS]
    lines += ['```', '', '### Comprobacion posterior de Claude', '',
        'Comprobar `renmaz ver` y `scoreboard players get #publico astral.renmaz` (debe ser 1). No usar solo scoreboard para renmaz: el on load refleja la variable y lo reescribiria. El comando renmaz abre grupos con un renacido, no convierte a todos en renacidos; +5 una sola vez, con tope T10. Probar un grupo sin ByTrainx.', '',
        'Para reqsant se usa el scoreboard directo de la tabla, evitando depender del contexto del comando instalado. Para jefesduros se usa su comando porque debe escribir variable y scoreboard juntos (el comportamiento de armas consulta la variable). santuarioadds no necesita publico: ya funciona para todos. Los encuentros existentes pueden conservar sus marcas hasta vaciar/iniciar otra copia.', '',
        'Revisar respuestas de defensaxp, mazstats, minusculas, stellarity, astralmesa, encmagia y los errores de Skript; comprobar las marcas #pub y los permisos efectivos de un jugador comun (incluidos contextos/negaciones individuales). Con ese jugador: abrir tarjeta Bazar, resumen de mazmorra, Guia y Herrero; validar cobros, progresion y uso de items. Verificar consola sin errores tras recarga y despues de la primera pelea. El Bazar puede seguir pausado por un problema operativo: no quitar esa pausa sin resolver su causa.', '',
        '## Discord — preparado, NO ejecutado', '',
        'Publicar solo despues de verificar que cada funcion anunciada quedo en vivo. Si una fila queda pendiente por version/acceso, retirar esa linea del anuncio hasta completarla. Las lineas de las tablas son el texto simple para jugadores; los comandos siguientes incluyen todas en mensajes de menos de 2000 caracteres, sin comandos de administrador.', '', '```sh']
    notices = [r[5] for r in ROWS] + [
        'La Guia incluye Comida, Crafteos, Stellarity, Gemas, Novedades, materiales T6 a T10 y Mochilas.',
        'El Bazar aparece para todos en el menu del Refugio.',
        'Los ayudantes del Santuario, las gemas y las opciones de tus monturas estan disponibles con sus requisitos normales.']
    chunks, chunk = [], []
    for notice in notices:
        if sum(len(s) + 3 for s in chunk + [notice]) > 1800:
            chunks.append(chunk)
            chunk = []
        chunk.append(notice)
    if chunk:
        chunks.append(chunk)
    for n, chunk in enumerate(chunks, 1):
        title = f'Abrimos las funciones de AstralRPG ({n}/{len(chunks)})'
        assert len(f'**{title}**\n' + '\n'.join(f'• {s}' for s in chunk)) <= 2000
        lines.append('python tools/discord_novedades.py --yes ' + ' '.join('"' + s + '"' for s in [title, *chunk]))
    lines += ['```', '',
        '## Verificacion local de esta entrega', '',
        '- `python -m unittest discover -s datapack-src -p test_bazar_tarjeta.py -v`: 4 pruebas aprobadas (visibilidad publica/privada, slots, comandos y arte).',
        '- `python -m unittest discover -s datapack-src -p test_renacer_mazmorras.py -v`: 10 pruebas aprobadas (renacimientos repetidos, tiers, copias, premios y conservacion de arte/PvP).',
        '- YAML regenerado igual al generador; ocho casillas del Bazar sin filtro de permiso ni tarjeta de reemplazo. Referencias de archivo/linea comprobadas; comandos Discord simulados sin --yes y dentro de 2000 caracteres. Generacion repetida con SHA-256 identicos.',
        '- Comparacion de hashes con el estado inicial: ningun archivo previo ajeno modificado. No se ejecutaron pruebas remotas ni se acredita apertura en vivo.', '',
        'Pendiente: acceso al servidor, contraste de versiones/permisos, subida del YAML, ejecucion de interruptores, revision de consola y pruebas con jugador comun. Discord pendiente de esas verificaciones. GitHub no despliega al servidor.', '']
    target = ROOT / 'build/deploy/abrir-todo-05-12.md'
    target.write_text('\n'.join(lines), encoding='utf-8', newline='\n')
    print(f'{len(ROWS)} interruptores; {menu.relative_to(ROOT)}; {target.relative_to(ROOT)}')


if __name__ == '__main__':
    generate()
