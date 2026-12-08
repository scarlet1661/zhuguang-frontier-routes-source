"""K-01 roof well: three fixed dress pieces on the accepted inner pan, ship centimetres."""
import json, math, sys
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01ServiceLadder930 import geometry as g
io=g.io
ev=here.parents[1]/'Automation/Evidence'
prev=ev/'K01VentService937/model'
out=ev/here.name/'model'
out.mkdir(parents=True,exist_ok=True)
key='SM_K01_Vent936Tray'
base=json.loads((prev/'manifest.json').read_bytes())['parts'][key]
def surface(root,r):
    raw=io.source.batch_models(root/r['fbx'],{r['part']})[r['part']]
    return io.read_surface(raw,100,np.asarray(r['pivotCm']))
pan=surface(prev,base)
ivory,dark,graphite,metal,sage,ochre=range(6)
assert list(base['slotAssets'])==list(g.MATERIALS)
source_count=len(pan.faces)
# Ground each mounting foot against the actual stamped pan, using only its original floor triangles.
floor=np.asarray(pan.faces[:49*53*2])[:,:,:3]
assert floor[:,:,2].max()<310
def tree(f):
    return BVHTree.FromPolygons(f.reshape(-1,3).tolist(),np.arange(f.size//3).reshape(-1,3).tolist(),all_triangles=True)
ground=tree(floor)
def height(x,y):
    hit=ground.ray_cast(Vector((x,y,340)),Vector((0,0,-1)),80)[0]
    assert hit is not None,(x,y)
    return hit.z
def plate(m,c,size,slot,r=.6):
    g.slab(m,c,size,slot,r,.18,2)
def cyl(m,c,z1,z2,r,slot,n=20):
    g.tube(m,(*c,z1),(*c,z2),r,slot,n)
def cable(m,points,r,slot,n=10):
    pts=np.asarray(points,float);centres=[pts[0]]
    for a,b,c in zip(pts,pts[1:],pts[2:]):
        ab=b-a;bc=c-b;d=min(1.65,.38*np.linalg.norm(ab),.38*np.linalg.norm(bc))
        start=b-ab/np.linalg.norm(ab)*d;end=b+bc/np.linalg.norm(bc)*d
        centres.extend((1-t)**2*start+2*(1-t)*t*b+t*t*end for t in np.linspace(0,1,6))
    centres.append(pts[-1]);rings=[]
    for i,p in enumerate(centres):
        tangent=centres[min(i+1,len(centres)-1)]-centres[max(i-1,0)]
        tangent/=np.linalg.norm(tangent)
        u=np.cross(tangent,[0,0,1]);u/=np.linalg.norm(u);v=np.cross(tangent,u)
        rings.append([p+r*(u*math.cos(a)+v*math.sin(a)) for a in np.arange(n)*2*math.pi/n])
    for a,b in zip(rings,rings[1:]):g.band(m,np.array(a),np.array(b),slot)
def head(m,x,y,z,r=.62):
    cyl(m,(x,y),z-.12,z+.18,r,metal,12)
    plate(m,(x,y,z+.19),(r*1.24,.19,.06),graphite,.07)
def feet(m,xys,z):
    for x,y in xys:
        low=height(x,y)-.18
        assert low<z
        cyl(m,(x,y),low,z,1.16,graphite,14)
def cooling_block(m):
    x,y=-85.,-198.
    corners=[(x+dx,y+dy) for dx in (-9.5,9.5) for dy in (-4.1,4.1)]
    z=max(height(a,b) for a,b in corners)+1.15
    feet(m,corners,z)
    plate(m,(x,y,z+.43),(22.2,12.6,.92),metal,1.)
    plate(m,(x,y,z+1.35),(18.6,11.7,1.15),graphite,1.15)
    # Taper the fin ends into the foot. A narrow machined crown makes each slot readable.
    for dx in np.linspace(-7.35,7.35,7):
        cap=z+5.50-.25*(abs(dx)/7.35)**2
        profile=np.array([(y-5.5,z+1.9),(y-5.45,cap-1.65),(y-4.45,cap-.30),
                          (y-3.7,cap),(y+3.85,cap),(y+5.45,cap-1.15),(y+5.5,z+1.9)])
        a=g.ring(profile,x+dx-.48,0);b=g.ring(profile,x+dx+.48,0)
        g.band(m,a,b,metal)
        for end,normal in [(a,[-1,0,0]),(b,[1,0,0])]:
            for i in range(len(end)):g.face(m,[end.mean(0),end[i],end[(i+1)%len(end)]],normal,graphite)
    for a,b in corners:head(m,a,b,z+.92,.52)
def terminal_bank(m):
    x,y=-104.,-201.
    pts=[(x-6.9,y),(x+6.9,y)]
    z=max(height(a,b) for a,b in pts)+1.1
    feet(m,pts,z)
    plate(m,(x,y,z+.51),(17.4,8.9,1.1),metal,1.0)
    plate(m,(x,y,z+1.66),(15.1,7.25,1.4),dark,.85)
    for i,dx in enumerate((-4.55,0,4.55)):
        cx=x+dx
        plate(m,(cx,y,z+2.75),(3.78,5.85,1.1),sage,.7)
        cyl(m,(cx,y),z+3.2,z+3.95,1.56,ivory,18)
        cyl(m,(cx,y),z+3.95,z+4.38,.97,metal,6)
        plate(m,(cx,y,z+4.41),(1.04,.22,.11),dark,.08)
        # Three insulated leads turn together into the existing rear junction housing.
        bend_y=y-6.9-i*1.15;entry_x=-111.6-i*1.15
        cable(m,[(cx,y-2.3,z+2.75),(cx,bend_y+1.7,z+2.75),(cx-1.7,bend_y,309.9),
                 (entry_x,bend_y,309.9),(entry_x,-200.3,311.6),(entry_x,-197.55,312.2)],.43,graphite)
    plate(m,(-112.75,-197.42,312.4),(5.35,1.65,1.60),sage,.36)
    for dx in (-2.3,2.3):plate(m,(x+dx,y,z+3.45),(.58,6.75,2.9),graphite,.22)
def capped_port(m):
    x,y=-91.,-222.7
    corners=[(x-3.95,y-2.75),(x+3.95,y+2.75)]
    z=max(height(a,b) for a,b in corners)+.65
    feet(m,corners,z)
    plate(m,(x,y,z+.38),(10.8,8.6,.82),sage,1.0)
    cyl(m,(x,y),z+.75,z+1.28,3.65,dark,28)
    cyl(m,(x,y),z+1.26,z+2.14,3.22,metal,6)
    cyl(m,(x,y),z+2.1,z+3.52,2.96,graphite,28)
    for angle in np.arange(12)*math.pi/6:
        a,b=x+2.86*math.cos(angle),y+2.86*math.sin(angle)
        cyl(m,(a,b),z+2.19,z+3.5,.33,graphite,8)
    cyl(m,(x,y),z+3.50,z+3.69,2.64,sage,28)
    plate(m,(x,y,z+3.80),(3.38,.62,.31),metal,.22)
    for a,b in corners:head(m,a,b,z+.82,.50)
    cable(m,[(x-2.7,y-.5,z+2.80),(x-5.6,y-1.2,z+2.15),(x-6.2,y-4.45,z+1.25),
             (x-4.9,y-5.75,z+.72),(x-3.9,y-4.65,z+.72),(x-3.95,y-2.75,z+.75)],.32,dark)
groups={}
for name,make in [('CoolingBlock',cooling_block),('TerminalBank',terminal_bank),('CappedPort',capped_port)]:
    m=io.Surface();make(m)
    groups[name]={'start':len(pan.faces),'triangles':len(m.faces)}
    pan.faces.extend(m.faces);pan.slots.extend(m.slots)
io.HERE=out;io.ASSET='/Game/K01Vent936';io.ORIGINS[key]=np.array(base['pivotCm'],float)
row=io.register(key,pan,base['slotAssets'],['UVMap','UV1'],base['sha256'],{'sourcePivotCm':base['sourcePivotCm']})
# Check original corners, normals, material indices and both UV channels after the actual FBX round trip.
back=surface(out,row);old=surface(prev,base)
original=np.asarray(old.faces);readback=np.asarray(back.faces[:source_count])
assert np.max(np.abs(original-readback))<.0005
assert list(old.slots)==list(back.slots[:source_count])
(out/'manifest.json').write_text(json.dumps({'parts':{key:row}},indent=2))
(out/'groups.json').write_text(json.dumps(groups,indent=2))
print('Original',source_count,'Additions',groups)

