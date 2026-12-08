"""Detail the existing B hardware. The drain insert and the two vessel locations stay indexed."""
import math
from collections import deque

import bpy
import bmesh
import numpy as np
from forms import (CUP,KETTLE,STEEL,RUBBER,MIRROR,material,turned,mesh_object,joined,rod,
                   ring_rect,solid,in_plane,radial_frame,orientable_block)


def sections_of_mesh(bm):
    remaining=set(bm.verts)
    while remaining:
        first=remaining.pop()
        queue=deque([first])
        found={first}
        while queue:
            v=queue.popleft()
            for edge in v.link_edges:
                adj=edge.other_vert(v)
                if adj in remaining:
                    remaining.remove(adj)
                    found.add(adj)
                    queue.append(adj)
        yield found


def finger_cut(x):
    u=max(0.,1-abs(x-CUP[0])/4.6)
    return u*u*(3-2*u)


def drain_housing():
    cx,cy=CUP+(0,1.8)
    profile=[(23.62,27.64,1.62,108.76,0),(23.85,27.86,1.78,108.98,0),
             (23.75,27.76,1.73,109.34,.08),(22.64,26.65,1.28,111.92,1.75),
             (22.39,26.42,1.18,112.44,2.16),(22.09,26.12,1.04,112.70,2.28),
             (21.81,25.91,.92,112.82,2.31),(20.25,24.25,.13,112.82,2.31),
             (20.25,24.25,.13,109.47,.05),(19.85,23.85,.14,109.04,0),
             (23.0,27.0,1.32,109.04,0)]
    rings=[]
    for w,d,r,z,dip in profile:
        base=ring_rect(cx,cy,w/2,d/2,r,4)
        p=[]
        for i,(x,y) in enumerate(base):
            p.append((x,y))
            if i==4:
                bx,by=base[5]
                p.extend(((1-t)*x+t*bx,(1-t)*y+t*by) for t in np.linspace(0,1,19)[1:-1])
        rings.append([(x,y,z-(dip*finger_cut(x) if y>cy+d/2-2 else 0)) for x,y in p])
    n=len(rings[0])
    faces=[(a*n+i,a*n+(i+1)%n,(a+1)%len(rings)*n+(i+1)%n,(a+1)%len(rings)*n+i)
           for a in range(len(rings)) for i in range(n)]
    return solid("Drawn steel drain well with lowered finger recess",np.asarray(rings).reshape(-1,3)*MIRROR,
                 faces,material(STEEL),True)


def folded_clip(label,center,deg,r,z,width):
    axis=radial_frame(deg)
    # The top fold captures the outside flange. The lower return is set into its carrier.
    rz=[(-.36,.10),(-.36,.32),(.13,.32),(.41,.17),(.51,-.05),(.51,-.58),
        (.65,-.69),(.91,-.69),(.91,-.89),(.56,-.89),(.30,-.70),(.30,-.10),(.17,.09)]
    rings=[]
    for w,cut in ((-width/2,.08),(-width/2+.13,0),(width/2-.13,0),(width/2,.08)):
        rings.append([in_plane(center,axis,r+dx,w,z+dz-cut) for dx,dz in rz])
    return mesh_object(label,rings,material(STEEL))


def refine_tray(tray,stock_kettle):
    bm=bmesh.new()
    bm.from_mesh(tray.data)
    well=None
    grid=None
    for comp in sections_of_mesh(bm):
        xyz=np.array([tuple(v.co) for v in comp])*MIRROR
        low,hi=xyz.min(0),xyz.max(0)
        if np.allclose(low,[-85.9,-257.1,108.76],atol=.03) and abs(hi[2]-112.82)<.03:
            well=comp
        if np.allclose(low,[-84.,-255.2,112.47],atol=.03) and abs(hi[2]-113.)<.03:
            grid=comp
    assert well and grid
    bmesh.ops.delete(bm,geom=list(well),context="VERTS")
    for v in grid:
        x,minus_y,z=v.co
        # Take a shallow bite out of the actual removable grate above the deeper finger recess.
        w=max(0.,min(1.,(-minus_y+235.9)/4.7))
        v.co.y+=.88*finger_cut(x)*w*w
    bm.to_mesh(tray.data)
    bm.free()
    tray.data.update()
    kettle_points=np.array([tuple(v.co) for v in stock_kettle.data.vertices])*MIRROR
    xy=kettle_points[np.isclose(kettle_points[:,2],118.,atol=.02),:2]-KETTLE
    from mathutils.bvhtree import BVHTree
    stock_kettle.data.calc_loop_triangles()
    tree=BVHTree.FromPolygons([v.co for v in stock_kettle.data.vertices],
                            [f.vertices[:] for f in stock_kettle.data.loop_triangles],all_triangles=True)
    assert len(xy)>4
    clips=[]
    for angle in (141.,38.):
        e,_=radial_frame(angle)
        _,_,_,r=tree.ray_cast((KETTLE[0],-KETTLE[1],118.),(e[0],-e[1],0),30)
        clips.append(folded_clip("Kettle foot keeper",KETTLE,angle,r+.48+1.31+.30,111.82,2.12))
    for angle in (24.,154.):
        clips.append(folded_clip("Cup cheek foot return",CUP,angle,7.5+.36+1.02+.30,113.62,1.72))
    return joined([tray,drain_housing(),*clips],RUBBER)


def refine_spout(spout):
    base=CUP+(8.5,-19.2)
    valve=turned("Serviceable valve housing and union",base,
                 [(110.38,2.10),(110.53,2.54),(110.82,2.75),(111.35,2.74),
                  (111.54,2.50),(111.77,2.45),(112.02,2.52),(112.10,2.61),
                  (118.6,2.60),(120.35,2.39),(120.58,2.12),(120.71,1.82),
                  (121.08,1.77),(121.21,1.78)],STEEL,28)
    valve.data.materials.append(material(RUBBER))
    for f in valve.data.polygons:
        if 111.52<f.center.z<111.78 or 120.68<f.center.z<121.21:
            f.material_index=1
    axis=radial_frame(16.)
    pivot=rod("Valve spindle",[in_plane(base,axis,r,0,117.70) for r in (2.0,2.58,3.42,3.69)],
              [1.52,1.52,1.26,1.15],material(STEEL),20)
    paddle=orientable_block("Thumb paddle",base,axis,3.16,7.12,2.42,117.48,118.77,RUBBER,.82)
    rings=[]
    for z,r in ((143.03,1.47),(143.19,1.74),(143.38,1.82),(144.33,1.82),(144.53,1.71),(144.61,1.44)):
        ring=[]
        for a in np.linspace(0,math.tau,32,endpoint=False):
            # Two tool flats on the unscrewing collar.
            flat_radius=max(1.44,r-.14)
            rr=min(r,flat_radius/max(abs(math.cos(a-.35)),.01))
            ring.append((CUP[0]+rr*math.cos(a),CUP[1]+rr*math.sin(a),z))
        rings.append(ring)
    # Sleeve stays open over the existing aerator; the B outlet recess is visible from below.
    for z,r in ((144.61,1.34),(144.33,1.34),(143.20,1.39),(143.03,1.39)):
        rings.append([(CUP[0]+r*math.cos(a),CUP[1]+r*math.sin(a),z) for a in np.linspace(0,math.tau,32,endpoint=False)])
    n=len(rings[0])
    faces=[(j*n+i,j*n+(i+1)%n,((j+1)%len(rings))*n+(i+1)%n,((j+1)%len(rings))*n+i)
           for j in range(len(rings)) for i in range(n)]
    collar=solid("Removable aerator collar",np.array(rings).reshape(-1,3)*MIRROR,faces,material(STEEL),True)
    return joined([spout,valve,pivot,paddle,collar],STEEL)
