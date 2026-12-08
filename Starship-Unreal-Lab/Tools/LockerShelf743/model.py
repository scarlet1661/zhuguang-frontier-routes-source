"""B: service plate inset into the unaltered envelope of the K-01 locker shelf. Input cm."""
import json
from math import cos, sin, pi, radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector, geometry

LAB = Path(__file__).resolve().parents[2]
OUT = LAB/'Automation/Evidence/LockerShelf743/r1'
sys.path.insert(0, str(LAB/'Tools'))
from PumpFlanges742.model import Bands, export

CASE, PLATE, POCKET, STEEL = 'mat_0250', 'mat_0006', 'mat_0246', 'mat_0245'
SLOTS = [CASE, PLATE, POCKET, STEEL]
BOLTS = ((-15.4,-23.9),(15.4,23.9))


def rect(x,y,r,n, pry=False):
    pts=[]
    for cx,cy,start in ((x-r,-y+r,-90),(x-r,y-r,0),(-x+r,y-r,90),(-x+r,-y+r,180)):
        for i in range(n+1):
            a=radians(start+90*i/n)
            pts.append((cx+r*cos(a),cy+r*sin(a)))
    if pry:
        # Four tangent radii join the straight walls and the flat back of a milled slot.
        half=[]
        for cx,cy,r,first,last in ((-5.6,-y+.62,.62,-90,0),(-3.98,-y+1.9,1.0,180,90)):
            for i in range(n+1):
                a=radians(first+(last-first)*i/n)
                half.append((cx+r*cos(a),cy+r*sin(a)))
        pts.extend(half+[(-a,b) for a,b in reversed(half)])
    return pts


def circle(c,r,n):
    return [(c[0]+r*cos(i*2*pi/n),c[1]+r*sin(i*2*pi/n)) for i in range(n)]


def inside(x,y,poly):
    hit=False
    for i,(a,b) in enumerate(poly):
        c,d=poly[(i+1)%len(poly)]
        if (b>y)!=(d>y) and x<a+(y-b)*(c-a)/(d-b):
            hit=not hit
    return hit


class Shelf(Bands):
    def __init__(self):
        super().__init__(1)
        self.key={}

    def ring3(self,shape,z):
        result=[]
        for x,y in shape:
            key=tuple(round(v,5) for v in (x,y,z))
            if key not in self.key:
                self.key[key]=len(self.points)
                self.points.append((key[0]/100,-key[1]/100,key[2]/100))
            result.append(self.key[key])
        return result

    def face(self,ids,mat):
        self.faces.append(tuple(ids))
        self.styles.append((mat,False))

    def plane(self,outline,holes,z,mat):
        # A constrained triangulation cuts apertures into the panel itself.
        loops=[outline,*holes]
        verts=[]
        edges=[]
        all_ids=[]
        for loop in loops:
            j=len(verts)
            verts.extend(Vector(p) for p in loop)
            edges.extend((j+k,j+(k+1)%len(loop)) for k in range(len(loop)))
            all_ids.extend(self.ring3(loop,z))
        coords,_,faces,src,_,_=geometry.delaunay_2d_cdt(verts,edges,[],0,1e-5)
        for tri in faces:
            x=sum(coords[i].x for i in tri)/len(tri)
            y=sum(coords[i].y for i in tri)/len(tri)
            if inside(x,y,outline) and not any(inside(x,y,h) for h in holes):
                self.face([all_ids[src[i][0]] for i in tri],mat)

    def profile(self,rows):
        prev=None
        for shape,z,mat,smooth in rows:
            ring=self.ring3(shape,z)
            if prev is not None:
                self.strip(prev,ring,mat,smooth)
            prev=ring
        return prev


def make(lod):
    obj=Shelf()
    n=(5,3,2)[lod]
    slices=(24,18,12)[lod]
    # Body, shallow machined lip, then the darker continuous floor of the recess.
    outer=[
        (21.95,31.95,.95,-6),(22.32,32.32,1.19,-5.84),
        (22.5,32.5,1.35,-5.45),(22.5,32.5,1.35,5.28),
        (22.39,32.39,1.28,5.66),(22.13,32.13,1.14,5.93),
        (21.78,31.78,.99,6),(19.64,28.74,1.05,6),
        (19.44,28.54,.94,5.8),(19.44,28.54,.94,3.65),
        (19.28,28.38,.87,3.48)]
    shell=[(rect(x,y,r,n),z,CASE if i<9 else POCKET, i in (1,2,4,5,6,8,10))
           for i,(x,y,r,z) in enumerate(outer)]
    obj.profile(shell)
    obj.plane(shell[0][0],[],shell[0][1],CASE)
    obj.plane(shell[-1][0],[],shell[-1][1],POCKET)
    # The exterior rim and the central saddle's bearing surface are coplanar, the gap is real.
    panel=[(rect(x,y,r,n,True),z,PLATE,smooth)
           for x,y,r,z,smooth in ((19.0,28.10,.66,4.95,False),(19.12,28.22,.78,5.08,True),
                                   (19.12,28.22,.78,5.81,False),(18.94,28.04,.64,6,True))]
    obj.profile(panel)
    obj.plane(panel[0][0],[],panel[0][1],PLATE)
    holes=[circle(c,1.22,slices) for c in BOLTS]
    obj.plane(panel[-1][0],holes,6,PLATE)
    for c in BOLTS:
        # Conical seat, narrow annular clearance, steel head and an actual hexagonal socket.
        profiles=[(circle(c,r,slices),z,m,s) for r,z,m,s in
                  ((1.22,6,PLATE,False),(1.10,5.90,PLATE,True),(.99,5.71,PLATE,True),
                   (.933,5.71,POCKET,False),(.933,5.91,STEEL,True),(.87,5.97,STEEL,True))]
        obj.profile(profiles)
        hexmouth=circle(c,.416,6)
        obj.plane(profiles[-1][0],[hexmouth],5.97,STEEL)
        lower=obj.profile([(hexmouth,5.97,STEEL,False),(circle(c,.345,6),5.89,STEEL,False),
                           (circle(c,.345,6),5.52,POCKET,False)])
        obj.face(lower,POCKET)
    return obj.mesh('SM_K01_LockerServiceTop_B_LOD'+str(lod),SLOTS)


if __name__=='__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    (OUT/'fbx').mkdir(parents=True,exist_ok=True)
    lods=[]
    for lod in range(3):
        ob=make(lod)
        lods.append(export(ob,OUT/'fbx'/(ob.name+'.fbx')))
        if lod:
            bpy.data.objects.remove(ob,do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'LockerServiceTop-B.blend'))
    (OUT/'geometry.json').write_text(json.dumps(dict(design='B',source='part_02652',sizeCm=[45,65,12],
        saddleBearingShipZ=96,pryFront='ship -Y',pryWidthCm=11.2,pryDepthPlanCm=2.9,
        screwsLocalCm=BOLTS,slots=SLOTS,lods=lods),indent=2),encoding='utf-8')
