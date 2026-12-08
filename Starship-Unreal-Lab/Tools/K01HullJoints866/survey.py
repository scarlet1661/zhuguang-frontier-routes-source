"""Trace visible shell joints at the two recorded whole-ship camera positions."""
from pathlib import Path
import sys,json
import numpy as np
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[1]
sys.path.insert(0,str(HERE.parent/'K01Cowl833/model'))
import measure
fbx=measure.prior.fbx

def assembly(extra=None):
    rows,parts=measure.scene()
    # Resolve the currently mounted versions of the exterior, including the
    # asymmetric doorway-side shoulder and the two separately fitted aft fairings.
    folders=['K01Cowl835','K01Shoulder837','K01Service838','K01Roof840r1',
             'K01Boarding845','K01Boarding849','K01Access850','K01Brow852',
             'K01Recess854','K01Joints865']
    if extra:
        folders.append(extra)
    pivots={k:rows.get(k,{'origin':[0,0,0]})['origin'] for k in parts}
    latest={}
    for folder in folders:
        place=HERE.parent/folder/'model'
        for key,row in json.loads((place/'manifest.json').read_bytes())['parts'].items():
            name=key[-10:] if key.startswith('batch_') else key
            latest[name]=(key,place,row)
    for name,(key,folder,row) in latest.items():
        parts[name]=fbx.batch_models(folder/row['fbx'],{key})[key]
        pivots[name]=row['pivotCm']
    return parts,pivots

def make_tree(parts,pivots):
    vertices=[];indices=[];labels=[];n=0
    for k,raw in parts.items():
        v=raw['V']*[100,-100,100]+pivots[k]
        t=raw['corners'][fbx.triangles(raw)]
        vertices.append(v);indices.append(t+n);n+=len(v)
        m=np.repeat(raw['mat'],raw['sizes']-2)
        labels.extend((k,raw['slots'][s],j) for j,s in enumerate(m))
    return BVHTree.FromPolygons(np.concatenate(vertices).tolist(),np.concatenate(indices).tolist(),all_triangles=True),labels

