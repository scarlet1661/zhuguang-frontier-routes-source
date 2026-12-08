"""Photograph the even surround on the same isolated client as the seated windscreen."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Retainer855.client import run

if __name__=='__main__':
    run(HERE.name,'K01Seat859','even860','K01-Even-860-')

