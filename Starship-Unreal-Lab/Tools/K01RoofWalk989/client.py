"""Import the fixed walkway, leaving the MAIN988 roof, moving cover and route intact."""
from pathlib import Path
import os
import shutil
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01GrilleSeat988 import client as prior
from K01Spine983.client import mounted_parents, rooftop
from K01HullSkin948.client import stage

art,game=prior.art,prior.game
ev=prior.out.parent
out=ev/here.name
base=Path(game.read(prior.out/'selected-assets.json')['directory'])

def bake():
    row=game.read(out/'model/station.json')
    old=Path(game.read(ev/'K01VentBay936/selected-assets.json')['directory'])
    active=game.read(base/'mounted/files.json')
    assert all(active.get(k)==v for k,v in game.read(old/'bundle/files.json').items())
    assert game.read(old/'recipe.json')['rows'][row['part']]['sha256']==row['baseSha256']
    # MAIN936 archived native assets grouped by package root. Adapt its location
    # to the later staging convention, preserving the actual package bytes.
    donor=out/'baseline'
    native=old/'native/K01Roof935'/(row['part']+'.uasset')
    rel=Path('Content')/(row['asset'].removeprefix('/Game/')+'.uasset')
    target=donor/'native'/rel
    target.parent.mkdir(parents=True,exist_ok=True)
    if not target.exists():os.link(native,target)
    assert game.digest(target)==game.digest(native)
    template=(ev/'K01LiftDeck958/native_import.py').read_text('utf8')
    guard='assert path=="/Game/Wayfarer/Meshes/"+name'
    assert template.count(guard)==1
    script=out/'native_import.py'
    script.write_bytes(template.replace(guard,'assert path=='+repr(row['asset'])).encode('utf8'))
    row['fbx']=str(out/'model'/row['fbx'])
    return stage(prior=base,out=out,here=here,layer='z'*162+'RoofWalk989_151_P',
        ancestors=[donor,*mounted_parents(base)],packages=[row['asset']],
        dependencies=list(row['slotAssets'].values()),extra_recipe={'rows':{row['part']:row}},native_script=script)

if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    art.use_host_shell()
    with art.background_scope(out,task='Red Kestrel roof walk to current cover'):
        for op in sys.argv[1:]:
            if op=='stage':bake();continue
            mount=Path(game.read(out/'selected-assets.json')['directory'])
            rooftop(mount,int(op),output=out,before_dir=prior.out/'shipping'/base.name/op,
                    hull_info=game.read(prior.out/'model/hatches.json'))
