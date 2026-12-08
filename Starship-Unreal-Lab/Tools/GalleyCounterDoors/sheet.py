"""Local presswork on the existing door skins and basin flange, in ship centimetres."""
import math

import bmesh
import numpy as np
from mathutils import Vector, geometry
from sections import ring_rect


def boundary_loops(faces):
    group=set(faces)
    edges={e for f in faces for e in f.edges if sum(n in group for n in e.link_faces)==1}
    paths=[]
    while edges:
        first=min(edges,key=lambda e:min(v.index for v in e.verts))
        vertices=list(first.verts)
        edges.remove(first)
        while vertices[-1]!=vertices[0]:
            v=vertices[-1]
            edge=next(e for e in v.link_edges if e in edges)
            edges.remove(edge)
            vertices.append(edge.other_vert(v))
        paths.append(vertices[:-1])
    return paths


def contains(p,polygon):
    x,y=p
    a=np.asarray(polygon)
    b=np.roll(a,-1,axis=0)
    check=(a[:,1]>y)!=(b[:,1]>y)
    a,b=a[check],b[check]
    return int(np.count_nonzero(x<a[:,0]+(y-a[:,1])*(b[:,0]-a[:,0])/(b[:,1]-a[:,1])))%2==1


def area(poly):
    a=np.asarray(poly);b=np.roll(a,-1,axis=0)
    return abs(np.sum(a[:,0]*b[:,1]-b[:,0]*a[:,1])*.5)


class Skin:
    def __init__(self,ob,axes):
        self.mesh=ob.data
        self.bm=bmesh.new()
        self.bm.from_mesh(self.mesh)
        self.bm.verts.index_update()
        self.axes=axes
        self.layers=list(self.bm.loops.layers.uv.values())
        self.uv_matrix=None
        assert len(self.layers)==2

    def xy(self,v):
        return [v.co[k] for k in self.axes]

    def take_flat(self,axis,position):
        faces=[f for f in self.bm.faces if all(abs(v.co[axis]-position)<.00012 for v in f.verts)]
        assert faces
        loops=boundary_loops(faces)
        loops.sort(key=lambda l:area([self.xy(v) for v in l]),reverse=True)
        assert len(loops)==2
        if self.uv_matrix is None:
            face=max(faces,key=lambda f:f.calc_area())
            xy=np.array([[*self.xy(l.vert),1.] for l in face.loops])
            self.uv_matrix=[np.linalg.lstsq(xy,np.array([l[uv].uv[:] for l in face.loops]),rcond=None)[0] for uv in self.layers]
        bmesh.ops.delete(self.bm,geom=faces,context="FACES_ONLY")
        return loops

    def face(self,vertices,smooth=False):
        f=self.bm.faces.new(vertices)
        f.smooth=smooth
        for loop in f.loops:
            pt=np.array([*self.xy(loop.vert),1.])
            for mat,uv in zip(self.uv_matrix,self.layers):
                loop[uv].uv=pt@mat
        return f

    def fill(self,loops,extra=(),smooth=False,interior=()):
        vertices=[v for loop in loops for v in loop]+list(interior)
        xy=[Vector(self.xy(v)) for v in vertices]
        edges=[]
        count=0
        for loop in loops:
            edges.extend((count+i,count+(i+1)%len(loop)) for i in range(len(loop)))
            count+=len(loop)
        edges+= [(vertices.index(a),vertices.index(b)) for a,b in extra]
        points,_,tris,orig,_,_=geometry.delaunay_2d_cdt(xy,edges,[],0,0.000005,True)
        coords=[np.array([self.xy(v) for v in loop]) for loop in loops]
        assert all(len(ix)==1 for ix in orig),'Unexpected crossed or coincident sheet edges'
        for tri in tris:
            mid=np.mean([points[i] for i in tri],axis=0)
            if contains(mid,coords[0]) and not any(contains(mid,p) for p in coords[1:]):
                self.face([vertices[orig[i][0]] for i in tri],smooth)

    def bridge(self,a,b,smooth=False):
        assert len(a)==len(b)
        for i in range(len(a)):
            j=(i+1)%len(a)
            self.face([a[i],a[j],b[j],b[i]],smooth)

    def finish(self):
        bm=self.bm
        for e in list(bm.edges):
            if not e.link_faces:bm.edges.remove(e)
        for v in list(bm.verts):
            if not v.link_edges:bm.verts.remove(v)
        bad=[e for e in bm.edges if not e.is_manifold]
        assert not bad,('unclosed sheet',len(bad))
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(self.mesh)
        self.mesh.update()
        bm.free()


def press_door(obj,cx,vent_x):
    skin=Skin(obj,(0,2))
    y=-min(v.co.y for v in obj.data.vertices)
    def ring(x,z,hx,hz,r,ship_y):
        return [skin.bm.verts.new((u,-ship_y,v)) for u,v in ring_rect(x,z,hx,hz,r,5)]
    mouths=[]
    for d in (0,.20):
        shell=skin.take_flat(1,-y+d)
        dish=ring(cx+1.,52.,23.7,12.6,4.3,y-d)
        vents=[ring(x,30.8,1.85,6.65,.82,y-d) for x in vent_x]
        skin.fill([*shell,dish,*vents])
        prev=dish
        for inset,depth in ((.32,.04),(.62,.20),(1.13,.66),(1.60,.92),(1.96,.98)):
            nxt=ring(cx+1.,52.,23.7-inset,12.6-inset,4.3-inset*.62,y-d-depth)
            skin.bridge(prev,nxt,True);prev=nxt
        skin.face(prev)
        mouths.append(vents)
    for a,b in zip(*mouths):
        skin.bridge(a,b)
    skin.finish()
    return obj


def _east_weight(x):
    t=min(1.,max(0.,(x+14.)/6.))
    return t*t*(3.-2.*t)


def _seated_wing_height(x,y):
    # Only the open field falls towards the sink. Keep the front, back and outer lips level.
    side=min(1.,max(0.,(19.-x)/26.))
    ends=min(1.,max(0.,(y+282.)/4.),max(0.,(-215.-y)/4.))
    return 108.19-.17*side*ends


def form_drainboard(basin,*,level_edge=False):
    skin=Skin(basin,(0,1))
    upper,inner=skin.take_flat(2,108.39)
    # Widen only the right-hand landing lip. Every bowl vertex below it is kept.
    for v in skin.bm.verts:
        x,y,z=v.co
        if z<107.81:continue
        if x>-5.7:
            u=min(1.,(x+5.7)/5.15)
            v.co.x=x+19.60*u*u*(3-2*u)
        if level_edge:
            east=_east_weight(v.co.x)
            t=min(1.,max(0.,(z-107.83)/.56))
            # Turn the underside into the counter. The crest shows just the sheet thickness.
            seated=107.55+(_seated_wing_height(v.co.x,-y)-107.55)*t*t
            v.co.z=z+east*(seated-z)
        elif x>-5.7:
            t=min(1.,max(0.,(z-107.83)/.48))
            v.co.z=z+max(0.,v.co.x+6.3)*.053*t*t*(3-2*t)

    # Split the existing top contour exactly at the foot of the draining slope.
    split_x=-6.3
    expanded=[]; div=[]
    for i,v in enumerate(upper):
        w=upper[(i+1)%len(upper)]
        expanded.append(v)
        if not level_edge and (v.co.x-split_x)*(w.co.x-split_x)<0.:
            e=skin.bm.edges.get((v,w))
            _,p=bmesh.utils.edge_split(e,v,(split_x-v.co.x)/(w.co.x-v.co.x))
            p.co.z=108.39
            expanded.append(p);div.append(p)
    def surface(x,y):
        if level_edge:
            return 108.39+_east_weight(x)*(_seated_wing_height(x,y)-108.39)
        return 108.39+.053*max(0.,x+6.3)
    def rib(y,hx,hy,r,h):
        return [skin.bm.verts.new((x,-v,surface(x,v)+h)) for x,v in ring_rect(6.3,y,hx,hy,r,6)]
    features=[(-267.4,9.2),(-255.7,10.9),(-243.8,10.9),(-232.1,9.2)]
    outlines=[rib(y,w,1.52,1.49,0) for y,w in features]
    loops=[expanded,inner,*outlines]
    if level_edge:
        # Field vertices let the shallow channels reach the bowl without a crosswise dam.
        polygons=[[skin.xy(v) for v in loop] for loop in loops]
        field=[]
        for x in (-9.5,-7.4,-6.2,-3.6,-1.8,2.4,7.,12.,16.5,18.7):
            for y in (-281.5,-278.,-273.,-261.5,-249.5,-237.8,-225.,-219.,-215.8):
                xy=(x,-y)
                if contains(xy,polygons[0]) and not any(contains(xy,p) for p in polygons[1:]):
                    field.append(skin.bm.verts.new((*xy,surface(x,y))))
        skin.fill(loops,interior=field)
    else:
        assert len(div)==2
        skin.fill(loops,[tuple(div)])
    for (y,w),first in zip(features,outlines):
        prev=first
        for shrink,hy,h in ((.18,1.37,.07),(.55,1.06,.30),(.93,.75,.55),(1.25,.50,.62)):
            nxt=rib(y,w-shrink,hy,hy*.96,h)
            skin.bridge(prev,nxt,True);prev=nxt
        skin.fill([prev],smooth=False)
    skin.finish()
    return basin
