"""Reshape the blanket from its supported footprint. Distances are ship centimetres."""
from pathlib import Path
import hashlib
import json
import math
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def geometry(obj):
    mesh=obj.data
    mesh.calc_loop_triangles()
    triangles=[tuple(p.vertices) for p in mesh.loop_triangles]
    verts=np.asarray([tuple(obj.matrix_world@v.co) for v in mesh.vertices],dtype=float)
    return verts,triangles,BVHTree.FromPolygons(verts,triangles,all_triangles=True)


def levels(tree,x,y):
    origin=Vector((x,y,110))
    result=[]
    while origin.z>60:
        pt,_,_,_=tree.ray_cast(origin,Vector((0,0,-1)),origin.z-60)
        if pt is None:break
        result.append(round(pt.z,4))
        origin=pt+Vector((0,0,-.003))
    return result


source=Path(bpy.data.filepath)
obj=bpy.data.objects['H18 | Sleep | duvet']
sheet=bpy.data.objects['H18 | Sleep | fitted sheet']
verts,tris,bvh=geometry(obj)
sv,sf,fitted=geometry(sheet)
if '--inspect' in sys.argv:
    print('topology',len(verts),len(tris),len(obj.data.uv_layers),obj.matrix_world)
    for x in (168,190,215,252,298,326):
        print(x,[(y,levels(bvh,x,y),levels(fitted,x,y)) for y in (181,188,202,235,262,282,290)])
    raise SystemExit

def smooth(t):
    t=max(0.,min(1.,t))
    return t*t*(3.-2.*t)


def gauss(x,w):
    return math.exp(-(x/w)**2)


def shape(x,y,z):
    # Body folds grow out of the cloth gathered at the head and the turned free hem.
    loft=smooth((z-81.65)/1.52)
    edge=smooth((y-181)/10)*smooth((292-y)/13)*smooth((330-x)/16)*smooth((x-177)/12)
    v=y-213
    d1=x-(196+.43*v+.003*v*v)
    d2=y-(202+.13*(x-223)+.0013*(x-223)**2)
    wave1=(4.55*gauss(d1,6.8)-1.12*gauss(d1-9.2,4.4))*gauss(v-8,39)
    wave2=(2.12*gauss(d2,5.8)-.82*gauss(d2+7.2,4.3))*gauss(x-246,42)
    settle=-1.05*gauss(x-244-.18*v,26)*gauss(y-244,19)
    at_foot=1.36*gauss(x-292+.21*(y-225),7)*gauss(y-230,24)
    znew=z+edge*loft*(wave1+wave2+settle+at_foot)
    # The underside rests on the existing fitted sheet, retaining a small drawing clearance.
    if 170<x<329 and 185<y<289 and 80.65<z<82.4:
        pt,_,_,_=fitted.ray_cast(Vector((x,y,100)),Vector((0,0,-1)),30)
        if pt is not None:
            znew-=min(.64,max(0.,z-pt.z-.035))*(1-loft)*edge
    if zone.name.endswith(('62C','62D','62E','62F')):
        # A gathered head hem stays on the bed on both sides of the fold.
        # The gradient in projected length draws the check pattern with the fabric.
        pivot=196.+.15*(y-213)
        span=pivot-x
        if span<=0:return x,y,znew
        width=30.+4.*gauss(y-219,28)
        peak=math.radians(57)*smooth((y-179.)/24.)*smooth((285.-y)/50.)
        def theta(t):
            if t>=width:return 0.
            return peak*math.sin(2*math.pi*t/width)*smooth(t/4.5)*smooth((width-t)/4.5)
        bent=min(span,width)
        dt=bent/32
        along=span-bent
        height=0.
        for j in range(32):
            a=theta((j+.5)*dt)
            along+=dt*math.cos(a)
            height+=dt*math.sin(a)
        a=theta(span)
        # Gradually remove the diagonal loft where it meets the head gather.
        # Turning it off only on one side of the pivot put a crease across the checks.
        transition=smooth(span/14.) if zone.name.endswith(('62E','62F')) else 1.
        znew-=edge*loft*wave1*(1-smooth((x-190)/15))*transition
        dz=znew-82.5
        return pivot-along+dz*math.sin(a),y,82.5+height+dz*math.cos(a)
    if zone.name.endswith('62B'):
        # A single diagonal fold axis rolls the loose corner back onto the cover.
        # Constant curvature across its width avoids pulling the mesh into a fan.
        normal=np.array([-1.,-.48])/math.hypot(1.,.48)
        span=(x-188.)*normal[0]+(y-194.)*normal[1]
        if span<=0:return x,y,znew
        def angle(t):
            return math.radians(188)*smooth(t/17.2)
        dt=span/36
        along=0.; height=0.
        for j in range(36):
            a=angle((j+.5)*dt)
            along+=dt*math.cos(a)
            height+=dt*math.sin(a)
        a=angle(span)
        # The fold lumen is measured at half fill thickness.
        dz=znew-82.15
        retract=along-span-dz*math.sin(a)
        return x+retract*normal[0],y+retract*normal[1],82.15+height+dz*math.cos(a)
    pivot=182.5+3.6*gauss(y-213,24)+.7*math.sin((y-190)/18)
    span=max(0.,pivot-x)
    if span<=0:return x,y,znew
    strength=smooth((y-180.8)/14)*smooth((283.-y)/46)
    peak=math.radians(134)*strength
    def angle(t):
        return peak*smooth((t-1.7)/14.8)
    # Integrate a curved strip from the stationary body toward the free edge.
    # Bending both skins about the same midsurface keeps a real continuous return.
    dt=span/24
    xx=pivot
    zz=81.5
    for j in range(24):
        a=angle((j+.5)*dt)
        xx-=dt*math.cos(a)
        zz+=dt*math.sin(a)
    a=angle(span)
    dz=znew-81.5
    return xx+dz*math.sin(a),y,zz+dz*math.cos(a)


zone=Path(sys.argv[-1])
assert zone.is_absolute() and zone in [source.parent.with_name(source.parent.name+k) for k in ('62A','62B','62C','62D','62E','62F')]
assert np.allclose(np.asarray(obj.matrix_world),np.identity(4))
original=verts.copy()
newverts=np.array([shape(*p) for p in original])
if zone.name.endswith(('62D','62E','62F')):
    # Relax measured yarn-length changes after bending. The hem and binding are
    # still the original closed mesh. Move both skins without pulling off the bed.
    edges=np.asarray([e.vertices[:] for e in obj.data.edges])
    i,j=edges.T
    lengths=np.linalg.norm(original[i]-original[j],axis=1)
    live=np.linalg.norm(newverts-original,axis=1)>.008
    live &= (original[:,1]>186.) & (original[:,2]>80.65)
    active=(live[i]|live[j]) & (lengths>.04)
    i,j,lengths=i[active],j[active],lengths[active]
    mobility=live.astype(float)
    # Keep unchanged boundaries fixed and stop the lower skin passing through its support.
    floor=np.full(len(original),-np.inf)
    for k in np.flatnonzero(live):
        xx,yy,zz=original[k]
        if zz<82.25:
            pt,_,_,_=fitted.ray_cast(Vector((xx,yy,100)),Vector((0,0,-1)),36)
            if pt is not None and zz>pt.z:floor[k]=pt.z+.024
    target=newverts.copy()
    den=mobility[i]+mobility[j]
    n=len(newverts)
    count=np.bincount(np.r_[i,j],minlength=n).clip(1)
    for sweep in range(175):
        delta=newverts[j]-newverts[i]
        d=np.linalg.norm(delta,axis=1)
        err=d/lengths-1.
        gain=(err-np.clip(err,-.024,.024))*lengths/np.maximum(d,1e-9)
        corr=delta*(gain/den)[:,None]
        for axis in range(3):
            shift=np.bincount(i,weights=corr[:,axis]*mobility[i],minlength=n)
            shift-=np.bincount(j,weights=corr[:,axis]*mobility[j],minlength=n)
            newverts[:,axis]+=1.28*shift/count
        newverts+=(target-newverts)*.0015
        newverts[:,2]=np.maximum(floor,newverts[:,2])
if zone.name.endswith('62F'):
    # Filter the measured upper skin at the fold junction. Carry the adjustment
    # through the fill while keeping the underside supported on the fitted sheet.
    surface=BVHTree.FromPolygons(newverts.tolist(),tris,all_triangles=True)
    xs=np.arange(176,224,dtype=float)
    ys=np.arange(185,276,dtype=float)
    heights=np.array([[surface.ray_cast(Vector((x,y,110)),Vector((0,0,-1)),45)[0].z
                       for x in xs] for y in ys])
    offsets=np.arange(-9,10)
    weights=np.exp(-.5*(offsets/3.2)**2)
    weights/=weights.sum()
    def average(line):
        return np.convolve(np.pad(line,9,mode='edge'),weights,mode='valid')
    correction=np.apply_along_axis(average,0,np.apply_along_axis(average,1,heights))-heights
    for i,(x,y,z) in enumerate(newverts.copy()):
        if xs[0]<x<xs[-1] and ys[0]<y<ys[-1]:
            cx,cy=int(x-xs[0]),int(y-ys[0])
            dx,dy=x-xs[0]-cx,y-ys[0]-cy
            a=correction[cy,cx]*(1-dx)+correction[cy,cx+1]*dx
            b=correction[cy+1,cx]*(1-dx)+correction[cy+1,cx+1]*dx
            pivot=196.+.15*(y-213)
            weight=smooth((17-abs(x-pivot))/8)*smooth((y-185)/7)*smooth((275-y)/16)
            sheet_hit=fitted.ray_cast(Vector((x,y,110)),Vector((0,0,-1)),45)[0]
            if sheet_hit is not None:
                weight*=smooth((z-sheet_hit.z-.45)/1.55)
            newverts[i,2]=z+weight*((1-dy)*a+dy*b)
obj.data.vertices.foreach_set('co',newverts.astype('f4').flatten())
obj.data.update()
verts,tris,newbed=geometry(obj)
sets=[set(t) for t in tris]
selfhits=[(i,j) for i,j in newbed.overlap(newbed) if i<j and not sets[i]&sets[j]]
originalsheet=len(bvh.overlap(fitted))
newsheet=len(newbed.overlap(fitted))
print('CONTACT:',len(selfhits),originalsheet,newsheet,flush=True)
if selfhits:
    print('SELF SAMPLE',[(verts[tris[a][0]].round(2).tolist(),verts[tris[b][0]].round(2).tolist()) for a,b in selfhits[:4]])
assert not selfhits and newsheet<=originalsheet,(selfhits[:10],newsheet)
probes={}
for name in ('H18 | Sleep | pillowcase','H18 | Sleep | pillow insert','H22 | Sleep curtain | tied curtain'):
    neighbor=bpy.data.objects.get(name)
    assert neighbor is not None,name
    _,_,near=geometry(neighbor)
    probes[name]=[len(t.overlap(near)) for t in (bvh,newbed)]
    assert probes[name][1]==0,probes
edgepairs=np.asarray([e.vertices[:] for e in obj.data.edges])
def lengths(v):
    return np.linalg.norm(v[edgepairs[:,0]]-v[edgepairs[:,1]],axis=1)
old,new=lengths(original),lengths(verts)
strain=np.abs(new[old>.08]/old[old>.08]-1)
metrics=dict(maxRiseCm=float((verts-original)[:,2].max()),maxHorizontalCm=float(abs(verts-original)[:,:2].max()),
             edgeStrainP95=float(np.percentile(strain,95)),edgeStrainP99=float(np.percentile(strain,99)),
             selfPairs=len(selfhits),sheetPairs=[originalsheet,newsheet],neighbors=probes,
             topAndBottom={f'{x},{y}':[levels(t,x,y) for t in (bvh,newbed)] for x,y in [(171,211),(185,228),(197,211),(252,243),(303,253)]})
meta=read(source.parent/'changes.json')
assert sha(source)==meta['modelSHA256']
target,=[r for r in meta['changes'] if r['object']==obj.name]
ship=verts*[1,-1,1]
target.update(boundsMin=ship.min(0).tolist(),boundsMax=ship.max(0).tolist())
zone.mkdir(exist_ok=True)
dest=zone/('K01-HAB-'+zone.name+'.blend')
assert not dest.exists()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
meta.update(previous=source.name,previousSHA256=sha(source),ticket=dest.stem,model=dest.name,
            modelSHA256=sha(dest),duvetGather=metrics)
(zone/'changes.json').write_text(json.dumps(meta,ensure_ascii=False,indent=1),encoding='utf8')
(zone/'duvet62.json').write_text(json.dumps(metrics,indent=1),encoding='utf8')
print('BED SHAPE',metrics)
