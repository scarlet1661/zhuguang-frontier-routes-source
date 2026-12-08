"""Test the lower shape of the two existing surge silos in unmodified player views."""
import hashlib
import json
import sys
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

lab = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(lab/'Tools/Foundation574'))
from check_views import xyz, ue_basis
ev = lab/'Automation/Evidence'
out = ev/'Crusher631'
out.mkdir(exist_ok=True)
def read(p): return json.loads(p.read_bytes())
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def tree(tris):
    p = tris.reshape(-1,3)
    return BVHTree.FromPolygons(p.tolist(), np.arange(len(p)).reshape(-1,3).tolist(), all_triangles=True)

spec = read(ev/'Transfer622/clear/blockout.json')
assert digest(lab/'Content/World428/Data/assembly.json') == read(ev/'Mouth624/desktop-installation.json')['installedAssemblySHA']
with np.load(spec['siteFile']) as s: scene = {k:s[k] for k in s}
scene['foundation574/rock00'] = np.load(ev/'Rim621/candidate-rim.npy')
scene['northWall'] = np.asarray(spec['vertices'])[spec['faces']]
scene['berth'][:,:,2] = -1.655
crusher = scene.pop('002')
outside = tree(np.concatenate(list(scene.values())))
old = tree(crusher)
center = crusher.mean(axis=1)
silo = np.abs(center[:,0]) > 14
barrel = silo & np.isclose(crusher[:,:,2].min(1),3) & np.isclose(crusher[:,:,2].max(1),27)
assert barrel.sum()==48
# Preserve roof, entire upper shell, anchor pedestal and its footprint. A lower
# cone lands on a short outlet collar inside the existing square pedestal top.
changed = []
for x in (-21,21):
    p = crusher[barrel & ((center[:,0]>0)==(x>0))].reshape(-1,3)
    rim = np.unique(p[np.isclose(p[:,2],3),:2].round(5),axis=0)
    rim = rim[np.argsort(np.arctan2(rim[:,1]-112,rim[:,0]-x))]
    assert len(rim)==12
    def ring(z,scale):
        return np.column_stack(([x,112]+(rim-[x,112])*scale, np.full(12,z)))
    rings = [ring(3,0.40),ring(4.8,0.40),ring(12.8,1),ring(27,1)]
    for lo,hi in zip(rings,rings[1:]):
        for i in range(12):
            j=(i+1)%12
            changed.extend([[lo[i],lo[j],hi[j]],[lo[i],hi[j],hi[i]]])
bottomcap=silo & np.all(np.isclose(crusher[:,:,2],3),axis=1)
assert bottomcap.sum()==24  # Source uses a centre fan on each twelve-sided base.
caps=crusher[bottomcap].copy()
for t in caps:
    origin=np.array([21 if t[0,0]>0 else -21,112])
    t[:,:2]=origin+.4*(t[:,:2]-origin)
new = np.concatenate([crusher[~(barrel|bottomcap)],caps,np.array(changed)])
trial=tree(new)
np.save(out/'crusher-study-site-metres.npy',new)
# Identify the gallery's five original transfer members (as in transfer_joint_view.py).
report=read(lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-11-belt-mine-worksite-v1/candidate-connections-p1/reports/build-report.json')
start=report['pieces']['belt_mine/001']['trianglesBefore']
hood=tree(scene['001'][start:start+5*28])
photos=ev/'Mouth624/terminal/shipping/720'
stats={}
for cam in read(photos/'phase-108.json')['presentationMetrics']['samples']:
    name=Path(cam['file']).stem
    if name not in ('berth-wide','approach-near'):continue
    assert digest(photos/cam['file'])==read(photos/'originals.json')[cam['file']]
    eye=xyz(cam['siteCameraCm'])/100
    axes=ue_basis(xyz(cam['rotation'])) @ ue_basis(xyz(cam['siteRoot'].split('|')[1])).T
    focal=640/np.tan(np.deg2rad(cam['fov']/2))
    c=(crusher.reshape(-1,3)-eye)@axes.T
    uv=c[:,1:]/c[:,:1]*[focal,-focal]+[640,360]
    lo=np.maximum(0,np.floor(uv.min(0)).astype(int)-2)
    hi=np.minimum([1280,720],np.ceil(uv.max(0)).astype(int)+3)
    layers=np.zeros((2,720,1280,4),dtype=np.uint8)
    counts=dict(roof=0,roofTop=0,hood=0,lowerBarrel=0,changedHit=0)
    for y in range(lo[1],hi[1]):
        for x in range(lo[0],hi[0]):
            if name=='berth-wide' and y<52:continue  # conservative HUD strip
            direction=Vector(axes[0]+((x+.5-640)*axes[1]-(y+.5-360)*axes[2])/focal).normalized()
            orig,n,idx,d0=old.ray_cast(Vector(eye),direction)
            cand,n2,idx2,d1=trial.ray_cast(Vector(eye),direction)
            _,nw,ow,dw=outside.ray_cast(Vector(eye),direction)
            dst=dw if ow is not None else np.inf
            _,_,h,dh=hood.ray_cast(Vector(eye),direction)
            if h is not None and dh<=min(dst,d0 if idx is not None else np.inf)+.001:counts['hood']+=1
            vis0=idx is not None and d0<dst
            vis1=idx2 is not None and d1<dst
            if vis0 and orig.z>29.38 and abs(orig.x)<7.01:
                counts['roof']+=1
                if np.allclose(crusher[idx,:,2],35,atol=.001): counts['roofTop']+=1
            if vis0 and silo[idx] and 3<=orig.z<12.8:counts['lowerBarrel']+=1
            if not (vis0 or vis1):continue
            if vis0!=vis1 or (vis0 and abs(d0-d1)>.01):counts['changedHit']+=1
            for plane,vis,norm in [(0,vis0,n),(1,vis1,n2)]:
                # Illustrative neutral-light rendering. Include the newly exposed
                # background as a diagnostic grey only where baseline covered it.
                normal=norm if vis else nw
                light=.60 if normal is None else .43+.55*abs(normal.dot(Vector((.50,-.67,.55))))
                shade=round((182 if vis else 70)*light)
                layers[plane,y,x]=[shade,shade,shade,255]
    np.savez_compressed(out/(name+'.npz'),layers=layers)
    stats[name] = dict(counts,photoSHA=digest(photos/cam['file']))
(out/'study.json').write_text(json.dumps(dict(views=stats,baselineTriangles=len(crusher),conceptTriangles=len(new),
    siteUnits='metres',limits='CPU ray hits, two-sided. Grey material and background approximated. Source layout only.'),indent=2))
print(stats)
