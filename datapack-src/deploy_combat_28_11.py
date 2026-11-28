"""Entrega aislada de requisitos Combat. Conserva los archivos instalados ajenos a la tarea.

before/after: dos generaciones de las mismas fuentes, sin/con el cambio aprobado.
Los originales descargados y el paquete final quedan exclusivamente en .local.
"""
import argparse
from difflib import SequenceMatcher
import hashlib
import json
import os
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def readzip(path):
    with zipfile.ZipFile(path) as z:
        return {n: z.read(n) for n in z.namelist() if not n.endswith('/')}


def writezip(path, entries):
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, data in sorted(entries.items()):
            z.writestr(name, data)


def merge_text(before, after, installed):
    """Aplica solo los fragmentos cambiados, con contexto unico; nunca pisa divergencias."""
    if installed == before:
        return after
    if installed == after:
        return installed
    if before.replace('v:31', 'v:32') == after:
        return installed.replace('v:31', 'v:32')
    if before.count('\n') > 10:
        left, right = before.splitlines(True), after.splitlines(True)
        result = installed
        for op, i, j, a, b in reversed(SequenceMatcher(None, left, right, autojunk=False).get_opcodes()):
            if op == 'equal':
                continue
            for context in (3, 1, 0):
                start, end = max(0, i-context), min(len(left), j+context)
                old = ''.join(left[start:end])
                if old and result.count(old) == 1:
                    result = result.replace(old, ''.join(left[start:i]+right[a:b]+left[j:end]), 1)
                    break
            else:
                return merge_text_chars(before, after, installed)
        return result
    return merge_text_chars(before, after, installed)


def merge_text_chars(before, after, installed):
    result = installed
    for op, i, j, a, b in reversed(SequenceMatcher(None, before, after, autojunk=False).get_opcodes()):
        if op == 'equal':
            continue
        for context in (96, 48, 24, 12):
            start, end = max(0, i-context), min(len(before), j+context)
            old = before[start:end]
            if result.count(old) == 1:
                result = result.replace(old, before[start:i] + after[a:b] + before[j:end], 1)
                break
        else:
            raise ValueError('Cambio sin contexto unico: ' + repr(before[max(0,i-40):j+40]))
    return result


def progression(java, server, installed, out):
    from skill_tiers import generate
    generate()
    target = ROOT / '.local/invocaciones-combat-28/progression-classes'
    target.mkdir(parents=True, exist_ok=True)
    jars = sorted((server/'libraries').rglob('*.jar')) + [server/'plugins/auraskills.jar',
            server/'plugins/mythicmobs.jar', ROOT/'.local/tanda5a/GriefPrevention.jar']
    args = ['-encoding', 'UTF-8', '-classpath', os.pathsep.join(map(str,jars)), '-d', str(target),
            str(ROOT/'datapack-src/runtime/AstralProgression.java')]
    argfile = target.parent/'progression.args'
    argfile.write_text('\n'.join('"'+s.replace('\\','/')+'"' for s in args))
    subprocess.run([str(java), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '@'+str(argfile)], check=True)
    for baseline, dest in ((ROOT/'build/runtime/AstralProgression.jar', out/'AstralProgression.jar'),
                           (installed, target.parent/'instalar/plugins/AstralProgression.jar')):
        entries = readzip(baseline)
        from escala import VIDA_REF
        entries['world-boss-health.txt'] = ''.join(f'{t}={25*hp}\n' for t,hp in VIDA_REF.items()).encode()
        for f in (target/'astral').glob('AstralProgression*.class'):
            entries['astral/'+f.name] = f.read_bytes()
        import re
        entries['plugin.yml'] = re.sub(rb'(?m)^version: .*$', b'version: 1.6.6', entries['plugin.yml'])
        writezip(dest, entries)


def guide(pack, out, private):
    import re
    import guia_cofre
    from guia_ampliacion import extend_source
    raw = subprocess.check_output(['git', 'show', 'HEAD:build/runtime/guia_fuente.json'], cwd=ROOT)
    source = extend_source(json.loads(raw))
    before = guia_cofre.menus(source)
    components = {Path(n).stem: json.loads(data)['pools'][0]['entries'][0]['functions'][0]['components']
                  for n, data in pack.items() if n.startswith('data/astral/loot_table/item/')}

    def update(node):
        if isinstance(node, dict):
            item = node.get('components', {})
            data = item.get('minecraft:custom_data', '')
            match = re.search(r'id:"([^"]+)"', data)
            tier = re.search(r'\btier:(\d+)', data)
            if match and tier and int(tier[1]) >= 3 and 'auraskills:fighting' in data:
                node['components'] = components[match[1]]
            else:
                for value in node.values(): update(value)
        elif isinstance(node, list):
            for value in node: update(value)

    update(source)
    after = guia_cofre.menus(source)
    assert before.keys() == after.keys(), 'No agregar paginas en este balance'
    changed = {name: body for name, body in after.items() if body != before[name]}
    for name, body in changed.items():
        for folder in (out/'gui_menus', private/'plugins/DeluxeMenus/gui_menus'):
            folder.mkdir(parents=True, exist_ok=True)
            (folder/(name+'.yml')).write_text(body, encoding='utf8')
    return len(changed)


def nudillos(java, server, out):
    target = ROOT / '.local/invocaciones-combat-28/nudillos-classes'
    target.mkdir(parents=True, exist_ok=True)
    jars = sorted((server/'libraries').rglob('*.jar')) + [server/'plugins/auraskills.jar']
    args = ['-encoding', 'UTF-8', '-classpath', os.pathsep.join(map(str,jars)), '-d', str(target),
            str(ROOT/'datapack-src/runtime/AstralNudillosCombat.java')]
    argfile = target.parent/'nudillos.args'
    argfile.write_text('\n'.join('"'+s.replace('\\','/')+'"' for s in args))
    subprocess.run([str(java), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '@'+str(argfile)], check=True)
    entries = {'astral/'+f.name:f.read_bytes() for f in (target/'astral').glob('AstralNudillosCombat*.class')}
    entries['plugin.yml'] = b"name: AstralNudillos\nversion: 1.1.0\nmain: astral.AstralNudillosCombat\napi-version: '26.1.2'\ndepend: [AuraSkills]\n"
    writezip(out/'AstralNudillos.jar', entries)
    writezip(target.parent/'instalar/plugins/AstralNudillos.jar', entries)


def build(before, after, installed, decor, mesa, out):
    old, new, live = map(readzip, (before, after, installed))
    uninstalled = {Path(n).stem for n in new if n.startswith('data/astral/loot_table/item/') and n not in live}
    # Las funciones de migracion enumeran todo el catalogo local: no agregar tareas ajenas.
    for entries in (old, new):
        for name in list(entries):
            if name.startswith('data/astral/function/upgrade/'):
                entries[name] = ''.join(line for line in entries[name].decode().splitlines(True)
                    if not any(('astral:upgrade/'+iid in line or 'astral:upgrade/i/'+iid in line or
                                'id:"'+iid+'"' in line) for iid in uninstalled)).encode()
    patch, merged, omitted = {}, dict(live), []
    for name, data in new.items():
        if old.get(name) == data:
            continue
        if name not in live:
            # El generador local puede contener tareas anteriores aun no instaladas.
            omitted.append(name)
            continue
        if name not in old:
            raise ValueError('Archivo nuevo inesperado: ' + name)
        allowed = ('data/astral/function/upgrade/', 'data/astral/item_modifier/upgrade/',
                   'data/astral/item_modifier/forja/', 'data/astral/item_modifier/ficha/',
                   'data/astral/loot_table/item/')
        if not name.startswith(allowed) and name != 'data/astral/item_modifier/guantes_mano_secundaria.json':
            raise ValueError('Cambio fuera de Combat/migracion: ' + name)
        try:
            if live[name] != old[name]:
                print('Reconciliando: ' + name, flush=True)
            result = (data if name.startswith('data/astral/item_modifier/upgrade/') else
                      merge_text(old[name].decode(), data.decode(), live[name].decode()).encode())
        except ValueError as ex:
            raise ValueError(name + ': ' + str(ex)) from ex
        merged[name] = result
        patch[name] = data  # Solo codigo propio; nunca incluye el pack instalado completo.
    # Esta version solo cambia requisitos: la migracion automatica no reconstruye equipo.
    # set_custom_data fusiona hojas NBT; conserva gemas/PDC, encantamientos, nombres,
    # desgaste y modificadores propios. La ficha corrige solo la linea de Combat en runtime.
    import re
    from combat_migration import modifier
    for name in tuple(patch):
        if not name.startswith('data/astral/item_modifier/upgrade/'):
            continue
        iid = name.split('/')[4].removesuffix('.json')
        c = json.loads(new['data/astral/loot_table/item/'+iid+'.json'])['pools'][0]['entries'][0]['functions'][0]['components']
        raw = c['minecraft:custom_data']
        body = modifier(raw).encode()
        patch[name] = merged[name] = body
    from items import COMBAT_LEVELS
    legacy = 'data/astral/function/upgrade/guantes_mano_secundaria.mcfunction'
    if legacy in merged:
        body = re.sub(r'("auraskills:fighting":)16', lambda m:m[1]+str(COMBAT_LEVELS[3]), merged[legacy].decode()).encode()
        if body != merged[legacy]: patch[legacy] = merged[legacy] = body
    writezip(out / 'Combat-actualizacion.zip', patch)
    private = ROOT / '.local/invocaciones-combat-28/instalar'
    writezip(private / 'world/datapacks/AstralRPG-Items.zip', merged)
    jar = readzip(decor)
    rows = json.loads(jar['mesa.json'])
    wanted = {r['output']: r['requirements'] for r in json.loads(mesa.read_text(encoding='utf8'))}
    for row in rows:
        levels = wanted.get(row['output'], {})
        if 'auraskills:fighting' in levels:
            row['requirements']['auraskills:fighting'] = levels['auraskills:fighting']
    jar['mesa.json'] = (json.dumps(rows, ensure_ascii=False, indent=2) + '\n').encode()
    writezip(private / 'plugins/AstralDecor.jar', jar)
    menus = guide(merged, out, private)
    report = {'changed_entries': len(patch), 'omitted_uninstalled': omitted,
              'installed_pack_sha256': hashlib.sha256(installed.read_bytes()).hexdigest(),
              'final_pack_sha256': hashlib.sha256((private/'world/datapacks/AstralRPG-Items.zip').read_bytes()).hexdigest(),
              'preserved_entries': len(live) - len(patch), 'guide_menus': menus}
    (out / 'combat-manifest.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf8')
    print(json.dumps(report))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('before', 'after', 'installed', 'decor', 'mesa'):
        p.add_argument('--'+key, type=Path, required=True)
    p.add_argument('--out', type=Path, default=ROOT/'build/combat-28-11')
    p.add_argument('--java', type=Path)
    p.add_argument('--server', type=Path, default=ROOT/'.local/testsrv')
    p.add_argument('--progression', type=Path)
    args = p.parse_args()
    build(args.before, args.after, args.installed, args.decor, args.mesa, args.out)
    if args.java:
        progression(args.java.resolve(), args.server.resolve(), args.progression, args.out)
        nudillos(args.java.resolve(), args.server.resolve(), args.out)
