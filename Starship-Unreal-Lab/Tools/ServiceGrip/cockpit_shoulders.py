from mathutils import Vector
from collections import defaultdict
from pathlib import Path
import bpy
import json
import math
import sys

LAB = Path.cwd()
EVIDENCE = LAB / "Automation/Evidence"
SEAT_FACE = "--seat-face" in sys.argv
OUT = EVIDENCE / ("CockpitShoulder735r1" if SEAT_FACE else "CockpitShoulder735")
BASE = EVIDENCE / "CockpitSill734r1"
NAME = "batch_005_part_01041"

# Side elevation in ship centimetres, ordered up the jamb and toward the centre.
# The first and last tangents join the straight jamb and lintel.
SHOULDER = [(90.02, 228.8), (89.12, 231.7), (78.0, 241.0), (66.9, 249.22), (64.0, 250.02)]
BAND = [0, .26, 1.15, 1.48, 2.70, 2.84]

def components(mesh):
    neighbours = [set() for vertex in mesh.vertices]
    for edge in mesh.edges:
        a, b = edge.vertices
        neighbours[a].add(b)
        neighbours[b].add(a)
    remaining = set(range(len(mesh.vertices)))
    while remaining:
        first = remaining.pop()
        island, stack = [first], [first]
        while stack:
            for other in neighbours[stack.pop()] & remaining:
                remaining.remove(other)
                stack.append(other)
                island.append(other)
        yield sorted(island)

def cross_section(q, near):
    if near:
        if q > 8:
            return Vector((64.0 - (3.5,9.0,15.5,22.0)[q-9], 250.02)), Vector((0,1))
        t=q-4
    else:
        t=(q-4)/2
    if t==0:
        return Vector(SHOULDER[0]),Vector((1,0))
    if t==4:
        return Vector(SHOULDER[-1]),Vector((0,1))
    a=int(t)
    p=Vector(SHOULDER[a]).lerp(Vector(SHOULDER[a+1]),t-a)
    if t==a:
        tangent=(Vector(SHOULDER[a+1])-p).normalized() + (p-Vector(SHOULDER[a-1])).normalized()
    else:
        tangent=Vector(SHOULDER[a+1])-Vector(SHOULDER[a])
    tangent.normalize()
    return p,Vector((tangent.y,-tangent.x))

def j_depth(j):
    return (.22,-.03,-.03,.07,.07,0)[j]

def smoothstep(t):
    t=max(0,min(t,1))
    return t*t*(3-2*t)

def main():
    bpy.ops.wm.open_mainfile(filepath=str(BASE/"K01_CockpitSill.blend"))
    owner=bpy.data.objects[NAME]
    mesh=owner.data
    assert [m.name for m in mesh.materials] == ["mat_0005","mat_0034","mat_0080"]
    skins=[g for g in components(mesh) if len(g)==234]
    assert len(skins)==2
    skins.sort(key=lambda g:mesh.vertices[g[0]].co.x)
    origin=(owner.location.x*100,-owner.location.y*100,owner.location.z*100)
    def local(x,y,z):
        return Vector(((x-origin[0])/100,(origin[1]-y)/100,(z-origin[2])/100))
    def ship(co):
        return (co.x*100+origin[0],origin[1]-co.y*100,co.z*100+origin[2])
    old_co=[v.co.copy() for v in mesh.vertices]
    normals=[n.vector.copy() for n in mesh.corner_normals]
    changed=set()
    witness=[]
    cheek_points=[]
    cheek_faces=[]
    surface_normals={}
    indices={}
    def new_point(pos):
        key=tuple(round(float(a),5) for a in pos)
        if key not in indices:
            indices[key]=len(cheek_points)
            cheek_points.append(local(*key))
        return indices[key]
    def cheek_face(coords, direction):
        ids=[new_point(p) for p in coords]
        a,b,c=(cheek_points[i] for i in ids[:3])
        n=(b-a).cross(c-a)
        assert n.length>1.e-9
        if n.dot(Vector((direction[0],-direction[1],direction[2])))<0:
            ids.reverse()
        cheek_faces.append(ids)
    for n,group in enumerate(skins):
        near=n==0
        assert group==list(range(group[0],group[0]+234))
        low_x,high_x=(400.32,407.22) if near else (457.68,452.78)
        pocket=415.4 if near else 440.8
        for side in (1,-1):
            for q in range(4,13):
                k=q if side==1 else 25-q
                p,normal=cross_section(q,near)
                t=smoothstep((90.02-p.x)/26.02)
                x=low_x+(high_x-low_x)*t
                for j,distance in enumerate(BAND):
                    vi=group[j*26+k]
                    cross=p+normal*distance
                    rim=j_depth(j)
                    skin_x=low_x+(high_x-low_x)*smoothstep((88.1-cross.x)/24.1) if SEAT_FACE else x
                    pos=(skin_x+(1 if near else -1)*rim,side*cross.x,cross.y)
                    mesh.vertices[vi].co=local(*pos)
                    changed.add(vi)
                    if j==0 and q in (4,6,8,12):
                        witness.append(pos)
                if SEAT_FACE:
                    # A forming line exactly at the height of the old post head
                    # supports the broad painted face until it clears that post.
                    if near and q>8:
                        u=88.8-(3.5,9.0,15.5,22.0)[q-9]
                        z=253.5
                    else:
                        theta=(q-4)*math.pi/(8 if near else 16)
                        u=88.8+2.0*math.cos(theta)
                        z=250.02+3.48*math.sin(theta)
                    x=low_x+(high_x-low_x)*smoothstep((88.1-u)/24.1)
                    vi=group[6*26+k]
                    mesh.vertices[vi].co=local(x,side*u,z)
                    changed.add(vi)
                    if not near:
                        for band,recess in ((7,.16),(8,.50)):
                            vi=group[band*26+k]
                            _,y,z=ship(old_co[vi])
                            ease=smoothstep((88.1-abs(y))/24.1)
                            ease+=(1-ease)*smoothstep((z-250.02)/7.5)
                            depth=low_x+(high_x-low_x)*ease-recess
                            mesh.vertices[vi].co=local(depth,y,z)
                            changed.add(vi)
            border=[]
            for q in range(4,9 if near else 13):
                vi=group[q if side==1 else 25-q]
                border.append(ship(mesh.vertices[vi].co))
            for a,b in zip(border,border[1:]):
                aa=(pocket,*a[1:])
                bb=(pocket,*b[1:])
                cheek_face([a,b,bb,aa],(0,-side,-1))
                cheek_face([aa,bb,(pocket,side*90.02,250.02)],(1 if near else -1,0,0))
            if SEAT_FACE:
                profile=[Vector((abs(p[1]),p[2])) for p in border]
                for i,p in enumerate(border):
                    if i==0:
                        tangent=Vector((0,1))
                    elif i==len(border)-1:
                        tangent=Vector((-1,0))
                    else:
                        tangent=((profile[i+1]-profile[i]).normalized()+
                                 (profile[i]-profile[i-1]).normalized()).normalized()
                    n=Vector((0,side*tangent.y,tangent.x))
                    for pos in (p,(pocket,*p[1:])):
                        surface_normals[new_point(pos)]=n
            witness.extend([(pocket,side*90.02,250.02),(pocket,side*78,241)])
    mesh.update()
    face_normals=defaultdict(lambda:Vector((0,0,0)))
    affected=[]
    for face in mesh.polygons:
        if not changed.intersection(face.vertices):
            continue
        affected.append(face)
        island=next(g for g in skins if g[0]<=face.vertices[0]<=g[-1])
        band=min((v-island[0])//26 for v in face.vertices)
        if SEAT_FACE and band==6:
            band=5
        for v in face.vertices:
            face_normals[band,v]+=face.normal*face.area
    uv=mesh.uv_layers.get("UVMap") or mesh.uv_layers[0]
    for face in affected:
        island=next(g for g in skins if g[0]<=face.vertices[0]<=g[-1])
        band=min((v-island[0])//26 for v in face.vertices)
        if SEAT_FACE and band==6:
            band=5
        for li in face.loop_indices:
            v=mesh.loops[li].vertex_index
            if v in changed or band==5:
                normals[li]=face_normals[band,v].normalized()
            # Primary material UVs follow the metal in metres, including the
            # new long diagonal. The lightmap UV chart keeps its topology.
            if v in changed:
                old,cur=old_co[v],mesh.vertices[v].co
                uv.data[li].uv += Vector((cur.y-old.y,cur.z-old.z))
    assert all(v.co==old_co[v.index] for v in mesh.vertices if v.index not in changed)
    mesh.normals_split_custom_set(normals)
    old_triangles=sum(len(p.vertices)-2 for p in mesh.polygons)
    cm=bpy.data.meshes.new("Folded shoulder returns to pressure-leaf pockets")
    cm.from_pydata(cheek_points,[],cheek_faces)
    cm.materials.append(mesh.materials[1])
    cm.update()
    assert not cm.validate()
    if SEAT_FACE:
        # The underside rolls into the existing lintel soffit at its
        # tangent, with the same material. Back faces retain pocket paint.
        cm.materials.append(mesh.materials[0])
        split=[None]*len(cm.loops)
        for face in cm.polygons:
            soffit=len(face.vertices)==4
            face.material_index=int(soffit)
            face.use_smooth=soffit
            for li in face.loop_indices:
                split[li]=surface_normals[cm.loops[li].vertex_index] if soffit else face.normal
        cm.normals_split_custom_set(split)
    for src_uv in mesh.uv_layers:
        layer=cm.uv_layers.new(name=src_uv.name)
        for f in cm.polygons:
            for li in f.loop_indices:
                pos=cm.vertices[cm.loops[li].vertex_index].co
                pair=(pos.y,pos.z) if abs(f.normal.x)>.9 else (pos.x,pos.z+abs(pos.y))
                layer.data[li].uv=pair
    returns=bpy.data.objects.new("Finished underside and back of fixed shoulders",cm)
    bpy.context.collection.objects.link(returns)
    returns.matrix_world=owner.matrix_world.copy()
    bpy.ops.object.select_all(action="DESELECT")
    owner.select_set(True)
    returns.select_set(True)
    bpy.context.view_layer.objects.active=owner
    bpy.ops.object.join()
    mesh=owner.data
    mesh.calc_loop_triangles()
    tris=len(mesh.loop_triangles)
    assert tris==old_triangles+72,(tris,old_triangles)
    assert all(t.area>1.e-12 for t in mesh.loop_triangles if any(i>=len(old_co) for i in t.vertices))
    OUT.mkdir(exist_ok=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"K01_CockpitShoulder.blend"),compress=True)
    owner.location=(0,0,0)
    bpy.context.view_layer.update()
    bpy.ops.export_scene.fbx(filepath=str(OUT/(NAME+".fbx")),use_selection=True,
        object_types={"MESH"},axis_forward="-Y",axis_up="Z",use_mesh_modifiers=False,
        apply_unit_scale=True,apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="OFF",bake_anim=False)
    def write(name,data):
        (OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    write("profiles.json",[dict(name=NAME,slots=[m.name for m in mesh.materials],triangles=tris,originCm=origin)])
    write("design.json",dict(source=BASE.name,originCm=origin,
        cornerInspectPoints=[tuple(round(a,4) for a in p) for p in witness],
        shoulderProfileAbsYZCm=SHOULDER,springAboveDeckCm=SHOULDER[0][1]-1.65,
        clearWidthBelowSpringCm=180.04,edgeDepthLimitsXCm=[415.4,440.8],
        originalStockVertices=384,changedSkinVertices=len(changed),
        fixedActor="part_01041",addedTriangles=tris-old_triangles,seatedOnPostHeads=SEAT_FACE,installed=False))
    print(f"Fixed header {old_triangles} -> {tris}, visual points {len(witness)}")

if __name__=="__main__":
    main()
