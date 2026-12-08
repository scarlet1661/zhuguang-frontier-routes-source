"""Mount the privately cooked K-01 frame and reuse the earlier oblique Shipping camera."""
from pathlib import Path
import os
import shutil
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Flush853.client import client,art,game,detail

if __name__=='__main__':
    prior=client.evidence/'K01Rim864'
    out=client.evidence/HERE.name
    base=Path(game.read(prior/'selected-assets.json')['directory'])
    assert game.digest(base/'mounted/files.json')==game.read(prior/'playable.json')['bundleSha256']
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    art.use_host_shell()
    with art.background_scope(out,task='K-01 frame mounting transitions, MAIN864 reference, isolated Shipping'):
        dest=client.stage(flush=base,canopy='joints865')
        detail(dest/'mounted',output=out,state='after-'+dest.name,previous=prior/'detail'/('after-'+base.name))
        art.playable(dest,output=out,prior_case=prior,prefix='K01-Joints-865-')
