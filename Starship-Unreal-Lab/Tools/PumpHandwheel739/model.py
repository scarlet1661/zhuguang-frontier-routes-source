"""Build the selected B wheel in centimetres about the existing K-01 valve pivot."""
import hashlib
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np

LAB = Path(__file__).resolve().parents[2]
OUT = LAB / 'Automation/Evidence/PumpHandwheel739'
sys.dont_write_bytecode = True
sys.path.insert(0, str(LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-K01-03-service-tools-v1/source-p0'))
from fbx_raw import model_mesh

CENTER = np.array([-810., -169., 136.])
FBX = LAB / 'SourceData/FBX/batch_009.fbx'
PIPE = model_mesh(str(FBX), 'part_01701')
PIPE_TRI = (np.array(PIPE['vertices']) * [100, -100, 100])[np.array(PIPE['polygons'])]


def pipe_front(x, z):
    """Intersect the installed pipe at this foot-ring point along the stem axis."""
    x, z = x + CENTER[0], z + CENTER[2]
    hits = []
    for tri in PIPE_TRI:
        xx, zz = tri[:, 0], tri[:, 2]
        if xx.min() <= x <= xx.max() and zz.min() <= z <= zz.max():
            system = np.vstack([xx, zz, np.ones(3)])
            if abs(np.linalg.det(system)) < 1.e-6:
                continue
            weights = np.linalg.solve(system, [x, z, 1.])
            if min(weights) >= -1.e-6:
                hits.append(float(weights @ tri[:, 1]) - CENTER[1])
    assert hits, (x, z)
    return max(hits)


class Geometry:
    def __init__(self, name):
        self.name = name
        self.vertices, self.faces, self.styles, self.slots = [], [], [], []

    def loft(self, rings, material, *, loop=False, smooth=True):
        if material not in self.slots:
            self.slots.append(material)
        start, width = len(self.vertices), len(rings[0])
        assert all(len(ring) == width for ring in rings)
        for ring in rings:
            self.vertices.extend(ring)
        def face(ids, rounded):
            self.faces.append(tuple(start + i for i in ids))
            self.styles.append((self.slots.index(material), rounded))
        for k in range(len(rings) if loop else len(rings)-1):
            a, b = k*width, (k+1) % len(rings)*width
            for i in range(width):
                j = (i+1) % width
                face((a+i, a+j, b+j, b+i), smooth)
        if not loop:
            face(range(width-1, -1, -1), False)
            face(range((len(rings)-1)*width, len(rings)*width), False)

    def round_part(self, profile, segments, material, *, loop=False, smooth=True, phase=0.):
        rings = [[(r*math.sin(a), y, r*math.cos(a)) for a in
                  (phase + i*math.tau/segments for i in range(segments))] for r,y in profile]
        self.loft(rings, material, loop=loop, smooth=smooth)

    def export(self):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata([(x/100, -y/100, z/100) for x,y,z in self.vertices], [], self.faces)
        for slot in self.slots:
            mat = bpy.data.materials.get(slot) or bpy.data.materials.new(slot)
            mesh.materials.append(mat)
        for poly, (index, smooth) in zip(mesh.polygons, self.styles, strict=True):
            poly.material_index, poly.use_smooth = index, smooth
        # Correct each closed shell after the reflection from ship axes to Blender.
        bm = bmesh.new()
        bm.from_mesh(mesh)
        assert all(edge.is_manifold for edge in bm.edges)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        uv = mesh.uv_layers.new(name='UVMap')
        for poly in mesh.polygons:
            axis = max(range(3), key=lambda i: abs(poly.normal[i]))
            a,b = [i for i in range(3) if i != axis]
            for i in poly.loop_indices:
                p = mesh.vertices[mesh.loops[i].vertex_index].co
                uv.data[i].uv = (p[a]*4, p[b]*4)
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(obj)
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        mod = obj.modifiers.new('FBX triangles', 'TRIANGULATE')
        bpy.ops.object.modifier_apply(modifier=mod.name)
        obj.data.calc_loop_triangles()
        path = OUT/(self.name+'.fbx')
        bpy.ops.export_scene.fbx(filepath=str(path), use_selection=True, object_types={'MESH'},
            axis_forward='-Y', axis_up='Z', apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS',
            mesh_smooth_type='FACE', add_leaf_bones=False, bake_anim=False, path_mode='AUTO')
        return dict(triangles=len(obj.data.loop_triangles), slots=self.slots,
                    bounds=[list(map(float, fn(self.vertices,axis=0))) for fn in (np.min,np.max)],
                    sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def wheel():
    g = Geometry('SM_K01_C02_HandwheelB')
    # A continuous casting with three tapered arms and round roots. In the
    # isolated service pose the existing valve rotates -45 degrees about +Y.
    stations = [(0,11.00),(5.1,11.),(7.1,8.3),(12.5,4.8),
                (19,3.62),(30,2.84),(45,2.55),(60,2.49)]
    samples = {}
    for offset in (45.,165.,285.):
        for angle,r in stations:
            for a in (offset-angle,offset+angle):
                samples[round(a%360,3)] = r
    outline = sorted(samples.items())
    def profile(mode):
        points = []
        for angle, outer in outline:
            a = math.radians(angle)
            s,c = math.sin(a),math.cos(a)
            bore = .76/max(abs(s),abs(c))
            y = -2.36 + 2.46*((outer-2.49)/(11.-2.49))**.95
            rings = [(bore,-3.28),(1.80,-3.28),(2.13,-3.07),
                     (outer-.12,y-.52),(outer,y-.34),(outer,y+.27),
                     (outer-.12,y+.43),(2.02,-1.31),(1.82,-1.11),(bore,-1.11)]
            r,d = rings[mode]
            points.append((r*s,d,r*c))
        return points
    g.loft([profile(i) for i in range(10)],'mat_0000',loop=True)
    # The round stem enters the packing; the short square drive seats inside
    # the broached hub. Its visible end and the retaining nut turn with the wheel.
    g.round_part([(.70,-8.50),(.76,-8.40),(.76,-3.68)],12,'mat_0238')
    g.round_part([(1.00,-3.76),(1.00,-1.06)],4,'mat_0238',smooth=False,phase=math.pi/4)
    g.round_part([(.74,-1.14),(.77,-1.05),(1.24,-1.05),(1.29,-.99),
                  (1.29,-.82),(1.24,-.76),(.74,-.76)],14,'mat_0238',loop=True)
    g.round_part([(1.02,-.78),(1.15,-.66),(1.15,.07),(1.01,.18)],
                 6,'mat_0003',smooth=False,phase=math.pi/6)
    g.round_part([(.54,.14),(.54,.39),(.45,.48)],12,'mat_0238')
    return g


def gland():
    g = Geometry('SM_K01_C02_ValveGlandB')
    angles = [i*math.tau/20 for i in range(20)]
    def seated(radius, rise):
        out = []
        for a in angles:
            x,z = radius*math.sin(a),radius*math.cos(a)
            out.append((x,pipe_front(x,z)+rise,z))
        return out
    def plane(r,y):
        return [(r*math.sin(a),y,r*math.cos(a)) for a in angles]
    # Close against the actual pipe bend, including its local change of direction.
    # The hidden back and central bore remain inside the pipe at the rim.
    g.loft([seated(3.18,-.16),seated(3.24,.12),seated(3.15,.49),
            plane(2.83,-10.16),plane(2.48,-9.91),plane(2.18,-9.60),
            plane(2.13,-8.87),plane(1.90,-8.68),plane(.84,-8.68),
            seated(.84,-.16)],'mat_0003',loop=True)
    g.round_part([(.83,-8.78),(1.71,-8.78),(1.79,-8.65),(1.79,-7.77),
                  (1.63,-7.58),(1.00,-7.58),(.83,-7.75)],12,'mat_0238',loop=True,smooth=False)
    return g


def main():
    OUT.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    meshes = {p.name:p.export() for p in (wheel(),gland())}
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'C02-handwheel-B.blend'),compress=True)
    (OUT/'geometry.json').write_text(json.dumps(meshes,indent=2)+'\n',encoding='utf8')
    (OUT/'fit.json').write_text(json.dumps(dict(centerShipCm=CENTER.tolist(),gripDiameterCm=24,
        existingRim='part_01720',rotationDegrees=[0,-45],pipe='part_01701',
        pipeSurfaceBehindPivotCm=round(-pipe_front(0,0),3),glandFootEmbedCm=.16,
        glandFrontY=-7.58,hubRearY=-3.28,stemRadiusCm=.76,boreRadiusCm=.83,
        exposedStemApproxCm=4.3,retainingNutAcrossFlatsCm=round(2*1.15*math.cos(math.pi/6),2)),
        indent=2)+'\n',encoding='utf8')
    print(meshes)


if __name__ == '__main__':
    main()
