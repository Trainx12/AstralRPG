"""Entrega aislada; nunca lee el ZIP acumulado del workspace.

python datapack-src/deploy_navepremios.py [--server-script COPIA_REMOTA.sk]
El parche rechaza copias ambiguas y conserva todo lo ajeno al bloque nuevo.
"""
import argparse
import ast
import difflib
import hashlib
import io
import json
import os
from pathlib import Path
import zipfile
from PIL import Image, ImageDraw
import navepremios as N

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/navepremios'
PRIVATE = ROOT / '.local/terceros/AstralRPG-privado/build/entregas'
BASE = PRIVATE / 'gacha-nucleo-28-11/AstralRPG-Textures.zip'
FINAL = PRIVATE / 'nave-premios-28-11/AstralRPG-Textures.zip'
BASE_SHA = '1c8ff48f58255b20cf5954351248c320250d00c8'
ANCHOR = '        pz_cofre({_p}, arg-2, {_n})\n'


def core():
    """Carga SOLO helpers reales de build.py, sin ejecutar su generacion global.

    Evita pisar cientos de salidas previas. El mismo add_item serializa ambos
    circuitos; no hay una segunda implementacion de los componentes/PDC.
    """
    path = ROOT / 'datapack-src/build.py'
    tree = ast.parse(path.read_text(encoding='utf8'))
    names = {'txt', 'snbt', 'Dbl', 'aura_pdc', 'add_item', 'req_line', 'put', 'fn'}
    helpers = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in names]
    constants = [n for n in tree.body if isinstance(n, ast.Assign) and
                 any(isinstance(t, ast.Name) and t.id in ('ITEM_VERSION', 'STACK_VERSION_BASE') for t in n.targets)]
    ns = dict(NS='astral', HERE=str(path.parent), os=os, files={}, ITEMS={}, FICHAS={}, REQUIREMENTS={},
              SKILLS=__import__('items').SKILLS, json=json)
    exec(compile(ast.Module(body=constants, type_ignores=[]), str(path), 'exec'), ns)
    exec(compile(ast.Module(body=helpers, type_ignores=[]), str(path), 'exec'), ns)
    N.register(*(ns[k] for k in ('add_item', 'txt', 'aura_pdc', 'req_line', 'fn')))
    # Aplicar tambien el versionado REAL de apilables (el nucleo comienza en 31,
    # no en la version global del equipo). Omitir solo la escritura del catalogo.
    first = next(i for i,n in enumerate(tree.body) if isinstance(n, ast.Import) and
                 any(a.name == 'hashlib' and a.asname == '_hl' for a in n.names))
    last = next(i for i,n in enumerate(tree.body) if isinstance(n, ast.Assign) and
                any(isinstance(t, ast.Name) and t.id == 'ITEM_VERSIONS' for t in n.targets))
    versioning = [n for n in tree.body[first:last+1] if not isinstance(n, ast.With)]
    exec(compile(ast.Module(body=versioning, type_ignores=[]), str(path), 'exec'), ns)
    return ns


def datapack():
    ns = core()
    files = dict(ns['files'])
    files['pack.mcmeta'] = json.dumps({'pack': {'description': 'AstralRPG - Premios privados de la Nave',
                                               'min_format': [101, 1], 'max_format': [101, 1]}})
    for iid, item in ns['ITEMS'].items():
        files[f'data/astral/loot_table/item/{iid}.json'] = json.dumps({
            'type': 'minecraft:command', 'pools': [{'rolls': 1, 'entries': [{
                'type': 'minecraft:item', 'name': item['base'], 'functions': [{
                    'function': 'minecraft:set_components', 'components': item['components']}]}]}]}, ensure_ascii=False)
    return files


def patch_script(text):
    if text.count(ANCHOR) != 1:
        raise ValueError('Reclamo ausente o ambiguo; no reemplazar la copia remota.')
    begin = '        # navepremios: inicio (privado por defecto)\n'
    end = '        # navepremios: fin\n'
    if 'navepremios:' in text:
        if text.count(begin) != 1 or text.count(end) != 1:
            raise ValueError('Bloque navepremios incompleto o ambiguo.')
        first = text.index(begin)
        last = text.index(end, first) + len(end)
        if text[last:last + len(ANCHOR)] != ANCHOR:
            raise ValueError('El bloque no esta junto al reclamo validado.')
        text = text[:first] + text[last:]
    # No insertar sobre un comando sin la validacion/consumo de victoria.
    command = text.split('command /astralcofre <player> <text>:', 1)
    if len(command) != 2:
        raise ValueError('Falta el comando esperado.')
    before = command[1].split(ANCHOR, 1)[0]
    for required in ('if {pz.pend.key::%{_u}%} is not arg-2:',
                     'set {_n} to {pz.pend.nota::%{_u}%}',
                     'delete {pz.pend.key::%{_u}%}', 'delete {pz.pend.nota::%{_u}%}'):
        if before.count(required) != 1:
            raise ValueError('Validacion de victoria desconocida: ' + required)
    return text.replace(ANCHOR, N.reward_hook() + ANCHOR, 1)


def art():
    """Arte original PIL. UV Elytra: caja 10x20x2, origen (22,0), espejo vanilla.

    Se pintan las dos caras largas x=24..33 y x=36..45, y sus cantos;
    la segunda ala usa la misma textura espejada. Sin copiar pixeles vanilla.
    """
    files = {}
    for iid in sorted(N.PRIVATE_ITEMS):
        im = Image.new('RGBA', (32, 32)); d = ImageDraw.Draw(im)
        if iid == 'nucleo_vacio':
            d.polygon([(16, 1), (25, 10), (23, 23), (13, 30), (5, 20), (8, 8)], fill='#22102f', outline='#ba73ed')
            d.polygon([(16, 3), (19, 12), (13, 26), (9, 18)], fill='#8041b5')
            d.polygon([(19, 12), (24, 10), (21, 22), (13, 28)], fill='#471e6c')
            d.line([(16, 4), (13, 13), (10, 18)], fill='#edbaff', width=2)
            stars = [(20, 8), (13, 21), (25, 26)]
        else:
            for flip in (False, True):
                pts = [(15, 4), (5, 7), (2, 22), (9, 28), (13, 20)]
                if flip:
                    pts = [(31-x, y) for x, y in pts]
                d.polygon(pts, fill='#241031', outline='#ac68df')
                d.line([(31-x if flip else x, y) for x, y in [(14, 7), (8, 13), (5, 22)]], fill='#7437aa', width=2)
            stars = [(8, 16), (23, 16), (10, 10), (21, 10)]
        for x, y in stars:
            d.line((x-1, y, x+1, y), fill='#f7dfff'); d.line((x, y-1, x, y+1), fill='#f7dfff')
        buf = io.BytesIO(); im.save(buf, format='PNG')
        files[f'assets/astral/textures/item/{iid}.png'] = buf.getvalue()
        files[f'assets/astral/models/item/{iid}.json'] = json.dumps({
            'parent': 'minecraft:item/generated', 'textures': {'layer0': f'astral:item/{iid}'}}).encode()
        files[f'assets/astral/items/{iid}.json'] = json.dumps({
            'model': {'type': 'minecraft:model', 'model': f'astral:item/{iid}'}}).encode()
    im = Image.new('RGBA', (64, 32)); d = ImageDraw.Draw(im)
    # Caja desplegada: tapas, canto izquierdo, frente, canto derecho, dorso.
    for box in [(24, 0, 33, 1), (34, 0, 43, 1), (22, 2, 23, 21),
                (24, 2, 33, 21), (34, 2, 35, 21), (36, 2, 45, 21)]:
        d.rectangle(box, fill='#21102e')
    for x0 in (24, 36):
        d.line((x0, 2, x0, 21), fill='#c47cef')
        for y in range(3, 22):
            d.line((x0+1, y, x0+8, y), fill=('#5e2788' if y % 4 == 0 else '#331546'))
        for x, y in [(2, 5), (6, 10), (3, 16)]:
            d.line((x0+x-1, y, x0+x+1, y), fill='#e9baff'); d.point((x0+x, y-1), fill='#ffffff')
    buf = io.BytesIO(); im.save(buf, format='PNG')
    files['assets/astral/textures/entity/equipment/wings/alas_vacio.png'] = buf.getvalue()
    files['assets/astral/equipment/alas_vacio.json'] = json.dumps({
        'layers': {'wings': [{'texture': 'astral:alas_vacio'}]}}).encode()
    return files


def write_zip(path, files):
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, value in sorted(files.items()):
            info = zipfile.ZipInfo(name, (2026, 11, 28, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, value)


def generate(server_script=None):
    import mazmorras_puntaje as P
    OUT.mkdir(parents=True, exist_ok=True)
    write_zip(OUT / 'AstralRPG-NavePremios.zip', datapack())
    version_file = ROOT / 'datapack-src/item_versions.json'
    versions = json.loads(version_file.read_text(encoding='utf8'))
    versions.update(core()['_vers'])
    version_file.write_text(json.dumps(dict(sorted(versions.items())), indent=1), encoding='utf8')
    (OUT / 'astral_navepremios.sk').write_text(N.script(), encoding='utf8', newline='\n')
    new = P.script()
    old = new.replace(N.reward_hook(), '')
    assert patch_script(old) == new and patch_script(new) == new
    (OUT / 'astral_puntaje-navepremios.patch').write_text(''.join(difflib.unified_diff(
        old.splitlines(True), new.splitlines(True), fromfile='astral_puntaje.sk', tofile='astral_puntaje.sk', n=0)), encoding='utf8', newline='\n')
    if server_script:
        patched = patch_script(server_script.read_text(encoding='utf8'))
        (OUT / 'astral_puntaje.sk').write_text(patched, encoding='utf8', newline='\n')
    (OUT / 'receta-desactivada.json').write_text(json.dumps(dict(
        out=N.RECIPE[0], count=1, ingredients=N.RECIPE[2], group=N.RECIPE[3], enabled=False), indent=2)+'\n', encoding='utf8')
    assets = art()
    for name, value in assets.items():
        path = ROOT / 'datapack-src/pack-source' / name
        path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(value)
    if hashlib.sha1(BASE.read_bytes()).hexdigest() != BASE_SHA:
        raise ValueError('El pack FINAL base no coincide con el autorizado.')
    FINAL.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(BASE) as source, zipfile.ZipFile(FINAL, 'w', zipfile.ZIP_DEFLATED) as z:
        if set(source.namelist()) & set(assets):
            raise ValueError('La base ya contiene los objetos; revisar antes de reemplazar.')
        for info in source.infolist():
            z.writestr(info, source.read(info.filename))
        for name, value in sorted(assets.items()):
            info = zipfile.ZipInfo(name, (2026, 11, 28, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, value)
    final_sha = hashlib.sha1(FINAL.read_bytes()).hexdigest()
    (FINAL.parent / 'pack.sha1').write_text(final_sha+'\n')
    manifest(final_sha)
    print('Entrega aislada:', OUT, '\nFINAL SHA-1:', final_sha)


def manifest(final_sha):
    rows = []
    for name, target in [('AstralRPG-NavePremios.zip', 'world/datapacks/AstralRPG-NavePremios.zip'),
                         ('astral_navepremios.sk', 'plugins/Skript/scripts/astral_navepremios.sk')]:
        sha = hashlib.sha256((OUT / name).read_bytes()).hexdigest()
        rows.append(f'| `build/navepremios/{name}` | `{target}` | `{sha}` |')
    (ROOT / 'build/deploy/nave-premios-28-11.md').write_text(f'''# Nave: Nucleo y Alas del Vacio (28/11/2026)

Preparado localmente. NO instalado, NO subido a R2, NO anunciado en Discord.
Privado por defecto: solo ByTrainx recibe el material y puede planear/impulsarse
con estas alas. `/navepremios publico` (OP) abre botin y uso; `/navepremios privado`
lo cierra. Estado persistente `{{navepremios.publico}}`; ausencia = privado.
Receta reservada, desactivada y fuera de la Guia incluso en modo publico.

## Archivos exactos

| Local | Destino | SHA-256 |
| --- | --- | --- |
{chr(10).join(rows)}
| `build/navepremios/astral_puntaje.sk` (generar desde copia remota) | `plugins/Skript/scripts/astral_puntaje.sk` | Calcular despues del parche |
| `.local/terceros/AstralRPG-privado/build/entregas/nave-premios-28-11/AstralRPG-Textures.zip` | FINAL privado para R2, conservar URL fija | SHA-1 abajo |

FINAL nuevo SHA-1: `{final_sha}`. Base autorizada `gacha-nucleo-28-11`,
SHA-1 `{BASE_SHA}`. Conserva cada entrada previa y agrega SOLO ocho archivos
de `nucleo_vacio` y `alas_vacio` (items, modelos, PNG y equipment/wings).
Arte PIL original provisional; revision visual con cliente y arte final pendientes.
No publicar FINAL ni `.local` en GitHub. Si hay otro FINAL posterior, revisar
la base con Claude antes de instalar para no perder cambios posteriores.

## Parche seguro del cofre

Descargar `plugins/Skript/scripts/astral_puntaje.sk` vigente y ejecutar:
`python datapack-src/deploy_navepremios.py --server-script COPIA_REMOTA.sk`.
Revisar diff: solo el bloque `# navepremios: inicio/fin`, antes de `pz_cofre`,
despues de validar y consumir la victoria pendiente. Repetir es idempotente;
copias ambiguas o sin validacion se rechazan. Conservar variables de Skript.
No subir `build/mazmorras` acumulado ni el ZIP general de Items/Textures.
El menu del cofre permanece intacto: no revela nuevos premios al publico.
Nota S = indice {__import__('economia').NOTAS.index('S')+1} de economia.NOTAS: dos nucleos;
todas las demas notas: uno. No cambia ruleta, tiradas, chispas ni otras mazmorras.
No hay comando publico que otorgue nucleos ni una funcion repetible de recompensa.

## Instalacion y carga

Servidor principal documentado: Empower; Aternos es copia. Confirmar destino con
Claude. No se uso navegador ni API. Nunca sustituir mundos ni Worlds > Upload.
Datapack y FINAL requieren apagado/reinicio completo: preparar en el reinicio
diario de las 05:00 indicado por el plan, comprobar primero horario real del panel
(hay notas historicas de 06:00). NO apagar ni reiniciar por cuenta propia.
Subir los tres archivos de servidor de la tabla juntos y el FINAL por Claude a R2;
tras verificar descarga publica, poner el SHA-1 nuevo en `resource-pack-sha1`
de `server.properties`, conservando URL y demas propiedades. Iniciar.
No usar reload global. Con el datapack ya cargado, futuras correcciones SOLO de
Skript: `skript reload astral_navepremios` y `skript reload astral_puntaje`.

Revisar consola sin errores y `datapack list enabled`. Si hace falta:
`datapack enable "file/AstralRPG-NavePremios.zip" last` (no reemplaza el reinicio).
Confirmar `navepremios privado` antes de pruebas. Dar solo al dueno:
`minecraft:loot give ByTrainx loot astral:item/nucleo_vacio`
`minecraft:loot give ByTrainx loot astral:item/alas_vacio`
La funcion `execute as ByTrainx run function astral:navepremios/identify`
actualiza la etiqueta `astral.alas_vacio` solo si esta equipado en pecho y tiene
custom_data correcto; un objeto renombrado no sirve.

Mundos permitidos: `world`, `world_nether`, `world_the_end`, excluyendo Nether Hub
con las mismas coordenadas de llegada_survival.py. Resto excluido (incluida Nave).
Recarga 4 s, velocidad dirigida 1.6; soltar Shift no impulsa. Si cierra el acceso
durante vuelo, se corta en un maximo de cinco ticks. Elytra no consume durabilidad.
No se agrego requisito de Combate: no existe una elytra Astral previa ni regla
de movilidad T5; las reglas de armas/armaduras no aplican a esta utilidad.

## Verificacion local y pendiente remoto

`python -m unittest test_navepremios test_autoventa test_guia_cofre test_mazmorras_puntaje`
desde datapack-src. `python tools/verificar_terceros.py` antes del commit.
Verificado: 31 pruebas Python; generacion completa aislada (472 items, 366 recetas),
ambos items ausentes de recetas, Guia, Atlas y kits. Paper 26.1.2 / Skript 2.17.1:
27 comprobaciones de botin, identificacion, vuelo e impulso + persistencia tras
reinicio real (28 comprobaciones, cero fallos). El reclamo usa el comando real
con un doble de la ruleta, sin Vault/LP; no sustituye el cofre remoto completo.
Repetir: `python tools/probar_navepremios_paper.py --java JAVA25 --base PAPER_LOCAL --work DIRECTORIO_NUEVO`.
Pendiente Claude: cargar archivos, comprobar consola, cliente (UV de alas/impulso),
cobrar victoria real de Nave con nota S y otra nota y comprobar jugador no autorizado.
Mantener privado hasta prueba y aprobacion del dueno. Sin Discord mientras privado.
''', encoding='utf8', newline='\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--server-script', type=Path)
    generate(parser.parse_args().server_script)
