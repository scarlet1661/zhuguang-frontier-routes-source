"""Editable C2 folded motor saddle. Coordinates below are ship centimetres above the bench."""
import hashlib
import json
import math
from pathlib import Path

import bpy
import bmesh


LAB = Path(__file__).resolve().parents[2]
OUT = LAB / 'Automation/Evidence/PumpMount739r1'
PUMP = LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-K01-02-service-pump-v1/candidate-p0'
SOURCE = PUMP / 'blend/K0102_ServicePump.blend'
REPORT = json.loads((PUMP / 'reports/build-report.json').read_bytes())
ORIGIN = (-860, -185, 107)
BENCH = 81.5
TOP = 2.95
T = .72
AXLE = math.radians(9)
DIRECTIONS = (math.cos(AXLE), math.sin(AXLE))
ANCHORS = (-25., 25.)
EAR = 4.6


def place(x, y, h):
    c, s = DIRECTIONS
    # Keep the cast motor centred. Offset the support only 3 cm toward the service
    # side, to clear the engraved spare-cartridge cradle beside the left shoulder.
    return ((c*x - s*y)/100, -(3 + s*x + c*y)/100, (BENCH + h - ORIGIN[2])/100)


def hash_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make(name, vertices, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([place(*v) for v in vertices], [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges), name
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def modifier(obj, name):
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=name)


def bevel(obj, radius, lod):
    if lod == 2:
        return
    mod = obj.modifiers.new('Die radius', 'BEVEL')
    mod.width = radius/100
    mod.segments = 3 if lod == 0 else 1
    mod.limit_method = 'ANGLE'
    modifier(obj, mod.name)


def revolved(name, x, rings, n, y=0, phase=0):
    """Closed radial profile. Ring entries give radius and height, including socket recesses."""
    verts = []
    for radius, h in rings:
        verts += [(x + radius*math.cos(phase+j*math.tau/n),
                   y + radius*math.sin(phase+j*math.tau/n), h) for j in range(n)]
    faces = [tuple(reversed(range(n)))]
    for k in range(len(rings)-1):
        for j in range(n):
            i = k*n + j
            nxt = k*n + (j+1)%n
            faces.append((i, nxt, nxt+n, i+n))
    faces.append(tuple(range(len(verts)-n, len(verts))))
    return make(name, verts, faces)


def steel(lod):
    # Form both bolt bores and ears in the blank itself. Their inner boundaries
    # meet the strap on a shared row, so no near-coincident boolean cut is needed.
    boundary=22.
    centre=25.
    corner=math.atan2(EAR,boundary-centre)
    n=(24,16,12)[lod]
    angles=sorted({round(a%math.tau,9) for a in
                   [j*math.tau/n for j in range(n)]+[corner,-corner]})
    outline=[]
    for a in angles:
        dx,dy=math.cos(a),math.sin(a)
        r=EAR if dx>=-1e-7 else min((boundary-centre)/dx,EAR/max(abs(dy),1e-9))
        outline.append((round(centre+r*dx,6),round(r*dy,6)))
    across=sorted({v/EAR for x,v in outline if abs(x-boundary)<1e-5})
    assert abs(across[0]+1)<1e-5 and abs(across[-1]-1)<1e-5
    half = [(0.,TOP,9.),(14.6,TOP,9.),(16.6,TOP,8.7),(18.1,TOP-.14,8.1),
            (19.8,2.40,6.45),(21.2,2.04,5.05),(boundary,1.97,EAR)]
    stations = [(-x,h,w) for x,h,w in reversed(half[1:])] + half
    verts,faces,lookup=[],[],{}
    def vertex(x,y,z):
        pt=tuple(round(val,5) for val in (x,y,z))
        if pt not in lookup:
            lookup[pt]=len(verts)
            verts.append(pt)
        return lookup[pt]
    rows=[]
    for x,h,w in stations:
        rows.append([[vertex(x,w*y,h-z) for y in across] for z in (0,T)])
    for a,b in zip(rows,rows[1:]):
        for surf in (0,1):
            for j in range(len(across)-1):
                faces.append((a[surf][j],a[surf][j+1],b[surf][j+1],b[surf][j]))
        for edge in (0,-1):
            faces.append((a[0][edge],b[0][edge],b[1][edge],a[1][edge]))
    for sign in (-1,1):
        rings=[]
        for z in (1.97,1.97-T):
            outer=[vertex(sign*x,y,z) for x,y in outline]
            bore=[vertex(sign*(centre+1.03*math.cos(a)),1.03*math.sin(a),z) for a in angles]
            rings.append((outer,bore))
        for i in range(len(angles)):
            j=(i+1)%len(angles)
            for outer,bore in rings:
                faces.append((outer[i],outer[j],bore[j],bore[i]))
            for side in (0,1):
                if side==0 and all(abs(outline[k][0]-boundary)<1e-5 for k in (i,j)):
                    continue
                a,b=rings[0][side],rings[1][side]
                faces.append((a[i],a[j],b[j],b[i]))
    obj=make('C2 Pressed saddle',verts,faces)
    bevel(obj,.13,lod)
    return obj


def finish(obj, mat, rect):
    mesh = obj.data
    mesh.materials.clear()
    for layer in list(mesh.uv_layers):
        mesh.uv_layers.remove(layer)
    mesh.materials.append(mat)
    uv0 = mesh.uv_layers.new(name='UVMap')
    uv1 = mesh.uv_layers.new(name='SourceProjection')
    x,y,w,h = rect
    for face in mesh.polygons:
        # Project faces onto the matching dominant plane inside the old atlas swatch.
        axis = max(range(3), key=lambda i: abs(face.normal[i]))
        a,b = ((1,2),(0,2),(0,1))[axis]
        for li in face.loop_indices:
            v = mesh.vertices[mesh.loops[li].vertex_index].co
            uv0.data[li].uv = ((x+w*(.5+.36*v[a]))/1024,
                                (y+h*(.5+.36*v[b]))/1024)
            uv1.data[li].uv = (v[a],v[b])
    mesh.uv_layers['UVMap'].active = True
    mesh.uv_layers['UVMap'].active_render = True


def process(lod, original):
    body = original.copy()
    body.data = original.data.copy()
    bpy.context.collection.objects.link(body)
    body.name = 'C2 lower motor LOD'+str(lod)
    body.location = (0,0,0)
    mat = body.data.materials[0]
    assert mat.name == 'MI_K0102_Pump'
    moved = 0
    for v in body.data.vertices:
        if abs(v.co.z*100+ORIGIN[2]-BENCH)<.01:
            v.co.z += TOP/100
            moved += 1
    assert moved == 32, (lod,moved)
    body.data.update()
    zones = REPORT['uvLayout']['islands']
    pieces = [(steel(lod),'part_01693 disc1')]
    for x in ANCHORS:
        label = 'Port' if x < 0 else 'Starboard'
        n = (32,20,12)[lod]
        pad = [(3.82,0),(4.03,.13),(4.12,.40),(4.04,.56),(4.02,.79),(4.15,.94),(4.12,1.10),(3.93,1.25)]
        if lod==2:
            pad = [(3.9,0),(4.1,.18),(4.1,1.05),(3.93,1.25)]
        pieces.append((revolved(label+' rubber isolator',x,pad,n),'part_01703 disc1'))
        washer = [(2.08,1.97),(2.20,2.04),(2.20,2.34),(2.08,2.43)]
        pieces.append((revolved(label+' load washer',x,washer,n),'part_01693 disc1'))
        bolt = [(.93,1.12),(.93,2.43),(1.60,2.43),(1.77,2.55),(1.77,3.40),
                (1.57,3.56),(.68,3.56),(.59,3.44),(.59,3.01)]
        pieces.append((revolved(label+' socket hex anchor',x,bolt,6,phase=math.pi/6),
                       'part_01694 disc1'))
    for o, swatch in pieces:
        finish(o,mat,zones[swatch])
    # Save the editable components of LOD0 separately from the exact joined export.
    if lod==0:
        edit = bpy.data.collections.new('C2 editable components - cm ship origin')
        bpy.context.scene.collection.children.link(edit)
        for obj in [body]+[o for o,_ in pieces]:
            o=obj.copy()
            o.data=obj.data.copy()
            edit.objects.link(o)
        edit.hide_render=True
        edit.hide_viewport=True
    bpy.ops.object.select_all(action='DESELECT')
    body.select_set(True)
    for o,_ in pieces:
        o.select_set(True)
    bpy.context.view_layer.objects.active=body
    bpy.ops.object.join()
    assert len(body.data.materials)==1 and len(body.data.uv_layers)==2, (
        [m.name if m else None for m in body.data.materials],body.data.uv_layers.keys())
    # Preserve the edited steel blank in the source collection; give FBX explicit
    # triangles so its importer can form tangents at the counterbores and folds.
    triangulate = body.modifiers.new('Export triangles','TRIANGULATE')
    modifier(body,triangulate.name)
    body.data.calc_loop_triangles()
    path = OUT/'fbx'/('part_01693_LOD'+str(lod)+'.fbx')
    bpy.ops.export_scene.fbx(filepath=str(path),use_selection=True,object_types={'MESH'},
        axis_forward='-Y',axis_up='Z',global_scale=1,apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=False,use_mesh_modifiers=True,
        mesh_smooth_type='EDGE',use_tspace=True,add_leaf_bones=False,bake_anim=False,path_mode='AUTO')
    body.hide_render=lod!=0
    body.hide_set(lod!=0)
    return dict(lod=lod,triangles=len(body.data.loop_triangles),file=path.name,sha256=hash_file(path))


def main():
    (OUT/'fbx').mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rows=REPORT['parts']['part_01693']['lods']
    with bpy.data.libraries.load(str(SOURCE),link=False) as (source,dest):
        names=[rows['LOD'+str(i)]['name'] for i in range(3)]
        assert set(names)<=set(source.objects)
        dest.objects=names
    originals=list(dest.objects)
    lods=[process(i,o) for i,o in enumerate(originals)]
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'C2-pump-mount.blend'),compress=True)
    pads=[]
    for x in ANCHORS:
        a,b,z=place(x,0,0)
        pads.append([round(ORIGIN[0]+a*100,3),round(ORIGIN[1]-b*100,3),round(ORIGIN[2]+z*100,3)])
    report=dict(part='part_01693',baseSourceSHA256=hash_file(SOURCE),sourceMaterial='MI_K0102_Pump',
        benchZ=BENCH,motorSeatZ=BENCH+TOP,firstFinZ=84.7,mountPadCentersShipCm=pads,
        compressedRubberHeightCm=1.25,steelThicknessCm=T,throughBoreDiameterCm=2.06,
        shaftDiameterCm=1.86,lods=lods)
    (OUT/'geometry.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print('C2 saddle',report,flush=True)


if __name__=='__main__':
    main()
