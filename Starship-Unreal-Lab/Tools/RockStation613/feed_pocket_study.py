"""Site-space receiving-pocket design. Blender CPU rays, fixed MAIN624 player camera."""
import hashlib
import json
from collections import Counter
from pathlib import Path
import sys

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

lab=Path(__file__).resolve().parents[2]
ev=lab/'Automation/Evidence'
out=ev/'FeedPocket629'
out.mkdir(exist_ok=True)
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tree(tri):
    points=tri.reshape(-1,3)
    return BVHTree.FromPolygons(points.tolist(),np.arange(len(points)).reshape(-1,3).tolist(),all_triangles=True)

installed=read(ev/'Mouth624/desktop-installation.json')
assert sha(lab/'Content/World428/Data/assembly.json')==installed['installedAssemblySHA']
spec=read(ev/'Transfer622/clear/blockout.json')
with np.load(spec['siteFile']) as store: scene={k:store[k] for k in store}
scene['foundation574/rock00']=np.load(ev/'Rim621/candidate-rim.npy')
scene['northWall']=np.array(spec['vertices'])[spec['faces']]
scene['berth'][:,:,2]=-1.655
world=tree(np.concatenate(list(scene.values())))
floor=tree(scene['foundation574/rock00'])
wall=tree(scene['northWall'])
def ground(x,y):
    return float(floor.ray_cast(Vector((x,y,0)),Vector((0,0,-1)))[0].z)
def face_y(x,z):
    return float(wall.ray_cast(Vector((x,95,z)),Vector((0,1,0)))[0].y)

faces=[]
groups=[]
def quad(group,a,b,c,d):
    faces.extend([[a,b,c],[a,c,d]])
    groups.extend([group,group])
def ring(x,y,w,h,z):
    return [[x-w/2,y-h/2,z],[x+w/2,y-h/2,z],[x+w/2,y+h/2,z],[x-w/2,y+h/2,z]]
def sides(group,bottom,top):
    for k in range(4):quad(group,bottom[k],bottom[(k+1)%4],top[(k+1)%4],top[k])
def box(group,x,y,w,h,low,high):
    a,b=ring(x,y,w,h,low),ring(x,y,w,h,high)
    sides(group,a,b)
    quad(group,*b)
    quad(group,*a)

# A sloping rock-side lip leads into the open pocket. Its upper edge follows the
# real face; the takeoff is above the receiving bin, not cut through the floor.
cx,cy=-171.,107.
lip=[(x,face_y(x,3.2),3.2) for x in (-173.,-169.)]
sill=[(x,108.4,1.6) for x in (-173.,-169.)]
quad('chute',lip[0],lip[1],sill[1],sill[0])
for i in (0,1):
    a,b=np.array(lip[i]),np.array(sill[i])
    quad('chute',a,b,b+[0,0,.65],a+[0,0,.65])
mouth=ring(cx,cy,8,5,1.4)
throat=ring(cx,cy,2.4,2,-1.7)
sides('pocket',throat,mouth)
feet=[]
for x in (-174.,-168.):
    for y in (105.3,108.7):
        z=ground(x,y)
        feet.append([x,y,z])
        # Bed the post into the outside sloping wall; keep its cap out of the bin.
        contact=throat[0][2]+(mouth[0][2]-throat[0][2])*(3.-1.2)/(4.-1.2)
        box('frame',x,y,.45,.45,z-.12,contact)

# Output belt rises to a detachable receiving skip in a short, visible span.
x0,x1=-172.5,-150.
z0,z1=-2.1,2.9
def belt_z(x):return z0+(z1-z0)*(x-x0)/(x1-x0)
def longitudinal(group,y0,y1,bottom,top):
    layers=[[[x,y,belt_z(x)+h] for x,y in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]] for h in (bottom,top)]
    sides(group,*layers)
    quad(group,*layers[1])
longitudinal('belt',cy-1.5,cy+1.5,-.55,0)
for y in (cy-1.5,cy+1.28):longitudinal('rail',y,y+.22,-.66,.32)
for x in (-166.,-158.,-152.):
    for y in (cy-1.17,cy+1.17):
        z=ground(x,y)
        feet.append([x,y,z])
        box('frame',x,y,.53,.53,z-.12,belt_z(x)-.55)
boxcenter=-149.
bin_floor=max(ground(x,y) for x,y,z in ring(boxcenter,cy,5,4,0))+.35
bot=ring(boxcenter,cy,5,4,bin_floor)
rim=ring(boxcenter,cy,6.4,5.0,.9)
sides('skip',bot,rim)
quad('skip',*bot)
# A guided discharge sleeve meets the lid of the docked skip. The visible
# two-metre drop is enclosed; a driven feeder, if commissioned, is separate.
collar=ring(x1,cy,2.8,3.2,.9)
sides('sleeve',collar,ring(x1,cy,2.8,3.2,z1+.15))
for i in range(4):quad('skip',rim[i],rim[(i+1)%4],collar[(i+1)%4],collar[i])
for x in (-150.8,-147.2):
    for y in (cy-1.4,cy+1.4):
        z=ground(x,y)
        feet.append([x,y,z])
        box('frame',x,y,.8,.8,z-.12,bin_floor+.05)
tri=np.array(faces)
whole=tree(tri)
with (out/'feed-pocket-concept.obj').open('w',encoding='ascii') as f:
    f.write('# CPU concept, site coordinates in metres; groups are visual masses.\n')
    for v in tri.reshape(-1,3):f.write('v %.5f %.5f %.5f\n'%tuple(v))
    last=None
    for i,group in enumerate(groups):
        if group!=last:f.write('g '+group+'\n');last=group
        f.write('f %d %d %d\n'%(3*i+1,3*i+2,3*i+3))
colors={'chute':[111,101,77],'pocket':[145,115,74],'frame':[85,90,90],'sleeve':[80,86,86],
        'belt':[60,59,53],'rail':[140,121,87],'skip':[127,107,78]}
vis={}
sys.path.insert(0,str(lab/'Tools/Foundation574'))
from check_views import xyz,ue_basis
photos=ev/'Mouth624/terminal/shipping/720'
route=read(photos/'phase-108.json')['presentationMetrics']
for cam in route['samples']:
    name=Path(cam['file']).stem
    assert sha(photos/cam['file'])==read(photos/'originals.json')[cam['file']]
    eye=xyz(cam['siteCameraCm'])/100
    basis=ue_basis(xyz(cam['rotation']))@ue_basis(xyz(cam['siteRoot'].split('|')[1])).T
    focal=640/np.tan(np.deg2rad(cam['fov']/2))
    coords=(tri.reshape(-1,3)-eye)@basis.T
    assert coords[:,0].min()>0
    proj=coords[:,1:]/coords[:,:1]*[focal,-focal]+[640,360]
    lo=np.maximum(np.floor(proj.min(0)).astype(int),0)
    hi=np.minimum(np.ceil(proj.max(0)).astype(int),[1280,720])
    pixels=Counter()
    blocked=Counter()
    layer=np.zeros((720,1280,4),dtype=np.uint8)
    for y in range(lo[1],hi[1]):
        for x in range(lo[0],hi[0]):
            ray=Vector(basis[0]+((x+.5-640)*basis[1]-(y+.5-360)*basis[2])/focal).normalized()
            point,n,index,d=whole.ray_cast(Vector(eye),ray)
            if index is None:continue
            group=groups[index]
            if world.ray_cast(Vector(eye),ray,max(.001,d-.008))[2] is not None:
                blocked[group]+=1
                continue
            pixels[group]+=1
            scale=.59+.38*abs(n.dot(Vector((.48,-.61,.63))))
            layer[y,x]=[*np.rint(np.array(colors[group])*scale),255]
    np.savez_compressed(out/(name+'.npz'),rgba=layer)
    vis[name]=dict(photoSHA=sha(photos/cam['file']),roi=[*lo.tolist(),*hi.tolist()],visible=dict(pixels),hidden=dict(blocked))
# Only contact with the floor and working face is part of this sketch.
contacts={k:sorted({groups[i] for i,j in pairs}) for k,v in scene.items() if (pairs:=whole.overlap(tree(v)))}
hopper=scene['002'].reshape(-1,3)
top=hopper[hopper[:,2]>34.99]
hopper_center=(top.max(0)+top.min(0))/2
skip_point=np.array([boxcenter,cy,.9])
to_hopper=hopper_center-skip_point
result=dict(sourceSHA=installed['installedAssemblySHA'],origin='MAIN624 site metres',lip=lip,sill=sill,
    feet=feet,beltMetres=float(np.hypot(x1-x0,z1-z0)),dropToSkipM=z1-skip_point[2],
    skipLip=skip_point.tolist(),crusherHopperTop=hopper_center.tolist(),
    remainingHorizontalM=float(np.linalg.norm(to_hopper[:2])),remainingRiseM=float(to_hopper[2]),
    contacts=contacts,visibility720=vis,desktopVersion=624,installed=False,
    limits='First transfer only. Farther transport, animated ore, operability and Shipping material response not demonstrated.')
(out/'study.json').write_bytes(json.dumps(result,ensure_ascii=False,indent=2).encode())
print('contacts',contacts,'visibility',vis,'skip to hopper',to_hopper)
