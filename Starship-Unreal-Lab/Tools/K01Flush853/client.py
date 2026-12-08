"""Photograph the flush roof-to-glass joint using the existing observers and independent save."""
import os
from pathlib import Path
import sys
import shutil
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import client
from K01Canopy851.client import detail
from K01Brow852 import client as brow
art,game=client.art,client.game
case=client.evidence/HERE.name
prior=brow.case
base=Path(game.read(prior/'selected-assets.json')['directory'])
state='after-'+base.name

if __name__=='__main__':
    if pwsh:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',pwsh)
    art.use_host_shell()
    with art.background_scope(case,task='K-01 flush canopy roof, isolated Shipping'):
        assert game.digest(base/'mounted/files.json')==game.read(prior/'playable.json')['bundleSha256']
        dest=client.stage(flush=base,canopy='flush853')
        version='after-'+dest.name
        client.shoot(version,dest/'mounted',game.read(dest/'reopen.json'),output=case,reference=prior/'shipping'/state/'1080')
        detail(dest/'mounted',output=case,state=version,previous=prior/'detail'/state)
        if '--playable' in sys.argv:
            art.playable(dest,output=case,prior_case=prior,prefix='K01-Flush-853-')
