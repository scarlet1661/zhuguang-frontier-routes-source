"""Read the actual assembly and the orthographic camera used on the prior clay plate."""
import sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01CowlCrease875.scene import assembled,overlay,prior,site
BASE='K01CowlCrease875'
OUT=HERE.parents[1]/'Automation/Evidence'/HERE.name

def assembly(after=False):
    parts,piv=assembled(True)
    if after:overlay(parts,HERE.name)
    return parts,piv

def clayray(px,py,side=1):
    target=np.array([-9.98,-side*6.02,2.83])
    direction=np.array([-1,-.79,.56]) if side==1 else np.array([-1,.86,.53])
    direction=prior.unit(direction)
    right=prior.unit(np.cross([0,0,1],direction))
    up=np.cross(direction,right)
    origin=target+26*direction+4.35/800*((px-400)*right+(239-py)*up)
    axis=np.array([1,-1,1])
    return origin*axis*100,-direction*axis

if __name__=='__main__':
    parts,piv=assembly()
    tree,labels=site.make_tree(parts,piv)
    cam=site.measure.Camera('stern')
    for xy in [(15,79),(80,99),(170,80),(196,178),(262,132),(308,141),(392,100),(480,120),(554,144),(615,131),(668,108),
               (215,191),(270,170),(343,230),(295,275),(253,50),(486,32),(68,170),(58,180),(744,115),(19,131)]:
        p,n,i,_=tree.ray_cast(*clayray(*xy))
        print('clay',xy,labels[i][:2],np.array(p).round(1),'v',round(p.y-p.z,1),'shipping',cam.project(np.array(p)).round(1))
