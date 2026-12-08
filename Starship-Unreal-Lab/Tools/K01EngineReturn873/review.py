from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01EngineShell872.review import main
if __name__=='__main__':main('K01EngineShell872',HERE.name)
