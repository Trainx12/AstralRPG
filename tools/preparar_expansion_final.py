"""E14: entrega acumulada y FINAL privado por deltas. Sin red ni generación de arte."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'datapack-src'))
from lore_exploracion import write_zip

FOLDERS = ['colecciones', 'arbol-minero', 'cocina', 'accesorios', 'mazmods',
           'clanes', 'lore', 'cazas', 'pesca', 'armaduras-nuevas']
MODEL_IDS = {
    'cazas': ['astral_rey_colmena', 'astral_lobo_eclipse', 'astral_senor_brasas',
              'astral_coloso_vacio', 'astral_npc_maestra_gremio'],
    'pesca': ['astral_' + s for s in ['calamar_abisal', 'anguila_electrica',
              'cangrejo_acorazado', 'serpiente_marina', 'medusa_tormenta',
              'ahogado_ancestral', 'tiburon_astral', 'salamandra_magma',
              'golem_magma_marino', 'leviatan_astral', 'tentaculo_errante']],
    'lore': ['astral_eco_primer_guardian'],
}


def read_zip(path):
    with zipfile.ZipFile(path) as z:
        if len(z.namelist()) != len(set(z.namelist())):
            raise ValueError('Entradas duplicadas: ' + str(path))
        return {n: z.read(n) for n in z.namelist() if not n.endswith('/')}


def model_delta(pack, ids):
    source = read_zip(pack)
    selected = {n: b for n, b in source.items() if n.startswith('assets/bettermodel/')
                and any('/' + i + '_' in n or '/' + i + '.' in n for i in ids)}
    for i in ids:
        if not any('/' + i + '_' in n or '/' + i + '.' in n for n in selected):
            raise ValueError('Falta modelo estable (use-obfuscation: false): ' + i)

    def refs(obj, key=''):
        if isinstance(obj, dict):
            for k, v in obj.items():
                yield from refs(v, k)
        elif isinstance(obj, list):
            for v in obj:
                yield from refs(v, key)
        elif isinstance(obj, str) and obj.startswith('bettermodel:'):
            folder, ext = ('models/', '.json') if key in ('model', 'parent') else ('textures/', '.png')
            yield 'assets/bettermodel/' + folder + obj.split(':', 1)[1] + ext

    for n, b in selected.items():
        if n.endswith('.json'):
            for target in refs(json.loads(b)):
                if target not in selected:
                    raise ValueError('Referencia fuera del delta: ' + target)
    return selected


def export_models(folder, pack):
    for id in MODEL_IDS[folder]:
        compiled_source = pack.parent / 'models' / (id + '.bbmodel')
        if not compiled_source.is_file() or compiled_source.read_bytes() != (ROOT / f'build/models/{id}.bbmodel').read_bytes():
            raise ValueError('Pack compilado desde un modelo distinto o no comprobable: ' + id)
    delta = model_delta(pack, MODEL_IDS[folder])
    out = ROOT / 'build' / folder
    write_zip(out / 'model-delta.zip', delta)
    files = read_zip(out / 'pack-delta.zip')
    # Retira solamente la compilación anterior de estos mismos modelos.
    files = {n: b for n, b in files.items() if not n.startswith('assets/bettermodel/')}
    files.update(delta)
    write_zip(out / 'pack-delta.zip', files)
    receipt = {id: hashlib.sha256((ROOT / f'build/models/{id}.bbmodel').read_bytes()).hexdigest()
               for id in MODEL_IDS[folder]}
    (out / 'modelos.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf8')


def merge(base, sha1):
    if hashlib.sha1(base.read_bytes()).hexdigest() != sha1.lower():
        raise ValueError('SHA-1 base distinto del solicitado')
    files = read_zip(base)
    if 'pack.mcmeta' not in files:
        raise ValueError('Se necesita un FINAL completo')
    changes = {}
    for folder in FOLDERS:
        delta = read_zip(ROOT / 'build' / folder / 'pack-delta.zip')
        if any(not n.startswith(('assets/astral/', 'assets/bettermodel/'))
               or '..' in n.split('/') for n in delta):
            raise ValueError('Delta fuera de los namespaces autorizados: ' + folder)
        changes.update(delta)
    # E2/E3 históricos refieren texturas fuera de item/. Ajustar sólo rutas JSON
    # y copiar sus mismos PNG al atlas, sin dibujar ni alterar un solo píxel.
    from pack_audit import relocate_model_textures
    relocate_model_textures(changes)
    files.update(changes)
    changed = set(changes)
    # E2/E3/E6 usan font explícita; E4/E5/E8/E9/E10 tienen títulos legacy en DeluxeMenus.
    name = 'assets/minecraft/font/default.json'
    font = json.loads(files[name])
    for id in ('e4', 'e5', 'e8', 'e9', 'e10'):
        ref = dict(type='reference', id='astral:' + id)
        if ref not in font['providers']:
            font['providers'].append(ref)
    files[name] = (json.dumps(font, ensure_ascii=False, indent=2) + '\n').encode('utf8')
    changed.add(name)
    # Asegura que los modelos nuevos y los cuatro retoques estén presentes.
    for folder, ids in MODEL_IDS.items():
        model_delta(ROOT / 'build' / folder / 'model-delta.zip', ids)
        receipt = json.loads((ROOT / 'build' / folder / 'modelos.json').read_text(encoding='utf8'))
        if receipt != {id: hashlib.sha256((ROOT / f'build/models/{id}.bbmodel').read_bytes()).hexdigest() for id in ids}:
            raise ValueError('Hay que recompilar los modelos de ' + folder)
    original = read_zip(base)
    assert all(files[n] == b for n, b in original.items() if n not in changed)
    return files


def menus():
    import yaml
    from armaduras_nuevas_runtime import menu_access
    out = ROOT / 'build/expansion'
    out.mkdir(exist_ok=True)
    # E5 ya acumula E4/E10/E9/E8/E7/E6/E3/E2/E1 publicados. E13 se aplica último.
    for name in ('principal', 'guia_astral'):
        body = (ROOT / f'build/pesca/{name}.yml').read_text(encoding='utf8')
        result = menu_access(body)
        data = yaml.safe_load(result)
        for id in ('e6', 'e7', 'e8', 'e9', 'e10', 'e4', 'e5', 'e13'):
            if not any(k.startswith(id + '_') for k in data['items']):
                raise ValueError('Falta acceso acumulado ' + name + ': ' + id)
        (out / (name + '.yml')).write_text(result, encoding='utf8')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for folder in MODEL_IDS:
        ap.add_argument('--modelos-' + folder, type=Path)
    ap.add_argument('--base', type=Path)
    ap.add_argument('--sha1')
    ap.add_argument('--out', type=Path)
    a = ap.parse_args()
    for folder in MODEL_IDS:
        pack = getattr(a, 'modelos_' + folder)
        if pack:
            export_models(folder, pack)
    menus()
    if a.base:
        if not a.sha1 or not a.out:
            ap.error('--base requiere --sha1 y --out')
        out = a.out.resolve()
        if not out.is_relative_to((ROOT / '.local').resolve()):
            raise ValueError('FINAL sólo dentro de .local')
        if out.exists():
            raise FileExistsError('No se pisa un FINAL existente')
        files = merge(a.base, a.sha1)
        out.parent.mkdir(parents=True, exist_ok=True)
        write_zip(out, files)
        receipt = dict(base_sha1=a.sha1, final_sha1=hashlib.sha1(out.read_bytes()).hexdigest(),
                       remote_verified=False,
                       deltas={f: hashlib.sha256((ROOT / 'build' / f / 'pack-delta.zip').read_bytes()).hexdigest() for f in FOLDERS})
        out.with_suffix('.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf8')
        print('FINAL local (contrastar base con panel antes de desplegar):', receipt['final_sha1'])


if __name__ == '__main__':
    main()
