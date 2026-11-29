"""Entrega del arreglo de combate del Invocador. Solo genera documentacion local; no despliega."""
from hashlib import sha1
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def generate():
    artifacts = (
        ('build/runtime/AstralDecor.jar', '/plugins/AstralDecor.jar', '1.25.3'),
        ('build/clases/AstralClases.jar', '/plugins/AstralClases.jar', '1.3.1'),
    )
    rows = '\n'.join(f'| `{src}` | `{dst}` | {version} | `{sha1((ROOT/src).read_bytes()).hexdigest()}` |'
                     for src, dst, version in artifacts)
    text = f'''# Invocacion: combate y cartel (29/11/2026)

Preparado y probado localmente. Despliegue remoto pendiente de Claude; esta tarea
solo leyo/descargo archivos del servidor Empower. No se subio nada ni se ejecuto
ningun comando remoto, recarga o reinicio. Aternos es la copia historica.

## Causa comprobada

`AstralDecor.noInfightingTarget` cancelaba cualquier objetivo no jugador de un
mob salvaje. El golem de la invocacion y los zombis entraban en esa regla, por lo
que ni siquiera llegaban a ejecutar el ataque. `noInfighting` tambien cancelaba
el dano entre esos cuerpos. La prueba anterior no cargaba AstralDecor.

Con los JAR descargados del servidor, en `world` el zombi T3 quedo en 11.000,
el T4 en 55.000 y la invocacion en 600, sin objetivos: 8 fallos de combate sobre
12 comprobaciones. El mismo escenario sin AstralDecor pasa. La regresion ampliada
anterior al arreglo dio 14 fallos sobre 28 comprobaciones (incluye mascota y cartel).

La excepcion nueva solo permite invocacion <-> enemigo hostil o con tier Astral;
no habilita peleas entre mobs comunes ni contra jugadores, mascotas, domesticados
o NPC. No descancela eventos: WorldGuard y las demas protecciones conservan su control.
Se conserva el balance de `clases.invocacion(t)` y el credito del dueno.
La migracion de fichas de AstralDecor tambien respeta el libro administrado por
AstralClases: no vuelve a imponer los numeros viejos del datapack instalado.

El segundo cartel se explica por `AstralDecor.modelNames`, que refleja el nombre
de la entidad en BetterModel, ademas del TextDisplay de AstralClases. Se conserva
un TextDisplay por cuerpo y se oculta el nombre base/modelado. El libro T3 crea
dos cuerpos intencionalmente; no se reduce su cantidad.

AstralProgression instalado: SHA-1 `8f442539e1badcfccc9cb5d4db420a99edc08f3c`,
igual a `build/ancestrales-28-11/AstralProgression.jar`; ya excluye la invocacion
de las mascotas invulnerables. No reemplazarlo por el de `build/runtime/`.
AstralClases anterior: `adff0211e9083f08deb284f0de97f21b14eea4c5` (1.3.0).

## Archivos a instalar juntos

| Local | Destino remoto | Version | SHA-1 |
| --- | --- | --- | --- |
{rows}

AstralDecor remoto era 1.24.11. El nuevo JAR se genera desde la fuente actual
versionada (1.25.3): incluye tambien las correcciones ya comprometidas de 1.25.x;
conservar las configuraciones y datos existentes. Esta entrega no instala sus
datapacks, recetas, modelos ni otros archivos asociados a entregas anteriores.
No incluye ningun cambio local previo ajeno a esta tarea.

Con el servidor encendido, subir cada JAR a `/plugins/update/` con el mismo nombre
de la tabla. Paper los reemplaza al proximo arranque. Alternativa: con el servidor
apagado, reemplazar solamente esos dos JAR en `/plugins/` y arrancar.
Hacer respaldo de ambos JAR anteriores antes de reemplazarlos.

**Requiere reinicio completo.** No hacer hot reload de JAR, `/reload`, `mm reload`
ni `skript reload`: no hay YAML, scripts, resource pack ni datapack para instalar.
No reiniciar por cuenta propia: esperar el reinicio diario autorizado o una orden
del dueno. No tocar mundos ni usar Worlds > Upload.

## Verificaciones despues del reinicio

1. Consola: AstralDecor 1.25.3 y AstralClases 1.3.1 habilitados sin errores nuevos.
   Comprobar hashes instalados y que `/plugins/update/` ya se aplico.
2. Prueba del dueno: en `world`, usar un libro T3 cerca de zombis T3 y T4.
   Los zombis deben elegir la invocacion, cada golpe aceptado debe bajarle vida,
   y ella debe bajar la vida del enemigo y su numero visible.
3. Un solo cartel por cuerpo, vida actualizada; dos cuerpos para el libro T3.
   Verificar visualmente con cliente real: el ensayo local no certifica el render remoto.
4. Probar dueno, otro jugador y mascota: no se lastiman ni se eligen como rivales.
   Confirmar que mobs comunes sigan sin pelear entre ellos.

Si algo falla, conservar la consola y volver a los dos JAR respaldados en el
siguiente reinicio; no modificar protecciones globales ni mundos para compensarlo.

## Pruebas locales y reproduccion

Regresion `InvocacionServidorProbe`: ultima corrida 67 comprobaciones, 0 fallos
con los JAR definitivos (el conteo incluye cada impacto y varia segun la IA).
Ensayo original `tools/probar_invocacion_paper.py`: 120 comprobaciones, 0 fallos,
con el mismo overlay real y despues de corregir la sobrescritura del lore.
Invocaciones T3 conservan 600 HP y golpe base 3.833 (3.771,67 despues de armadura
natural del zombi); reciben 120 de un zombi T3 y 440 de uno T4 en el ensayo.
Se verifica vida real por impacto, texto de vida, un cartel, dos cuerpos,
dueno/segundo jugador/mascota y proteccion entre mobs comunes.

Plugins habilitados comprobados: AstralDecor, AstralClases, AstralProgression,
AstralMesa, AstralParty, AstralJefesInmunes, AstralTamanos, MythicMobs, BetterModel,
GriefPrevention; ademas AuraSkills, AstralNudillos, Skript y PlaceholderAPI.
Se usan el datapack remoto y las configs remotas de BetterModel, tamanos,
GriefPrevention y defaults de MythicMobs. No se clonan los mundos/claims, jugadores
ni todos los scripts del servidor. Los scripts revisados de escala/regeneracion/
Temple no explican esta cancelacion general entre mobs.

Las copias y los registros quedan solo en `.local/invocacion-29-11/`.
El overlay contiene los JAR adicionales y las configs respetando sus rutas bajo
`plugins/`; despues del control anterior, solo AstralDecor del overlay se reemplazo
por el generado. Para repetir (JDK y dependencias Paper locales requeridos):

```text
python datapack-src/clases.py --jdk <jdk25-bin>
python datapack-src/build_runtime.py --jdk <jdk25-bin> --server .local/testsrv
python tools/probar_invocacion_paper.py --java <jdk25-bin> --work .local/invocacion-repetir --pack .local/invocacion-29-11/remote/Items.zip --progression .local/invocacion-29-11/remote/AstralProgression.jar --overlay .local/invocacion-29-11/overlay --probe datapack-src/test_runtime/InvocacionServidorProbe.java --observer
python tools/probar_invocacion_paper.py --java <jdk25-bin> --work .local/invocacion-repetir --reuse --pack .local/invocacion-29-11/remote/Items.zip --progression .local/invocacion-29-11/remote/AstralProgression.jar --overlay .local/invocacion-29-11/overlay
```

Para el control anterior, usar `--clases` apuntando al JAR viejo y un overlay
que conserve AstralDecor anterior. Nunca usar la carpeta de un servidor real como
`--work`. Los ensayos usan exclusivamente 127.0.0.1:25621 y se apagan al terminar.

Avisos de ensayo: consultas de actualizaciones de PacketEvents/Skript devuelven
HTTP 403; faltan metaskills de mobs ajenos al fixture y aparecen advertencias de
API obsoleta. No son errores del combate probado. No se afirma una copia completa
del servidor ni una verificacion visual con cliente real.

## Aviso para cuando quede en vivo

Pendiente de publicar despues de verificar el reinicio (no se envio):
"Invocador: las invocaciones vuelven a combatir y recibir golpes de los enemigos.
Corregimos el nombre duplicado y la proteccion entre invocaciones y mascotas."
'''
    dest = ROOT / 'build/deploy/invocacion-29-11.md'
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text, encoding='utf-8')
    print(dest)


if __name__ == '__main__':
    generate()
