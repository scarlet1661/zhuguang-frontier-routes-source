"""Capture the formed-metal transition over the verified integral surround."""
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01Retainer855.client import run

if __name__ == '__main__':
    run(HERE.name, 'K01Integral857', 'fold858', 'K01-Fold-858-')

