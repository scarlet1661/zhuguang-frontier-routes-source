"""Render R2 from the established inspection and reverse angles in Blender background mode."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01RoofTurret842R1 import clay as previous

previous.NEW = HERE / 'model'
previous.OUT = previous.clay.BASE / 'K01RoofTurret842R2/review/clay'
previous.main()
