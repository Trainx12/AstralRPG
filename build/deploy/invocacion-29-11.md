# Invocacion: correccion compatible con AstralDecor instalado (29/11/2026)

Preparado localmente; despliegue pendiente de Claude. No se subieron archivos ni
se ejecutaron comandos remotos, recargas o reinicios. El servidor principal es
Empower; Aternos sigue como copia historica.

## Causa y alcance

AstralDecor 1.24.11 cancela en HIGH el dano y los objetivos entre mobs, incluyendo
los cuerpos de la invocacion. AstralClases 1.3.2 registra por identidad del evento
su cancelacion en NORMAL y, en HIGHEST, restaura solo invocacion <-> enemigo valido
si no venia cancelado. MONITOR elimina el registro, tambien en eventos cancelados.
El rival debe ser Mob hostil (Enemy) o tener astral.mt1..10; se excluyen jugadores,
domesticados, astral.pet/astral.pet.*, astral.npc y astral.no_combat_xp.
Los proyectiles se comprueban por su tirador. La escala de dano y el credito del
dueno se aplican despues de restaurar el golpe, conservando su cooldown.

Las cancelaciones anteriores al registro NORMAL se respetan. Esta compatibilidad
no identifica al plugin que cancelo despues de NORMAL: puede levantar tambien una
cancelacion de otro listener posterior a ese registro. Los listeners posteriores
a HIGHEST conservan su capacidad de cancelar. Se prueba la proteccion previa con
un listener LOW; no equivale a certificar todos los claims/regiones remotos.

Se conserva todo AstralClases 1.3.1, incluido el cartel unico. No se modifica ni
se entrega AstralDecor: el servidor debe conservar 1.24.11, SHA-1
`1e30105489fedf08f026e0ca3555ce56a241b5f7`, identico a `build/monturas/AstralDecor.jar`.
No instalar `build/runtime/AstralDecor.jar` (linea 1.25.x).
El cambio previo migrateTableLore es cosmetico: evita sobrescrituras temporales
del lore, pero no interviene en vida, dano, objetivos ni lanzamiento de invocaciones.
Queda fuera de esta entrega. AstralProgression instalado tampoco se reemplaza:
SHA-1 `8f442539e1badcfccc9cb5d4db420a99edc08f3c`.

## Unico archivo a instalar

| Local | Destino remoto con servidor encendido | Version | SHA-1 |
| --- | --- | --- | --- |
| `build/clases/AstralClases.jar` | `/plugins/update/AstralClases.jar` | 1.3.2 | `e1e79862e29a56624d2d65d809bc99983c0dd983` |

Respaldar primero el JAR instalado. Paper aplica la carpeta update en el proximo
arranque. Alternativa: con el servidor apagado, reemplazar solo
`/plugins/AstralClases.jar` y arrancar. No instalar ningun otro archivo de build.

**Requiere reinicio completo.** No hay comando de recarga para este cambio;
no usar `/reload`, `mm reload` ni `skript reload`. La subida a update puede hacerse
encendido. Esperar el reinicio diario autorizado o la orden del dueno; esta tarea
no autoriza apagar/reiniciar. Nunca sustituir mundos ni usar Worlds > Upload.

## Verificacion remota pendiente

1. Consola: AstralClases 1.3.2 habilitado y AstralDecor conserva 1.24.11; comprobar
   hashes y que Paper aplico update sin errores nuevos.
2. En world, libro T3 contra zombis T3/T4: ambos intercambian golpes y bajan vida
   real/visible; dos cuerpos y un cartel por cuerpo. Revision visual con cliente real.
3. Dueno, segundo jugador, mascota y domesticado siguen protegidos; mobs comunes
   no pelean entre ellos. Verificar tambien una region/claim protegido real.
4. Si hay problemas, restaurar solo el AstralClases respaldado en el siguiente
   reinicio; no cambiar mundos ni protecciones globales.

## Reproduccion local

`InvocacionServidorProbe` con AstralDecor 1.24.11: el control AstralClases 1.3.0
dio 22 fallos en 58 comprobaciones (incluye cartel/protecciones y diagnostico de
seguimiento ausente); zombis T3/T4 sin objetivo, vida 11.000/55.000 intacta.
AstralClases 1.3.2 dio **79 comprobaciones, cero fallos**: combate en ambas
direcciones, 600 HP T3, golpe base 3.833, dano recibido 120/440, un cartel,
dos cuerpos, jugadores/mascota, mobs comunes, proyectiles por tirador,
cancelaciones anteriores a NORMAL y limpieza del mapa en MONITOR.

Primera corrida del ensayo original: 119/120; la primera escena de la matriz
world/SURVIVAL no dio un golpe saliente. La entidad elevada a 10.000 HP para
aislar IA termino con maximo 20 y murio antes de atacar. No se altero la prueba
ni el balance para compensarlo; se repitio el ensayo con los mismos JAR:
**120 comprobaciones, cero fallos**, incluidos lore, duracion, presupuesto de
golpes, cooldown y matriz de enemigos en world/bosque, survival/creativo.
La causa de esa anomalía aislada de vida queda sin determinar.

Compilar: `python datapack-src/clases.py --jdk <jdk25-bin>`.
El overlay privado conserva los JAR/configs descargados; AstralDecor se copia de
`build/monturas/AstralDecor.jar` y se comprueba su SHA-1 antes del ensayo.
No recompilar AstralDecor. El datapack remoto y AstralProgression remoto se usan
como fixtures; no se copian mundos, jugadores ni todos los scripts/claims.

```text
python tools/probar_invocacion_paper.py --java <jdk25-bin> --work .local/invocacion-correccion-base --pack .local/invocacion-29-11/remote/Items.zip --progression .local/invocacion-29-11/remote/AstralProgression.jar --overlay .local/invocacion-29-11/overlay --probe datapack-src/test_runtime/InvocacionServidorProbe.java --observer
python tools/probar_invocacion_paper.py --java <jdk25-bin> --work .local/invocacion-correccion-base --reuse --pack .local/invocacion-29-11/remote/Items.zip --progression .local/invocacion-29-11/remote/AstralProgression.jar --overlay .local/invocacion-29-11/overlay
```

Control negativo: agregar `--clases .local/invocacion-29-11/remote/AstralClases.jar`
(1.3.0, SHA-1 `adff0211e9083f08deb284f0de97f21b14eea4c5`).
Los ensayos usan 127.0.0.1:25621 y se apagan al terminar. Logs y fixtures quedan
solo en .local. Consultas de actualizaciones pueden devolver HTTP 403; los avisos
de metaskills ajenos al fixture y API obsoleta no certifican fallos de combate.

## Aviso cuando quede en vivo

Pendiente de publicar despues de comprobar el reinicio:
"Invocador: las invocaciones vuelven a combatir y recibir golpes de los enemigos.
Corregimos el nombre duplicado y la proteccion entre invocaciones y mascotas."
