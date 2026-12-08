"""Combina sólo arte E4 sobre el FINAL cuyo SHA-1 verificó Claude. Sin red."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import zipfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'datapack-src'))
from cazas import write_zip


def merge(base,sha1,delta):
    if hashlib.sha1(base.read_bytes()).hexdigest()!=sha1.lower():raise ValueError('SHA-1 distinto de la base instalada')
    with zipfile.ZipFile(base) as z:files={n:z.read(n) for n in z.namelist()}
    if 'pack.mcmeta' not in files:raise ValueError('La base debe ser un FINAL completo')
    with zipfile.ZipFile(delta) as z:changes={n:z.read(n) for n in z.namelist()}
    models=['astral_rey_colmena', 'astral_lobo_eclipse', 'astral_senor_brasas', 'astral_coloso_vacio', 'astral_npc_maestra_gremio']
    if any('..' in n.split('/') or not (n.startswith('assets/astral/') or n.startswith('assets/bettermodel/') and any('/'+id+'_' in n or '/'+id+'.' in n for id in models)) for n in changes):raise ValueError('Delta fuera de Astral')
    font=json.loads(files['assets/minecraft/font/default.json']);ref=dict(type='reference',id='astral:e4')
    if ref not in font['providers']:font['providers'].append(ref)
    files.update(changes);files['assets/minecraft/font/default.json']=(json.dumps(font,ensure_ascii=False,indent=2)+'\n').encode('utf8');return files


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--base',type=Path,required=True);ap.add_argument('--sha1',required=True);ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args();out=a.out.resolve()
    if not out.is_relative_to((ROOT/'.local').resolve()):raise ValueError('FINAL privado: salida dentro de .local/')
    if out.exists():raise FileExistsError('No se pisa un FINAL existente')
    files=merge(a.base,a.sha1,ROOT/'build/cazas/pack-delta.zip');out.parent.mkdir(parents=True,exist_ok=True);write_zip(out,files)
    print(out);print('SHA-1:',hashlib.sha1(out.read_bytes()).hexdigest())
