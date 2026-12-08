"""Compare native Shipping component transforms to both FBX meshes. Read the closed skin before the bay cut."""
from pathlib import Path
import sys,json,re
import numpy as np
from mathutils import Euler
from mathutils.bvhtree import BVHTree
here=Path(__file__).resolve().parent;sys.path.insert(0,str(here.parent))
from K01Port18Study import shoulder_site as s
from K01Transom920.model.inspect import base
out=here.parents[1]/'Automation/Evidence/K01FlushLadder932';prev=out.parent/'K01RoofLadder931'
def read(p):return json.loads(p.read_bytes())
def mesh(folder,key):
    r=read(folder/'model/manifest.json')['parts'][key]
    raw=s.src.batch_models(folder/'model'/r['fbx'],{key})[key]
    return raw['V']*[100,-100,100]
body,row,_=base(prev/'model');xyz=np.asarray(body.faces)[:,:,:3]
tree=BVHTree.FromPolygons(xyz.reshape(-1,3).tolist(),np.arange(xyz.shape[0]*3).reshape(-1,3).tolist(),all_triangles=True)
def skin(v):
    p=tree.ray_cast((v[0],-620.,v[2]),(0,1,0),640.)[0]
    return p.y if p is not None else np.nan
def field(arr):
    return np.array([p[1]-skin(p) for p in arr])
def loadshot(o):
    return read(Path(read(o/'result.json')['directory'])/'phase-110.json')['presentationMetrics']['samples']
def trip(s):return np.array([float(v) for v in re.findall(r'=[ ]*(-?[.\d]+)',s)])
def world(p,b):
    # The four flights and footholds rotate about ship X; UE roll is negative physical rotation around X.
    P,Y,R=trip(b['rotation'])
    assert abs(P)<.002 and abs(Y)<.002
    a=np.deg2rad(-R);co,si=np.cos(a),np.sin(a)
    return (p*trip(b['scale']))@np.array([[1,0,0],[0,co,si],[0,-si,co]])+trip(b['location'])
shots=loadshot(out);old=loadshot(prev);closed=shots[0]['meshParts'];openidx=next(i for i,v in enumerate(shots) if v['ladder']>=1)
op=shots[openidx]['meshParts'];oldop=next(s['meshParts'] for s in old if s['ladder']>=1)
door=mesh(out,'SM_K01_FlushSkin');distance=field(door)
err=float(np.max(np.minimum(np.abs(distance),np.abs(distance-.86))))
assert err<.015,err
clearances={};crosses={};pinsout={}
for j in range(8):
    name=('Flight'+str(j)) if j<4 else ('Step'+str(j-4))
    key='Roof931'+name;v=np.unique(mesh(prev,'SM_K01_Roof'+(name if j<4 else 'Step')),axis=0)
    assert op[key]==oldop[key] and closed[key]==shots[120]['meshParts'][key],key
    a=world(v,closed[key]);d=field(a)
    clearances[name]=round(float(np.min(d)),3);assert min(d)>8.5
    # Check actual traversal of the former skin, excluding vertices already fully outside it below the ship.
    n=0
    for sh in shots[1:openidx+1]:
        b=world(v,sh['meshParts'][key]);e=field(b);changed=(d>=0)&(e<0)&np.isfinite(d)&np.isfinite(e)
        if changed.any():
            f=(d[changed]/(d[changed]-e[changed]))[:,None];q=a[changed]+(b[changed]-a[changed])*f
            assert np.all((q[:,0]>325.1)&(q[:,0]<404.9)&(q[:,2]>91.1)&(q[:,2]<305.9)),(name,q)
            n+=len(q)
        a,d=b,e
    crosses[name]=n
for i in range(4):
    name='Roof931Step'+str(i)
    for sh in shots:
        if abs(trip(sh['meshParts']['Roof931Cover']['location'])[0])<82.99:
            assert sh['meshParts'][name]==closed[name] and sh['meshParts']['Roof931Flight'+str(i)]==closed['Roof931Flight'+str(i)]
assert min(crosses.values())>0
(out/'stow-check.json').write_text(json.dumps(dict(closedSurfaceErrorCm=err,minimumStowedSkinDepthCm=clearances,crossingsInsideOpening=crosses,fullyOpenMatches931=True,closedMatchesAtBothEnds=True),indent=2))
print(clearances,err,crosses)

