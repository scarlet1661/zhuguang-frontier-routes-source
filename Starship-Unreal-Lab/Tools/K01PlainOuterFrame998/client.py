"""Remove the separate upper stripe from the boarding shoulder frame."""
from pathlib import Path
import os
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01OuterFrame997 import client as previous
from K01HullSkin946 import client as paint_source
from Workflow.resource_budget import acceptance_session

pipeline=previous.pipeline
camera,game,art=pipeline.camera,pipeline.game,pipeline.art
base=Path(game.read(previous.out/'selected-assets.json')['directory'])
out=camera.ev/here.name
old_paint=Path(game.read(paint_source.out/'selected-assets.json')['directory'])
root='/Game/K01HullSkin941/'
instance=root+'MI_part_02488_K01_SageFrame'
cheek=root+'MI_part_02479_Seam'
mat='/Game/K01Frame998/M_FrameWithoutUpperStripe'
mask='/Game/K01Frame998/T_FrameWithoutUpperStripe'
seam=paint_source.seam

def clean_mask():
    # Use the original stamping recipe, with just the groove stamp removed.
    def stamps(x,v,groove,span,fastener):
        for station in (-804.,-687.,-568.,-465.):
            fastener(station,seam.vent_height(station)+6.9)
    out.mkdir(parents=True,exist_ok=True)
    name=seam.MASK+'.png'
    assert game.digest(old_paint/name)==game.read(old_paint/'recipe.json')['png']
    with paint_source.last.exterior.reserve('texture'):
        seam.paint(old_paint,out,stamps=stamps,zone_bottom=139)

def mask_recipe():
    name=seam.MASK+'.png'
    assert game.digest(old_paint/name)==game.read(old_paint/'recipe.json')['png']
    old=np.asarray(Image.open(old_paint/name))
    new=np.asarray(Image.open(out/name))
    assert np.array_equal(old[:,:,1:],new[:,:,1:])
    y,x=np.nonzero(old[:,:,0]!=new[:,:,0])
    xs=-1260+(x+.5)*1130/2048
    zs=-60+(y+.5)*440/1024
    top=seam.vent_height(xs)
    grade=74/76
    incline=122+(xs+912)*grade+19*np.hypot(1,grade)
    curve=np.minimum(top,incline)-np.maximum(12-abs(top-incline),0)**2/48
    assert len(x)>0 and xs.min()>=-908 and xs.max()<=-451 and np.max(abs(zs-curve))<6.2
    return dict(maskPNG=str(out/name),pngSha=game.digest(out/name),changedTexels=len(x),
                paintedChannels=['shade'],originalMaterials=[root+'M_K01_ShoulderSkin',root+seam.MASK],
                frameInstances=[instance,cheek],privateMaterial=mat,privateMask=mask)

@acceptance_session()
def run():
    if not (out/(seam.MASK+'.png')).is_file():
        clean_mask()
    recipe=mask_recipe()
    stock=game.read(base/'recipe.json')['inputs']
    for path in recipe['originalMaterials']:
        native=old_paint/'native/Content'/(path[6:]+'.uasset')
        assert game.digest(native)==stock[path]
    mount=camera.stage(prior=base,out=out,here=here,layer='z'*172+'PlainOuterFrame998_161_P',
        ancestors=camera.mounted_parents(base),packages=[instance,cheek,mat,mask],
        create_packages=[mat,mask],extra_recipe=recipe)
    camera.out,camera.before=out,previous.out/'shipping'/base.name
    camera.capture(mount)
    small=out/'shipping'/mount.name/'720'
    if not (small/'capture_summary.json').is_file():
        subprocess.run([sys.executable,'-X','utf8',str(camera.ev/'K01LiftDeck960/capture.py'),'capture',
            '--obs',str(camera.ev/'K01LiftDeck965/observer'),'--mount',str(mount/'mounted'),
            '--config',str(out/'boarding-camera.json'),'--height','720','--out',str(small)],check=True)
    pipeline.prior.source.playable(out=out,sel=mount,previous_out=previous.out,prefix='K01-PlainOuterFrame998-')

if __name__=='__main__':
    if '--mask' in sys.argv:
        clean_mask()
        print(mask_recipe())
    else:
        if shell:=shutil.which('pwsh.exe'):
            os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
        art.use_host_shell()
        with art.background_scope(out,task='Remove upper inspection frame stripe'):
            run()
