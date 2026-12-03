"""Compatibilidad AxGraves/ClearLag sobre configuraciones reales descargadas (sin red)."""
import argparse
from copy import deepcopy
from pathlib import Path
import re

import yaml
from gameplay import GRAVES_DEATH_PRIORITY, prepare_graves_config

ROOT = Path(__file__).resolve().parents[1]


def prepare_clearlag(source):
    original = Path(source).read_bytes()
    data = yaml.safe_load(original)
    # Estas salidas son publicas: detenerse si la configuracion contiene secretos.
    if data.get('discord', {}).get('webhook-url') or data.get('web-dashboard', {}).get('token'):
        raise ValueError('La configuracion contiene datos privados; preparar la entrega fuera de build.')
    expected = deepcopy(data)
    expected['death-item-protection']['enabled'] = False
    patched, count = re.subn(
        rb'(?m)^(death-item-protection:\r?\n[ \t]+enabled:[ \t]*)true([ \t]*(?:#[^\r\n]*)?\r?$)',
        rb'\g<1>false\2', original)
    if data['death-item-protection']['enabled'] is False:
        patched = original
    elif count != 1:
        raise ValueError('No se encontro una unica opcion death-item-protection.enabled')
    if yaml.safe_load(patched) != expected:
        raise ValueError('El parche alteraria otras opciones de ClearLag')
    out = ROOT / 'build/gameplay/ClearLag/config.yml'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(patched)
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clearlag', type=Path, required=True)
    parser.add_argument('--graves', type=Path, required=True)
    args = parser.parse_args()
    if GRAVES_DEATH_PRIORITY != 'HIGHEST':
        raise ValueError('AxGraves debe conservar HIGHEST para no duplicar Alma Ligada')
    prepare_clearlag(args.clearlag)
    prepare_graves_config(args.graves)
