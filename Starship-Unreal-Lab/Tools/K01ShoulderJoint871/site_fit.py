"""Inspect both sides of the coloured seam on the assembled MAIN870 hull."""
import sys,json
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ShoulderLanding870 import site
from K01ShoulderLanding870.model.build import islands
from mathutils import Vector

def assembly(revision=False):
    parts,piv=site.assembly(True)
    if revision:
        folder=HERE/'model'
        for key,row in json.loads((folder/'manifest.json').read_bytes())['parts'].items():
            parts[key]=site.survey.fbx.batch_models(folder/row['fbx'],{key})[key]
    return parts,piv

def probe():
    parts,piv=assembly()
    tree,labels=site.survey.make_tree(parts,piv)
    cam=site.survey.measure.Camera('stern')
    for y in (520,530,540,550,560,570,580,590,595,600,605,610):
        row=[]
        for x in range(859,1021):
            hit,n,i,_=tree.ray_cast(Vector(cam.eye),Vector(cam.ray(x+.5,y+.5)))
            k,s,j=labels[i]
            code=k[-2:]+':'+s.replace('K01_','')
            if not row or row[-1][1]!=code:row.append((x,code,np.round(hit).astype(int).tolist()))
        print(y,row)
    hull=site.survey.make_tree({'part_02484':parts['part_02484']},piv)
    for y in (460,476,500,520,540,560,580,595,605,615,622,625,630,634,638,641):
        traces=[]
        for x in np.arange(-972.,-790.,.5):
            h,n,i,_=hull[0].ray_cast((x,y,450.),(0,0,-1))
            if i is not None and h.z>200:traces.append((x,round(h.z,1),hull[1][i][1]))
        print('WHITE',y,traces[-1:] if traces else [],traces[len(traces)//2:len(traces)//2+1])
    for y in (320,345,380,420,460,500,540,560,580,595,605,615,625,634,638,641,644,648):
        line=[]
        for x in np.arange(-965.,-739.,1):
            h,n,i,_=tree.ray_cast((x,y,465.),(0,0,-1))
            if i is None:continue
            k,s,j=labels[i]
            code=k[-2:]+':'+s.replace('K01_','')
            if not line or line[-1][1]!=code:line.append((int(x),code,round(h.z,1)))
        print('section',y,line)

if __name__=='__main__':probe()
