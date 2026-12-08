"""Test the drawer travel against the reopened level surfaces, including its pocket collision."""
import gzip
import json
import numpy as np
from pathlib import Path

def verify(out):
    evidence=out.parent
    with gzip.open(evidence/'Locker331/map-tris.json.gz','rt') as f:baseline=json.load(f)
    changed=json.loads((out/'reload-geometry.json').read_text())
    old={'part_00240','part_00241','part_00243','part_01607','contact_0207'}
    pieces={p['name']:p['tris'] for p in baseline if not any(p['name'].startswith(k+'__') for k in old)}
    pieces.update(changed)
    origin=np.array([-929.5,229,13])
    def local(pts):
        v=np.asarray(pts)-origin
        return v[:,:,[1,0,2]]*[-1,1,1]
    # Full separating-axis test for triangles and the swept kit AABB.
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
    recipe=json.loads((evidence.parents[2]/'Starship-Interior/artifacts/gameplay-art/ART-GP-011-repair-kit-locker-v1/staging-p0/data/kit.json').read_bytes())
    # Narrow phase for the drawer guides. The handle and bumpers do not fill
    # the rectangular bounds of a kit. Test each swept triangle against each
    # authored guide box (conservative at the small bevels).
    kit=np.array(json.loads((out/'kit-local.json').read_text()))
    def sweep(tris,delta,lo,hi):
        moved=np.concatenate((tris,tris+delta),axis=1)
        q=moved[((moved.max(1)>=lo)&(moved.min(1)<=hi)).all(1)]-(lo+hi)/2
        if not len(q):return False
        edges=np.roll(q[:,:3],-1,axis=1)-q[:,:3]
        edge_list=list(edges.transpose(1,0,2))
        along=np.broadcast_to(delta,edge_list[0].shape)
        axes=[np.cross(edges[:,0],edges[:,1])]
        axes.extend(np.cross(e,along) for e in edge_list)
        axes.extend(np.cross(e,a) for e in [*edge_list,along] for a in np.eye(3))
        hit=np.ones(len(q),bool)
        for axis in axes:
            proj=np.einsum('nij,nj->ni',q,axis)
            radius=np.abs(axis)@((hi-lo)/2)
            hit&=(proj.min(1)<=radius+1e-8)&(proj.max(1)>=-radius-1e-8)
        return bool(hit.any())
    paths=[]
    for slot in recipe['locker']['slots']:
        lo,hi=np.asarray(recipe['pieces']['SM_RepairKit']['boundsCm'])+np.array(slot['kitOriginLocal'])
        for a,b in [(lo,hi+[0,0,1]),(lo+[0,0,1],hi+[48,0,1])]:
            hits=[k for k,v in pieces.items() if k!="SM_KitDrawerInsert" and intersects(local(v),a,b)]
            assert not hits,(slot['index'],hits)
        t=kit+slot['kitOriginLocal']
        for part in recipe['locker']['parts']:
            if part['name'] in ('base','base front panel'):continue
            bounds=np.asarray(part['boxCm']).reshape(3,2)
            for start,delta in [(t,[0,0,1]),(t+[0,0,1],[48,0,0])]:
                assert not sweep(start,delta,bounds[:,0],bounds[:,1]),(slot['index'],part['name'])
        paths.append(slot['index'])
    insert=local(changed['SM_KitDrawerInsert'])
    assert insert[:,:,2].min()>69 and insert[:,:,2].max()<=116.01
    # Positive control: existing rack/collider still enclose the uncut area.
    for name in ('SM_ServiceRackPocket','SM_ServiceCollisionPocket'):
        assert intersects(local(changed[name]),np.array([17,-3,54]),np.array([22,3,63])),name
    data=dict(passed=True,drawers=paths,surfaces=len(pieces),maxTravelCm=48,liftCm=1,insertBottomWorldCm=round(float(insert[:,:,2].min()+13),2),frontWorldY=205,openingCenterX=-929.5)
    (out/'clearance.json').write_text(json.dumps(data,indent=2),'utf8')
