"""Build solid seat sections in K-01 ship coordinates (centimetres)."""
import math
import bpy
import bmesh
import numpy as np
from mathutils import Vector


def unit(v):
    return v / np.linalg.norm(v)


def mesh_object(name, rings, material, smooth=False, caps=True):
    """Loft a closed-section member between corresponding section stations."""
    n = len(rings[0])
    vertices = np.asarray(rings, dtype=float).reshape(-1, 3) * (1, -1, 1)
    faces = []
    for r in range(len(rings)-1):
        for k in range(n):
            a, b = r*n+k, r*n+(k+1)%n
            faces.append((a,b,b+n,a+n))
    if caps:
        faces.extend([tuple(range(n-1,-1,-1)),tuple(range(len(vertices)-n,len(vertices)))])
    obj = solid(name, vertices, faces, material, smooth)
    if caps and smooth:
        obj.data.polygons[-1].use_smooth = obj.data.polygons[-2].use_smooth = False
    return obj


def solid(name, vertices, faces, material, smooth=False):
    m=bpy.data.meshes.new(name)
    m.from_pydata(vertices.tolist(),[],faces)
    m.update()
    bm=bmesh.new()
    bm.from_mesh(m)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(m)
    bm.free()
    m.materials.append(material)
    uv=m.uv_layers.new(name="UVMap")
    for p in m.polygons:
        p.use_smooth=smooth
        normal=np.abs(p.normal)
        axis=int(np.argmax(normal))
        u,v=((1,2),(0,2),(0,1))[axis]
        for i in p.loop_indices:
            co=m.vertices[m.loops[i].vertex_index].co
            uv.data[i].uv=(co[u]/8, co[v]/8)
    m.uv_layers.new(name="SurfaceUV",do_init=True)
    m.uv_layers.active_index=0
    o=bpy.data.objects.new(name,m)
    bpy.context.collection.objects.link(o)
    return o


def ring_rect(x,y,hx,hy,r,n=4):
    """Rounded oblong corners, clockwise as seen from above."""
    r=min(hx*.94,hy*.94,r)
    out=[]
    for dx,dy,a in ((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        cx=x+dx*(hx-r)
        cy=y+dy*(hy-r)
        for t in np.linspace(math.radians(a),math.radians(a+90),n+1):
            out.append((cx+r*math.cos(t),cy+r*math.sin(t)))
    return out


def rounded_block(name,lo,hi,mat,r=1):
    lo=np.asarray(lo,dtype=float)
    hi=np.asarray(hi,dtype=float)
    cx,cy,cz=(lo+hi)*.5
    hx,hy,hz=(hi-lo)*.5
    b=min(r*.45,hz*.35,hx*.30,hy*.30)
    rings=[]
    for z,cut in ((lo[2],b),(lo[2]+b*.30,b*.36),(lo[2]+b,0),(hi[2]-b,0),(hi[2]-b*.30,b*.36),(hi[2],b)):
        rings.append([(x,y,z) for x,y in ring_rect(cx,cy,hx-cut,hy-cut,r-cut)])
    return mesh_object(name,rings,mat)


def rod(name,points,radii,mat,sides=12,smooth=True):
    points=np.array(points,dtype=float)
    if np.isscalar(radii):
        radii=[radii]*len(points)
    rings=[]
    previous=None
    for i,(point,r) in enumerate(zip(points,radii)):
        direction=unit(points[min(i+1,len(points)-1)]-points[max(0,i-1)])
        if previous is None:
            axis=np.eye(3)[np.argmin(abs(direction))]
            u=unit(np.cross(direction,axis))
        else:
            u=unit(previous-direction*np.dot(previous,direction))
        v=unit(np.cross(direction,u))
        rings.append([point+r*(u*math.cos(a)+v*math.sin(a)) for a in np.linspace(0,math.tau,sides,endpoint=False)])
        previous=u
    return mesh_object(name,rings,mat,smooth)
