"""Matched full-ship photographs of the selected K-01 exterior in its isolated berth."""
from pathlib import Path
import os
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01Boarding843 import client

art,game=client.art,client.game
root=client.evidence/HERE.name
prior=client.evidence/'K01Joints865'
base=Path(game.read(prior/'selected-assets.json')['directory'])
ref=client.evidence/'K01Flush853'
reference=ref/'shipping'/('after-'+Path(game.read(ref/'selected-assets.json')['directory']).name)/'1080'

if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    art.use_host_shell()
    assert game.digest(base/'mounted/files.json')==game.read(prior/'playable.json')['bundleSha256']
    with art.background_scope(root,task='K01 boarding and aft-quarter exterior junctions, isolated Shipping'):
        if '--720' in sys.argv:
            dest=Path(game.read(root/'selected-assets.json')['directory'])
            client.shoot('before',base/'mounted',game.read(base/'reopen.json'),output=root,
                         reference=root/'shipping/before/1080',height=720)
            client.shoot('after-'+dest.name,dest/'mounted',game.read(dest/'reopen.json'),output=root,
                         reference=root/'shipping/before/720',height=720)
        elif '--before' in sys.argv:
            client.shoot('before',base/'mounted',game.read(base/'reopen.json'),output=root,reference=reference)
        else:
            dest=client.stage(flush=base,hull_joints=True)
            client.shoot('after-'+dest.name,dest/'mounted',game.read(dest/'reopen.json'),output=root,
                         reference=root/'shipping/before/1080')
            art.playable(dest,output=root,prior_case=prior,prefix='K01-Hull-Joints-866-')
