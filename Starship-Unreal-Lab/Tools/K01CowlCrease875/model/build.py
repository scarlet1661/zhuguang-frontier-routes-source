"""Re-form the crease on the inspected white cowl using adjacent clean sections."""
from pathlib import Path
import json
import sys
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from sections import surface
from scene import BASE, OUT, prior
from K01EngineShell872.model.build import divide, unit
from K01CowlBlend874.model.build import blur, smooth

BODY='part_02484'
X0,X1=-1021.8,-934.3
V0,V1=219.3,444.6
IVORY,FRAME='K01_Ivory','K01_SageFrame'

def form(sources,side,jamb):
    bvh,triangles,slots=surface(side)
    def proj(p):
        return np.stack((p[...,0],side*p[...,1]-p[...,2]),axis=-1)
    def hit(x,v):
        p,n,i,_=bvh.ray_cast((x,side*(740+v/2),740-v/2),(0,-side,-1))
        if p is None or slots[i] not in (IVORY,FRAME):
            # The two exported material edges can differ below FBX precision.
            # Reconstruct that specific hairline from the two skins either side.
            pair=[]
            for w in (v-.012,v+.012):
                q,_,j,_=bvh.ray_cast((x,side*(740+w/2),740-w/2),(0,-side,-1))
                if q is not None:pair.append((abs(q.y)+q.z,j))
            if len(pair)==2 and {slots[j] for _,j in pair}=={IVORY,FRAME} and abs(pair[0][0]-pair[1][0])<.06:
                return (pair[0][0]+pair[1][0])*.5,pair[0][1]
            raise ValueError(('protected cowl feature',side,x,v,None if p is None else slots[i]))
        return abs(p.y)+p.z,i
    def old(x,v):
        return hit(x,v)[0]

    # At each station across the roll, the new sheet uses the height and
    # incoming tangent on both sides of the old diagonal crease.
    vs=np.linspace(V0,V1,227)
    profiles=[]
    for x,step in [(X0,1.),(X1,-1.)]:
        positions=np.arange(0,7.01,1.0)*step
        h=np.array([[old(x+d,v) for v in vs] for d in positions])
        grad=(positions-positions.mean())@h/np.sum((positions-positions.mean())**2)
        profiles.extend([blur(h[0],7.,0),blur(grad,9.,0)])
    def weights(x,v,edge_width):
        return smooth(min(x-X0,X1-x)/edge_width)*smooth(min(v-V0,V1-v)/23.)
    def height(x,v):
        a,da,b,db=[np.interp(v,vs,p) for p in profiles]
        u=(x-X0)/(X1-X0);l=X1-X0
        h=(1+2*u)*(1-u)**2*a + u*u*(3-2*u)*b + l*u*(1-u)*((1-u)*da-u*db)
        base=old(x,v)
        return base+weights(x,v,12.)*(h-base)
    def vertex(x,v):
        h=height(x,v)
        p=np.array([x,side*(h+v)/2,(h-v)/2])
        dx=(height(x+.19,v)-height(x-.19,v))/.38
        dv=(height(x,v+.19)-height(x,v-.19))/.38
        n=unit(np.array([-dx,side*(1-dv),1+dv]))
        mix=weights(x,v,8.)
        if mix<.99999:
            _,i=hit(x,v);tri=triangles[i];uv=proj(tri)
            coord=np.linalg.lstsq((uv[1:]-uv[0]).T,[x-uv[0,0],v-uv[0,1]],rcond=None)[0]
            incoming=unit(tri[0,3:6]+coord@(tri[1:,3:6]-tri[0,3:6]))
            n=unit(incoming+mix*(n-incoming))
        return np.r_[p,n,x*.01,v*.01,x*.0025,v*.0025]

    def planes(t):
        x,v=proj(t).T;h=side*t[:,1]+t[:,2]
        return (x-X0,X1-x,v-V0,V1-v,h-815.)
    knots=[set() for _ in range(4)]
    for k in (BODY,jamb):
        mesh,spec,uv=sources[k];out=prior.io.Surface()
        f=np.array(mesh.faces);x=f[:,:,0];v=side*f[:,:,1]-f[:,:,2]
        inside=((x.max(1)>=X0)&(x.min(1)<=X1)&(v.max(1)>=V0)&(v.min(1)<=V1)&
                ((side*f[:,:,1]+f[:,:,2]).max(1)>=815)&
                np.isin(np.array(list(spec['slotAssets']))[mesh.slots],(IVORY,FRAME)))
        for cut,t,slot in zip(inside,mesh.faces,mesh.slots):
            if not cut:out.add(t,slot);continue
            poly=t
            for j in range(5):
                poly,rest=divide(poly,planes(poly)[j])
                if rest is not None:out.add(rest,slot)
                if poly is None:break
            if poly is None:continue
            for pt in poly:
                x,v=proj(pt)
                for j,d in enumerate((x-X0,X1-x,v-V0,V1-v)):
                    if abs(d)<.001:
                        knots[j].add(float(v if j<2 else x))
        sources[k]=(out,spec,uv)

    # Retain the actual paint break on the rolled edge. Constrain both materials
    # to the same vertices and corner normals, including the original perimeter.
    xs=np.linspace(X0,X1,24)
    def paint_v(x):
        lo,hi=365.,410.
        assert slots[hit(x,lo)[1]]==IVORY and slots[hit(x,hi)[1]]==FRAME
        for _ in range(19):
            mid=(lo+hi)/2
            if slots[hit(x,mid)[1]]==IVORY:lo=mid
            else:hi=mid
        return (lo+hi)/2
    breaks=np.array([paint_v(x) for x in xs])
    verts=[];edges=[];index={}
    def register(x,v):
        key=(round(x-X0,4),round(v-V0,4))
        if key not in index:
            index[key]=len(verts);verts.append(Vector(key))
        return index[key]
    def chain(seq):
        ids=[register(x,v) for x,v in seq]
        edges.extend((a,b) for a,b in zip(ids,ids[1:]) if a!=b)
    for j,values in enumerate(knots):
        if j<2:
            x=(X0,X1)[j];values.update([V0,V1,breaks[0 if j==0 else -1],*np.linspace(V0,V1,42)])
            chain((x,v) for v in sorted(values))
        else:
            v=(V0,V1)[j-2];values.update(xs)
            chain((x,v) for x in sorted(values))
    chain(zip(xs,breaks))
    for x in xs[1:-1]:
        seam=np.interp(x,xs,breaks)
        for v in np.arange(V0+4,V1-1,4.5):
            if abs(v-seam)>1.4:register(x,v)
    pts,_,faces,*_=delaunay_2d_cdt(verts,edges,[],0,.001,False)
    coordinates=np.array([[X0+p.x,V0+p.y] for p in pts])
    corners=np.array([vertex(x,v) for x,v in coordinates])
    for face in faces:
        ids=np.array(face)
        assert len(ids)==3
        x,v=coordinates[ids].mean(0)
        k,material=(BODY,IVORY) if v<np.interp(x,xs,breaks) else (jamb,FRAME)
        mesh,spec,_=sources[k]
        mesh.add(corners[ids],list(spec['slotAssets']).index(material))
    return {'formedTriangles':len(faces),'xCm':[X0,X1],'vCm':[V0,V1]}

def make():
    keys=[BODY,'part_02479','part_02478']
    sources={k:prior.load(BASE,k) for k in keys}
    audit={k:form(sources,side,k) for side,k in [(1,keys[1]),(-1,keys[2])]}
    parts={}
    for k,(mesh,spec,uv) in sources.items():
        prior.io.HERE=HERE;prior.io.ASSET=spec['asset'].split('/Meshes/')[0];prior.io.ORIGINS[k]=np.array(spec['pivotCm'])
        parts[k]=prior.io.register(k,mesh,spec['slotAssets'],uv,spec['sha256'],dict(sourcePivotCm=spec['pivotCm']))
    (HERE/'manifest.json').write_text(json.dumps(dict(parts=parts),indent=2))
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'tooling.json').write_text(json.dumps(audit,indent=2))
if __name__=='__main__':make()
