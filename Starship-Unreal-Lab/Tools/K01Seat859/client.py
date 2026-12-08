"""Capture both sides of the lower-seated Kestrel surround in the existing inspection client."""
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01Retainer855.client import run

if __name__ == '__main__':
    run(HERE.name, 'K01Fold858', 'seat859', 'K01-Seat-859-')

