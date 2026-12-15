"""Test formed panels against the boarding kinematics. No engine, no player file.
Full triangles for the flight and covers. Explicitly report bounding proxies.
"""
from valance import *
from boarding_press import LOT
import json

def overlap(a,b,same=False):
    # SAT including axes inside the triangle plane (coplanar pair).
    ai,bi=[],[]
    lo,hi=b.min(1),b.max(1)
    for off in range(0,len(a),96):
        chunk=a[off:off+96]
        u=chunk.min(1);v=chunk.max(1)
        x,y=np.nonzero((u[:,0,None]<=hi[:,0])&(v[:,0,None]>=lo[:,0])&
            (u[:,1,None]<=hi[:,1])&(v[:,1,None]>=lo[:,1])&
            (u[:,2,None]<=hi[:,2])&(v[:,2,None]>=lo[:,2]))
        if same:
            m=x+off<y
            x,y=x[m],y[m]
        ai.extend(x+off);bi.extend(y)
    if not ai:return 0
    l,r=a[ai],b[bi]
    if same:
        legal=~np.any(np.all(l[:,:,None,:]==r[:,None,:,:],-1),(1,2))
        l,r=l[legal],r[legal]
    if not len(l):return 0
    e=np.roll(l,1,axis=1)-l
    f=np.roll(r,1,axis=1)-r
    m,n=area(l)[:,None],area(r)[:,None]
    ax=np.concatenate([m,n,np.cross(m,e),np.cross(n,f),np.cross(e[:,:,None],f[:,None,:]).reshape(len(l),9,3)],axis=1)
    p=1e-9*np.linalg.norm(ax,axis=2)
    u=ax@l.transpose(0,2,1)
    v=ax@r.transpose(0,2,1)
    return int(np.sum(np.all((u.min(2)<=v.max(2)+p)&(v.min(2)<=u.max(2)+p),1)))

def travel(aft,E,stop):
    # 1. Full sweep to let the lower flight and the telescoping cradle pass.
    # 2. Once the crate platform clears the sill, tuck to the stage-two beam.
    return -(34.-(34.-stop)*soft((E-.792)/.181))*soft((E-(.035 if aft else 0.))/.065)

def test():
    sys.path.insert(0,str(LOT/'source'))
    import live as L, design
    allparts,_=design.install(L.scene_parts())
    panels=[blank(a) for a in range(2)]
    stop=20.0
    self_hits=[overlap(p,p,True) for p in panels]
    moving=[];replaced=[]
    for k,a,t,s,exact in allparts:
        id=int(a[5:]) if a.startswith("part_") else 0
        if 690<=id<=699 or 705<=id<=714:
            replaced.append(id);continue
        if id==719:
            # 967 only replaces the aft shoe, fully outboard of x=-149.55.
            # Use the original seat triangles elsewhere instead of a single
            # 420 cm box spanning the whole open compartment.
            t=L.raw_box_world(a)
            P=L.mesh_to_ue_local(a,t)
            t=t[~((P[:,:,0].max(1)<-143)&(P[:,:,1].min(1)>290))]
            assert len(t)==194
            exact=True
        moving.append((k,a,t,s,exact))
    assert sorted(replaced)==[690,691,692,693,694,695,698,699,705,706,707,708,709,710,713,714]
    def ends(t):
        return t.min((0,1)),t.max((0,1))
    def testpose(T):
        low,high=ends(T)
        eligible=(high>=plow).all(1)&(low<=phigh).all(1)
        if not eligible.any():return False
        return overlap(surface[eligible],T)>0
    hits={};hinges={};proxies={}
    poses=np.r_[np.linspace(0,.10,51),np.linspace(.102,1.,450)]
    for E in poses:
        W,_=L.worlds(E)
        # live.worlds() starts at .10 in the artist check. The four straps
        # are children of the leaves. Repose them during the opening as well.
        for a,root in enumerate(L.B['leaves']):
            R=L.rz(math.radians(34.+travel(a,E,stop)))[:3,:3]
            o=W[root][:3,3].copy()
            for sub in L.subtree(root):
                M=W[sub]
                M[:3,:3]=R@M[:3,:3];M[:3,3]=o+R@(M[:3,3]-o)
        actors=[]
        for k,actor,t,s,exact in moving:
            # All new panel meshes share the actual parent, the static hinges
            # and the saddle are classified separately below.
            world=t@W[k][:3,:3].T+W[k][:3,3]
            tri=world[:,:,[2,0,1]]*100.
            actors.append((actor,tri,exact,*ends(tri)))
        for a,p in enumerate(panels):
            pivot=hinge(a)
            surface=(p-pivot)@turn(travel(a,E,stop)).T+pivot
            lo,hi=ends(surface)
            plow,phigh=surface.min(1),surface.max(1)
            for name,T,exact,u,v in actors:
                if np.any(u>hi) or np.any(v<lo):continue
                if not testpose(T):continue
                key=ASSETS[a]+'/'+name
                d=proxies if not exact else hinges if name in ('part_00717','part_00718','part_00702','part_00703') else hits
                d.setdefault(key,[]).append(round(float(E),4))
    def span(d):
        return {k:[min(v),max(v),len(v)] for k,v in d.items()}
    gap=panels[0][:,:,0].min()-panels[1][:,:,0].max()
    assert gap>.80
    fit=load(OUT.parent/'K01Belly967/model/fit.json')
    left=panels[1][:,:,0].min()-fit['saddleMaxX']
    assert left>1.
    lowest=lambda a:float(((panels[1]-hinge(True))@turn(-a).T+hinge(True))[:,:,2].min())
    result=dict(parkedDegrees=stop,openBottomCm=lowest(34.),parkedBottomCm=lowest(stop),selfIntersections=self_hits,seamCm=float(gap),aftRailCm=float(left),samples=len(poses),leaves=len(panels),others=len(moving),hits=span(hits),hinges=span(hinges),envelopes=span(proxies))
    print(json.dumps(result))
    assert not any(self_hits) and not hits and not proxies
    g.write(OUT/'valance-sweep.json',g.js(dict(inputs=identity(),**result)))
if __name__=='__main__':test()
