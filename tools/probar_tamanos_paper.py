"""Entrada compatible del ensayo aislado de tamanos finales en Paper."""
import argparse
from pathlib import Path
from probar_jefes_tamano_final_paper import run


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--java',type=Path,required=True)
    parser.add_argument('--server',type=Path,required=True,help='Servidor fuente; el ensayo usa una copia aislada')
    args=parser.parse_args()
    run(args.java.resolve(),args.server.resolve())
