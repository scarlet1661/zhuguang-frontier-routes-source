"""Inputs shared by the consecutive K-01 drawer releases."""
from pathlib import Path
import sys

WORKTOP = '--worktop' in sys.argv[1:]
DISPLAY = '--display' in sys.argv[1:]
if DISPLAY:
    sys.argv.remove('--display')
if WORKTOP:
    sys.argv.remove('--worktop')
VERSION, PREVIOUS = (745, 744) if WORKTOP else (744, 742)
KEY = 'LockerWorktop745' if WORKTOP else 'LockerDrawer744'
BASE_KEY = 'LockerDrawer744' if WORKTOP else 'PumpFlanges742'
if DISPLAY:
    VERSION, PREVIOUS, KEY, BASE_KEY = 746, 745, 'LockerDisplay746', 'LockerWorktop745'
CONTAINER = 'zzzzLockerWorktop745_47_P' if WORKTOP else 'zzzzLockerDrawer744_46_P'
LAB = Path(__file__).resolve().parents[2]
OUT = LAB / 'Automation/Evidence' / KEY
BASE = OUT.parent / BASE_KEY / 'normal'
ROOT = '/Game/Wayfarer/PumpCore737/' + KEY
