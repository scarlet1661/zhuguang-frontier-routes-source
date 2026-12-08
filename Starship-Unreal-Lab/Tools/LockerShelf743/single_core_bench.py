"""Isolated K-01 drawer revision. Retain the stock C-02 as the only removable item."""
import json
from math import atan2, cos, hypot, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector, geometry
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
sys.path.insert(0, str(HERE))
from model import inside

STUDY = LAB / "Automation/Evidence/K01LockerShelfStudy/concepts/filter-service-options"
SOURCE = STUDY / "A-service-detail-p1/K01-A-filter-service.blend"
OUT = STUDY / "A-single-core-service-bench"
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(SOURCE), load_ui=False)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
scene.frame_set(1)

# Deliberately keep an allowlist. The old wet housing, its latches, seats, windows,
# pressure takeoffs and their animation do not enter the new scene.
retained = {
    "Cabinet base skin", "Cabinet side return", "Rear chassis seam", "U-notched front crossmember",
    "Folded sides of receiver", "Exposed folded lead-in lip", "Replaceable mouth wear shoe",
    "Mouth shoe retaining screw", "Fixed folded channel", "Intermediate ball track",
    "Inner runner and drawer bracket", "Runner stop at rear", "Telescopic intermediate runners",
    "Sliding display and storage saddle", "Sliding screen carrier", "Display bonded gasket",
    "Flush display", "Recessed carrier fixing", "Hollow locating sleeve", "SM_K01_C02_Saddle",
    "C-02 spare - toggle for loaded drawer", "Laminated rolling screen flex", "Copper trace on flex",
    "Fixed flex strain relief", "Travelling flex plug", "Harness clamp", "Large window",
    "Warm wall reflection", "Front fill", "Studio bench", "Inspection camera",
}
dry_parts = {
    "Inset pressure sensor body": "Display junction housing",
    "Sensor bearing flange": "Display junction mounting flange",
    "Dry module cover seal": "Junction cover gasket",
    "Sealed cover screw": "Junction cover screw",
    "Captive sensor fixing": "Junction mounting screw",
    "Transducer electrical plug": "Display harness plug",
    "Transducer harness": "Fixed screen harness",
}
for obj in list(scene.objects):
    base = obj.name.rsplit(".", 1)[0]
    if base in dry_parts:
        obj.name = dry_parts[base] + obj.name[len(base):]
    elif base not in retained:
        bpy.data.objects.remove(obj, do_unlink=True)

stock = scene.objects["C-02 spare - toggle for loaded drawer"]
stock.name = "C-02 - removable pump core"
stock.hide_set(False)
stock.hide_render = False
drawer = scene.objects["Sliding display and storage saddle"]
sleeve = scene.objects["Hollow locating sleeve"]
screen = scene.objects["Sliding screen carrier"]
cam = scene.camera
panel = bpy.data.materials["Graphite painted sheet"]
steel = bpy.data.materials["Satin nickel"]
rubber = bpy.data.materials["Rubber bearing pads"]
alloy = bpy.data.materials["Machined aluminium"]


def mesh(name, vertices, faces, material):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    data.materials.append(material)
    return obj


def circle(x, y, radius, n=48):
    return [(x + radius*cos(tau*i/n), y + radius*sin(tau*i/n)) for i in range(n)]


def rounded(corners, stop):
    points = []
    for i, point in enumerate(corners):
        a, b, c = Vector(corners[i-1]), Vector(point), Vector(corners[(i+1) % len(corners)])
        distance = min(stop, .44*(a-b).length, .44*(c-b).length)
        start, end = b + (a-b).normalized()*distance, b + (c-b).normalized()*distance
        for j in range(7):
            t = j / 6
            points.append(tuple((1-t)**2*start + 2*(1-t)*t*b + t*t*end))
    return points


def capsule(a, b, radius):
    angle = atan2(b[1] - a[1], b[0] - a[0])
    points = []
    for center, start in ((b, angle-pi/2), (a, angle+pi/2)):
        for j in range(13):
            t = start + pi*j/12
            points.append((center[0]+radius*cos(t), center[1]+radius*sin(t)))
    return points


class Sheet:
    def __init__(self):
        self.vertices, self.faces, self.lookup = [], [], {}

    def vertex(self, p):
        key = tuple(round(v, 5) for v in p)
        if key not in self.lookup:
            self.lookup[key] = len(self.vertices)
            self.vertices.append(key)
        return self.lookup[key]

    def ring(self, outline, level):
        return [self.vertex((x, y, level(x, y))) for x, y in outline]

    def band(self, outer, inner):
        for i in range(len(outer)):
            j = (i+1) % len(outer)
            self.faces.append((outer[i], outer[j], inner[j], inner[i]))

    def plane(self, outline, holes, level, seeds=()):
        vertices, edges = [], []
        for loop in (outline, *holes):
            offset = len(vertices)
            vertices.extend(Vector(p) for p in loop)
            edges.extend((offset+i, offset+(i+1) % len(loop)) for i in range(len(loop)))
        vertices.extend(Vector(p) for p in seeds)
        coords, _, faces, *_ = geometry.delaunay_2d_cdt(vertices, edges, [], 0, 1e-5)
        for ids in faces:
            x = sum(coords[i].x for i in ids) / len(ids)
            y = sum(coords[i].y for i in ids) / len(ids)
            if inside(x, y, outline) and not any(inside(x, y, hole) for hole in holes):
                self.faces.append(tuple(self.vertex((*coords[i], level(*coords[i]))) for i in ids))


def z_at(z):
    return lambda x, y: z


def wall(obj, thickness, bevel):
    solid = obj.modifiers.new("Formed sheet thickness", "SOLIDIFY")
    solid.thickness = thickness
    edge = obj.modifiers.new("Broken sheet edges", "BEVEL")
    edge.width, edge.segments = bevel, 3
    obj.modifiers.new("Face normals", "WEIGHTED_NORMAL")


def tube(name, points, radius, bore, material):
    """Swept annulus in the Y/Z plane, open all the way through both ends."""
    n = 40
    centers = [Vector(p) for p in points]
    verts, faces = [], []
    radii = (radius, bore)
    for k, r in enumerate(radii):
        for j, center in enumerate(centers):
            tangent = (centers[min(len(centers)-1, j+1)] - centers[max(0, j-1)]).normalized()
            side = Vector((1, 0, 0))
            transverse = tangent.cross(side)
            for i in range(n):
                verts.append(center + r*(cos(tau*i/n)*side + sin(tau*i/n)*transverse))
        offset = k*n*len(centers)
        for j in range(len(centers)-1):
            for i in range(n):
                a = offset + j*n+i
                b = offset + j*n+(i+1) % n
                face = (a, b, b+n, a+n)
                faces.append(face if k == 0 else tuple(reversed(face)))
    inner = len(centers)*n
    for i in range(n):
        j = (i+1) % n
        front = (j, i, inner+i, inner+j)
        faces.append(front)
        faces.append(tuple(v+(len(centers)-1)*n for v in reversed(front)))
    ob = mesh(name, verts, faces, material)
    for poly in ob.data.polygons[:-2*n]:
        poly.use_smooth = True
    return ob


def cable(name, coordinates, radius, material):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth, curve.bevel_resolution = radius, 3
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(coordinates)-1)
    for p, v in zip(spline.bezier_points, coordinates):
        p.co = v
        p.handle_left_type = p.handle_right_type = "AUTO"
    ob = bpy.data.objects.new(name, curve)
    scene.collection.objects.link(ob)
    curve.materials.append(material)
    return ob


mouth = [(-4.95, -13), (-4.67, -12.57), (-4.5, -11.75)]
slot = mouth + [(4.5*cos(pi-pi*i/72), 4.5*sin(pi-pi*i/72)) for i in range(73)]
slot += [(-x, y) for x, y in reversed(mouth)]
outline = [(-32, -13), *slot, (12, -13), (12, 16), (-32, 16)]
dry_aperture = [(6.34, 1.48), (10.14, 1.48), (10.14, 6), (9.42, 6.72), (6.34, 6.72)]
bay = rounded([(-28.1,-10.25),(-11.2,-10.25),(-6.28,-6.4),(-6.28,5.2),
               (-9.1,11.75),(-22.1,11.75),(-29.25,8.45),(-30.12,5.8),(-30.12,-7.75)], 1.0)
dx, dy = -10.72, 6.58


def floor(x, y):
    return -2.0 + .053*hypot(x-dx, y-dy)


sheet = Sheet()
sheet.plane(outline, [bay, dry_aperture], z_at(.32))
prev = sheet.ring(bay, z_at(.32))
for contract, drop in ((.06,.018), (.20,.12), (.46,.46), (.77,.80), (.93,.976), (1,1)):
    bed = [(x+(-18.0-x)*.115*contract, y+(.6-y)*.153*contract) for x, y in bay]
    ring = sheet.ring(bed, lambda x,y: .32+(floor(x,y)-.32)*drop)
    sheet.band(prev, ring)
    prev = ring

# Draw the two low stiffening beads out of this very sheet. No panel seam,
# screw heads or lift lip outlines an apparent service item.
beads = [((-26.8,-4.75), (-16.55,.10)), ((-26.1,2.45), (-18.0,5.02))]
drain = circle(dx, dy, 1.24)
holes = [drain, *[capsule(*pair,.58) for pair in beads]]
seeds = [(x,y) for x in range(-27,-8,3) for y in range(-7,11,3)
         if inside(x,y,bed) and not any(inside(x,y,h) for h in holes)]
sheet.plane(bed, holes, floor, seeds)
for pair in beads:
    prev = sheet.ring(capsule(*pair,.58), floor)
    for radius, rise in ((.49,.018), (.39,.095), (.29,.19), (.19,.23)):
        top = capsule(*pair, radius)
        level = lambda x,y,rise=rise: floor(x,y)+rise
        ring = sheet.ring(top, level)
        sheet.band(prev, ring)
        prev = ring
    sheet.plane(top, [], level)
prev = sheet.ring(drain, floor)
for radius, height in ((1.03,-1.98),(.87,-2.10),(.74,-2.35),(.74,-2.73)):
    ring = sheet.ring(circle(dx,dy,radius), z_at(height))
    sheet.band(prev, ring)
    prev = ring

satin = bpy.data.materials.new("Single pressing - satin corrosion-resistant steel")
satin.diffuse_color = (.245,.265,.264,1)
satin.use_nodes = True
bs = satin.node_tree.nodes.get("Principled BSDF")
bs.inputs["Base Color"].default_value = satin.diffuse_color
bs.inputs["Metallic"].default_value = .78
bs.inputs["Roughness"].default_value = .355
bs.inputs["Anisotropic"].default_value = .30
tray = mesh("Fixed one-piece drip deck with rolled beads and drain throat",sheet.vertices,sheet.faces,satin)
for poly in tray.data.polygons:
    poly.use_smooth = True
wall(tray, .095, .025)

pipe_path = [(dx, dy, -2.70)]
for i in range(17):
    a = pi*i/32
    pipe_path.append((dx,dy+.98*(1-cos(a)),-3.02-.98*sin(a)))
pipe_path.append((dx,16.62,-4.12))
pipe = tube("Permanent drain elbow - open rear outlet",pipe_path,.83,.70,steel)

# Through-penetrations belong to the new fixed rear wall. The screen cable has
# its own grommet on the dry side, separate from the single liquid outlet.
rear = Sheet()
rear.plane([(-32.3,-5.32),(12.60,-5.32),(12.60,1.48),(-32.3,1.48)],
           [circle(dx,-4.12,.86),circle(8.76,.67,.36)],z_at(0))
bulkhead = mesh("Rear bulkhead - one drain and one dry cable",
                [(x,15.88,z) for x,z,_ in rear.vertices],rear.faces,panel)
wall(bulkhead,.43,.035)
tube("Drain bulkhead ferrule",[(dx,15.77,-4.12),(dx,16.46,-4.12)],1.03,.835,alloy)
tube("Dry loom bulkhead grommet",[(8.76,15.68,.67),(8.76,16.51,.67)],.48,.232,rubber)
cable("Short fixed loom to rear of cabinet",[(8.35,6.44,.81),(8.35,9.3,.81),
      (8.76,12.3,.68),(8.76,16.6,.67)],.218,rubber)
tube("Display junction sleeve",[(8.35,6.45,.81),(8.35,7.20,.81)],.323,.20,rubber)
lid = Sheet()
lid.plane([(6.50,1.64),(9.98,1.64),(9.98,5.92),(9.36,6.56),(6.50,6.56)],[],z_at(1.12))
cover = mesh("Sealed display cable junction cover",lid.vertices,lid.faces,panel)
wall(cover,.46,.048)

gutter = Sheet()
gutter.plane(rounded([(-5.12,-13),(5.12,-13),(5.12,4.95),(-5.12,4.95)],.45),[],z_at(-2.76))
guide_floor = mesh("Lower wall below socket guide",gutter.vertices,gutter.faces,panel)
wall(guide_floor,.21,.04)

# Only the original pump core leaves its cradle. All other servicing furniture
# is stationary. Reuse the previous drawer, runner and flex animation directly.
stock.animation_data_clear()
for frame, height in ((1,4.25),(23,4.25),(39,15.1),(53,15.1),(69,4.25),(96,4.25)):
    stock.location.z = height
    stock.keyframe_insert(data_path="location", index=2, frame=frame)
scene.timeline_markers.clear()
for frame, label in ((1,"收起"),(21,"拉出屏幕与泵芯托座"),(39,"取起唯一的 C-02 泵芯"),
                     (69,"放回托座"),(92,"推回到位")):
    scene.timeline_markers.new(label,frame=frame)
scene.frame_start,scene.frame_end,scene.render.fps=1,96,16


def world_bvh(obj):
    obj = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = obj.to_mesh()
    try:
        return BVHTree.FromPolygons([obj.matrix_world @ v.co for v in me.vertices],
                                    [p.vertices[:] for p in me.polygons])
    finally:
        obj.to_mesh_clear()


def verify():
    fixture = [tray, pipe, guide_floor, cover, bulkhead]
    fixed_trees = [world_bvh(ob) for ob in fixture]
    for frame in (1,9,15,21,31,39,53,64,69,83,92):
        scene.frame_set(frame)
        for moving in (sleeve,screen,stock):
            tree = world_bvh(moving)
            for fixed, other in zip(fixture,fixed_trees):
                assert not tree.overlap(other), (frame,moving.name,fixed.name)
    scene.frame_set(21)
    assert abs(drawer.location.y+26.5) < .001
    surface = fixed_trees[0]
    assert surface.ray_cast(Vector((dx,dy,4)),Vector((0,0,-1)),8)[0] is None
    samples = [(-25,-6),(-21,-3),(-18,.4),(-14,3.3),(-12,5.0)]
    grades = [surface.ray_cast(Vector((x,y,3)),Vector((0,0,-1)),8)[0].z for x,y in samples]
    assert all(a>b for a,b in zip(grades,grades[1:])), grades
    assert all(z1>=z2 for (_,_,z1),(_,_,z2) in zip(pipe_path,pipe_path[1:]))
    assert pipe_path[-1][1]>16.31
    scene.frame_set(1)
    pilot = sleeve.evaluated_get(bpy.context.evaluated_depsgraph_get())
    radius = max(abs((pilot.matrix_world @ Vector(p)).x) for p in pilot.bound_box)
    gap = 4.5-radius
    assert gap > .28
    return {"units":"cm", "removable":["original C-02 pump core"],"secondaryCartridge":False,
            "drawerStroke":26.5,"guideSideGap":round(gap,3),"drainBore":1.4,
            "deckToDrainSampleZ":[round(v,3) for v in grades],"drainOutletRearY":16.62,
            "scope":"Local Blender moving drawer, fixed drip deck, sleeve, core and bulkhead",
            "shippingTested":False}


def view(loc,look,width):
    cam.location = loc
    cam.rotation_euler = (Vector(look)-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.ortho_scale = width


def still(name):
    scene.render.filepath = str(OUT/(name+".png"))
    bpy.ops.render.render(write_still=True)


def fit_motion_camera():
    # A closed, loaded drawer puts the handle higher in frame than the open
    # work position. Fit the whole travel in a single orthographic shot.
    items = [stock,screen,scene.objects["Cabinet base skin"],
             scene.objects["SM_K01_C02_Saddle"],bulkhead]
    points = []
    for frame in (1,21,39,69):
        scene.frame_set(frame)
        inverse = cam.matrix_world.inverted()
        for obj in items:
            points.extend(inverse @ obj.matrix_world @ Vector(p) for p in obj.bound_box)
    xmin,xmax = min(p.x for p in points), max(p.x for p in points)
    ymin,ymax = min(p.y for p in points), max(p.y for p in points)
    cam.location += cam.matrix_world.to_quaternion() @ Vector(((xmin+xmax)/2,(ymin+ymax)/2,0))
    cam.data.ortho_scale = 1.10*max(xmax-xmin,(ymax-ymin)*1.6)


fit = verify()
(OUT/"fit.json").write_text(json.dumps(fit,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
bpy.data.orphans_purge(do_recursive=True)
scene.render.engine="CYCLES"
scene.cycles.device="CPU"
scene.cycles.samples=22
scene.cycles.use_denoising=True
scene.render.threads_mode,scene.render.threads="FIXED",6
scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=1440,900,100
scene.render.image_settings.file_format="PNG"
hero = ((24,-80,65),(-9,-9.5,6.1),74.0)
scene.frame_set(21)
view(*hero)
fit_motion_camera()
scene.frame_set(21)
scene.render.filepath="//"
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"K01-single-core-service-bench.blend"),compress=True)
if "check" not in sys.argv:
    view(*hero)
    still("01-open-with-C02")
    stock.hide_render=True
    view((12,-67,53),(-9.9,-10.3,1.2),63.5)
    still("02-after-taking-C02")
    view((-32,-38,42),(-11.7,.5,-.20),38.5)
    still("03-stamped-deck-and-guide")
