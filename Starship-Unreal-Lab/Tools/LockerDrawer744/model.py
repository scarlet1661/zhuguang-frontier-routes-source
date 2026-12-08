"""Export the approved single-core drawer, in its closed pose, by moving assembly."""
import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


LAB = Path(__file__).resolve().parents[2]
OUT = LAB / 'Automation/Evidence/LockerDrawer744'
SOURCE = LAB / 'Automation/Evidence/K01LockerShelfStudy/concepts/filter-service-options/A-single-core-service-bench/K01-single-core-service-bench.blend'
PREFIX = 'SM_K01_C02_'
assert Path(bpy.data.filepath).resolve() == SOURCE.resolve()
scene = bpy.context.scene
scene.frame_set(1)
deps = bpy.context.evaluated_depsgraph_get()
study_materials = {}
reports = {}
(OUT/'fbx').mkdir(parents=True, exist_ok=True)


def finish(name):
    material = bpy.data.materials[name]
    bsdf = material.node_tree.nodes.get('Principled BSDF')
    key = ''.join(w.capitalize() for w in name.replace('-', ' ').split())
    study_materials[key] = dict(color=list(bsdf.inputs['Base Color'].default_value)[:3],
                                metallic=bsdf.inputs['Metallic'].default_value,
                                roughness=bsdf.inputs['Roughness'].default_value)
    return key


class Assembly:
    def __init__(self, name):
        self.name = PREFIX+name
        self.vertices, self.faces, self.materials, self.indices, self.normals = [], [], [], [], []

    def triangle(self, vertices, normals, material):
        if material not in self.materials:
            self.materials.append(material)
        self.faces.append(vertices)
        self.indices.append(self.materials.index(material))
        self.normals.extend(normals)

    def append(self, obj):
        ev = obj.evaluated_get(deps)
        mesh = ev.to_mesh()
        mesh.calc_loop_triangles()
        transform = ev.matrix_world
        normal_transform = transform.to_3x3().inverted().transposed()
        base = len(self.vertices)
        self.vertices.extend(tuple(transform @ v.co) for v in mesh.vertices)
        for t in mesh.loop_triangles:
            loops = list(t.loops)
            if transform.to_3x3().determinant() < 0:
                loops.reverse()
            normals = [(normal_transform @ mesh.corner_normals[j].vector).normalized() for j in loops]
            self.triangle(tuple(base+mesh.loops[j].vertex_index for j in loops),
                          normals, finish(mesh.materials[t.material_index].name))
        ev.to_mesh_clear()

    def write(self, y_anchor=0):
        # Export metres using the same handedness conversion as the installed C-02.
        # Study x points right in the open cabinet, native cabin -X points right.
        coords = [(-x*.01, -(y-y_anchor)*.01, z*.01) for x,y,z in self.vertices]
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(coords, [], self.faces)
        me.update()
        ob = bpy.data.objects.new(self.name, me)
        scene.collection.objects.link(ob)
        for key in self.materials:
            me.materials.append(bpy.data.materials.get(key) or bpy.data.materials.new(key))
        for p, i in zip(me.polygons, self.indices, strict=True):
            p.material_index = i
            p.use_smooth = True
        if self.normals:
            me.normals_split_custom_set([(-n.x,-n.y,n.z) for n in self.normals])
        uv = me.uv_layers.new(name='UVMap')
        for p in me.polygons:
            normal = p.normal
            a,b = [i for i in range(3) if i != max(range(3), key=lambda j: abs(normal[j]))]
            for j in p.loop_indices:
                co = me.vertices[me.loops[j].vertex_index].co
                uv.data[j].uv = (co[a],co[b])
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        dest = OUT/'fbx'/(self.name+'.fbx')
        bpy.ops.export_scene.fbx(filepath=str(dest), use_selection=True, object_types={'MESH'},
                                 axis_forward='-Y', axis_up='Z', apply_unit_scale=True,
                                 apply_scale_options='FBX_SCALE_UNITS', mesh_smooth_type='OFF', bake_anim=False)
        ue = [(-x,y-y_anchor,z) for x,y,z in self.vertices]
        reports[self.name] = dict(slots=self.materials, triangles=len(self.faces),
                                  bounds=[[f(p[i] for p in ue) for i in range(3)] for f in (min,max)],
                                  yAnchorCm=y_anchor, sha256=hashlib.sha256(dest.read_bytes()).hexdigest())


def export_drawer():
    groups = {s:Assembly(s) for s in ('DripDeck','ScreenDrawer','MiddleRails')}
    flex_objects = []
    for obj in list(scene.objects):
        if obj.type not in {'CURVE','MESH'} or obj.name in {'C-02 - removable pump core','Studio bench'}:
            continue
        if obj.name.startswith(('Laminated rolling screen flex','Copper trace on flex')):
            flex_objects.append(obj)
            continue
        parent = obj.parent.name if obj.parent else ''
        key = {'':'DripDeck', 'Sliding display and storage saddle':'ScreenDrawer',
               'Telescopic intermediate runners':'MiddleRails'}[parent]
        groups[key].append(obj)

    # Split the authored constant-length ribbon into two straight runs and a returning
    # bend. Scaling the runs about their plugs reproduces the authored shape keys
    # continuously, with no per-frame procedural mesh or material updates.
    scene.unit_settings.scale_length = 1.0
    for group in groups.values():
        group.write()
    flex = [Assembly(n) for n in ('FlexLower','FlexTurn','FlexUpper')]
    assert len(flex_objects)==3
    for obj in flex_objects:
        mesh = obj.data
        rows = [[tuple(mesh.vertices[2*i+j].co) for j in range(2)] for i in range(len(mesh.vertices)//2)]
        for k,(i0,i1) in enumerate(((0,1),(1,len(rows)-2),(len(rows)-2,len(rows)-1))):
            a = flex[k]
            start = len(a.vertices)
            section = rows[i0:i1+1]
            for pair in section:
                a.vertices.extend(pair)
            slot = finish(mesh.materials[0].name)
            for i in range(len(section)-1):
                j=start+2*i
                for tri in ((j,j+1,j+3),(j,j+3,j+2)):
                    x,y,z=[Vector(a.vertices[n]) for n in tri]
                    normal=(y-x).cross(z-x).normalized()
                    a.triangle(tri, [normal]*3, slot)
    for a,y in zip(flex,(-9.65,12.17,-6.40)):
        a.write(y)
    out=dict(source=str(SOURCE),sourceSha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
             materials=study_materials, meshes=reports)
    (OUT/'geometry.json').write_text(json.dumps(out,indent=2),encoding='utf8')
    print('NATIVE DRAWER INPUT',[(k,v['triangles']) for k,v in reports.items()],flush=True)


if __name__ == '__main__':
    export_drawer()
