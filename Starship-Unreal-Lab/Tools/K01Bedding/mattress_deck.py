"""Build the upholstered mattress and formed bunk tray in the selected turned-back B pose."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model as bedding


LAB = Path(__file__).resolve().parents[2]
BASE = LAB / "Automation/Evidence/K01BeddingStudy/turned-back-b"
OUT = BASE / "mattress-and-deck-r1"
CLOTH = "part_00147"
CORD = "part_01411"
DECK = "part_00146"
MIRROR = np.array((1., -1., 1.))


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def outline(x0, x1, y0, y1, radius, long_edge=22, head_edge=20, foot_edge=16):
    """Common continuous CCW stitching path, starting near the head of the right long edge."""
    points = []
    def line(start, end, count):
        points.extend(np.linspace(start, end, count, endpoint=False))
    def arc(center, start):
        for a in np.radians(np.linspace(start, start + 90., 7, endpoint=False)):
            points.append(np.array(center) + radius * np.array((math.cos(a), math.sin(a))))
    r = radius
    line((x1-r,y1),(x0+r,y1),long_edge)
    arc((x0+r,y1-r),90)
    line((x0,y1-r),(x0,y0+r),head_edge)
    arc((x0+r,y0+r),180)
    line((x0+r,y0),(x1-r,y0),long_edge)
    arc((x1-r,y0+r),270)
    line((x1,y0+r),(x1,y1-r),foot_edge)
    arc((x1-r,y1-r),0)
    return np.array(points)


class Part:
    def __init__(self, ident, slots):
        self.ident, self.slots = ident, slots
        self.vertices, self.faces, self.face_slots, self.uv = [], [], [], []

    def point(self, p):
        self.vertices.append(tuple(float(c) for c in p))
        return len(self.vertices) - 1

    def face(self, ids, slot=0):
        # Choose a box projection per face. All vertical fabric and sheet-metal edges
        # receive real UV area; the X/Y projection alone collapses their texture.
        coords = np.array([self.vertices[i] for i in ids])
        normal = np.cross(coords[1]-coords[0], coords[2]-coords[0])
        if np.linalg.norm(normal) < 1e-7:
            raise ValueError(f"{self.ident}: zero-area face {ids}")
        axis = int(np.argmax(np.abs(normal)))
        pair = ((1,2),(0,2),(0,1))[axis]
        tex = coords[:,list(pair)] / 100.
        self.faces.append(tuple(ids))
        self.face_slots.append(slot)
        self.uv.append(tex)

    def ring(self, xy, heights):
        return [self.point((p[0],p[1],z)) for p,z in zip(xy,heights)]

    def join(self, lower, upper, slot=0):
        for i in range(len(lower)):
            j = (i+1) % len(lower)
            self.face((lower[i],lower[j],upper[j]),slot)
            self.face((lower[i],upper[j],upper[i]),slot)

    def cap(self, ring, center, underside=False):
        c = self.point(center)
        for i,p in enumerate(ring):
            j = ring[(i+1)%len(ring)]
            self.face((c,j,p) if underside else (c,p,j))

    def object(self):
        mesh = bpy.data.meshes.new(self.ident+"-mesh")
        # Convert the UE ship-space convention into the Blender scene basis.
        mesh.from_pydata([tuple(np.array(p)*MIRROR) for p in self.vertices],[],
                         [tuple(reversed(f)) for f in self.faces])
        mesh.update()
        for slot in self.slots:
            mat = bpy.data.materials.get(slot) or bpy.data.materials.new(slot)
            mesh.materials.append(mat)
        for name in ("UVMap","UVMap.001"):
            layer=mesh.uv_layers.new(name=name)
            for face,uv in zip(mesh.polygons,self.uv):
                for li,p in zip(face.loop_indices,reversed(uv)):
                    layer.data[li].uv=tuple(p)
        for face,slot in zip(mesh.polygons,self.face_slots):
            face.material_index=slot
            face.use_smooth=True
        obj=bpy.data.objects.new(self.ident,mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj


def cloth_section(height, inset, radius):
    xy=outline(100+inset,330-inset,-296+inset,-184-inset,radius)
    tangent=np.roll(xy,-1,axis=0)-np.roll(xy,1,axis=0)
    normals=np.column_stack((tangent[:,1],-tangent[:,0]))
    normals/=np.linalg.norm(normals,axis=1)[:,None]
    # Two shallow, sewn corner tucks terminate below the piping.
    x,y=xy.T
    bands=np.exp(-((x-106)/5.6)**2-((y+192)/5.4)**2)+np.exp(-((x-107)/5.6)**2-((y+287)/5.4)**2)
    xy=xy-normals*(.55*bands*math.exp(-((height-69.0)/3.7)**2))[:,None]
    z=np.full(len(xy),height,dtype=float)
    z-=.28*bands*math.exp(-((height-75.8)/4.2)**2)
    if height>=79.4:
        z+=np.array([bedding.sheet_z(float(xx),float(yy))-80.5 for xx,yy in xy])*min(1.,(height-79.4)/1.1)
    return xy,z,normals


def top_surface(part,ids,edge):
    pts=[Vector(tuple(p)) for p in edge]
    edges=[(i,(i+1)%len(edge)) for i in range(len(edge))]
    # Strict interior grid in addition to the outline. Exterior triangles are excluded.
    delta=np.roll(edge,-1,axis=0)-edge
    for x in np.arange(110,326,6):
        for y in np.arange(-287,-190,6):
            if np.all(delta[:,0]*(y-edge[:,1])-delta[:,1]*(x-edge[:,0])>1.e-4):
                pts.append(Vector((x,y)))
    verts,_,faces,*_=delaunay_2d_cdt(pts,edges,[list(range(len(edge)))],1,1e-6)
    index={(round(p[0],3),round(p[1],3)):i for i,p in zip(ids,edge)}
    remap=[]
    for p in verts:
        key=(round(p.x,3),round(p.y,3))
        if key not in index:
            index[key]=part.point((p.x,p.y,bedding.sheet_z(p.x,p.y)))
        remap.append(index[key])
    for face in faces:
        assert len(face)==3
        f=[remap[i] for i in face]
        a,b,c=(np.array(part.vertices[i]) for i in f)
        if np.cross(b-a,c-a)[2]<0:
            f.reverse()
        part.face(f)


def mattress():
    # Warm ticking over the sleeping face, existing muted woven canvas on the sewn boxing.
    part=Part(CLOTH,["mat_0019","mat_0023"])
    profile=[(59.44,3.3,17),(59.80,2.85,17.3),(61.0,2.2,17.8),
             (63.,1.30,18.4),(65.,.6,19.1),(66.05,.38,19.35),(66.33,.53,19.25),
             (66.64,.30,19.45),(69.,.12,19.7),(71.6,.12,19.7),
             (73.4,.25,19.55),(74.8,.6,19.35),(75.30,.85,19.15),
             (75.60,1.07,19.0),(75.86,1.07,19.0),(76.12,.76,19.2),
             (76.75,.60,19.4),(78.20,.94,19.05),(79.45,1.75,18.3),
             (80.18,2.75,17.3),(80.50,3.7,16.3)]
    last=None
    for height,inset,radius in profile:
        xy,z,n=cloth_section(height,inset,radius)
        ring=part.ring(xy,z)
        if last is None:
            part.cap(ring,(215,-240,height),True)
        else:
            part.join(last,ring,slot=1 if height<=75.86 else 0)
        last=ring
    top_surface(part,ring,xy)
    return part


def piping():
    part=Part(CORD,["mat_0130"])
    xy,z,n=cloth_section(75.73,1.07,19.)
    rings=[]
    for p,h,out in zip(xy,z,n):
        row=[]
        for angle in np.linspace(0,2*math.pi,8,endpoint=False):
            at=p+out*(.035+.30*math.cos(angle))
            row.append(part.point((at[0],at[1],h+.245*math.sin(angle))))
        rings.append(row)
    for i,row in enumerate(rings):
        other=rings[(i+1)%len(rings)]
        for j in range(len(row)):
            k=(j+1)%len(row)
            part.face((row[j],other[j],other[k]))
            part.face((row[j],other[k],row[k]))
    return part


def upper_join(part,old,new):
    """Triangulate the annulus between the unmodified factory rail and its finer new return."""
    def angles(loop):
        pts=np.array([part.vertices[i][:2] for i in loop])-(215.,-245.)
        a=np.mod(np.arctan2(pts[:,1],pts[:,0]),2*math.pi)
        k=np.argsort(a)
        return [loop[i] for i in k],np.r_[a[k],a[k[0]]+2*math.pi]
    a,ax=angles(old)
    b,bx=angles(new)
    i=j=0
    while i<len(a) or j<len(b):
        p=a[i%len(a)]
        q=b[j%len(b)]
        if j==len(b) or (i<len(a) and ax[i+1]<=bx[j+1]):
            part.face((p,a[(i+1)%len(a)],q))
            i+=1
        else:
            part.face((p,b[(j+1)%len(b)],q))
            j+=1


def cabinet(vertices, triangles):
    part=Part(DECK,["mat_0018","mat_0000"])
    index={}
    originals=0
    for face in triangles:
        tri=vertices[face]
        if max(tri[:,2])>53.01:
            continue
        ids=[]
        for point in tri:
            key=tuple(np.round(point,4))
            if key not in index:
                index[key]=part.point(point)
            ids.append(index[key])
        if np.dot(np.cross(tri[1]-tri[0],tri[2]-tri[0]),tri.mean(axis=0)-(215,-245,33))<0:
            ids.reverse()
        part.face(ids)
        originals+=1
    old=[i for i,v in enumerate(part.vertices) if abs(v[2]-53.)<.011]
    assert len(old)>=12 and originals>0,(len(old),originals)
    # The outer skirt and the turned inner lip are one continuous sheet.
    # x/y bounds, corner radius, z, height of the head-end handhold cut, material.
    profile=[
       (90.45,339.55,-307.1,-182.9,4.1,54.7,0,0),
       (90.65,339.35,-306.9,-183.1,4.3,55.2,0,0),
       (91.65,338.35,-305.9,-184.1,4.65,55.70,0,0),
       (91.7,338.3,-305.85,-184.15,4.65,56.92,0,1),
       (90.65,339.35,-306.9,-183.1,4.6,57.48,.12,0),
       (90.48,339.52,-307.0,-183.0,4.9,58.12,.2,0),
       (91.15,338.85,-306.1,-183.25,5.8,61.7,1.65,0),
       (91.55,338.45,-305.7,-183.45,6.2,62.40,1.95,0),
       (92.20,337.80,-305.1,-183.60,6.6,62.62,1.95,0),
       (98.35,331.65,-297.65,-183.80,18.5,62.62,1.95,0),
       (98.70,331.30,-297.30,-183.98,18.7,62.38,1.8,0),
       (98.93,331.07,-297.07,-184.14,18.7,61.95,1.65,0),
       (99.78,330.22,-296.25,-184.04,18.6,59.90,.12,0),
       (100.32,329.68,-295.70,-184.40,18.4,59.55,0,0)]
    last=None
    for x0,x1,y0,y1,r,z,cut,slot in profile:
        xy=outline(x0,x1,y0,y1,r,long_edge=1,head_edge=25,foot_edge=1)
        head=np.clip((109.-xy[:,0])/8.,0.,1.)
        d=np.abs(xy[:,1]+238.)/16.
        notch=np.where(d<1.,.5+.5*np.cos(math.pi*np.minimum(d,1.)),0.)*head
        ring=part.ring(xy,z-cut*notch)
        if last is None:
            upper_join(part,old,ring)
        else:
            part.join(last,ring,slot)
        last=ring
    part.cap(last,(215.,-240.,59.55))
    return part,originals
