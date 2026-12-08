from pathlib import Path
import os
import shutil
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01PumpCatch993 import client as previous

out=previous.camera.ev/here.name
base=Path(previous.game.read(previous.out/'selected-assets.json')['directory'])
if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    previous.art.use_host_shell()
    with previous.art.background_scope(out,task='K01 boarding shoulder tile outline'):
        previous.build(here,out,base,previous.out/'shipping'/base.name,previous.out,
                       'z'*167+'ShingleReach994_156_P','K01-ShingleReach994-')
