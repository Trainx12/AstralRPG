"""Entrega sobre bases instaladas verificadas; nunca usa los builds acumulados."""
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
OUT = ROOT / 'build/nudillos-27-11'
BASE = ROOT / '.local/nudillos-base'
MENUS = ('g_atlas_seccion_especiales', 'g_guia_especiales', 'g_receta_207')


def digest(data, algorithm='sha1'):
    return hashlib.new(algorithm, data).hexdigest()


def hashes(data):
    return {a: digest(data, a) for a in ('sha1', 'sha256')}


def read_zip(path, expected):
    assert digest(path.read_bytes()) == expected, f'Base incorrecta: {path.name}'
    with zipfile.ZipFile(path) as z:
        assert len(set(z.namelist())) == len(z.namelist()), 'Entradas duplicadas'
        return {n: z.read(n) for n in z.namelist()}


def write_zip(path, files):
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for n, b in sorted(files.items()):
            info = zipfile.ZipInfo(n, (2026, 11, 27, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, b)
    with zipfile.ZipFile(path) as z:
        assert {n: z.read(n) for n in z.namelist()} == files


def changed(base, final):
    assert base.keys() == final.keys(), 'No agregar ni quitar entradas de la base'
    return sorted(n for n in base if base[n] != final[n])


def balance(text):
    # Solo se llama sobre archivos exclusivos de guantes_meteoro.
    text = text.replace('+10%', '+25%').replace('Combate 12', 'Combate 16')
    text = re.sub(r'("amount"\s*:\s*)0\.1(?=[,\s}])', r'\g<1>0.25', text)
    text = text.replace('amount:0.1d', 'amount:0.25d')
    text = re.sub(r'(auraskills:fighting\\?"\s*:\s*)12', r'\g<1>16', text)
    return text


def datapack():
    original = read_zip(BASE / 'Items-server.zip', 'b36ea13c58a5c1fd39d3259ab09ed83fd21f9753')
    files = dict(original)
    for n, b in original.items():
        if 'guantes_meteoro' in n and n.endswith(('.json', '.mcfunction')):
            files[n] = balance(b.decode('utf8')).encode('utf8')
    fn = 'data/astral/function/upgrade/guantes_mano_secundaria.mcfunction'
    old = '*[minecraft:custom_data~{astral:{id:"guantes_meteoro"}},!minecraft:attribute_modifiers~{modifiers:{contains:[{id:"astral:guantes_meteoro"}]}}]'
    new = '*[minecraft:custom_data~{astral:{id:"guantes_meteoro"}},!minecraft:attribute_modifiers~{modifiers:{contains:[{id:"astral:guantes_meteoro",type:"minecraft:attack_damage",amount:0.25d,operation:"add_multiplied_total",slot:"offhand"}]}}]'
    body = original[fn].decode('utf8')
    assert body.count(old) == 43  # dos filtros iniciales + 36 inventario + 4 armadura + secundaria
    lines = body.replace(old, new).splitlines()
    lines.insert(1, 'data modify storage astral:guantes_upgrade requirements set value {"auraskills:fighting":16}')
    files[fn] = ('\n'.join(lines) + '\n').encode('utf8')
    mod = 'data/astral/item_modifier/guantes_mano_secundaria.json'
    component = json.loads(balance(original[mod].decode('utf8')))
    assert 'minecraft:custom_data' not in component['components']
    assert 'minecraft:enchantments' not in component['components']
    files[mod] = json.dumps([component, {
        'function': 'minecraft:copy_custom_data',
        'source': {'type': 'minecraft:storage', 'source': 'astral:guantes_upgrade'},
        'ops': [{'source': 'requirements', 'target': 'PublicBukkitValues."auraskills:item_requirements"', 'op': 'replace'}]
    }], ensure_ascii=False).encode('utf8')
    delta = changed(original, files)
    assert all('guantes_meteoro' in n or n in (fn, mod) for n in delta)
    # Todo objeto ajeno y toda referencia/receta no modificada conserva sus bytes.
    assert all(files[n] == b for n, b in original.items() if n not in delta)
    for n in delta:
        if n.endswith('.json'): json.loads(files[n])
        assert b'Combate 12' not in files[n] and b'+10%' not in files[n]
    c = json.loads(files['data/astral/loot_table/item/guantes_meteoro.json'])['pools'][0]['entries'][0]['functions'][0]['components']
    assert c['minecraft:attribute_modifiers'][0]['amount'] == .25
    assert '"auraskills:fighting":16' in c['minecraft:custom_data']
    write_zip(OUT / 'AstralRPG-Items.zip', files)
    return delta, len(original) - len(delta)


def runtime(java, server):
    original = read_zip(BASE / 'AstralDecor-server.jar', '26ef423b847e69e0af632fc64be4b2ded173dc08')
    files = dict(original)
    assert original['plugin.yml'].count(b'version: 1.24.9') == 1
    files['plugin.yml'] = original['plugin.yml'].replace(b'version: 1.24.9', b'version: 1.24.10')
    rows = json.loads(original['mesa.json'])
    matches = [r for r in rows if r['output'] == 'guantes_meteoro']
    assert len(matches) == 1 and matches[0]['requirements'] == {'auraskills:fighting': 12}
    matches[0]['requirements']['auraskills:fighting'] = 16
    # Conservar formato y todos los demas bytes de mesa.json.
    mesa = original['mesa.json'].decode('utf8')
    pattern = r'("output"\s*:\s*"guantes_meteoro".*?"auraskills:fighting"\s*:\s*)12'
    mesa, count = re.subn(pattern, r'\g<1>16', mesa, flags=re.S)
    assert count == 1 and json.loads(mesa) == rows
    files['mesa.json'] = mesa.encode('utf8')
    assert changed(original, files) == ['mesa.json', 'plugin.yml']
    write_zip(OUT / 'AstralDecor.jar', files)
    deps = [*server.joinpath('libraries').rglob('*.jar'), server / 'plugins/auraskills.jar']
    with tempfile.TemporaryDirectory(prefix='nudillos-classes-', dir=ROOT / '.local') as temp:
        classes = Path(temp)
        subprocess.run([str(java), '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-encoding', 'UTF-8',
                        '-classpath', os.pathsep.join(map(str, deps)), '-d', temp,
                        str(ROOT / 'datapack-src/runtime/AstralNudillos.java')], check=True)
        content = {'astral/' + p.name: p.read_bytes() for p in (classes / 'astral').glob('AstralNudillos*.class')}
        assert content.keys() == {'astral/AstralNudillos.class'}
        content['plugin.yml'] = ("name: AstralNudillos\nversion: 1.0.0\nmain: astral.AstralNudillos\n"
                                 "api-version: '26.1.2'\ndepend: [AstralDecor, AuraSkills]\n").encode()
        write_zip(OUT / 'AstralNudillos.jar', content)
    return ['mesa.json', 'plugin.yml']


def menus():
    result = {}
    for name in MENUS:
        p = ROOT / 'build/abrir-todo-27-11/gui_menus' / (name + '.yml')
        base = p.read_bytes()
        text = base.decode('utf8')
        # Limitar la edicion al bloque del objeto, sin normalizar el YAML completo.
        blocks = re.split(r'(?=^  \x27[^\n]+\x27:\r?$)', text, flags=re.M)
        touched = 0
        for i, block in enumerate(blocks):
            if "item_model: 'astral:guantes_meteoro'" not in block: continue
            touched += 1
            for before, after in [('+10%', '+25%'), ('Daño: &c+2.000', 'Daño del arma: &c+25%'),
                                  ('Velocidad de ataque: &f2,2', 'Velocidad: sin modificación'),
                                  ('Mucho mas dano que a mano limpia', 'Llevalos en la mano secundaria'),
                                  ('Combate 12', 'Combate 16')]:
                block = block.replace(before, after)
            assert '+25%' in block and 'Combate 16' in block
            blocks[i] = block
        assert touched == 1
        out = OUT / 'gui_menus' / p.name
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(''.join(blocks).encode('utf8'))
        result[p.name] = hashes(base)
    return result


def generate(java, server):
    OUT.mkdir(parents=True, exist_ok=True)
    protected = [ROOT / p for p in ('build/AstralRPG-Items.zip', 'build/runtime/AstralDecor.jar', 'build/AstralRPG-Textures.zip')]
    before = {p: hashes(p.read_bytes()) for p in protected}
    pack_delta, unchanged = datapack()
    jar_delta = runtime(java, server)
    menu_bases = menus()
    destinations = {'AstralDecor.jar': '/plugins/update/AstralDecor.jar',
                    'AstralNudillos.jar': '/plugins/AstralNudillos.jar',
                    'AstralRPG-Items.zip': '/world/datapacks/AstralRPG-Items.zip'}
    destinations.update({'gui_menus/' + n + '.yml': '/plugins/DeluxeMenus/gui_menus/' + n + '.yml' for n in MENUS})
    manifest = {'bases': {'AstralDecor-server.jar': hashes((BASE / 'AstralDecor-server.jar').read_bytes()),
                          'Items-server.zip': hashes((BASE / 'Items-server.zip').read_bytes()), 'menus': menu_bases},
                'decor_version': '1.24.10', 'guard_version': '1.0.0',
                'decor_changed': jar_delta, 'datapack_changed': pack_delta, 'datapack_unchanged_entries': unchanged,
                'files': {n: dict(hashes((OUT / n).read_bytes()), destination=d) for n, d in destinations.items()}}
    assert before == {p: hashes(p.read_bytes()) for p in protected}, 'Build acumulado alterado'
    (OUT / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    from deploy_nudillos_27_11 import generate as delivery
    delivery(manifest)
    print(f'Entrega aislada: {len(pack_delta)} entradas modificadas; {unchanged} intactas; clases AstralDecor intactas.')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--java', type=Path, required=True)
    p.add_argument('--server', type=Path, default=ROOT / '.local/testsrv')
    args = p.parse_args()
    generate(args.java.resolve(), args.server.resolve())
