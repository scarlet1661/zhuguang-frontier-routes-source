"""Disjoint swept intervals prove separation between independently moving doors; check remaining overlaps on triangles."""
from pathlib import Path
from itertools import combinations
exec(Path(__file__).with_name('sweep1034.py').read_text('utf8').split('\nout={}')[0])
tracks={}
for name,(pivot,axis,end) in hinges.items():
    items=[(v,f) for g,v,f,*_ in geo.values() if g==name]
    assert items
    starts=np.cumsum([0]+[len(v) for v,f in items])
    vertices=np.concatenate([v for v,f in items])
    faces=np.concatenate([f+i for i,(v,f) in zip(starts,items)])
    track=[]
    for deg in range(abs(end)+1):
        ang=math.copysign(math.radians(deg),end);c=math.cos(ang);s=math.sin(ang)
        R=np.array([[1,0,0],[0,c,-s],[0,s,c]]) if axis==0 else np.array([[c,-s,0],[s,c,0],[0,0,1]])
        pts=(vertices-pivot)@R.T+pivot
        track.append((pts.min(0),pts.max(0),R))
    tracks[name]=(vertices,faces,track)
def tree(name,i):
    vertices,faces,track=tracks[name]
    p=hinges[name][0]
    return Tree.FromPolygons(((vertices-p)@track[i][2].T+p).tolist(),faces.tolist(),all_triangles=True)
out=[]
for a,b in combinations(hinges,2):
    ta,tb=tracks[a][2],tracks[b][2]
    al,ah=[np.array([p[k] for p in ta])[:,None,:] for k in (0,1)]
    bl,bh=[np.array([p[k] for p in tb])[None,:,:] for k in (0,1)]
    gap=np.maximum(bl-ah,al-bh).max(axis=2)
    ia,ib=np.where(gap<=0)
    hits=[]
    cache={}
    for i,j in zip(ia.tolist(),ib.tolist()):
        for key in ((a,i),(b,j)):
            if key not in cache:cache[key]=tree(*key)
        if cache[a,i].overlap(cache[b,j]):hits.append([i,j])
    out.append(dict(pair=[a,b],poses=int(gap.size),separatingGapCm=float(gap.min()),triangleTests=len(ia),hits=hits))
dst.write_text(json.dumps(out,indent=2))
print('PAIRS',[(x['pair'],x['triangleTests'],len(x['hits'])) for x in out])
assert not any(x['hits'] for x in out)
