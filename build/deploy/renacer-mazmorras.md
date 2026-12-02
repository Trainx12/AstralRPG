# Mazmorras renacidas — 02/12/2026

Implementacion local. **No subido ni instalado.** Claude continua por navegador.
Servidor principal documentado: Empower; Aternos es copia. Confirmar el destino real.
No usar APIs privadas, no sustituir mundos ni Worlds > Upload en world.

## Comportamiento

Primera entrada con un renacido: +5 tiers una sola vez por copia. N2/N3 no agregan mas.
Por defecto solo si esta ByTrainx renacido. `/renmaz publico si` abre a grupos con cualquier
renacido; `/renmaz publico no` vuelve al modo privado. `/renmaz ver` muestra todas las copias.
Entrada tardia activa la copia para apariciones nuevas. Copia vacia: marca 0.
Santuario y Nave T10 conservan vida x1,5; Fosa T8. Infinita: elegido +5, excedente sobre10
son niveles de X+ (+25% vida y dano cada uno). VIII -> X con tres niveles (+75%).
Reloj 20/10 min sin cambios; ranking guarda arranque real13 en ese ejemplo.
No se cambian Oceano abierto, Cavernas, Vacio, Survival, minas, arenas ni minijuegos.

Jefes fijos: modificador de vida `astral:renmaz`, separado de `astral:renac` y del tamano.
El tier se captura al aparecer; oleadas y ayudantes vanilla pasan por mob/roll.
XP y dano de jefes usan ese tier; los bonus previos de renacimiento siguen intactos.
AstralEncuentros1.0.1 lee la marca para comparar el equipo del jugador contra el tier real
en su balance de grupo (antes tomaba T1–T5 incluso en una copia renacida).
Resumen de estadisticas no tenia tier fijo: sigue contando dano real, mobs, caidas y curacion.
Cofre guarda tier al ganar, aunque se vacie la copia antes de cobrar; materiales altos,
ruleta segun tier y equipo +1 con tope10. Fragmentos y llaves sin cambio.
Extension tecnica de economia T6–T10: plata de jefe, oleada legacy y mult de ruleta x2 por tier;
oleadas nuevas siguen la mitad de Survival. Santuario conserva x1,5 de ruleta y sus ecos
crecen proporcionalmente al pago de jefe. Extras del pool conservan la tabla de T5.

## Instalacion en el proximo reinicio programado

1. Descargar cada destino vigente a `.local/renacer-mazmorras/antes/`, con su ruta completa.
   Conservar tambien spigot.yml, lista/orden de datapacks, version del JAR y variables.csv de Skript.
2. Verificar JAR instalado 1.7.0 como base y que no exista otra copia activa en update.
   Comparar los Skripts vigentes con las fuentes: esta entrega incluye los cambios previos de
   renacimiento de economia/gameplay/Progression autorizados expresamente en el plan.
   No incluye ni publica Bazar/minas. No reemplazar configs completas de plugins.
3. Verificar `settings.attribute.maxHealth.max` de spigot.yml: **1.0E15** recomendado para T10
   y los factores de grupo/renacimiento. El jefe Forja T10 solo ya llega a 31.250.000.000;
   el viejo minimo1e9 NO alcanza. Cambiar solo ese campo si esta mas bajo; requiere reinicio.
4. Menus: descargar sus10 YAML actuales a `.local/renacer-mazmorras/antes/gui_menus/`.
   Ejecutar `python datapack-src/deploy_renacer_mazmorras.py --menus-remotos .local/renacer-mazmorras/antes/gui_menus`.
   Subir los YAML de `.local/renacer-mazmorras/menus-subir/` y usar su manifest privado:
   conserva el arte/modelos y comandos remotos, modifica solo lore y variantes por tier.
   Los YAML publicos de la tabla son la referencia generada, no reemplazar arte privado con ellos.
   Gameplay tambien tenia PvP Survival previo sin publicar, ajeno a esta tarea: queda local sin
   publicarse. Su salida de la tabla existe en este workspace, pero para instalar conservar
   el script remoto: agregar `--gameplay-remoto .local/renacer-mazmorras/antes/astral_gameplay.sk`
   al comando anterior. Genera `.local/renacer-mazmorras/astral_gameplay.sk` reemplazando SOLO
   las tres funciones de dano con `build/renacer-mazmorras/gameplay-functions.json`.
   El manifest privado resultante da los SHA exactos finales. No subir el gameplay completo
   del repo sobre un remoto distinto sin este paso. El commit incluye solo los hunks nuevos
   de gameplay.py y su Skript; el PvP previo queda sin publicar en ambos archivos locales.
5. Subir el complemento de datapack y los5 Skripts juntos para el proximo arranque.
   No subir el ZIP principal: tenia trabajo previo ajeno. El complemento contiene solo mob/roll,
   con la base de lag vigente; comprobar que cargue DESPUES de los overrides zz/zzzz existentes.
   Comparar el mob/roll instalado con esta base antes de sustituir su prioridad.
6. Ambos JAR a plugins/update para que Paper reemplace sus versiones al arrancar.
   **No ejecutar skript reload, mm reload, reload ni reiniciopendiente. No reiniciar ahora.**
   Requiere reinicio completo. El plan apunta al 03/12 a las 05:00 AR: confirmar horario real
   de la tarea del panel (hay notas historicas con otro horario).
7. Tras el arranque: revisar consola, Progression1.8.0, Encuentros1.0.1, ausencia de errores de Skript y
   `datapack list enabled`. Si el complemento nuevo no esta habilitado o no es el ultimo,
   corregir su orden en el siguiente arranque antes de probar. Conservar un solo Skript de cada nombre.
   Comparar SHA256 de cada archivo descargado del servidor con el manifest que se subio.

Si Aternos no permite instalar este JAR, queda bloqueado alli; continuar con el servidor
principal autorizado desde el panel. No eludir restricciones. No hubo sesion remota en esta tarea.

| Archivo local | Destino | SHA256 local |
| --- | --- | --- |
| `build/renacer-mazmorras/zzzzzz-AstralRPG-RenacerMazmorras.zip` | `world/datapacks/zzzzzz-AstralRPG-RenacerMazmorras.zip` | `91338fecece6624791015b60188cbeac5d7cd300c805e39f42a8ab952473b84a` |
| `build/runtime/AstralProgression.jar` | `plugins/update/AstralProgression.jar` | `1a5d9a669bdfa5aba841913254649f71f95d2788521d0d055a8f153807a82fd3` |
| `build/santuario-dificultad/AstralEncuentros.jar` | `plugins/update/AstralEncuentros.jar` | `37bc31a43c661d7f2523c6176d3f5eb8fe6df4e9cac8fb952a4a2c692bdcd204` |
| `build/mazmorras/astral_mazmorras_copias.sk` | `plugins/Skript/scripts/astral_mazmorras_copias.sk` | `51821a063beb642abb6d271010c11a6aaa9c3b3f230dbc70ca13b478413270e2` |
| `build/mazmorras/astral_puntaje.sk` | `plugins/Skript/scripts/astral_puntaje.sk` | `5858e963bff41751d79af9949ccbbf762b8ef0b72df1bb98df228194d1ce9709` |
| `build/economia/Skript/scripts/astral_economia.sk` | `plugins/Skript/scripts/astral_economia.sk` | `8bdcfe44bef1ac3541361faac62c0cfe37e996d8d25228b9b66c513bc042f236` |
| `build/gameplay/astral_gameplay.sk` | `plugins/Skript/scripts/astral_gameplay.sk` | `5328c3e255aca982822b0df0958dd5e8c57a7cb415b4d385b8981d6939a6d7dd` |
| `build/infinita/astral_infinita.sk` | `plugins/Skript/scripts/astral_infinita.sk` | `1527c2025d72a8f8582f7c87c942d61a63e493e4fd8d677bf46adf7971a77e72` |
| `build/menus/DeluxeMenus/gui_menus/cofre_bosque.yml` | `plugins/DeluxeMenus/gui_menus/cofre_bosque.yml` | `954d9d472629a3a206ec7b6e4375d0e96c111e1209db79eb7ccbbd75ea869929` |
| `build/menus/DeluxeMenus/gui_menus/cofre_mina.yml` | `plugins/DeluxeMenus/gui_menus/cofre_mina.yml` | `306db7db90187b186fcc66197a63aed91dca3c19ac92bd23dd83008e08ad6912` |
| `build/menus/DeluxeMenus/gui_menus/cofre_tumba.yml` | `plugins/DeluxeMenus/gui_menus/cofre_tumba.yml` | `d44f697b9176cecf9c2cabbe65ee138797a782396cfc1fb521051193a6e03a03` |
| `build/menus/DeluxeMenus/gui_menus/cofre_cumbre.yml` | `plugins/DeluxeMenus/gui_menus/cofre_cumbre.yml` | `a08b33dfa953c9a77389eb0995e2cebc62216749bdc02941ef3b8e9b65a167f5` |
| `build/menus/DeluxeMenus/gui_menus/cofre_forja.yml` | `plugins/DeluxeMenus/gui_menus/cofre_forja.yml` | `f4f5b9e31a9e07850a7606eeda0ffbd7d71be4d2801e35106cc82a5dd60a4fa8` |
| `build/menus/DeluxeMenus/gui_menus/cofre_santuario.yml` | `plugins/DeluxeMenus/gui_menus/cofre_santuario.yml` | `db20a03e1871d87ee180836914b2ed1e222020d6d97f3f2771c1023b03f4ec34` |
| `build/menus/DeluxeMenus/gui_menus/cofre_nave.yml` | `plugins/DeluxeMenus/gui_menus/cofre_nave.yml` | `64617d8bcef28c14130fa7fbcdb5d191b36af97fe32a7a35f55aa07298f82e69` |
| `build/menus/DeluxeMenus/gui_menus/cofre_fosa.yml` | `plugins/DeluxeMenus/gui_menus/cofre_fosa.yml` | `dab4b98adad546c77d8dcabc4f8c63ed75f9f7a45929bd8f820c6fbdfd26b006` |
| `build/menus/DeluxeMenus/gui_menus/infinita_tier.yml` | `plugins/DeluxeMenus/gui_menus/infinita_tier.yml` | `ec811528aee67dd336107b7a8cb719cfa6fc6e4b4eb9e3a910e47eab7b138c16` |
| `build/menus/DeluxeMenus/gui_menus/infinita_tier_alto.yml` | `plugins/DeluxeMenus/gui_menus/infinita_tier_alto.yml` | `e78f680a62c70ba02a809a44bdf6a619abd523cefdb72956a4cdefbd64dcf0f8` |

## Prueba del dueno, todavia oculto

Anotar primero el renacimiento actual. `/renmaz prueba 1` cambia SOLO el contador real
de ByTrainx y su espejo `astral.renac`; equivale a prepararlo en ambos sitios. Un scoreboard
manual aislado no modifica la variable real que usa `astral_renac(p)`.
Entrar a Bosque: marca1, mobs [T6] (azar habitual +1/-1), vida de zombi T6=1.250.000 antes
de elites y modificadores; jefe vida/dano T6. Salir todos, esperar5s: marca0.
Repetir con `/renmaz prueba 0`: Bosque T1. Restaurar el N original con `/renmaz prueba N`.
Probar N2/N3: sigue +5; otro renacido sin ByTrainx no activa en privado.
Probar Santuario/Nave T10 x1,5, Fosa T8 y VIII en Infinita -> X+3; comprobar t0=13,
premios altos, cofre al salir, una entrada tardia y dos copias independientes.
No abrirlo hasta que el dueno termine la prueba en su circuito de admin.

## Verificaciones reproducibles

`python -m unittest discover -s datapack-src -p test_renacer_mazmorras.py`
y suites test_mazmorras*, test_economia, test_tanda5a, test_infinita y test_oleadas_tanda2.
`python tools/probar_renmaz_paper.py --java <java25.exe> --base .local/testsrv --work .local/renmaz-paper-NUEVO`.
El banco usa jugadores NMS simulados, no mapas privados ni cliente real. No certifica el combate visual remoto.
Resultados concretos de la ejecucion se informan en la entrega de Codex.
`verificacion-unitaria.json` y `verificacion-paper.json` guardan los resultados finales.
Las suites ampliadas antiguas tienen 69 fallos reproducidos de forma identica con las fuentes
de HEAD: 68 subcasos de la VM vieja de oleadas/tamanos y una comparacion de arte privado.
No se tocaron esos tests ni ese arte; no son una regresion introducida por esta tarea.

## Texto preparado para Discord (NO publicado)

Las mazmorras ahora se adaptan a los renacidos: si entra al menos uno en el grupo,
suben cinco tiers y mejoran sus recompensas. La dificultad extra se aplica una sola
vez, aunque tengas varios renacimientos. Tambien incluye Santuario, Nave, Fosa e Infinita.
