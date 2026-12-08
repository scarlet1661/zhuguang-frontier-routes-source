"""Cut ten shoulder outlets into the cumulative K01 hull in ship-local centimetres."""
from pathlib import Path
import sys
import json
import hashlib
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from shoulder_site import ROOT, TOOLS, io, rows
from K01Transom920.model.inspect import base
OUT=ROOT/'Automation/Evidence/K01Port18Study/client-model-r1'
OUT.mkdir(parents=True,exist_ok=True)
body, source, uv=base(TOOLS/'K01TransomLocks921/model')
original=np.asarray(body.faces)
slots=np.asarray(body.slots)
triangles=original[:,:,:3]
tree=BVHTree.FromPolygons(triangles.reshape(-1,3).tolist(),np.arange(len(triangles)*3).reshape(-1,3).tolist(),all_triangles=True)
body.faces=list(original)
body.slots=list(slots)
stock_mats=source['slotAssets']
bare={'Petal':'/Game/Wayfarer/Materials/Instances/MI_mat_0238',
      'CutEdge':'/Game/Wayfarer/Materials/Instances/MI_mat_0003',
      'Overlap':stock_mats['K01_Graphite'],'Liner':stock_mats['K01_SocketMatte']}
lining={'Throat':stock_mats['K01_SocketMatte'],'Seat':stock_mats['K01_Graphite']}
edge={'Return':stock_mats['K01_Graphite']}
pieces={i:io.Surface() for i in range(2525,2531)}
stations=[]

def unit(v):
    return v/max(1.e-10,np.linalg.norm(v))

def halfplane(poly,xy,a,b):
    v=b-a
    d=v[0]*(poly[:,xy[1]]-a[1])-v[1]*(poly[:,xy[0]]-a[0])
    d[abs(d)<1e-8]=0
    if d.min()>=0:return poly,None
    if d.max()<=0:return None,poly
    keep,discard=[],[]
    for j in range(len(d)):
        i=j-1
        if d[i]*d[j]<0:
            p=poly[i]+d[i]/(d[i]-d[j])*(poly[j]-poly[i])
            keep.append(p);discard.append(p)
        if d[j]>=0:keep.append(poly[j])
        if d[j]<=0:discard.append(poly[j])
    return np.asarray(keep),np.asarray(discard)

def cut(outline,xy,axis,depth,reach):
    # Retain complete corner attributes on all clipped source triangles.
    if np.linalg.det(np.stack((outline[1]-outline[0],outline[2]-outline[1])))<0:
        outline=outline[::-1]
    f=np.asarray(body.faces);s=np.asarray(body.slots)
    uvp=f[:,:,xy];w=f[:,:,:3]@axis
    selection=((uvp.max(1)>=outline.min(0)).all(1)&(uvp.min(1)<=outline.max(0)).all(1)&
               (w.max(1)>depth-reach)&(w.min(1)<depth+reach))
    removed=[];extra=io.Surface()
    for idx in np.flatnonzero(selection):
        core=f[idx];outside=[]
        for a,b in zip(outline,np.roll(outline,-1,axis=0)):
            core,strip=halfplane(core,xy,a,b)
            if strip is not None and len(strip)>=3:outside.append(strip)
            if core is None or len(core)<3:break
        if core is None or len(core)<3:continue
        removed.append(idx)
        for strip in outside:extra.add(strip,s[idx])
    assert removed
    keep=np.ones(len(f),bool);keep[removed]=False
    body.faces=list(f[keep])+extra.faces
    body.slots=list(s[keep])+extra.slots

def strip(mesh,a,b,slot,facing):
    for i in range(len(a)):
        j=(i+1)%len(a)
        for tri in ([a[i],a[j],b[j]],[a[i],b[j],b[i]]):
            start=len(mesh.slots);mesh.facet(tri,facing(i))
            mesh.slots[start:]=[slot]*(len(mesh.slots)-start)

def build_port(name,side,axis,xy,center,major,minor,lateral):
    axis=np.array(axis,float);center=np.array(center,float)
    major=np.array(major,float); minor=np.array(minor,float)
    e1=np.eye(3)[xy[0]];e2=np.eye(3)[xy[1]]
    def chart(q):return q[...,0,None]*e1+q[...,1,None]*e2
    def surface(q):
        p,n,idx,_=tree.ray_cast(chart(q)+axis*750,-axis,1500)
        assert p is not None,(name,q)
        tri=original[idx];bary=np.linalg.lstsq((tri[1:,:3]-tri[0,:3]).T,np.array(p)-tri[0,:3],rcond=None)[0]
        entry=tri[0]+bary@(tri[1:]-tri[0]);entry[:3]=p
        return entry,slots[idx]
    centre_depth=surface(center)[0][:3]@axis
    m=64
    angle=np.arange(m)*2*np.pi/m
    a,b=np.cos(angle),np.sin(angle)
    contour=center+a[:,None]*major+b[:,None]*minor
    # The long B pressing dies into the roof towards the tail. Upper/lower ports
    # instead use a tight rolled mouth following the local hull inclination.
    if lateral:
        # Offset in the ellipse's own axes: every nested ellipse encloses the bore.
        outer=center+.48*major+a[:,None]*(major*2.08)+b[:,None]*(minor*1.74)
    else:
        outer=center+a[:,None]*(major*1.21)+b[:,None]*(minor*1.33)
    reach=65 if lateral else 30
    cut(outer,xy,axis,centre_depth,reach)
    radii=[0,.08,.22,.47,.72,.88,1]
    heights=[0,.09,.55,1.8,3.15,3.14,2.5] if lateral else [0,.025,.15,.48,.82,.86,.58]
    q=np.array([outer+(contour-outer)*t for t in radii])
    payload=[]
    taper=.32+.68*np.clip(.5+(contour[:,1]-center[1])/40,0,1) if lateral else np.ones(m)
    for qs,h in zip(q,heights):
        data=[surface(point) for point in qs]
        layer=np.array([p for p,s in data])
        layer[:,:3]+=axis*(h*taper)[:,None]
        payload.append(layer)
    payload=np.array(payload)
    # Intersect each pressing facet with the stock triangles in the chart.
    # Restoring each source face with its own UVs, slot and normals keeps the
    # original panel boundary continuous right through the shoulder.
    source_xy=triangles[:,:,xy]
    z=triangles@axis
    ids=np.flatnonzero((source_xy.max(1)>=outer.min(0)).all(1)&
        (source_xy.min(1)<=outer.max(0)).all(1)&(z.max(1)>centre_depth-reach)&(z.min(1)<centre_depth+reach))
    lo=source_xy[ids].min(1);hi=source_xy[ids].max(1)
    field=np.asarray(heights)[:,None]*taper
    # Smooth the pressing's lighting without averaging away the stock panel creases.
    # Taking derivatives on the two ring coordinates also handles the slanted ellipse.
    radial=np.gradient(q,radii,axis=0)
    around=(np.roll(q,-1,axis=1)-np.roll(q,1,axis=1))*.5
    basis=np.stack([radial,around],axis=-2)
    dh=np.stack([np.gradient(field,radii,axis=0),
                 (np.roll(field,-1,axis=1)-np.roll(field,1,axis=1))*.5],axis=-1)
    gradients=np.linalg.solve(basis,dh[...,None])[...,0]
    gradients[0]=0
    for i in range(len(q)-1):
        for j in range(m):
            k=(j+1)%m
            for corners in [[(i,j),(i,k),(i+1,k)],[(i,j),(i+1,k),(i+1,j)]]:
                chart_tri=np.array([q[u,v] for u,v in corners])
                h=np.array([field[u,v] for u,v in corners])
                g=np.array([gradients[u,v] for u,v in corners])
                barycentric=np.linalg.inv(chart_tri[1:]-chart_tri[0])
                ccw=chart_tri if np.linalg.det(chart_tri[1:]-chart_tri[0])>0 else chart_tri[::-1]
                mask=(hi>=ccw.min(0)).all(1)&(lo<=ccw.max(0)).all(1)
                for idx in ids[mask]:
                    poly=original[idx]
                    for p0,p1 in zip(ccw,np.roll(ccw,-1,axis=0)):
                        poly,_=halfplane(poly,xy,p0,p1)
                        if poly is None or len(poly)<3:break
                    if poly is None or len(poly)<3:continue
                    poly=poly.copy()
                    weights=(poly[:,xy]-chart_tri[0])@barycentric
                    delta=weights@(h[1:]-h[0])+h[0]
                    poly[:,:3]+=delta[:,None]*axis
                    n=poly[:,3:6]
                    n-=((n@axis)[:,None]*chart(g[0]+weights@(g[1:]-g[0])))
                    n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
                    body.add(poly,slots[idx])
    outerlip=payload[-1,:,:3]
    # Use a flat exit plane along its actual manoeuvring axis. The collar depth
    # absorbs the local skin slope, keeping even the low side of the lip proud.
    mouth=(np.min(outerlip@axis)+1.0)
    liner_mesh=pieces[2525+(side>0)]
    metal_mesh=pieces[2527+(side>0)]
    return_mesh=pieces[2529+(side>0)]
    def ring(size,w):return chart(center+(contour-center)*size)+axis*w
    towards=lambda i:unit(chart(center-contour[i]))
    lipin=chart(center+(contour-center)*.978)+axis*((outerlip@axis)-1.10)[:,None]
    strip(return_mesh,outerlip,lipin,0,lambda i:unit(axis+towards(i)))
    # Outside the maximum 0.9435-radius mounting seat at every depth.
    well=ring(.971,mouth-10.)
    strip(liner_mesh,lipin,well,1,towards)
    strip(liner_mesh,well,ring(.41,mouth-10.5),0,lambda i:axis)
    liner_mesh.facet(ring(.43,mouth-10.65),axis)
    # Reuse the reviewed Blender source. Fit its elliptic footprint to the
    # opening while preserving individual petals, underlaps, rim and inner sleeve.
    for ob in nozzle_obs:
        data=ob.data;data.calc_loop_triangles()
        for t in data.loop_triangles:
            local=np.array([list(data.vertices[i].co) for i in t.vertices])
            qs=center+(local[:,0:1]/.098)*major*.85+(local[:,1:2]/.044)*minor*.85
            pts=chart(qs)+axis*(mouth+(local[:,2]-.0415)*123.)[:,None]
            n=np.cross(pts[1]-pts[0],pts[2]-pts[0])
            det=np.linalg.det(np.column_stack((chart(major),chart(minor),axis)))
            normal=unit(n)*(1 if det>0 else -1)
            mat=data.materials[t.material_index].name
            index={'Smoked titanium':0,'Burnished cut edge':1,'Recessed overlap':2,'Graphite liner':3,'Shadow well':3}[mat]
            start=len(metal_mesh.slots)
            metal_mesh.facet(pts,normal)
            metal_mesh.slots[start:]=[index]*(len(metal_mesh.slots)-start)
    stations.append(dict(name=name,axis=axis.tolist(),exit=(chart(center)+axis*mouth).tolist(),lipMinMax=[float(np.min(outerlip@axis)),float(np.max(outerlip@axis))]))

blend=ROOT/'Automation/Evidence/K01Port18Study/petal-nozzle/K01-short-nozzle.blend'
with bpy.data.libraries.load(str(blend),link=False) as (available,loaded):
    loaded.objects=[n for n in available.objects if n.startswith(('0','Petal '))]
nozzle_obs=loaded.objects
assert len(nozzle_obs)==14
for sign,suffix in [(-1,'port'),(1,'starboard')]:
    build_port('side-'+suffix,sign,[0,sign,0],[0,2],[611,223],[-24,18],[8,9],True)
    for station,x,y in [('fore',397,282),('aft',-981,265)]:
        for label,d in [('upper',1),('lower',-1)]:
            mount_x=345 if station=='fore' and d<0 else x
            build_port('-'.join([station,suffix,label]),sign,[0,0,d],[0,1],[mount_x,y*sign],[25,0],[0,15],False)
assert len(stations)==10
io.HERE=OUT
io.ASSET=source['asset'].split('/Meshes/')[0]
body_key='part_02484';io.ORIGINS[body_key]=np.array(source['pivotCm'])
manifest={body_key:io.register(body_key,body,stock_mats,uv,source['sha256'],dict(sourcePivotCm=source['pivotCm']))}
for k,mesh in pieces.items():
    key=f'part_{k:05d}';origin=np.array(rows[key]['origin'])
    mats=lining if k<=2526 else bare if k<=2528 else edge
    io.ORIGINS[key]=origin;io.ASSET='/Game/Wayfarer'
    row=io.register(key,mesh,mats,['UVMap','UV1'],hashlib.sha256((ROOT/'SourceData/FBX/batch_013.fbx').read_bytes()).hexdigest(),dict(sourcePivotCm=origin.tolist()))
    row['asset']='/Game/Wayfarer/Meshes/batch_013_'+key
    manifest[key]=row
(OUT/'manifest.json').write_text(json.dumps({'parts':manifest},indent=2))
(OUT/'stations.json').write_text(json.dumps(stations,indent=2))
print('OUTLETS',[(s['name'],np.round(s['exit'],1).tolist()) for s in stations])
