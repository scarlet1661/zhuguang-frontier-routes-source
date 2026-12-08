"""Inspect selected graphite fold lines on the final MAIN867 hull."""
from pathlib import Path
import os, shutil, sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import client
game,art=client.game,client.art
case=client.evidence/HERE.name
prior=client.evidence/'K01HullArcs867'

def inspect(case,prior,mode,prefix,*,shipping_symbols=None):
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    art.use_host_shell()
    base=Path(game.read(prior/'selected-assets.json')['directory'])
    assert game.digest(base/'mounted/files.json')==game.read(prior/'playable.json')['bundleSha256']
    with art.background_scope(case,task=case.name+' isolated Shipping'):
        out=client.stage(flush=base,hull_joints=mode)
        native=game.read(out/'reopen.json')
        for height in (1080,720):
            before=prior/'shipping'/('after-'+base.name)/str(height)
            client.shoot('after-'+out.name,out/'mounted',native,output=case,reference=before,height=height,shipping_symbols=shipping_symbols)
        art.playable(out,output=case,prior_case=prior,prefix=prefix,shipping_symbols=shipping_symbols)
if __name__=='__main__':inspect(case,prior,'fold-lines','K01-Fold-Lines-868-')
