"""Recover the printed slip's actual UV pixels from the Shipping right-hand view."""
from pathlib import Path
import json
import re
import sys

import numpy as np

LAB=Path(__file__).resolve().parents[2]
ART=LAB/'Automation/Evidence/K01HelmIntegration'
OUTPUT=ART/'craft-r20/inspection'
OBJECT='Survey | replaceable flight dispatch slip'
MATERIAL='Field | matt rag paper'


def read(path):
    return json.loads(path.read_bytes())


def camera(sample):
    def vec(key):
        return np.array(list(map(float,re.findall(r'[A-Z]=(-?[\d.]+)',sample[key]))))
    pitch,yaw,roll=np.radians(vec('rotation'))
    if abs(roll)>1e-5:raise ValueError('Unexpected cockpit camera roll')
    f=np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)])
    r=np.array([-np.sin(yaw),np.cos(yaw),0])
    return vec('eye'),np.stack((r,np.cross(f,r),f)).T,960/np.tan(np.radians(sample['fov']/2))


def reconstruct(revision):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    sys.path.insert(0,str(LAB/'Tools/K01HelmIntegration/native'))
    from reimport_modules import Geometry
    native=ART/('native-'+revision)
    geo=Geometry(native)
    obj=next(o for o in read(native/'source-map.json')['objects'] if o['object']==OBJECT)
    mat,start,count=obj['primitiveRanges'][0]
    paper=geo.primitives[obj['module'],mat]
    def coordinates(primitive):
        ix=geo.array(primitive['indices']).reshape(-1,3)
        p=geo.array(primitive['attributes']['POSITION'])[:,[0,2,1]]*100
        return ix,p
    ix,p=coordinates(paper)
    tri=ix[start:start+count]
    positions,uv=p[tri],geo.array(paper['attributes']['TEXCOORD_0'])[tri]
    samples=read(ART/('craft-'+revision)/'shipping/haven/1080/phase-108.json')['presentationMetrics']['samples']
    metadata={}
    for sample in samples:
        name=sample['view']
        if name not in ('starboard-hand-clean','pilot-workspace-clean','over-shoulder-clean'):continue
        eye,axes,fx=camera(sample)
        def projection(points):
            x,y,z=((points-eye)@axes).T
            return np.array([960+fx*x/z,540-fx*y/z]).T
        screen=projection(positions.reshape(-1,3))
        lo,hi=screen.min(0),screen.max(0)
        in_frame=bool(np.all(hi>0) and np.all(lo<[1920,1080]))
        corners=[]
        for q in ((0,0),(1,0),(1,1),(0,1)):
            pts=positions[np.max(np.abs(uv-q),axis=2)<1e-5]
            if not len(pts):raise ValueError('Paper has lost a printed UV corner')
            top=pts[pts[:,2].argmax()]
            corners.append(dict(uv=q,pixel=projection(top).round(2).tolist(),ueCm=top.round(4).tolist()))
        metadata[name]=dict(corners=corners,insideFrame=in_frame,extent=[lo.tolist(),hi.tolist()])
        if name!='starboard-hand-clean':continue
        bounds=np.r_[lo,hi]
        zmax=float(((positions.reshape(-1,3)-eye)@axes[:,2]).max()+.2)
        # Limit mesh-building to triangles that could obscure the slip's projected rectangle.
        # Vertices crossing the near plane are tested in homogeneous screen coordinates.
        chunks=[]; identities=[]
        for (module,m),prim in geo.primitives.items():
            ids,points=coordinates(prim)
            projected=(points-eye)@axes
            x,y,z=projected.T
            sx=x*fx+z*960;sy=-y*fx+z*540
            flags=np.zeros(len(points),np.uint8)
            for bit,cond in enumerate((sx<z*(bounds[0]-1),sy<z*(bounds[1]-1),
                    sx>z*(bounds[2]+1),sy>z*(bounds[3]+1),z<.1,z>zmax)):
                flags|=cond.astype(np.uint8)<<bit
            ids_ok=np.flatnonzero(np.bitwise_and.reduce(flags[ids],axis=1)==0)
            if not len(ids_ok):continue
            tris=points[ids[ids_ok]]
            normals=geo.array(prim['attributes']['NORMAL'])[ids[ids_ok]].mean(1)[:,[0,2,1]]
            visible=np.einsum('ij,ij->i',eye-tris.mean(1),normals)>=0.
            ids_ok=ids_ok[visible];tris=tris[visible]
            if not len(tris):continue
            chunks.append(tris)
            identity=np.full(len(tris),-1,dtype=int)
            if module==obj['module'] and m==mat:
                keep=(ids_ok>=start)&(ids_ok<start+count)
                identity[keep]=ids_ok[keep]-start
            identities.append(identity)
        pts=np.concatenate(chunks).reshape(-1,3)
        flags=np.concatenate(identities)
        tree=BVHTree.FromPolygons(pts.tolist(),np.arange(len(pts)).reshape(-1,3).tolist(),all_triangles=True)
        eyev=Vector(eye)
        captured=[]
        for y in range(max(0,int(lo[1])),min(1080,int(hi[1])+1)):
            for x in range(max(0,int(lo[0])),min(1920,int(hi[0])+1)):
                ray=Vector(axes@np.array([(x+.5-960)/fx,(540-y-.5)/fx,1])).normalized()
                hit,_,fid,_=tree.ray_cast(eyev,ray)
                if fid is None or flags[fid]<0:continue
                idx=flags[fid]
                a,b,c=positions[idx]
                # Bilinear material texture coordinates live on the original triangles.
                uvw,_,_,_=np.linalg.lstsq(np.stack((b-a,c-a),axis=1),np.asarray(hit)-a,rcond=None)
                t=uv[idx,0]+uvw[0]*(uv[idx,1]-uv[idx,0])+uvw[1]*(uv[idx,2]-uv[idx,0])
                captured.append([x,y,t[0],t[1]])
        if len(captured)<1000:raise ValueError('The normal right-hand camera does not see enough paper')
        grid=np.asarray(captured)
        np.save(OUTPUT/(revision+'-dispatch-visible.npy'),grid.astype(np.float32))
        metadata[name]['visiblePixels']=len(grid)
        metadata[name]['occlusion']='Front-facing triangles of the installed cockpit, matched to the photographed camera'
    (OUTPUT/(revision+'-dispatch-uv.json')).write_text(json.dumps(metadata,indent=1),encoding='utf8')


def measure(revision):
    from PIL import Image
    native=ART/('native-'+revision)
    frame=ART/('craft-'+revision)/'shipping/haven/1080/starboard-hand-clean.png'
    grid=np.load(OUTPUT/(revision+'-dispatch-visible.npy'))
    x,y,u,v=grid.T
    interior=(u>.11)&(u<.89)&(v>.08)&(v<.92)
    x=x[interior].astype(int);y=y[interior].astype(int);u=u[interior];v=v[interior]
    tex=read(native/'native-surface-bindings.json')[MATERIAL]['BaseColor']
    g=np.asarray(Image.open(native/'textures'/(tex+'.png')).convert('RGB'))[:,:,1]
    h,w=g.shape
    source=g[np.clip((v*h).astype(int),0,h-1),np.clip((u*w).astype(int),0,w-1)]
    pixels=np.asarray(Image.open(frame).convert('RGB'))[y,x]
    lum=pixels@np.array([.2126,.7152,.0722])
    # Split the two printed tones at the middle of the on-paper ink/stock distributions.
    low,high=np.percentile(g,[5,85]);ink=source < low+(high-low)*.20; stock=source > high-(high-low)*.20
    inks,stocks=float(np.median(lum[ink])),float(np.median(lum[stock]))
    result=dict(camera='starboard-hand-clean',image=str(frame),pixels=len(lum),stockPixels=int(stock.sum()),
        inkPixels=int(ink.sum()),whiteAbove250Fraction=float(np.mean(np.min(pixels,axis=1)>=250)),
        allChannels255Fraction=float(np.mean(np.min(pixels,axis=1)==255)),screenLumaInkMedian=inks,
        screenLumaStockMedian=stocks,contrastCodeValues=stocks-inks,notes='UV interior excluding the two clamp ends and the paper rim; 8-bit displayed RGB')
    (OUTPUT/(revision+'-dispatch-pixels.json')).write_text(json.dumps(result,indent=1),encoding='utf8')
    print(result)


if __name__=='__main__':
    if '--' in sys.argv:reconstruct(sys.argv[sys.argv.index('--')+1])
    else:measure(sys.argv[1])
