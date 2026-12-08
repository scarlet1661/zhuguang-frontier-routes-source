"""Mount only the segmented retainer over the verified 854 client; capture with its cameras."""
from pathlib import Path
import os
import sys
import shutil
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Flush853.client import client,art,game,detail

def run(case_name,prior_name,canopy,prefix):
    prior=client.evidence/prior_name
    case=client.evidence/case_name
    base=Path(game.read(prior/'selected-assets.json')['directory'])
    assert game.digest(base/'mounted/files.json')==game.read(prior/'playable.json')['bundleSha256']
    if pwsh:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',pwsh)
    art.use_host_shell()
    with art.background_scope(case,task='Kestrel windshield '+case_name):
        dest=client.stage(flush=base,canopy=canopy)
        tag='after-'+dest.name
        source='after-'+base.name
        client.shoot(tag,dest/'mounted',game.read(dest/'reopen.json'),output=case,reference=prior/'shipping'/source/'1080')
        detail(dest/'mounted',output=case,state=tag,previous=prior/'detail'/source)
        client.shoot(tag,dest/'mounted',game.read(dest/'reopen.json'),output=case,reference=prior/'shipping'/source/'1080',height=720)
        art.playable(dest,output=case,prior_case=prior,prefix=prefix)

if __name__=='__main__':
    run(HERE.name,'K01Recess854','retainer855','K01-Retainer-855-')

