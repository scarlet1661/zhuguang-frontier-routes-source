"""Stage A3 over the verified 894 isolation bundle."""
import os
import shutil
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import client
from K01RoofTurret842 import client as art

OUT=art.EVIDENCE/HERE.name
PRIOR=art.EVIDENCE/'K01ForeShoe894'
MODEL=HERE/'model'
game=art.game

def setup():
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    art.use_host_shell()

if __name__=='__main__':
    setup()
    base=Path(game.read(PRIOR/'selected-assets.json')['directory'])/'mounted'
    assert game.digest(base/'files.json')==game.read(PRIOR/'playable.json')['bundleSha256']
    with art.background_scope(OUT,task='Mount right forward A3 foot on isolated K01'):
        print(client.stage_rows(game.read(MODEL/'manifest.json')['parts'], MODEL, OUT, base,
                                'z'*73+'K01ForeFoot899_72_P'),flush=True)
