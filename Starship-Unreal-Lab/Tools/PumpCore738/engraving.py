"""Cut lettering into an existing set of faces; retain the original border vertices."""
from collections import defaultdict
import math

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt


def outlines(font,width,height):
    curve=bpy.data.curves.new('C-02 cutting pattern','FONT')
    curve.font=font
    curve.body='C-02'
    curve.resolution_u=5
    obj=bpy.data.objects.new('Temporary cutting pattern',curve)
    bpy.context.collection.objects.link(obj)
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    geo=ev.to_mesh()
    geo.calc_loop_triangles()
    raw=[v.co.xy.copy() for v in geo.vertices]
    left,right=min(p.x for p in raw),max(p.x for p in raw)
    low,high=min(p.y for p in raw),max(p.y for p in raw)
    uv=[Vector(((p.x-(left+right)/2)*width/(right-left),(p.y-(low+high)/2)*height/(high-low))) for p in raw]
    faces=[]
    for f in geo.loop_triangles:
        i,j,k=f.vertices
        if (uv[j]-uv[i]).cross(uv[k]-uv[i])<0:
            j,k=k,j
        faces.append((i,j,k))
    ev.to_mesh_clear()
    bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.curves.remove(curve)
    return uv,faces


class Collar:
    width,height,depth=7.05,2.43,.17
    step=math.tau/40
    radius=8.15
    chord=2*radius*math.sin(step/2)

    def __init__(self,bearing):
        self.angle=math.radians(bearing)

    def uv(self,v):
        x,y,z=v.co
        delta=(self.angle-math.atan2(-y,x)+math.pi)%math.tau-math.pi
        return Vector((self.chord*delta/self.step,100*z-15.225))

    def target(self,f):
        uvs=[self.uv(v) for v in f.verts]
        return (len(uvs)==4 and all(abs(abs(v.y)-1.425)<.001 for v in uvs) and
                all(abs(math.hypot(v.co.x,v.co.y)*100-self.radius)<.001 for v in f.verts) and
                all(abs(v.x)<4*self.chord+.001 for v in uvs))

    def position(self,q,offset):
        u,v=q
        n=math.floor(u/self.chord)
        fraction=u/self.chord-n
        a=self.angle-n*self.step
        # Linear interpolation on the actual forty-sided band, including its original facet edges.
        dx=(1-fraction)*math.cos(a)+fraction*math.cos(a-self.step)
        dy=(1-fraction)*math.sin(a)+fraction*math.sin(a-self.step)
        r=self.radius+offset
        return Vector((r*dx*.01,-r*dy*.01,(15.225+v)*.01))


class Shelf:
    width,height,depth=5.95,1.87,.14

    def uv(self,v):
        return Vector((-v.co.x*100,-v.co.y*100+8.06))

    def target(self,f):
        return len(f.verts)==8 and all(abs(v.co.z*100-1.2)<.001 for v in f.verts)

    def position(self,q,offset):
        u,v=q
        return Vector((-.01*u,(8.06-v)*.01,(1.2+offset)*.01))


def cut(detail,form,font):
    bm=detail.mesh
    sectors=[f for f in bm.faces if form.target(f)]
    assert len(sectors)==(8 if isinstance(form,Collar) else 1)
    shell_mat=sectors[0].material_index
    assert all(f.material_index==shell_mat for f in sectors)
    detail.protected=[f for f in detail.protected if f not in sectors]
    detail.before=detail.fingerprint()
    points,glyph=outlines(font,form.width,form.height)
    glyph_count=len(points)
    old_vertices=sorted({v for f in sectors for v in f.verts},key=lambda v:tuple(v.co))
    old_edges={e for f in sectors for e in f.edges}
    ids={}
    for v in old_vertices:
        ids[v]=len(points)
        points.append(form.uv(v))
    constraints=sorted(tuple(sorted(ids[v] for v in e.verts)) for e in old_edges)
    coords,_,faces,origin,_,inside=delaunay_2d_cdt(points,constraints,glyph,0,1e-6,True)
    assert all(len(f)==3 for f in faces)
    bmesh.ops.delete(bm,geom=sectors,context='FACES_ONLY')
    for e in old_edges:
        if not e.link_faces:
            bm.edges.remove(e)
    # Top, bevel and floor are faces of this casting, sharing edges with the surrounding metal.
    top={}; floor={}; lip={}
    for i,source in enumerate(origin):
        ref=[s for s in source if s>=glyph_count]
        if ref: top[i]=old_vertices[ref[0]-glyph_count]
    edges=defaultdict(list)
    for f,parents in zip(faces,inside):
        for i,j in zip(f,f[1:]+f[:1]):
            edges[min(i,j),max(i,j)].append((bool(parents),i,j))
    boundaries=[]
    normals=defaultdict(lambda:Vector((0.0,0.0)))
    for uses in edges.values():
        if len(uses)==2 and uses[0][0]!=uses[1][0]:
            _,i,j=next(u for u in uses if u[0])
            tangent=(coords[j]-coords[i]).normalized()
            inward=Vector((-tangent.y,tangent.x))
            normals[i]+=inward; normals[j]+=inward
            boundaries.append((i,j))
    assert len(boundaries)>30
    inset_width=dict.fromkeys(normals,.032)
    for triangle,parents in zip(faces,inside):
        if parents:
            a,b,c=[coords[i] for i in triangle]
            altitude=abs((b-a).cross(c-a))/max((b-a).length,(c-a).length,(b-c).length)
            for i in triangle:
                if i in inset_width:
                    inset_width[i]=min(inset_width[i],.12*altitude)
    def vert(index,level):
        cache=(top,lip,floor)[level]
        if index not in cache:
            # Fine chamfer projects 0.32 mm inward; the groove bottom is 1.4 or 1.7 mm deep.
            inset=normals[index].normalized()*inset_width[index] if index in normals and level else Vector((0,0))
            offset=(0,-.045,-form.depth)[level]
            cache[index]=bm.verts.new(form.position(coords[index]+inset,offset))
        return cache[index]
    def add(vertices,mat):
        face=bm.faces.new(vertices)
        face.material_index=mat
        detail.project_uv(face)
        return face
    cut_floor=detail.material('mat_0000')
    cut_edge=detail.material('mat_0004')
    total_floor=0
    for indices,parents in zip(faces,inside):
        level=2 if parents else 0
        result=add([vert(i,level) for i in indices],cut_floor if parents else shell_mat)
        total_floor+=bool(parents)
        mid=sum((coords[i] for i in indices),Vector((0,0)))/3
        assert result.normal.dot(form.position(mid,1)-form.position(mid,0))>0, (type(form).__name__,level,
            list(result.normal),[tuple(coords[i]) for i in indices],result.calc_area())
    for i,j in boundaries:
        add([vert(i,0),vert(j,0),vert(j,1),vert(i,1)],cut_edge)
        add([vert(i,1),vert(j,1),vert(j,2),vert(i,2)],shell_mat)
    assert all(e.is_manifold for v in floor.values() for e in v.link_edges)
    # Choose a point inside the widest stroke of each glyph; real ray intersections
    # must hit below the old face. The enclosed counter of the zero stays at the surface.
    ordered=sorted((min(points[i].x for i in f),max(points[i].x for i in f),f) for f in glyph)
    groups=[]
    for left,right,f in ordered:
        if not groups or left>groups[-1][0]+1e-4:
            groups.append([right,[]])
        groups[-1][0]=max(groups[-1][0],right)
        groups[-1][1].append(f)
    assert len(groups)==4
    bvh=BVHTree.FromBMesh(bm)
    def depth_at(q):
        start=form.position(q,.75); outside=form.position(q,0)
        direction=(outside-start).normalized()
        hit,*_=bvh.ray_cast(start,direction,.02)
        assert hit is not None
        return round((hit-outside).dot(direction)*100,4)
    samples={}
    for ch,(_,group) in zip('C-02',groups):
        def area(f):
            a,b,c=[points[i] for i in f]
            return abs((b-a).cross(c-a))
        q=sum((points[i] for i in max(group,key=area)),Vector((0,0)))/3
        samples[ch]=depth_at(q)
        assert abs(samples[ch]-form.depth)<.025,(ch,samples)
        if ch=='0':
            glyph_pts=[points[i] for f in group for i in f]
            samples['zero_counter']=depth_at(Vector(((min(v.x for v in glyph_pts)+max(v.x for v in glyph_pts))/2,0)))
            assert abs(samples['zero_counter'])<.02,samples
    return dict(sizeCm=[form.width,form.height],depthCm=form.depth,rayDepthCm=samples,
                recessedTriangles=total_floor,closedWallEdges=len(boundaries),materialAboveOriginal=0)
