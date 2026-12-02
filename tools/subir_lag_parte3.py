"""Subida oficial de esta entrega, sin comandos de consola, recargas ni reinicios.

Simula por defecto. Exige respaldo previo y evita pisar un JAR pendiente ajeno.
"""
import argparse
import json
import sys
from pathlib import Path
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'datapack-src'))
from deploy_lag_parte3 import FILES, PRIVATE, sha, generate


def run(yes=False):
    for local, remote in FILES:
        print(local, '->', remote, sha(ROOT / local))
    if not yes:
        print('Simulacion; sin red ni lectura de claves.')
        return
    from empower_api import Client
    from credenciales_locales import fields, require
    client = Client(require(fields('Clave de API del panel'), 'Clave'))
    # Antes de mutar: verificar todos los originales y cualquier actualizacion pendiente.
    for local, remote in FILES:
        name = Path(local).name
        active = remote.replace('/plugins/update/', '/plugins/')
        previous = PRIVATE / 'antes' / name
        if not previous.is_file():
            raise RuntimeError('Falta respaldo previo: ' + name)
        snapshot = PRIVATE / 'preflight' / name
        client.download(active, snapshot)
        if sha(snapshot) != sha(previous):
            raise RuntimeError('Cambio remoto desde el respaldo: ' + name)
    try:
        pending = json.loads(client.request('GET', '/files/list?directory=/plugins/update'))
    except HTTPError as error:
        if error.code != 404:
            raise
        pending = {'data': []}
        client.request('POST', '/files/create-folder', json.dumps({'root': '/plugins', 'name': 'update'}).encode())
    if any(e['attributes']['name'] == 'AstralDecor.jar' for e in pending['data']):
        staged = PRIVATE / 'antes' / 'update-AstralDecor.jar'
        client.download('/plugins/update/AstralDecor.jar', staged)
        allowed = {sha(ROOT / 'build/runtime/AstralDecor.jar'), sha(PRIVATE / 'antes/AstralDecor.jar')}
        if sha(staged) not in allowed:
            raise RuntimeError('Hay otra version pendiente de AstralDecor; no se reemplazo.')
    for local, remote in FILES:
        path = ROOT / local
        client.upload(path, str(Path(remote).parent).replace('\\', '/'))
        receipt = PRIVATE / 'verificado' / path.name
        client.download(remote, receipt)
        if sha(path) != sha(receipt):
            raise RuntimeError('No coincide la descarga remota: ' + path.name)
        print('SHA-256 remoto verificado:', remote, sha(receipt))
    generate()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--yes', action='store_true')
    args = parser.parse_args()
    try:
        run(args.yes)
    except RuntimeError as error:
        parser.exit(1, str(error) + '\n')
    except Exception:
        parser.exit(1, 'Fallo de acceso/subida; detalles privados omitidos. Revisar recibos antes de reintentar.\n')
