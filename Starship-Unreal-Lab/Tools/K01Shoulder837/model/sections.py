from pathlib import Path
import json,sys
from collections import Counter
import numpy as np
from mathutils import Vector
p=Path.cwd(); sys.path.insert(0,str(p/'Tools/K01Shoulder837/model'));import check as ck
geo=json.loads((ck.HERE/'geometry.json').read_bytes());oldspec=json.loads((ck.BASE/'manifest.json').read_bytes())['parts'];newspec=json.loads((ck.HERE/'manifest.json').read_bytes())['parts']
rows,_=ck.P.installed()
for k,sig in [('part_02487',-1),('part_02488',1)]:
    meshes=[ck.P.FBX.batch_models(folder/spec[k]['fbx'],{k})[k] for folder,spec in [(ck.BASE,oldspec),(ck.HERE,newspec)]]
    trees=[ck.P.M.tree(rows,{k:a}) for a in meshes]
    for title,xrange,zrange,slot in [('doorShoulder',(-445,-174),(173,317),'K01_PanelPaint'),('lid',(-530,-317),(253,355),'K01_Sage')]:
        offsets=[]
        for x in range(*xrange,3):
            for z in range(*zrange,3):
                values=[]
                for tree,labels in trees:
                    xyz,_,i,_=tree.ray_cast(Vector((x,sig*990,z)),Vector((0.,-sig,0.)))
                    if i is not None and labels[i][1]==slot:values.append(xyz.y*sig)
                if len(values)==2:offsets.append(values[1]-values[0])
        a=np.asarray(offsets)
        if len(a):
            geo[k][title+'ProfileDisplacementCm']={'maxOut':round(float(a.max()),2),'maxIn':round(float(a.min()),2),'medianAbsolute':round(float(np.median(abs(a))),2),'visibleSamplesAbove2Cm':int((abs(a)>2).sum()),'matchedSamples':len(a)}
print(geo)
(ck.HERE/'geometry.json').write_text(json.dumps(geo,indent=2),encoding='utf8')
