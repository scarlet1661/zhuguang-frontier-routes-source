"""Mount the pressed aperture over MAIN987 and reuse its normal roof views."""
from pathlib import Path
import os
import shutil
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01RoofPetals987 import client as last
from K01Spine983.client import mounted_parents, rooftop, out as spine
from K01HullSkin948.client import stage
from K01Rail970.review import playable

game,art=last.game,last.art
out=last.ev/here.name
base=Path(game.read(last.out/'selected-assets.json')['directory'])

def bake():
    row=game.read(out/'model/hatches.json')
    donor=last.base
    original=game.read(donor/'recipe.json')['rows'][row['part']]
    assert (row['baseSha256'], row['asset'])==(original['sha256'], original['asset'])
    active=game.read(base/'mounted/files.json')
    assert all(active.get(k)==v for k,v in game.read(donor/'bundle/files.json').items())
    row['fbx']=str(out/'model'/row['fbx'])
    return stage(prior=base,out=out,here=here,layer='z'*161+'GrilleSeat988_150_P',
                 ancestors=mounted_parents(base),packages=[row['asset']],dependencies=list(row['slotAssets'].values()),
                 extra_recipe={'rows':{row['part']:row}},native_script=spine/'native_import.py')

if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    art.use_host_shell()
    with art.background_scope(out,task='K-01 pressed roof grille surround'):
        for op in sys.argv[1:]:
            if op=='stage':bake();continue
            mount=Path(game.read(out/'selected-assets.json')['directory'])
            if op in ('720','1080'):rooftop(mount,int(op),output=out,before_dir=last.out/'shipping'/base.name/op)
            elif op=='playable':playable(out=out,sel=mount,previous_out=last.out,prefix='K01-GrilleSeat988-')
            else:raise ValueError(op)
