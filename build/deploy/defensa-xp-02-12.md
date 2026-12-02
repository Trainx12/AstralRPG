# Defensa proporcional y por nivel — 02/12/2026

Preparado para **Paper 26.1.2 / Java 25 / AuraSkills 2.4.0**. Sin desplegar.
Servidor principal documentado: Empower; Aternos queda como copia.

## Archivos exactos

| Local | Destino relativo a la raiz del servidor |
|---|---|
| `build/defensa-xp/AstralDefensaXP.jar` | `plugins/AstralDefensaXP.jar` |
| `build/defensa-xp/zzz-AstralRPG-DefensaNivel.zip` | `world/datapacks/zzz-AstralRPG-DefensaNivel.zip` |

SHA-256 en `build/defensa-xp/manifest.json`. No instalar el plugin de pruebas.
No subir el ZIP principal ni otros archivos del arbol sucio como parte de esta tarea.
No cambia el resource pack, Skript, modelos, mapas ni datos de jugadores.

## Instalacion por Claude con navegador

1. Comprobar las versiones y conservar un respaldo de los dos destinos si ya existen.
2. Coordinar **apagado y arranque completo**: hay un plugin nuevo. Respetar la politica del
   reinicio diario; no detener automaticamente por servidor vacio. Subir con el servidor apagado.
3. Subir los dos archivos de la tabla. Nunca usar Worlds > Upload en la fila world ni sustituir mundos.
4. Arrancar y revisar consola: AstralDefensaXP 1.0.0 habilitado, sin errores de clases/API ni funciones.
5. `datapack list enabled`. El complemento debe estar habilitado y **despues de
   AstralStellarity-Compat y de cualquier pack que defina astral:player/def**. Si no lo esta:
   `datapack disable "file/zzz-AstralRPG-DefensaNivel.zip"` y
   `datapack enable "file/zzz-AstralRPG-DefensaNivel.zip" last`.
   El comando enable recarga los datos; no usar /reload ni PlugMan para el JAR.
6. `defensaxp publico no`, `defensaxp`: debe indicar solo ByTrainx.
   El primer arranque crea `plugins/AstralDefensaXP/config.yml` con `publico: false`.
   No reemplazar esa config en futuras actualizaciones.
7. Probar con el dueno: anotar su nivel real antes de cambiarlo; no modificar su progreso
   permanentemente. Ver `scoreboard players get ByTrainx astral.dfn` (10/14/16/86/186
   para niveles 10/14/15/50/100); comparar `astraldef` con y sin equipo, una sola suma.
   Comparar golpes del 1% y 10% de vida maxima: XP base 0,2 y 2 contra mobs, 0,4 y 4
   contra jugadores. Los multiplicadores normales de AuraSkills se aplican una vez.
   Caidas, golpes cancelados, letales, propios y mundos/regiones bloqueados no dan XP.
8. Otro jugador debe conservar XP original, `astral.dfn = 0` y toughness original.
   Confirmar barra con cliente real y revisar consola tras ataques de MythicMobs.

No alcanza `skills reload` ni `skript reload`: para instalar el JAR hace falta reinicio.
En Aternos no intentar cargar el JAR propio por APIs privadas: si el panel no admite
plugins propios, esta instalacion queda bloqueada alli. Continuar en el servidor principal
con soporte para archivos propios; no eludir restricciones.

## Interruptor unico (solo tras OK del dueno)

`defensaxp publico si`: abre XP proporcional y Defensa por nivel juntos; persiste tras reiniciar.
`defensaxp publico no`: vuelve a solo ByTrainx y restaura toughness a los demas.
Solo consola/OP o permiso `astral.defensaxp.admin`. No hay permiso por defecto para otros
probadores: la excepcion privada es exclusivamente ByTrainx.

No cambiar `sources/defense.yml`, `skills.yml`, `stats.yml` ni `rewards/defense.yml`.
Las fuentes nativas deben conservar XP positiva: son las que validan y disparan el evento.
El plugin cancela ese premio unicamente para el circuito activo y usa `addSkillXp` con
la misma fuente en el tick siguiente, leyendo el evento final, incluida la correccion
MONITOR de Skript. No ejecuta comandos de consola por golpe.

El bonus es plano, despues de los porcentajes del equipo. La funcion compartida alimenta
`astraldef` y las etiquetas `astral.db0..db11` que consume `astral_defensa` en Skript.
No se cambia `damage * 100 / (defensa + 100)`. `ficha.py` describe items, no estadisticas
del jugador, por lo que no se agrega el bonus personal al lore de cada pieza.

El `toughness` ganado por Defensa se consulta en la tabla efectiva de recompensas de
AuraSkills 2.4.0 (respeta nivel inicial y patrones) y se compensa por jugador con un
StatModifier negativo no persistente. No se tocan health, equipo ni otras habilidades.
Se retira al salir, deshabilitar el plugin o cerrar el circuito para ese jugador.
Si se actualiza AuraSkills, volver a compilar y probar esta integracion interna antes de instalar.
El menu de recompensas de AuraSkills conserva el YAML global original mientras esta
oculto; el aporte efectivo de toughness se compensa solo para el jugador activo.

Las descripciones solicitadas estan preparadas en `build/defensa-xp/descripcion-preparada.txt`;
no se anuncia la funcion en menus publicos mientras esta oculta. Al abrirla, incorporar
el texto a la Guia y publicar novedades de Discord segun CLAUDE.md. Texto preparado:
"Defensa mejorada: los golpes fuertes dan mas experiencia de Defensa. Cada nivel suma
Defensa: +1 hasta el 14 y +2 desde el 15."

## Regeneracion y pruebas

Desde `datapack-src/`:

```text
python build.py
python stellarity_balance.py
python defensa_xp.py --jdk <bin-JDK25>
python -m unittest test_defensa_xp
```

Desde raiz:

```text
python tools/probar_defensa_xp_paper.py --java <java25> --base .local/testsrv
```

La entrega aislada toma solo `player/def` del datapack regenerado y conserva el parche
de Stellarity. Las versiones locales del ZIP principal y Compat tambien se regeneran;
no hace falta distribuirlas en esta entrega porque el complemento carga ultimo.
Si se recompila player/def mas adelante, regenerar este complemento tambien o retirarlo
cuando su contenido ya este integrado en TODOS los packs que sobreescriben la funcion.

El ensayo usa jugadores NMS sin cliente y eventos sinteticos por los handlers reales de
Paper/AuraSkills. Verifica el daño modificado por un MONITOR posterior, premios y bonus,
barra por scoreboard y etiquetas de la formula, privacidad, apertura/cierre y toughness.
No demuestra el aspecto visual de la barra ni el combate con todos los plugins remotos.

Verificacion adicional: las pruebas relacionadas de balance, fichas y Stellarity pasan.
`test_gameplay` conserva tres fallos anteriores (requisitos de armadura, formato de
migracion y requisito de clic de titulos); los mismos dos fallos y un error se
reproducen usando el ZIP de `HEAD` en una carpeta aislada. No se modifican esos sistemas.

Resultado local final: **76 comprobaciones Paper aprobadas, sin errores**, con
AuraSkills 2.4.0 real y sin habilidades de esquiva aleatorias en el fixture. Las
cinco pruebas Python especificas y las 17 de balance/fichas/Stellarity pasan.
Regenerados build.py, stellarity_balance.py y defensa_xp.py; manifiesto verificado.

## Reversion

`defensaxp publico no` cierra al publico (ByTrainx sigue activo). Para retirar todo:
apagar, quitar solo el JAR y el complemento de esta tarea, arrancar y
`scoreboard players reset * astral.dfn`. El modificador de toughness no se guarda.
La funcion previa no lee ese objetivo; las etiquetas/barra se recalculan normalmente.
