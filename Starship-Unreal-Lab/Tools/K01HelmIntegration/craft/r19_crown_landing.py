"""Fit the crown panel to its existing seal and replace the two pull hinges in ship cm."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from r18_roof_hatch import Metalwork

SKIN = "Crown access | removable drawn skin with two recessed pulls"
PIVOT_X, PIVOT_Z = 565.92, 241.65
EAR_Y, EAR_HALF = 2.08, .32
PIN_R, EYE_R, BUSH_R = .255, .285, .303
SHRINK = .32
N = 48


def land_skin(panel):
    # At each end of the rolled hem the original seal had cut through the reverse.
    # Offset the radial section of the hem on both faces; the cups, two structural
    # draws and back tongues retain their original vertices and physical locations.
    mesh = panel.data
    boundary_size = 44
    layer = 28*boundary_size
    if len(mesh.vertices) != 2*layer+48:
        raise ValueError('Unexpected crown skin topology')
    for face in (0, layer):
        for row in (0,25,26,27):
            for i in range(boundary_size):
                k,j = divmod(i,11)
                a = (k+j/10)*math.pi/2
                p = mesh.vertices[face+row*boundary_size+i].co
                p.x -= SHRINK*math.cos(a)
                p.y -= SHRINK*math.sin(a)
    mesh.update()


def section(geometry, y, radius):
    return geometry.loop([(PIVOT_X-radius*math.cos(math.tau*(i/N-.5)),y,
                           PIVOT_Z+radius*math.sin(math.tau*(i/N-.5))) for i in range(N)])


def eye(geo, center):
    # The closed ring has a straight foot pressed .055 cm into the local floor
    # of the drawn cup. At the aisle side it is rounded around the actual bore.
    def outer(y, bevel):
        path=[]
        for i in range(N):
            a=math.tau*(i/N-.5); c=math.cos(a); s=math.sin(a)
            radius=.505 if s<=0 else min(.505/max(.001,abs(c)-.42*s),.525/max(.001,s))
            radius-=bevel
            path.append((PIVOT_X-radius*c,y,PIVOT_Z+radius*s))
        return geo.loop(path)
    rings=[outer(center-EAR_HALF,.042),outer(center-.267,0),outer(center+.267,0),
           outer(center+EAR_HALF,.042),section(geo,center+EAR_HALF,EYE_R+.025),
           section(geo,center+.29,EYE_R),section(geo,center-.29,EYE_R),
           section(geo,center-EAR_HALF,EYE_R+.025)]
    for i,r in enumerate(rings):
        geo.join(r,rings[(i+1)%len(rings)],3)


def pin(geo,y):
    # Upset narrow heads locate the shaft axially on the two outside ear faces.
    a=EAR_Y+EAR_HALF
    rings=[section(geo,y+dy,r) for dy,r in
           ((-a-.17,.31),(-a-.142,.365),(-a-.041,.365),(-a,.326),
            (-a,PIN_R),(a,PIN_R),(a,.326),(a+.041,.365),(a+.142,.365),(a+.17,.31))]
    geo.face(rings[0],4)
    for first,second in zip(rings,rings[1:]):geo.join(first,second,4)
    geo.face(rings[-1],4)


def stitch(geo,a,b):
    # Rectangular piercings receive the 24-vertex bowed-wire roots. Find the
    # cyclic correspondence from working positions so the blend cannot twist.
    points=geo.points
    def best():
        for sequence in (b,list(reversed(b))):
            for offset in range(len(b)):
                dst=sequence[offset:]+sequence[:offset]
                yield sum((Vector(points[u])-Vector(points[v])).length_squared for u,v in zip(a,dst)),dst
    _,dst=min(best(),key=lambda pair:pair[0])
    geo.join(a,dst,4)


def bow(geo,y):
    # The eyes on the outside are fixed. This centre bearing and U-grip form one
    # continuous, hollow moving part; the two grip roots open into the sleeve.
    half=1.60
    rows=[-half,-1.55,-1.45,-1.325,-1.2,-1.075,-.95,.95,1.075,1.2,1.325,1.45,1.55,half]
    shell=[section(geo,y+v,.385 if abs(v)==half else .418) for v in rows]
    for j,(r,q) in enumerate(zip(shell,shell[1:])):
        for i in range(N):
            if 20<=i<28 and (2<=j<6 or 7<=j<11):continue
            k=(i+1)%N;geo.face((r[i],r[k],q[k],q[i]),4,True)
    inside=[section(geo,y-half,BUSH_R+.025),section(geo,y-half+.035,BUSH_R),
            section(geo,y+half-.035,BUSH_R),section(geo,y+half,BUSH_R+.025)]
    for r,q in zip([shell[0]]+inside,inside+[shell[-1]]):geo.join(r,q,4)
    openings=[]
    for j in (2,7):
        openings.append(shell[j][20:29]+[shell[j+k][28] for k in range(1,5)]+
                        list(reversed(shell[j+4][20:28]))+[shell[j+k][20] for k in (3,2,1)])
    route=[(-.53,-1.2),(-.70,-1.20),(-.94,-1.28),(-1.25,-1.50),
           (-1.80,-1.92),(-2.42,-2.24),(-3.05,-2.30),(-3.66,-2.23),
           (-4.29,-2.04),(-4.80,-1.70),(-5.08,-1.15),(-5.22,-.57),
           (-5.24,0),(-5.22,.57),(-5.08,1.15),(-4.80,1.70),
           (-4.29,2.04),(-3.66,2.23),(-3.05,2.30),(-2.42,2.24),
           (-1.80,1.92),(-1.25,1.50),(-.94,1.28),(-.70,1.20),(-.53,1.20)]
    loops=[]
    for i,(x,v) in enumerate(route):
        lower=route[max(i-1,0)];upper=route[min(i+1,len(route)-1)]
        tangent=Vector((upper[0]-lower[0],upper[1]-lower[1])).normalized()
        z=PIVOT_Z-.24*max(0,min(1,(-x-.53)/2.6))
        loops.append(geo.loop([(PIVOT_X+x-tangent.y*.267*math.cos(math.tau*k/24),
                                y+v+tangent.x*.267*math.cos(math.tau*k/24),
                                z+.232*math.sin(math.tau*k/24)) for k in range(24)]))
    stitch(geo,openings[0],loops[0]);stitch(geo,openings[1],loops[-1])
    for a,b in zip(loops,loops[1:]):geo.join(a,b,4)


def rebuild_pull(y):
    tag='port' if y>0 else 'starboard'
    target=bpy.data.objects['Crown access | '+tag+' folding pull and pivot']
    geo=Metalwork();groups={}
    def part(name,fn,point):
        start=len(geo.points);fn(geo,point);groups[name]=list(range(start,len(geo.points)))
    part('Fixed ear -Y',eye,y-EAR_Y);part('Fixed ear +Y',eye,y+EAR_Y)
    part('Captive pivot spindle',pin,y);part('Rotating bow and sleeve',bow,y)
    used=sorted({i for f in geo.faces for i in f}); numbering={i:j for j,i in enumerate(used)}
    geo.points=[geo.points[i] for i in used]
    geo.faces=[tuple(numbering[i] for i in f) for f in geo.faces]
    groups={n:[numbering[i] for i in ids if i in numbering] for n,ids in groups.items()}
    name='Crown pull R19 temporary '+tag
    geo.make(name);blank=bpy.data.objects[name]
    target.data=blank.data
    bpy.data.objects.remove(blank,do_unlink=True)
    for name,ids in groups.items():target.vertex_groups.new(name=name).add(ids,1.,'REPLACE')
    return target.name


def apply():
    panel=bpy.data.objects[SKIN]
    if 'r19HemOffsetCm' in panel:raise ValueError('Crown landing already applied')
    land_skin(panel)
    panel['r19HemOffsetCm']=SHRINK
    changes=[panel.name,rebuild_pull(-22.),rebuild_pull(22.)]
    bpy.context.view_layer.update()
    return changes
