"""Inspect the revised header against MAIN851 on the same packaged client."""
import os
from pathlib import Path
import shutil
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import client
from K01Canopy851.client import detail

art,game=client.art,client.game
case=client.evidence/HERE.name
prior=client.evidence/'K01Canopy851'
base=Path(game.read(prior/'selected-assets.json')['directory'])

if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    art.use_host_shell()
    with art.background_scope(case,task='K01 continuous upper windshield frame, isolated Shipping'):
        assert game.digest(base/'mounted/files.json')==game.read(prior/'playable.json')['bundleSha256']
        dest=client.stage(flush=base,canopy='brow852')
        state='after-'+dest.name
        client.shoot(state,dest/'mounted',game.read(dest/'reopen.json'),output=case,
                     reference=prior/'shipping/after-final/1080')
        detail(dest/'mounted',output=case,state=state,previous=prior/'detail/after-final')
        if '--playable' in sys.argv:
            art.playable(dest,output=case,prior_case=prior,prefix='K01-Brow-852-')
