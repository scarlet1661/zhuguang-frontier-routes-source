"""Check the single east-deck crew layout. Run in background Blender."""
import hashlib
import json
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

lab = Path(__file__).resolve().parents[2]
evidence = lab / 'Automation/Evidence'
out = evidence / 'CrewLayout628'
out.mkdir(exist_ok=True)

def read(path):
    return json.loads(path.read_bytes())

def write(name, data):
    (out/name).write_bytes((json.dumps(data, ensure_ascii=False, indent=2)+'\n').encode())

def tree(tris):
    points = tris.reshape(-1, 3)
    return BVHTree.FromPolygons(points.tolist(), np.arange(len(points)).reshape(-1,3).tolist(), all_triangles=True)

assembly_path = lab/'Content/World428/Data/assembly.json'
source = hashlib.sha256(assembly_path.read_bytes()).hexdigest()
study = read(evidence/'Workface626/orbit-study/orbit.json')
assert source == study['source']
assembly = read(assembly_path)
spec = read(evidence/'Transfer622/clear/blockout.json')
with np.load(spec['siteFile']) as f:
    scene = {k:f[k] for k in f}
scene['foundation574/rock00'] = np.load(evidence/'Rim621/candidate-rim.npy')
scene['northWall'] = np.array(spec['vertices'])[spec['faces']]
scene['berth'][:,:,2] = -1.655
cabin, link = 'reuse00','reuse03'
rows = {r['id'].split('/')[-1]:r for r in assembly['pieces'] if r['id'] in ('belt_mine/'+cabin,'belt_mine/'+link)}
trees = {k:tree(v) for k,v in scene.items() if k not in (cabin,link)}
bounds = {k:(v.min((0,1)),v.max((0,1))) for k,v in scene.items()}
def intersects(mesh, tri, keys):
    lo, hi = tri.min((0,1)),tri.max((0,1))
    return [k for k in keys if np.all(bounds[k][0]<=hi) and np.all(bounds[k][1]>=lo) and mesh.overlap(trees[k])]

org = np.array(rows[cabin]['locationUeCm'])/100
# The east front post has too little space between it and the service truss.
# Place the cabin on the same deck and connect its solid side to the truss.
rot = np.array([[0.,1,0],[-1,0,0],[0,0,1]])
link_rot = rot.T
old_link_origin = np.array(rows[link]['locationUeCm'])/100
origin = np.array([106.5,89.,org[2]])
body = (scene[cabin]-org)@rot+origin
# Local corridor runs west to east before rotation. Its south end should meet
# the north cabin wall and its north end the existing service frame.
link_origin = np.array([106.5,114.5,old_link_origin[2]])
bridge = (scene[link]-old_link_origin)@link_rot+link_origin
ct, bt = tree(body),tree(bridge)
cabin_hits=intersects(ct,body,trees)
link_hits=intersects(bt,bridge,trees)
feet=np.unique(body.reshape(-1,3),axis=0)
feet=feet[feet[:,2]<feet[:,2].min()+.001]
nfeet=len(feet)
assert nfeet and all(trees['009'].ray_cast(Vector((x,y,0)),Vector((0,0,-1)),3)[2] is not None for x,y,z in feet)
print('Contacts:', cabin_hits, link_hits, 'cabin/link', bool(ct.overlap(bt)))
assert cabin_hits==['009'] and link_hits==['reuse01'] and ct.overlap(bt)
target = read(evidence/'Mouth624/workface-study/geometry.json')['surfaceDistance']['002']
line = np.linspace(target['wallSiteMetres'],target['equipmentSiteMetres'],61)+[0,0,1]
eye = np.array(study['reference']['eye'])
def visible(parts):
    world=tree(np.concatenate(list(parts.values())))
    samples=[]
    for point in line:
        d=point-eye
        samples.append(world.ray_cast(Vector(eye),Vector(d).normalized(),float(np.linalg.norm(d))-.30)[2] is None)
    return samples
assert visible(scene)==[not b for b in study['reference']['blockers']]
scene.update({cabin:body,link:bridge})
vis=visible(scene)
for key,tris in [(cabin,body),(link,bridge)]:
    row=rows[key]
    row['locationUeCm']=(100*(origin if key==cabin else link_origin)).round(4).tolist()
    for axis in 'xyz':
        field=axis+'AxisUe'
        row[field]=(np.asarray(row[field])@(rot if key==cabin else link_rot)).round(10).tolist()
    row['boundsUeCm']=(100*np.array([tris.min((0,1)),tris.max((0,1))])).round(3).tolist()
original=read(assembly_path)
changed=[r['id'] for r,b in zip(assembly['pieces'],original['pieces'],strict=True) if r!=b]
assert changed==['belt_mine/reuse00','belt_mine/reuse03']
write('assembly-greybox.json',assembly)
write('layout.json',dict(sourceSHA=source,changed=changed,rows=rows,eye=eye.tolist(),visible=vis,
    clearBefore=study['reference']['clear'],clearAfter=sum(vis),supportedFootVertices=nfeet,
    cabinIntersections=cabin_hits+[link],linkIntersections=link_hits+[cabin],
    note='CPU visual meshes. The deck and both link end contacts are intentional. No change to the installed scene.'))
print('Visible',sum(vis),'/ 61; cabin',origin,'link',link_origin,'feet',nfeet)
