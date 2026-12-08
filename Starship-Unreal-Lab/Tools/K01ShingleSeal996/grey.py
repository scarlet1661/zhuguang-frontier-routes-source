from pathlib import Path
import runpy

here=Path(__file__).resolve().parent
runpy.run_path(str(here.parent/'K01ShingleEdge996/grey.py'),init_globals={'stage':here.name})
