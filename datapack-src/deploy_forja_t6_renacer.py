"""Entrega aislada de forja T6+; no conecta al servidor ni publica anuncios.

Tras build.py y guia_cofre.py, ejecutar con --java y --server (Paper local).
El complemento final carga despues de Desgaste/ForjarTodo y conserva sus demas funciones.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/forja-t6-05-12'
PACK = 'zzzzz-AstralRPG-ForjaRenacer.zip'


def write_zip(path, files):
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, data in sorted(files.items()):
            z.writestr(zipfile.ZipInfo(name, (2026, 12, 5, 0, 0, 0)), data,
                       compress_type=zipfile.ZIP_DEFLATED)


def overlay():
    with zipfile.ZipFile(ROOT / 'build/AstralRPG-Items.zip') as z:
        files = {n: z.read(n) for n in z.namelist()}
    selected = {}
    for n, data in files.items():
        if b'requiere renacer al menos una vez y vencer el Santuario.' in data:
            selected[n] = data  # Fichas, loot y migracion: mismo requisito visible al fabricar/mejorar.
        if n.startswith(('data/astral/function/forge/', 'data/astral/function/altar/')):
            if b':forge/sin_renacer' in data or b':altar/sin_renacer' in data or n.endswith(('/sin_renacer.mcfunction', '/sin_sant.mcfunction')):
                selected[n] = data
    meta = json.loads(files['pack.mcmeta'])
    meta['pack']['description'] = 'AstralRPG: renacimiento y Santuario obligatorios para fabricar T6+'
    selected['pack.mcmeta'] = json.dumps(meta, ensure_ascii=False).encode()
    selected['data/astral/function/forja_renacer/load.mcfunction'] = (
        'scoreboard objectives add astral.renac dummy\n'
        'scoreboard objectives add astral.santuario dummy\n').encode()
    selected['data/minecraft/tags/function/load.json'] = b'{"values":["astral:forja_renacer/load"]}'
    write_zip(OUT / PACK, selected)
    return selected


def runtime(java, server):
    """Recompila solo AstralDecor y sus clases internas, conserva los demas recursos."""
    dest = ROOT / 'build/runtime/AstralDecor.jar'
    with zipfile.ZipFile(dest) as z:
        files = {n: z.read(n) for n in z.namelist()}
    target = Path(tempfile.mkdtemp(prefix='forja-t6-classes-', dir=ROOT / '.local'))
    jars = [*server.joinpath('libraries').rglob('*.jar'), *server.joinpath('versions').rglob('*.jar'),
            server / 'plugins/bettermodel.jar', server / 'plugins/mythicmobs.jar', dest]
    # Copias normales evitan ACL/enlaces de librerias de otros ensayos en Windows.
    deps = target / 'deps'
    deps.mkdir()
    copied = []
    for i, jar in enumerate(jars):
        if not jar.is_file():
            continue
        local = deps / f'{i}-{jar.name}'
        local.write_bytes(jar.read_bytes())
        copied.append(local)
    subprocess.run([str(java), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-encoding', 'UTF-8',
                    '-classpath', os.pathsep.join(map(str, copied)), '-d', str(target),
                    str(ROOT / 'datapack-src/runtime/AstralDecor.java')], check=True)
    files = {n: b for n, b in files.items() if not n.startswith('astral/AstralDecor')}
    for p in target.joinpath('astral').glob('AstralDecor*.class'):
        files[p.relative_to(target).as_posix()] = p.read_bytes()
    files['mesa.json'] = ROOT.joinpath('build/runtime/mesa.json').read_bytes()
    files['plugin.yml'] = re.sub(rb'(?m)^version: .*', b'version: 1.25.10', files['plugin.yml'])
    write_zip(dest, files)


def manifest():
    # Solo menus de la Guia; renacer.yml pertenece a otra tarea.
    changed = [p.relative_to(ROOT).as_posix() for p in sorted(ROOT.glob('build/menus/DeluxeMenus/gui_menus/g_*.yml'))
               if 'renacer al menos una vez' in p.read_text(encoding='utf8')]
    paths = [f'build/forja-t6-05-12/{PACK}', 'build/runtime/AstralDecor.jar',
             'build/gameplay/astral_req_santuario.sk', *changed]
    rows = []
    for name in paths:
        if name.endswith('.zip'):
            dest = 'world/datapacks/' + PACK
        elif name.endswith('.jar'):
            dest = 'plugins/AstralDecor.jar'
        elif name.endswith('.sk'):
            dest = 'plugins/Skript/scripts/astral_req_santuario.sk'
        else:
            dest = 'plugins/DeluxeMenus/gui_menus/' + Path(name).name
        rows.append({'local': name, 'destino': dest,
                     'sha256': hashlib.sha256(ROOT.joinpath(name).read_bytes()).hexdigest()})
    OUT.joinpath('archivos.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    delivery(rows)
    return rows


def delivery(rows):
    text = f'''# Forja T6+: renacimiento obligatorio — 05/12/2026

Preparado; NO instalado en Empower ni en Aternos. No se publico en Discord.
El servidor principal documentado es Empower; Aternos sigue como copia.

## Cambio

Fabricar armas, armaduras y herramientas T6–T10 requiere `astral.renac >= 1`
y `astral.santuario = 1`, tambien para OP y ByTrainx. Sin interruptor publico/privado.
T1–T5 conserva sus recetas. No se retira equipo existente ni se limita su uso.
La Guia permite fabricar una pieza, sin cerrar, o todo; todos llaman la misma receta protegida.
El altar exige los dos logros en una misma persona agachada cercana.
La mesa comprueba los logros al preparar y retirar el resultado, incluido Shift + clic.
Se conservan ademas sus requisitos previos de AuraSkills.

## Archivos exactos y destinos

Lista completa de **{len(rows)} archivos**, con rutas y SHA-256:
[`../forja-t6-05-12/archivos.json`](../forja-t6-05-12/archivos.json).

| Local | Destino |
|---|---|
| `build/forja-t6-05-12/{PACK}` | `world/datapacks/{PACK}` |
| `build/runtime/AstralDecor.jar` (1.25.10) | `plugins/AstralDecor.jar` |
| `build/gameplay/astral_req_santuario.sk` | `plugins/Skript/scripts/astral_req_santuario.sk` |
| Los menus `g_*.yml` enumerados en archivos.json | `plugins/DeluxeMenus/gui_menus/`, mismo nombre |

Usar el complemento de esta entrega sobre el datapack instalado. El ZIP principal local
contiene ademas trabajo previo ajeno en `mob/roll`: **no subirlo para esta tarea**.
No subir texturas, mapas, mundos, JAR de ensayo ni directorios privados.
El JAR conserva las otras clases y recursos existentes; solo recompila AstralDecor y sus clases internas,
actualiza el catalogo de recetas y su numero de version.

## Orden y reinicio

1. Confirmar en el panel la instalacion real y obtener una copia de seguridad de estos archivos.
2. Subir el complemento, los menus y el script. Sustituir el JAR con el servidor apagado,
   coordinado con el reinicio diario de las **05:00 AR**; no detenerlo por cuenta propia.
   La documentacion historica tambien menciona 06:00: confirmar el horario de la tarea vigente en el panel.
3. Al arrancar, consultar `datapack list enabled`. Si el complemento no esta habilitado,
   ejecutar `datapack enable "file/{PACK}" last`.
   Si ya esta habilitado fuera del ultimo lugar, ejecutar primero
   `datapack disable "file/{PACK}"`, y despues el enable anterior.
4. Confirmar que carga DESPUES de Items, Desgaste, ForjarTodo, DefensaNivel y cualquier
   otro complemento que defina `forge/r`, `altar/r` o fichas. El nombre por si solo no garantiza el orden.
   Este complemento consolida al final las recetas nuevas y sus fichas; no es necesario
   reemplazar los complementos antiguos, que conservan sus otras funciones.
5. El reinicio carga JAR, menus, script y datapack. Si se ajustan solo menus/script despues:
   `dm reload` y `skript reload astral_req_santuario`. No usar `/reload` para sustituir el JAR.
6. Revisar consola: AstralDecor 1.25.10 habilitado, recetas registradas y ningun error nuevo
   de Skript, DeluxeMenus o funciones de forja.

Nunca sustituir mundos ni usar Worlds > Upload en la fila world.
Si Aternos no permite instalar alguno de los archivos, detener esa parte e informar;
no usar APIs privadas ni eludir restricciones.

## Verificacion remota pendiente

Con ingredientes exactos, probar en Guia (izquierdo/derecho), altar y mesa:
renac 0 + Santuario 1 bloquea T6 sin gastar; renac 1 + Santuario 1 permite;
renac 1 + Santuario 0 bloquea; T5 funciona como antes. Repetir con OP/ByTrainx.
Probar tambien una herramienta T6, un arma y una armadura, y el Shift + clic de mesa.
No confundir puntaje ausente con renacimiento aprobado. Conservar los puntajes reales
de los jugadores; usar cuentas de ensayo o anotar/restaurar los valores al terminar.

## Verificacion local realizada

- 25 pruebas aprobadas: requisitos de forja, eventos de fabricacion, Guia y niveles previos.
- Paper 26.1.2: 50 comprobaciones aprobadas con un jugador NMS OP llamado ByTrainx,
  usando recetas reales de espada T6, casco T6, taladro T6 y espada T5, en Guia y altar.
  Incluye los tres cruces de logros y el puntaje de renacimiento ausente.
- AstralDecor 1.25.10 compilado con Java 25. La mesa tiene prueba de catalogo empaquetado
  y de sus dos controles de eventos; queda pendiente la prueba de clics con cliente real.
- JSON y comandos de 18.845 entradas del datapack y 2.963 del complemento validados;
  hashes del manifest y auditoria de arte privado aprobados.
- Las 368 recetas de la copia local de ForjarTodo coinciden con la base actual al excluir
  las lineas del requisito. No se pierde su fabricacion en lote al cargar este parche ultimo.

Se excluyo del commit el cambio previo de `mob/roll` dentro del ZIP principal.
Tambien quedo fuera `g_atlas_seccion_proteccion.yml`: la regeneracion propone un ajuste
de enlace de vuelta ajeno a este pedido. Se conservan los demas cambios previos del usuario.

## Revision de otras vias (sin cambios)

- Bazar: `bazar.py` admite productos fungibles y compra equipo T1–T10 al jugador;
  `AstralBazar`/`BazarStore` no ofrecen una compra de equipo nuevo generado por el servidor.
- NPC Herrero: abre mejoras del equipo existente; forjar un tier nuevo pasa por las recetas
  protegidas. Gemas y encantamientos no crean un tier nuevo.
- Tienda/NPC y Goblin: no se encontro venta normal de equipo T6+ nuevo en los generadores revisados.
  Esto no certifica configuraciones remotas no descargadas.
- Cofres de mazmorra (`cofre_mazmorra.py`): premio raro A/S de equipo tier +1,
  hasta T10; Nave/Fosa contemplan tiers altos. Se mantiene como recompensa, sin limitarla.
- Deseos (`renacimiento.py`): arma/armadura hasta tier +1 y subida de tier gestionadas
  por el administrador. El deseo libre tambien requiere revision del administrador; sin cambios.
- Comandos administrativos de dar/loot siguen disponibles para administracion.

## Reproduccion

Desde la raiz: `python datapack-src/build.py`, `python datapack-src/requisito_santuario.py`,
`python datapack-src/guia_cofre.py`, y
`python datapack-src/deploy_forja_t6_renacer.py --java <java25> --server <Paper-local>`.
Pruebas: `python -m unittest discover -s datapack-src -p test_forja_renacer.py` y
`python tools/probar_forja_renacer_paper.py --java <java25> --base <Paper-local>`.

El ensayo local y las pruebas de archivos no sustituyen la inspeccion visual con cliente,
el Shift + clic real, ni la consola del servidor de destino.

## Texto para Discord (publicar solo cuando este activo)

**Correccion de la Forja**
Para fabricar armas, armaduras y herramientas de tier 6 en adelante ahora necesitas
haber renacido al menos una vez y haber vencido el Santuario. Vale para la Forja,
el altar y la mesa de crafteo. El equipo que ya tenes se conserva.
'''
    path = ROOT / 'build/deploy/forja-t6-renacer-05-12.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--java', type=Path, required=True)
    parser.add_argument('--server', type=Path, required=True)
    args = parser.parse_args()
    overlay()
    runtime(args.java.resolve(), args.server.resolve())
    print(f'Entrega preparada: {len(manifest())} archivos; sin despliegue.')


if __name__ == '__main__':
    main()
