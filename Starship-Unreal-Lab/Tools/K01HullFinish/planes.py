"""Remove false dents on broad, demonstrably planar painted sheets; preserve all geometry."""
import sys
from pathlib import Path
from collections import defaultdict
import numpy as np
import whole as w
from K01HullSkin950.model import f,fx

g=w.f.game
ROOT=w.OUT
BASE=Path(g.read(w.f.OUT/'selected-assets.json')['directory'])
SOURCES={'part_02484':'K01GrilleSeat988','SM_K01_ForwardShell829':'K01BoardingGrip980',
         'part_02488':'K01OuterFrame997','batch_013_part_02507':'K01Spine983'}
PAINT={'mat_0237','mat_0239','mat_0241','mat_k01port','mat_k01starboardhull','mat_k01stern',
       'K01_Ivory','K01_Sage','K01_Graphite','K01_PanelPaint','K01_SageFrame','K01_Cover'}

def smooth(key,row):
    src=Path(row['fbx'])
    assert g.digest(src)==row['sha256']
    m=f.batch_models(src,{key})[key]
    assert np.all(m['sizes']==3)
    ids=m['corners'].reshape(-1,3)
    vv=m['V']
    v=vv[ids]
    cross=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
    size=np.linalg.norm(cross,axis=1)
    n=cross/np.maximum(size[:,None],1e-15)
    old=m['N'].reshape(-1,3,3)
    new=old.copy()
    paint=np.isin(np.array(m['slots'])[m['mat']],list(PAINT)) & (size>1e-7)
    # Weld exact coincident coordinates for the adjacency query only. UV splits
    # and vertex ordering in the actual mesh are left in their original form.
    _,weld=np.unique(vv.round(6),axis=0,return_inverse=True)
    ids=weld[ids]
    faces=np.flatnonzero(paint)
    pairs=defaultdict(list)
    for i,(a,b,c) in zip(faces,ids[faces]):
        for a,b in ((a,b),(b,c),(c,a)):
            pairs[(min(a,b),max(a,b))].append(i)
    group=np.arange(len(n))
    def root(i):
        while group[i]!=i:
            group[i]=group[group[i]]
            i=group[i]
        return i
    for adjacent in pairs.values():
        if len(adjacent)==2:
            a,b=adjacent
            if m['mat'][a]==m['mat'][b] and n[a]@n[b]>.9999996:
                group[root(a)]=root(b)
    members=defaultdict(list)
    for i in faces: members[root(i)].append(i)
    regions=[]
    for ids in members.values():
        if len(ids)<2:continue
        ix=np.array(ids)
        if size[ix].sum()<.22:continue
        nf=cross[ix].sum(axis=0)
        nf/=np.linalg.norm(nf)
        corners=v[ix].reshape(-1,3)
        if np.ptp((corners-corners[0])@nf)>.0008:continue
        if np.max(np.ptp(corners,axis=0))<.5:continue
        dot=np.einsum('ijk,k->ij',old[ix],nf)
        # Only sheets where the vertex normals bend the apparent mid-panel
        # lighting. Consistently faceted or authored sweeping skins stay intact.
        if (dot<.2).any() or dot.min()>.9975 or np.ptp(dot)<.003:continue
        # Reject slender bevels: the second principal extent must exceed 12 cm.
        eig=np.linalg.eigvalsh(np.cov(corners.T))
        if eig[1]<.0036:continue
        new[ix]=nf
        regions.append(dict(triangles=len(ix),slot=m['slots'][m['mat'][ix[0]]],
                            squareMetres=round(float(size[ix].sum()*.5),3),
                            centreLocalMetres=corners.mean(axis=0).round(2).tolist(),
                            maxNormalDegrees=round(float(np.degrees(np.arccos(np.clip(dot.min(),-1,1)))),1)))
    if not regions:return None,[]
    doc=fx.read(src)
    geo=next(nd for nd in doc['top'] if nd.name=='Objects').one('Geometry')
    layer=geo.one('LayerElementNormal')
    raw=fx.value(layer.one('Normals').props[0]).reshape(-1,3)
    ind=fx.value(layer.one('NormalsIndex').props[0]).copy()
    changed=np.any(abs(new-old)>1e-9,axis=2).ravel()
    extra,rev=np.unique(new.reshape(-1,3)[changed],axis=0,return_inverse=True)
    ind[changed]=len(raw)+rev
    layer.one('NormalsIndex').props[0]=fx.array('i',ind)
    layer.one('Normals').props[0]=fx.array('d',np.r_[raw,extra].ravel())
    path=ROOT/'model'/src.name
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_bytes(fx.write_bytes(doc))
    saved=f.batch_models(path,{key})[key]
    for k in ('V','corners','sizes','mat'):assert np.array_equal(saved[k],m[k])
    assert saved['slots']==m['slots'] and all(np.array_equal(saved['UV'][k],a) for k,a in m['UV'].items())
    assert np.allclose(saved['N'],new.reshape(-1,3)) and np.array_equal(saved['N'][~changed],m['N'][~changed])
    return dict(row,fbx=str(path),baseSha256=row['sha256'],sha256=g.digest(path)),regions

def produce():
    rows,report={},{}
    for key,version in SOURCES.items():
        mount=Path(g.read(w.f.camera.ev/version/'selected-assets.json')['directory'])
        original=g.read(mount/'recipe.json')['rows'][key]
        included=g.read(BASE/'mounted/files.json')
        assert all(included.get(k)==v for k,v in g.read(mount/'bundle/files.json').items())
        row,report[key]=smooth(key,original)
        if row:rows[key]=row
    g.write(ROOT/'model/rows.json',rows)
    g.write(ROOT/'model/planes.json',report)
    print({k:len(v) for k,v in report.items()},flush=True)

if __name__=='__main__':produce()

