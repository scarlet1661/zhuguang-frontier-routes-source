"""Preserve the installed MAIN333 pocket; check only its P2 neighbors and kit sweep."""
import functools,importlib.util,json
import numpy as np
from prepare import L,E,P,read,sha,write
def module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
geo=module('geo591current',P/'source/d03_geom.py')
C=read(E/'cpu.json');z=np.load(E/'expected.npz');I=L/'Automation/Evidence/Inset333'
receipt=read(I/'map-install.json');actual=read(I/'reload-geometry.json')
for name,h in receipt['assets'].items():assert sha(L/'Content/Inset333'/name)==h,name
excluded={'part_00240':'SM_ServiceRackPocket','part_00241':'SM_ServiceFacePocket','part_00243':'SM_KitDrawerInsert'}
active={k:p for k,p in C['parts'].items() if k not in excluded};assert len(active)==18
old=read(E/'contacts.json');assert old['passed']
retained=[r for r in old['pairs'] if not ({r['a'],r['b']}&(set(excluded)|{'part_01607'}))]
def vt(tr):
    v,ix=np.unique(tr.reshape(-1,3),axis=0,return_inverse=True);return v,ix.reshape(-1,3)
revised=[]
for pid,p in active.items():
    before=z[pid+'_old_p']+p['origin'];after=z[pid+'_0_p']+p['origin']
    for name,triangles in actual.items():
        t=np.array(triangles);lo=t.min((0,1));hi=t.max((0,1))
        if (after.min((0,1))>hi+1.5).any() or (after.max((0,1))<lo-1.5).any():continue
        bv,bi=vt(t);b=geo.relation(*vt(before),bv,bi);a=geo.relation(*vt(after),bv,bi)
        assert not (geo.cls(b)!='contact' and geo.cls(a)=='contact'),(pid,name,b,a)
        assert not (geo.cls(b)=='contact' and geo.cls(a)!='contact' and (a is None or a['minDistCm']>.05)),(pid,name,b,a)
        revised.append(dict(part=pid,installedNeighbor=name,before=b,after=a))
def intersects(tris,lo,hi):
    mid=(hi+lo)/2;half=(hi-lo)/2
    q=tris[((tris.max(1)>=lo)&(tris.min(1)<=hi)).all(1)]-mid
    if not len(q):return False
    edges=np.roll(q,-1,axis=1)-q
    axes=[np.cross(edges[:,0],edges[:,1])]+[np.cross(edge,axis) for edge in edges.transpose(1,0,2) for axis in np.eye(3)]
    hit=np.ones(len(q),bool)
    for axis in axes:
        proj=np.einsum('nij,nj->ni',q,axis);radius=np.abs(axis)@half
        hit&=(proj.min(1)<=radius+1e-7)&(proj.max(1)>=-radius-1e-7)
    return bool(hit.any())
recipe=read(L.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-011-repair-kit-locker-v1/staging-p0/data/kit.json')
origin=np.array([-929.5,229,13]);sweep=[]
for pid,p in active.items():
    for lod in range(3):
        t=z[pid+'_'+str(lod)+'_p']+p['origin']-origin;t=t[:,:,[1,0,2]]*[-1,1,1]
        for slot in recipe['locker']['slots']:
            lo,hi=np.asarray(recipe['pieces']['SM_RepairKit']['boundsCm'])+np.array(slot['kitOriginLocal'])
            for a,b in [(lo,hi+[0,0,1]),(lo+[0,0,1],hi+[48,0,1])]:
                assert not intersects(t,a,b),(pid,lod,slot['index'],'kit swept box overlap')
        sweep.append(dict(part=pid,lod=lod,slots=len(recipe['locker']['slots']),clear=True))
write(E/'current-compatibility.json',dict(passed=True,activeParts=list(active),excludedParts=excluded,
    installedPocketAssets=receipt['assets'],installedGeometrySHA=sha(I/'reload-geometry.json'),
    originalContactReceiptSHA=sha(E/'contacts.json'),retainedPairs=retained,revisedPairs=revised,
    kitSweep=sweep,scope='18 visual parts only. Preserve both cut pocket surfaces, cassette, original collision and retired grip. Three LODs outside the actual 1cm lift + 48cm kit withdrawal sweep.',
    originalFailure=str(E/'terminal-r1/shipping/720/phase-108.json')))
print('Installed pocket preserved:',len(active),'parts;',len(retained),'reused pairs;',len(revised),'current-neighbor pairs; three-LOD kit sweep clear.')
