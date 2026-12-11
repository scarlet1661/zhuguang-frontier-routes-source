"""Measure the player camera against the authored cabin, not just the simplified collision."""
import json,bpy,math,sys,re
import numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
from mathutils import Vector
p=Path(bpy.data.filepath).parent
def read(path):return json.loads(path.read_bytes())
scene=read(p/'changes.json')
path=p.parent/('sit51path-M02R2-'+p.name+'-C02')/'haven/1080'
samples=read(path/'phase-108.json')['presentationMetrics']['samples']
ticks=[q['chairTick'] for q in samples]
assert ticks==sorted(set(range(0,162,2))|{97,220})
def pos(s):return [float(t) for t in re.findall(r'[-+]?[0-9.]+',s)]
eyes=np.array([pos(q['guestEye']) for q in samples])
assert eyes.shape==(83,3)
assert np.allclose(eyes[0],[228,102,168],atol=.001) and np.allclose(eyes[0],eyes[-1],atol=.001)
assert np.allclose(eyes[ticks.index(96)],[228,171,126.462],atol=.001)
pts=[]
faces=[]
owner=[]
low,high=eyes.min(0)-65,eyes.max(0)+65
for row in scene['changes']:
    if np.any(low>row['boundsMax']) or np.any(high<row['boundsMin']):continue
    ob=bpy.data.objects[row['object']]
    ob.data.calc_loop_triangles()
    count=len(pts)
    q=np.array([tuple(ob.matrix_world@v.co) for v in ob.data.vertices])*[1,-1,1]
    assert np.allclose(q.min(0),row['boundsMin'],atol=.01) and np.allclose(q.max(0),row['boundsMax'],atol=.01),ob.name
    pts.extend(q.tolist())
    idx=np.array([t.vertices[:] for t in ob.data.loop_triangles])+count
    faces.extend(idx.tolist())
    owner.extend([ob.name]*len(idx))
tree=BVHTree.FromPolygons(pts,faces,all_triangles=True)
# Distance to a fixed set is 1-Lipschitz. Sample each chord every 0.25 cm
# and subtract half the maximum sample spacing to bound the gaps.
minimum=1e6
span=0.
tested=0
for i,(a,b) in enumerate(zip(eyes,eyes[1:])):
    length=np.linalg.norm(b-a)
    n=max(1,math.ceil(length/.25))
    span=max(span,float(length/n))
    for t in np.linspace(0,1,n+1):
        e=a+(b-a)*t
        pt,_,j,d=tree.find_nearest(Vector(e))
        tested+=1
        if d<minimum:
            minimum=d
            near=dict(eye=e.tolist(),mesh=owner[j],closest=list(pt),betweenTicks=[ticks[i],ticks[i+1]])
bound=min(65.,minimum-span/2)
assert bound>9.
result=dict(model=scene['modelSHA256'],views=len(samples),objects=len(set(owner)),triangles=len(owner),
            sampledPoints=tested,chordLowerBoundCm=bound,sampleMinCm=minimum,near=near,
            radiusCm=9,note='Recorded eye chords vs resting habitat meshes. Does not measure a moving human body or the whole ship.')
print(result)
(p/'eye-clearance53.json').write_text(json.dumps(result,indent=1),encoding='utf8')
