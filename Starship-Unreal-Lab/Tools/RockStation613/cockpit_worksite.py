"""Project the released worksite into C03's recorded forward cockpit approach.

Background Blender. Classifies geometry only, using two clear windshield regions
from the seated photographs. The external berth camera is deliberately excluded.
"""
import sys
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

lab = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(lab/'Tools/Foundation574'))
from check_views import read, write, sha, xyz, ue_basis

ev = lab/'Automation/Evidence'
current = ev/'Mouth624'
trip = ev/'RockStation614/snowowl/720'
out = current/'cockpit-worksite'
out.mkdir(exist_ok=True)
report = read(trip/'phase-108.json')['presentationMetrics']
receipt = read(trip.parent/'review.json')
assert sha(trip/'phase-108.json') == receipt['reportSHA']
assert sha(lab/'Content/World428/Data/assembly.json') == read(current/'desktop-installation.json')['installedAssemblySHA']
spec = read(ev/'Transfer622/clear/blockout.json')
with np.load(spec['siteFile']) as data:
    pieces = {name:data[name] for name in data}
pieces['foundation574/rock00'] = np.load(ev/'Rim621/candidate-rim.npy')
pieces['northWall'] = np.array(spec['vertices'])[spec['faces']]
# The visual floor moves with the configured pad. Use the matching ship's clearance.
pieces['berth'][:,:,2] = min(-165.,xyz(report['hullMin'])[2]-2)/100
ends = np.cumsum([len(mesh) for mesh in pieces.values()])
verts = np.concatenate(list(pieces.values())).reshape(-1,3)
scene = BVHTree.FromPolygons(verts.tolist(),np.arange(len(verts)).reshape(-1,3).tolist(),all_triangles=True)
names = np.array(list(pieces))
work = {r['faceInClearBlockout'] for r in read(current/'workface-source.json')['faces']}
track = [row for row in report['track'] if not row['outbound'] and not row['external']]
samples = []
last = -1.
for row in track:
    if row['s']-last >= .2:
        samples.append(row)
        last = row['s']
for snap in report['samples'][:3]:
    row = min(track,key=lambda r:np.linalg.norm(xyz(r['camera'])-xyz(snap['siteCameraCm'])))
    assert np.linalg.norm(xyz(row['camera'])-xyz(snap['siteCameraCm'])) < .05
    view = ue_basis(xyz(snap['rotation'])) @ ue_basis(xyz(snap['siteRoot'].split('|')[1])).T
    assert np.max(abs(view-ue_basis(xyz(row['siteRot'])).T)) < 1e-4
    assert snap['fov']==76 and sha(trip/snap['file']) == receipt['views'][snap['file']]
    samples.append(dict(row,photo=snap['file']))
samples.sort(key=lambda x:x['s'])
f = 640/np.tan(np.deg2rad(38))
# Leave the top HUD, centre post and lower dashboard outside this sample.
xs = np.r_[np.arange(24,544,10),np.arange(744,1264,10)]
ys = np.arange(64,344,10)
xx,yy = np.meshgrid(xs,ys)
local = np.stack((np.ones_like(xx),(xx+.5-640)/f,(360-yy-.5)/f),-1)
local /= np.linalg.norm(local,axis=-1,keepdims=True)
labels = ['泊位地面','装载门架','破碎机','矿仓','北壁采台']
codes = np.zeros(ends[-1],np.int8)
for name,code in [('berth',1),('000',2),('002',3),('010',4),('011',4),('012',4)]:
    i = list(pieces).index(name)
    codes[ends[i]-len(pieces[name]):ends[i]]=code
codes[ends[-1]-len(pieces['northWall'])+np.array(sorted(work))]=5
rows=[]
for row in samples:
    eye=Vector(xyz(row['camera'])/100)
    rays=local @ ue_basis(xyz(row['siteRot'])).T
    hits=np.zeros(xx.shape,np.int8)
    for ij in np.ndindex(xx.shape):
        idx=scene.ray_cast(eye,Vector(rays[ij]))[2]
        if idx is not None:
            hits[ij]=codes[idx]
    counts=np.bincount(hits.ravel(),minlength=6)
    data=dict(s=row['s'],bodyDistanceM=round(np.linalg.norm(xyz(row['body']))/100,2),counts=counts[1:].tolist())
    if 'photo' in row:
        data['photo']=row['photo']
        np.savez_compressed(out/(Path(row['photo']).stem+'.npz'),hits=hits,xs=xs,ys=ys)
    rows.append(data)
result=dict(routeReceipt=receipt['reportSHA'],scene=sha(lab/'Content/World428/Data/assembly.json'),
            geometry=sha(ev/'Rim621/candidate-rim.npy'),windowSamples=int(xx.size),
            labels=labels,rows=rows,scope='Recorded C03 head-forward camera with current geometry. Sample centres only, not a rerender or a whole-window visibility guarantee.')
write(out/'approach.json',result)
print('frames',len(rows),'photos',[r for r in rows if 'photo' in r],'peaks',np.max([r['counts'] for r in rows],axis=0))
