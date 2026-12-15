"""Clearances in the real station source, starting from the hangar apron.
Compare an independent walk survey against both the skin and UE contacts.
No flight or pawn simulation. Dimensions are metres in berth coordinates.
"""
import sys, json
import numpy as np
from sunrise import geometry, CACHE
from orbit_verify import cut,extent
from quay_factory import hall,rail_plant

def walk():
    NE=np.sqrt(.5)
    a=np.array([NE,NE,0.])
    t=np.array([-NE,NE,0.])
    hub=np.array([-326.,-88.,23.34])+290.*a
    x,y,z=-63.,-11.4,-1.56
    pts=[(-44.,y,-1.63),(-49.2,y,-1.63),(-49.6,y,z),(x,y,z)]
    for i in range(4):
        x-=5.04;z+=2.49;pts.append((x,y,z))
        x-=1.68;pts.append((x,y,z))
    pts.extend([(-109.,y,z),(hub[0],y,z)])
    for y in [33.70,79.98]:
        pts.append((hub[0],y,z))
        for j in range(3):
            y+=5.04;z+=2.49;pts.append((hub[0],y,z))
            y+=1.68;pts.append((hub[0],y,z))
    assert abs(z-hub[2])<1e-5
    pts.extend([hub,hub+a*37.47,hub+a*57.65,hub+a*57.65+t*2.6,hub+a*59.15+t*2.6])
    return [np.asarray(pts),np.array([pts[12],[-126.,-11.4,8.4],[-126.,.68,8.4],[-128.3,.68,8.4]]),
            np.array([[hub[0],-5.75,8.4],[-111.15,-5.75,8.4],[-110.684,-5.73,8.4],[-110.684,5.08,8.4]])]

def axes(a):
    b=np.cross([0,0,1],a);b/=np.linalg.norm(b)
    return np.column_stack((a,b,np.cross(a,b)))

def trace(parts,eye,to):
    m=np.array(eye);delta=np.array(to)-m
    def test(arr):
        lo=arr.min(1);hi=arr.max(1)
        a=arr[((lo<=np.maximum(m,to))&(hi>=np.minimum(m,to))).all(1)]
        if not len(a):return np.empty((0,))
        orig,b,c=a.transpose(1,0,2);e=b-orig;f=c-orig;d=m-orig
        p=np.cross(delta,f);q=np.cross(d,e)
        def dot(u,v):return np.einsum('ij,ij->i',u,v)
        det=dot(e,p)
        with np.errstate(divide='ignore',invalid='ignore'):
            u=dot(d,p)/det;v=(q@delta)/det;t=dot(f,q)/det
            return t[(np.abs(det)>1e-9)&(u>=-1e-6)&(v>=-1e-6)&(u+v<=1.0000001)&(t>0)&(t<1)]
    ans={}
    for name,arr in parts.items():
        hits=np.unique(np.round(test(arr),5))
        if len(hits):ans[name]=(m[0]+hits*delta[0]).round(3).tolist()
    return ans

def window_view(soups,labels):
    # Do not include a virtual ship: these sightlines terminate BEFORE
    # the pressure door. The door controls what can be seen beyond it.
    scene={k:soups[k] for k in labels}
    pane=scene.pop('panes')
    count=0
    for y in [-6.42,-2.58,1.25,5.08]:
        for z in [9.96,10.12]:
            origin=[-110.684,y,z]
            # Check the full height at standing eye level, including the
            # frame that once cut across the windows above the rollers.
            for end in [[-49.,0.,2.3],[-78.,-3.94,-.6],[-78.,4.23,-.6],
                        [-49.,y,z],[-49.,0.,9.75],[-49.,10.,10.36],
                        [-49.,-.8,13.25],[-66.,12.3,12.95]]:
                visible=trace(scene,origin,end)
                assert not visible,(origin,end,visible)
                glass=trace(dict(panes=pane),origin,end)
                assert 'panes' in glass,(origin,end)
                count+=1
    return count

def run(version):
    occupied={}; contacts=[]
    ident,nodes,soups,c,d,centre,normal=geometry(version,occupied=occupied,bodies=contacts)
    soups['hall']=hall()[1]
    for label,(mesh,world) in rail_plant().items():soups[label]=world
    omit={'closed','car','rise','bench','stool','steward'}
    # Do not confuse a stair moulding at the origin with either instance.
    labels=[k for k in soups if k not in omit]
    parts=np.concatenate([soups[k] for k in labels])
    ends=np.cumsum([len(soups[k]) for k in labels])
    lo=parts.min(1);hi=parts.max(1)
    n=len(contacts);assert n>48
    transforms=np.array([axes(row[1]) for row in contacts])
    origins=np.array([row[0] for row in contacts])
    radii=np.array([row[2] for row in contacts])
    obs=np.array([bool(row[-1]) for row in contacts])
    faults={};unsupported=[];blocked=[];samples=0;lengths=[]
    for l,path in enumerate(walk()):
        lengths.append(round(float(np.linalg.norm(np.diff(path,axis=0),axis=1).sum()),2))
        for i,(p,q) in enumerate(zip(path,path[1:])):
            dp=q-p
            v=dp/np.linalg.norm(dp);m=axes(v)
            # The player is upright on an incline. Space above a tread is
            # a skew prism with 24 cm step allowance, 80 cm usable width.
            u=m.copy()
            u[:,0]=v/np.linalg.norm(v[:2]);u[:,2]=[0.,0.,1.]
            candidates=np.flatnonzero(((hi>np.minimum(p,q)-.5)&(lo<np.maximum(p,q)+[.5,.5,2.1])).all(1))
            local=(parts[candidates]-p)@np.linalg.inv(u).T
            fl=.238 if abs(dp[2])>.01 else .042
            width=np.linalg.norm(dp[:2])
            # A landing ends AT the next first riser. Keep a continuous
            # head/torso sweep over both ends; the flat boot check must
            # terminate on its plane, not two cm inside the next tread.
            hits=cut(local,[-.02,-.4,.238],[width+.02,.4,1.97])
            if fl<.238:
                hits|=cut(local,[0.,-.4,fl],[width-.00001,.4,.239])
            for k in np.unique(np.searchsorted(ends,candidates[hits],side='right')):
                select=hits&(np.searchsorted(ends,candidates,side='right')==k)
                bad=parts[candidates[select]].reshape(-1,3)
                faults[f'{l}/{i}/{labels[k]}']=[int(select.sum()),bad.min(0).round(3).tolist(),bad.max(0).round(3).tolist()]
            if l==0 and i<3:continue # apron/threshold has its own contacts
            cnt=int(np.ceil(np.linalg.norm(dp)/.10))+1
            points=np.linspace(p,q,cnt)
            for w in [-.38,0.,.38]:
                feet=points+w*m[:,1];samples+=len(feet)
                below=np.einsum('nsj,sjk->nsk',feet[:,None,:]-origins,transforms)
                inside=(np.abs(below[:,:,:2])<=radii[:,:2]+.001).all(2)
                top=np.abs(below[:,:,2]-radii[:,2])<.012
                nofloor=~(inside&top&~obs).any(1)
                if nofloor.any():unsupported.append(feet[nofloor][0].round(3).tolist())
                for level in (.25,1.,1.81):
                    body=below+transforms[:,2,:]*level
                    hit=(np.abs(body)<radii+.006).all(2)&obs
                    if hit.any():blocked.append(feet[hit.any(1)][0].round(3).tolist())
    # A closed pair has to close this line and opening it must remove the
    # real triangles. This is independent of the trigger used in the game.
    # Outside trim may bed in the liner. No part of it may be exposed
    # within the cargo room, even behind a stair, over the beams or below
    # the eye lines. This catches both a cap and an edge-on slice.
    skinHits=int(cut(soups['yard'],[-134.6,-16.,-1.19],[-49.,16.,15.91]).sum())
    shut=np.concatenate([soups[key]-[0,s*.99,0] for key,s in [('leafL',-1),('leafR',1)]])
    shutHits=int(cut(shut,[-56.31,-11.8,-1.3],[-55.89,-11.,.27]).sum())
    data=dict(id=ident,meshFaces=len(parts),contacts=n,skinHits=skinHits,throughGlass=window_view(soups,labels),routeAndDeskM=lengths,closedLeaves=shutHits,
              floorSamples=samples,walls=blocked,noFloor=unsupported,hits=faults)
    CACHE.mkdir(exist_ok=True,parents=True)
    (CACHE/'haven-walk.json').write_text(json.dumps(data,indent=2),'utf8')
    print(str(data)[:1700])
    assert not skinHits and shutHits and not faults and not unsupported and not blocked
if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'crossing130')
