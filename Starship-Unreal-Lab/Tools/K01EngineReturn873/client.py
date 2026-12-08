from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01FoldLines868.client import inspect,client
if __name__=='__main__':inspect(client.evidence/HERE.name,client.evidence/'K01EngineShell872','engine-return','K01-Engine-Return-873-')
