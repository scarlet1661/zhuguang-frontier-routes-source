"""Photograph the revised carrier over the existing B client with the same observer."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Retainer855.client import run
if __name__=='__main__':
    run(HERE.name,'K01Retainer855','glazing856','K01-Glazing-856-')

