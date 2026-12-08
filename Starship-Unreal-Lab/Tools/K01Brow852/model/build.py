"""Form a single crowned transverse header over the installed MAIN851 glazing."""
from pathlib import Path
import hashlib
import json
import sys
import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
LAB=TOOLS.parent
sys.path.insert(0,str(TOOLS))
from K01Canopy851.model import build as canopy
from K01Boarding843.model import build as door

io=door.io
prior=TOOLS/'K01Canopy851'
out=LAB/'Automation/Evidence/K01Brow852'
stock={p['id']:p for p in json.loads((LAB/'SourceData/import-manifest.json').read_bytes())['parts']}
parts=json.loads((prior/'model/manifest.json').read_bytes())['parts']
glass={'batch_010_part_01821','batch_010_part_01822','batch_010_part_01823'}

# Cross sections follow the rake of the existing mullions, from the upper
# seal to the nose. The forward end of each glazing bar stays at its base.
stations=np.array([0.,80.,140.,173.,181.,190.,201.,204.,207.,212.,220.,232.,238.,242.])
old_x=np.array([799.,799.,799.,799.,799.,799.,800.1,799.,797.6,793.6,786.2,775.7,770.1,770.1])
old_z=np.array([244.,244.,244.,244.,242.8,239.6,236.0,236.1,235.5,235.8,237.0,238.7,239.6,239.6])
# Transverse frame in ship centimetres. A single shallow crown runs across
# the near glass, the heads of both mullions and the central pane.
y_at_head=stations-.16*(old_x-799.)
crown=np.maximum(0.,1-(y_at_head/242.8)**2)
dx=770.1+20.*crown-old_x
dz=239.6+10.*crown-old_z
dx[-2:]=0
dz[-2:]=0
XMIN,XMAX=714.,909.
ZMIN,ZMAX=162.,319.

def bounds_clip(poly,values):
    return canopy.split(poly,values)

def subdivide(polys,values):
    return [q for p in polys for q in bounds_clip(p,values(p)) if q is not None]

def deform(f,side):
    # The clip payload transports UVs, existing normals and both faces of each seal.
    span=side*f[:,1]+.16*(f[:,0]-799.)
    if (min(span)>=stations[-1] or min(f[:,0])>=XMAX or max(f[:,0])<=XMIN or
        min(f[:,2])>=ZMAX or max(f[:,2])<=ZMIN):return None
    clipped=np.column_stack((f,span))
    outside=[]
    for axis,limit,sign in [(0,XMIN,1),(0,XMAX,-1),(2,ZMIN,1),(2,ZMAX,-1),(10,stations[-1],-1)]:
        ext,clipped=bounds_clip(clipped,(clipped[:,axis]-limit)*sign)
        if clipped is None:return None
        if ext is not None:outside.append(ext[:,:10])
    cells=[clipped]
    for knot in stations[1:-1]:
        cells=subdivide(cells,lambda p:p[:,10]-knot)
    moved=[]
    for cell in cells:
        s=cell[:,10]
        x0=np.interp(s,stations,old_x)
        # at the lip, displacement is constant through the opaque reveal
        # and recessed glass. Fade rearward into the fixed roof and toward
        # the retained front foot. No displacement reaches the lower sill.
        cell=np.column_stack((cell,(cell[:,0]-x0)))
        pieces=[cell]
        for knot in [-70.,-13.,3.,105.]:
            pieces=subdivide(pieces,lambda p:p[:,11]-knot)
        if min(s)<140.:
            for knot in [801.,818.]:
                pieces=subdivide(pieces,lambda p:p[:,0]-knot)
        for knot in [198.,212.,283.]:
            pieces=subdivide(pieces,lambda p:p[:,2]-knot)
        for p in pieces:
            s=p[:,10]
            along=np.interp(p[:,11],[-70.,-13.,3.,105.],[0.,1.,1.,0.])
            local_z=p[:,2]
            height=np.interp(local_z,[ZMIN,198.,212.,283.,ZMAX],[0.,.42,1.,1.,0.])
            g=np.column_stack([np.interp(s,stations,dx),np.zeros(len(s)),np.interp(s,stations,dz)])
            nose=np.clip((p[:,0]-801.)/17.,0.,1.)
            centre=np.clip((140.-s)/36.,0.,1.)
            clear=1.-nose*centre
            step=g*(along*height*clear)[:,None]
            if np.max(abs(step))<1.e-7:
                outside.append(p[:,:10]);continue
            q=p[:,:10].copy()
            q[:,:3]+=step
            j=int(np.clip(np.searchsorted(stations,s.mean())-1,0,len(stations)-2))
            ds=np.array([.16,side,0.])
            width=stations[j+1]-stations[j]
            dhead=(old_x[j+1]-old_x[j])/width
            dg=np.array([dx[j+1]-dx[j],0.,dz[j+1]-dz[j]])/width
            xp=p[:,11].mean()
            da=1/57 if -70<xp<-13 else -1/102 if 3<xp<105 else 0.
            zp=local_z.mean()
            dh=.42/(198.-ZMIN) if ZMIN<zp<198 else .58/14 if 198<zp<212 else -1/(ZMAX-283) if 283<zp<ZMAX else 0.
            for k in range(len(q)):
                grad=height[k]*da*(np.array([1.,0.,0.])-dhead*ds)+along[k]*dh*np.array([0.,0.,1.])
                dclear=(nose[k]*ds/36 if 104.<s[k]<140. else np.zeros(3))
                if 801.<p[k,0]<818.:
                    dclear[0]-=centre[k]/17.
                jac=np.eye(3)+np.outer(g[k],grad*clear[k]+along[k]*height[k]*dclear)+along[k]*height[k]*clear[k]*np.outer(dg,ds)
                assert np.linalg.det(jac)>.15
                normal=np.linalg.solve(jac.T,p[k,3:6])
                q[k,3:6]=normal/max(np.linalg.norm(normal),1.e-10)
            moved.append(q)
    return outside+moved if moved else None

def form(mesh):
    new=io.Surface()
    touched=0
    for f,slot in zip(mesh.faces,mesh.slots):
        if f[:,0].max()<XMIN or f[:,0].min()>XMAX or f[:,2].max()<ZMIN:
            new.faces.append(f);new.slots.append(slot);continue
        a,b=bounds_clip(f,f[:,1])
        cuts=[];changed=False
        for p,side in ((a,-1),(b,1)):
            if p is None:continue
            polys=deform(p,side)
            changed|=polys is not None
            cuts.extend(polys if polys is not None else [p])
        if changed:
            touched+=1
            for p in cuts:new.add(p,slot)
        else:
            new.faces.append(f);new.slots.append(slot)
    pos=np.asarray(new.faces)[:,:,:3]
    keep=np.min(np.max(abs(pos-np.roll(pos,1,axis=1)),axis=2),axis=1)>.0003
    new.faces=[p for p,k in zip(new.faces,keep) if k]
    new.slots=[s for s,k in zip(new.slots,keep) if k]
    return new,touched

def optical_normals(mesh):
    # Fit the optical surface to area samples. Preserve the orientation of
    # each glass sheet and a continuous highlight across the mullion stations.
    faces=np.asarray(mesh.faces)
    p=faces[:,:,:3]
    weights=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)
    samples=np.concatenate([.60*p[:,k]+.20*p[:,(k+1)%3]+.20*p[:,(k+2)%3] for k in range(3)])
    weights=np.tile(weights,3)
    ref=np.average(faces[:,:,3:6].mean(1),axis=0,weights=weights[:len(p)])
    cache={}
    for face in mesh.faces:
        for point in face:
            key=tuple(point[:3].round(6))
            if key not in cache:
                d=samples-point[:3]
                w=weights*np.exp(-np.sum(d*d,axis=1)/(2*36.**2))
                d-=np.average(d,axis=0,weights=w)
                v=np.linalg.eigh((w[:,None]*d).T@d)[1][:,0]
                cache[key]=v*np.sign(v@ref)
            point[3:6]=cache[key]

def base(key):
    if key in parts:
        directory=prior/('glass' if key in glass else 'model')
        pivot=np.asarray(parts[key]['pivotCm'])
        mesh,row,uv,_=door.load_mesh(directory,key,pivot)
        return mesh,row['asset'],row['slotAssets'],uv,pivot,row['sha256']
    short=key[-10:]
    row=stock[short]
    path=LAB/'SourceData/FBX'/row['fbx']
    raw=io.source.batch_models(path,{short})[short]
    pivot=np.asarray(row['origin'])
    slots={k:'/Game/Wayfarer/Materials/Instances/MI_'+k for k in raw['slots']}
    return io.read_surface(raw,100,pivot),'/Game/Wayfarer/Meshes/'+key,slots,list(raw['UV']),pivot,hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    io.HERE=HERE
    result={}
    from K01Canopy851.aperture import tre
    cowl=[]
    for key in [*(k for k in parts if k!=door.FORWARD),'batch_010_part_01822','batch_011_part_02244',door.FORWARD]:
        mesh,asset,slots,uv,pivot,sha=base(key)
        if key==door.FORWARD:
            import importlib.util
            lookup=importlib.util.spec_from_file_location('folded_header852',HERE/'header.py')
            header=importlib.util.module_from_spec(lookup)
            lookup.loader.exec_module(header)
            shell,_,_,_=door.load_mesh(TOOLS/'K01Access850/model',key,pivot)
            feature=json.loads((TOOLS/'K01Windshield831/model/manifest.json').read_bytes())['features']['windshield_eyebrow']
            original=door.frame.Windshield()
            original.brow()
            centres=np.asarray(shell.faces)[:,:,:3].mean(axis=1)
            a=int(np.argmin(np.linalg.norm(centres-original.mesh.faces[0][:,:3].mean(axis=0),axis=1)))
            b=a+feature['triangles']
            assert np.allclose(np.sort(np.asarray(shell.faces[a:b])[:,:,:3],axis=1),np.sort(np.asarray(original.mesh.faces)[:,:,:3],axis=1),atol=.006)
            del shell.faces[a:b],shell.slots[a:b]
            mesh,_=canopy.form(shell)
            updated,n=form(mesh)
            replacement=header.create(sys.modules[__name__],tre(cowl))
            updated.faces.extend(replacement.faces)
            updated.slots.extend(replacement.slots)
        else:
            updated,n=form(mesh)
        if not n:continue
        if key.endswith(('part_01838','part_02460','part_02462','part_02463')):
            cowl.append(np.asarray(updated.faces)[:,:,:3])
        if key in glass:optical_normals(updated)
        io.ASSET=asset.rsplit('/Meshes/',1)[0]
        io.ORIGINS[key]=pivot
        result[key]=io.register(key,updated,slots,uv,sha,dict(changedInputTriangles=n,sourcePivotCm=pivot.tolist()))
    (HERE/'manifest.json').write_text(json.dumps(dict(parts=result),indent=2),encoding='utf8')
    print('BROW852',[(k,r['triangles']) for k,r in result.items()])

if __name__=='__main__':main()
