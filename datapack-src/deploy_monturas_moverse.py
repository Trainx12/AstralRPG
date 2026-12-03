"""Entrega de AstralDecor 1.25.8; exige evidencia de paquetes antes/despues."""
import argparse
import hashlib
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def evidence(path):
    body = path.read_text('utf8', errors='replace')
    rows = re.findall(r'MOUNT WIRE (astral_\w+) horse=(\d+) rider=(\d+) passengers=(\[[^\]]+\])', body)
    assert len(rows) == 4, 'Falta captura saliente de alguna montura'
    return body, {mid: (horse, rider, passengers) for mid, horse, rider, passengers in rows}


def build(before, after, baseline, viewers, cleanup):
    old_log, old = evidence(before)
    new_log, new = evidence(after)
    assert 'MOUNT RESULT failures=0' not in old_log, 'El antes debe reproducir el fallo'
    assert 'MOUNT RESULT failures=0' in new_log and 'MOUNT FAIL' not in new_log, 'El despues no paso'
    extras = [p.read_text('utf8', errors='replace') for p in (viewers, cleanup)]
    for body in extras:
        assert 'MOUNT RESULT failures=0' in body and 'MOUNT FAIL' not in body, 'Fallo una regresion adicional'
    counts = [body.count('MOUNT PASS') for body in [new_log, *extras]]
    jar = ROOT / 'build/runtime/AstralDecor.jar'
    with zipfile.ZipFile(baseline) as a, zipfile.ZipFile(jar) as b:
        assert b'version: 1.25.7\n' in a.read('plugin.yml')
        assert b'version: 1.25.8\n' in b.read('plugin.yml')
        untouched = lambda z: {n: z.read(n) for n in z.namelist()
                               if n != 'plugin.yml' and not n.startswith('astral/AstralMounts')}
        assert untouched(a) == untouched(b), 'El JAR incluye cambios ajenos a monturas'
    digest = hashlib.sha256(jar.read_bytes()).hexdigest()
    table = ['| Montura | Antes: caballo / jinete / pasajeros | Despues: caballo / jinete / pasajeros |',
             '| --- | --- | --- |']
    for mid in old:
        table.append(f"| {mid} | {' / '.join(old[mid])} | {' / '.join(new[mid])} |")
    text = f"""# Monturas: control del caballo — 03/12/2026

Preparado localmente. **Sin desplegar.** Destino principal documentado: Empower;
Aternos es copia. Claude continua la instalacion con navegador.

## Archivo exacto

| Local | Destino del servidor | Version | SHA-256 |
| --- | --- | --- | --- |
| `build/runtime/AstralDecor.jar` | `plugins/AstralDecor.jar` | 1.25.8, sobre 1.25.7 | `{digest}` |

Solo cambian `AstralMounts*.class` y la version de `plugin.yml` dentro del JAR.
Se verifico que todas las demas clases y recursos son identicos al 1.25.7 base.
No instalar ningun otro archivo de build ni configs de prueba.

## Causa y correccion

BetterModel 3.6.0 antepone los item_display del modelo al jugador en
SetPassengers. AbstractHorse.getControllingPassenger exige que el primer pasajero
sea Player y que tenga silla. El servidor conservaba al jugador primero, pero
el paquete saliente tenia un display primero: la prueba previa no veia eso.
Tambien se reprodujo equipment=true en la cache por espectador aunque el tracker
ya tenia equipment=false; en esos casos BetterModel enviaba la silla vacia.

AstralDecor corrige la salida Netty despues de BetterModel: mueve al jinete
nativo al primer lugar conservando todos los displays y restaura solo la silla
sin dibujo si BetterModel la vacio. Incluye bundles, jugadores que entran en
rango y modelos recreados. Solo se aplica a los caballos de monturas Astral.
No modifica velocidades, IA, dueno, modos ni el controlador FLY de las voladoras.
AstralTamanos ajusta Enemy/IronGolem, no estos caballos.

## Evidencia de paquetes

Paper 26.1.2-74, MythicMobs 5.13.0 y BetterModel 3.6.0 locales.
Espectador registrado mediante PlayerJoinEvent; modelo confirmado como spawned.
Captura del resultado de ChannelPipeline.writeOutbound atravesando el handler
real de BetterModel y el corrector; no es una consulta de pasajeros Bukkit.
Los IDs son propios de cada ejecucion, por eso cambian entre antes y despues.

{chr(10).join(table)}

Antes: fallan las cuatro monturas en paquete individual y bundle; la cache de
equipo tambien reproduce el fallo. Despues: el jinete queda primero, se conservan
los displays y llega SADDLE con equippable sin asset/modelo vanilla.
Las regresiones ejecutadas estan en el comando siguiente. Esto verifica el
protocolo local; **falta la prueba visual y WASD/salto con cliente del dueno**.

Resultados: {counts[0]} comprobaciones del ensayo principal, {counts[1]} de
espectadores/refresh/paquetes y {counts[2]} de limpieza/tope: cero fallos.
La fixture de limpieza no carga ExcellentEnchants y registra errores de recetas
de taladros ajenas a monturas; las comprobaciones de limpieza y limites pasan.

## Regenerar y probar

Desde la raiz (Python con PyYAML/Pillow y JDK 25; sustituir las rutas locales):

```text
python datapack-src/build_runtime.py --jdk <JDK25/bin> --server .local/testsrv --mounts-only
python tools/probar_monturas_paper.py --java <JDK25/bin/java.exe> --base .local/testsrv --runtime build/runtime/AstralDecor.jar --steps wire mounts clicks legacy flying eggs lobby saddle swim modes follow followall persist
python tools/probar_monturas_paper.py --java <JDK25/bin/java.exe> --base .local/testsrv --runtime build/runtime/AstralDecor.jar --steps viewers
python tools/probar_monturas_lag_paper.py --java <JDK25/bin/java.exe> --base .local/testsrv
python datapack-src/deploy_monturas_moverse.py --before <captura-antes.log> --after <captura-despues.log> --baseline <AstralDecor-1.25.7.jar> --viewers <espectadores.log> --cleanup <limpieza.log>
```

## Instalacion y validacion remota pendiente

1. Confirmar en consola que el instalado es AstralDecor 1.25.7. Si es otra version,
   conciliar antes de sustituir el JAR. Guardar copia del JAR existente fuera del repo.
2. **Apagar el servidor**, sustituir unicamente `plugins/AstralDecor.jar` y arrancar.
   Requiere reinicio completo; no usar PlugMan ni `/reload`. No necesita `mm reload`
   ni `bettermodel reload`, ni datapack, resource pack o cambios de mundo.
   Respetar la politica de reinicio diario salvo orden del dueno.
3. Revisar arranque/consola: AstralDecor 1.25.8 habilitado, sin excepciones de
   AstralDecor/BetterModel ni avisos `moved wrongly` al probar.
4. En sala de admin y luego Survival: probar Grillo, Chocobo, Escarabajo y Lagarto
   existentes y nuevos con WASD y salto; ver modelo 3D, asiento y ausencia de silla
   vanilla. Probar desmontar/volver a montar, SEGUIR/QUIETA, antirrobo, volver a
   entrar en rango y reconectar. Lagarto: nado, mirada arriba/abajo y espacio.
   Gran Ave/Pterodactilo: WASD, ascenso/descenso y desmontar con FLY.
5. Conservar mundos completos y datos de duenos. **Nunca Worlds > Upload en world**.
   Si el panel no permite instalar JAR propios (Aternos), informar ese bloqueo;
   no usar APIs privadas ni intentar eludir restricciones.
6. Tras verificarlo en vivo, anunciar en Discord segun CLAUDE.md. Texto preparado:
   «Corregimos el control de las monturas astrales al montarlas. Conservan sus
   modelos, sillas y duenos». Todavia no enviado porque no hay despliegue verificado.
"""
    dest = ROOT / 'build/deploy/monturas-moverse.md'
    dest.write_text(text, 'utf8')
    print(dest)
    print('SHA-256:', digest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('before', 'after', 'baseline', 'viewers', 'cleanup'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    build(args.before, args.after, args.baseline, args.viewers, args.cleanup)
