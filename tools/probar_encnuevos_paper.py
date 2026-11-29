"""Ensayo de los encantamientos públicos, exclusivamente en Paper local."""
import argparse
from pathlib import Path
from probar_encmagia_paper import ROOT, run

if __name__ == '__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--java',type=Path,required=True)
    ap.add_argument('--base',type=Path,default=ROOT/'.local/baston-requisito-probe/paper')
    ap.add_argument('--work',type=Path,default=ROOT/'.local/encnuevos-probe')
    ap.add_argument('--artifacts',type=Path,help='Raíz alternativa para comprobar ZIP/JAR/config aislados')
    a=ap.parse_args()
    run(a.java.resolve(),a.base.resolve(),a.work.resolve(),'EncNuevos',('astral_temple.sk','astral_regen.sk'),a.artifacts)
