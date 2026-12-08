"""Load the accepted ship and locate the marked seams from the original stern camera."""
import json, sys
from pathlib import Path
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'K01HullJoints866'))
import survey

def assembly(revision=False):
    parts, pivots=survey.assembly('K01HullJoints866')
    parts.update(survey.fbx.batch_models(survey.LAB/'SourceData/FBX/batch_013.fbx',{'part_02511','part_02512'}))
    for k in ('part_02511','part_02512'):
        pivots.setdefault(k,[0,0,0])
    for folder in [HERE.parent/'K01HullArcs867/model']+([HERE/'model'] if revision else []):
        for key,row in json.loads((folder/'manifest.json').read_bytes())['parts'].items():
            short=key[-10:] if key.startswith('batch_') else key
            parts[short]=survey.fbx.batch_models(folder/row['fbx'],{key})[key]
            pivots[short]=row['pivotCm']
    return parts,pivots

if __name__=='__main__':
    parts,piv=assembly()
    tree,labels=survey.make_tree(parts,piv)
    cam=survey.measure.Camera('stern')
    for uv in [(910,523),(949,527),(976,546),(988,580),(952,565),(906,554),(1008,503),(1020,508),(985,488),(966,473),(980,603)]:
        loc,n,i,_=tree.ray_cast(Vector(cam.eye),Vector(cam.ray(*uv)))
        print('pixel',uv, labels[i],np.round(loc).astype(int).tolist())
    for x in [-835,-785,-680,-550,-445]:
        for y in [335,390,455,505,555,605]:
            o=Vector((x,y,550))
            hits=[]
            for _ in range(12):
                loc,n,i,_=tree.ray_cast(o,(0,0,-1))
                if i is None or loc.z<175:break
                hits.append((labels[i][0][-2:],labels[i][1],round(loc.z,1)))
                o=loc+Vector((0,0,-.018))
            if hits: print('section',x,y,hits)

