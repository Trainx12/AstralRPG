"""Entrega aislada 28/11: jefes que pegan de lejos (y mas al que tiene baston), Nigromante/Escudero y oleadas de la Cumbre.

Parte de las copias del SERVIDOR (bajadas a .local/jefes-lejos-28-11/server) y cambia solo lo de esta tarea:
- mobs/astral.yml y mobs/santuario.yml (privados / con cambios sin subir): parche por lineas en los bloques de jefes.
- skills/astral.yml: disparo mas seguido y rapido + metaskills nuevas de mobs/jefes_combate.py.
- mobs/{bosque,cumbre,forja,mazmorra,tumba,fosa,tanda3b}.yml y skills/tanda3b.yml: el build local (solo difiere en esto).
- datapack: tanda2/cumbre/* del build local + 2 lineas en loop/t20 (etiqueta astral.mago).
Uso: python deploy_jefes_lejos_28_11.py  -> build/jefes-lejos-28-11/
"""
import hashlib
import re
import shutil
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from mobs import jefes_combate as jc  # noqa: E402

BASE = ROOT / '.local/jefes-lejos-28-11/server'
OUT = ROOT / 'build/jefes-lejos-28-11'
DIRECTOS = {'mobs': ['bosque', 'cumbre', 'forja', 'mazmorra', 'tumba', 'fosa', 'tanda3b', 'cavernas', 'vacio'], 'skills': ['tanda3b']}
DISPARO = re.compile(r'^(\s*- )skill\{s=AST_JEFE_DISPARO_(\w+)\} @PlayersInRing\{min=4;max=48\} ~onTimer:40$')


def parche_mobs(text):
    out, model, n = [], None, 0
    for line in text.splitlines():
        m = DISPARO.match(line)
        if m:
            model = m[2]
            line = line.replace('~onTimer:40', f'~onTimer:{jc.DISPARO_CADA}').replace('min=4;max=48', f'min={jc.DISPARO_MIN};max={jc.DISPARO_MAX}')
        out.append(line)
        if model and line.strip() == '- skill{s=AST_JEFE_SALTO} @target ~onTimer:40':
            pre = line[:len(line) - len(line.lstrip())]
            out += [f'{pre}- {x}' for x in jc.distancia(model)]
            model = None; n += 1
        if line.strip() == 'astral_santuario_trainx:':
            out.append('__TRAINX__')
    text = '\n'.join(out) + '\n'
    if '__TRAINX__' in text:
        # El castigo de lejos va como primeras skills de Trainx (el resto de su bloque queda igual).
        i = text.index('__TRAINX__\n'); text = text.replace('__TRAINX__\n', '', 1)
        j = text.index('  Skills:\n', i) + len('  Skills:\n')
        text = text[:j] + ''.join(f"  - '{x}'\n" for x in jc.distancia('astral_trainx')) + text[j:]
        n += 1
    return text, n


def bloques(yaml_text):
    """{clave: texto del bloque} de un yml de MythicMobs con claves de primer nivel."""
    out, key = {}, None
    for line in yaml_text.splitlines(keepends=True):
        if line and not line[0].isspace() and line.rstrip().endswith(':') and not line.startswith('#'):
            key = line.rstrip()[:-1]; out[key] = line
        elif key:
            out[key] += line
    return out


def parche_skills(text):
    text = text.replace('\r\n', '\n')
    nuevos = bloques(jc.metaskills())
    actuales = bloques(text)
    for key in [k for k in actuales if k.startswith('AST_JEFE_')]:
        assert key in nuevos, key
        text = text.replace(actuales[key], nuevos[key], 1)
    # 28/11: Yeti de la Cumbre mas chico (mobs/tamanos.py SPECIAL); el bloque sale del build local.
    local = bloques((ROOT / 'build/mythicmobs/skills/astral.yml').read_text(encoding='utf8'))
    k = 'AST_MODEL_astral_yeti_cumbre'
    text = text.replace(actuales[k], local[k], 1)
    extra = [b for k, b in nuevos.items() if k not in actuales]
    return text.rstrip('\n') + '\n' + ''.join(extra), len(extra)


def datapack(base_zip, local_zip, dest):
    a, b = zipfile.ZipFile(base_zip), zipfile.ZipFile(local_zip)
    nuevos = {n: b.read(n) for n in b.namelist() if '/function/tanda2/cumbre/' in n}
    t20 = 'data/astral/function/loop/t20.mcfunction'
    old = a.read(t20).decode('utf8')
    extra = [l for l in b.read(t20).decode('utf8').splitlines() if 'astral.mago' in l]
    assert len(extra) == 2 and 'astral.mago' not in old
    sched = 'schedule function astral:loop/t20 20t replace\n'
    assert sched in old
    nuevo_t20 = old.replace(sched, '\n'.join(extra) + '\n' + sched, 1)
    cambiadas = []
    with zipfile.ZipFile(dest, 'w', zipfile.ZIP_DEFLATED) as z:
        for info in a.infolist():
            data = a.read(info.filename)
            if info.filename == t20:
                data = nuevo_t20.encode('utf8')
            elif info.filename in nuevos:
                data = nuevos.pop(info.filename)
            elif '/function/tanda2/cumbre/' in info.filename:
                raise SystemExit('sobra en la base: ' + info.filename)
            if data != a.read(info.filename):
                cambiadas.append(info.filename)
            z.writestr(info, data)
        for n, data in sorted(nuevos.items()):
            z.writestr(n, data); cambiadas.append(n)
    return cambiadas


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / 'mobs').mkdir(parents=True); (OUT / 'skills').mkdir()
    for f in ('astral', 'santuario'):
        text, n = parche_mobs((BASE / f'mobs/{f}.yml').read_text(encoding='utf8').replace('\r\n', '\n'))
        (OUT / f'mobs/{f}.yml').write_text(text, encoding='utf8', newline='\n')
        print(f'mobs/{f}.yml: {n} jefes')
    text, n = parche_skills((BASE / 'skills/astral.yml').read_text(encoding='utf8'))
    (OUT / 'skills/astral.yml').write_text(text, encoding='utf8', newline='\n')
    print(f'skills/astral.yml: {n} metaskills nuevas')
    for sub, names in DIRECTOS.items():
        for f in names:
            shutil.copy2(ROOT / f'build/mythicmobs/{sub}/{f}.yml', OUT / f'{sub}/{f}.yml')
    cambios = datapack(BASE / 'AstralRPG-Items.zip', ROOT / 'build/AstralRPG-Items.zip', OUT / 'AstralRPG-Items.zip')
    print(f'datapack: {len(cambios)} entradas cambiadas')
    import yaml
    for p in sorted(OUT.rglob('*.yml')):
        yaml.safe_load(p.read_text(encoding='utf8'))
        print(p.relative_to(OUT), hashlib.sha1(p.read_bytes()).hexdigest()[:10])
    print('AstralRPG-Items.zip', hashlib.sha1((OUT / 'AstralRPG-Items.zip').read_bytes()).hexdigest())


if __name__ == '__main__':
    main()
