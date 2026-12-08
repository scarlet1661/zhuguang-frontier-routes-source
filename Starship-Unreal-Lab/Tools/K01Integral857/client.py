"""Photograph the one-piece surround in the current isolated client."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Retainer855.client import run
if __name__=='__main__':
    run(HERE.name,'K01Glazing856','integral857','K01-Integral-857-')

