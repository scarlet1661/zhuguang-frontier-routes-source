"""Independent boarding check. Read only the six exported OBJ files. A close
sample on the old fairing need not touch the final pressed panel or vice versa.
"""
import json,sys,math
import numpy as np
from pathlib import Path
from valance_check import overlap
from valance import OUT, blank, hinge, turn, digest, g
from valance_check import travel
from boarding_press import LOT, upright, rolled
NEW=OUT/'apron-probe/r1'
LABEL='3bec2ddfeb2dd6d32dba6d2395d2f98cfdcdb36ba04a23fdef832afe0eed496e'
ANGLE=-81.
GRIPS={345,365,426,446}
TOP={449,452}
def readouts(folder=NEW):
    root=folder/'build/parts'
    if folder==NEW:assert digest(root/'manifest.json')==LABEL
    d=json.loads((root/'manifest.json').read_text('utf8'))
    assert set(d)=={f'part_{x:05}' for x in TOP|GRIPS}
    obj={}
    for name,r in d.items():
        f=root/(name+'.obj')
        assert digest(f)==r['sha256']
        body=f.read_text('utf8').splitlines()
        v=np.asarray([s.split()[1:]for s in body if s.startswith('v ')],dtype=float)
        idx=np.asarray([s.split()[1:]for s in body if s.startswith('f ')],dtype=int)-1
        assert len(idx)==r['triangles'] and idx.min()==0 and idx.max()<len(v)
        assert np.isfinite(v).all()
        t,parts,zero,doubles=upright(v[idx])
        assert zero==doubles==0 and parts>=1,(name,zero,doubles)
        assert np.max(abs(np.array([t.min((0,1)),t.max((0,1))])-r['boundsLocalCm']))<.011
        if int(name[5:]) in GRIPS:assert parts==1
        obj[name]=t
    return d,obj


def fitted(meta,obj,L):
    # Work in the upper member's axis, never the world bounding box.
    # A 0.4 mm line-to-line tangency on the rolling side needs clearance.
    W,_=L.worlds(1.)
    for a,sign in [('part_00449',-1),('part_00452',1)]:
        k=L.by_actor[a]['_node']
        T=np.linalg.inv(W[L.B['upper']])@W[k]
        t=L.ue_local_to_mesh(a,obj[a])@T[:3,:3].T+T[:3,3]
        off=np.maximum(sign*t[:,:,0]-.726,0.)
        assert abs(off.max()-.013)<1.e-5
        t[:,:,0]-=sign*off*(1.-.0085/.013)
        t=(t-T[:3,3])@T[:3,:3]
        obj[a]=L.mesh_to_ue_local(a,t).round(5)
    import nested_carriage as guide
    for a,t in guide.kit().items():
        obj[a]=t
        meta[a]=dict(slot=L.IMPORT[a]['slots'][0],sha256=digest(Path(guide.__file__)))
    return meta,obj

def pose_parts(obj,meta=None):
    sys.path.insert(0,str(LOT/'source'))
    import live as L, design
    allparts,_=design.install(L.scene_parts())
    if meta is not None:fitted(meta,obj,L)
    fields={}
    for k,a,t,s,exact in allparts:
        num=int(a[5:]) if a.startswith('part_') else -1
        if a in obj:t=L.ue_local_to_mesh(a,obj[a]);exact=True
        if 690<=num<=699 or 705<=num<=714:continue
        if num==719:
            t=L.raw_box_world(a)
            P=L.mesh_to_ue_local(a,t)
            t=t[~((P[:,:,0].max(1)<-143)&(P[:,:,1].min(1)>290))]
            assert len(t)==194
            exact=True
        if a.endswith('RailGrip'):t=rolled(-1 if '_L_' in a else 1)[:,:,[1,2,0]]*.01
        assert a not in fields
        fields[a]=(k,t,exact)
    return L,fields

def contacts(t,u):
    low,high=t.min((0,1)),t.max((0,1))
    sel=((u.max(1)>=low)&(u.min(1)<=high)).all(1)
    if not sel.any():return False
    u=u[sel]
    low,high=u.min((0,1)),u.max((0,1))
    sel=((t.max(1)>=low)&(t.min(1)<=high)).all(1)
    return sel.any() and overlap(t[sel],u)>0

def guided(L,e,angle):
    W,st=L.worlds(e)
    guard=st['guard']
    a=math.radians(angle)*(1.-guard)+guard*(-L.ANGLE)
    twist=L.rx(-a)[:3,:3]
    for sect,choice in enumerate(L.B['railSets']):
        base=W[L.B['upper' if sect<2 else 'lower']]
        grip=choice['grip']
        W[grip][:3,3]=base[:3,:3]@(np.array([choice['x'],.025,.29])+twist[:,1]*.8)+base[:3,3]
        for k in choice['pivots']:
            pose=W[k].copy()
            rot=base[:3,:3]@twist@pose[:3,:3].T
            for sub in L.subtree(k):
                W[sub][:3,:3]=rot@W[sub][:3,:3]
                W[sub][:3,3]=pose[:3,3]+rot@(W[sub][:3,3]-pose[:3,3])
    # Actual UE compensates the running beams and carriages for Reach.
    cargo=L.MOUNT['motion_freight']
    for p in cargo['carriages']:W[p['id']][0,3]=p['anchor_x']
    for p in cargo['runners']:
        W[p['id']][0,3]=1.15+1.45*p['stage']*st['reach']
    return W

def scan(count=501,angle=-81.):
    meta,obj=readouts()
    L,f=pose_parts(obj,meta)
    panels=[(blank(i),hinge(i)) for i in range(2)]
    hashes={n:r['sha256'] for n,r in meta.items()}
    # A31 right/left cheek is intentionally seated against the hinge, ditto
    # both upper rail supports. Report them separately, never as clearance.
    seats={345:[339,332],365:[359,352],426:[420,413],446:[440,433],449:[328,409],452:[348,429],584:[596],587:[639,682],590:[596],593:[639,685]}
    pairs=[(a,b) for a in obj for b in f if (b not in obj or b>a)]
    base=list(f)
    indices=np.array([(base.index(a),base.index(b))for a,b in pairs])
    hits={};bonds={};proxies={}
    for e in np.linspace(0,1,count):
        W=guided(L,e,angle)
        for i,root in enumerate(L.B['leaves']):
            R=L.rz(math.radians(34.+travel(i,e,20.)))[:3,:3]
            o=W[root][:3,3].copy()
            for sub in L.subtree(root):
                M=W[sub];M[:3,:3]=R@M[:3,:3];M[:3,3]=o+R@(M[:3,3]-o)
        cloud={}
        for a,(k,t,_) in f.items():
            cloud[a]=t@W[k][:3,:3].T+W[k][:3,3]
        bounds=np.array([[v.min((0,1)),v.max((0,1))] for v in cloud.values()])
        lo,hi=bounds[:,0],bounds[:,1]
        x,y=indices.T
        active=((hi[x]>=lo[y])&(lo[x]<=hi[y])).all(1)
        for ix in np.flatnonzero(active):
            a,b=pairs[ix]
            if b.startswith('part_') and int(b[5:]) in seats.get(int(a[5:]),()) and a+'/'+b in bonds:continue
            if contacts(cloud[a],cloud[b]):
                r=hits if f[b][2] else proxies
                if b.startswith('part_') and int(b[5:]) in seats.get(int(a[5:]),()):r=bonds
                r.setdefault(a+'/'+b,[]).append(e)
        for j,(m,p) in enumerate(panels):
            raw=((m-p)@turn(travel(j,e,20.)).T+p)[:,:,[1,2,0]]*.01
            for a in obj:
                if contacts(cloud[a],raw):hits.setdefault(a+'/leaf'+str(j),[]).append(e)
    def pack(d):return {a:[round(float(min(b)),5),round(float(max(b)),5),len(b)] for a,b in d.items()}
    print('hits',pack(hits),'proxies',pack(proxies),'seats',len(bonds))
    out=dict(sha256=hashes,poses=count,angle=angle,hits=pack(hits),proxies=pack(proxies),seats=pack(bonds))
    if count>=501:g.write(OUT/'gangway-sections.json',g.js(out))
    return out
if __name__=='__main__':
    result=scan(int(sys.argv[1]) if len(sys.argv)>1 else 501,float(sys.argv[2]) if len(sys.argv)>2 else -81.)
    assert not result['hits'] and not result['proxies']
