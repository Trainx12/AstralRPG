"""29/11 (dueno): el equipo se gasta y aguanta 12 mazmorras; taladros y motosierras indestructibles.

Arma build/desgaste-29-11/zz-AstralRPG-Desgaste.zip: solo lo del desgaste encima del AstralRPG-Items del server
(spell/cast, upgrade/check, upgrade/desgaste*, modificadores y fichas con la Durabilidad nueva). Las fichas salen
de la copia del server (argumento) cambiando solo la linea Durabilidad, para no subir otros cambios sin terminar.
Uso: python deploy_desgaste_29_11.py <AstralRPG-Items.zip bajado del server>
"""
import copy, json, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/desgaste-29-11/zz-AstralRPG-Desgaste.zip'
EXACT = ['data/astral/function/spell/cast.mcfunction', 'data/astral/function/spell/romper.mcfunction',
         'data/astral/function/upgrade/check.mcfunction', 'data/astral/function/upgrade/desgaste.mcfunction',
         'data/astral/function/upgrade/desgaste_ficha.mcfunction', 'data/astral/function/upgrade/desgaste_ficha2.mcfunction']
PREFIX = ['data/astral/function/upgrade/desgaste/', 'data/astral/item_modifier/desgaste_']


def texto(el):
    return el.get('text', '') + ''.join(texto(e) for e in el.get('extra', []))


def lore(mod):
    return next(f['lore'] for f in mod if f['function'] == 'minecraft:set_lore')


def ficha(server, local):
    s, l = json.loads(server), json.loads(local)
    sl, ll = lore(s), lore(l)
    dl = next((e for e in ll if texto(e).startswith('Durabilidad: ')), None)
    if dl is None:
        return None
    i = next((k for k, e in enumerate(sl) if texto(e).startswith('Durabilidad: ')), None)
    if i is not None:
        if sl[i] == dl:
            return None
        sl[i] = copy.deepcopy(dl)
    else:
        # Bastones: antes no tenian la linea; va donde la pone ficha.py (antes de Velocidad/Tier del final).
        tier = max(k for k, e in enumerate(ll) if texto(e).startswith('Tier: '))
        atras = tier - ll.index(dl)
        stier = max(k for k, e in enumerate(sl) if texto(e).startswith('Tier: '))
        sl.insert(stier - atras + 1, copy.deepcopy(dl))
    return json.dumps(s, ensure_ascii=False, indent=1)


def main(server_zip):
    srv = zipfile.ZipFile(server_zip)
    loc = zipfile.ZipFile(ROOT / 'build/AstralRPG-Items.zip')
    S = {n: srv.read(n).decode('utf8') for n in srv.namelist()}
    L = {n: loc.read(n).decode('utf8') for n in loc.namelist()}
    out = {}
    for n in EXACT + [n for n in L if any(n.startswith(p) for p in PREFIX)]:
        out[n] = L[n]
    # cast y check: el server tiene que ser igual a lo local salvo las lineas del desgaste.
    for n, extra in (('data/astral/function/spell/cast.mcfunction', 3), ('data/astral/function/upgrade/check.mcfunction', 1)):
        a, b = S[n].splitlines(), L[n].splitlines()
        assert len(b) - len(a) == extra and all(x in b for x in a), n
    fichas = 0
    for n in L:
        if n.startswith('data/astral/item_modifier/ficha/') and n in S:
            nuevo = ficha(S[n], L[n])
            if nuevo:
                out[n] = nuevo
                fichas += 1
    out['pack.mcmeta'] = json.dumps({'pack': {'description': 'AstralRPG: desgaste del equipo (29/11)',
                                              **{k: v for k, v in json.loads(L['pack.mcmeta'])['pack'].items() if k != 'description'}}})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(out):
            z.writestr(n, out[n])
    print(f'{OUT} - {len(out)} archivos, {fichas} fichas con Durabilidad nueva')


if __name__ == '__main__':
    main(sys.argv[1])
