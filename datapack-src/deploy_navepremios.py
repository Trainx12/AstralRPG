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

import alas_forja as A
import subprocess
import tarfile
import tempfile
import shutil
import navepremios as N

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/navepremios'
PRIVATE = ROOT / '.local/terceros/AstralRPG-privado/build/entregas'
BASE = PRIVATE / 'nave-premios-28-11/base-07c43033.zip'
FINAL = PRIVATE / 'nave-premios-28-11/AstralRPG-Textures.zip'
BASE_SHA = '07c430331d9b1a8923b6218d9cb5dece7e461757'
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
    """Lee arte FINAL, sin redibujarlo ni generar reservas encima."""
    files = {}
    for iid in sorted(N.PRIVATE_ITEMS):
        files[f'assets/astral/textures/item/{iid}.png'] = (ROOT/'datapack-src/pack-source/assets/astral/textures/item'/f'{iid}.png').read_bytes()
        files[f'assets/astral/models/item/{iid}.json'] = json.dumps({
            'parent': 'minecraft:item/generated', 'textures': {'layer0': f'astral:item/{iid}'}}).encode()
        files[f'assets/astral/items/{iid}.json'] = json.dumps({
            'model': {'type': 'minecraft:model', 'model': f'astral:item/{iid}'}}).encode()
    files['assets/astral/textures/entity/equipment/wings/alas_vacio.png'] = (ROOT/'datapack-src/pack-source/assets/astral/textures/entity/equipment/wings/alas_vacio.png').read_bytes()
    files['assets/astral/equipment/alas_vacio.json'] = json.dumps({
        'layers': {'wings': [{'texture': 'astral:alas_vacio'}]}}).encode()
    return files


def forge_outputs():
    """Genera desde HEAD + delta propio; no incluye el trabajo previo del workspace.

    Solo ejecuta hasta la escritura global; las salidas auxiliares quedan en tmp.
    """
    with tempfile.TemporaryDirectory(prefix='alas-forja-', dir=ROOT/'.local') as tmp:
        tmp = Path(tmp)
        archive = subprocess.check_output(['git', 'archive', '7122b960', 'datapack-src'], cwd=ROOT)
        with tarfile.open(fileobj=io.BytesIO(archive)) as t:
            t.extractall(tmp, filter='data')
        src = tmp/'datapack-src'
        for name in ('navepremios.py', 'alas_forja.py', 'services.py'):
            shutil.copy2(ROOT/'datapack-src'/name, src/name)
        path = src/'gameplay.py'
        path.write_text(A.patch_gameplay(path.read_text(encoding='utf8')),encoding='utf8')
        code = "import sys,json;from pathlib import Path;sys.path.insert(0,str(Path.cwd()));p=Path('build.py');s=p.read_text(encoding='utf8');s=s.split('from misiones import')[0]+s[s.index('from services import'):s.index('from estrella_menu import')];ns={'__file__':str(p.resolve())};exec(compile(s,str(p),'exec'),ns);from alas_forja import preserve_modifiers;preserve_modifiers(ns['files']);Path('../generated.json').write_text(json.dumps(ns['files']),encoding='utf8')"
        subprocess.run([__import__('sys').executable,'-c',code],cwd=src,check=True)
        files = json.loads((tmp/'generated.json').read_text(encoding='utf8'))
        modifiers = {k:v for k,v in files.items() if k.startswith('data/astral/item_modifier/') and 'chestplate' in k and any('/'+p+'/' in k for p in ('upgrade','forja','ficha'))}
        for name in ('astral_gameplay.sk','astral_servicios.sk'):
            candidates = list((tmp/'build').rglob(name))
            assert len(candidates)==1, (name,candidates)
            shutil.copy2(candidates[0],OUT/name)
        return modifiers


def runtime(assets):
    """Compila solo el plugin propio; no recompila AstralDecor ni toca JAR previos."""
    java=Path(os.environ.get('ASTRAL_JAVA',ROOT/'.local/jdk25-win/jdk-25.0.5.1+2/bin/java.exe'))
    server=Path(os.environ.get('ASTRAL_PAPER',ROOT/'.local/testsrv'))
    deps=[*server.joinpath('libraries').rglob('*.jar'),*server.joinpath('versions').rglob('*.jar'),
          server/'plugins/skript.jar',server/'plugins/Vault.jar']
    with tempfile.TemporaryDirectory(prefix='alas-classes-',dir=ROOT/'.local') as target:
        target=Path(target)
        subprocess.run([str(java),'-m','jdk.compiler/com.sun.tools.javac.Main','-encoding','UTF-8',
                        '-classpath',os.pathsep.join(map(str,deps)),'-d',str(target),
                        str(ROOT/'datapack-src/runtime/AstralAlas.java')],check=True)
        files={p.relative_to(target).as_posix():p.read_bytes() for p in (target/'astral').glob('AstralAlas*.class')}
        files['assets.json']=json.dumps(sorted(assets))
        from ventanas_19_11 import titulo
        files['title.txt']=titulo('alas').removeprefix('&f')
        files['plugin.yml']="name: AstralAlas\nversion: 1.1.0\nmain: astral.AstralAlas\napi-version: '26.1.2'\ndepend: [Skript, Vault]\nsoftdepend: [Essentials]\ncommands:\n  alasforja: {}\n  naveidentify:\n    permission: op\n"
        write_zip(OUT/'AstralAlas.jar',files)


def write_zip(path, files):
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, value in sorted(files.items()):
            info = zipfile.ZipInfo(name, (2026, 11, 28, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, value)


def generate(server_script=None, server_gameplay=None, server_services=None):
    import mazmorras_puntaje as P
    OUT.mkdir(parents=True, exist_ok=True)
    # Validar base antes de tocar el FINAL.
    if hashlib.sha1(BASE.read_bytes()).hexdigest() != BASE_SHA:
        raise ValueError('El FINAL base no coincide con 07c43033.')
    assets = art()
    with zipfile.ZipFile(BASE) as z:
        equipment = {n:z.read(n) for n in z.namelist() if '/equipment/' in n and n.endswith('.json')}
    public_variants = {p.relative_to(ROOT/'datapack-src/pack-source').as_posix():p.read_bytes() for p in (ROOT/'datapack-src/pack-source/assets/astral/equipment').glob('*_vacio.json')}
    private_variants = A.equipment_assets(equipment)
    assets.update(public_variants)
    assets.update(private_variants)
    asset_ids = {n.split('/')[1]+':'+n.split('/equipment/')[1][:-5] for n in equipment if 'humanoid' in json.loads(equipment[n]).get('layers',{})}
    # Vanilla y publicos se recuperan tambien de los nombres de las variantes.
    for path in public_variants:
        v = path.split('/equipment/')[1][:-len('_vacio.json')]
        if '_' not in v:
            continue
        ns, value = v.split('_',1)
        asset_ids.add(ns+':'+value)
    pack = datapack()
    runtime(asset_ids)
    pack.update(forge_outputs())
    write_zip(OUT / 'AstralRPG-NavePremios.zip', pack)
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
    for source, name, patch in ((server_gameplay, 'astral_gameplay.sk', A.patch_gameplay),
                                (server_services, 'astral_servicios.sk', A.patch_services)):
        if source:
            (OUT/name).write_text(patch(source.read_text(encoding='utf8')),encoding='utf8',newline='\n')
    (OUT / 'receta-desactivada.json').write_text(json.dumps(dict(
        out=N.RECIPE[0], count=1, ingredients=N.RECIPE[2], group=N.RECIPE[3], enabled=False), indent=2)+'\n', encoding='utf8')
    if hashlib.sha1(BASE.read_bytes()).hexdigest() != BASE_SHA:
        raise ValueError('El pack FINAL base no coincide con el autorizado.')
    FINAL.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(BASE) as source, zipfile.ZipFile(FINAL, 'w', zipfile.ZIP_DEFLATED) as z:
        for info in source.infolist():
            if info.filename not in assets:
                z.writestr(info, source.read(info.filename))
        for name, value in sorted(assets.items()):
            info = zipfile.ZipInfo(name, (2026, 11, 28, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, value)
    final_sha = hashlib.sha1(FINAL.read_bytes()).hexdigest()
    (FINAL.parent / 'pack.sha1').write_text(final_sha+'\n')
    manifest(final_sha)
    print('Entrega aislada:', OUT, '\nFINAL SHA-1:', final_sha)


def manifest(final_sha):
    rows=[]
    for name,target in [('AstralRPG-NavePremios.zip','world/datapacks/AstralRPG-NavePremios.zip'),
                        ('astral_navepremios.sk','plugins/Skript/scripts/astral_navepremios.sk'),
                        ('AstralAlas.jar','plugins/AstralAlas.jar'),
                        ('astral_gameplay.sk','plugins/Skript/scripts/astral_gameplay.sk'),
                        ('astral_servicios.sk','plugins/Skript/scripts/astral_servicios.sk')]:
        sha=hashlib.sha256((OUT/name).read_bytes()).hexdigest()
        rows.append(f'| `build/navepremios/{name}` | `{target}` | `{sha}` |')
    (ROOT/'build/deploy/nave-premios-28-11.md').write_text(f'''# Nave: Alas del Vacio combinables (28/11/2026)

Preparado localmente, OCULTO. No instalado; sin R2 ni Discord.
Solo ByTrainx hasta `/navepremios publico`. Receta de alas y Guia desactivadas.

## Archivos y destinos

| Archivo local | Destino | SHA-256 |
| --- | --- | --- |
{chr(10).join(rows)}
| `build/navepremios/astral_puntaje.sk` (parchar copia remota) | `plugins/Skript/scripts/astral_puntaje.sk` | calcular tras el parche |
| `.local/terceros/AstralRPG-privado/build/entregas/nave-premios-28-11/AstralRPG-Textures.zip` | FINAL privado, R2 durante el despliegue autorizado | SHA-1: `{final_sha}` |

Base FINAL exacta `{BASE_SHA}` (la entrega anterior de Nave, NO 1c8ff48f).
Se conserva como `base-07c43033.zip` junto al FINAL. Conserva todas sus entradas
salvo los tres PNG reemplazados por los finales Gemini y las definiciones propias
de los dos items/equipment. Agrega variantes de pechera: mismas capas humanoid,
humanoid_leggings y dyeable, mas wings. Los derivados privados quedan SOLO en FINAL.
No publicar FINAL, base, cliente, `.local`, mapas ni logs en GitHub.

## Aplicar sobre las copias vigentes

Los dos scripts completos de gameplay/servicios son candidatos generados desde
la base publicada `7122b960` + esta tarea; no contienen cambios previos locales.
Antes de instalar descargar los scripts VIGENTES del servidor y regenerar:

```text
python datapack-src/deploy_navepremios.py --server-script COPIA_PUNTAJE.sk --server-gameplay COPIA_GAMEPLAY.sk --server-services COPIA_SERVICIOS.sk
```

El generador conserva el texto ajeno al parche, es idempotente y rechaza anclas
ambiguas. Revisar los tres diffs antes de subirlos. El ZIP es un complemento:
conservar AstralRPG-Items.zip principal, poner NavePremios despues (`last`).
No subir los ZIP Items/Textures generales del workspace ni build acumulado.
El overlay incluye modificadores de pecheras de `7122b960`; si se instala otra
version posterior de equipo, regenerar e integrar esos modificadores sobre esa
version antes de instalar (no retroceder balances).

## Uso privado y comprobacion con cliente

En la Forja, sostener una pechera en la mano principal y Shift + clic derecho en
mesa de herreria. Tambien `/alasforja`, y boton Alas del Vacio del Herrero (solo
dueno). El objeto sigue en tu inventario; la ventana muestra una copia no extraible.
Combinar consume exactamente unas Alas del Vacio. Rechaza pieza ya combinada o
con glider previo. Conserva atributos/defensa, encantamientos, gemas, nombre,
lore, desgaste y custom_data. Agrega glider, asset variante, marcador y una linea.
Al mejorar/re-forjar conserva las alas y actualiza el asset original al tier nuevo.
Separar muestra 150.000.000 de plata y exige segundo clic; sin dinero o sin espacio
no modifica ni cobra. Devuelve unas alas y conserva la pechera sin glider, con su
asset original y sin la linea de alas. Cerrar/cancelar no consume nada.

Vuelo/Shift: `world`, `world_nether`, `world_the_end`, sin Nether Hub. Recarga 4 s,
impulso 1.6. Resto bloqueado en silencio para alas solas y pechera combinada.
Alas solas no mandan al spawn en mazmorra; elytra vanilla mantiene su castigo.
Los botones/precios son de prueba privada; no abrir al publico sin prueba del dueno.

## Instalacion pendiente de Claude

Servidor principal documentado: Empower; Aternos es copia. No se uso navegador ni
API. Nunca sustituir mundos ni usar Worlds > Upload en world.
Requiere apagado/reinicio completo para AstralAlas.jar + datapack + FINAL; coordinar el reinicio
previsto con el dueno y el horario real del panel. No apagar por cuenta propia.
Claude sube el FINAL solo cuando corresponda, verifica descarga publica y actualiza
`resource-pack-sha1={final_sha}` conservando URL y demas propiedades.
Subir scripts parchados y complemento juntos. Al iniciar, revisar consola,
`datapack list enabled` y `/navepremios privado`. Si hace falta:
`datapack enable "file/AstralRPG-NavePremios.zip" last` (no sustituye reinicio).
Futuras correcciones solo de scripts: `skript reload astral_navepremios`,
`skript reload astral_gameplay`, `skript reload astral_servicios`,
`skript reload astral_puntaje`. No usar reload global.

## Verificaciones

Unitarios: `python -m unittest test_navepremios test_autoventa test_guia_cofre test_mazmorras_puntaje`
desde datapack-src. Auditor: `python tools/verificar_terceros.py` con rutas explicitas staged.
Ensayo: `python tools/probar_navepremios_paper.py --java JAVA25 --base PAPER_LOCAL --work DIRECTORIO_NUEVO`.
AstralAlas copia el ItemStack completo y modifica unicamente glider, equipment,
marcas y la linea de lore propia. La version instalada de Skript no expone estos
componentes tipados para copiar/restaurar cualquier pechera; el datapack no puede
realizar por si solo una transaccion de inventario con cobro Vault y confirmacion.
El plugin resuelve esa operacion en un evento del hilo principal, sin comandos
vanilla anidados ni objetos en escrow. Skript conserva el control de vuelo/impulso.
El ensayo usa registros/piezas reales y Skript 2.17.1, Paper 26.1.2, Vault y Essentials.

La Guia nueva pertenece a trabajo local previo aun sin publicar. Su pagina de alas
queda conservada localmente, fuera de este commit y de la instalacion aislada;
no habilitar ni registrar esa Guia como parte de esta entrega.
Resultado local 29/11: 35 unitarios OK; Paper limpio, 68 comprobaciones OK y
persistencia tras reinicio OK. Auditoria de terceros OK.
No reemplaza cliente real: faltan revisar dibujo de alas, planeo/Shift con controles
reales, defensa en combate y consola remota con todos los plugins.
Botin anterior intacto: S entrega 2 nucleos, otras notas 1, victoria se consume una
sola vez. Mantener privado; sin Discord hasta apertura autorizada.
''',encoding='utf8',newline='\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--server-script', type=Path)
    parser.add_argument('--server-gameplay',type=Path)
    parser.add_argument('--server-services',type=Path)
    args=parser.parse_args()
    generate(args.server_script,args.server_gameplay,args.server_services)
