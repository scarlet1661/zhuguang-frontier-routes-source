"""Refit the cockpit floor joint and the feet of its fixed trim on the MAIN733r1 sample.
Coordinates in the construction below are ship centimetres. Each exported mesh keeps
its original actor pivot. Only the final editable assembly uses ship-space placement.
"""
import hashlib
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector, geometry

sys.path.insert(0, str(Path(__file__).parent))
from ship_frames import lab, original, parts

evidence = lab / 'Automation/Evidence'
previous = evidence / 'CockpitReturn733r1'
formed_foot = '--formed-foot' in sys.argv
out = evidence / ('CockpitSill734r1' if formed_foot else 'CockpitSill734')
out.mkdir(exist_ok=True)
frame_id = 'part_01041'
profiles = []
stage_objects = []
lane_half_width = 122.75
lane_start, lane_end = 182.25, 629.4
track_start, track_end = 427.75, 430.6
guide_start, guide_end = 158.25, 535.0
top_z, bottom_z = 1.65, -.85


def save_json(name, data):
    (out / name).write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))


def point_local(p, origin):
    return ((p[0]-origin[0])/100, (origin[1]-p[1])/100, (p[2]-origin[2])/100)


def original_object(part_id):
    row = parts[part_id]
    obj = original(row)
    obj.data.materials[0] = bpy.data.materials[row['slots'][0]]
    return obj


def export(obj, part_id, points=(), directory=None):
    row = parts[part_id]
    asset_name = Path(row['fbx']).stem + '_' + part_id
    obj.name = asset_name
    mesh = obj.data
    mesh.calc_loop_triangles()
    assert all(t.area > 1e-12 for t in mesh.loop_triangles), asset_name
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(filepath=str((directory or out) / (asset_name+'.fbx')), use_selection=True,
        object_types={'MESH'}, axis_forward='-Y', axis_up='Z', apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_UNITS', mesh_smooth_type='OFF', bake_anim=False)
    profiles.append(dict(name=asset_name, slots=[m.name for m in mesh.materials],
                         triangles=len(mesh.loop_triangles), originCm=row['origin'],
                         inspectPoints=points))
    stage_objects.append((obj, row['origin']))
    return profiles[-1]


def close_trim_joints(obj):
    # Fill only the six missing quads in the 2.7 mm butt joints, using the
    # existing ring vertices. Preserve the released UVs and split normals.
    old = obj.data
    faces = [tuple(p.vertices) for p in old.polygons]
    added = []
    for band in (5, 6, 7):
        for k in (1, 23):
            a = 26*band+k
            indices = (a, a+1, a+27, a+26)
            neighbor = next(p for p in old.polygons if {a, a+26} <= set(p.vertices))
            if (a+26, a) in zip(neighbor.vertices, tuple(neighbor.vertices[1:])+(neighbor.vertices[0],)):
                indices = tuple(reversed(indices))
            added.append((indices, neighbor))
    mesh = bpy.data.meshes.new(old.name + ' without toe joint')
    mesh.from_pydata([tuple(v.co) for v in old.vertices], [], faces+[f for f,_ in added])
    for m in old.materials:
        mesh.materials.append(m)
    mesh.update()
    refs = list(old.polygons) + [neighbor for _,neighbor in added]
    for face, ref in zip(mesh.polygons, refs, strict=True):
        face.material_index, face.use_smooth = ref.material_index, ref.use_smooth
    normals = [tuple(n.vector) for n in old.corner_normals]
    for face, (_,neighbor) in zip(list(mesh.polygons)[len(faces):], added, strict=True):
        assert face.normal.dot(neighbor.normal) > .99
        normals.extend([tuple(face.normal)] * len(face.vertices))
    for old_uv in old.uv_layers:
        new_uv = mesh.uv_layers.new(name=old_uv.name)
        per_vertex = {}
        for loop in old.loops:
            uv = old_uv.data[loop.index].uv
            new_uv.data[loop.index].uv = uv
            per_vertex[loop.vertex_index] = tuple(uv)
        for loop in list(mesh.loops)[len(old.loops):]:
            new_uv.data[loop.index].uv = per_vertex[loop.vertex_index]
    mesh.normals_split_custom_set(normals)
    obj.data = mesh


class Surface:
    def __init__(self):
        self.points = []
        self.ids = {}
        self.faces = []
        self.materials = []

    def face(self, corners, normal, material=0):
        corners = list(dict.fromkeys(tuple(v) for v in corners))
        a,b,c = map(Vector,corners[:3])
        # Ship Y becomes negative Blender Y, so reflect the winding once.
        if (b-a).cross(c-a).dot(Vector(normal)) > 0:
            corners.reverse()
        ids = []
        for p in corners:
            if p not in self.ids:
                self.ids[p] = len(self.points)
                self.points.append(p)
            ids.append(self.ids[p])
        self.faces.append(ids)
        self.materials.append(material)

    def assign(self, obj, part_id, *extra_materials):
        old = obj.data
        base = parts[part_id]['origin']
        mesh = bpy.data.meshes.new(part_id + ' formed surface')
        mesh.from_pydata([point_local(v,base) for v in self.points], [], self.faces)
        mesh.materials.append(old.materials[0])
        for material in extra_materials:
            mesh.materials.append(bpy.data.materials.get(material) or bpy.data.materials.new(material))
        mesh.update()
        for p,index in zip(mesh.polygons,self.materials,strict=True):
            p.material_index = index
        # Transfer each source face's affine UV mapping. Cropping a tile must
        # not stretch its grain. The small paint inlays use the same UV density.
        for layer in old.uv_layers:
            dest = mesh.uv_layers.new(name=layer.name)
            for face in mesh.polygons:
                ref = max(old.polygons,key=lambda p: p.normal.dot(face.normal))
                xyz = [old.vertices[i].co for i in ref.vertices[:3]]
                uvw = [Vector((*layer.data[i].uv,0.0)) for i in ref.loop_indices[:3]]
                for i in face.loop_indices:
                    pos = mesh.vertices[mesh.loops[i].vertex_index].co
                    dest.data[i].uv = geometry.barycentric_transform(pos,*xyz,*uvw).xy
        obj.data = mesh


def walking_plate():
    xs = [lane_start, track_start, track_end, guide_end, lane_end]
    ys = [-lane_half_width, -90, -69.25, -66.75, 66.75, 69.25, 90, lane_half_width]
    slot_half_width = 110 if formed_foot else 90
    if formed_foot:
        ys = sorted(ys+[-slot_half_width, slot_half_width])
    cells = {}
    for i,(x0,x1) in enumerate(zip(xs,xs[1:])):
        for j,(y0,y1) in enumerate(zip(ys,ys[1:])):
            if x0 == track_start and -slot_half_width <= y0 and y1 <= slot_half_width:
                continue                 # leave the existing door track exposed
            inset = x1 <= guide_end and (y0,y1) in ((-69.25,-66.75),(66.75,69.25))
            cells[i,j] = int(inset)
    s = Surface()
    for (i,j),material in cells.items():
        x0,x1 = xs[i:i+2]
        y0,y1 = ys[j:j+2]
        q = [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
        top = [(x,y,top_z) for x,y in q]
        bottom = [(x,y,bottom_z) for x,y in q]
        s.face(top,(0,0,1),material)
        s.face(bottom,(0,0,-1))
        for edge,(di,dj) in enumerate(((0,-1),(1,0),(0,1),(-1,0))):
            if (i+di,j+dj) in cells:
                continue
            end = (edge+1)%4
            s.face([top[edge],top[end],bottom[end],bottom[edge]],(di,dj,0))
    if formed_foot:
        # A continuous recessed bed runs into the pockets; its ends are
        # out of the aisle. The moving leaf bottom is at +1.0 cm.
        z = .18
        for y0,y1 in zip(ys,ys[1:]):
            if y0 >= -slot_half_width and y1 <= slot_half_width:
                s.face([(track_start,y0,z),(track_end,y0,z),
                        (track_end,y1,z),(track_start,y1,z)],(0,0,1))
    return s


def form_pocket_reveal(part_id, front):
    # Extend the old jamb's return towards its own pocket, keeping the
    # exposed front, inside width, floor contact and rounded lip intact.
    row = parts[part_id]
    obj = original_object(part_id)
    mesh = obj.data
    ox,oy,oz = row['origin']
    old_points = [v.co.copy() for v in mesh.vertices]
    old_normals = [n.vector.copy() for n in mesh.corner_normals]
    slopes = []
    for v in mesh.vertices:
        x = ox + v.co.x*100
        t = (x-404.2)/3.2 if front else (453.8-x)/3.6
        t = max(0.0,min(1.0,t))
        delta = 5.1 if front else -6.9
        v.co.x += delta * t*t*(3-2*t)/100
        slopes.append(1 + abs(delta)*6*t*(1-t)/(3.2 if front else 3.6))
    for uv in mesh.uv_layers:
        for face in mesh.polygons:
            xyz = [old_points[i] for i in face.vertices[:3]]
            uvw = [Vector((*uv.data[i].uv,0)) for i in face.loop_indices[:3]]
            for i in face.loop_indices:
                pos = mesh.vertices[mesh.loops[i].vertex_index].co
                uv.data[i].uv = geometry.barycentric_transform(pos,*xyz,*uvw).xy
    for loop,n in zip(mesh.loops,old_normals,strict=True):
        n.x /= slopes[loop.vertex_index]
        n.normalize()
    mesh.update()
    mesh.normals_split_custom_set(old_normals)
    coords = [(ox+v.co.x*100,oy-v.co.y*100,oz+v.co.z*100) for v in mesh.vertices]
    xs = [p[0] for p in coords]
    assert min(abs(p[1]) for p in coords) >= 89.999
    assert abs((max(xs) if front else min(xs)) - (415.6 if front else 440.6)) < .01
    export(obj,part_id,[min(coords),max(coords)])


def crop_neighbor(part_id,y0,y1):
    obj = original_object(part_id)
    row = parts[part_id]
    x0,_,z0 = [round(v,2) for v in row['boundsMin']]
    x1,_,z1 = [round(v,2) for v in row['boundsMax']]
    q = [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
    s = Surface()
    top = [(x,y,z1) for x,y in q]
    bottom = [(x,y,z0) for x,y in q]
    s.face(top,(0,0,1))
    s.face(bottom,(0,0,-1))
    for j,n in enumerate(((0,-1,0),(1,0,0),(0,1,0),(-1,0,0))):
        k = (j+1)%4
        s.face([top[j],top[k],bottom[k],bottom[j]],n)
    s.assign(obj,part_id)
    export(obj,part_id,[top[0],top[2]])


def taper_existing_guide(part_id):
    row = parts[part_id]
    x0,y0,z0 = [round(v,2) for v in row['boundsMin']]
    _,y1,z1 = [round(v,2) for v in row['boundsMax']]
    s = Surface()
    for x_a,x_b,low,high in ((x0,guide_start,z0,z1),(guide_start,lane_start,top_z,top_z)):
        s.face([(x_a,y0,z1),(x_b,y0,high),(x_b,y1,high),(x_a,y1,z1)],(0,0,1))
        s.face([(x_a,y0,z0),(x_b,y0,low),(x_b,y1,low),(x_a,y1,z0)],(0,0,-1))
        for y,sign in ((y0,-1),(y1,1)):
            s.face([(x_a,y,z0),(x_b,y,low),(x_b,y,high),(x_a,y,z1)],(0,sign,0))
    s.face([(x0,y0,z0),(x0,y1,z0),(x0,y1,z1),(x0,y0,z1)],(-1,0,0))
    obj = original_object(part_id)
    s.assign(obj,part_id)
    export(obj,part_id,[(x0,y0,z1),(guide_start,y1,z1),(lane_start,y1,top_z)])


def main():
    bpy.ops.wm.open_mainfile(filepath=str(previous/'K01_CockpitFold.blend'))
    objects = list(bpy.context.scene.objects)
    stock = next(o for o in objects if not o.name.startswith('cockpit formed return'))
    for o in objects:
        if o != stock:
            close_trim_joints(o)
    bpy.context.view_layer.objects.active = stock
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.join()
    export(stock,frame_id)

    obj = original_object('part_00739')
    surface = walking_plate()
    surface.assign(obj,'part_00739','mat_0236')
    export(obj,'part_00739',[(lane_start,-lane_half_width,top_z),(lane_end,lane_half_width,top_z),
                              (track_start,-90,top_z),(track_end,90,top_z),(guide_end,69.25,top_z)])
    crop_neighbor('part_00732',-229.4,-lane_half_width-.8)
    crop_neighbor('part_00733',lane_half_width+.8,169.4)
    crop_neighbor('part_00740',lane_half_width+.8,272.75)
    for key in ('part_02330','part_02331'):
        taper_existing_guide(key)
    if formed_foot:
        for key in ('part_01006','part_01028','part_01000','part_01022'):
            form_pocket_reveal(key,key in ('part_01006','part_01028'))
    for ob,origin in stage_objects:
        ob.location = (origin[0]/100,-origin[1]/100,origin[2]/100)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'K01_CockpitSill.blend'))
    design = json.loads((previous/'design.json').read_bytes())
    save_json('profiles.json',profiles)
    save_json('design.json',dict(originCm=parts[frame_id]['origin'],cornerInspectPoints=design['cornerInspectPoints'],
        source=previous.name,sourceSha256=hashlib.sha256((previous/'K01_CockpitFold.blend').read_bytes()).hexdigest(),
        deckTopCm=top_z,plateExtentCm=[lane_start,lane_end,-lane_half_width,lane_half_width],
        trackOpenCm=[track_start,track_end,-110,110] if formed_foot else [track_start,track_end,-90,90],
        trackBedZCm=.18 if formed_foot else 0,pocketEdgesXCm=[415.6,440.6] if formed_foot else [410.5,447.5],
        guideFaceHeightAboveDeckCm=0,oldGuideHeightCm=4.25-top_z,
        trimJointsClosed=4,installed=False))
    print('Exported',[(r['name'],r['triangles']) for r in profiles])


if __name__=='__main__':
    main()

