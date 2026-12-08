"""Reopen and photograph the six local windshield components on the isolated MAIN853 game."""
import os
from pathlib import Path
import shutil
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Flush853.client import client, art, game, detail

out=client.evidence/HERE.name
prior=client.evidence/'K01Flush853'
base=Path(game.read(prior/'selected-assets.json')['directory'])
if __name__=='__main__':
    if exe:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',exe)
    art.use_host_shell()
    with art.background_scope(out,task='K-01 recessed windshield, isolated Shipping'):
        assert game.read(prior/'playable.json')['bundleSha256']==game.digest(base/'mounted/files.json')
        dest=client.stage(flush=base,canopy='recess854')
        state='after-'+dest.name
        old='after-'+base.name
        client.shoot(state,dest/'mounted',game.read(dest/'reopen.json'),output=out,reference=prior/'shipping'/old/'1080')
        detail(dest/'mounted',output=out,state=state,previous=prior/'detail'/old)
        art.playable(dest,output=out,prior_case=prior,prefix='K01-Recess-854-')

