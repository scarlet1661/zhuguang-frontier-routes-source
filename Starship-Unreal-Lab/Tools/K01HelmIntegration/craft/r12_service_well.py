"""Complete the cabin-facing walls of the two original adjustable side vents.

The mirrored negative-Y sheet and spun parts were built with outboard normals.
Keep those existing skins. Form their inner face and edge hems in the original
opening and fit a pierced face for the two bezels, using the original finishes.
"""
import math

import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

GROUP = "R12 | Starboard gasper well"


def build():
    if bpy.data.collections.get(GROUP):
        raise ValueError("Starboard gasper well already fitted")
    group=bpy.data.collections.new(GROUP)
    bpy.context.scene.collection.children.link(group)

    def create(name,vertices,faces,mat,smooth_faces):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(vertices,[],faces)
        mesh.materials.append(mat)
        mesh.update()
        uv=mesh.uv_layers.new(name="UVMap")
        for f in mesh.polygons:
            f.use_smooth=f.index in smooth_faces
            horizontal=abs(f.normal.x)>abs(f.normal.y)
            a,b=(1,2) if horizontal else (0,2)
            for i in f.loop_indices:
                point=mesh.vertices[mesh.loops[i].vertex_index].co
                uv.data[i].uv=(point[a]/18.,point[b]/18.)
        mesh.set_sharp_from_angle(angle=math.radians(42))
        obj=bpy.data.objects.new(name,mesh)
        group.objects.link(obj)
        return obj

    def inside_skin(name,gauge):
        source=bpy.data.objects[name]
        # The spinning profiles converge to one vertex at the blind throat.
        # Weld that pole, keeping only real faces and real boundary hems.
        corners={}
        vertices=[]
        faces=[]
        smooth=set()
        def index(p):
            key=tuple(round(v,5) for v in p)
            if key not in corners:
                corners[key]=len(vertices);vertices.append(tuple(p))
            return corners[key]
        for poly in source.data.polygons:
            coords=[source.matrix_world@source.data.vertices[i].co for i in reversed(poly.vertices)]
            indices=list(dict.fromkeys(index(p) for p in coords))
            if len(indices)<3 or poly.area<.00001:
                continue
            if poly.use_smooth:
                smooth.add(len(faces))
            faces.append(indices)
        # Project the thickness into the cabin rather than shrinking the throat
        # radially. This maintains both the original bore and the seat of the bezel.
        inner=[(x,y+gauge,z) for x,y,z in vertices]
        boundary={}
        for f in faces:
            for i,j in zip(f,f[1:]+f[:1]):
                if (j,i) in boundary:
                    del boundary[j,i]
                else:
                    boundary[i,j]=True
        outer={}
        for i,j in boundary:
            for v in (i,j):
                if v not in outer:
                    outer[v]=len(inner);inner.append(vertices[v])
            faces.append([j,i,outer[i],outer[j]])
        return create("Inboard | "+name,inner,faces,source.data.materials[0],smooth)

    inside_skin("Sidewall service | rolled pressed aperture",.125)
    # Returning behind the removable plate closes the oblique sightline at the
    # tiny designed joint between the original pressed reveal and the tray.
    rim=bpy.data.objects["Sidewall service | rolled pressed aperture"]
    last=[rim.matrix_world@v.co for v in list(rim.data.vertices)[-36:]]
    half_x=(max(v.x for v in last)-min(v.x for v in last))/2
    half_z=(max(v.z for v in last)-min(v.z for v in last))/2
    section=((.18,-.04),(.22,-.25),(.20,-.65),(-.02,-.91),
             (-1.70,-.91),(-1.78,-.69),(-1.62,-.53),(-.26,-.52),(-.16,.02))
    vertices=[];faces=[]
    for p in last:
        for growth,offset in section:
            vertices.append((p.x+(p.x-678)*growth/half_x,p.y+offset,
                             p.z+(p.z-157)*growth/half_z))
    n=len(section)
    for i in range(len(last)):
        for j in range(n):
            k=(i+1)%len(last);m=(j+1)%n
            faces.append((i*n+j,k*n+j,k*n+m,i*n+m))
    gasket=create("Well | formed perimeter seal laps behind tray",vertices,faces,
                  bpy.data.materials["Cabin | compressed shadow seal"],set(range(len(faces))))
    import bmesh
    bm=bmesh.new();bm.from_mesh(gasket.data)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bm.to_mesh(gasket.data);bm.free();gasket.data.update()
    for ext in ("",".001"):
        inside_skin("Cabin air | retaining bezel"+ext,.085)
        inside_skin("Cabin air | aimable gasper"+ext,.09)
        inside_skin("Cabin air | dark throat"+ext,.045)
        inside_skin("Captive quarter turn | retaining flange"+ext,.047)

    # Use the exact existing face contour and actual two hub centres. Punch the
    # metal facing clear of the swivels; the original recessed tray carries it.
    original=bpy.data.objects["Starboard | gasper panel"]
    source=original.data
    cap=max((f for f in source.polygons if len(f.vertices)>25),
             key=lambda p:p.center.y)
    outline=[(source.vertices[j].co.x,source.vertices[j].co.z) for j in cap.vertices]
    seats=[]
    for ext in ("",".001"):
        bezel=bpy.data.objects["Cabin air | retaining bezel"+ext]
        vs=[bezel.matrix_world@v.co for v in bezel.data.vertices]
        x=(max(p.x for p in vs)+min(p.x for p in vs))*.5
        z=(max(p.z for p in vs)+min(p.z for p in vs))*.5
        seats.append((x,z))
    radius=5.64
    circles=[[(x+radius*math.cos(t*math.tau/72),z+radius*math.sin(t*math.tau/72))
              for t in range(72)] for x,z in seats]
    points=[]; edges=[]
    for curve in [outline,*circles]:
        start=len(points)
        points.extend(Vector(p) for p in curve)
        edges.extend((start+j,start+(j+1)%len(curve)) for j in range(len(curve)))
    flat,_,tris,*_=delaunay_2d_cdt(points,edges,[],0,.00001)
    y=cap.center.y+.065
    vertices=[(p.x,y,p.y) for p in flat]
    faces=[]
    for tri in tris:
        a,b,c=(flat[i] for i in tri)
        centroid=(a+b+c)/3
        if any((centroid-Vector((x,z))).length<radius*math.cos(math.pi/72) for x,z in seats):
            continue
        ids=list(tri)
        if (b-a).cross(c-a)>0:
            ids.reverse()
        faces.append(ids)
    boundary={}
    for f in faces:
        for a,b in zip(f,f[1:]+f[:1]):
            if (b,a) in boundary: del boundary[b,a]
            else: boundary[a,b]=True
    folded={}
    for a,b in boundary:
        for i in (a,b):
            if i not in folded:
                pt=vertices[i]
                folded[i]=len(vertices)
                vertices.append((pt[0],y-.11,pt[2]))
        faces.append([b,a,folded[a],folded[b]])
    create("Inboard | pierced twin-vent carrier facing",vertices,faces,source.materials[0],set())
    return group

