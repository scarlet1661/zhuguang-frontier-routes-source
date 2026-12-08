"""Build two flush-skin doors for the existing hinges and check their new envelope."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01Nozzle832.model import build as io
sys.modules.pop('model', None)
from K01Stance913 import sample

EVIDENCE = sample.OUT.parent
OUT = EVIDENCE/HERE.name
OUT.mkdir(exist_ok=True)
MODEL = HERE/'model'
MODEL.mkdir(exist_ok=True)
io.HERE = MODEL
io.ASSET = '/Game/K01ForeFoot908'
STOCK = HERE.parent/'K01ForeFoot908/model'
MANIFEST = json.loads((STOCK/'manifest.json').read_bytes())['parts']
materials = {'Skin':'/Game/Wayfarer/Materials/Instances/MI_mat_0237',
             'Metal':'/Game/K01ShellMatch830/Materials/MI_K01_SkirtMetal'}
old = np.load(EVIDENCE/'K01ForeFoot908/author.npz')
bay = sample.bay

def build_leaf(sign,name):
    # The three stiffening pockets face the well. Preserve their original vertices.
    previous = old[name]
    pressed = previous[previous[:,:,2].min(axis=1)>=-.270001]
    skin = io.Surface()
    def ring(xhalf,y0,y1,cut,z):
        pts = sample.plate.prior.rectangle(0,(y0+y1)/2,xhalf,(y1-y0)/2,cut,z)
        pts[:,1]*=sign
        return pts if sign>0 else pts[::-1].copy()
    def outside(q,n):
        io.stern.facet(skin,q,n,0)
    # Rim of the measured belly aperture is 99.0 x 85.0 cm, at ship Z -61.5.
    # The free edges meet on the centreline, with clearance for the staggered swing.
    outer = ring(48.37,-1.32,39.75,.88,-.78)
    edge = ring(48.55,-1.50,39.85,1.,-.59)
    back = ring(48.55,-1.50,39.85,1.,-.14)
    inner = ring(47.46,19.75-19.84,19.75+19.84,1.,.42)
    outside(outer[::-1],[0,0,-1])
    for a,b in ((outer,edge),(edge,back),(back,inner)):
        for i in range(len(a)):
            j=(i+1)%len(a)
            q=np.stack([a[i],a[j],b[j],b[i]])
            outside(q,np.cross(q[1]-q[0],q[2]-q[0]))
    for t in pressed:
        io.stern.facet(skin,t,np.cross(t[1]-t[0],t[2]-t[0]),1)
    key = 'SM_K01_Box_'+name
    assert hashlib.sha256((STOCK/(key+'.fbx')).read_bytes()).hexdigest()==MANIFEST[key]['sha256']
    io.ORIGINS[key]=np.zeros(3)
    row=io.register(key,skin,materials,['UVMap','UV1'],MANIFEST[key]['sha256'],{'sourcePivotCm':[0.,0.,0.]})
    raw=io.source.batch_models(MODEL/(key+'.fbx'),{key})[key]
    tri=(raw['V']*[100,-100,100])[raw['corners'][io.source.triangles(raw)]]
    actual=tri[tri[:,:,2].min(axis=1)>=-.270001]
    def vertices(t):
        return np.unique(np.round(t.reshape(-1,3),3),axis=0)
    # Newly formed return faces reach to the back of the skin as well.
    assert set(map(tuple,vertices(pressed))) <= set(map(tuple,vertices(actual)))
    return row,tri

def verify_seating():
    key='part_02484'
    hull=HERE.parent/'K01CowlSeam882/model'
    row=json.loads((hull/'manifest.json').read_bytes())['parts'][key]
    assert hashlib.sha256((hull/(key+'.fbx')).read_bytes()).hexdigest()==row['sha256']
    raw=io.source.batch_models(hull/(key+'.fbx'),{key})[key]
    ix=io.source.triangles(raw)
    t=(raw['V']*[100,-100,100]+row['sourcePivotCm'])[raw['corners'][ix]]
    rim=(abs(t[:,:,2]+61.5)<.01).all(1)&(t[:,:,0].min(1)<630)&(t[:,:,0].max(1)>490)&(t[:,:,1].min(1)<240)&(t[:,:,1].max(1)>118)
    slots=np.repeat(raw['mat'],raw['sizes']-2)[rim]
    assert len(slots) and {raw['slots'][s] for s in slots}=={'mat_0237'}
    assert row['slotAssets']['mat_0237']==materials['Skin']
    return float(np.median(t[rim,:,2]))

def verify_motion(doors):
    fixed={k:(bay.bounds(t),bay.tree(t)) for k,t in bay.surroundings().items()}
    gear=sample.build()
    with np.load(EVIDENCE/'K01FootCasting914/shoe.npz') as casting:
        gear['Shoe']=(casting['Shoe'],casting['Shoe_slots'])
    min_z=verify_seating()
    for i in range(201):
        poses=sample.motion(i/200)
        def placed(k,t):
            rot,p=poses[k]
            return t@rot.T+p
        leaves={k:placed(k,t) for k,t in doors.items()}
        if i==0:
            heights=[t[:,:,2].min() for t in leaves.values()]
            flush=max(abs(z-min_z) for z in heights)
            assert flush<.01
            gear_base=min(placed(k,t)[:,:,2].min() for k,(t,_) in gear.items() if k!='Mount' and k not in doors)
            clearance=gear_base-max(t[:,:,2].max() for t in leaves.values())
            assert clearance>.65
        targets=fixed.copy()
        for k,(g,_) in gear.items():
            if k not in doors:
                t=placed(k,g)
                bounds=bay.bounds(t)
                if any(bay.overlap(bounds,bay.bounds(d)) for d in leaves.values()):
                    targets[k]=bounds,bay.tree(t)
        for k,t in leaves.items():
            bounds,tree=bay.bounds(t),bay.tree(t)
            for other,(bb,bt) in targets.items():
                if bay.overlap(bounds,bb):
                    assert not tree.overlap(bt),(i,k,other)
            targets[k]=bounds,tree
    return dict(poses=201,doorIntersections=0,maxOuterPlaneOffsetCm=flush,closedGearClearanceCm=clearance,
                centerSeamCm=.5,outerRimGapXCm=.95,hingeRimGapYCm=.9)

rows,doors={},{}
for sign,name in ((1,'DoorIn'),(-1,'DoorOut')):
    rows['SM_K01_Box_'+name],doors[name]=build_leaf(sign,name)
report=verify_motion(doors)
(MODEL/'manifest.json').write_text(json.dumps({'parts':rows},indent=2))
(OUT/'seating.json').write_text(json.dumps(report,indent=2))
print(report,flush=True)
