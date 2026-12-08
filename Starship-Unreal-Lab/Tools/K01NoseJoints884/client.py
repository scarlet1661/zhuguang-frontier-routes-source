"""Capture the isolated exterior on the original boarding and forward-oblique views."""
from pathlib import Path
import sys,os,shutil
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01FoldLines868.client import client,art,game
from K01Canopy851.client import detail
CASE=client.evidence/HERE.name
BASE=client.evidence/'K01NoseCheek883'
if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    art.use_host_shell()
    base=Path(game.read(BASE/'selected-assets.json')['directory'])
    assert game.digest(base/'mounted/files.json')==game.read(BASE/'playable.json')['bundleSha256']
    with art.background_scope(CASE,task='K01 zone 13 joint fit · isolated shipping'):
        if '--before' in sys.argv:
            detail(base/'mounted',output=CASE,state='before')
        else:
            out=client.stage(flush=base,hull_joints='nose-joints')
            native=game.read(out/'reopen.json')
            for h in (1080,720):
                client.shoot('after-'+out.name,out/'mounted',native,output=CASE,reference=BASE/'shipping'/('after-'+base.name)/str(h),height=h)
            detail(out/'mounted',output=CASE,state='after-'+out.name,previous=CASE/'detail/before')
            art.playable(out,output=CASE,prior_case=BASE,prefix='K01-Nose-Joints-884-')

