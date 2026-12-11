"""Builds K01-HAB-H21-galley.blend and changes-h21.json: fabrication detail for the Red Kestrel galley.

blender --python h21_build.py -- <package dir>

Every dimension is ship cm (+X nose, +Y starboard, Z up) taken from the K baseline's own rows (context/baseline.json).
Objects follow the baseline scripts' emit(): name "H21 | <zone> | <label>", y stored negated, one material by the
bare finish name, closed manifold with positive volume, a row in `changes`. Finishes that carry a UV layer in the
baseline get the same layer with the same formula (Satin1033 "Turned steel", Coat1035 "Powder"); the others have none
there and get none here.

All H21 parts are fixed to the carcass. Their zones are the fixed zones the neighbours already use, so no door
module changes and no part of H21 moves.
"""
import hashlib
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bmesh
import bpy

TICKET = "ZG-K01-HAB-H21-GALLEY-FABRICATION"
TAG = "H21"
METAL, STEEL, BRIGHT, SEAL, BLUE = "mat_0238", "mat_0003", "mat_0081", "mat_0027", "graphite"
SATIN, BRONZE, INK, COAT = "Satin1033", "mat_0012", "mat_0230", "Coat1035"
UV = {SATIN: "Turned steel", COAT: "Powder"}

rows = []
state = dict(zone="", support="", purpose="")
coll = None


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def emit(label, mat, bm, bevel=0.0, smooth=False):
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    for v in bm.verts:
        v.co.y *= -1
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
        bm.normal_update()
    assert bm.calc_volume(signed=True) > 0, label
    if smooth:
        for face in bm.faces:
            face.smooth = len(face.verts) == 4
        for edge in bm.edges:
            edge.smooth = edge.calc_face_angle(0) < 0.65
    assert all(e.is_manifold for e in bm.edges), label
    assert not [f for f in bm.faces if f.calc_area() < 1e-8], label + " has collapsed faces"
    mesh = bpy.data.meshes.new(label)
    mesh.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    if mat in UV:
        layer = mesh.uv_layers.new(name=UV[mat])
        for poly in mesh.polygons:
            for i in poly.loop_indices:
                x, y, z = mesh.vertices[mesh.loops[i].vertex_index].co
                if mat == SATIN:                                   # model_h07.py emit(), general branch
                    layer.data[i].uv = ((x * .82 + y * .56) / 18, (z if abs(poly.normal.z) < .75 else y * .8 - x * .2) / 18)
                else:                                              # model_h08.py emit(), "Powder"
                    layer.data[i].uv = ((x if abs(poly.normal.x) < .73 else y) / 32, (z if abs(poly.normal.z) < .73 else y) / 32)
    obj = bpy.data.objects.new(f"{TAG} | {state['zone']} | {label}", mesh)
    coll.objects.link(obj)
    obj["h21_ticket"] = TICKET
    pts = [(v.co.x, -v.co.y, v.co.z) for v in mesh.vertices]
    rows.append(dict(object=obj.name, action="add", zone=state["zone"], finish=mat,
                     triangles=sum(len(f.vertices) - 2 for f in mesh.polygons),
                     boundsMin=[round(min(c), 4) for c in zip(*pts)], boundsMax=[round(max(c), 4) for c in zip(*pts)],
                     support=state["support"], purpose=state["purpose"]))


def place(zone, support, purpose):
    state.update(zone=zone, support=support, purpose=purpose)


def prism(label, mat, profile, lo, hi, along, bevel=0.0):
    """A closed profile swept straight along one ship axis. profile = the two other coordinates, in axis order."""
    bm = bmesh.new()

    def point(a, b, c):
        return {"x": (c, a, b), "y": (a, c, b), "z": (a, b, c)}[along]

    ends = [[bm.verts.new(point(a, b, c)) for a, b in profile] for c in (lo, hi)]
    bm.faces.new(ends[0])
    bm.faces.new(ends[1])
    for k in range(len(profile)):
        bm.faces.new([ends[0][k - 1], ends[0][k], ends[1][k], ends[1][k - 1]])
    emit(label, mat, bm, bevel)


def turned(label, mat, origin, axis, sign, profile, sides, ring=False):
    """Profile (height, radius) turned about a ship axis through origin; height runs along sign * axis.
    ring=True closes the profile on itself (a hollow part), otherwise both ends are capped."""
    bm = bmesh.new()
    other = {"x": (1, 2), "y": (0, 2), "z": (0, 1)}[axis]
    k = "xyz".index(axis)
    loops = []
    for h, r in profile:
        loop = []
        for j in range(sides):
            a = math.tau * j / sides
            p = list(origin)
            p[k] += sign * h
            p[other[0]] += r * math.cos(a)
            p[other[1]] += r * math.sin(a)
            loop.append(bm.verts.new(p))
        loops.append(loop)
    if not ring:
        bm.faces.new(loops[0])
        bm.faces.new(loops[-1])
    for a, b in zip(loops, loops[1:] + (loops[:1] if ring else [])):
        for j in range(sides):
            bm.faces.new([a[j - 1], a[j], b[j], b[j - 1]])
    emit(label, mat, bm, 0, sides >= 12)


def frame(label, mat, x, y, z, w, h, r, path, flat=False):
    """model_h08.py form(), closed ring: one section (inset, lift) carried round a rounded rectangle."""
    bm = bmesh.new()
    rings = []
    for d, l in path:
        a, b, t = w / 2 - d, h / 2 - d, max(.045, r - d)
        pts = []
        for k, (u, v) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            for j in range(9):
                ang = (k + j / 8) * math.pi / 2
                uu, vv = u * (a - t) + t * math.cos(ang), v * (b - t) + t * math.sin(ang)
                pts.append(bm.verts.new((x + uu, y + vv, z + l) if flat else (x + uu, y + l, z + vv)))
        rings.append(pts)
    for a, b in zip(rings, rings[1:] + rings[:1]):
        for j in range(len(a)):
            bm.faces.new([a[j - 1], a[j], b[j], b[j - 1]])
    emit(label, mat, bm, 0, True)


def fastener(at, axis, sign):
    """Countersunk screw in a pressed finishing washer, standing on the surface at `at`: nothing is cut into the
    panel below, so nothing of it is inside another solid."""
    turned("finishing washer", SATIN, at, axis, sign, [(0, .25), (0, .47), (.045, .47), (.075, .40), (.075, .25)], 12, ring=True)
    turned("countersunk head", STEEL, at, axis, sign, [(0, .243), (.066, .243)], 12)
    turned("hex recess", INK, at, axis, sign, [(.066, .12), (.078, .12)], 6)


# ---- upper cabinet -------------------------------------------------------------------------------------------------
POST = (-66.34, -63.66)                       # centre post, front face Y -215.56
BAYS = [("High left", -102.65, -139.84, POST[0], -72.5, -139.65, 1), ("High right", -27.35, POST[1], 9.84, -57.5, 9.65, -1)]
PELMET_TOP, FLANGE_UNDER = 164.33, 208.86
LEAF_BACK = -214.52                           # back face of the door sandwich, closed
HINGE_Z = (171.6, 201.5)


def stop_rail(x0, x1, up):
    """One folded sheet: fixing foot, upstand and a hemmed (pressed double) edge. up=+1 stands on the pelmet,
    up=-1 hangs under the top flange."""
    z0 = PELMET_TOP if up > 0 else FLANGE_UNDER
    section = [(-217.6, 0), (-215.4, 0), (-215.4, 2.22), (-215.8, 2.22), (-215.8, 1.62), (-215.6, 1.62), (-215.6, .2), (-217.6, .2)]
    prism("stop rail, hemmed edge", COAT, [(y, z0 + up * h) for y, h in section], x0, x1, "x")
    track = [(-215.4, .62), (-215.3, .62), (-215.3, 2.17), (-215.4, 2.17)]
    prism("seal track", SATIN, [(y, z0 + up * h) for y, h in track], x0 + .25, x1 - .25, "x")
    bulb = [(-215.3, .87), (-214.95, .87), (-214.76, .99), (-214.66, 1.22), (-214.66, 1.62), (-214.76, 1.85), (-214.95, 1.97), (-215.3, 1.97)]
    prism("removable seal", SEAL, [(y, z0 + up * h) for y, h in bulb], x0 + .4, x1 - .4, "x")


def upper_cabinet():
    for leaf, u, lo, hi, grab, pivot, sign in BAYS:
        place("Upper liner", "pelmet top Z164.33 / top flange underside Z208.86, four countersunk screws each",
              f"door stop for {leaf}: the inset leaf had nothing behind it; seal pulls out of its track")
        for up in (1, -1):
            stop_rail(lo + .35, hi - .35, up)
            z0 = PELMET_TOP if up > 0 else FLANGE_UNDER
            for dx in (-30, -10, 10, 30):
                fastener((u + dx, -216.7, z0 + up * .2), "z", up)
            # the leaf's own rubber buffer (x = grab, 3.12 from the leaf edge) lands on a tab left on the blank
            place("Upper liner", "top of the stop rail upstand, same sheet", f"landing for the {leaf} buffer at Z {186.55 - up * 18.43:.2f}")
            tab = [(-215.6, 2.22), (-215.4, 2.22), (-215.4, 4.95), (-215.6, 4.95)]
            prism("buffer landing tab", COAT, [(y, z0 + up * h) for y, h in tab], grab - 1.6, grab + 1.6, "x")
            plate = [(-215.4, 2.75), (-215.22, 2.75), (-215.22, 4.8), (-215.4, 4.8)]
            prism("strike plate", STEEL, [(y, z0 + up * h) for y, h in plate], grab - 1.25, grab + 1.25, "x")
            place("Upper liner", "pelmet top Z164.33 / top flange underside Z208.86, four countersunk screws each",
                  f"door stop for {leaf}: the inset leaf had nothing behind it; seal pulls out of its track")
        # shelf: folded front edge and a ledger along the back, between the existing end clips
        place("Upper liner", "underside of rack Z185.90, front edge Y-218.61", "pressed front hem: stiffens the 1.26 shelf sheet and closes its raw edge")
        hem = [(-218.61, 185.9), (-218.61, 184.95), (-219.75, 184.95), (-219.75, 185.15), (-218.81, 185.15), (-218.81, 185.9)]
        prism("shelf front hem", STEEL, hem, lo + .35, hi - .35, "x")
        place("Upper liner", "inner back Y-271.0 under rack Z185.90, three countersunk screws", "carries the back edge of the shelf between the end clips")
        ledger = [(-271.0, 185.9), (-270.0, 185.9), (-270.0, 185.7), (-270.8, 185.7), (-270.8, 184.0), (-271.0, 184.0)]
        prism("shelf back ledger", METAL, ledger, u - 34.6, u + 34.6, "x")
        for dx in (-24, 0, 24):
            fastener((u + dx, -270.8, 184.7), "y", 1)
        # hinge seat: two screws per hinge through the jamb into the fixed channel that carries the pin
        place("Cupboard carriage", f"inner face of outer rim X{pivot - sign * .19:.2f} into H08C fixed channel",
              f"fixes the {leaf} hinge channel to the cabinet end")
        for v in HINGE_Z:
            for dz in (-1.75, 1.75):
                fastener((pivot - sign * .19, -216.15, v + dz), "x", sign)
    place("Upper liner", "front face of centre post Y-215.56", "meeting seal: both leaves close on it; pulls out of its track")
    prism("seal track", SATIN, [(POST[0] + .1, -215.56), (POST[1] - .1, -215.56), (POST[1] - .1, -215.46), (POST[0] + .1, -215.46)], 165.0, 208.2, "z")
    bulb = [(POST[0] + .24, -215.46), (POST[1] - .24, -215.46), (POST[1] - .24, -214.9), (POST[1] - .44, -214.68), (POST[0] + .44, -214.68), (POST[0] + .24, -214.9)]
    prism("removable seal", SEAL, bulb, 165.3, 207.9, "z")


# ---- lower cabinet and appliances ----------------------------------------------------------------------------------
def lower_cabinet():
    place("Cupboard carriage", "bay face of separator X-64.75 into H08C fixed channel", "fixes the Locker leaf hinge channel to the separator")
    for v in (27.61, 81.39):
        for dz in (-1.75, 1.75):
            fastener((-64.75, -201.6, v + dz), "x", 1)
    # hob to worktop: the threshold gasket stood square on the deck with an open corner all round
    place("Induction", "worktop deck Z108.19 and the wall of H08 threshold", "sealant fillet: closes the hob to worktop joint against spills")
    section = [(0, .03), (-.36, .03), (-.33, .075), (-.2, .17), (-.08, .31), (-.012, .455), (0, .47)]
    frame("joint fillet", SEAL, -117.275, -221.875, 108.16, 61.25, 57.35, 2.38, section, flat=True)
    # dial shafts: a flanged sleeve between lock ring and knob, where the bare bearing showed
    place("Appliance controls", "H08 lock ring face Y-196.83, around H08 bearing", "shaft sleeve: bears the dial barrel, covers the gap behind the knob")
    for x in (-119.0, -84.4):
        turned("dial shaft sleeve", BRONZE, (x, -196.83, 80.3), "y", 1, [(0, 2.72), (0, 3.12), (.09, 3.12), (.12, 3.02), (.27, 3.02), (.27, 2.72)], 32, ring=True)
    # oven cavity mouth: the enamel boxes ended in raw square edges behind the reveal
    place("Oven liner", "inside the cavity mouth against H08 folded reveal Y-200.52", "returned liner edge: turns the cavity walls in behind the door frame")
    t, depth, q = .45, 1.08, .117
    section = [(q, 0), (0, q), (0, depth - q), (q, depth), (t - q, depth), (t, depth - q), (t, q), (t - q, 0)]
    frame("liner return", BLUE, -101.7, -201.6, 46.94, 60.16, 41.44, .5, section)


def main():
    global coll
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.collections):
        for item in list(block):
            block.remove(item)
    coll = bpy.data.collections.new(f"{TAG} | galley fabrication")
    bpy.context.scene.collection.children.link(coll)
    upper_cabinet()
    lower_cabinet()
    assert len({r["object"] for r in rows}) == len(rows)
    for mat in bpy.data.materials:
        mat.use_fake_user = False
    for block in (bpy.data.images, bpy.data.worlds, bpy.data.cameras, bpy.data.lights, bpy.data.brushes, bpy.data.palettes, bpy.data.linestyles):
        for item in list(block):
            block.remove(item)
    out = package / "K01-HAB-H21-galley.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    baseline = json.loads((package / "context/baseline.json").read_text(encoding="utf8"))
    taken = {r["object"] for r in baseline["objects"]}
    assert not [r["object"] for r in rows if r["object"] in taken]
    zones = {}
    for r in rows:
        zones.setdefault(r["zone"], dict(parts=0, triangles=0))
        zones[r["zone"]]["parts"] += 1
        zones[r["zone"]]["triangles"] += r["triangles"]
    record = dict(ticket=TICKET, author="Claude", installed=False,
                  library=out.name, librarySHA256=digest(out), collection=coll.name,
                  frame="ship cm, +X nose, +Y starboard, Z up; the .blend stores y = -ship Y (as the baseline)",
                  baseline=dict(model=baseline["source"], modelSHA256=baseline["sourceSHA256"], changesSHA256=baseline["changesSHA256"],
                                sweepSHA256=baseline["sweepSHA256"]),
                  append=[r["object"] for r in rows], delete=[],
                  keep=["every object of the baseline: H21 deletes nothing and edits nothing"],
                  materialMap={r["object"]: dict(finish=r["finish"], uvLayer=UV.get(r["finish"])) for r in rows},
                  movesWith="no row carries movesWith: nothing of H21 rides a sliding door (n01115 / n01127)",
                  zones=zones, zoneNote="all H21 zones are fixed modules; the five door modules (High left, High right, Locker leaf, "
                                        "Oven leaf and the client's cold leaf) receive nothing",
                  changes=rows, triangles=dict(added=sum(r["triangles"] for r in rows), deleted=0, delta=sum(r["triangles"] for r in rows)))
    (package / "changes-h21.json").write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("H21 BUILD", len(rows), "objects", record["triangles"], zones)


if __name__ == "__main__":
    main()
