"""Form the metal return INSIDE MAIN932's moving cover, using its own outer triangles as the trim surface."""
from pathlib import Path
from hashlib import sha256
import json, sys
import numpy as np
from mathutils.bvhtree import BVHTree

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Nozzle832.model import build as io
from Exterior748.model import clip, norm

evidence=here.parents[1]/'Automation/Evidence'
model=evidence/here.name/'model'
model.mkdir(exist_ok=True,parents=True)
old=evidence/'K01FlushLadder932/model'
name='SM_K01_FlushSkin'
row=json.loads((old/'manifest.json').read_bytes())['parts'][name]
fbx=old/row['fbx']
assert sha256(fbx.read_bytes()).hexdigest()==row['sha256']
raw=io.source.batch_models(fbx,{name})[name]
stock=io.read_surface(raw,100,np.zeros(3))
mats=dict(row['slotAssets'])
for k in ['Graphite','SkirtMetal','FootSteel','Amber']:
    mats[k]='/Game/K01ShellMatch830/Materials/MI_K01_'+k
port=list(mats).index('mat_k01port')
metal=list(mats).index('FootSteel')
ochre=list(mats).index('Amber')
front=np.array([f for f,s in zip(stock.faces,stock.slots) if s==port])
pts=front[:,:,:3]
tree=BVHTree.FromPolygons(pts.reshape(-1,3).tolist(),np.arange(pts.size//3).reshape(-1,3).tolist(),all_triangles=True)
# Measure distance along the bent shell so the metal band keeps its physical width over the shoulder.
z=np.linspace(pts[:,:,2].min()+.002,pts[:,:,2].max()-.002,1300)
depth=np.array([tree.ray_cast((365,-500,float(h)),(0,1,0),250)[0].y for h in z])
station=np.r_[0.,np.cumsum(np.hypot(np.diff(z),np.diff(depth)))]
total=station[-1]
edge=pts[:,:,0].min(),pts[:,:,0].max()
def outline(inset):
    left,right=edge[0]+1.+inset,edge[1]-1.-inset
    lo,hi=1.1+inset,total-1.2-inset
    arcs=[]
    # Positive ship X is the left side on the port camera. Give its upper bend the longest return.
    for x,s,r,start in [(right,hi,17.,0),(left,hi,10.,90),(left,lo,9.,180),(right,lo,9.,270)]:
        radius=r-inset
        cx=x-radius if x==right else x+radius
        cs=s-radius if s==hi else s+radius
        t=np.deg2rad(np.linspace(start,start+90,11))
        arcs.extend(np.stack([cx+radius*np.cos(t),cs+radius*np.sin(t)],axis=1))
    return np.array(arcs)
# Outer graphite reveal, then a recessed return and a broader satin edge that comes back up to the skin.
sections=[(0.,0.),(1.85,.30),(2.55,.37),(4.35,.09),(5.0,0.)]
rings=[outline(a) for a,b in sections]
tiles=[]
for (j,(rim,inner)) in enumerate(zip(rings,rings[1:])):
    da,db=sections[j][1],sections[j+1][1]
    for n in range(len(rim)):
        k=(n+1)%len(rim)
        for coords,ys in [(np.array([rim[n],rim[k],inner[k]]),[da,da,db]),(np.array([rim[n],inner[k],inner[n]]),[da,db,db])]:
            det=np.linalg.det(np.column_stack([coords,np.ones(3)]))
            if abs(det)<1.e-8:continue
            if det<0:coords=coords[::-1];ys=ys[::-1]
            fit=np.linalg.solve(np.column_stack([coords,np.ones(3)]),ys)
            slot=list(mats).index(['Graphite','SkirtMetal','FootSteel','SkirtMetal'][j])
            # The lower straight wear edge is metal. The two amber keys are separate inside the corners.
            tiles.append((coords,coords.min(0),coords.max(0),fit,slot))
built=io.Surface()
projected=0.
def area(a):
    x,s=a[:,0],a[:,2]
    return .5*abs(np.dot(x,np.roll(s,-1))-np.dot(s,np.roll(x,-1)))
def add(poly,slot,fit=None):
    global projected
    if poly is None or len(poly)<3:return
    projected+=area(poly)
    q=poly[:,:10].copy()
    q[:,2]=poly[:,10]
    if fit is not None:
        relief=poly[:,[0,2]]@fit[:2]+fit[2]
        assert min(relief)>-.0001 and max(relief)<.371
        q[:,1]+=relief
        # Rotate the original corner normals by the angle of the formed bevel, keeping the skin shading through the turn.
        a,b,c=poly[:3,:3]; base=np.cross(np.array([b[0]-a[0],b[1]-a[1],q[1,2]-q[0,2]]),np.array([c[0]-a[0],c[1]-a[1],q[2,2]-q[0,2]]))
        new=np.cross(q[1,:3]-q[0,:3],q[2,:3]-q[0,:3])
        if np.linalg.norm(base)>1.e-9 and np.linalg.norm(new)>1.e-9:
            sign=1 if base[1]<0 else -1
            q[:,3:6]=norm(q[:,3:6]+sign*(norm(new)-norm(base)))
    built.add(q,slot)
for tri,slot in zip(stock.faces,stock.slots):
    if slot!=port:
        built.add(tri,slot)
        continue
    p=np.column_stack([tri,tri[:,2]])
    p[:,2]=np.interp(tri[:,2],z,station)
    projected=0.;inside,outside=clip(p,rings[0],True)
    for part in outside:add(part,port)
    if inside is not None and len(inside)>2:
        center,_=clip(inside,rings[-1])
        if center is not None and len(center)>2:
            off=edge[0]+5.95;end=edge[1]-5.95
            keys=[np.array([[off,6.0],[off+8.,6.0],[off,15.5]]),
                  np.array([[end-8.,6.0],[end,6.0],[end,15.5]])]
            paint=[center]
            for key in keys:
                rest=[]
                for fragment in paint:
                    inlay,remainder=clip(fragment,key,True)
                    add(inlay,ochre)
                    rest.extend(remainder)
                paint=rest
            for fragment in paint:add(fragment,port)
        low,high=inside[:,[0,2]].min(0),inside[:,[0,2]].max(0)
        for coords,tmin,tmax,fit,s in tiles:
            if np.any(tmax<low) or np.any(tmin>high):continue
            part,_=clip(inside,coords);add(part,s,fit)
    assert abs(area(p)-projected)<.001,(area(p),projected)
io.HERE=model;io.ASSET='/Game/K01Flush932';io.ORIGINS[name]=np.zeros(3)
new=io.register(name,built,mats,list(raw['UV']),row['sha256'],{'sourcePivotCm':[0,0,0]})
assert new['sectionTriangles']['Amber']>0 and new['sectionTriangles']['FootSteel']>0
(model/'manifest.json').write_text(json.dumps({'parts':{name:new}},indent=2))
print(new['sectionTriangles'], 'developedHeight',round(total,2),flush=True)

