"""Measure the actual aft-facing skins of the currently mounted cumulative mesh."""
import sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from K01CowlFair881.surface import BODY, prior

def base(folder=None):
    import json,hashlib
    folder=folder or HERE.parents[1]/'K01CowlSeam882/model'
    row=json.loads((folder/'manifest.json').read_bytes())['parts'][BODY]
    src=folder/row['fbx']
    assert hashlib.sha256(src.read_bytes()).hexdigest()==row['sha256']
    raw=prior.io.source.batch_models(src,{BODY})[BODY]
    pivot=np.array(row['pivotCm'])
    points=raw['V']*[100,-100,100]+pivot
    payload=np.column_stack([points[raw['corners']],raw['N']*[1,-1,1],*raw['UV'].values()])
    mesh=prior.io.Surface()
    mesh.faces=payload[prior.io.source.triangles(raw)[:,[0,2,1]]]
    mesh.slots=np.repeat(raw['mat'],raw['sizes']-2)
    return mesh,row,list(raw['UV'])

def islands(faces, slots, slot):
    from collections import defaultdict
    xyz=faces[:,:,:3]
    selected=np.flatnonzero((slots==slot)&(xyz[:,:,0].max(1)<-1060)&
                            (np.abs(xyz[:,:,1]).max(1)<265)&(xyz[:,:,2].max(1)<85))
    vertex_faces=defaultdict(list)
    for i in selected:
        for p in xyz[i].round(3):vertex_faces[tuple(p)].append(i)
    rest=set(selected)
    while rest:
        block=[rest.pop()]
        for n in block:
            for p in xyz[n].round(3):
                kids=rest.intersection(vertex_faces[tuple(p)])
                rest.difference_update(kids);block.extend(kids)
        yield np.array(block)

if __name__ == '__main__':
    mesh, row, uv = base()
    f = np.asarray(mesh.faces)
    t = prior.tree(f)
    mats = list(row['slotAssets'])
    pos=f[:,:,:3]
    for a in islands(f,np.array(mesh.slots),8):
        xyz=pos[a].reshape(-1,3)
        if len(a)>6: print('lower graphite',len(a),xyz.min(0).round(2),xyz.max(0).round(2))
    keep=(np.array(mesh.slots)==mats.index('K01_Ivory'))&(pos[:,:,0].max(1)<-1139)&(np.abs(pos[:,:,1]).max(1)<264)&(pos[:,:,2].min(1)<91)
    from collections import Counter
    counts=Counter()
    for tri in pos[keep].round(3):
        for a,b in zip(tri,np.roll(tri,-1,axis=0)):
            counts[tuple(sorted((tuple(a),tuple(b))))]+=1
    open_edges=[np.asarray(e) for e,n in counts.items() if n==1]
    low=[a for a in open_edges if a[:,2].min()<48 and a[:,0].max()>-1146]
    print('frame',keep.sum(),'open',len(open_edges),'lower back',len(low))
    print('extremes',[(a[:,0].round(2).tolist(),a[:,1:].round(1).tolist()) for a in low[:13]])
    for h in (17,21,25,29,34,40,47,55):
        rows=pos[keep].reshape(-1,3); rows=rows[(np.abs(rows[:,1])<200)&(np.abs(rows[:,2]-h)<.7)]
        if len(rows): print('profile',h,rows.min(0).round(2),rows.max(0).round(2))
    for z in (-64,-55,-50,-40,-34,-22,-11,0,8,15,18,24,32,44,52,58,65,75,95,147,219,245,255):
        hits=[]
        for y in (0,86,124,161,190,210,225,235,247,259,270):
            p,n,i,_=t.ray_cast((-1300,y,z),(1,0,0),300)
            hits.append(f'{p.x:.1f}/{mats[mesh.slots[i]].removeprefix("K01_")}' if p else '-')
        print(z, *hits)
