"""Make the two handed B2 flanges and the six fasteners on each. Dimensions in ship cm."""
import hashlib
import json
import math
from pathlib import Path

import bmesh
import bpy


LAB = Path(__file__).resolve().parents[2]
OUT = LAB / "Automation/Evidence/PumpFlanges742"
STOCK = LAB / "SourceData/import-manifest.json"
METAL, GASKET, HARDWARE = "mat_0026", "mat_0000", "mat_0003"


class Bands:
    """Closed axial sections. Reflection into Blender space is handled on export."""
    def __init__(self, sign):
        self.sign = sign
        self.points = []
        self.faces = []
        self.styles = []

    def ring(self, n, profile):
        vertices = []
        for i in range(n):
            angle = math.tau * i / n
            x, r = profile(angle)
            vertices.append(len(self.points))
            self.points.append((self.sign * x / 100, -r * math.cos(angle) / 100, r * math.sin(angle) / 100))
        return vertices

    def strip(self, a, b, material, smooth):
        for i in range(len(a)):
            j = (i + 1) % len(a)
            self.faces.append((a[i], a[j], b[j], b[i]))
            self.styles.append((material, smooth))

    def round_profile(self, rows, n):
        rings = [self.ring(n, lambda angle, x=x, r=r: (x, r)) for x, r, _, _ in rows]
        for i, (_, _, material, smooth) in enumerate(rows):
            self.strip(rings[i], rings[(i + 1) % len(rows)], material, smooth)

    def mesh(self, name, slots):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.points, [], self.faces)
        for slot in slots:
            mesh.materials.append(bpy.data.materials.get(slot) or bpy.data.materials.new(slot))
        for face, (slot, smooth) in zip(mesh.polygons, self.styles, strict=True):
            face.material_index = slots.index(slot)
            face.use_smooth = smooth
        bm = bmesh.new()
        bm.from_mesh(mesh)
        assert all(e.is_manifold for e in bm.edges), name
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        for edge in bm.edges:
            edge.smooth = edge.calc_face_angle() < math.radians(43)
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        uv = mesh.uv_layers.new(name="UVMap")
        for face in mesh.polygons:
            axis = max(range(3), key=lambda k: abs(face.normal[k]))
            a, b = [k for k in range(3) if k != axis]
            for loop in face.loop_indices:
                co = mesh.vertices[mesh.loops[loop].vertex_index].co
                uv.data[loop].uv = (co[a] * 5 + .5, co[b] * 5 + .5)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


def pocket(angle):
    # A flat sector under the whole washer (r=1.45 on the 7.7 cm bolt circle).
    off = abs((math.degrees(angle) + 30) % 60 - 30)
    t = min(1., max(0., (off - 12.5) / 13.0))
    return t * t * (3 - 2 * t)


def flange(sign, lod):
    geom = Bands(sign)
    n = (72, 48, 24)[lod]
    # x=-3 points outboard on both variants. The entire rear plate is a straight
    # cylinder, with only a 1 mm edge break. The graphite joint has a recessed
    # cylindrical surface, so the steel lips really overlap it in an oblique view.
    def constant(x, r):
        return lambda k: (x, r)

    def profile(x, r, depth=0., inset=0.):
        return lambda k: (x - depth * k, r - inset * k)

    rows = [
        (constant(-3., 4.95), METAL, False),
        (constant(-3., 9.9), METAL, True),
        (constant(-2.9, 10.), METAL, True),
        (constant(-.34, 10.), METAL, True),
        (constant(-.23, 9.88), METAL, False),
        (constant(-.23, 9.4), GASKET, True),
        (constant(.15, 9.4), METAL, False),
        (constant(.15, 9.85), METAL, True),
        (constant(.28, 10.), METAL, True),
        (profile(.68, 10., .08, .06), METAL, True),
        (profile(2.77, 10., 1.23, .91), METAL, True),
        (profile(2.94, 9.92, 1.28, .93), METAL, True),
        (profile(3., 9.76, 1.30, .94), METAL, True),
        (profile(3., 8.5, 1.31, .23), METAL, True),
        (profile(3., 7.30, 1.05), METAL, True),
        (profile(3., 6.05, .49), METAL, True),
        (profile(3., 5.26, .12), METAL, True),
        (profile(2.91, 4.95, .10), METAL, True),
    ]
    rings = [geom.ring(n, lambda angle, f=f: f(pocket(angle))) for f, _, _ in rows]
    for i, (_, material, smooth) in enumerate(rows):
        geom.strip(rings[i], rings[(i + 1) % len(rings)], material, smooth)
    return geom


def bolt(sign, lod):
    geom = Bands(sign)
    # Stem and six flat wrench faces form one closed shell. The washer has a
    # real bore, with its underside resting exactly on the three-centimetre face.
    n = (24, 18, 12)[lod]
    washer = [(-.8,.70),(-.8,1.40),(-.75,1.45),(-.55,1.45),(-.50,1.40),(-.50,.70)]
    geom.round_profile([(x,r,HARDWARE,i not in (0,4)) for i,(x,r) in enumerate(washer)], n)
    hex_rows = [(-1.16,.66),(-.55,.66),(-.55,1.18),(-.44,1.30),
                (1.00,1.30),(1.20,1.10)]
    rings = [geom.ring(6, lambda a,x=x,r=r:(x,r)) for x,r in hex_rows]
    for a,b in zip(rings,rings[1:]):
        geom.strip(a,b,HARDWARE,False)
    for cap in (rings[0][::-1],rings[-1]):
        geom.faces.append(tuple(cap))
        geom.styles.append((HARDWARE,False))
    return geom


def export(obj, dst):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(filepath=str(dst), use_selection=True, object_types={'MESH'},
        axis_forward='-Y', axis_up='Z', global_scale=1., apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_UNITS', mesh_smooth_type='EDGE', use_tspace=True,
        add_leaf_bones=False, bake_anim=False, path_mode='AUTO')
    return dict(file=dst.name, triangles=len(obj.data.polygons),
                sha256=hashlib.sha256(dst.read_bytes()).hexdigest())


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    (OUT/'fbx').mkdir(exist_ok=True,parents=True)
    source = {p['id']:p for p in json.loads(STOCK.read_bytes())['parts']}
    report = dict(design='B2', outsideDiameterCm=20, axialThicknessCm=6, boltCircleRadiusCm=7.7,
                  rearStraight=True, openRimReliefCm=.94, maxAxialPocketCm=1.31,
                  gasketWidthCm=.38, washerOuterRadiusCm=1.45, parts={})
    for side,sign,first in [('right',-1,1702),('left',1,1711)]:
        for kind, make, ids, slots in [('flange',flange,[first],[METAL,GASKET]),
                ('hex',bolt,range(first+2,first+8),[HARDWARE])]:
            group = side+'-'+kind
            lods = []
            high = None
            for lod in range(3):
                obj=make(sign,lod).mesh(group+'-LOD'+str(lod),slots)
                lods.append(export(obj,OUT/'fbx'/(obj.name+'.fbx')))
                if lod==0:
                    high=obj
                else:
                    bpy.data.objects.remove(obj,do_unlink=True)
            for index,number in enumerate(ids):
                key=f'part_{number:05d}'
                origin=source[key]['origin']
                assert source[key]['slots']==slots[:1]
                inst=high if index==0 else bpy.data.objects.new(key,high.data)
                if index:
                    bpy.context.collection.objects.link(inst)
                inst.name=key+' '+group
                inst.location=((origin[0]+860)/100,-(origin[1]+185)/100,(origin[2]-136)/100)
                report['parts'][key]=dict(group=group,side=side,kind=kind,sign=sign,
                                          originCm=origin,slots=slots,lods=lods)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'C02-B2-flanges.blend'),compress=True)
    (OUT/'geometry.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print('B2 flanges and twelve hex fasteners exported',flush=True)


if __name__=='__main__':
    main()
