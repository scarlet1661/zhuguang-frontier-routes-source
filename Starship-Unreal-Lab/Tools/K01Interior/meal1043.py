"""Dress H23's half portion against the original cooked 825 atlas, in ship cm."""
import math, random
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

def refine(entries):
    food={name.split(' | ')[-1]:bpy.data.objects[name] for name,r in entries.items() if r['zone']=='DiningFactory9'}
    assert len(food)==12
    rice=food['steamed rice, half eaten']
    grains=food['loose rice grains']
    egg=food['fried egg white, bitten']
    # The historical material bakes a browned rim INTO EggWhite. Follow the actual
    # uneven perimeter; keep the eaten edge pale. One chart covers the entire white.
    m=egg.data
    assert len(m.vertices)==2*(1+96*14)
    uv=m.uv_layers.active.data
    for loop in m.loops:
        vi=loop.vertex_index
        j=vi%1345
        angle=math.tau*((j-1)//14)/96
        t=((j-1)%14+1)/14 if j else 0
        dx,dy=m.vertices[j].co.xy-m.vertices[0].co.xy
        r=math.hypot(dx,dy)
        cut=min(1,max(0,(r/max(t,.001)-2.35)/1.65))
        extent=(.69+.30*cut+.034*math.sin(angle*5)+.042*math.sin(11*angle+1))
        f=t*extent*(.984 if vi>=1345 else 1)/2.23
        uv[loop.index].uv=((.5-.92*f*math.cos(angle))/4,(1.5+.92*f*math.sin(angle))/2)
    # Relax the tall central peak. Use the very same displacement field for
    # every topping. The unmodified base and the porcelain stay registered.
    yaw=math.radians(-49)
    c,s=math.cos(yaw),math.sin(yaw)
    for ob in food.values():
        mesh=ob.data
        for point in mesh.vertices:
            p=point.co
            x,y=p.x-184.2,-p.y-227.9
            p.x,p.y=184.2+x*c-y*s,-227.9-x*s-y*c
            p.z-=.405*max(0,p.z-90.99)
            if ob is food['yolk']:
                p.z+=.016+max(0,p.z-92.5)*.17
        mesh.update()
    def tree(ob):
        return BVHTree.FromPolygons([v.co for v in ob.data.vertices],[p.vertices[:] for p in ob.data.polygons])
    bed=tree(rice)
    obstacles=[tree(ob) for ob in food.values() if ob!=rice]
    rng=random.Random(23841)
    bm=grains.data
    coords=[tuple(q.co) for q in bm.vertices]
    polygons=[tuple(p.vertices) for p in bm.polygons]
    maps=[[tuple(bm.uv_layers.active.data[i].uv) for i in p.loop_indices] for p in bm.polygons]
    # Scatter short rounded kernels on actual exposed triangles, following the
    # slope. Collision tests use the finished kernel hull, not its centre.
    grid={}
    def bucket(v):return (math.floor(v.x*2),math.floor(v.y*2))
    def register(v,t):grid.setdefault(bucket(v),[]).append(t)
    added=0
    for trial in range(3300):
        center,n,_,_=bed.ray_cast((184.2+rng.uniform(-8,8),-227.9+rng.uniform(-8,8),100),(0,0,-1))
        if center is None or n.z<.44 or center.z<89.55:continue
        angle=rng.uniform(-math.pi,math.pi)
        a=Vector((math.cos(angle),math.sin(angle),0))
        a=(a-n*n.dot(a)).normalized()
        b=n.cross(a)
        length=rng.uniform(.20,.29)
        width=rng.uniform(.093,.124)
        center+=n*(width+.009)
        ix,iy=bucket(center)
        if any(t.find_nearest(center,width+.004)[0] is not None for t in obstacles):continue
        close=[t for u in range(ix-2,ix+3) for v in range(iy-2,iy+3) for t in grid.get((u,v),())]
        if any(t.find_nearest(center,width+.004)[0] is not None for t in close):continue
        vtx=[];faces=[];st=[]
        for w,d in ((-.98,.0),(-.74,.77),(-.21,1),(.26,.98),(.76,.73),(1,0)):
            for i in range(6 if d else 1):
                alpha=i*math.tau/6
                vtx.append(center+a*(length*w)+b*(width*d*math.cos(alpha))+n*(width*(d*math.sin(alpha)+.1*w*w)))
                st.append(((.5+.41*w)/4,(.5+.38*math.cos(alpha)*d)/2))
        for i in range(6):
            j=(i+1)%6
            faces.extend([(0,1+j,1+i),(25,19+i,19+j)])
            for k in (1,7,13):faces.append((k+i,k+j,k+j+6,k+i+6))
        test=BVHTree.FromPolygons(vtx,faces)
        if test.overlap(bed) or any(test.overlap(t) for t in obstacles+close):continue
        register(center,test)
        for face in faces:
            polygons.append(tuple(len(coords)+j for j in face))
            maps.append([st[j] for j in face])
        coords.extend(vtx)
        added+=1
        if added>=560:break
    layer=bm.uv_layers.active.name
    bm.clear_geometry()
    bm.from_pydata(coords,[],polygons)
    bm.update()
    bm.polygons.foreach_set('use_smooth',np.ones(len(polygons),dtype=bool))
    tex=bm.uv_layers.active or bm.uv_layers.new(name=layer)
    tex.data.foreach_set('uv',np.array([v for face in maps for v in face],dtype='f4').ravel())
    bm.update()
    for ob in food.values():
        mesh=ob.data
        mesh.calc_loop_triangles()
        pts=np.array([tuple(ob.matrix_world@v.co) for v in mesh.vertices])*[1,-1,1]
        entries[ob.name].update(boundsMin=pts.min(0).tolist(),boundsMax=pts.max(0).tolist(),triangles=len(mesh.loop_triangles))
    return dict(extraGrains=added,rim='EggWhite825',rotation=-49)

