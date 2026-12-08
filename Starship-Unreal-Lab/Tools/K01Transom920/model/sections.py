"""Recover the two cross sections where the new folded sill meets the upper frame."""
import numpy as np
from collections import defaultdict

def sections(tris,height):
    graph=defaultdict(set); coords={}
    for f in tris:
        points=[]
        for a,b in zip(f,np.roll(f,-1,axis=0)):
            if (a[2]-height)*(b[2]-height)<0:
                p=a+(b-a)*((height-a[2])/(b[2]-a[2]))
                k=tuple(p[:2].round(4));coords[k]=p;points.append(k)
        if len(points)==2 and points[0]!=points[1]:
            a,b=points;graph[a].add(b);graph[b].add(a)
    trails=[]
    while graph:
        ends=[k for k,v in graph.items() if len(v)==1]
        assert ends and all(len(v)<=2 for v in graph.values())
        p=ends[0];keys=[]
        while p in graph:
            keys.append(p)
            nexts=graph.pop(p)
            if not nexts:break
            q,=nexts;graph[q].remove(p);p=q
        seq=np.array([coords[k] for k in keys])
        if abs(seq[0,1])>abs(seq[-1,1]):seq=seq[::-1]
        trails.append(seq)
    return trails

def inner_rim(faces,height):
    from collections import Counter
    edges=Counter();value={}
    for f in faces:
        for a,b in zip(f,np.roll(f,-1,axis=0)):
            key=tuple(sorted((tuple(a[:3].round(3)),tuple(b[:3].round(3)))))
            edges[key]+=1;value[key]=(a,b)
    ends=[]
    for k,n in edges.items():
        if n!=1:continue
        a,b=value[k]
        if min(a[2],b[2])>=height or max(abs(a[1]),abs(b[1]))>213 or max(abs(a[0]+1150.75),abs(b[0]+1150.75))>2.5:continue
        if max(a[2],b[2])>height:
            p=a+(b-a)*((height-a[2])/(b[2]-a[2]))
            if a[2]>height:a=p
            else:b=p
        ends.append((a,b))
    graph=defaultdict(list);lookup={}
    for a,b in ends:
        ka=tuple(a[:3].round(3));kb=tuple(b[:3].round(3))
        graph[ka].append(kb);graph[kb].append(ka);lookup[ka]=a;lookup[kb]=b
    start,tip=sorted(k for k,v in graph.items() if len(v)==1)
    if start[1]>tip[1]:start,tip=tip,start
    path=[start];prev=None
    while path[-1]!=tip:
        p=path[-1];q,=(v for v in graph[p] if v!=prev);path.append(q);prev=p
    assert len(path)==len(lookup)
    return np.asarray([lookup[k] for k in path])

if __name__=='__main__':
    from pathlib import Path
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
    from K01Transom920.model.inspect import base
    m,row,_=base();f=np.array(m.faces);p=f[:,:,:3]
    mask=(np.array(m.slots)==7)&(p[:,:,0].max(1)<-1139)&(np.abs(p[:,:,1]).max(1)<264)
    for sec in sections(p[mask],91.35): print(len(sec),sec[:,:3].round(2).tolist())
    print('RIM',inner_rim(f[mask],91.35)[:,:3].round(2).tolist())
