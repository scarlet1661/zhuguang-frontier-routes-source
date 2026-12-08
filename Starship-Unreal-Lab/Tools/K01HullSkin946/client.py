"""Finish the banked entrance to the louvre in the existing shoulder material."""
from pathlib import Path
import os
import shutil
import sys
import numpy as np
from PIL import Image

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01HullSkin945 import client as last

seam, game, art = last.seam, last.game, last.art
out = last.out.parent/here.name
prior = Path(game.read(last.out/"selected-assets.json")["directory"])


def curved_seam(x,v,groove,span,fastener):
    top = seam.vent_height(x)
    grade = 74/76
    slope = 122+(x+912)*grade+seam.offset*np.hypot(1,grade)
    # Smooth minimum joins both straight offsets with matching tangents.
    blend = np.maximum(12-abs(top-slope),0)
    height = np.minimum(top,slope)-blend**2/48
    reach = np.clip((x+908)/24,0,1)*np.clip((seam.vent_end-x)/seam.fade,0,1)
    tangent = np.clip(.5+(top-slope)/24,0,1)
    gauge = np.hypot(1,grade*tangent)
    groove((v-height)/gauge,reach,2.5)
    for station in (-804.,-687.,-568.,-465.):
        fastener(station,seam.vent_height(station)+6.9)


def corner_recipe(prior,out):
    filename = seam.MASK+".png"
    with last.exterior.reserve("texture"):
        seam.paint(prior,out,stamps=curved_seam,zone_bottom=139)
        old = np.asarray(Image.open(prior/filename))
        new = np.asarray(Image.open(out/filename))
        y,x = np.nonzero(np.any(new!=old,axis=2))
        xs = -1260+(x+.5)*1130/2048
        zs = -60+(y+.5)*440/1024
        assert len(x)>0 and xs.min()>=-908 and xs.max()<=-813
        assert zs.min()>139 and zs.max()<225
    before = game.read(prior/"recipe.json")["after"]
    assert before==seam.shader(False)
    return dict(before=before,editedTexels=len(x),
                after=dict(reach="smoothstep(-908.,-884.,Q.x)*(1.-smoothstep(-455.0,-451.0,Q.x))",
                           height="cornerHeight"))


if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="MAIN946 louvre upper corner"):
        dest = last.stage(out=out,prior=prior,author=here,layer="z"*120+"K01HullSkin946_109_P",prepare=corner_recipe)
        last.prev.base.old.capture(dest,1080,output=out,reference=last.out/"shipping"/prior.name)
        last.prev.base.playable(dest,output=out,baseline=last.out,prefix="K01-HullSkin946-")
