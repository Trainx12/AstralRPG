"""Manifiesto de parte 4 desde un ensayo local completo, sin publicar logs/terceros."""
import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def generate(log):
    body = log.read_text(encoding='utf8', errors='replace')
    assert 'LAGPROBE DONE' in body and 'LAGPROBE FAIL' not in body
    assert 'Failed to load function' not in body
    passes = body.count('LAGPROBE PASS ')
    assert passes == 25, passes
    metrics = {}
    for ns, worlds, before, after in re.findall(
        r'LAGPROBE BENCH (\w+) worlds=(\d+) before_ms_per_tick=([\d.]+) after_ms_per_tick=([\d.]+)', body):
        assert worlds == '78'
        metrics[ns] = {'antes_ms_tick': float(before), 'despues_ms_tick': float(after)}
    assert set(metrics) == {'incendium', 'stellarity', 'kohara', 'own'}
    files = []
    for name in ['build/stellarity/AstralStellarity-Compat.zip', '.local/incendium/AstralIncendium-Compat.zip']:
        path = ROOT / name
        files.append({'local': name, 'remoto': '/world/datapacks/' + path.name,
                      'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
    manifest = {'estado': 'preparado; sin desplegar', 'baseline': '688cf4c7',
                'archivos': files, 'medicion_local': metrics, 'pruebas_paper': passes}
    dest = ROOT / 'build/lag-parte4'
    dest.mkdir(parents=True, exist_ok=True)
    (dest / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf8')
    rows = '\n'.join(f"| `{f['local']}` | `{f['remoto']}` | `{f['sha256']}` |" for f in files)
    bench = '\n'.join(f"| {ns} | {m['antes_ms_tick']:.4f} | {m['despues_ms_tick']:.4f} | "
                      f"{(1-m['despues_ms_tick']/m['antes_ms_tick'])*100:.1f}% |" for ns, m in metrics.items())
    text = f'''# Lag parte 4 — 02/12/2026

Preparado y probado localmente; **sin desplegar**. No se uso consola ni panel remoto.

## Cadencias y alcance

| Revision | Cada cuantos ticks | Fase |
|---|---:|---|
| Kohara: items nuevos (tick_once) | 5 | 1, 6 de 10 |
| Stellarity: pixies nuevos | 5 | 3, 8 de 10 |
| Stellarity: descubrir recetas de caldero de aliento/polvo | 5 | 0, 5 de 10 |
| Stellarity: detectar dragon vanilla sin etiqueta | 10 | 2 de 10 |
| Stellarity: reemplazar cristal del portal de salida | 10 | 4 de 10 |
| Stellarity: convertir variantes de animales del End | 10 | 7 de 10 |
| Incendium: inicializar mobs | 5 | 0 de 5 |
| Incendium: reparar entity_id | 5 | 1 de 5 |
| Incendium: inicializar other | 5 | 2 de 5 |
| Incendium: particulas de congelado | 5 | 3 de 5 |

Relojes independientes por entrada principal; una fase no procesa todas las revisiones.
Conservan dimension, selectores y respaldo del indice, incluidos mundos sin jugadores.
Espera maxima de descubrimiento: 4/9 ticks (0,20/0,45 s a 20 TPS).
No se compensa la menor cantidad de particulas: es ambiente, no la duracion del hielo.

Siguen **cada tick**: efectos y disparos/perlas de Kohara, edad/movimiento/orden de
particulas y heal/reset_hp (usa un contador de dos pasos); jugadores, proyectiles,
cooldowns, marcadores y animaciones de Stellarity; cristal de End City (ataque,
shock y contador de destruccion), consagracion y efectos de items en el piso;
bloques (sus drops dependen de Age 0/1), conversion de ovejas (ventana de edad de
cuatro ticks); mobs/IA/jefes, otras entidades activas, escudos y resta de in.frozen
de Incendium. Castle/main y technical/main tambien cuentan ticks: no se espacian.
Las ramas sfx/util/item/mechanic conservan sus recorridas salvo las divisiones
explicitadas arriba. No se redujo una funcion entera que mezcle tiempo y busqueda.

Propias: no cambian tick, loop/t5, player/def, Asura (5 s), endstone ni loop/t20
(20 ticks). Asura/endstone y las primeras rutas se compararon byte a byte con la
entrega anterior; Defensa con el Compat vigente antes de esta tarea. No se
regenero Items porque no cambio su generador y ya contiene trabajo ajeno pendiente.

## Pruebas y costo por tick

**16 pruebas Python + 25 comprobaciones Paper aprobadas.** Incluye indice fresco
y respaldo, entidades fuera de Nether/End sin jugadores, inicializacion en fases,
congelamiento a traves de 10 ticks, edad de particulas Kohara, Dragonblade,
escudo en mob, dragon real, 10 ticks de animacion de cristal, portal antes de su
fase y reemplazo dentro de 10 ticks, sangrado/remate y jefes publicos/privados.
player/def del Compat queda identico byte a byte al anterior.

Paper 26.1.2 / Java 25, **78 mundos**, misma JVM y condiciones para antes/despues.
Baseline de parte 3 (688cf4c7), con helpers del indice y parche de animales; no
se compara con los originales sin optimizar. Incendium baseline se regenera con
su descubrimiento de parte 3 cada 2 ticks. Salida de comandos suprimida; 100
pares de calentamiento y 500 pares alternados, cada muestra recorre 10 entradas
completas y se divide por 10. Se informa **media por tick**, incluidas fases
que no buscan entidades, no costo por llamada de una fase activa. Se cede al
servidor cada 25 pares para evitar un bloqueo largo durante la medicion.

| Ruta | Antes ms/tick | Despues ms/tick | Reduccion |
|---|---:|---:|---:|
{bench}

`own` no cambio: su variacion es ruido, no una mejora atribuible a esta tarea.
Kohara tampoco muestra una mejora relevante. Los costos son microbenchmarks de
funciones, **no MSPT/TPS de produccion**, y no incluyen mantenimiento del indice.
No se declara resuelto el lag. El ensayo aislado conserva avisos conocidos de
Items por ExcellentEnchants ausente y configuracion flat de prueba; ninguna funcion
del alcance fallo al cargar. Logs y originales quedan privados en .local.
No se simulo una pelea completa de jugadores: habilidades, efectos y sensacion
con cliente requieren revision posterior de Claude/dueno. Asura y recompensas
endstone se verifican por igualdad de funciones, no por una partida real.

## Archivos exactos para Claude

| Local | Destino | SHA-256 |
|---|---|---|
{rows}

**Solo estos dos ZIP.** Incendium-Compat sigue privado y no va a GitHub.
No subir Items, JAR, resource pack, Lag, Copias ni los cambios previos de economia,
Bazar, Minas, renacimiento o tanda5a. Lag y AstralDecor de parte 3 son prerrequisitos
ya instalados segun el plan; conservarlos. Conservar tambien DefensaNivel y todo
el orden de packs vigente: reemplazar los ZIP en sus destinos, sin reordenarlos.

Activacion pendiente por Claude: respaldar ambos ZIP remotos; **apagar, reemplazar
solo esos archivos y arrancar** cuando corresponda al reinicio autorizado.
No usar /reload ni recargas de plugins. No se programo ni ejecuto un reinicio.
No sustituir mundos ni usar Worlds > Upload.

Despues: `datapack list enabled`, revisar consola por errores nuevos y verificar
SHA-256 descargando ambos ZIP; `spark tps`, `spark health` y perfiles comparables.
Probar items/caldero, dragon/cristales/End City, mobs de Incendium, duracion de
efectos, Asura y fragmento de endstone. El anuncio de Discord queda para despues
de verificar la activacion; no se envio ningun mensaje.

Reproduccion (Python con PyYAML; originales privados exactos):

```text
cd datapack-src
python stellarity_balance.py
python incendium_compat.py
python -m unittest test_lag_compat test_lag_worlds test_lag_cadence test_stellarity
cd ..
python tools/probar_lag_datapacks_paper.py --java <java25.exe>
python datapack-src/deploy_lag_parte4.py --log <paper.log-del-ensayo-aprobado>
```

No ejecutar build.py sobre Items para publicar el trabajo previo: esta tarea no
lo requiere. Si luego se regenera Items, rearmar Stellarity-Compat despues y
verificar de nuevo Defensa, hashes y alcance antes de instalar.
'''
    (ROOT / 'build/deploy/lag-parte4.md').write_text(text, encoding='utf8')
    print(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--log', type=Path, required=True)
    generate(parser.parse_args().log)
