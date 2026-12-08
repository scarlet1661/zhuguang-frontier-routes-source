import sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01ForePlate909.export import export
export(here,here.parent/'K01ForePlate909')
