"""R24 wall bays, locker pull and side-window returns. Blender ship centimetres."""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt


HERE = Path(__file__).resolve().parent
NATIVE = HERE.parents[2] / "Automation/Evidence/K01HelmIntegration/native-r22"
CAMERAS = {
    # eye, target, horizontal FOV in degrees
    "locker and port quarter light": ((605, 113, 165), (695, 219, 148), 69),
    "twin air sockets and starboard return": ((590, -108, 173), (699, -220, 147), 72),
}
PORT_WEB = "Sidewall | pierced continuous inner web.001"
STAR_WEB = "Starboard | inner liner and returns to the retained outer facing"
DOOR = "Port access | flush formed door"
PAN = "Sidewall service | recessed base.001"
CUP = "Port access | drawn finger pocket"
PULL = "Port access | brushed pull edge"
SKIN = "Cabin | warm grey glass-reinforced trim"
GREEN = "Cabin | dark olive service panel"
DARK = "Cabin | compressed shadow seal"
RAIL = "Cabin | charcoal anodised rail"
METAL = "Cabin | champagne anodised retainer"


def rim(x, z, w, h, rx, rz, height):
    """Elliptical corner radii leave broad flats for the long pressed landings."""
    pts = []
    for k, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for j in range(9):
            a = (k + j/8) * math.pi/2
            pts.append((x + sx*(w/2-rx) + rx*math.cos(a),
                        z + sz*(h/2-rz) + rz*math.sin(a), height))
    return pts


class Pressing:
    """Developed X/Z section; positive depth points towards the crew."""
    def __init__(self, datum, side):
        self.datum, self.side = datum, side
        self.xyz, self.ids, self.faces, self.slots = [], {}, [], []

    def loop(self, points):
        indices = []
        for pt in points:
            key = tuple(round(v, 5) for v in pt)
            if key not in self.ids:
                self.ids[key] = len(self.xyz)
                self.xyz.append(key)
            indices.append(self.ids[key])
        return indices

    def face(self, indices, slot=0):
        self.faces.append(tuple(indices))
        self.slots.append(slot)

    def band(self, a, b, slot=0):
        if len(a) != len(b):
            raise ValueError("Unmatched wall die sections")
        for j in range(len(a)):
            self.face((a[j-1], a[j], b[j], b[j-1]), slot)

    def cut(self, border, hole, slot=0):
        # Both loops convex, possibly with collinear vertices needed by adjacent
        # returns. Classify by triangle centre; don't rely on CDT coverage IDs.
        ids = border + hole
        xy = [Vector(self.xyz[i][:2]) for i in ids]
        edges = []
        for start, count in ((0, len(border)), (len(border), len(hole))):
            edges.extend((start+j, start+(j+1) % count) for j in range(count))
        pts, _, tris, owners, _, _ = delaunay_2d_cdt(xy, edges, [], 0, .000003)
        inner = xy[len(border):]
        for tri in tris:
            p = sum((pts[i] for i in tri), Vector((0., 0.))) / 3
            turns = [(q-inner[j-1]).cross(p-inner[j-1]) for j, q in enumerate(inner)]
            if min(turns) >= -1e-6 or max(turns) <= 1e-6:
                continue
            self.face([ids[owners[i][0]] for i in tri], slot)

    def install(self, obj, palette, closed):
        mesh = bpy.data.meshes.new("R24 | " + obj.name)
        inv = obj.matrix_world.inverted()
        mesh.from_pydata([inv @ Vector((x, self.side*(self.datum-d), z)) for x, z, d in self.xyz],
                         [], self.faces)
        for name in palette:
            mesh.materials.append(bpy.data.materials[name])
        mesh.polygons.foreach_set("material_index", self.slots)
        bm = bmesh.new()
        try:
            bm.from_mesh(mesh)
            if closed and any(not e.is_manifold for e in bm.edges):
                raise ValueError("Open edge in " + obj.name)
            bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
            if not closed:
                # Open liner: face the room, as does the retained outer boundary.
                largest = max(bm.faces, key=lambda f: f.calc_area())
                if largest.normal.y*self.side > 0:
                    bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
            bm.to_mesh(mesh)
        finally:
            bm.free()
        mesh.update()
        uv = mesh.uv_layers.new(name="UVMap")
        for f in mesh.polygons:
            f.use_smooth = len(f.vertices) == 4
            axis = max(range(3), key=lambda k: abs(f.normal[k]))
            u, v = ((1, 2), (0, 2), (0, 1))[axis]
            for li in f.loop_indices:
                p = mesh.vertices[mesh.loops[li].vertex_index].co
                uv.data[li].uv = (p[u]/18, p[v]/18)
        mesh.set_sharp_from_angle(angle=math.radians(38))
        obj.data = mesh


def service_web(name, side):
    obj = bpy.data.objects[name]
    g = Pressing(221.25 if side == 1 else 221.09, side)
    # Recover the skewed outside and the four corners of the original opening.
    # The negative-Y liner has a second stock skin behind it; retain its hems.
    points = [(p.x, p.z, g.datum - side*p.y) for p in
              (obj.matrix_world @ v.co for v in obj.data.vertices)]
    on_face = [(x, z, 0.) for x, z, h in points if abs(h) < .001]
    x, z, w, h = (676., 155., 68., 34.) if side == 1 else (678., 157., 52., 22.)
    lo, hi = x-w/2, x+w/2
    opening = [(lo, z-h/2, 0.), (hi, z-h/2, 0.), (hi, z+h/2, 0.), (lo, z+h/2, 0.)]
    if any(pt not in on_face for pt in opening):
        raise ValueError("Wall aperture does not match " + name)
    outer = set(on_face).difference(opening)
    # Collinear edge junctions in the stock sections must survive the remodel.
    outline = g.loop(sorted(outer, key=lambda p: math.atan2(p[1]-157., p[0]-591.)))
    for f in obj.data.polygons:
        row = [points[i] for i in f.vertices]
        if any(abs(p[2]) >= .001 for p in row):
            g.face(g.loop([(u, v, 0. if abs(d)<.001 else d) for u, v, d in row]))
    # A shallow integrated stiffening flange bounds the wider locker. The
    # narrower air distributor sits lower between two deeper drawn shoulders.
    sections = (
        ((77, 50, 3.4, 6.0, 0), (76, 49, 3.2, 5.7, .15),
         (73.7, 44, 2.4, 4.2, .99), (73.0, 43, 2.1, 3.8, 1.10),
         (71.2, 38, 1.5, 1.8, .91), (69, 35.3, .38, .57, 0))
        if side == 1 else
        ((76, 47, 5, 8, 0), (74.9, 46.3, 4.6, 7.7, .18),
         (67, 39, 4.1, 6.7, 2.15), (65.8, 37.4, 3.8, 5.8, 2.36),
         (58.2, 27.6, 2.7, 2.65, 1.31), (53.1, 23.25, .40, .53, 0)))
    profiles = [rim(x, z, *s) for s in sections]
    if side == -1:
        # The coiled lead and its bulkhead plug are fixed R22 parts. Keep
        # the original liner datum behind both. Draw the surrounding shoulder
        # back up only beyond the installed cable/plug footprint.
        graph = bpy.context.evaluated_depsgraph_get()
        ends = []
        for label in ("Interphone | coiled cable and return", "Interphone | wall feedthrough"):
            part = bpy.data.objects[label].evaluated_get(graph)
            ends.extend(part.matrix_world @ Vector(p) for p in part.bound_box)
        end_x = max(p.x for p in ends)
        low_z, high_z = min(p.z for p in ends), max(p.z for p in ends)
        for i, profile in enumerate(profiles):
            # The aft tangent was one long edge between two corner arcs.
            # Sample along it before forming the local relief and its run-out.
            a, b = Vector(profile[17]), Vector(profile[18])
            points = profile[:18] + [a.lerp(b, j/24) for j in range(1, 24)] + profile[18:]
            row = []
            for u, v, d in points:
                distance = max(u-end_x, low_z-v, v-high_z)
                t = min(1., max(0., (distance-1.6)/4.0))
                row.append((u, v, d*t*t*(3-2*t)))
            profiles[i] = row
    loops = [g.loop(p) for p in profiles]
    g.cut(outline, loops[0])
    for i, (a, b) in enumerate(zip(loops, loops[1:])):
        g.band(a, b, 1 if side == -1 and i >= 3 else 0)
    g.cut(loops[-1], g.loop(opening))
    g.install(obj, (SKIN, GREEN), False)


def locker():
    # Same seats for the hinges, two quarter turns and their original edge gap.
    # The centre of the door is pressed forwards; its corners still sit flush.
    obj = bpy.data.objects[DOOR]
    g = Pressing(221.55, 1)
    xs = 676.
    def ring(w, h, rx, rz, d, z=155.):
        return g.loop(rim(xs, z, w, h, rx, rz, d))
    outer = ring(62.85, 28.85, 1.08, 1.08, 0)
    outer_back = ring(62.85, 28.85, 1.08, 1.08, -1.29)
    edge = [outer, ring(63.65, 29.65, 1.48, 1.48, -.26),
            ring(63.65, 29.65, 1.48, 1.48, -1.06), outer_back]
    for a, b in zip(edge, edge[1:]):
        g.band(a, b)
    field = [ring(49, 23.8, 8.6, 5.8, 0), ring(47.9, 22.95, 8.3, 5.5, .17),
             ring(42.3, 19.8, 7.2, 4.2, 1.05), ring(41.5, 19.1, 6.8, 4., 1.13)]
    g.cut(outer, field[0])
    for a, b in zip(field, field[1:]):
        g.band(a, b)
    front_hole = ring(24, 6.8, 2.7, 2.7, 1.13, 151.2)
    rear_hole = ring(24, 6.8, 2.7, 2.7, -1.29, 151.2)
    g.cut(field[-1], front_hole)
    g.band(front_hole, rear_hole, 1)
    g.cut(outer_back, rear_hole, 1)
    g.install(obj, (GREEN, RAIL), True)

    # The dark back pan is drawn down behind the removable cup, rather than
    # letting the old flat backing cut across the new finger space.
    g = Pressing(221.55, 1)
    front = ring(64.4, 30.4, .55, .55, -1.42)
    rear = ring(64.4, 30.4, .55, .55, -2.10)
    g.band(front, rear)
    for face, d in ((front, -1.42), (rear, -2.10)):
        mouth = ring(29, 12.4, 3.7, 3.7, d, 151.2)
        seat = ring(26.1, 10.1, 3.3, 3.3, d-2.60, 151.2)
        g.cut(face, mouth)
        g.band(mouth, seat)
        g.face(seat)
    g.install(bpy.data.objects[PAN], (DARK,), True)

    # Lip and grip return are a single formed cup. Roll the top edge towards
    # the fingers and undercut it; blend into the sidewalls at either end.
    g = Pressing(221.55, 1)
    profile = ((25.70, 8.50, 1.13, 0), (25.70, 8.50, 1.28, 0),
               (25.36, 8.16, 1.45, 0), (23.70, 6.50, 1.45, -.10),
               (23.30, 6.10, 1.28, -.25), (22.65, 5.74, .88, -.35),
               (22.60, 5.85, .39, .18), (22.35, 6.05, -.40, .16),
               (22.15, 6.02, -1.80, .16), (21.35, 5.32, -2.83, .28),
               (20.85, 4.85, -3.08, .58))
    rows = []
    for w, h, d, shift in profile:
        row = rim(xs, 151.2, w, h, min(2.60, h/2-.01), min(2.60, h/2-.01), d)
        rows.append(g.loop([(u, v+shift*max(0, (v-151.2)/(h*.5)), dep) for u, v, dep in row]))
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        for j in range(len(a)):
            v = (g.xyz[a[j]][1]+g.xyz[a[j-1]][1])/2
            slot = 1 if 2 <= i <= 6 and v > 153.35 else 0
            g.face((a[j-1], a[j], b[j], b[j-1]), slot)
    g.face(rows[-1])
    # Sheet return fits through the door aperture; the wide lip is seated
    # on the paint and only the cup and its folded heel pass through the cut.
    back = [rows[0], ring(23.92, 6.72, 2.68, 2.68, 1.13, 151.2),
            ring(23.91, 6.71, 2.68, 2.68, .99, 151.2),
            ring(23.82, 6.65, 2.67, 2.67, -1.37, 151.2),
            ring(21.55, 5.62, 2.46, 2.46, -3.24, 151.52)]
    for a, b in zip(back, back[1:]):
        g.band(a, b)
    g.face(back[-1])
    g.install(bpy.data.objects[CUP], (RAIL, METAL), True)
    old = bpy.data.objects[PULL]
    old.hide_render = old.hide_viewport = True


def quarter_light(side):
    # A broad bolster is drawn in the opaque reveal, and runs out below the
    # crown and above the sill. The original glazing/bedding rows never move.
    suffixes = (5, 6) if side == -1 else (13, 14)
    names = ["Quarter light return | formed inner cheek.%03d" % k for k in suffixes]
    for half, name in enumerate(names):
        obj = bpy.data.objects[name]
        old = obj.data
        if (len(old.vertices), len(old.polygons)) != (19*15, 18*14):
            raise ValueError("Unrecognised window pressing " + name)
        base, verts, normals, faces = [], [], [], []
        # Refine along the sweep only; keep the original Z stations, and all
        # boundary positions including the shared seam between the two patches.
        n0 = {}
        for loop, n in zip(old.loops, old.corner_normals):
            n0[loop.vertex_index] = n.vector.copy()
        # Keep the original quads up to and through the retained pressure rib,
        # including their triangulation. Add resolution only at the new draw.
        stations = [k for k in range(73) if k%4 == 0 or 20 < k < 64]
        for k in stations:
            j, t = min(k//4, 17), (k-min(k//4, 17)*4)/4
            u = k/72
            for i in range(15):
                a, b = j*15+i, (j+1)*15+i
                p = old.vertices[a].co.lerp(old.vertices[b].co, t)
                base.append(p.copy())
                v = (14*half+i)/28
                weight = max(0., min(1., (v-.07)/.16, (.96-v)/.17))
                weight = weight*weight*(3-2*weight)
                mid = .52+.08*v
                crown = max(0., 1.-((u-mid)/.265)**2)**2
                toe = max(0., 1.-((u-mid-.17)/.087)**2)**2
                depth = weight*(3.48*crown - .54*toe)
                p.y -= side*depth
                verts.append(p)
                normals.append(n0[a].lerp(n0[b], t).normalized())
        for k in range(len(stations)-1):
            for i in range(14):
                idx = k*15+i
                face = (idx, idx+1, idx+16, idx+15)
                faces.append(face if side == -1 else face[::-1])
        m = bpy.data.meshes.new("R24 | " + name)
        m.from_pydata(verts, [], faces)
        for material in old.materials:
            m.materials.append(material)
        for f in m.polygons:
            f.use_smooth = True
        m.update()
        # Transport the smooth original normals through the displacement. This
        # also preserves the authored blend at the seam and around the window.
        for k in range(1, len(stations)-1):
            for i in range(15):
                idx = k*15+i
                low, high = idx-(i > 0), idx+(i < 14)
                def tangent_normal(points):
                    return ((points[idx+15]-points[idx-15]).cross(points[high]-points[low])).normalized()
                normals[idx] = tangent_normal(base).rotation_difference(tangent_normal(verts)) @ normals[idx]
        m.normals_split_custom_set_from_vertices(normals)
        obj.data = m
    return names


def ledge(side):
    """Roll the actual six-centimetre shelf nose; carry it into two pressed end saddles."""
    tag = "Port" if side == 1 else "Starboard"
    host = bpy.data.objects["Hull lining | CockpitWallReturn" + ("Left" if side == 1 else "Right")]
    old = host.data
    faces = [f for f in old.polygons if all(abs(abs(old.vertices[i].co.y)-207.5) < .001
             and 104.49 < old.vertices[i].co.z < 111.01 for i in f.vertices)]
    if len(faces) != 2 or old.uv_layers or old.has_custom_normals:
        raise ValueError("Unrecognised shelf nose: " + host.name)
    # Preserve the original plenum, surrounding triangles, opposite face, and
    # both end stations. Only the two flat, 295-cm-long front triangles change.
    m = old.copy()
    m.name = "R24 | " + host.name
    bm = bmesh.new()
    try:
        bm.from_mesh(m)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[f.index] for f in faces], context="FACES")
        face_normal = Vector((0, -side, 0))
        profile = ((104.5, 0.), (104.68, 0.), (104.96, -.21), (105.24, -.40),
                   (105.52, -.42), (105.72, -.30), (105.82, -.14), (106.0, -.10),
                   (106.27, .22), (106.62, .35), (109.45, .35), (109.9, .26),
                   (110.42, .10), (110.75, 0.), (111., 0.))
        prev = None
        for x, strength in ((460, 0), (628, 0), (631, .10), (635.5, .50),
                            (640, .90), (643, 1), (715, 1), (718, .90),
                            (722.5, .50), (727, .10), (730, 0), (755, 0)):
            row = [bm.verts.new((x, side*(207.5-d*strength), z)) for z, d in profile]
            if prev:
                for i in range(len(row)-1):
                    f = bm.faces.new((prev[i], row[i], row[i+1], prev[i+1]))
                    f.normal_update()
                    if f.normal.dot(face_normal) < 0:
                        f.normal_flip()
                    # The real folded nose is one continuous coated pressing.
                    # At the run-out let the rolled profile generate the shadow.
                    f.material_index = 0
                    f.smooth = True
            prev = row
        bm.to_mesh(m)
    finally:
        bm.free()
    m.update()
    host.data = m
    bpy.context.view_layer.update()
    web = bpy.data.objects[PORT_WEB if side == 1 else STAR_WEB]

    # X647 / X709 straddle the retained plenum hatch. These are wall brackets,
    # outboard of the controls. Their actual back surfaces follow the nose, the
    # raked wall and the upper web. The formed web is deepest at the bend.
    g = Pressing(221.25, side)
    for x in (647.8, 709.4):
        prev = None
        for z, width, depth in ((106.55, 2.95, .18), (106.73, 3.20, .32),
                                (107.12, 3.35, .56), (109.35, 3.55, .97),
                                (110.76, 3.65, 1.18), (111., 3.67, 1.23),
                                (113.5, 3.84, 2.22), (116., 4.08, 2.35),
                                (119.4, 4.22, 1.97), (123.6, 4.10, 1.04),
                                (126.98, 3.8, .60), (127.02, 3.8, .60),
                                (129.55, 3.52, .49), (130.11, 3.36, .39),
                                (130.46, 2.99, .23)):
            basis = host if z < 127 else web
            row = []
            for frac, proud in ((-1, 0), (-1, .12), (-.91, .17), (-.68, .17),
                                (-.56, .28), (-.36, depth*.91), (-.25, depth),
                                (.25, depth), (.36, depth*.91), (.56, .28),
                                (.68, .17), (.91, .17), (1, .12), (1, 0),
                                (.57, 0), (0, 0), (-.57, 0)):
                xx = x+width*frac
                ok, p, _, _ = basis.ray_cast(Vector((xx, side*180, z)), Vector((0, side, 0)))
                if not ok:
                    raise ValueError(("No wall seat for bracket", basis.name, xx, z))
                row.append((xx, z, g.datum-side*p.y+proud))
            loop = g.loop(row)
            if prev is None:
                g.face(loop)
            else:
                g.band(prev, loop)
            prev = loop
        g.face(prev)
    name = "R24 | " + tag + " wall ledge heel saddles"
    owner = bpy.data.objects[tag+" | aft equipment shoulder"]
    blank = bpy.data.meshes.new(name+" blank")
    ob = bpy.data.objects.new(name, blank)
    owner.users_collection[0].objects.link(ob)
    g.install(ob, (RAIL,), True)
    bpy.data.meshes.remove(blank)
    return host.name, ob.name, owner.name


def wall_joint_shoes():
    """Carry the existing two starboard expansion lips into a stationary heel."""
    host = bpy.data.objects["Hull lining | CockpitWallReturnRight"]
    web = bpy.data.objects[STAR_WEB]
    edited = []
    for x in (586.6, 635.5):
        obj = bpy.data.objects[f"Starboard wall joint {int(x)} | lower formed receiver"]
        g = Pressing(221.25, -1)
        # The liner pitches outwards above 111 cm. Its registered heel must
        # make this turn, rather than dying to a point midway across the slope.
        # Below the narrow collar the shoulders spread into a painted fixed
        # shoe. The lip's flutes enter the dark cuff at the original top seat.
        prev = None
        for z, half, height, slot in (
                (106.82, 3.12, .20, 0), (107.01, 3.59, .37, 0),
                (107.34, 3.75, .62, 0), (108.45, 3.75, .74, 0),
                (109.45, 3.75, .78, 0), (109.90, 3.75, .80, 0), (110.42, 3.75, .82, 0),
                (110.76, 3.75, .83, 0), (111., 3.75, .85, 0),
                (114.90, 3.75, 1.14, 0), (115.42, 3.74, 1.18, 0),
                (116.52, 3.46, 1.20, 0), (117.65, 2.76, 1.23, 0),
                (118.04, 2.57, 1.24, 0), (118.34, 2.51, 1.29, 0),
                (118.49, 2.51, 1.29, 2), (118.65, 2.48, 1.17, 2),
                (118.83, 2.12, 1.09, 1), (122., 1.98, 1.12, 1),
                (125., 2.09, 1.22, 1), (126.97, 2.28, 1.49, 1),
                (127.03, 2.28, 1.49, 1), (128.90, 2.23, 1.36, 1),
                (129.64, 2.12, 1.27, 1), (129.81, 2.09, 1.22, 1)):
            basis = host if z < 127 else web
            row = []
            for frac, relief in ((-1, -.04), (-1, .11), (-.94, .19), (-.78, .21),
                                 (-.67, .28), (-.48, .92), (-.33, 1),
                                 (-.13, .84), (.13, .84), (.33, 1), (.48, .92),
                                 (.67, .28), (.78, .21), (.94, .19), (1, .11),
                                 (1, -.04), (.52, -.04), (0, -.04), (-.52, -.04)):
                xx = x+half*frac
                ok, p, _, _ = basis.ray_cast(Vector((xx, -180, z)), Vector((0, -1, 0)))
                if not ok:
                    raise ValueError(("Missing shoe backing", xx, z))
                if z >= 118.83 and relief > 0 and abs(frac) <= .78:
                    relief = max(relief, .76)
                row.append((xx, z, g.datum+p.y+height*relief))
            loop = g.loop(row)
            if prev is None:
                g.face(loop)
            else:
                g.band(prev, loop, slot)
            prev = loop
        g.face(prev, 1)
        g.install(obj, (GREEN, RAIL, DARK), True)
        edited.append(obj.name)
    return edited


def build():
    """Edit the current R23 in memory. The caller owns saving and variant selection."""
    if "R23 review | threshold" not in bpy.context.scene.objects:
        raise ValueError("Expected the fitted R23 cockpit")
    if bpy.data.objects[DOOR].data.name.startswith("R24"):
        raise ValueError("R24 wall bays already installed")
    modules = {r["object"]: r["module"] for r in
               json.loads((NATIVE/"source-map.json").read_bytes())["objects"]}
    service_web(PORT_WEB, 1)
    service_web(STAR_WEB, -1)
    locker()
    edited = [PORT_WEB, STAR_WEB, DOOR, PAN, CUP, *quarter_light(1), *quarter_light(-1)]
    additions = []
    for side in (1, -1):
        host, saddle, owner = ledge(side)
        edited.append(host)
        additions.append(dict(object=saddle, module=modules[owner], action="add"))
    edited.extend(wall_joint_shoes())
    bpy.context.view_layer.update()
    return [dict(object=n, module=modules[n], action="edit") for n in edited] + additions + [
        dict(object=PULL, module=modules[PULL], action="remove")]


def _check(changes):
    """Small, read-only fitting check against the real stock glass and swept doors."""
    import sys
    import numpy as np
    sys.path.insert(0, str(HERE.parent/"fit"))
    import door_glass_clearance as stock

    def triangles(ob):
        m = ob.data
        m.calc_loop_triangles()
        v = np.array([tuple(ob.matrix_world @ p.co) for p in m.vertices])
        return v[[tuple(t.vertices) for t in m.loop_triangles]]

    ribs = {"part_00127", "part_00128"}
    ids = set(stock.WINDSCREENS) | ribs
    for names in stock.DOORS.values():
        ids.update(names)
    source = json.loads((stock.SOURCE/"import-manifest.json").read_bytes())["parts"]
    # Native GLB/FBX helpers give game Y. Convert back to Blender cm once.
    parts = {k: arr*[1, -1, 1] for k, arr in
             stock.native_triangles([r for r in source if r["id"] in ids]).items()}
    swept = []
    for key, names in stock.DOORS.items():
        sign = 1 if key == "negative" else -1
        tri = np.concatenate([parts[n] for n in names])
        swept.append(stock.bounds(np.concatenate((tri+[0, sign*45, 0], tri+[0, sign*140, 0]))))
    screens = json.loads((NATIVE/"screen-planes.json").read_bytes())
    protected = {name: parts[name] for name in stock.WINDSCREENS}
    protected.update({k: np.array(q)[[[0, 1, 2], [0, 2, 3]]] for k, q in screens.items()})
    door_gap = float("inf")
    aisle = float("inf")
    count = 0
    for row in changes:
        if row["action"] == "remove":
            continue
        ob = bpy.data.objects[row["object"]]
        ts = triangles(ob)
        # On each stock shell only the 6.5-cm nose band has been re-formed.
        if ob.name.startswith("Hull lining |"):
            ts = ts[(ts[:, :, 2].min(axis=1) >= 104.496) & (ts[:, :, 2].max(axis=1) <= 111.004)
                    & (np.abs(ts[:, :, 1]).max(axis=1) < 208)]
        bound = stock.bounds(ts)
        count += len(ts)
        aisle = min(aisle, float(np.abs(ts[:, :, 1]).min()))
        door_gap = min(door_gap, *(stock.box_distance(bound, box) for box in swept))
        for name, surf in protected.items():
            if stock.box_distance(bound, stock.bounds(surf)) <= stock.EPS:
                for i, j in stock.tree(ts).overlap(stock.tree(surf)):
                    if stock.intersection(ts[i], surf[j]):
                        raise ValueError(("Wall fitting crosses protected surface", ob.name, name))
        # Beyond X746 the original long ledge rests on the ship's stationary
        # pressure rib. At the windows the opaque stock cheek also begins on
        # the rib. Check the re-formed spans, not these retained interfaces.
        shaped = ts
        if ob.name.startswith("Hull lining |"):
            shaped = ts[(ts[:, :, 0].min(axis=1) < 731) & (ts[:, :, 0].max(axis=1) > 627)
                        & (np.ptp(ts[:, :, 1], axis=1) > .001)]
        if ob.name.startswith("Quarter light return"):
            # All edited vertices belong to the middle of the longitudinal
            # sweep; the unmodified mouth, stem, and crown keep their seating.
            old = bpy.data.meshes.get(ob.data.name.removeprefix("R24 | "))
            # Read positions from the retained as-opened data, identified by
            # the stock grid, to distinguish new draw from mere subdivision.
            if old is None or len(old.vertices) != 285:
                raise ValueError(("Missing source grid for window check", ob.name))
            moved = set()
            index = 0
            for k in range(73):
                if k%4 and not 20 < k < 64:
                    continue
                j, t = min(k//4, 17), (k-min(k//4, 17)*4)/4
                for i in range(15):
                    before = old.vertices[j*15+i].co.lerp(old.vertices[(j+1)*15+i].co, t)
                    if (before-ob.data.vertices[index].co).length > .0001:
                        moved.add(index)
                    index += 1
            shaped = ts[[any(v in moved for v in tri.vertices) for tri in ob.data.loop_triangles]]
        for name in ribs:
            if stock.box_distance(stock.bounds(shaped), stock.bounds(parts[name])) <= stock.EPS:
                for i, j in stock.tree(shaped).overlap(stock.tree(parts[name])):
                    if stock.intersection(shaped[i], parts[name][j]):
                        raise ValueError(("Re-formed wall enters retained rib", ob.name, name))
    if door_gap <= 0 or aisle < 195:
        raise ValueError(("Wall fitting leaves side bay", door_gap, aisle))
    scene, dg = bpy.context.scene, bpy.context.evaluated_depsgraph_get()
    def hit(x, z, side):
        ok, p, _, _, ob, _ = scene.ray_cast(dg, Vector((x, side*180, z)), Vector((0, side, 0)))
        if not ok:
            raise ValueError(("No opaque surface", x, z))
        return ob.name, abs(p.y)
    # Cabinet opening is free across three finger stations, not just one ray.
    depths = []
    for x in (669., 676., 683.):
        floor, y0 = hit(x, 151.2, 1)
        face, y1 = hit(x, 157.5, 1)
        if (floor, face) != (CUP, DOOR) or y0-y1 < 4.10:
            raise ValueError(("Finger recess occluded", x, floor, face, y0-y1))
        depths.append(round(y0-y1, 3))
    for x in (666.2, 689.8):
        if "dark throat" not in hit(x+.18, 157.06, -1)[0]:
            raise ValueError("Air passage covered")
    cord = bpy.data.objects["Interphone | coiled cable and return"].evaluated_get(dg)
    mesh = cord.to_mesh()
    try:
        mesh.calc_loop_triangles()
        points = np.array([tuple(cord.matrix_world @ v.co) for v in mesh.vertices])
        wire = points[[tuple(t.vertices) for t in mesh.loop_triangles]]
    finally:
        cord.to_mesh_clear()
    if stock.tree(wire).overlap(stock.tree(triangles(bpy.data.objects[STAR_WEB]))):
        raise ValueError("Right shoulder intersects the retained interphone cord")
    seats, cuff = [], []
    host = bpy.data.objects["Hull lining | CockpitWallReturnRight"]
    for x, suffix in ((586.6, ""), (635.5, ".001")):
        shoe = bpy.data.objects[f"Starboard wall joint {int(x)} | lower formed receiver"]
        lip = bpy.data.objects["Fuselage trim | double-lipped expansion joint"+suffix]
        for dx in (-2.5, 0, 2.5):
            for z in (107.25, 110., 114.5):
                xx = x+dx
                ok, back, _, _ = shoe.ray_cast(Vector((xx, -245, z)), Vector((0, 1, 0)))
                face = host.ray_cast(Vector((xx, -180, z)), Vector((0, -1, 0)))[1]
                seat = face.y-back.y
                if not ok or not -.003 < seat < .075 or hit(xx, z, -1)[0] != shoe.name:
                    raise ValueError(("Terminal heel leaves ledge", xx, z, seat))
                seats.append(seat)
        for z in (127.2, 128.5, 129.78):
            for dx in np.linspace(-1.72, 1.72, 15):
                xx = x+dx
                front = hit(xx, z, -1)
                ok, p, _, _ = lip.ray_cast(Vector((xx, -180, z)), Vector((0, -1, 0)))
                if not ok or front[0] != shoe.name or abs(p.y)-front[1] < .005:
                    raise ValueError(("Expansion lip escapes its cuff", xx, z, front))
                cuff.append(abs(p.y)-front[1])
    # Spot-check normal viewing distances including the altered shelf and both
    # original R23 pilot-entry corners. No diagnostic camera is added to scene.
    from bpy_extras.object_utils import world_to_camera_view
    threshold = bpy.data.objects["R23 review | threshold"]
    lands = {}
    for side, tag in ((1, "Port"), (-1, "Starboard")):
        saddle = "R24 | "+tag+" wall ledge heel saddles"
        xs = (647.8, 709.4)
        for x in xs:
            for z in (108.4, 116.3, 128.5):
                if hit(x, z, side)[0] != saddle:
                    raise ValueError(("Bracket face obstructed", tag, x, z))
        eye, _, _ = CAMERAS[list(CAMERAS)[0 if side == 1 else 1]]
        views = {}
        for source, origin in (("entry", threshold.location), ("turn", Vector(eye))):
            rays = []
            for x in xs:
                target = Vector((x, side*hit(x, 116.3, side)[1], 116.3))
                d = target-origin
                _, _, _, _, obj, _ = scene.ray_cast(dg, origin, d.normalized(), distance=d.length+.08)
                uv = world_to_camera_view(scene, threshold, target)
                rays.append(bool(obj and obj.name == saddle and
                                 (source != "entry" or 0 < uv.x < 1 and 0 < uv.y < 1)))
            views[source] = rays
        if not all(views["turn"]):
            raise ValueError(("Sidewall camera obscures brackets", tag, views))
        lands[tag] = views
    print("R24_WALL_CHECK", json.dumps(dict(changedTrianglesTested=count, minimumAbsoluteYCm=round(aisle, 3),
          movingDoorBoxSeparationCm=round(door_gap, 3), protectedSurfaces=len(protected),
          intersections=0, retainedRibContactsOnReshapedFaces=0, fingerDepthsCm=depths, bracketVisible=lands,
          heelSeatingsCm=[round(min(seats), 3), round(max(seats), 3)],
          minimumLipBehindCuffCm=round(min(cuff), 3))))


if __name__ == "__main__":
    _check(build())
