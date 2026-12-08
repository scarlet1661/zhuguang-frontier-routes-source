"""Identify geometry directly behind the K-01 front windscreen in an ordinary approach shot."""
from collections import Counter, defaultdict

import numpy as np
from PIL import Image

from berth_panels653 import family, module
from mine_glass_self713 import L, intersect, read, ref, ship_geometry, visible_reflections, write, xyz


def main():
    ev = L/'Automation/Evidence'
    folder = ev/'Canopy657/mine-interior'
    root = ev/'BinFold715/normal/shipping/720'
    folder.mkdir(exist_ok=True)
    panes, shell, labels, _ = ship_geometry()
    shot,photo,_,y,x,starts,_,ids = visible_reflections(root,'approach-far.png',panes,shell)
    keep = ids=='part_01822'
    starts,y,x = starts[keep],y[keep],x[keep]
    rays = starts-xyz(shot['camera'])
    rays /= np.linalg.norm(rays,axis=1,keepdims=True)
    depth = np.full(len(y),2400.)
    owners = np.full(len(y),'',dtype=object)
    scanned = {}
    def consider(pid,triangles,near,far):
        a,b=(near-starts)/rays,(far-starts)/rays
        low,high=np.minimum(a,b).max(1),np.maximum(a,b).min(1)
        indices=np.flatnonzero(np.maximum(low,.01)<=np.minimum(high,depth)+.001)
        if len(indices):
            dist,_=intersect(starts[indices],rays[indices],triangles)
            better = dist<depth[indices]
            depth[indices[better]],owners[indices[better]]=dist[better],pid
    for pid in np.unique(labels):
        tri=shell[labels==pid]
        consider(pid,tri,tri.min((0,1)),tri.max((0,1)))
    src=L/'SourceData'
    excluded=set(labels)|{p[0] for p in panes}
    parser=module('behind_pane_fbx',family/'candidate-port-section-p0/source/k1_fbx.py')
    groups=defaultdict(list)
    names={}
    ext=read(src/'runtime-bindings.json')['actors']
    active={row['actor'] for row in ext if row['kind']=='visual'}
    for base in (src,src/'RuntimeCabin'):
        for part in read(base/'import-manifest.json')['parts']:
            pid=part['id']
            names[pid]=part['sourcePath']
            if pid in excluded or part['kind']!='visual' or (base==src and pid not in active):
                continue
            a=(np.asarray(part['boundsMin'])-starts)/rays
            b=(np.asarray(part['boundsMax'])-starts)/rays
            if np.any(np.maximum(.01,np.minimum(a,b).max(1))<=np.minimum(depth,np.maximum(a,b).min(1))+.02):
                groups[base/'FBX'/part['fbx']].append(part)
    private={}
    for stage,suffix in [('Cockpit600','native/reload.json'),('Controls602','native/reload.json'),('Console603','native-r2/reload.json')]:
        source=ev/stage/suffix
        native=read(source)
        assert native['passed']
        scanned[str(source)]=ref(source)['sha256']
        for pid,row in native['meshes'].items():
            mesh,=[lod for lod in row['lods'] if lod['kind']!='old' and lod['lod']==0]
            private[pid]=np.concatenate([np.array(s['positions'])[np.array(s['indices']).reshape(-1,3)] for s in mesh['sections']])
    for path,parts in groups.items():
        meshes=parser.batch_models(path,wanted={p['id'] for p in parts})
        scanned[str(path)]=ref(path)['sha256']
        for p in parts:
            m=meshes[p['id']]
            assert (m['sizes']==3).all()
            points=m['V']*[100,-100,100]+p['origin']
            tri=private[p['id']]+p['origin'] if p['id'] in private else points[m['corners'].reshape(-1,3)]
            consider(p['id'],tri,tri.min((0,1)),tri.max((0,1)))
    hits=Counter(owners)
    ordered=hits.most_common()
    diagnostic=photo.copy()
    palette=[(184,116,62),(65,165,184),(158,120,183),(177,161,73),(89,151,101)]
    rows=[]
    luma=photo[y,x] @ np.array([.2126,.7152,.0722])
    for i,(pid,count) in enumerate(ordered):
        m=owners==pid
        rows.append(dict(id=pid,path=names.get(pid,''),pixels=count,medianDepthCm=float(np.median(depth[m])) if pid else None,
                         photoLumaP10P50P90=np.percentile(luma[m],[10,50,90]).round(1).tolist()))
        diagnostic[y[m],x[m]]=palette[i] if i<len(palette) else (80,80,80)
    Image.fromarray(diagnostic).save(folder/'first-surface-720.png')
    write(folder/'first-surface.json',dict(camera=shot,photo=ref(root/shot['file']),sources=scanned,
          sampledFrontPanePixels=len(x),firstHits=rows,firstHitWithin3M=int((depth<=300).sum()),actualPrivateLOD0=[r['id'] for r in rows if r['id'] in private],
          scope='CPU straight transmission rays up to 24 m, two-sided triangles; rest-pose source cabin with native LOD0 MAIN600/602/603. Excludes widgets, runtime hiding, light, glass shading, other LODs and runtime-only geometry. Colours indicate hit parts, not game rendering.'))
    print(rows[:12])


if __name__=='__main__':
    main()
