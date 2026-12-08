from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from survey_zone import scene,site,KEY,HERE
parts,piv=scene()
parts[KEY]=site.fbx.batch_models(HERE/(KEY+'.fbx'),{KEY})[KEY]
tree,labels=site.make_tree(parts,piv);cam=site.measure.Camera('boarding')
for y in [620,622,624,626,628,630,632,634,636]:
    last=None;line=[]
    for x in range(1384,1440,2):
        h,n,i,d=tree.ray_cast(cam.eye,cam.ray(x+.5,y+.5));key,slot,j=labels[i]
        if slot!=last:line.append((x,slot,[round(k) for k in h]));last=slot
    print(y,line)

