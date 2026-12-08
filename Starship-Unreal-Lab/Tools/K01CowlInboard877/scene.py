"""Survey the inboard end of each nozzle cowl on the actual MAIN876 assembly."""
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01CowlCrown876.scene import assembly as previous,overlay,prior,site
BASE='K01CowlCrown876'
BODY='part_02484'
OUT=HERE.parents[1]/'Automation/Evidence'/HERE.name
def assembly(after=False):
    parts,piv=previous(True)
    if after:overlay(parts,HERE.name)
    return parts,piv
def report():
    parts,piv=assembly();tree,labels=site.make_tree(parts,piv)
    for x in [-1150,-1144,-1141,-1138,-1130,-1120,-1110,-1100,-1085,-1060,-1030,-1005,-980,-965,-950]:
        line=[]
        for y in [220,242,258,265,275,285,295,305,313,316,320,324,330,335,346,357,370]:
            p,n,i,_=tree.ray_cast((x,y,490),(0,0,-1))
            line.append(str(y)+':'+(str(round(p.z))+' '+labels[i][1].replace('K01_','') if p else '-'))
        print('X',x,' '.join(line))
    cam=site.measure.Camera('stern')
    for row in [568,579,591,600,606,613,620,628,635,644]:
        line=[];prev=None
        for col in range(696,809):
            p,n,i,_=tree.ray_cast(cam.eye,cam.ray(col+.5,row+.5));lab=labels[i][:2] if p else None
            if lab!=prev:line.append((col,lab,np.round(p).astype(int).tolist() if p else None));prev=lab
        print('pixelrow',row,line)
if __name__=='__main__':report()
