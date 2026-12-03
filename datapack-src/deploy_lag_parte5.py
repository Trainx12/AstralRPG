"""Overlay aislado sobre funciones efectivas descargadas; nunca usa Items local."""
import argparse
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from probar_own_paper import snapshot, sources
from own_performance import optimize


def sha(data):
    return hashlib.sha256(data).hexdigest()


def generate(log):
    evidence = log.read_text(encoding='utf8', errors='replace')
    if 'OWNPROBE DONE failures=0' not in evidence or 'OWNPROBE FAIL' in evidence:
        raise ValueError('Falta ensayo Paper aprobado')
    bench = {m[1]: {'antes_ms_llamada': float(m[2]), 'despues_ms_llamada': float(m[3])}
             for m in re.finditer(r'OWNPROBE BENCH (\S+) before_ms_call=([\d.]+) after_ms_call=([\d.]+)', evidence)}
    if 'total' not in bench:
        raise ValueError('Falta costo total ponderado')
    inventory = json.loads((log.parent / 'inventory.json').read_text(encoding='utf8'))
    measured = {s['path']: s['sha256'] for s in inventory['sources']}
    current = {p.relative_to(ROOT).as_posix(): sha(p.read_bytes()) for p in sources()}
    if measured != current:
        raise ValueError('Las fuentes cambiaron despues de medir; repetir ensayo')
    before, origins = snapshot()
    after = dict(before)
    changed = optimize(after)
    out = ROOT / 'build/lag-parte5'
    out.mkdir(parents=True, exist_ok=True)
    archive = out / 'zzzzzz-AstralRPG-Rendimiento.zip'
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
        entries = {'pack.mcmeta': json.dumps({'pack': {'min_format': [101, 1], 'max_format': [101, 1],
                    'description': 'AstralRPG rendimiento parte 5; despues de Copias'}})}
        entries.update({p: after[p] for p in changed})
        for path, body in sorted(entries.items()):
            z.writestr(zipfile.ZipInfo(path, (2026, 12, 2, 0, 0, 0)), body)
    functions = [{'funcion': p, 'origen': origins.get(p),
                  'antes_sha256': sha(before[p]) if p in before else None,
                  'despues_sha256': sha(after[p].encode())} for p in sorted(changed)]
    total = {k: round(v / 20 + bench['tanda4b/asura/tick'][k] / 100, 6) for k, v in bench['total'].items()}
    manifest = {'estado': 'probado localmente; despliegue pendiente',
                'local': archive.relative_to(ROOT).as_posix(),
                'destino': '/world/datapacks/' + archive.name, 'sha256': sha(archive.read_bytes()),
                'funciones': functions, 'mediciones_ms_llamada': bench, 'total_ms_tick': total,
                'ensayo_sha256': sha(log.read_bytes()),
                'fuentes': [{'archivo': p.name, 'sha256': sha(p.read_bytes())} for p in sources()]}
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n', encoding='utf8')
    rank = '\n'.join(f"| `{n}` | {v['antes_ms_llamada']:.5f} | {v['despues_ms_llamada']:.5f} |"
                     for n, v in sorted(bench.items(), key=lambda pair: -pair[1]['antes_ms_llamada']) if n != 'total')
    paths = '\n'.join('- `' + p.removeprefix('data/astral/function/').removesuffix('.mcfunction') + '`' for p in sorted(changed))
    checks = len(re.findall(r'OWNPROBE PASS ', evidence))
    report = f'''# Lag parte 5 — 02/12/2026

Implementado y probado localmente. **Sin despliegue remoto. La reduccion fuerte
del costo total solicitada no se alcanzo.** No se uso consola/panel del servidor.

## Cambios

- `player/lvl`: calcula los mismos cuatro maximos (lvl/ht/wt/at), revisando
  tiers de mayor a menor y terminando al primer acierto. No cachea el equipo.
- `upgrade/check`: conserva migraciones especiales y orden exacto. Si no existe
  objeto de version vieja, evita las 82 comprobaciones individuales de version.
  Cuando existe, ejecuta intacto el bloque original, con sus mismos predicados.
- `loop/t5`: filtra presencia de PDC con `if items` antes de la lectura NBT
  exacta del UUID de mochila. Un casco con otro PDC sigue sin ser mochila.
  En equipo Astral con PDC el beneficio es pequeno o nulo; no se declara mejora.
- `build.py` aplica las mismas transformaciones al final de la generacion.
  Items pendiente permanece intacto; regeneracion de fuente hecha en copia privada
  aislada: 472 items, 368 recetas, 18.843 archivos.

No cambian cadencias, timers, dano, DefensaNivel, Proteccion/Filo, Temple,
encantamientos, sets, elites, jefes, sangrado, remate, Asura, endstone ni desgaste.
Salvo las tres funciones anteriores, los recursos efectivos permanecen iguales
byte a byte. No se incorporan las modificaciones pendientes de economia/Bazar,
Minas, renacimiento, tamanos, rankings ni tanda5a.

## Medicion

Paper 26.1.2-74, Java 25, 78 mundos, tres jugadores NMS sin cliente, 1.000 zombis
sin IA/invulnerables distribuidos entre mundos (120 cerca del grupo). Equipo real
generado por loot: Berserker y espada T1/T5/T9, con 26 stacks vanilla en inventario.
Se usan nombres de dimensiones de la copia de worlds.yml; no mapas de terceros.
Indice por eventos de parte 3 activo. Misma JVM, 50 pares de calentamiento y 200
pares alternados antes/despues. Se cede al scheduler entre lotes. Los schedules
se retiran **solo en el ensayo** para no duplicar relojes.

**Total propio reconstruido: {total['antes_ms_llamada']:.6f} -> {total['despues_ms_llamada']:.6f} ms/tick
({100*(1-total['despues_ms_llamada']/total['antes_ms_llamada']):.1f}% menor).**
El total ejecuta ciclos de 20 ticks: tick y atlas cada tick; t5 cuatro veces;
t10 dos; t20/jext/jvan una. Se divide el ciclo por 20 y se suma Asura/100.
No se suman las filas anidadas del ranking: duplicarian costos. Son medias de
microbenchmarks; diferencias pequenas en rutas intactas son ruido/JIT/GC,
no mejoras. No equivalen a TPS/MSPT remoto ni certifican una mejora perceptible.

**Correccion de unidades de parte 4:** su ruta `own` invocaba `loop/t20` diez
veces y dividia por diez. Los ~2,2 ms eran costo por llamada de ese loop,
que en el juego corre una vez cada 20 ticks; no el total propio por tick.
La nueva carga simulada tampoco es directamente comparable a aquella cifra.

Ranking por llamada (las rutas de jugador agrupan los tres jugadores):

| Funcion | Antes ms/llamada | Despues ms/llamada |
|---|---:|---:|
{rank}

Frecuencias: `tick`/`atlas/tick` cada tick; `loop/t5`/`player/hp` cada 5;
`loop/t10`/`player/def` cada 10; `loop/t20` y sus hijos cada 20;
`jext/loop` y `jvan/loop` cada 20; Asura cada 100. `load`/`jext/load`/
`jvan/load` no son ticks: se muestran como diagnostico, no se suman al total.
`mine/endstone` es por evento; `mob/vida` es una llamada sobre un mob,
no todos los mobs. Los efectos por golpe y numeros de dano no se midieron
en combate activo. No adjudicarles un costo cero.

## Fuentes y limites

Funciones efectivas reconstruidas en el orden observado en `datapack list enabled`
de q1-1796229418.log a partir de ZIP descargados del servidor, nunca Items local.
El manifest lista hashes de originales y de cada funcion reemplazada. La copia
de Compat de parte 4 es posterior al estado activo informado; las tres funciones
reemplazadas proceden de Items, TierSoporte y Desgaste; Compat no las reemplaza.
Reparacion-Minas no esta entre las copias remotas disponibles: su ZIP local solo
tiene reparaciones manuales, sin tag tick/load. Esto no certifica la copia viva.
Los otros packs propios descargados y sus entradas/schedules quedan inventariados
en el inventory.json privado del ensayo. No se incluyeron los plugins completos
de produccion ni los datapacks originales de terceros. El ensayo registra errores
conocidos por ExcellentEnchants/Stellarity ausentes; ninguna de las funciones
optimizadas ni sus helpers fallo al cargar. Hubo avisos de watchdog durante la
creacion sin pausas de 78 mundos, antes de medir; el ensayo termino sin fallos.
El perfil spark indicado por el plan no fue accesible desde la herramienta web;
no se presentan conclusiones nuevas sobre ese perfil remoto.

Pruebas: **29 Python y {checks} comprobaciones Paper aprobadas**. Incluyen
tiers T1-T10 en armadura/manos/inventario, bastones, exclusion de varita, sin
equipo, conservacion de tags ht, cuatro migraciones reales que efectivamente
cambiaron un objeto viejo y tres casos de PDC de mochila. Igualdad byte a byte
para las rutas de combate intactas. No se ensayo una pelea completa con los
plugins de Proteccion/Temple/nudillos: queda pendiente esa validacion y cliente
real. Auditoria de arte privado: aprobada sobre los archivos versionados.

## Archivo exacto para Claude

| Local | Destino | SHA-256 |
|---|---|---|
| `{manifest['local']}` | `{manifest['destino']}` | `{manifest['sha256']}` |

Overlay nuevo, **despues de Copias y de todos los overlays existentes**, incluido
Lag/Desgaste/ForjarTodo/DefensaNivel/Stellarity-Compat. No reemplaza Lag.
Reemplaza/agrega exclusivamente estas ocho funciones `astral:`:

{paths}

Antes de instalar, descargar/comparar las tres funciones reemplazadas con
`antes_sha256` de manifest.json. Si cambiaron, rebasar sobre las nuevas copias;
no subir una funcion vieja sobre cambios posteriores. No subir Items ni otros
archivos pendientes. No se requiere resource pack, JAR ni recarga de plugins.

Con reinicio autorizado: **apagar, subir solo este ZIP, iniciar**. Conservar
los ZIP actuales. Comprobar `datapack list enabled` y que quede ultimo. Si no
esta habilitado, Claude puede ejecutar
`datapack enable "file/{archive.name}" last`; comprobar consola y volver
a verificar el orden. No ejecutar `/reload` general ni reiniciar por cuenta
propia. No se programo reinicio. Nunca sustituir mundos ni Worlds > Upload.

Despues de activar: descargar el ZIP y comprobar SHA-256; consola sin errores
nuevos; `spark tps`, `spark health` y perfil comparable; prueba de combate,
mochila, migracion, tier, Asura/endstone y desgaste por Claude/dueno. El anuncio
de Discord queda pendiente hasta la activacion verificada; no se envio ninguno.
Reversion: apagar, retirar solamente este overlay nuevo e iniciar cuando se
autorice; los originales anteriores permanecen en sus ZIP.

Para futuras regeneraciones: Compat y Desgaste/ForjarTodo/DefensaNivel pueden
pisar funciones. Revisar el manifest; rearmar esta entrega sobre las nuevas
funciones efectivas o retirar sus overrides ya integrados. No conservar un
overlay viejo sobre cambios de jugabilidad. Defensa no se modifico aqui.

Reproduccion (originales privados disponibles y Python con dependencias):

```text
python -m unittest discover -s datapack-src -p test_own_performance.py
python tools/probar_own_paper.py --java <java25.exe>
python datapack-src/deploy_lag_parte5.py --log <paper.log-del-ensayo>
```
'''
    (ROOT / 'build/deploy/lag-parte5.md').write_text(report, encoding='utf8')
    print(json.dumps({'archivo': str(archive), 'sha256': manifest['sha256'], 'total_ms_tick': total}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--log', type=Path, required=True)
    generate(parser.parse_args().log)
