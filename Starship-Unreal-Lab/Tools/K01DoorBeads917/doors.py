"""Stamp the two inner door skins inside the MAIN916 outside envelope. Units: cm."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01Nozzle832.model import build as io
sys.modules.pop('model', None)
from K01Stance913 import sample

OUT = sample.OUT.parent / HERE.name
STOCK = HERE.parent / 'K01BellyDoors916/model'
MODEL = HERE / 'model'
SLOTS = json.loads((STOCK/'manifest.json').read_bytes())['parts']


def smooth(t):
    t = np.clip(t, 0, 1)
    return t*t*(3-2*t)


def centers(y):
    return np.array([-14., 33.]) - 14.*y/39.5


def height(x, y):
    # A rounded tray shoulder and two broad flat-topped beads share a single skin.
    # The feature widens and runs tangentially into the rim at each end.
    dx = max(abs(x)-40., 0.)
    dy = max(abs(y-19.75)-12.30, 0.)
    margin = 6.0 - np.hypot(dx, dy)
    rim = 1. - smooth((margin-.65)/2.05)
    near_end = 1.-smooth(min(y,39.5-y)/6.)
    dist = min(abs(x-centers(y)))
    bead = 1.-smooth((dist-1.25-near_end*.85)/(3.2+near_end*1.5))
    return -.43 + .85*rim + (.895-.85*rim)*bead


def build_leaf(key, sign):
    row = SLOTS[key]
    src = STOCK/row['fbx']
    assert hashlib.sha256(src.read_bytes()).hexdigest() == row['sha256']
    raw = io.source.batch_models(src, {key})[key]
    old = io.read_surface(raw,100,np.zeros(3))
    mesh = io.Surface()
    for face, slot in zip(old.faces, old.slots, strict=True):
        if slot == 0:
            mesh.add(face, slot)

    def vertex(x,y,edge=False):
        z = .42 if edge else height(x,y)
        step = .02
        dx = 0. if edge else (height(x+step,y)-height(x-step,y))/(2.*step)
        dy = 0. if edge else (height(x,y+step)-height(x,y-step))/(2.*step)
        n = io.norm(np.array([-dx,-sign*dy,1.]))
        return np.r_[x,sign*y,z,n,x/70.,sign*y/70.,x/70.,sign*y/70.]

    # The rectangular patch sits just inside the eight untouched exterior return vertices.
    # Denser stations follow the beads and rounded perimeter, not the flat fields.
    ys = [1.05,1.6,2.25,3.,3.8,4.5,5.5,7.,10.,15.,21.,27.,30.,32.5,34.,35.,35.8,36.6,37.3,38.,38.45]
    rows = []
    for y in ys:
        stations = list([-46.3,-45.7,-45.,-44.3,-43.6,-42.8,-41.5,-40.,0.,40.,41.5,42.8,43.6,44.3,45.,45.7,46.3])
        for center in centers(y):
            stations.extend(center+np.array([-7.,-5.6,-4.5,-3.6,-2.7,-1.6,0.,1.6,2.7,3.6,4.5,5.6,7.]))
        # Interpolate between fixed side margins and the two moving rib profiles.
        rows.append([vertex(x,y) for x in sorted(stations)])
    for a,b in zip(rows,rows[1:]):
        for j in range(len(a)-1):
            mesh.add([a[j],a[j+1],b[j+1],b[j]],1)

    rect = sample.plate.prior.rectangle(0,19.75,47.46,19.84,1.,.42)
    rim = [vertex(x,y,True) for x,y,_ in rect]
    sides = [rows[0], [r[-1] for r in rows], rows[-1][::-1], [r[0] for r in rows[::-1]]]
    for side, start in zip(sides,[0,2,4,6],strict=True):
        a,b,c = [rim[j%8] for j in range(start,start+3)]
        mesh.add([a,b,side[-1]],1)
        for i in range(len(side)-1,0,-1):
            mesh.add([a,side[i],side[i-1]],1)
        mesh.add([b,c,side[-1]],1)
    io.ORIGINS[key] = np.zeros(3)
    result = io.register(key,mesh,row['slotAssets'],['UVMap','UV1'],row['sha256'],{'sourcePivotCm':[0.,0.,0.]})
    return result


def triangles(model,key):
    raw = io.source.batch_models(model/(key+'.fbx'),{key})[key]
    return (raw['V']*[100,-100,100])[raw['corners'][io.source.triangles(raw)]]


def clearance(doors):
    bay = sample.bay
    fixed = {k:(bay.bounds(t),bay.tree(t)) for k,t in bay.surroundings().items()}
    gear_dir = HERE.parent/'K01ForeGear915/model'
    gear = {key.removeprefix('SM_K01_Box_'):triangles(gear_dir,key)
            for key in json.loads((gear_dir/'manifest.json').read_bytes())['parts']}
    for i in range(201):
        pose = sample.motion(i/200)
        def placed(name,tri):
            rot,p = pose[name]
            return tri@rot.T+p
        leaves = {name:placed(name,t) for name,t in doors.items()}
        bounds = [bay.bounds(t) for t in leaves.values()]
        targets = fixed.copy()
        for name,tri in gear.items():
            g = placed(name,tri)
            bb = bay.bounds(g)
            if any(bay.overlap(bb,x) for x in bounds):
                targets[name] = bb,bay.tree(g)
        for name,t in leaves.items():
            bb,tree = bay.bounds(t),bay.tree(t)
            for other,(ob,ot) in targets.items():
                if bay.overlap(bb,ob):
                    assert not tree.overlap(ot),(i,name,other)
            targets[name] = bb,tree
        if i == 0:
            shoe = placed('Shoe',gear['Shoe'])
            foot_tree = bay.tree(shoe)
            floor = shoe[:,:,2].min()
            gaps = {}
            for name,t in leaves.items():
                # Vertical bound attained on the flat sole, verified with an actual surface hit.
                top = t[:,:,2].max()
                lower = floor-top
                witnesses = np.unique(t.reshape(-1,3),axis=0)
                hits = [foot_tree.ray_cast(p,(0,0,1),5)[3] for p in witnesses[abs(witnesses[:,2]-top)<.0001]]
                measured = min(d for d in hits if d is not None)
                assert lower>.64 and abs(measured-lower)<.001
                gaps[name] = measured
                assert abs(t[:,:,2].min()+61.5)<.001
            # Rotating any interior point (y>=0, measured from its own hinge)
            # down through 0..92 degrees cannot raise it above the closed crest.
            # The narrow overhang behind the hinge cannot reach the shoe sideways.
            for name,sign in [('DoorIn',1),('DoorOut',-1)]:
                local=doors[name].reshape(-1,3)
                pivot=pose[name][1]
                low,high=local[:,2].min(),local[:,2].max()
                overhang=max(0,-(sign*local[:,1]).min())
                assert abs(low)*np.sin(np.radians(2.)) < high
                side_room=((shoe[:,:,1]-pivot[1])*sign).min()
                assert side_room>overhang*np.sin(np.radians(2.))+high
    return dict(samples=201,doorIntersections=0,closedDoorToSoleCm=gaps,
                soleAlreadyStowedDuringDoorTravel=True,positiveClearanceBetweenClosureSamples=True)


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    MODEL.mkdir(exist_ok=True)
    io.HERE,io.ASSET=MODEL,'/Game/K01ForeFoot908'
    parts,doors={},{}
    for name,sign in [('DoorIn',1),('DoorOut',-1)]:
        key='SM_K01_Box_'+name
        parts[key]=build_leaf(key,sign)
        doors[name]=triangles(MODEL,key)
    report=clearance(doors)
    (MODEL/'manifest.json').write_text(json.dumps({'parts':parts},indent=2))
    (OUT/'seating.json').write_text(json.dumps(report,indent=2))
    print(report,flush=True)
