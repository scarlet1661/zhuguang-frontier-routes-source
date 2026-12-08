"""Form two intersecting sheet faces along the five black MAIN868 fold lines."""
from pathlib import Path
import json,sys
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS))
from K01FoldLines868.model import build as old
io=old.io
unit=old.unit
OUT=TOOLS.parent/'Automation/Evidence/K01HardFolds869'
EPS=1.e-8

def cross(a,b):
    return a[...,0]*b[...,1]-a[...,1]*b[...,0]

def plane_polygon(poly,ring):
    """Split a subject polygon, including its UVs and normals, into inside and outside."""
    remainder=poly
    rest=[]
    if cross(ring[1]-ring[0],ring[-1]-ring[0])<0:ring=ring[::-1]
    for a,b in zip(ring,np.roll(ring,-1,axis=0)):
        d=cross(b-a,remainder[:,:2]-a)
        if d.min()>=-EPS:continue
        if d.max()<=EPS:return None,[poly]
        pos=[];neg=[]
        for i,p in enumerate(remainder):
            j=i-1
            if (d[i]>EPS and d[j]<-EPS) or (d[j]>EPS and d[i]<-EPS):
                q=p+(remainder[j]-p)*d[i]/(d[i]-d[j])
                pos.append(q);neg.append(q)
            if d[i]>=-EPS:pos.append(p)
            if d[i]<=EPS:neg.append(p)
        if len(pos)<3:return None,[poly]
        if len(neg)>=3:rest.append(np.array(neg))
        remainder=np.array(pos)
    return remainder,rest

def local(t,side,reverse=False):
    if not side:return t
    q=t.copy()
    for k in (0,3):
        if reverse:q[...,k+1],q[...,k+2]=side*t[...,k+2],t[...,k+1]
        else:q[...,k+1],q[...,k+2]=t[...,k+2],side*t[...,k+1]
    return q

def path_points(name,side):
    if name=='shoulder':
        points=old.shoulder()
        inside=-1
    elif name=='roof':
        # Retain the two end returns and eliminate redundant rounded stations.
        p=old.roof.former.PROFILE[:,0,:].copy()
        q=p[[0,11,9,7,5,3,2]]
        q[:,1]*=side
        points=old.roof.crown_return(q,side)
        inside=-side
    else:
        points=old.aft_cover()
        center=np.array([-1078.,0.])
        points=center+(points-center)*[.90,.969]
        inside=1
    closed=name=='stern'
    inset={'shoulder':4.,'roof':10.,'stern':3.5}[name]
    def miters(p):
        d=unit(np.roll(p,-1,axis=0)-p)
        if not closed:d[-1]=d[-2]
        n=np.column_stack((-d[:,1],d[:,0]))
        prev=np.roll(n,1,axis=0)
        if not closed:prev[0]=n[0]
        bis=unit(prev+n)
        return bis/np.sum(bis*n,axis=1)[:,None]
    points=points+inside*inset*miters(points)
    # Interpolate the two corner mitres across a straight panel. Replacing a
    # corner mitre by a perpendicular at the very next station folds the inner
    # edge backwards and opens little triangular holes in the metal.
    stations=[];axes=[]
    m=miters(points)*inside
    for i in range(len(points) if closed else len(points)-1):
        j=(i+1)%len(points)
        a,b=points[i],points[j]
        steps=max(1,int(np.ceil(np.linalg.norm(b-a)/25.)))
        stations.extend(a+(b-a)*k/steps for k in range(steps))
        axes.extend(m[i]+(m[j]-m[i])*k/steps for k in range(steps))
    if not closed:
        stations.append(points[-1]);axes.append(m[-1])
    return np.array(stations),np.array(axes),closed

def fold(mesh,name,side,slots,width):
    view=side if name=='shoulder' else 0
    tris=local(np.array(mesh.faces),view);mat=np.array(mesh.slots)
    paint,ink=slots
    ids=np.flatnonzero((mat==paint)&(tris[:,:,5].mean(1)>.06))
    geo=tris[ids,:,:3]
    tree=BVHTree.FromPolygons(geo.reshape(-1,3).tolist(),np.arange(geo.size//3).reshape(-1,3).tolist(),all_triangles=True)
    def hit(q):
        p,n,_,_=tree.ray_cast((*q,950.),(0,0,-1))
        if p is None or p.z<245:return None
        return p.z,np.array(n)*np.sign(n.z)
    p,mit,closed=path_points(name,side)
    along=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    profile=[]
    for k,(q,m) in enumerate(zip(p,mit)):
        z,n=hit(q)
        orth=unit(m); tangent=np.array([-orth[1],orth[0]])
        scale=max(.18,np.hypot(n[2],n[:2]@tangent))
        def boundary(distance):
            for frac in np.linspace(1.,.2,17):
                off=distance*scale*frac
                loc=q+m*off
                value=hit(loc)
                if value and abs(value[0]-z)<29:
                    return off,value[0]
            raise ValueError((name,k,'no attachment',distance,q))
        a,za=boundary(-{'roof':13.,'stern':8.5,'shoulder':12.}[name])
        b,zb=boundary({'roof':22.,'stern':26.,'shoulder':25.}[name])
        # Position the crest relative to the actual two attachment points.
        # On the long spans the outward bevel carries most of the change in angle.
        end=1. if closed else min(1.,along[k]/15.,(along[-1]-along[k])/15.)
        zchord=(b*za-a*zb)/(b-a)
        lift={'roof':4.6,'stern':4.8,'shoulder':6.0}[name]
        ridge=max(z,zchord)+lift*end
        profile.append((a,b,za,zb,ridge,end))
    profiles=np.asarray(profile)
    # On short mitres shorten only the affected flank until the ordered
    # docking points advance in the same direction as the ridge.
    for column in [0,1]:
        for _ in range(24):
            adjust=set()
            for i in range(len(p) if closed else len(p)-1):
                j=(i+1)%len(p); advance=p[j]-p[i]
                ends=p[[i,j]]+mit[[i,j]]*profiles[[i,j],column,None]
                if (ends[1]-ends[0])@advance<.25*(advance@advance):
                    adjust.update((i,j))
            if not adjust:break
            for k in adjust:
                profiles[k,column]*=.87
                q=p[k]+mit[k]*profiles[k,column]
                profiles[k,2+column]=hit(q)[0]
        assert not adjust,(name,side,'reversed mitre')
    pending={}; changed=set();patches=io.Surface(); discarded=0.
    low=geo[:,:,:2].min(1);high=geo[:,:,:2].max(1)
    # The two sides each have a painted face and a black half-width reaching
    # the common ridge. A short boundary transition lands on the existing skin.
    probes=[]
    for i in range(len(p) if closed else len(p)-1):
        j=(i+1)%len(p)
        frames=[]
        for k in [i,j]:
            a,b,za,zb,ridge,end=profiles[k];q=p[k];m=mit[k]
            # Convert surface centimetres to plan distances separately on each face.
            left=(width/2)/np.hypot(1.,(ridge-za)/a/np.linalg.norm(m))
            right=(width/2)/np.hypot(1.,(ridge-zb)/b/np.linalg.norm(m))
            left=min(left,-.77*a);right=min(right,.77*b)
            stations=np.array([a,.86*a,-left,0.,right,.86*b,b])
            h=np.where(stations<0,ridge+(za-ridge)*stations/a,ridge+(zb-ridge)*stations/b)
            frames.append(np.column_stack((q+m*stations[:,None],h)))
        l,r=frames
        outer=np.array([l[0,:2],l[-1,:2],r[-1,:2],r[0,:2]])
        edges=np.roll(outer,-1,axis=0)-outer
        turns=cross(edges,np.roll(edges,-1,axis=0))
        assert min(turns)>0 or max(turns)<0,(name,i,'backtracking perimeter',turns)
        candidates=np.flatnonzero(np.all(high>=outer.min(0),axis=1)&np.all(low<=outer.max(0),axis=1))
        cells=[]
        for h in range(6):
            for v in [np.array([l[h],r[h],r[h+1]]),np.array([l[h],r[h+1],l[h+1]])]:
                n=np.cross(v[1]-v[0],v[2]-v[0])
                if abs(n[2])<1.e-5:continue
                n=unit(n)*np.sign(n[2])
                cells.append((v,n,h))
        if np.linalg.norm(p[j]-p[i])>14 and min(l[3,2],r[3,2])>245:
            m=unit((mit[i]+mit[j])*.5)
            q=(l[3]+r[3])*.5
            zref=hit(q[:2])
            if zref and min(profiles[i,-1],profiles[j,-1])>.95:
                probes.append(dict(xy=q[:2].tolist(),across=m.tolist()))
        for si in candidates:
            ix=int(ids[si])
            remainder=[]
            for poly in pending.get(ix,[tris[ix]]):
                inner,rest=plane_polygon(poly,outer)
                if inner is None:
                    remainder.append(poly);continue
                c=inner[:,:3].mean(0);actual=hit(c[:2])
                if actual is None or abs(actual[0]-c[2])>.035:
                    remainder.append(poly);continue
                remainder.extend(rest);changed.add(ix)
                for v,n,h in cells:
                    frag,_=plane_polygon(inner,v[:,:2])
                    if frag is None:continue
                    q=frag[:,:2]
                    z=v[0,2]-((q-v[0,:2])@n[:2])/n[2]
                    # At the outer margins lock the exact input coordinates.
                    # End cuts on open strokes ramp the relief back into the sheet.
                    weights=np.linalg.solve((v[1:,:2]-v[0,:2]).T,(q-v[0,:2]).T).T
                    weights=np.column_stack((1-weights.sum(1),weights))
                    mix=np.ones(len(frag))
                    if h in (0,5):
                        edge=0 if h==0 else -1
                        at_outer=np.array([min(np.linalg.norm(k[:2]-t[edge,:2]) for t in (l,r))<.001 for k in v])
                        mix=np.clip(weights@(~at_outer).astype(float),0.,1.)
                    if not closed and min(profiles[i,-1],profiles[j,-1])<1:
                        ends=np.array([profiles[i,-1] if min(np.linalg.norm(k[:2]-s[:2]) for s in l)<.001 else profiles[j,-1] for k in v])
                        mix*=np.clip(weights@ends,0.,1.)
                    f=frag.copy();f[:,2]+=mix*(z-f[:,2])
                    f[:,3:6]=unit((1-mix[:,None])*f[:,3:6]+mix[:,None]*n)
                    patches.add(local(f,view,True),ink if h in (2,3) else paint)
            pending[ix]=remainder
    result=io.Surface()
    for i,(face,slot) in enumerate(zip(mesh.faces,mesh.slots)):
        if i not in changed:
            result.faces.append(face);result.slots.append(slot)
        else:
            for q in pending[i]:patches.add(local(q,view,True),slot)
    # Engine welding can discard needle fragments at an existing corner.
    # Quantify those submillimetre remnants explicitly.
    for f,slot in zip(patches.faces,patches.slots):
        v=f[:,:3];e=np.roll(v,1,axis=0)-v
        area=np.linalg.norm(np.cross(e[0],e[1]))*.5
        if area<.0002 or area<.001*np.linalg.norm(e,axis=1).max():
            discarded+=area;continue
        result.faces.append(f);result.slots.append(slot)
    print(name,side,'parents',len(changed),'ridge',len(p),'discard cm2',discarded,flush=True)
    assert len(changed)>6 and discarded<1.5
    return result,dict(widthCm=width,sourceFacesTouched=len(changed),positions=probes,projectSide=view,discardedCm2=discarded)

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    base=old.BASE
    prior=json.loads((TOOLS/'K01FoldLines868/model/manifest.json').read_bytes())['parts']
    rows={};checks={}
    for key,last in prior.items():
        # MAIN868 was the unchanged MAIN867 skin plus paint triangles. Use its
        # verified metal surface and replace its markings with integral folds.
        pivot=np.array(last['pivotCm'])
        mesh,r,uv,_=old.boarding.load_mesh(base,key,pivot)
        assert last['baseSha256']==r['sha256'] and last['baseTriangles']==len(mesh.faces)
        materials=r['slotAssets'];slots=list(materials)
        entries=[('stern',0,'K01_Sage','K01_VentWell',8.5),('roof',1,'K01_Ivory','K01_VentWell',7.5),('roof',-1,'K01_Ivory','K01_VentWell',7.5)] if key=='part_02484' else [('shoulder',1 if key.endswith('88') else -1,'K01_SageFrame','K01_Plenum',8.5)]
        checks[key]={}
        for name,side,paint,ink,width in entries:
            mesh,checks[key][name+str(side)]=fold(mesh,name,side,(slots.index(paint),slots.index(ink)),width)
        io.HERE=HERE;io.ASSET=r['asset'].split('/Meshes/')[0];io.ORIGINS[key]=pivot
        rows[key]=io.register(key,mesh,materials,uv,last['sha256'],dict(sourcePivotCm=pivot.tolist()))
    (HERE/'manifest.json').write_text(json.dumps(dict(parts=rows),indent=2),encoding='utf8')
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/'fold-design.json').write_text(json.dumps(checks,indent=2),encoding='utf8')
if __name__=='__main__':main()
