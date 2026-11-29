"""Guia Astral nueva (28-29/11): FINAL = ultimo FINAL + fondos del indice nuevo (Mochilas, Terrenos, Gemas, Novedades).

Uso: python deploy_guia_nueva.py [--base <FINAL.zip>]
Solo cambia/agrega texturas assets/astral/textures/font/guia_astral/* y assets/minecraft/font/default.json.
"""
import argparse
import hashlib
from deploy_guia_esc import rewrite
from deploy_guia_cofre import change
from final_base import select_base
from terceros import privado

OUT = privado() / 'build/entregas/guia-nueva-29-11'

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--base')
    args = ap.parse_args()
    base = select_base(output=OUT, explicit=args.base)
    OUT.mkdir(parents=True, exist_ok=True)
    final = OUT / 'AstralRPG-Textures.zip'
    rewrite(base, final, change)
    sha = hashlib.sha1(final.read_bytes()).hexdigest()
    (OUT / 'pack.sha1').write_text(sha + '\n')
    print('base', base)
    print('FINAL', final, sha)
