"""K01 R24: roof service liners, door headrail and rear bulkhead skins. Ship cm.

build() changes the open R23 assembly in memory and returns native source-map rows.
The stock shell, lamps, roof hatch, both door leaves and filter stay in place.
"""
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "craft"))
from r18_roof_hatch import Metalwork
from r8_cockpit_returns import perimeter


OVERHEAD = "R11 | Overhead lamp troughs and cabinet returns"
REAR = "R9 | Rear cabin liner"
LID = "port | electrical-access formed lid"
MAP = HERE.parents[2] / "Automation/Evidence/K01HelmIntegration/native-r22/source-map.json"
GRAIN = "Cabin | flax grey pin-grain headliner"
TRIM = "Cabin | warm grey glass-reinforced trim"
ENAMEL = "Binnacle | field-grey stoved enamel"
SEAL = "Cabin | compressed shadow seal"
RAIL = "Cabin | charcoal anodised rail"
METAL = "Binnacle | bead-blasted cut aluminium"


def formed_outline(corners, inset, cut):
    """Parallel offsets followed by quadratic bends at the pressing's cut corners."""
    points = [Vector(p) for p in corners]
    edges = [(b-a).normalized() for a, b in zip(points, points[1:] + points[:1])]
    normals = [Vector((-edge.y, edge.x)) for edge in edges]
    offset = []
    for i, point in enumerate(points):
        bisector = normals[i-1] + normals[i]
        offset.append(point + bisector * (inset / bisector.dot(normals[i])))
    ring = []
    for i, point in enumerate(offset):
        radius = min(cut, .40*(point-offset[i-1]).length,
                     .40*(offset[(i+1) % len(offset)]-point).length)
        a, b = point - radius*edges[i-1], point + radius*edges[i]
        for t in (0, .25, .50, .75, 1):
            ring.append(a*(1-t)**2 + point*(2*t*(1-t)) + b*t*t)
    return ring


def rect(cx, cy, w, h, r):
    def contour(inset):
        return perimeter(cx, cy, w-2*inset, h-2*inset, max(.25, r-inset), samples=6)
    return contour


def outline(points, rounding):
    return lambda inset: formed_outline(points, inset, rounding)


def install(geo, name, module, materials):
    # Metalwork supplies the project manifold/volume, UV and smoothing checks.
    row = geo.make("R24 | " + name)
    obj = bpy.data.objects[row["object"]]
    if module != OVERHEAD:
        bpy.data.collections[module].objects.link(obj)
        bpy.data.collections[OVERHEAD].objects.unlink(obj)
    for i, material in enumerate(materials):
        obj.data.materials[i] = bpy.data.materials[material]
    row["module"] = module
    return row


class DrawnSheet(Metalwork):
    """A relief with a punched front face and a continuous reverse, not stacked decals."""

    def __init__(self):
        super().__init__()
        self.open_edges = []
        self.holes = []

    def section(self, contour, profile):
        rings = []
        for inset, relief, slot in profile:
            loop = self.loop([(u, v, relief) for u, v in contour(inset)])
            if rings:
                self.join(rings[-1], loop, slot)
            rings.append(loop)
        return rings

    def border(self, contour, front):
        # Turned edge and compressed foot at the hull. The rear surface of the
        # last 2 mm of foot takes the load, not the broad floating face.
        land, *rows = self.section(contour, [(0, .15, 2), (.34, .19, 2), (.65, .42, 3),
                                             (1.15, front-.24, 1), (1.55, front, 1),
                                             (1.96, front+.03, 0)])
        self.open_edges.append(land)
        self.outside = rows[-1]

    def feature(self, contour, profile, floor_slot=None):
        rings = self.section(contour, profile)
        self.holes.append(rings[0])
        if floor_slot is None:
            self.open_edges.append(rings[-1])
        else:
            self.face(rings[-1], floor_slot)

    def close(self, place, gauge):
        self.cut_sheet(self.outside, self.holes, 0)
        count = len(self.points)
        self.points.extend([(u, v, depth-gauge) for u, v, depth in self.points[:]])
        for face in self.faces[:]:
            self.face([i+count for i in reversed(face)], 3)
        for ring in self.open_edges:
            self.join(ring, [i+count for i in ring], 3)
        self.points = [place(*p) for p in self.points]


def roof_cassette(side, tag, bay):
    # Outer edges stop inside the as-fitted panel seams at X586.5/587.5 and
    # X668.5/669.5. Y49 clears the crown hatch, Y114 stops inboard of both lamps.
    # Bay 3's vent flare ends at X725. Keep its full drawn lip and a land
    # before the outer fold. The retained beam starts at X735.13 here and
    # sweeps aft to X729.16 at |Y|114, where the outer corner is cut back.
    x0, x1 = [(480, 585.4), (588.6, 667.4), (670.6, 728.2)][bay]
    lower = [49, 49, 60][bay]
    contour = outline([(x0+6, lower), (x1-12, lower), (x1, lower+10),
                       (x1, 106), (x1-9, 114), (x0+6, 114),
                       (x0, 108), (x0, lower+6)], 2.7)
    geo = DrawnSheet()
    front = 1.68
    geo.border(contour, front)
    if bay == 2:
        # Service mouth flares from the retained perforated face to the room.
        # Even the return at the substrate clears its rectangular outside corners.
        geo.feature(rect(703, 91.6, 44.0, 21.4, 3.8),
                    [(0, front+.03, 0), (.55, front+.11, 1), (1.05, front, 1),
                     (2.33, .63, 1), (2.72, .43, 3), (3.18, .18, 2)])
    else:
        # Wide, shallow tool-free hand purchase at the service edge. The long
        # press draw beside it stiffens the liner between the return flanges.
        geo.feature(rect(x1-9.7, 84.5, 8.4, 23.0, 3.6),
                    [(0, front+.03, 0), (.37, front+.14, 1), (.70, front+.07, 1),
                     (1.10, 1.14, 3), (1.48, .65, 3), (1.94, .49, 3)], 3)
        length = x1-x0-28
        geo.feature(outline([(x0+10, 63), (x0+length, 63), (x0+length+6, 68),
                             (x0+length+4, 71.5), (x0+16, 71.5), (x0+10, 68.5)], 1.8),
                    [(0, front+.03, 0), (.65, front+.13, 0), (1.23, 2.12, 0),
                     (1.85, 2.55, 0), (2.38, 2.64, 0)], 0)
    geo.close(lambda x, u, d: (x, side*u, 242.5-d), .21)
    return install(geo, f"{tag} roof liner {bay+1} with turned service lip",
                   OVERHEAD, (GRAIN, TRIM, SEAL, RAIL, METAL))


def rear_skin(side, tag):
    geo = DrawnSheet()
    contour = outline([(100.1, 21), (107, 13), (187, 13), (197.5, 25),
                       (197.5, 193), (178, 217), (168, 224), (109, 224),
                       (100.1, 212)], 3)
    front = 1.62
    geo.border(contour, front)
    # Cut round the actual R9 filter/recess perimeter (82 x 61, R6.3). Both
    # sides of the surround remain removable through the rolled return.
    geo.feature(rect(151, 131, 88.1, 67.1, 9.3),
                [(0, front+.03, 0), (.31, front+.13, 1), (.61, front+.12, 1),
                 (1.11, front-.11, 1), (1.68, .70, 1), (2.14, .22, 3)])
    # A broad pressed toe deflector underneath the cassette stays on the wall;
    # its lower return has no horizontal shelf to catch a boot.
    geo.feature(outline([(109, 32), (118, 23), (183, 23), (189, 31), (189, 75),
                         (181, 90), (116, 90), (109, 83)], 3),
                [(0, front+.03, 0), (.60, 1.74, 0), (1.28, 2.14, 1),
                 (2.94, 3.02, 1), (4.05, 3.19, 1)], 1)
    # Deep diagonal draw above the cassette bleeds out towards the outboard
    # shoulder. This is continuous with the face rather than a glued-on bar.
    geo.feature(outline([(108.4, 173), (167, 173), (186.0, 185), (186.0, 192),
                         (182, 195), (164, 183), (112, 183), (108.4, 180)], 2.0),
                [(0, front+.03, 0), (.42, 1.60, 0), (1.18, 1.04, 0),
                 (1.94, .58, 0), (2.30, .53, 0)], 0)
    geo.close(lambda u, z, d: (451.5+d, side*u, z), .21)
    return install(geo, tag+" bulkhead liner with service aperture and toe draw",
                   REAR, (TRIM, ENAMEL, SEAL, RAIL, METAL))


def close_member(geo, rows, face_slots):
    for a, b in zip(rows, rows[1:]):
        for i, slot in enumerate(face_slots):
            j = (i+1) % len(a)
            geo.face((a[i], a[j], b[j], b[i]), slot, True)
    geo.face(rows[0], 1)
    geo.face(rows[-1], 1)


def header():
    geo = Metalwork()
    # The removable lintel service cover spans between two pressed corner shoes.
    # Its hat section turns back onto a separate land at each edge; the channel
    # underneath is open for the loom. Hem thickness varies with the roll.
    section = [(461.7,.14),(462.5,.14),(463.1,.28),(463.6,.57),(464.2,1.11),
               (465.4,1.94),(466.4,2.24),(467.7,2.30),(468.7,2.21),
               (469.9,1.92),(470.6,1.86),(473.5,1.86),(474.1,1.74),
               (474.9,1.17),(475.4,.97),(476,.91),(476.8,.92),(477.25,.76),
               (477.43,.52),(477.33,.41),(476.72,.66),(475.92,.66),
               (475.20,.72),(474.62,.98),(473.76,1.55),(470.54,1.56),
               (469.85,1.62),(468.62,1.92),(467.68,2),(466.44,1.94),
               (465.56,1.67),(464.45,.93),(463.84,.36),(463.2,.04),(462.5,-.06),
               (461.7,-.06)]
    rows = []
    for y in (-107.6, -101, -84, -79, -70, -54, 0, 54, 70, 79, 84, 101, 107.6):
        # The raised ends fit into the shoes without reducing doorway headroom.
        turn = min(1., max(0., (abs(y)-72)/13))
        rows.append(geo.loop([(x+.75*turn, y, 242.5-d*(1-.37*turn))
                              for x, d in section]))
    close_member(geo, rows, [1 if 3 <= i < 9 else 3 if 14 <= i < 20 else 0
                             for i in range(len(section))])
    return install(geo, "door header with removable loom cover", OVERHEAD,
                   (TRIM, ENAMEL, SEAL, RAIL, METAL))


def shoulder(side, tag):
    geo = Metalwork()
    # Inside corner: two feet on the upright, a curved web and a broad roof
    # saddle beside the end of the headrail. Path normals point into the cabin.
    path = [(451.5, 224.5, 1, 0, 4.6, .53), (451.5, 225.2, 1, 0, 5.0, .76),
            (451.5, 228.0, 1, 0, 5.2, 1.5), (451.5, 231.8, 1, 0, 4.9, 2.1)]
    for step in range(1, 17):
        a = math.pi*.5*step/16
        path.append((462.2-10.7*math.cos(a), 231.8+10.7*math.sin(a),
                     math.cos(a), -math.sin(a), 4.9+1.7*math.sin(a), 2.1))
    path.extend([(467.7,242.5,0,-1,6.6,2.1), (473,242.5,0,-1,6.6,1.83),
                 (476.3,242.5,0,-1,6.2,1.32), (478.3,242.5,0,-1,5.7,.61),
                 (478.7,242.5,0,-1,5.4,.48)])
    # The reverse flange spans the joggle in the original pressure return.
    # End faces are both closed. The reverse flange beds into the mounting lands.
    profile = [(-1,-.065),(-1,.12),(-.95,.23),(-.77,.25),(-.60,.40),
               (-.43,.87),(-.29,1),(.29,1),(.43,.87),(.60,.40),
               (.77,.25),(.95,.23),(1,.12),(1,-.065)]
    rows = []
    for x,z,nx,nz,w,relief in path:
        rows.append(geo.loop([(x+nx*h*relief, side*(114.6+u*w), z+nz*h*relief)
                              for u,h in profile]))
    close_member(geo, rows, [1 if 4 <= i <= 8 else 0 for i in range(len(profile))])
    return install(geo, tag+" door header curved load shoe", REAR, (TRIM,ENAMEL,SEAL,RAIL,METAL))


def slider_track():
    # A stationary C extrusion just inside the two pocket openings. Its rear
    # land sits on the original frame above both leaves; a continuous open race
    # faces the cabin. The polished lower return is visible below the headliner.
    # X438.0 is the front of the actual leaf sweep; the frame's corner starts
    # at X440.6. Carry the narrow channel *behind* this corner into both pockets.
    geo = Metalwork()
    profile = [(438.77,250.055),(440.25,250.055),(440.38,249.84),
               (440.38,246.88),(440.24,246.64),(440.02,246.52),
               (439.72,246.52),(439.70,246.82),(439.53,246.82),
               (439.34,246.63),(439.34,243.78),(439.52,243.56),
               (439.76,243.50),(439.79,243.86),(440.19,243.86),
               (440.39,243.64),(440.39,242.72),(440.22,242.45),
               (439.84,242.36),(438.99,242.36),(438.77,242.65)]
    rows = [geo.loop([(x, y, z) for x, z in profile])
            for y in (-186.0, -89.0, 0.0, 89.0, 186.0)]
    close_member(geo, rows, [0,1,1,1,4,4,3,3,3,3,3,3,3,4,4,4,4,1,1,1,0])
    return install(geo, "pressure door continuous fixed slide race", REAR,
                   (TRIM, ENAMEL, SEAL, RAIL, METAL))


def pocket_seals(side, tag):
    geo = Metalwork()
    # Keep the exposed cassette and rubber in their original locations.
    # The rubber nose projects towards the passing leaf but never enters its
    # swept volume. The enlarged top socket stops below the horizontal track.
    profile = [(440.69,92.5),(440.69,95.5),(440.37,95.64),(440.10,95.48),
               (439.92,94.24),(439.72,93.72),(439.38,93.54),(439.06,92.98),
               (438.81,91.64),(438.79,91.28),(438.94,91.27),(439.45,92.31),
               (439.78,92.52),(440.0,92.44),(440.12,92.15),(440.33,92.15)]
    # Only the rear edge changes. A folded web grows out of that edge with
    # shared vertices; its continuous foot seats 0.04 cm into the X444.50
    # rear face of the actual pocket wall (part_00997 / part_01019).
    # Keep the foot outboard of the wall's radiused edge, even at the heel.
    backing = [(440.69,93.32),(440.85,93.48),(444.02,94.44),(444.20,94.42),
               (444.29,94.28),(444.29,93.50),(444.54,93.50),(444.54,96.35),
               (444.29,96.35),(444.29,94.93),(444.16,94.77),(443.96,94.70),
               (440.93,93.79),(440.77,93.81),(440.69,93.98)]
    profile[1:1] = backing
    rows = []
    for z, flare in ((4.8,.56),(5.3,.79),(6.7,1.),(224.,1.),(234.,1.),
                     (236.,1.21),(238.,1.46),(241.5,1.46),(242.13,1.38)):
        rows.append(geo.loop([(x, side*(93.4+(u-93.4)*flare), z) for x,u in profile]))
    close_member(geo, rows, [1]*len(backing) + [1,1,1,1,3,3,2,2,2,2,2,2,3,3,4,1])
    wiper = install(geo, tag+" door pocket fixed wiper and head socket", REAR,
                    (TRIM, ENAMEL, SEAL, RAIL, METAL))

    # An aisle-facing return folds around the far edge of the existing jamb.
    # It shows the fixed mouth of the side pocket in the closed and open views.
    # The head and heel are flared over the caulking groove; the recessed metal
    # channel and rubber insert run down the upright, clear of the sill guide.
    geo = Metalwork()
    profile = [(91.15,457.58),(91.15,457.97),(91.38,458.18),(91.8,458.14),
               (92.22,457.96),(92.57,457.94),(92.80,458.07),(92.98,458.51),
               (93.28,458.67),(93.78,458.65),(94.05,458.32),(94.36,458.19),
               (95.05,458.19),(95.54,458.37),(95.86,458.73),(96.52,458.75),
               (97.56,458.55),(98.18,458.08),(98.40,457.36),(98.40,455.02),
               (98.78,454.10),(99.62,453.40),(99.81,452.95),(99.81,451.46),
               (99.36,451.46),(99.36,452.81),(98.43,453.54),(97.97,454.63),
               (97.97,457.26),(97.68,457.72),(96.84,457.77),(96.4,457.59)]
    rows = []
    for z, scale in ((5.0,.86),(5.45,.88),(7.0,1.),(10.8,1.),
                     (12.4,.62),(14.0,.55),(209,.55),(213,.63),
                     (217,1.10),(220,1.40),(226.4,1.40),(228.1,1.26)):
        rows.append(geo.loop([(457.58+(x-457.58)*scale if x>457.58 else x,
                               side*u, z) for u,x in profile]))
    close_member(geo, rows, [0,1,4,3,3,3,2,2,2,2,3,3,3,4,4,1,1,1,1,1,1,1,1,
                             3,3,3,3,3,3,3,3,3])
    jamb = install(geo, tag+" door jamb with captured seal and rolled end", REAR,
                   (TRIM, ENAMEL, SEAL, RAIL, METAL))
    return wiper, jamb


def finish_lid():
    # R9's lid already has the right stock/finger clearance. Separate only the
    # existing pressing, folded flange and undercut cup on the original faces.
    obj = bpy.data.objects[LID]
    count = 52  # R9's four 13-point corners
    if len(obj.data.vertices) != 18*count or obj.data.users != 1:
        raise ValueError("Expected the R9 one-piece service lid")
    paint, lip = (len(obj.data.materials), len(obj.data.materials)+1)
    for name in (ENAMEL, RAIL):
        obj.data.materials.append(bpy.data.materials[name])
    for f in obj.data.polygons:
        ring = min(i//count for i in f.vertices)
        if 3 <= ring <= 9:
            f.material_index = paint
        elif ring in (2,10,11,12):
            f.material_index = lip
    return dict(object=LID, module=REAR, action="edit")


def build():
    if bpy.data.objects.get("R24 | door header with removable loom cover"):
        raise ValueError("R24 overhead assembly already present")
    sources = {r["object"]: r["module"] for r in json.loads(MAP.read_bytes())["objects"]}
    if sources[LID] != REAR or sources["Crown access | captured perimeter and compression bead"] != OVERHEAD:
        raise ValueError("Unexpected receiving assembly")
    changes = []
    for side, tag in ((1, "port"), (-1, "starboard")):
        for bay in range(3):
            changes.append(roof_cassette(side, tag, bay))
        changes.extend((rear_skin(side, tag), shoulder(side, tag)))
        changes.extend(pocket_seals(side, tag))
    changes.extend((header(), slider_track(), finish_lid()))
    bpy.context.view_layer.update()
    return changes


def check_fitting(rows):
    """In-memory preflight of clearances; the merged export has its own native audit."""
    from mathutils.bvhtree import BVHTree

    fit = MAP.parent.parent / "fit"
    motion = json.loads((fit / "door-glass-clearance.json").read_bytes())["doors"]
    walk = json.loads((fit / "entry-clearance.json").read_bytes())
    if len(motion) != 2 or any(m["travelCm"] != walk["doorFullyOpenTravelPerLeaf"] for m in motion.values()):
        raise ValueError("Expected both linearly sliding pressure leaves")
    # Bounds from the native door records are UE cm; mirror Y into Blender cm.
    regions = {}
    for side, m in motion.items():
        a, b = m["continuousSweptBoundsCm"]
        regions[side] = ((a[0],-b[1],a[2]),(b[0],-a[1],b[2]))
    regions["openPrism"] = ((399,-89.99,4.26),(460,89.99,242))
    r, h = (walk["realCapsule"][key] for key in ("radius","halfHeight"))
    (x0,y,z), (x1,_,_) = walk["approach"]
    regions["walkEnvelope"] = ((x0-r,y-r,z),(x1+r,y+r,z+2*h))
    gaps = {key: math.inf for key in regions}
    totals = {"add":0, "edit":0}
    for row in rows:
        obj = bpy.data.objects[row["object"]]
        pts = [obj.matrix_world @ p.co for p in obj.data.vertices]
        lo = [min(v[k] for v in pts) for k in range(3)]
        hi = [max(v[k] for v in pts) for k in range(3)]
        for key,(lower,upper) in regions.items():
            gap = math.hypot(*(max(0, lo[k]-upper[k], lower[k]-hi[k]) for k in range(3)))
            if gap <= .0001:
                raise ValueError((obj.name, "enters protected envelope", key))
            gaps[key] = min(gap, gaps[key])
        obj.data.calc_loop_triangles()
        triangles = [tuple(t.vertices) for t in obj.data.loop_triangles]
        if any(t.area <= 1e-7 for t in obj.data.loop_triangles):
            raise ValueError((obj.name, "zero-area face"))
        tree = BVHTree.FromPolygons(pts, triangles, all_triangles=True)
        if any(i<j and set(triangles[i]).isdisjoint(triangles[j]) for i,j in tree.overlap(tree)):
            raise ValueError((obj.name, "self intersection"))
        totals[row["action"]] += len(triangles)
    return dict(triangles=totals, minimumClearanceCm={k:round(v,4) for k,v in gaps.items()})


if __name__ == "__main__":
    print("R24_OVERHEAD", json.dumps(check_fitting(build()), sort_keys=True))
