"""Use the exact MAIN866 after photos as the before pair for both resolutions."""
from pathlib import Path
import os, shutil, sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import client
game,art=client.game,client.art
root=client.evidence/HERE.name
prior=client.evidence/'K01HullJoints866'
base=Path(game.read(prior/'selected-assets.json')['directory'])
before=prior/'shipping'/('after-'+base.name)

def main():
    if shell:=shutil.which('pwsh.exe'):os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    art.use_host_shell()
    assert game.digest(base/'mounted/files.json')==game.read(prior/'playable.json')['bundleSha256']
    with art.background_scope(root,task='K01 whole-hull curved skin, isolated Shipping'):
        reuse=root/'reuse-other-meshes.json'
        native={}
        if reuse.exists():
            receipt=game.read(reuse)
            initial=root/'assets'/receipt['directory']
            model=game.read(HERE/'model/manifest.json')['parts']
            assert (receipt['identical']|receipt['changed'])=={k:r['sha256'] for k,r in model.items()}
            assert game.digest(initial/'mounted/files.json')==receipt['parentBundle']
            assert game.read(initial/'recipe.json')['baseMounted']==game.digest(base/'mounted/files.json')
            native.update(game.read(initial/'reopen.json'))
            dest=client.stage(flush=initial,hull_joints="arc-finish")
        else:
            dest=client.stage(flush=base,hull_joints="arcs")
        native.update(game.read(dest/'reopen.json'))
        for height in (1080,720):
            ref=before/str(height)
            assert game.read(ref/'inputs.json')['mountedSHA256']==game.digest(base/'mounted/files.json')
            client.shoot('after-'+dest.name,dest/'mounted',native,
                         output=root,reference=ref,height=height)
        art.playable(dest,output=root,prior_case=prior,prefix='K01-Hull-Arcs-867-')
if __name__=='__main__':main()

