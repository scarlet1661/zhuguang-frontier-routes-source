import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Keel927 import clay,site
clay.render(site.OUT.parent/HERE.name)
