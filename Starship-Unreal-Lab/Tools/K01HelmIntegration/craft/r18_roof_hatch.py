"""Redraw the retained K01 crown access hatch at the stock mounting face, in ship cm."""
import math

import bmesh
import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt


MODULE = "R11 | Overhead lamp troughs and cabinet returns"
RETIRED = ["part_02282", *(f"part_{i:05}" for i in range(1232, 1238))]
COAT = "Binnacle | field-grey stoved enamel"
TRIM = "Cabin | warm grey glass-reinforced trim"
RUBBER = "Cabin | compressed shadow seal"
HARD = "Avionics finish | cold charcoal hard anodise"
METAL = "Binnacle | bead-blasted cut aluminium"
FINISH = (COAT, TRIM, RUBBER, HARD, METAL)


def rounded(x, y, w, h, r, z):
    path = []
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for j in range(11):
            t = (k + j / 10) * math.pi / 2
            path.append((x + sx*(w/2-r) + r*math.cos(t),
                         y + sy*(h/2-r) + r*math.sin(t), z))
    return path


class Metalwork:
    def __init__(self):
        self.points, self.faces, self.slots, self.smooth = [], [], [], []

    def loop(self, path):
        ids = list(range(len(self.points), len(self.points)+len(path)))
        self.points.extend(path)
        return ids

    def face(self, ids, material, smooth=False):
        self.faces.append(tuple(ids))
        self.slots.append(material)
        self.smooth.append(smooth)

    def join(self, a, b, mat, smooth=True):
        for i in range(len(a)):
            j = (i+1) % len(a)
            self.face((a[i], a[j], b[j], b[i]), mat, smooth)

    def cut_sheet(self, outer, holes, mat):
        rings = [outer, *holes]
        ids = [v for loop in rings for v in loop]
        xy = [Vector(self.points[i][:2]) for i in ids]
        local = {v: i for i, v in enumerate(ids)}
        edges = [(local[a], local[b]) for loop in rings for a, b in zip(loop,loop[1:]+loop[:1])]
        # Keep exactly the material between the outside and the punched outlines.
        # CDT's source-face coverage also handles the rounded panel corners.
        constraints = [[local[i] for i in loop] for loop in rings]
        _, _, tris, orig, _, coverage = delaunay_2d_cdt(xy, edges, constraints, 0, 1e-5)
        for tri, covered in zip(tris, coverage):
            if covered == [0]:
                self.face([ids[orig[i][0]] for i in tri], mat)

    def make(self, title):
        mesh = bpy.data.meshes.new(title)
        mesh.from_pydata(self.points, [], self.faces)
        for name in FINISH:
            mesh.materials.append(bpy.data.materials[name])
        mesh.polygons.foreach_set("material_index", self.slots)
        mesh.polygons.foreach_set("use_smooth", self.smooth)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        if any(not edge.is_manifold for edge in bm.edges):
            raise ValueError(title + " contains an open edge")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if bm.calc_volume() < .01:
            raise ValueError(title + " has no material thickness")
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        uv = mesh.uv_layers.new(name="UVMap")
        for face in mesh.polygons:
            axis = max(range(3), key=lambda i: abs(face.normal[i]))
            u, v = ((1, 2), (0, 2), (0, 1))[axis]
            for li in face.loop_indices:
                pt = mesh.vertices[mesh.loops[li].vertex_index].co
                uv.data[li].uv = (pt[u]/18, pt[v]/18)
        mesh.set_sharp_from_angle(angle=math.radians(47))
        obj = bpy.data.objects.new(title, mesh)
        bpy.data.collections[MODULE].objects.link(obj)
        return dict(object=title, module=MODULE, action="add")


def frame():
    geo = Metalwork()
    # The outside flange beds into the roof. The dark inboard edge is the
    # compressed seal behind the opening clearance, continuous around the hatch.
    sections = [(85,80,7.1,242.57), (85,80,7.1,242.40), (84.86,79.86,7.03,242.19),
                (84.12,79.12,6.7,241.84), (83.76,78.76,6.52,241.74),
                (82.12,77.12,5.7,241.74), (81.53,76.53,5.45,241.51),
                (81.02,76.02,5.23,241.45), (80.68,75.68,5.05,241.53),
                (80.42,75.42,4.94,241.82), (79.48,74.48,4.54,241.93),
                (79.48,74.48,4.54,242.24)]
    rings = [geo.loop(rounded(540,0,*row)) for row in sections]
    for i, ring in enumerate(rings):
        geo.join(ring, rings[(i+1)%len(rings)], 2 if 7 <= i <= 10 else 1)
    return geo.make("Crown access | captured perimeter and compression bead")


def lid():
    geo = Metalwork()
    features = []
    # Two dished pockets permit the pull rings to lie flush while leaving
    # fingertip room behind the bow. The long shallow beads stiffen the sheet.
    for y in (-22,22):
        features.append((563,y, [(12.0,8.4,3.6,241.20), (11.65,8.05,3.45,241.22),
            (11.27,7.67,3.32,241.47), (10.72,7.12,3.12,241.85),
            (10.10,6.50,2.88,242.08), (9.67,6.07,2.67,242.12)]))
    for y in (-17,17):
        features.append((532,y, [(43.0,4.6,2.20,241.20), (42.4,4.23,2.02,241.16),
            (41.4,3.71,1.80,241.01), (40.1,3.12,1.50,240.80),
            (38.8,2.4,1.15,240.70), (38.2,1.92,.92,240.68)]))
    top = geo.loop(rounded(540,0,80.65,75.65,5.15,241.20))
    holes = []
    for x,y,sections in features:
        rows = [geo.loop(rounded(x,y,*row)) for row in sections]
        holes.append(rows[0])
        for a,b in zip(rows,rows[1:]):
            geo.join(a,b,0)
        geo.face(rows[-1],0)
    geo.cut_sheet(top,holes,0)
    lip = top
    for w,h,r,z in ((80.91,75.91,5.28,241.23),(81.03,76.03,5.34,241.34),
                    (81.03,76.03,5.34,241.43)):
        nxt=geo.loop(rounded(540,0,w,h,r,z))
        geo.join(lip,nxt,0)
        lip=nxt
    # Offset the entire visible skin, not a flat cap across the back of the wells.
    n=len(geo.points)
    oldfaces=list(zip(geo.faces,geo.slots,geo.smooth))
    geo.points.extend([(x,y,z+.14) for x,y,z in geo.points[:n]])
    for ids,mat,sm in oldfaces:
        geo.face([i+n for i in reversed(ids)],mat,sm)
    geo.join(lip,[i+n for i in lip],0)
    # Two hooked edges engage the fixed back ledge opposite the pull rings.
    # Each tongue starts against the reverse of the actual sheet and finishes
    # above the inboard frame ledge, beneath the original ceiling subframe.
    for y in (-22,22):
        section=[(506.6,241.33),(504.6,241.33),(503.8,241.55),(503.2,242.19),
                 (502.8,242.29),(499.8,242.29),(499.8,242.43),(502.85,242.43),
                 (503.31,242.34),(503.97,241.72),(504.66,241.50),(506.6,241.50)]
        a,b=(geo.loop([(x,yy,z) for x,z in section]) for yy in (y-1.65,y+1.65))
        geo.face(a,3)
        geo.join(a,b,3,False)
        geo.face(b,3)
    return geo.make("Crown access | removable drawn skin with two recessed pulls")


def latch(y):
    geo=Metalwork()
    # A captive pull comprises its seated escutcheon and two pivot bosses.
    # The grip and tail pivot are one bent wire loop. Both ends enter the eyes.
    def oval_bar(a,b,r,mat):
        a,b=Vector(a),Vector(b)
        direction=(b-a).normalized()
        normal=direction.cross(Vector((0,0,1))).normalized()
        up=direction.cross(normal)
        loops=[]
        for center, rad in ((a,r*.84),(a+direction*.045,r),(b-direction*.045,r),(b,r*.84)):
            loops.append(geo.loop([tuple(center+rad*(normal*math.cos(math.tau*j/24)
                            +up*math.sin(math.tau*j/24))) for j in range(24)]))
        geo.face(loops[0],mat)
        for u,v in zip(loops,loops[1:]):
            geo.join(u,v,mat)
        geo.face(loops[-1],mat)
    # The axle runs through formed eyes anchored inside the drawn cup.
    for side in (-1,1):
        ey=y+side*1.87
        sections=[(2.35,1.16,.51,242.17),(2.35,1.16,.51,241.84),
                  (2.07,1.04,.49,241.58),(1.61,.97,.46,241.39)]
        rings=[geo.loop(rounded(565.92,ey,*row)) for row in sections]
        geo.face(rings[0],3)
        for a,b in zip(rings,rings[1:]):
            geo.join(a,b,3)
        geo.face(rings[-1],3)
    oval_bar((565.92,y-2.66,241.65),(565.92,y+2.66,241.65),.29,4)
    route=[(565.92,-1.74),(564.77,-2.05),(563.50,-2.28),(562.25,-2.22),
           (561.58,-2.04),(561.12,-1.71),(560.84,-1.23),(560.71,-.65),
           (560.68,0),(560.71,.65),(560.84,1.23),(561.12,1.71),(561.58,2.04),
           (562.25,2.22),(563.50,2.28),(564.77,2.05),(565.92,1.74)]
    loops=[]
    for i,(x,dy) in enumerate(route):
        lo,hi=route[max(0,i-1)],route[min(len(route)-1,i+1)]
        tangent=Vector((hi[0]-lo[0],hi[1]-lo[1])).normalized()
        norm=Vector((-tangent.y,tangent.x))
        z=241.63-.22*max(0,min(1,(565.92-x)/3.0))
        loops.append(geo.loop([(x+norm.x*.28*math.cos(math.tau*j/24),
                      y+dy+norm.y*.28*math.cos(math.tau*j/24),
                      z+.24*math.sin(math.tau*j/24)) for j in range(24)]))
    geo.face(loops[0],4)
    for a,b in zip(loops,loops[1:]):
        geo.join(a,b,4)
    geo.face(loops[-1],4)
    return geo.make("Crown access | "+("port" if y>0 else "starboard")+" folding pull and pivot")


def apply():
    return [frame(),lid(),latch(-22),latch(22)]
