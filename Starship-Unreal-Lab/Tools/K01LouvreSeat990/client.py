"""Stage one shoulder mesh over MAIN989 and photograph the selected A-view."""
from pathlib import Path
import os
import shutil
import subprocess
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01RoofWalk989 import client as previous
from K01Spine983.client import mounted_parents
from K01HullSkin948.client import stage

art,game,ev=previous.art,previous.game,previous.ev
out=ev/here.name
base=Path(game.read(previous.out/'selected-assets.json')['directory'])
before=ev/'K01GrilleSeat988/study-zone06/shoulder-camera'
key='part_02488'

def bake():
    row=game.read(out/'model/manifest.json')['parts'][key]
    parents=mounted_parents(base)
    old=next(game.read(p/'recipe.json')['rows'][key] for p in parents
             if (p/'recipe.json').is_file() and key in game.read(p/'recipe.json').get('rows',{}))
    assert (old['asset'],old['sha256'])==(row['asset'],row['baseSha256'])
    row['fbx']=str(out/'model'/row['fbx'])
    return stage(prior=base,out=out,here=here,layer='z'*163+'LouvreSeat990_152_P',
                 ancestors=parents,packages=[row['asset']],extra_recipe={'rows':{key:row}},
                 native_script=ev/'K01Belly968/native_import.py')

def capture(mount):
    baseline=game.read(before/'capture_summary.json')
    output=out/'shipping'/mount.name
    config=out/'boarding-camera.json'
    game.write(config,dict(eye=baseline['localEye'],aim=baseline['localAim'],fov=baseline['fov'],
                           height=baseline['height'],poses=[dict(extension=1.,file='ground.png')]))
    if not (output/'capture_summary.json').is_file():
        subprocess.run([sys.executable,'-X','utf8',str(ev/'K01LiftDeck960/capture.py'),'capture',
                        '--obs',str(ev/'K01LiftDeck965/observer'),'--mount',str(mount/'mounted'),
                        '--config',str(config),'--out',str(output)],check=True)
    actual=game.read(output/'capture_summary.json')
    for field in ('binarySha256','seedSha256','localEye','localAim','fov','height'):
        assert actual[field]==baseline[field],field
    a,=actual['samples'];b,=baseline['samples']
    for key in ('file','camera','rotation','fov','exposure','extension','external','seated','vpWidth','vpHeight'):
        assert a[key]==b[key],key
    assert actual['mountFilesSha256']==game.digest(mount/'mounted/files.json')
    phase=game.read(output/'phase-110.json')
    assert phase['passed'] and phase['actualPackagedClient'] and not phase['personalSaveAccessed']

if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    art.use_host_shell()
    with art.background_scope(out,task='K01 four louvres on common formed saddle'):
        mount=bake()
        capture(mount)
