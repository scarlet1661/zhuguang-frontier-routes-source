"""Rebuild only the stamped Y rib and its surrounding sheet, with edges following its profile."""
import json, sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01ServiceLadder930.geometry import io
ev=here.parents[1]/'Automation/Evidence'
source=ev/'K01VentTrim938/model';out=ev/here.name/'model';out.mkdir(exist_ok=True,parents=True)
name='SM_K01_Vent936Tray'
base=json.loads((source/'manifest.json').read_bytes())['parts'][name]
def readmesh(path,row):
    return io.read_surface(io.source.batch_models(path/row['fbx'],{name})[name],100,np.array(row['pivotCm']))
assert sha256((source/base['fbx']).read_bytes()).hexdigest()==base['sha256']
old=readmesh(source,base)
replaced=49*53*2
floor=np.asarray(old.faces[:replaced]);slot=list(base['slotAssets']).index('Sage')
assert set(old.slots[:replaced])=={slot}
def edge_counts(triangles):
    counts=Counter()
    for t in triangles:
        xy=[tuple(v) for v in t[:,:2].round(4)]
        for a,b in zip(xy,xy[1:]+xy[:1]):counts[tuple(sorted((a,b)))]+=1
    return counts
def perimeter(triangles):return {e for e,n in edge_counts(triangles).items() if n==1}
boundary=perimeter(floor)
points={v for e in boundary for v in e}
outer=sorted(points,key=lambda v:np.arctan2(v[1]+217,v[0]+85))
assert len(points)==204 and all(tuple(sorted((a,b))) in boundary for a,b in zip(outer,outer[1:]+outer[:1]))
corner_by_xy={tuple(v[:2].round(4)):v.copy() for tri in floor for v in tri if tuple(v[:2].round(4)) in points}
outline=np.array([corner_by_xy[v][:2] for v in outer])
# Fit the original flat sheet at the perimeter. Preserve the full measured boundary, including the chamfer samples.
z=np.array([corner_by_xy[v][2] for v in outer])
gradient=np.linalg.lstsq(np.column_stack([outline,np.ones(len(z))]),z,rcond=None)[0]
assert np.max(abs(np.column_stack([outline,np.ones(len(z))])@gradient-z))<.001
def unit(a):return a/np.linalg.norm(a)
def vertex(xy,bump,g):
    n=unit(np.r_[-g,1.])
    return np.r_[xy,np.dot(xy,gradient[:2])+gradient[2]+bump,n,xy/80.,xy/80.]
centre=np.array([-85.,-215.])
ends=np.array([[-85.,-241.],[-67.,-195.],[-104.,-196.]])
axis=[unit(end-centre) for end in ends];left=[np.array([-v[1],v[0]]) for v in axis]
# Offset contour in the concave junction. The quadratic rounds each re-entrant corner
# and shares its tangent with the neighbouring straight walls.
miters=[]
for i,d in enumerate(axis):
    bisector=unit(d+axis[(i+1)%3])
    miters.append(bisector/np.dot(bisector,left[i]))
def contour(width):
    coords=[];tangents=[]
    def put(p,t):coords.append(p);tangents.append(unit(t))
    for i,(tip,d,n) in enumerate(zip(ends,axis,left)):
        j=(i+1)%3
        before=centre+width*(miters[i-1]+.75*d)
        after=centre+width*(miters[i]+.75*d)
        # Identical subdivision along the two sides keeps the apex welded when width is zero.
        for t in (0.,.22,.48,.74):put((1-t)*before+t*(tip-width*n),d)
        for a in np.linspace(-np.pi/2,np.pi/2,17)[:-1]:
            put(tip+width*(np.cos(a)*d+np.sin(a)*n),-np.sin(a)*d+np.cos(a)*n)
        for t in (0.,.26,.52,.78):put((1-t)*(tip+width*n)+t*after,-d)
        m=centre+width*miters[i]
        nxt=centre+width*(miters[i]+.75*axis[j])
        for t in np.linspace(0,1,9)[:-1]:
            put((1-t)**2*after+2*t*(1-t)*m+t*t*nxt,-(1-t)*d+t*axis[j])
    return np.array(coords),np.array(tangents)
w0,_=contour(0);w1,tan=contour(1)
outward=np.column_stack([tan[:,1],-tan[:,0]])
speed=np.einsum('ij,ij->i',outward,w1-w0)
assert min(speed)>.9
mesh=io.Surface()
def face(a,b,c):
    v=np.array([a,b,c]);e=v[1,:2]-v[0,:2];f=v[2,:2]-v[0,:2]
    area=e[0]*f[1]-e[1]*f[0]
    if abs(area)<1e-8:return
    mesh.add(v if area>0 else v[[0,2,1]],slot)
last=None
for distance in np.linspace(0,3.3,17):
    u=distance/3.3;bump=.9*(1+np.cos(np.pi*u))
    slope=-.9*np.pi/3.3*np.sin(np.pi*u)
    ring=[vertex(xy,bump,gradient[:2]+slope*n/s) for xy,n,s in zip(w0+distance*(w1-w0),outward,speed)]
    if last is not None:
        for i in range(len(ring)):
            j=(i+1)%len(ring);face(last[i],ring[i],ring[j]);face(last[i],ring[j],last[j])
    last=ring
xy=np.vstack((outline,np.array(last)[:,:2]))
polygons=[list(range(len(outline))),list(range(len(outline),len(xy)))]
_,_,faces,orig,_,owners=delaunay_2d_cdt([Vector(v) for v in xy],[],polygons,0,1e-6)
flat=[corner_by_xy[p] for p in outer]+last
for tri,owner in zip(faces,owners):
    if 0 in owner and 1 not in owner:
        assert len(tri)==3 and all(len(orig[i])==1 for i in tri)
        face(*(flat[orig[i][0]] for i in tri))
new_count=len(mesh.faces)
edges=edge_counts(mesh.faces)
assert max(edges.values())==2 and {e for e,v in edges.items() if v==1}==boundary
mesh.faces.extend(old.faces[replaced:]);mesh.slots.extend(old.slots[replaced:])
io.HERE=out;io.ASSET='/Game/K01Vent936';io.ORIGINS[name]=np.array(base['pivotCm'])
row=io.register(name,mesh,base['slotAssets'],['UVMap','UV1'],base['sha256'],{'sourcePivotCm':base['sourcePivotCm']})
# Avoid an extra round of Blender loop-normal quantisation on every untouched fitting.
dest=out/row['fbx']
raw=io.source.batch_models(dest,{name})[name];idx=io.source.triangles(raw)
authored=np.asarray(mesh.faces);flip=np.array([1,-1,1])
v=raw['V'][raw['corners'][idx]]*100*flip
order=np.linalg.norm(v[:,:,None]-authored[:,None,:,:3],axis=3).argmin(2)
assert np.all(np.sort(order,axis=1)==np.arange(3))
assert np.max(abs(v-np.take_along_axis(authored[:,:,:3],order[:,:,None],axis=1)))<.001
normals=raw['N'].copy();normals[idx]=np.take_along_axis(authored[:,:,3:6],order[:,:,None],axis=1)*flip
sys.path.insert(0,str(here.parents[2]/'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/source-hard-surface-p1'))
import k6_fbxio as fx
doc=fx.read(dest);layer=next(k for k in doc['top'] if k.name=='Objects').one('Geometry').one('LayerElementNormal')
if fx.value(layer.one('ReferenceInformationType').props[0])==b'Direct':
    layer.one('Normals').props[0]=fx.array('d',normals.ravel())
else:
    values,index=np.unique(normals,axis=0,return_inverse=True)
    layer.one('Normals').props[0]=fx.array('d',values.ravel())
    layer.one('NormalsIndex').props[0]=fx.array('i',index.ravel())
dest.write_bytes(fx.write_bytes(doc));row['sha256']=sha256(dest.read_bytes()).hexdigest()
back=readmesh(out,row)
err=np.max(np.abs(np.asarray(back.faces[new_count:])-np.asarray(old.faces[replaced:])))
assert err==0 and list(back.slots[new_count:])==list(old.slots[replaced:])
(out/'manifest.json').write_text(json.dumps({'parts':{name:row}},indent=2))
report={'oldSheetTriangles':replaced,'newSheetTriangles':new_count,'protectedTriangles':len(old.faces)-replaced,'maxProtectedCornerDifference':err,'matchedPerimeterEdges':len(boundary),'crossSectionWidthCm':6.6,'crestHeightCm':1.8}
(out/'sheet.json').write_text(json.dumps(report,indent=2));print(report)

