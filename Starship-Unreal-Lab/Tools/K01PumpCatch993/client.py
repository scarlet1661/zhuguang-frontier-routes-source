from pathlib import Path
import os
import shutil
import subprocess
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01ShoulderWrap992 import client as prior
from Workflow.resource_budget import acceptance_session

art,game,camera=prior.art,prior.game,prior.camera
out=camera.ev/here.name
base=Path(game.read(prior.out/'selected-assets.json')['directory'])
before=Path(game.read(prior.source.out/'selected-assets.json')['directory'])

def run():
    build(here,out,base,prior.source.out/'shipping'/before.name,prior.out,
          'z'*166+'PumpCatch993_155_P','K01-PumpCatch993-')

@acceptance_session()
def build(here,out,base,reference,previous_out,layer,prefix):
    key=camera.key
    row=game.read(out/'model/manifest.json')['parts'][key]
    assert row['baseSha256']==game.read(base/'recipe.json')['rows'][key]['sha256']
    row['fbx']=str(out/'model'/row['fbx'])
    mount=camera.stage(prior=base,out=out,here=here,layer=layer,
        ancestors=camera.mounted_parents(base),packages=[row['asset']],extra_recipe=dict(rows={key:row}),
        native_script=camera.ev/'K01Belly968/native_import.py')
    camera.out,camera.before=out,reference
    camera.capture(mount)
    small=out/'shipping'/mount.name/'720'
    if not (small/'capture_summary.json').is_file():
        subprocess.run([sys.executable,'-X','utf8',str(camera.ev/'K01LiftDeck960/capture.py'),'capture',
                        '--obs',str(camera.ev/'K01LiftDeck965/observer'),'--mount',str(mount/'mounted'),
                        '--config',str(out/'boarding-camera.json'),'--height','720','--out',str(small)],check=True)
    prior.source.playable(out=out,sel=mount,previous_out=previous_out,prefix=prefix)

if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    art.use_host_shell()
    with art.background_scope(out,task='K01 service cap fixed latch receiver'):
        run()
