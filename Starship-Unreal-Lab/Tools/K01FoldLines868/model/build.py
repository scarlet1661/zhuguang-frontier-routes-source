"""Lay out matte fold lines on selected unchanged MAIN867 pressings, in ship centimetres."""
from pathlib import Path
import json, sys
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS))
from K01Boarding843.model import build as boarding
from K01Roof840r1.model import build as roof

BASE=TOOLS/'K01HullArcs867/model'
io=boarding.io

def unit(v):
    return v/np.linalg.norm(v,axis=-1,keepdims=True)

def ribbon(points,width,closed):
    """Create two joined edges with the prescribed width in the projection plane."""
    points=np.array(points,float)
    edges=np.roll(points,-1,axis=0)-points
    if not closed:
        edges[-1]=edges[-2]
    d=unit(edges)
    normals=np.column_stack((-d[:,1],d[:,0]))
    prev=np.roll(normals,1,axis=0)
    if not closed:prev[0]=normals[0]
    bis=unit(prev+normals)
    offs=bis*(width*.5/np.sum(bis*normals,axis=1)[:,None])
    edges=np.stack((points-offs,points+offs),axis=1)
    return np.concatenate((edges,edges[:1])) if closed else edges

def top_cover(side):
    profile=roof.former.PROFILE[:,0,:]
    # Follow every evaluated station of the original nonlinear front return.
    # Take the paint just inside the crest on the planar top.
    coords=[]
    for i in [0,13,12,11,10,9,8,7,6,5,4,3]:
        j=(i-1)%len(profile)
        a,b=profile[i],profile[j]
        steps=max(1,int(np.ceil(np.linalg.norm(b-a)/9.)))
        coords.extend(a+(b-a)*(k/steps) for k in range(steps))
    coords.append(profile[2])
    coords=np.array(coords);coords[:,1]*=side
    p=roof.crown_return(coords,side)
    edge=unit(np.diff(p,axis=0))
    interior=np.column_stack((edge[:,1],-edge[:,0]))*side
    left=np.vstack((interior[0],interior));right=np.vstack((interior,interior[-1]))
    mid=unit(left+right)
    return p+mid*(5.0/np.sum(mid*right,axis=1))[:,None]

def aft_cover():
    return np.array([(-1142,-145),(-1136,-194),(-1100,-242),(-1042,-271),
                     (-1019,-245),(-1019,245),(-1042,271),(-1100,242),
                     (-1136,194),(-1142,145)],float)

def shoulder():
    # Points run along the stamped cheek just inside its hard change in plane,
    # returning down at both ends. The longitudinal roof bend stays clean.
    pts=np.array([(-947.,159.),(-947.,188.),(-898.,246.8),(-827.,249.5),
                  (-432.,231.5),(-263.,187.),(-240.,159.),(-240.,132.)])
    pts[:,1]+=.038*(pts[:,0]+875)*np.clip(pts[:,1]/185.,0.,1.)
    return pts

def project(mesh,xy,width,closed,paint_slot,ink_slot,side_view=0):
    tris=np.asarray(mesh.faces)
    def to_sheet(t):
        t=t.copy()
        for a in (0,3):
            t[...,a+1],t[...,a+2]=t[...,a+2].copy(),side_view*t[...,a+1].copy()
        return t
    def to_ship(t):
        t=t.copy()
        for a in (0,3):
            t[...,a+1],t[...,a+2]=side_view*t[...,a+2].copy(),t[...,a+1].copy()
        return t
    if side_view:tris=to_sheet(tris)
    ids=np.flatnonzero((np.asarray(mesh.slots)==paint_slot)&(tris[:,:,5].mean(1)>.08))
    geo=tris[ids,:,:3]
    tree=BVHTree.FromPolygons(geo.reshape(-1,3).tolist(),np.arange(geo.size//3).reshape(-1,3).tolist(),all_triangles=True)
    # Foreshortening is different at the two ends of a crowned pressing.
    # Measure the local tangent plane so the physical line stays constant-width.
    sampled=[]
    for i in range(len(xy) if closed else len(xy)-1):
        a,b=np.asarray(xy[i]),np.asarray(xy[(i+1)%len(xy)])
        steps=max(1,int(np.ceil(np.linalg.norm(b-a)/17.)))
        sampled.extend(a+(b-a)*k/steps for k in range(steps))
    if not closed:sampled.append(xy[-1])
    xy=np.array(sampled)
    tangents=unit(np.roll(xy,-1,axis=0)-np.roll(xy,1,axis=0))
    if not closed:
        tangents[0]=unit(xy[1]-xy[0]);tangents[-1]=unit(xy[-1]-xy[-2])
    widths=[]
    origin_depth=920. if side_view else 650.
    for q,t in zip(xy,tangents):
        h=tree.ray_cast((*q,origin_depth),(0.,0.,-1.))
        assert h[0] is not None,('off panel',q)
        n=np.array(h[1])
        widths.append(width*np.sqrt(n[2]**2+(n[:2]@t)**2))
    profile=ribbon(xy,np.array(widths)[:,None],closed)
    # Cut the paint footprint against each original triangle. This follows
    # the crease exactly on both sides even where three roof planes converge.
    lo=geo[:,:,:2].min(1); hi=geo[:,:,:2].max(1)
    lost=0.; covered=0.; count=0
    def cross2(a,b):
        return a[...,0]*b[...,1]-a[...,1]*b[...,0]
    for left,right in zip(profile,profile[1:]):
        corners=np.array([*left,right[1],right[0]])
        if cross2(corners[1]-corners[0],corners[3]-corners[0])<0:
            corners=corners[::-1]
        candidates=np.flatnonzero(np.all(hi>=corners.min(0),axis=1)&np.all(lo<=corners.max(0),axis=1))
        for idx in candidates:
            polygon=tris[ids[idx]]
            for a,b in zip(corners,np.roll(corners,-1,axis=0)):
                distances=cross2(b-a,polygon[:,:2]-a)
                if np.all(distances>=-1.e-8):continue
                if np.all(distances<=1.e-8):break
                output=[]
                for j,q in enumerate(polygon):
                    d,e=distances[j-1],distances[j]
                    if d*e<0:output.append(polygon[j-1]+d/(d-e)*(q-polygon[j-1]))
                    if e>=0:output.append(q)
                if len(output)<3:break
                polygon=np.array(output)
            else:
                center=polygon[:,:3].mean(0)
                front=tree.ray_cast((center[0],center[1],origin_depth),(0.,0.,-1.))[0]
                if front is None or abs(front.z-center[2])>.025 or center[2]<245:continue
                polygon=polygon.copy()
                polygon[:,2]+=.14
                polygon[:,3:6]=unit(polygon[:,3:6])
                for j in range(1,len(polygon)-1):
                    t=polygon[[0,j,j+1]]
                    xy=t[:,:2]
                    area=abs(cross2(xy[1]-xy[0],xy[2]-xy[0]))*.5
                    maxedge=np.max(np.linalg.norm(np.roll(xy,1,axis=0)-xy,axis=1))
                    if area<.0004 or area<.003*maxedge:
                        lost+=area
                    else:
                        mesh.add(to_ship(t) if side_view else t,ink_slot);covered+=area;count+=1
    nominal=sum(abs(cross2(a[1]-a[0],b[0]-a[0])+cross2(b[0]-b[1],a[1]-b[1]))*.5 for a,b in zip(profile,profile[1:]))
    assert .997<covered/nominal<1.003,(covered,nominal,lost)
    return dict(designWidthCm=width,paintTriangles=count,coverage=round(covered/nominal,6),projectionOffsetCm=.14)

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    specs=json.loads((BASE/'manifest.json').read_bytes())['parts']
    rows={}
    for key in ['part_02484','part_02487','part_02488']:
        r=specs[key]; pivot=np.array(r['pivotCm'])
        mesh,_,uv,_=boarding.load_mesh(BASE,key,pivot)
        old=len(mesh.faces);materials=r['slotAssets'];slots=list(materials);details={}
        def mark(name,pts,width,color,dark,closed=False,side_view=0):
            details[name]=project(mesh,pts,width,closed,slots.index(color),slots.index(dark),side_view)
        if key=='part_02484':
            # Inset the border so it stays on the green pressing at all corners.
            outline=aft_cover(); center=np.array([-1078.,0.])
            outline=center+(outline-center)*[.90,.969]
            mark('stern green cover',outline,3.5,'K01_Sage','K01_VentWell',True)
            for side in (1,-1):
                outline=top_cover(side)
                mark(f'forward roof break {side}',outline,3.0,'K01_Ivory','K01_VentWell')
        else:
            side=1 if key=='part_02488' else -1
            mark('drive shoulder folded cheek',shoulder(),3.5,'K01_SageFrame','K01_Plenum',side_view=side)
        io.HERE=HERE;io.ASSET=r['asset'].split('/Meshes/')[0];io.ORIGINS[key]=pivot
        rows[key]=io.register(key,mesh,materials,uv,r['sha256'],dict(baseTriangles=old,foldLines=details,sourcePivotCm=pivot.tolist()))
        print(key,details,flush=True)
    (HERE/'manifest.json').write_text(json.dumps(dict(parts=rows),indent=2),encoding='utf8')
if __name__=='__main__':main()
