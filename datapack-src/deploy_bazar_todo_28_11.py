"""Bazar 1.5.0 (28/11): pestana Todo + Bosque y Oceano juntos. FINAL = pack que sube la tarea 04:40 del 29/11
(gacha-nucleo-28-11, 1c8ff48f) + solo la fuente/glifos del inicio del Bazar. Sin red."""
import hashlib
import zipfile

from terceros import privado
import deploy_bazar_categorias_27_11 as D

BASE = privado() / 'build/entregas/gacha-nucleo-28-11/AstralRPG-Textures.zip'
BASE_SHA = '1c8ff48f58255b20cf5954351248c320250d00c8'
OUT = privado() / 'build/entregas/bazar-todo-28-11'


def main():
    assert hashlib.sha1(BASE.read_bytes()).hexdigest() == BASE_SHA, 'FINAL base incorrecto'
    OUT.mkdir(parents=True, exist_ok=True)
    final = OUT / 'AstralRPG-Textures.zip'
    with zipfile.ZipFile(BASE) as src, zipfile.ZipFile(final, 'w') as dst:
        delta = D.change(src.namelist(), src)
        for n in src.namelist():
            if n not in delta:
                dst.writestr(src.getinfo(n), src.read(n))
        for n, payload in sorted(delta.items()):
            if payload is not None:
                info = zipfile.ZipInfo(n, (2026, 11, 28, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED
                dst.writestr(info, payload)
    with zipfile.ZipFile(BASE) as before, zipfile.ZipFile(final) as after:
        a, b = set(before.namelist()), set(after.namelist())
        changed = a ^ b
        changed |= {n for n in a & b if before.read(n) != after.read(n)}
    assert changed and all(n == D.FONT or n.startswith(D.PREFIX) for n in changed), changed
    sha = hashlib.sha1(final.read_bytes()).hexdigest()
    (OUT / 'pack.sha1').write_text(sha + '\n', encoding='utf8')
    print('FINAL', final, '\nSHA-1', sha, '\nDelta:', sorted(changed))


if __name__ == '__main__':
    main()
