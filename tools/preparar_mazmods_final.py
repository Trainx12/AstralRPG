"""Combina sólo los assets E8 existentes sobre el FINAL cuyo hash se verificó en el servidor. No sube a R2."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'datapack-src'))
from mazmods import write_zip


def merge(base,sha1,delta):
    if hashlib.sha1(base.read_bytes()).hexdigest()!=sha1.lower():raise ValueError('SHA-1 no coincide con el FINAL verificado')
    with zipfile.ZipFile(base) as z:files={n:z.read(n) for n in z.namelist()}
    if 'pack.mcmeta' not in files:raise ValueError('No es un FINAL completo')
    with zipfile.ZipFile(delta) as z:change={n:z.read(n) for n in z.namelist()}
    if any(not n.startswith('assets/astral/') for n in change):raise ValueError('Delta fuera del espacio Astral')
    default='assets/minecraft/font/default.json';font=json.loads(files.get(default,b'{"providers":[]}'))
    # Los proveedores previos y sus glifos permanecen intactos. Un reference nuevo sólo si falta.
    reference=dict(type='reference',id='astral:e8')
    if reference not in font['providers']:font['providers'].append(reference)
    files.update(change);files[default]=(json.dumps(font,ensure_ascii=False,indent=2)+'\n').encode('utf8')
    return files


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--base-final',type=Path,required=True);ap.add_argument('--base-sha1',required=True)
    a=ap.parse_args();files=merge(a.base_final,a.base_sha1,ROOT/'build/mazmods/pack-delta.zip')
    target=ROOT/'.local/terceros/AstralRPG-privado/build/entregas/e8-mazmorras/AstralRPG-Textures-FINAL.zip'
    write_zip(target,files);print(str(target));print('SHA-1:',hashlib.sha1(target.read_bytes()).hexdigest())
