"""Tailor only the foam and its low binding on the K-01 folding dining seat, in ship cm."""
from collections import Counter
import json
import math
from pathlib import Path
import struct
import sys

import bmesh
import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sliding_fronts as geo


ROOT = geo.STUDY / "galley-dining-b"
ROUND = "--round" in sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else False
OUT = ROOT / ("seat-b-round/model" if ROUND else "seat-b/model")
SEAT = "Seat-pan-and-upholstery"
DESK = "part_00180"
FABRIC, SEAM = "mat_0023", "mat_0019"
WOVEN = "/Game/Wayfarer/K01BerthHeaderFabric/M_K01_BerthFasciaTextile"
CX, CY = 228., 173.4
HALFX, HALFY, RADIUS = 24.96, 21.15, 7.20


def contour(front_radius=RADIUS, rear_radius=RADIUS):
    """Evenly distribute vertices on both the straights and rounded corners."""
    n_arc = 9 if ROUND else 7
    xy = []
    for corner in range(4):
        sx, sy = ((1,1),(-1,1),(-1,-1),(1,-1))[corner]
        next_sx, next_sy = ((-1,1),(-1,-1),(1,-1),(1,1))[corner]
        r = front_radius if sy<0 else rear_radius
        next_r = front_radius if next_sy<0 else rear_radius
        t = corner * math.pi / 2
        for j in range(n_arc + 1):
            a = t + (math.pi / 2) * j / n_arc
            xy.append((sx*(HALFX-r)+r*math.cos(a),sy*(HALFY-r)+r*math.sin(a)))
        tangent_start = np.array(xy[-1])
        tangent_end = (next_sx*(HALFX-next_r)+next_r*math.cos(t+math.pi/2),
                       next_sy*(HALFY-next_r)+next_r*math.sin(t+math.pi/2))
        steps = (11 if corner%2==0 else 9) if ROUND else math.ceil(np.linalg.norm(np.array(tangent_end)-tangent_start)/2.7)
        for j in range(1, steps):
            xy.append(tuple(tangent_start+(np.array(tangent_end)-tangent_start)*j/steps))
    base = np.array(xy)
    if ROUND:
        # Give the front edge a shallow convex plan instead of a ruler-straight nose.
        front = np.clip((-base[:,1]-3.)/(HALFY-3.),0,1)**2
        base[:,1] += front*.86*(base[:,0]/(HALFX-2.))**2
    tangent = np.roll(base, -1, axis=0)-np.roll(base, 1, axis=0)
    normal = np.column_stack((tangent[:,1], -tangent[:,0]))
    normal /= np.linalg.norm(normal,axis=1)[:,None]
    return base, normal


def upholstery():
    edge, outward = contour(13.4,9.2) if ROUND else contour()
    count = len(edge)
    vertices, uvs, faces, materials = [], [], [], []
    uv_turn = math.radians(12)
    rotation = np.array(((math.cos(uv_turn),-math.sin(uv_turn)),
                         (math.sin(uv_turn),math.cos(uv_turn))))

    def loop(xy, z, pattern):
        ids = []
        pattern = pattern @ rotation / 32.
        for j, (x,y) in enumerate(xy):
            ids.append(len(vertices))
            vertices.append((CX+x,-(CY+y),float(z[j])))
            uvs.append(tuple(pattern[j]))
        return ids

    def strip(a, b, material):
        for i in range(count):
            j = (i+1)%count
            faces.append((a[i],a[j],b[j],b[i]))
            materials.append(material)

    # The cushion cover is a single unbroken panel. The pattern rolls out from the
    # seat centre and continues over the nose without changing fabric grain.
    round_run = (4.85+2.5*np.maximum(-outward[:,1],0.))[:,None]
    shoulder = edge - outward*(round_run if ROUND else 3.6)
    top_rings = []
    for s in (.10,.22,.36,.50,.63,.76,.87,1.0):
        xy = shoulder*s
        dx, dy = xy[:,0], xy[:,1]
        # A broad load hollow lying just behind the centre of the sitting area.
        if ROUND:
            # The wide concavity shares its tangent with the crown at its perimeter.
            ease=s*s*(2.-s)**2
            height=np.full(count,53.01+1.48*ease)
            height += .075*np.maximum(-outward[:,1],0.)*ease
        else:
            height = 54.01 - 1.05*np.exp(-((dx+.55)/14.6)**2-((dy-2.5)/11.9)**2)
        height -= .12*np.exp(-((np.abs(dx)-17.2)/3.6)**2-((dy+13.2)/4.1)**2)
        top_rings.append(loop(xy,height,xy))
    middle = len(vertices)
    vertices.append((CX,-CY,53.01))
    uvs.append((0.,0.))
    for j in range(count):
        faces.append((middle,top_rings[0][j],top_rings[0][(j+1)%count]))
        materials.append(FABRIC)
    for inner,outer in zip(top_rings,top_rings[1:]):
        strip(inner,outer,FABRIC)

    # The lower margin turns back into the pressed pan. Rolling around the
    # perimeter, rather than a vertical prism with a bevel, lets the profile
    # transition from its broad crown to the seat bearer continuously.
    last = top_rings[-1]
    profile=((2.9,53.86,.70),(2.05,53.52,1.66),
              (1.27,52.95,2.62),(.63,52.16,3.64),(.20,51.23,4.68),
              (.035,50.26,5.67),(.08,49.38,6.55),(.30,48.61,7.35),
              (.66,47.96,8.08),(.96,47.52,8.61),(1.16,47.18,9.01),(1.38,46.84,9.42))
    if ROUND:
        # A wide elliptical waterfall wraps from the shoulder to the lower
        # cheek. The bottom turns in to the same hidden land on the seat pan.
        profile=[]
        roll=np.zeros((count,1))
        previous=(shoulder,np.full((count,1),54.49))
        for degrees in (8,16,25,35,45,55,65,75,85,95,105,116,128,140,150):
            a=math.radians(degrees)
            # Only the lower skirt relaxes towards the tighter metal pan corners.
            lower=max(0.,(degrees-90.)/60.)
            edge_here,normal_here=contour(13.4-2.7*lower,9.2-.9*lower)
            inset=round_run*(1.-math.sin(a)) if degrees<=90 else 1.84*(1.-math.sin(a))
            xy=edge_here-normal_here*inset
            front=np.maximum(-outward[:,1],0.)
            z=50.41+4.08*math.cos(a)+.075*front*max(math.cos(a),0.)
            z=z[:,None]
            roll+=np.sqrt(((xy-previous[0])**2).sum(axis=1,keepdims=True)+(z-previous[1])**2)
            previous=(xy,z)
            profile.append((xy,z[:,0],roll.copy()))
        toe,normal_toe=contour(10.7,8.3)
        profile.append((toe-normal_toe*1.40,np.full(count,46.84),roll+.7))
    for inset, nominal_z, roll_cm in profile:
        xy = inset if ROUND else edge-outward*inset
        # Local, shallow easing where the cover bends around the two front corners.
        # Pinches taper away from the corners before they cross the seating area.
        tension = np.exp(-((np.abs(xy[:,0])-20.)/4.8)**2-((xy[:,1]+16.9)/2.8)**2)
        xy = xy-outward*((.1 if ROUND else .20)*tension*np.exp(-((nominal_z-50.5)/1.9)**2))[:,None]
        height = np.broadcast_to(nominal_z,(count,))-.11*tension
        ring = loop(xy,height,shoulder+outward*roll_cm)
        strip(last,ring,FABRIC)
        last=ring
    faces.append(tuple(reversed(last)))
    materials.append(FABRIC)

    # One welt, tucked into the return immediately above the black pan. Its
    # cloth-wrapped cord emerges about two millimetres beyond the soft side.
    seam_loops=[]
    if ROUND:
        # At welt height the lower return has eased 37 degrees down the ellipse.
        seam_degrees=math.degrees(math.acos((47.93-50.41)/4.08))
        factor=(seam_degrees-90.)/60.
        welt,welt_n=contour(13.4-2.7*factor,9.2-.9*factor)
        welt_inset=1.84*(1.-math.sin(math.radians(seam_degrees)))
    for i in range(7):
        a=math.tau*i/7.
        xy=(welt-welt_n*(welt_inset-.25*math.cos(a)) if ROUND else
            edge-outward*(.71-.25*math.cos(a)))
        height=np.full(count,47.93+.20*math.sin(a))
        seam_loops.append(loop(xy,height,edge+outward*(4.45+.2*math.sin(a))))
    for a,b in zip(seam_loops,seam_loops[1:]+seam_loops[:1]):
        strip(a,b,SEAM)
    mesh=bpy.data.meshes.new("Tailored pad with a continuous low welt")
    mesh.from_pydata(vertices,[],faces)
    for m in (FABRIC,SEAM):
        mesh.materials.append(geo.material(m))
    for f,mat in zip(mesh.polygons,materials,strict=True):
        f.material_index=int(mat==SEAM)
        f.use_smooth=len(f.vertices)<=4
    for name in ("UVMap","UV2"):
        layer=mesh.uv_layers.new(name=name)
        for f in mesh.polygons:
            for index in f.loop_indices:
                layer.data[index].uv=uvs[mesh.loops[index].vertex_index]
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj=bpy.data.objects.new("Tailored cushion B",mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def face_key(obj, allowed=None):
    """Triangle corners, both UVs, and their material; independent of vertex indices."""
    m=obj.data
    m.calc_loop_triangles()
    result=Counter()
    for tri in m.loop_triangles:
        slot=m.materials[tri.material_index].name
        if allowed is not None and slot not in allowed:
            continue
        corners=[]
        for j in tri.loops:
            xyz=m.vertices[m.loops[j].vertex_index].co
            uv=[a for layer in m.uv_layers for a in layer.data[j].uv]
            corners.append(struct.pack('<7f',*xyz,*uv))
        key=min(tuple(corners[i:]+corners[:i]) for i in range(3))
        result[(slot,key)]+=1
    return result


def join(active,other):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in [active,*other]:
        obj.select_set(True)
    bpy.context.view_layer.objects.active=active
    bpy.ops.object.join()


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    source=ROOT/"handle-curve/model/K01-Mess-Continuous-Pull.blend"
    assert geo.digest(source)==json.loads((source.parent/"geometry.json").read_bytes())["blendSha256"]
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version=0
    pan=bpy.data.objects[SEAT]
    desk=bpy.data.objects[DESK]
    group=[o for o in bpy.context.scene.objects if o.type=="MESH" and not o.name.startswith("part_")]
    assert pan in group and len(group)==6
    immutable=Counter()
    for o in [desk,*group]:
        if o!=pan:
            keys=face_key(o)
            assert not any(s in (FABRIC,SEAM) for s,_ in keys),o.name
            immutable.update(keys)
    pan_keys=face_key(pan,{"mat_0233"})
    immutable.update(pan_keys)
    bm=bmesh.new()
    bm.from_mesh(pan.data)
    discard=[f for f in bm.faces if pan.data.materials[f.material_index].name in (SEAM,FABRIC)]
    bmesh.ops.delete(bm,geom=discard,context="FACES")
    bm.to_mesh(pan.data)
    bm.free()
    new=upholstery()
    for existing,incoming in zip(pan.data.uv_layers,new.data.uv_layers,strict=True):
        incoming.name=existing.name
    join(pan,[new])
    assert face_key(pan,{"mat_0233"})==pan_keys
    editable=OUT/("K01-Mess-Tailored-Seat-B2.blend" if ROUND else "K01-Mess-Tailored-Seat-B.blend")
    bpy.ops.wm.save_as_mainfile(filepath=str(editable))
    join(desk,group)
    base=json.loads((ROOT/"flush-cabinet/native-reopen.json").read_bytes())[DESK]
    order=[s for s,_ in base["materials"]]
    slots=[m for m in desk.data.materials]
    if [m.name for m in slots]!=order:
        indices=[order.index(slots[p.material_index].name) for p in desk.data.polygons]
        desk.data.materials.clear()
        for slot in order:
            desk.data.materials.append(geo.material(slot))
        for p,i in zip(desk.data.polygons,indices,strict=True):
            p.material_index=i
    assert face_key(desk,set(order)-{SEAM,FABRIC})==immutable
    geo.OUT=OUT
    assets=geo.export([desk])
    row=assets[DESK]
    row.update(sourceTriangles=sum(base["lods"][0]["counts"]),sourceSlots=order,
               sha256=geo.digest(OUT/"fbx"/(Path(row["asset"]).name+".fbx")),
               bindings={FABRIC:WOVEN})
    baseline=json.loads((ROOT/"flush-cabinet/model/geometry.json").read_bytes())["assets"][DESK]
    # The former piping was the foremost point of the assembly. The soft front
    # may pull back up to two millimetres as its edge rolls towards the pan.
    bounds_delta=np.array(row["bounds"])-np.array(baseline["bounds"])
    assert row["slots"]==order and 0. <= bounds_delta[0,1] <= .2, (row["slots"],order,bounds_delta)
    assert np.allclose(np.delete(bounds_delta.ravel(),1),0,atol=.001),bounds_delta
    report=dict(design="B tailored single-piece folding chair cushion",assets=assets,
                sourceBlendSha256=geo.digest(source),baseMeshFbxSha256=baseline["sha256"],
                blendSha256=geo.digest(editable),stableTriangleUVAndWindingCount=immutable.total(),
                frontEnvelopeRetractionCm=round(float(bounds_delta[0,1]),5),
                profile=dict(seatCentreShipCm=[CX,CY,53.01],topShoulderZ=54.01,
                             lowWeltCentreZ=47.93,weltSectionCm=[.50,.40],weaveRepeatCm=32),
                desktopInstalled=False)
    if ROUND:
        report["design"]="B2 waterfall front and broader rounded front corners"
        report["profile"].update(topShoulderZ=54.565,frontPlanCornerRadiusCm=13.4,
                                 rearPlanCornerRadiusCm=9.2,frontWaterfallRunCm=7.35,
                                 frontBroadCrownRiseCm=1.555)
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print("SEAT B",row["triangles"],row["sha256"],flush=True)


if __name__=="__main__":
    main()
