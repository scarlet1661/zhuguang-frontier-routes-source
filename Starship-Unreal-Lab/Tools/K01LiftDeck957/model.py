"""Form a raised rim on the cargo deck. Coordinates in centimetres, relative to the rolling surface."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np

lab = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(lab / "Tools"))
from K01LiftDeck956 import model as deck

io = deck.io
out = deck.out.parent.parent / "K01LiftDeck957/model"
previous = deck.out
parts = json.loads((previous / "manifest.json").read_bytes())["parts"]
stations = [-75, -70, -63, -56, -48, -15, -9, -3, 1, 21, 25, 31, 37, 45, 50, 55, 58, 68, 75]
heights = [0, 0, 1.6, 4.0, 4.6, 4.6, 3.9, 1.5, 0, 0, 1.4, 3.8, 4.6, 4.6, 3.5, 1.2, 0, 0, 0]
end_x = [-76, -66, -56, -46, 46, 56, 66, 76]


def rise(y):
    return float(np.interp(y, stations, heights))


def boundary(w, h, clip, gain, offset):
    """Share stations across the rolled rim, the inboard ramp and both flats."""
    poly = deck.outline(0, 0, w, h, clip)
    rows = []
    for i, (a, b) in enumerate(zip(poly, np.roll(poly, -1, axis=0))):
        axis = 0 if i in (0, 4) else 1
        positions = end_x[1:-1] if i == 4 else stations[1:-1] if i in (2, 6) else []
        ts = sorted((value-a[axis])/(b[axis]-a[axis]) for value in positions
                    if min(a[axis], b[axis]) < value < max(a[axis], b[axis]))
        for t in [0., *ts]:
            x, y = a+(b-a)*t
            lift = rise(y) if i in (2, 6) else 0.
            if i == 4:
                lift = np.interp(abs(x), [0, 46, 56, 66, 76], [4.0, 4.0, 3.5, 1.4, 0])
            rows.append([x, y, offset+gain*lift])
    return np.asarray(rows)


def world(p):
    return p+[0, deck.origin[1], deck.top]


def connect(a, b, mesh, slot, inward=False):
    assert len(a)==len(b)
    for j in range(len(a)):
        k = (j+1) % len(a)
        q = world(np.array([a[j],a[k],b[k],b[j]]))
        for p in (q[[0,1,2]], q[[0,2,3]]):
            n = np.cross(p[1]-p[0],p[2]-p[0])
            io.stern.facet(mesh, p, -n if inward else n, slot)


def make():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    out.mkdir(parents=True,exist_ok=True)
    io.HERE, io.ASSET = out, "/Game/Wayfarer"
    key = deck.key
    stock = deck.previous / deck.old["fbx"]
    raw = io.source.batch_models(stock,{key})[key]
    original = io.read_surface(raw,100,deck.origin)
    mesh = deck.mesh = io.Surface()
    for tri, slot in zip(original.faces, original.slots):
        if slot != deck.steel:
            mesh.faces.append(tri)
            mesh.slots.append(slot)
    seat_count=len(mesh.faces)
    assert seat_count==1608
    front=deck.panel(-74.5,7.9)
    rear=deck.panel(14.1,74.5)
    # From the underside up the outboard wall and across the top towards the tread.
    # A single broad steel web sits between a short rolled lip and a lower folded return.
    sections=[(94.25,81.25,2.5,0.,-2.0),
              (95.,82.,2.8,0.,-1.38),
              (95.,82.,2.8,.86,-.52),
              (94.74,81.74,2.65,1.,-.19),
              (94.18,81.18,2.52,1.,0.),
              (84.15,78.10,2.52,1.,0.),
              (82.9,77.62,2.5,.93,0.),
              (79.35,76.62,2.5,.09,0.),
              (78.35,76.2,2.5,0.,0.)]
    rings=[boundary(*item) for item in sections]
    # To keep the ring correspondence at the inner corners, all stations are inside all radii.
    assert len({len(q) for q in rings})==1, [len(q) for q in rings]
    for a,b,slot in zip(rings,rings[1:],[0,0,2,2,0,0,0,0]):
        connect(a,b,mesh,slot)
    deck.face(rings[-1][:,:2],[front,rear],0.,deck.up,deck.rim)
    relief=[]
    for low,high in [(-72.5,7.8),(14.2,72.5)]:
        y=(low+high)/2
        for x in (-38.,38.):
            outer=deck.outline(x,y,35.8,(high-low)/2,4.)
            inner=deck.outline(x,y,34.7,(high-low)/2-1.1,3.55)
            relief.append(outer)
            deck.ring(outer,inner,-2.,-1.43,0,True)
            deck.face(inner,[],-1.43,-deck.up,0)
    deck.face(rings[0][:,:2],relief,-2.,-deck.up,0)
    io.ORIGINS[key]=deck.origin
    saved={}
    parent=parts[key]
    assert hashlib.sha256((previous/parent["fbx"]).read_bytes()).hexdigest()==parent["sha256"]
    saved[key]=io.register(key,mesh,parent["slotAssets"],list(raw["UV"]),parent["sha256"],
                           dict(sourcePivotCm=deck.origin.tolist(),unchangedSeatTriangles=seat_count))
    # Re-seat the existing independent amber strips onto the folded ledges.
    batch=lab/"SourceData/FBX/batch_002.fbx"
    strip_raw=io.source.batch_models(batch,{"part_00497","part_00500"})
    digest=hashlib.sha256(batch.read_bytes()).hexdigest()
    for short,raw in strip_raw.items():
        pivot=io.ORIGINS[short]
        x=pivot[0]
        m=io.Surface()
        levels=[]
        # The last flat near the far pivot is the landing seat of the folded guard.
        marker_stations=[y for y in stations if -70<=y<=55]
        for y in marker_stations:
            cap=y in (marker_stations[0],marker_stations[-1])
            # Keep the original datum at all stops, ending in a short clipped nose.
            w=1.3 if cap else 2.35
            z=rise(y)+.035
            levels.append(np.array([[x-w,y,z],[x+w,y,z],[x+w,y,z+.14],
                                    [x+w-.20,y,z+.36],[x-w+.20,y,z+.36],[x-w,y,z+.14]]))
        for a,b in zip(levels,levels[1:]):
            connect(a,b,m,0,True)
        for row,sgn in [(levels[0],-1),(levels[-1],1)]:
            io.stern.facet(m,world(row),[0,sgn,0],0)
        name="batch_002_"+short
        io.ORIGINS[name]=pivot
        saved[name]=io.register(name,m,{"mat_0033":"/Game/Wayfarer/Materials/Instances/MI_mat_0033"},
                                list(raw["UV"]),digest,dict(sourcePivotCm=pivot.tolist()))
    (out/"manifest.json").write_text(json.dumps({"parts":saved},indent=2),encoding="utf-8")
    print("Exported deck and edge markers",[(k,v["triangles"]) for k,v in saved.items()])


if __name__=="__main__":
    make()
