"""Builds K01-HAB-H24-passage.blend and changes-h24.json: fittings of the Red Kestrel habitat between the two door
thresholds and the aisle light troughs.

blender --python h24_build.py -- <package dir>

Every dimension is ship cm (+X nose, +Y starboard, Z up) and comes from context/ (h24_context.py): the ship parts kept
in the K baseline file, the rows the baseline added, and the client readback of the door frames. The constants below
name the part and the face each one was read from. Objects follow the baseline scripts' emit(): name
"H24 | <zone> | <label>", y stored negated, one material by the bare finish name, closed manifold shells with positive
volume, one row in `changes`. Nothing of the baseline is deleted or edited.
"""
import hashlib
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bmesh
import bpy

TICKET = "ZG-K01-HAB-H24-PASSAGE-FITTINGS"
TAG = "H24"
SATIN, OXIDE, FRAME, HEAD, FROST = "Satin1033", "Anodic1036", "mat_0233", "mat_0238", "Frost1037"
UV = {SATIN: "Turned steel", OXIDE: "Surface"}

# ---- measured from context/ (part, face) ----------------------------------------------------------------------------
DECK_AFT = 1.72            # part_02309/02310 Grip_n00774/5, top face
DECK_FWD = 1.65            # part_00738..00740 HabitatMesh_0765..7, top face
AFT = dict(name="hold door", face=-187.21, out=+1, ya=92.0, yb=100.66, yc=100.9, ys=101.0, wall=-190.8, deck=DECK_AFT,
           source="client readback part_02333: frame face X -187.21 to |Y| 100.66, bevel to (-187.37, 100.9), old post side Y 101.0; "
                  "part_02323/02324 Kickplate face X -190.8")
FWD = dict(name="flight deck door", face=400.32, out=-1, ya=93.0, yb=97.65, yc=97.89, ys=98.0, wall=406.5, deck=DECK_FWD,
           source="client readback part_01041: frame face X 400.32 to |Y| 97.65, bevel to (400.48, 97.89); part_01006/01028 post side "
                  "|Y| 98.0; part_01003/01025 bulkhead face X 406.5")
TOE = dict(z0=2.775, z1=4.605, depth=.94, chamfer=.22, end=104.0)     # H18 | Transit casings | toe rail, section and end
SLAB = dict(end=90.0, x1=-182.9, top=4.6)                             # part_02335 Replaces_n01085, hold door threshold slab
STRIPS = [("forward tray, starboard", 235.0, 365.0, 62.0, "part_00930", "part_02351"), ("forward tray, port", 235.0, 365.0, -62.0, "part_00929", "part_02350"),
          ("aft tray, starboard", -15.0, 115.0, 62.0, "part_00946", "part_02355"), ("aft tray, port", -15.0, 115.0, -62.0, "part_00945", "part_02354")]
BEZEL_Z, STRIP_Z = 250.2, 249.8                                       # bezel underside (X +-1.3, Y +-4.05 of the strip axis), strip face
CEILING, LINER_Z, LINER_END, BULKHEAD_FWD = 255.0, 254.38, 404.4, 406.5   # part_02253 underside; H02 liner panels S6/P6: underside, forward end
RETURNS = [("aft starboard", "H14 | Overhead | air return bezel", -110.5, -49.5, 203.0, 247.0), ("forward starboard", "H14 | Overhead | air return bezel.001", 332.5, 393.5, 202.0, 246.0),
           ("port", "H14 | Overhead | air return bezel.002", 53.5, 114.5, -246.0, -202.0), ("mid starboard", "H14 | Overhead | air return bezel.003", 187.5, 248.5, 199.0, 243.0)]
RETURN_Z = 252.98                                                     # underside of the H14 air return bezels
RACEWAY = dict(y0=-106.5, y1=-101.5, bottom=252.4, liner=254.5)       # H02 | ceiling | port aisle raceway length 1-4, body between the end caps
SADDLES = [(1, -132.0), (1, -92.0), (1, -52.0), (2, -31.0), (2, 28.0), (2, 72.0), (2, 116.0), (3, 138.0), (3, 188.0), (3, 236.0), (3, 284.0),
           (3, 302.0), (4, 324.0), (4, 368.0), (4, 394.0)]

rows = []
state = {}
coll = None
BASE = None


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


# ---- solids (ship coordinates) ---------------------------------------------------------------------------------------
def box(bm, lo, hi):
    v = [bm.verts.new((x, y, z)) for z in (lo[2], hi[2]) for y in (lo[1], hi[1]) for x in (lo[0], hi[0])]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([v[i] for i in f])


def prism(bm, poly, axis, a, b):
    """poly: points in the two other axes, in the order (x, y), (x, z) or (y, z); extruded from a to b along axis."""
    def at(p, t):
        return {"x": (t, p[0], p[1]), "y": (p[0], t, p[1]), "z": (p[0], p[1], t)}[axis]
    lower = [bm.verts.new(at(p, a)) for p in poly]
    upper = [bm.verts.new(at(p, b)) for p in poly]
    n = len(poly)
    caps = [bm.faces.new(lower), bm.faces.new(upper[::-1])]
    for i in range(n):
        bm.faces.new((lower[i], upper[i], upper[(i + 1) % n], lower[(i + 1) % n]))
    if n > 4:                                                     # concave sections: ear clipping needs the cap normals first
        for cap in caps:
            cap.normal_update()
        bmesh.ops.triangulate(bm, faces=caps, ngon_method="EAR_CLIP")


def cyl(bm, centre, axis, radius, height, segs=16):
    """Disc at centre, extruded by height along the signed axis ('+x', '-z', ...)."""
    sign, k = (1 if axis[0] == "+" else -1), "xyz".index(axis[1])
    u, w = [i for i in range(3) if i != k]
    rings = []
    for h in (0.0, height):
        ring = []
        for i in range(segs):
            p = list(centre)
            p[k] += sign * h
            p[u] += radius * math.cos(2 * math.pi * i / segs)
            p[w] += radius * math.sin(2 * math.pi * i / segs)
            ring.append(bm.verts.new(p))
        rings.append(ring)
    bm.faces.new(rings[0])
    bm.faces.new(rings[1][::-1])
    for i in range(segs):
        bm.faces.new((rings[0][i], rings[1][i], rings[1][(i + 1) % segs], rings[0][(i + 1) % segs]))


def frame(bm, x0, x1, y0, y1, profile):
    """Mitred rectangular ring: profile points (inward distance from the outer rectangle, z)."""
    loops = []
    for d, z in profile:
        loops.append([bm.verts.new(p + (z,)) for p in ((x0 + d, y0 + d), (x1 - d, y0 + d), (x1 - d, y1 - d), (x0 + d, y1 - d))])
    n = len(loops)
    for i in range(n):
        a, b = loops[i], loops[(i + 1) % n]
        for k in range(4):
            bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))


def emit(zone, label, mat, bm, smooth=False):
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    shells = 0
    seen = set()
    for vert in bm.verts:                                         # every shell on its own: closed and outward
        if vert in seen:
            continue
        shells += 1
        stack, island = [vert], set()
        while stack:
            v = stack.pop()
            if v in island:
                continue
            island.add(v)
            stack.extend(e.other_vert(v) for e in v.link_edges)
        seen |= island
        faces = {f for v in island for f in v.link_faces}
        volume = sum(f.calc_center_median().dot(f.normal) * f.calc_area() for f in faces) / 3
        if volume < 0:
            bmesh.ops.reverse_faces(bm, faces=list(faces))
    bm.normal_update()
    assert bm.calc_volume(signed=True) > 0, label
    assert all(e.is_manifold for e in bm.edges), label
    assert not [f for f in bm.faces if f.calc_area() < 1e-9], label + " has collapsed faces"
    for v in bm.verts:
        v.co.y *= -1
    bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    bm.normal_update()
    assert bm.calc_volume(signed=True) > 0, label
    for face in bm.faces:
        face.smooth = smooth
    if smooth:
        for edge in bm.edges:
            edge.smooth = edge.calc_face_angle(0) < 0.62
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
                else:                                              # model_hab1036.py emit(), 'Surface', scale 20
                    layer.data[i].uv = ((x if abs(poly.normal.x) < .74 else y) / 20, (z if abs(poly.normal.z) < .74 else y) / 20)
    obj = bpy.data.objects.new(f"{TAG} | {zone} | {label}", mesh)
    coll.objects.link(obj)
    obj["h24_ticket"] = TICKET
    pts = [(v.co.x, -v.co.y, v.co.z) for v in mesh.vertices]
    rows.append(dict(object=obj.name, action="add", zone=zone, finish=mat, uvLayer=UV.get(mat), shells=shells,
                     triangles=sum(len(f.vertices) - 2 for f in mesh.polygons),
                     boundsMin=[round(min(c), 4) for c in zip(*pts)], boundsMax=[round(max(c), 4) for c in zip(*pts)],
                     support=state["support"], contact=state["contact"], rests=state["rests"], motion=state["motion"],
                     measuredFrom=state["measured"], purpose=state["purpose"]))


def place(support, rests, contact, measured, purpose, motion="none: fixed to structure that the baseline does not move"):
    """rests: [[name of a baseline object or client part, largest gap in cm that still counts as seated], ...] - read by h24_check.py."""
    state.update(support=support, rests=rests, contact=contact, measured=measured, purpose=purpose, motion=motion)


# ---- light troughs ---------------------------------------------------------------------------------------------------
def troughs():
    zone = "Light trough"
    for where, x0, x1, yc, strip, bezel in STRIPS:
        place(f"{bezel} tray bezel, underside Z {BEZEL_Z}", [[bezel, .01]],
              f"top edge seated on the bezel underside (gap 0); wall stands .2 cm clear of the sides of light strip {strip}; lower edge Z 248.7, 1.1 cm below the strip face",
              f"{bezel}: underside Z 250.2 over X {x0 - 1.3}..{x1 + 1.3}, Y {yc - 4.05}..{yc + 4.05}; {strip}: X {x0}..{x1}, Y {yc - 2.75}..{yc + 2.75}, face Z {STRIP_Z}",
              "glare frame: drops below the bare light strip so the lit face is not seen edge-on along the aisle, and carries the diffuser on its inner lip")
        bm = bmesh.new()
        frame(bm, x0 - 1.3, x1 + 1.3, yc - 4.05, yc + 4.05, [(0, BEZEL_Z), (0, 248.7), (.95, 248.7), (.95, 248.95), (.35, 248.95), (.35, BEZEL_Z)])
        emit(zone, f"glare frame, {where}", FRAME, bm)
        place(f"lip of the H24 glare frame, {where}", [[f"H24 | {zone} | glare frame, {where}", .01]],
              f"lies on the frame lip (gap 0), .05 cm clear of the frame wall all round, .6 cm below the face of light strip {strip}",
              f"{strip}: face Z {STRIP_Z}; frame lip top Z 248.95",
              "opal diffuser plate under the light strip. It covers the emissive strip: bind Frost1037 as a light-passing finish or leave this object out")
        bm = bmesh.new()
        box(bm, (x0 - .9, yc - 3.65, 248.95), (x1 + .9, yc + 3.65, 249.2))
        emit(zone, f"diffuser, {where}", FROST, bm)


# ---- door feet ---------------------------------------------------------------------------------------------------------
def door_feet():
    zone = "Door foot"
    for door in (AFT, FWD):
        f, o, wall, z0 = door["face"], door["out"], door["wall"], door["deck"]
        frame_part = "part_02333" if door is AFT else "part_01041"
        for s, side in ((1, "starboard"), (-1, "port")):
            where = f"{door['name']}, {side}"
            post = {(-187.21, 1): "part_02333", (-187.21, -1): "part_02332", (400.32, 1): "part_01028", (400.32, -1): "part_01006"}[(f, s)]
            poly = [(f, door["ya"]), (f, door["yb"]), (f - o * .16, door["yc"]), (f - o * .16, door["ys"]), (wall, door["ys"]),
                    (wall, door["ys"] + .3), (f - o * .01, door["ys"] + .3), (f + o * .3, door["yc"]), (f + o * .3, door["ya"])]
            place(f"door frame {frame_part} (hab face) and post {post} (outboard side), standing on the deck Z {z0}", [[frame_part, .01], [post, .12]],
                  f"back seated on the frame face X {f} (gap 0) and on the post side |Y| {door['ys']} (gap 0, .1 cm void over the frame bevel); foot on the deck; "
                  f"top Z 6.2 under the existing fittings (H02 guard / H18 carrier from Z 6.5); inner edge |Y| {door['ya']}, outside the clear opening",
                  door["source"],
                  "kick shoe of the door post: closes the post foot to the deck and turns the corner to the bulkhead skirting")
            bm = bmesh.new()
            prism(bm, [(x, s * y) for x, y in poly], "z", z0, 6.2)
            emit(zone, f"post shoe, {where}", SATIN, bm)
            place(f"H24 post shoe, {where}", [[f"H24 | {zone} | post shoe, {where}", .005]], "heads seated on the shoe face (gap 0), .12 cm proud",
                  "shoe face X " + str(round(f + o * .3, 2)), "two fixings of the post shoe")
            bm = bmesh.new()
            for y in (door["ya"] + 1.4, door["yb"] - 1.6):
                cyl(bm, (f + o * .3, s * y, z0 + 2.4), ("+x" if o > 0 else "-x"), .45, .12)
            emit(zone, f"post shoe fixings, {where}", HEAD, bm, smooth=True)
            c, d = TOE["chamfer"], TOE["depth"]
            section = [(wall, TOE["z0"]), (wall + o * (d - c), TOE["z0"]), (wall + o * d, TOE["z0"] + c), (wall + o * d, TOE["z1"] - c), (wall + o * (d - c), TOE["z1"]), (wall, TOE["z1"])]
            toe = next(r["object"] for r in BASE["objects"] if r["object"].startswith("H18 | Transit casings | toe rail") and r["boundsMin"][0] - .01 <= wall <= r["boundsMax"][0] + .01
                       and abs((r["boundsMin"][1] if s > 0 else -r["boundsMax"][1]) - TOE["end"]) < .01)
            place(f"bulkhead foot X {wall}, between the H24 post shoe and the end of the H18 toe rail", [[toe, .23], [f"H24 | {zone} | post shoe, {where}", .01]],
                  f"butts the post shoe at |Y| {door['ys'] + .3} and the toe rail end at |Y| {TOE['end']} (the rail end is chamfered .22); back on the bulkhead face",
                  f"H18 toe rail: section X {wall}..{round(wall + o * d, 2)}, Z {TOE['z0']}..{TOE['z1']}, ends at |Y| {TOE['end']}, 3 cm short of the post",
                  "toe rail stop end: carries the bulkhead toe rail up to the door post so the skirting does not stop short")
            bm = bmesh.new()
            prism(bm, section, "y", s * (door["ys"] + .3), s * TOE["end"])
            emit(zone, f"toe rail stop end, {where}", SATIN, bm)
            if door is AFT:
                x_back, x_front = f + o * .3, SLAB["x1"]
                ramp = [(SLAB["end"], z0), (SLAB["end"], SLAB["top"]), (SLAB["end"] + .5, SLAB["top"]), (SLAB["end"] + 5.5, z0 + .28), (SLAB["end"] + 5.5, z0)]
                place("deck grip in front of the post, against the end of the threshold slab part_02335", [["part_02335", .01], [f"H24 | {zone} | post shoe, {where}", .01]],
                      f"seated against the slab end |Y| {SLAB['end']} (gap 0), on the deck Z {z0} and against the post shoe; whole of it at |Y| >= {SLAB['end']}, "
                      "outside the clear opening (post inner face |Y| 89.0)",
                      "part_02335 Replaces_n01085: slab X -217.5..-182.5, |Y| <= 90, Z 1..5 with .4 chamfers: stands 4.3 cm in front of the frame face with a bare 3 cm end",
                      "threshold end ramp: closes the bare end of the raised threshold slab in front of the post, so a boot slides off instead of catching")
                bm = bmesh.new()
                prism(bm, [(s * y, z) for y, z in ramp], "x", x_back, x_front)
                emit(zone, f"threshold end ramp, {where}", FRAME, bm)


# ---- wall to ceiling seams ---------------------------------------------------------------------------------------------
def head_seams():
    zone = "Head seam"
    profile = [(BULKHEAD_FWD, 247.0), (BULKHEAD_FWD, CEILING), (LINER_END + .1, CEILING), (LINER_END + .1, LINER_Z), (BULKHEAD_FWD - .3, LINER_Z), (BULKHEAD_FWD - .3, 247.0)]
    for s, side, part in ((1, "starboard", "part_01025"), (-1, "port", "part_01003")):
        place(f"forward bulkhead {part} (face X {BULKHEAD_FWD}) and ceiling plate part_02253 (underside Z {CEILING})", [[part, .01], ["part_02253", .01]],
              f"leg seated on the bulkhead face (gap 0) from Z 247 to the bulkhead top Z 250, flange on the ceiling plate (gap 0), .1 cm joint to the liner "
              f"panel end X {LINER_END}, underside flush with the liner Z {LINER_Z}; starts .24 cm outboard of the door frame (|Y| 98.06)",
              f"{part}: face X 406.5, top Z 250; part_01041 lintel face X 407.5 above it (1 cm set back, Z 250..255 open); H02 liner panels S6/P6 end at X 404.4",
              "cornice angle: closes the open slot between the top of the bulkhead lining, the set-back lintel and the end of the ceiling liner")
        bm = bmesh.new()
        prism(bm, profile, "y", s * 98.3, s * 199.9)
        emit(zone, f"forward bulkhead cornice, {side}", FRAME, bm)
        place(f"H24 forward bulkhead cornice, {side}", [[f"H24 | {zone} | forward bulkhead cornice, {side}", .005]], "heads seated on the cornice leg (gap 0), .12 cm proud",
              "cornice leg face X 406.2", "four fixings of the cornice into the bulkhead lining")
        bm = bmesh.new()
        for y in (110.0, 135.0, 160.0, 185.0):
            cyl(bm, (BULKHEAD_FWD - .3, s * y, 248.3), "-x", .4, .12)
        emit(zone, f"forward bulkhead cornice fixings, {side}", HEAD, bm, smooth=True)
    for s, side, panel, band, y0, y1 in ((1, "starboard", "part_02303", "part_02320", 103.2, 172.0), (-1, "port", "part_02302", "part_02319", 103.2, 157.0)):
        place(f"aft bulkhead: formed panel {panel} (top Z 248.0) and header band {band} (from Z 249.4), both face X -190.8", [[panel, .01], [band, .01]],
              "seated on both faces (gap 0), laps the panel by .5 cm and the band by .5 cm, .4 cm proud; "
              f"runs |Y| {y0}..{y1}: the free strip of the bulkhead the baseline measured (fridge leaf to port, spares bench to starboard)",
              f"{panel} Formed_panel: Z 57.4..248.0; {band} Header_band: Z 249.4..286.8; 1.4 cm open joint between them shows the bulkhead base",
              "joint cover strip over the open joint between the bulkhead lining and the header band (as the H02 cover strips at Z 200)")
        bm = bmesh.new()
        box(bm, (-190.8, min(s * y0, s * y1), 247.5), (-190.4, max(s * y0, s * y1), 249.9))
        emit(zone, f"aft bulkhead head joint cover, {side}", FRAME, bm)


# ---- air return fixing seats --------------------------------------------------------------------------------------------
def return_seats():
    zone = "Air return seats"
    for where, bezel, x0, x1, y0, y1 in RETURNS:
        corners = [(x, y) for x in (x0 + 9.0, x1 - 9.0) for y in (y0 + 1.1, y1 - 1.1)]    # on the straight of the long sides: the bezel corners are rounded r 5.2
        place(f"{bezel}, underside Z {RETURN_Z}", [[bezel, .01]], "bosses seated on the bezel flange (gap 0), two on each long side 9 cm in from the ends (the bezel corners are rounded), .18 cm proud",
              f"{bezel}: X {x0}..{x1}, Y {y0}..{y1}, flange 2.2 cm wide, underside Z {RETURN_Z}; the H14 return has bezel, slats and combs but no fixing",
              "fixing seats of the air return grille: the four bosses its quarter-turn studs lock into")
        bm = bmesh.new()
        for x, y in corners:
            cyl(bm, (x, y, RETURN_Z), "-z", .7, .18, 20)
        emit(zone, f"seat bosses, {where} air return", OXIDE, bm, smooth=True)
        place(f"H24 seat bosses, {where} air return", [[f"H24 | {zone} | seat bosses, {where} air return", .005]], "studs seated in the bosses (gap 0), .1 cm proud of them",
              "boss face Z 252.8", "quarter-turn stud heads that hold the air return grille and let it drop for filter service")
        bm = bmesh.new()
        for x, y in corners:
            cyl(bm, (x, y, RETURN_Z - .18), "-z", .4, .1, 6)
        emit(zone, f"quarter-turn studs, {where} air return", SATIN, bm)


# ---- raceway hangers ----------------------------------------------------------------------------------------------------
def hangers():
    zone = "Raceway hangers"
    r, t = RACEWAY, .22
    y0, y1, zb, zl = r["y0"], r["y1"], r["bottom"], r["liner"]
    strap = [(y0 - 1.7, zl), (y0, zl), (y0, zb), (y1, zb), (y1, zl), (y1 + 1.7, zl), (y1 + 1.7, zl - t), (y1 + t, zl - t), (y1 + t, zb - t), (y0 - t, zb - t), (y0 - t, zl - t), (y0 - 1.7, zl - t)]
    for length, x in SADDLES:
        raceway = f"H02 | ceiling | port aisle raceway length {length}"
        place(f"{raceway}, ears on the ceiling liner underside Z {zl}", [[raceway, .01]],
              f"strap seated on the raceway underside Z {zb} and both sides (gap 0); ears on the liner Z {zl}; lowest point Z {round(zb - t, 2)}",
              f"{raceway}: body Y {y0}..{y1}, underside Z {zb}, top on the liner Z {zl}; drawn without any support",
              "hanger saddle: carries the aisle raceway from the ceiling liner")
        bm = bmesh.new()
        prism(bm, strap, "x", x - 1.0, x + 1.0)
        emit(zone, f"saddle at X {x:g}", SATIN, bm)
        place(f"H24 saddle at X {x:g}", [[f"H24 | {zone} | saddle at X {x:g}", .005]], "heads seated on the saddle ears (gap 0), .12 cm proud", "ear underside Z " + str(round(zl - t, 2)),
              "the two fixings of the saddle into the liner")
        bm = bmesh.new()
        for y in (y0 - .96, y1 + .96):
            cyl(bm, (x, y, zl - t), "-z", .4, .12)
        emit(zone, f"saddle fixings at X {x:g}", HEAD, bm, smooth=True)


def main():
    global coll, BASE
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    BASE = json.loads((package / "context/baseline.json").read_text(encoding="utf8"))
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.collections):
        for item in list(block):
            block.remove(item)
    coll = bpy.data.collections.new(f"{TAG} | passage fittings")
    bpy.context.scene.collection.children.link(coll)
    troughs()
    door_feet()
    head_seams()
    return_seats()
    hangers()
    assert len({r["object"] for r in rows}) == len(rows)
    for block in (bpy.data.images, bpy.data.worlds, bpy.data.cameras, bpy.data.lights, bpy.data.brushes, bpy.data.palettes, bpy.data.linestyles):
        for item in list(block):
            block.remove(item)
    out = package / "K01-HAB-H24-passage.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)

    baseline = json.loads((package / "context/baseline.json").read_text(encoding="utf8"))
    names = {r["object"] for r in baseline["objects"]}
    assert not {r["object"] for r in rows} & names
    layers = {}
    for r in baseline["objects"]:
        if r["inChanges"]:
            layers.setdefault(r["finish"], set()).add(tuple(r["uvLayers"]))
    for r in rows:                                                    # same finish, same UV layer as the baseline rows of that finish
        assert r["finish"] in baseline["materials"], r["finish"]
        assert (((r["uvLayer"],) if r["uvLayer"] else ()) in layers[r["finish"]]), (r["object"], layers[r["finish"]])
        for target, _ in r["rests"]:
            assert target.startswith("part_") or target in names or target in {q["object"] for q in rows}, target
    zones = {}
    for r in rows:
        z = zones.setdefault(r["zone"], dict(objects=0, triangles=0))
        z["objects"] += 1
        z["triangles"] += r["triangles"]
    record = dict(
        ticket=TICKET, author="Claude", installed=False, library=out.name, librarySHA256=digest(out), collection=coll.name,
        frame="ship cm, +X nose, +Y starboard, Z up; the .blend stores y = -ship Y (as the baseline)",
        baseline=dict(model=baseline["source"], modelSHA256=baseline["sourceSHA256"], changesSHA256=baseline["changesSHA256"]),
        append=[r["object"] for r in rows], delete=[],
        keep=["every object of the baseline: H24 deletes and edits no baseline object and replaces none",
              "door frames, posts, leaves, thresholds and their mechanisms (part_01041, 01006, 01028, 01075, 01081, 01044; part_02332-02335): untouched",
              "light strips part_00929/00930/00945/00946 and their tray bezels, covers and housings: untouched"],
        zones=zones,
        doors=dict(
            note="no H24 object stands in a door opening or in a leaf's travel; h24_check.py tests the boxes below",
            clearOpenings={"flight deck door": dict(halfWidthCm=90.0, between="post inner faces part_01006/01028 |Y| 90.0", nearestH24="post shoe inner edge |Y| 93.0"),
                           "hold door": dict(halfWidthCm=89.0, between="post inner faces part_02332/02333 |Y| 89.0", nearestH24="threshold end ramp |Y| 90.0")},
            leaves={"flight deck door": "part_01075/01081, X 422..438, slide in Y behind the frame: all H24 parts are at X <= 406.5",
                    "hold door": "inside the bulkhead thickness X -209..-191: all H24 parts are at X >= -190.8"}),
        materialMap={r["object"]: dict(finish=r["finish"], uvLayer=r["uvLayer"]) for r in rows},
        finishesNotInBaselineFile=sorted({r["finish"] for r in rows} - set(baseline["materials"])),
        finishNote="all five finishes exist in the baseline file. Satin1033 carries 'Turned steel' and Anodic1036 'Surface' with the baseline formulas; mat_0233, "
                   "mat_0238 and Frost1037 carry no UV layer, as every baseline row of those finishes. Frost1037 is the finish of the baseline's own lamp diffuser "
                   "(H18 | Mess plenum | lamp diffuser).",
        changes=rows, triangles=dict(added=sum(r["triangles"] for r in rows), deleted=0))
    (package / "changes-h24.json").write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("H24 BUILD", len(rows), "objects", record["triangles"], zones)


if __name__ == "__main__":
    main()
