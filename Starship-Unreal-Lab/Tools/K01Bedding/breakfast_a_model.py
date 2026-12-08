"""Replace the breakfast in the existing stoneware, in Kestrel ship centimetres."""
from collections import Counter
from math import cos, sin, tau, pi, hypot, exp, sqrt, atan2
from pathlib import Path
import json
import random
import sys

import bmesh
import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sliding_fronts as geo
from meal_seat_b import face_key, join

AREA = geo.STUDY / "galley-dining-b"
OUT = geo.LAB / "Automation/Evidence/K01Breakfast823/model-r2"
BASE = AREA / "seat-b-round/model"
NATIVE = AREA / "seat-b-fine"
DESK, BOWL = "part_00180", "Stoneware-bowl-and-breakfast"
MAT = "M_K01_Breakfast"
CELLS = ("EggWhite", "Lace", "Yolk", "RiceBed", "RiceGrain", "Stem", "Leaf", "Seared")
CX, CY, BOTTOM = 184.2, 227.9, 87.50
RNG = random.Random(823)


def read(p):
    return json.loads(p.read_bytes())


def floor_z(x, y):
    # The 44-sided existing bowl has a flat inner base and an upward turned rim.
    r = hypot(x,y) / cos(pi/44)
    return float(np.interp(r, [0,3.55,6.24,8.08,9.77,10.48,10.88,11.10],
                          [1.42,1.42,1.83,2.66,3.78,4.48,5.18,5.40]))


def bed_height(x,y):
    r = hypot(x,y)
    # Overlapping spoonfuls produce shoulders of different heights, small valleys
    # between them, and a shallow landing beneath the fried egg.
    mound=1.60*exp(-((x-1.8)/4.85)**2-((y-3.9)/4.25)**2)
    mounds=((-2.20,4.2,1.8,2.1,.90),(.05,5.6,1.6,1.9,1.13),
            (2.35,3.15,2.,2.4,1.22),(4.75,4.85,2.3,2.0,.96),
            (5.41,1.6,1.35,1.9,.72),(-1.64,1.86,1.2,1.3,.56))
    mound+=sum(h*exp(-((x-cx)/rx)**2-((y-cy)/ry)**2) for cx,cy,rx,ry,h in mounds)
    front=smooth((y+1.34)/3.20)*smooth((egg_dist(x,y)-.72)/.57)
    clump=.15*sin(1.73*x+.29*y)*sin(1.38*y-.4)+.07*sin(2.82*y+.75*x)
    surface=max(floor_z(x,y)+.18,3.74-.013*r*r+.048*sin(.72*x+.41*y))
    surface+=front*(mound+clump)
    edge=smooth((r/bed_rim(atan2(y,x))-.85)/.15)
    return (1-edge)*surface+edge*(floor_z(x,y)+.13)


def guard(v):
    return min(1.,max(0.,v))


def smooth(t):
    t=guard(t)
    return t*t*(3.-2*t)


def bed_rim(a):
    # The front foundation disappears under the food. A little bare stoneware
    # remains to either side, and the served rice breaks up the back silhouette.
    radii=(8.28,8.91,9.48,9.08,9.36,8.46,8.23,8.38,
           8.61,8.48,7.28,6.11,7.28,8.26,8.56,8.44)
    t=(a/tau%1)*len(radii)
    i=int(t)
    return radii[i]+(radii[(i+1)%len(radii)]-radii[i])*smooth(t-i)+.14*sin(11*a+.6)+.06*sin(18*a)


def atlas(cell,u,v):
    i=CELLS.index(cell)
    return ((i%4+.04+.92*guard(u))/4., (1-i//4+.04+.92*guard(v))/2.)


class Food:
    def __init__(self,name):
        self.name = "Breakfast-"+name
        self.verts, self.faces, self.tex = [], [], []
        self.cells=Counter()

    def point(self,x,y,z):
        self.verts.append((x,y,z))
        return len(self.verts)-1

    def face(self,indices,cell,uv=None):
        if uv is None:
            uv=[(.5+self.verts[i][0]/21.,.5+self.verts[i][1]/21.) for i in indices]
        self.faces.append(tuple(indices))
        self.tex.append([atlas(cell,u,v) for u,v in uv])
        self.cells[cell]+=len(indices)-2

    def emit(self,uvnames):
        me=bpy.data.meshes.new(self.name)
        me.from_pydata([(CX-x,-CY-y,BOTTOM+z) for x,y,z in self.verts],[],self.faces)
        me.materials.append(geo.material(MAT))
        for face in me.polygons:
            face.use_smooth=True
        for name in uvnames:
            layer=me.uv_layers.new(name=name)
            for face,uvs in zip(me.polygons,self.tex,strict=True):
                for loop,uv in zip(face.loop_indices,uvs,strict=True):
                    layer.data[loop].uv=uv
        bm=bmesh.new()
        bm.from_mesh(me)
        assert all(e.is_manifold for e in bm.edges),self.name
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(me)
        bm.free()
        me.update()
        me.set_sharp_from_angle(angle=pi*.32)
        ob=bpy.data.objects.new(self.name,me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def rings(part,rings,cell):
    for a,b in zip(rings,rings[1:]):
        for i in range(len(a)):
            j=(i+1)%len(a)
            part.face((a[i],a[j],b[j],b[i]),cell)


def rice_bed():
    part=Food("Rice-bed")
    n=76
    bottom,top=[],[]
    for radius in np.linspace(.05,1.,20):
        layer=[]
        for i in range(n):
            a=tau*i/n
            # Narrower on the open side in front of the vegetables.
            rim=bed_rim(a)
            r=radius*rim
            x,y=r*cos(a),r*sin(a)
            z=bed_height(x,y)
            layer.append(part.point(x,y,z))
            if radius==1.:
                bottom.append(part.point(x*.997,y*.997,floor_z(x,y)+.025))
        top.append(layer)
    rings(part,top,"RiceBed")
    center=part.point(0,0,bed_height(0,0))
    under=part.point(0,0,floor_z(0,0)+.03)
    for i in range(n):
        j=(i+1)%n
        part.face((center,top[0][i],top[0][j]),"RiceBed")
        part.face((top[-1][i],bottom[i],bottom[j],top[-1][j]),"RiceBed")
        # Follow the sloping wall under the rice, instead of spanning a hollow chord.
    low=[bottom]
    for radius in (.80,.60,.38):
        low.append([part.point(x*radius,y*radius,floor_z(x*radius,y*radius)+.035)
                    for x,y,z in [part.verts[i] for i in bottom]])
    rings(part,low,"RiceBed")
    for i in range(n):
        part.face((under,low[-1][i],low[-1][(i+1)%n]),"RiceBed")
    return part


EX,EY,EW,EH = 2.05,-3.45,5.53,3.93
CONTOUR=(1.02,.99,1.05,1.01,.98,1.10,1.04,1.01,.91,1.02,1.06,.97,.92,1.07,1.03,.98,1.06)


def outline(a):
    t=(a/tau%1.)*len(CONTOUR)
    k=int(t)
    frac=t-k
    next_value=CONTOUR[(k+1)%len(CONTOUR)]
    return CONTOUR[k]+(next_value-CONTOUR[k])*frac*frac*(3-2*frac)+.012*sin(23*a-.7)+.007*sin(37*a+.4)


def egg_dist(x,y):
    u,v=(x-EX)/EW,(y-EY)/EH
    return hypot(u,v)/outline(atan2(v,u))


def rice_grains():
    part=Food("Rice-grains")
    # A handful of short-grain clusters pressed together where the rice was scooped.
    # Staggered sampling and local common tangents keep neighbours coherent.
    spacing=.54
    centres=[]
    for row in range(34):
        for col in range(33):
            x=(col+.5*(row%2)-16)*spacing+RNG.uniform(-.18,.18)
            y=(row-15)*spacing*.88+RNG.uniform(-.16,.16)
            d=((x-1.45)/6.25)**2+((y-3.05)/5.95)**2
            noisy_edge=.98+.13*cos(4*atan2(y-3.05,x-1.45))+.07*sin(2.7*x-.56*y)
            if d>noisy_edge or hypot(x,y)>9.32 or egg_dist(x,y)<1.025 or x<-3.3 and y<3.1:
                continue
            grouped=.09*sin(.86*x+1.13*y)*cos(1.27*x-.41*y)
            if RNG.random() > (.84+grouped if d<.82 else .68+grouped):
                continue
            angle=.52*sin(x*.67+.3*y)+1.04*cos(.75*y-.2*x)+RNG.uniform(-1.,1.)
            centres.append((x,y,angle))
    for bx,by,angle in ((7.47,3.30,1.15),(6.71,5.77,-.42),(-1.99,7.83,.65),
                        (3.46,8.52,1.37),(7.60,.85,-.76),(-3.59,5.85,-.30)):
        # Loose peripheral clusters rest where the main spoonful falls away.
        for ox,oy,turn in ((0.,0.,.14),(.31,.10,-.43),(-.16,.30,.22),(.32,.47,.51)):
            centres.append((bx+ox,by+oy,angle+turn))
    for x,y,angle in centres:
        size=RNG.uniform(.82,1.14)
        length=size*RNG.uniform(.32,.408)
        width=size*RNG.uniform(.159,.219)
        height=width*RNG.uniform(.71,.99)
        c,s=cos(angle),sin(angle)
        z=bed_height(x,y)+height*RNG.uniform(.14,.56)
        dx=(bed_height(x+.05,y)-bed_height(x-.05,y))/.10
        dy=(bed_height(x,y+.05)-bed_height(x,y-.05))/.10
        bias=RNG.uniform(-.16,.16)
        shells=[]
        def point(u,v,h):
            tx,ty=c*u-s*v,s*u+c*v
            # A grain bridges the mound's steep lip and settles against the stoneware.
            return part.point(x+tx,y+ty,max(z+dx*tx+dy*ty+h,floor_z(x+tx,y+ty)+.04))
        tips = [point(-length,0,-.04),point(length,0,.01)]
        for u,r in ((-.83,.53),(-.48,.91),(.05,1),(.59,.83),(.87,.41)):
            shells.append([point(u*length,(cos(tau*k/7)*r+bias*(1-u*u))*width,
                                sin(tau*k/7)*height*r+.05*(1-u*u)) for k in range(7)])
        seq=[-.83,-.48,.05,.59,.87]
        for a,b,u,v in zip(shells,shells[1:],seq,seq[1:]):
            for k in range(7):
                j=(k+1)%7
                part.face((a[k],a[j],b[j],b[k]),"RiceGrain",
                          [((t+1)/2,w) for t,w in ((u,k/7),(u,(k+1)/7),(v,(k+1)/7),(v,k/7))])
        for k in range(7):
            j=(k+1)%7
            for side,tip,u,pol in ((0,tips[0],.085,0),(-1,tips[1],.935,1)):
                part.face((tip,shells[side][k],shells[side][j]),"RiceGrain",[(pol,.5),(u,k/7),(u,(k+1)/7)])
    return part,len(centres)


def egg_base(x,y):
    return bed_height(x,y)+.12


def white_height(x,y):
    u,v=(x-EX)/EW,(y-EY)/EH
    a=atan2(v,u)
    t=hypot(u,v)/outline(a)
    curls=sum(h*exp(-(atan2(sin(a-k),cos(a-k))/w)**2) for k,w,h in
              ((-.72,.37,.35),(1.73,.30,.41),(2.99,.25,.23),(-2.57,.20,.19),(.51,.15,.22)))
    skirt=guard((t-.75)/.25)
    bubbles=(.08*sin(3*x+.8*y)*sin(2.3*y)+.07*cos(3.4*y-.5*x))*guard((t-.54)*2)
    return egg_base(x,y)+.15+.32*exp(-((u-.04)**2+(v-.08)**2)*2.5)+skirt**1.7*curls+bubbles


def egg_white():
    part=Food("Egg-white")
    n=112
    middle=[.14,.28,.42,.56,.69,.79,.86]
    levels=middle+[.90,.935,.97,1.]
    top,under=[],[]
    # Slightly open lace holes are confined to three short, actually crisped arcs.
    holes={(8,i) for i in (14,15,39,87)}|{(9,i) for i in (19,43,84,91)}
    def browning(a):
        return max(h*exp(-(atan2(sin(a-k),cos(a-k))/w)**2) for k,w,h in
                   ((.83,.54,.81),(2.13,.49,.99),(-1.40,.65,1.),(-2.58,.39,.69),(.12,.20,.37)))
    for r in levels:
        hi,lo=[],[]
        for i in range(n):
            a=tau*i/n
            rim=outline(a)
            # Make the browned edge narrow on the near face and broader at lifted corners.
            start=.988-.12*browning(a)
            t=r if r<=.86 else .86+(start-.86)*(r-.86)/.04 if r<=.90 else start+(1-start)*(r-.90)/.10
            x=EX+EW*t*rim*cos(a)
            y=EY+EH*t*rim*sin(a)
            h=white_height(x,y)
            hi.append(part.point(x,y,h))
            lo.append(part.point(x,y,h-(.065+.15*(1.-t)**.6)))
        top.append(hi)
        under.append(lo)
    for level in range(len(levels)-1):
        for i in range(n):
            if (level,i) in holes:
                continue
            j=(i+1)%n
            for sheet in (top,under):
                ids=(sheet[level][i],sheet[level][j],sheet[level+1][j],sheet[level+1][i])
                if level<7 or browning(tau*(i+.5)/n)<.09:
                    tex=[(.5+(part.verts[k][0]-EX)/(EW*2.23),.5+(part.verts[k][1]-EY)/(EH*2.23)) for k in ids]
                    part.face(ids,"EggWhite",tex)
                else:
                    u=(i%14)/14
                    tex=[(u,(level-7)/3),(u+1/14,(level-7)/3),(u+1/14,(level-6)/3),(u,(level-6)/3)]
                    part.face(ids,"Lace",tex)
    # Close the outer edge and the perforations, with the same fine fried cross section.
    for level in range(len(levels)-1):
        for i in range(n):
            if (level,i) in holes:
                continue
            j=(i+1)%n
            edges=(((level-1,i),(level,i),(level,j)),((level+1,i),(level+1,i),(level+1,j)),
                   ((level,(i-1)%n),(level,i),(level+1,i)),((level,j),(level,j),(level+1,j)))
            for neighbour,a,b in edges:
                if neighbour not in holes and neighbour[0]!=len(levels)-1:
                    continue
                ka,kb=a
                la,lb=b
                part.face((top[ka][kb],top[la][lb],under[la][lb],under[ka][kb]),"Lace",
                          [(.05,.88),(.95,.88),(.95,.98),(.05,.98)])
    for sheet,delta in ((top,0.),(under,-.215)):
        mid=part.point(EX,EY,white_height(EX,EY)+delta)
        for i in range(n):
            j=(i+1)%n
            ids=(mid,sheet[0][i],sheet[0][j])
            part.face(ids,"EggWhite",[(.5+(part.verts[k][0]-EX)/(EW*2.23),.5+(part.verts[k][1]-EY)/(EH*2.23)) for k in ids])
    return part,len(holes)


def yolk():
    part=Food("Egg-yolk")
    x0,y0=EX+.45,EY+.18
    n=48
    rings_=[]
    center_z=white_height(x0,y0)
    for r,h in ((.03,-.10),(.78,-.11),(.99,-.055),(1.,.04),(.96,.29),(.88,.59),(.70,.87),(.48,1.04),(.20,1.14)):
        ring=[]
        for i in range(n):
            a=tau*i/n
            wav=1+.024*cos(3*a+.5)+.015*sin(2*a)
            x=x0+1.92*r*wav*cos(a)-.11*h
            y=y0+1.75*r*wav*sin(a)+.06*h
            # Its contact skirt takes up the slope. The convex membrane draws
            # smoothly over the yolk independently of wrinkles in the white.
            relaxed=smooth((h+.04)/.43)
            plane=center_z+.022*(x-x0)+.04*(y-y0)
            ring.append(part.point(x,y,white_height(x,y)*(1-relaxed)+plane*relaxed+h))
        rings_.append(ring)
    caps=[part.point(x0,y0,center_z+d) for d in (-.11,1.16)]
    for row in range(len(rings_)-1):
        for i in range(n):
            j=(i+1)%n
            ids=(rings_[row][i],rings_[row][j],rings_[row+1][j],rings_[row+1][i])
            part.face(ids,"Yolk",[(.5+(part.verts[k][0]-x0)/4.15,.5+(part.verts[k][1]-y0)/3.85) for k in ids])
    for row,mid in ((0,caps[0]),(-1,caps[1])):
        for i in range(n):
            ids=(mid,rings_[row][i],rings_[row][(i+1)%n])
            part.face(ids,"Yolk",[(.5+(part.verts[k][0]-x0)/4.15,.5+(part.verts[k][1]-y0)/3.85) for k in ids])
    return part


def leafy_greens():
    part=Food("Leafy-greens")
    # Blanched leafy shoots. Each starts in a slanted cut stalk and opens into
    # a ribbed blade that has collapsed under its own weight.
    shoots=((-6.85,-2.66,-5.0,4.95,.44,1.08,.2),(-5.64,-3.55,-4.08,4.64,.42,.94,1.4),
            (-8.09,-.97,-5.48,5.62,.46,.85,2.3),(-7.67,1.22,-3.63,6.45,.32,.93,3.2),
            (-4.89,-.83,-3.75,5.91,.40,1.14,4.6),(-8.55,.30,-6.08,4.42,.35,.72,5.8))
    for idx,(x0,y0,x1,y1,w,lw,phase) in enumerate(shoots):
        dx,dy=x1-x0,y1-y0
        length=hypot(dx,dy)
        side=(dy/length,-dx/length)
        lift=.16+.13*(idx%3)
        def line(t):
            bend=.42*sin(pi*t)*sin(phase+2.1*t)
            x=x0+t*dx+side[0]*bend
            y=y0+t*dy+side[1]*bend
            z=bed_height(x,y)+.12+lift+.28*sin(pi*guard(t))
            return x,y,z
        shells=[]
        for t,r in ((0,.91),(.025,1.),(.15,.97),(.33,.71),(.48,.54),(.63,.31),(.86,.10)):
            ring=[]
            for j in range(10):
                a=tau*j/10
                # Oblique cut end: the exposed cross-section points toward the diner.
                tt=t+.055*sin(a)*(1-guard(t/.15))
                x,y,z=line(tt)
                wide=w*r*cos(a)
                ring.append(part.point(x+side[0]*wide,y+side[1]*wide,z+sin(a)*w*r*.78))
            shells.append(ring)
        for i,(lo,hi) in enumerate(zip(shells,shells[1:])):
            for j in range(10):
                k=(j+1)%10
                part.face((lo[j],lo[k],hi[k],hi[j]),"Stem",[(j/10,i/6),((j+1)/10,i/6),((j+1)/10,(i+1)/6),(j/10,(i+1)/6)])
        for ring in (shells[0],shells[-1]):
            part.face(ring,"Stem",[(.5+.35*cos(tau*j/10),.15+.12*sin(tau*j/10)) for j in range(10)])
        # Non-uniform lateral folds, depressed side veins, curved midrib.
        surfaces=[]
        for thickness in (0,-.06):
            blade=[]
            for station in range(12):
                t=station/11
                root=(.24,.39,.19,.50,.30,.40)[idx]
                p=root+(1-root)*t
                x,y,z=line(p)
                width=lw*(.11+.99*sin(pi*(.05+.93*t))**.75)*(1+.16*sin(phase+8*t))
                if station==11: width*=.25
                row=[]
                for lateral in (-1.,-.53,-.12,0.,.12,.53,1.):
                    side_d=width*lateral*(1+.17*sin(phase+8.8*t+2.3*lateral))
                    forward=.28*lateral*lateral*sin(5*t+1.7*phase)
                    twist=(1.08 if idx in (0,4) else .54)*sin(pi*t)*sin(phase+3.5*t)
                    wilt=(.77 if idx in (0,4) else .28)*smooth((t-.48)/.52)
                    xx=x+side_d*cos(twist)*side[0]+forward*dx/length+wilt*side[0]
                    yy=y+side_d*cos(twist)*side[1]+forward*dy/length+wilt*side[1]
                    relief=.21*(1-abs(lateral))+.16*exp(-(lateral/.12)**2)
                    fold=.30*abs(lateral)**1.4*sin(phase+7*t+2*lateral)+.15*lateral*sin(phase+.8)
                    zz=max(bed_height(xx,yy)+.14,z+relief+fold+side_d*sin(twist)+.50*sin(pi*t)-.54*wilt)+thickness
                    row.append(part.point(xx,yy,zz))
                blade.append(row)
            surfaces.append(blade)
        span=(0.,.235,.44,.5,.56,.765,1.)
        for blade in surfaces:
            for i,(a,b) in enumerate(zip(blade,blade[1:])):
                for j in range(6):
                    uv=[(span[j],i/11),(span[j+1],i/11),(span[j+1],(i+1)/11),(span[j],(i+1)/11)]
                    part.face((a[j],a[j+1],b[j+1],b[j]),"Leaf",uv)
        loops=[s[0]+[r[-1] for r in s[1:]]+s[-1][-2::-1]+[r[0] for r in s[-2:0:-1]] for s in surfaces]
        for j in range(len(loops[0])):
            k=(j+1)%len(loops[0])
            part.face((loops[0][j],loops[0][k],loops[1][k],loops[1][j]),"Leaf",[(.05,.5),(.95,.5),(.95,.53),(.05,.53)])
    return part,len(shoots)


def seared():
    part=Food("Seared-pieces")
    # Cut pan-fried pieces with different irregular outlines, browning and sloped crowns.
    pieces=((-4.42,-3.93,1.05,.83,1.68,-.49),(-2.89,-.57,1.18,.88,2.04,.22),
            (-4.68,1.04,.89,.70,1.47,-.61))
    for n,(cx,cy,rx,ry,height,turn) in enumerate(pieces):
        c,s=cos(turn),sin(turn)
        profile=[(-.79,-1.),(.61,-.96),(.98,-.65),(.91,.69),(.59,1.),(-.61,.91),(-1.,.62),(-1.,-.64)]
        profile=[(x*RNG.uniform(.91,1.05),y*RNG.uniform(.94,1.06)) for x,y in profile]
        base=bed_height(cx,cy)-.05
        rings_=[]
        for r,h in ((.83,0.),(.98,.12),(1.,.36),(.94,.81),(.80,.97),(.53,1.)):
            ring=[]
            for u,v in profile:
                x=u*rx*r
                y=v*ry*r
                xx=cx+x*c-y*s+.13*h
                yy=cy+x*s+y*c-.11*h
                tilt=.20*u-.13*v+.085*sin(n+3*u+4*v)
                zz=base+h*(height+tilt)
                ring.append(part.point(xx,yy,zz))
            rings_.append(ring)
        for i,(a,b) in enumerate(zip(rings_,rings_[1:])):
            for j in range(len(a)):
                k=(j+1)%len(a)
                cut=j==(2+n*2)%8 or (n==0 and j==6)
                u0,u1=(.03,.44) if cut else (.55,.98)
                # Scan the broad face, not the bevel, over most of the nap.
                ids=(a[j],a[k],b[k],b[j])
                part.face(ids,"Seared",[(u0,i/5),(u1,i/5),(u1,(i+1)/5),(u0,(i+1)/5)])
        for loop,center_z in ((rings_[0],base+.01),(rings_[-1],base+height*1.035)):
            mid=part.point(cx+.10,cy-.08,center_z)
            for j in range(len(loop)):
                ids=(mid,loop[j],loop[(j+1)%len(loop)])
                part.face(ids,"Seared",[(.76+.182*(part.verts[k][0]-cx)/rx,.5+.38*(part.verts[k][1]-cy)/ry) for k in ids])
    return part,len(pieces)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    source=BASE/"K01-Mess-Tailored-Seat-B2.blend"
    base=read(BASE/"geometry.json")
    assert geo.digest(source)==base["blendSha256"]
    assert geo.digest(BASE/"fbx/batch_001_part_00180.fbx")==base["assets"][DESK]["sha256"]
    native=read(NATIVE/"native-reopen.json")
    source_slots=dict(native["materials"])
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version=0
    desk,bowl=bpy.data.objects[DESK],bpy.data.objects[BOWL]
    retained=[o for o in bpy.context.scene.objects if o.type=="MESH" and not o.name.startswith("part_")]
    assert len(retained)==6 and bowl in retained
    old_keys=Counter()
    for o in [desk,*retained]:
        old_keys.update(face_key(o))
    assert sum(native["sectionTriangles"])==old_keys.total()
    baseline_other=Counter()
    for o in [desk,*retained]:
        baseline_other.update(face_key(o,{"mat_0130"}) if o==bowl else face_key(o))
    bowl_key=face_key(bowl,{"mat_0130"})
    bm=bmesh.new()
    bm.from_mesh(bowl.data)
    old=[f for f in bm.faces if bowl.data.materials[f.material_index].name!="mat_0130"]
    bmesh.ops.delete(bm,geom=old,context="FACES")
    bm.to_mesh(bowl.data)
    bm.free()
    assert face_key(bowl)==bowl_key
    uvnames=[u.name for u in desk.data.uv_layers]
    grains,kernels=rice_grains()
    white,holes=egg_white()
    greens,shoots=leafy_greens()
    chunks,pieces=seared()
    forms=[rice_bed(),grains,white,yolk(),greens,chunks]
    objects=[p.emit(uvnames) for p in forms]
    # Record and check the actual ceramic clearance of all authored vertices.
    groups={}
    for p,o in zip(forms,objects,strict=True):
        points,triangles=geo.geometry(o)
        clear=[z-floor_z(x,y) for x,y,z in p.verts]
        radial=max(hypot(x,y) for x,y,z in p.verts)
        assert min(clear)>-.025 and radial<10.70,(p.name,min(clear),radial)
        groups[p.name]={"triangles":len(triangles),"atlasTriangles":dict(p.cells),
                        "boundsShipCm":[points.min(0).round(3).tolist(),points.max(0).round(3).tolist()],
                        "minimumClearanceAboveInnerBowlCm":round(min(clear),3),"maximumRadiusCm":round(radial,3)}
    mat=geo.material(MAT)
    mat.use_nodes=True
    tree=mat.node_tree
    finish=OUT.parent/"finish"
    for suffix,socket in (("BC","Base Color"),("R","Roughness")):
        image=bpy.data.images.load(str(finish/("T_K01_Breakfast_"+suffix+".png")))
        if suffix=="R":
            image.colorspace_settings.name="Non-Color"
        image.pack()
        texture=tree.nodes.new("ShaderNodeTexImage")
        texture.image=image
        tree.links.new(texture.outputs["Color"],tree.nodes.get("Principled BSDF").inputs[socket])
    scene=OUT/"K01-Pan-Fried-Breakfast-A.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(scene))
    join(desk,retained+objects)
    indices={mat.name:mat for mat in desk.data.materials}
    face_mats=[desk.data.materials[p.material_index].name for p in desk.data.polygons]
    used=set(face_mats)
    order=[m for m in [*source_slots,MAT] if m in used]
    assert set(source_slots)-set(order)=={"mat_0116","mat_0025","mat_0035"}
    desk.data.materials.clear()
    for key in order:
        desk.data.materials.append(indices[key])
    for poly,name in zip(desk.data.polygons,face_mats,strict=True):
        poly.material_index=order.index(name)
    assert face_key(desk,set(order)-{MAT})==baseline_other
    desk.data.calc_loop_triangles()
    by_slot=Counter(desk.data.materials[t.material_index].name for t in desk.data.loop_triangles)
    geo.OUT=OUT
    assets=geo.export([desk])
    row=assets[DESK]
    source_hash=read(NATIVE/"native-ready.json")["Content/Wayfarer/Meshes/batch_001_part_00180.uasset"]
    row.update(sourceUassetSha256=source_hash,sourceTriangles=old_keys.total(),sourceSlots=list(source_slots),
               sectionTrianglesBySlot=dict(by_slot),bindings={m:source_slots[m] for m in order if m!=MAT}|
               {MAT:"/Game/Wayfarer/K01Breakfast823/"+MAT},sha256=geo.digest(OUT/"fbx/batch_001_part_00180.fbx"))
    assert np.allclose(np.array(row["bounds"]),base["assets"][DESK]["bounds"],atol=.002)
    report=dict(assets=assets,editableScene=scene.name,blendSha256=geo.digest(scene),
                sourceBlend=str(source.relative_to(geo.LAB)),sourceBlendSha256=base["blendSha256"],
                baseFbxSha256=base["assets"][DESK]["sha256"],groups=groups,atlasTopLeftRowMajor=CELLS,
                preservedTriangleCornersUVsWindingAndMaterial=baseline_other.total(),
                preservedCeramicBowlTriangles=bowl_key.total(),replacedOldFoodTriangles=old_keys.total()-baseline_other.total(),
                individualGrains=kernels,edgeOpenings=holes,vegetableShoots=shoots,searedPieces=pieces,
                leftWarmerMesh="part_00197 (separate from the edited assembly)",installed=False)
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("Finished breakfast",row["triangles"],groups,flush=True)


def verify_bowl():
    from mathutils.bvhtree import BVHTree
    report=read(OUT/"geometry.json")
    blend=OUT/report["editableScene"]
    assert geo.digest(blend)==report["blendSha256"]
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    def surface(name):
        points,triangles=geo.geometry(bpy.data.objects[name])
        return BVHTree.FromPolygons(points.tolist(),triangles,all_triangles=True)
    bowl=surface(BOWL)
    crossings={name:len(bowl.overlap(surface(name))) for name in report["groups"]}
    assert not any(crossings.values()),crossings
    mat=bpy.data.materials[MAT]
    textures=[n.image for n in mat.node_tree.nodes if n.type=="TEX_IMAGE"]
    assert len(textures)==2 and all(im.packed_file and list(im.size)==[1024,512] for im in textures)
    proof=dict(blendSha256=report["blendSha256"],ceramicSurfaceTriangles=report["preservedCeramicBowlTriangles"],
               ceramicFoodTriangleCrossings=crossings,packedEditableTextures=[im.name for im in textures])
    (OUT/"assembly-clearance.json").write_text(json.dumps(proof,indent=2),encoding="utf8")
    print("Verified ceramic clearance and packed food swatches",proof,flush=True)


def inspect_grains():
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    report=read(OUT/"geometry.json")
    source=OUT/report["editableScene"]
    assert geo.digest(source)==report["blendSha256"]
    bpy.ops.wm.open_mainfile(filepath=str(source))
    def tri(name):
        me=bpy.data.objects[name].data
        me.calc_loop_triangles()
        return [v.co.copy() for v in me.vertices],[tuple(t.vertices) for t in me.loop_triangles]
    supports={k:BVHTree.FromPolygons(*tri(name),all_triangles=True)
              for k,name in (("riceBed","Breakfast-Rice-bed"),("stoneware",BOWL))}
    coords,faces=tri("Breakfast-Rice-grains")
    adjacency=[set() for _ in coords]
    for a,b,c in faces:
        adjacency[a].update((b,c));adjacency[b].update((a,c));adjacency[c].update((a,b))
    groups=[]
    remaining=set(range(len(coords)))
    down=Vector((0,0,-1))
    while remaining:
        indices={min(remaining)}
        pending=list(indices)
        while pending:
            n=pending.pop()
            other=adjacency[n]-indices
            indices.update(other)
            pending.extend(other)
        remaining.difference_update(indices)
        points=[coords[j] for j in sorted(indices)]
        faces_here=[f for f in faces if f[0] in indices]
        samples=points+[sum((coords[j] for j in f),Vector())/3 for f in faces_here]
        gaps={}
        for label,tree in supports.items():
            depths=[v.z-hit.z for v in samples if (hit:=tree.ray_cast((v.x,v.y,105),down)[0]) is not None]
            if depths:
                gaps[label]=min(depths)
        centre=sum(points,Vector())/len(points)
        local=Vector((centre.x-CX,centre.y+CY,centre.z-BOTTOM-4.0))
        view=Vector((-.25,.85,1.4))
        rot=(-view).to_track_quat("-Z","Y").inverted()
        scr=rot@local
        remap={j:i for i,j in enumerate(sorted(indices))}
        tree=BVHTree.FromPolygons(points,[tuple(remap[j] for j in f) for f in faces_here],all_triangles=True)
        groups.append((centre,tree,points,gaps,(scr.x,scr.y)))
    grounded={i for i,(_,_,_,g,_) in enumerate(groups) if min(g.values())<=.025}
    direct=set(grounded)
    neighbours={}
    while True:
        indirect=set()
        for i,(p,t,pts,_,_) in enumerate(groups):
            if i in grounded:continue
            for j in grounded:
                q,b,_,_,_=groups[j]
                if (p-q).length>=1.3:
                    continue
                crossings=len(t.overlap(b))
                distance=0. if crossings else min(b.find_nearest(v)[3] for v in pts)
                if distance<.026:
                    neighbours[i]={"grain":j,"triangleCrossings":crossings,"distanceMm":round(distance*10,4)}
                    indirect.add(i)
                    break
        if not indirect:break
        grounded.update(indirect)
    def describe(i):
        p,_,_,g,s=groups[i]
        return dict(id=i,screenCm=[round(x,3) for x in s],shipCm=[round(p.x,3),round(-p.y,3),round(p.z,3)],
                    minimumVerticalClearanceCm={k:round(v,4) for k,v in g.items()},direct=i in direct,grounded=i in grounded,
                    neighbour=neighbours.get(i))
    back=sorted((i for i,(_,_,_,_,s) in enumerate(groups) if s[0]>0),key=lambda i:-groups[i][-1][1])[:15]
    free=[i for i in range(len(groups)) if i not in grounded]
    result=dict(total=len(groups),direct=len(direct),withNeighbours=len(grounded),unsupported=[describe(i) for i in free],
                topRightInGreyView=[describe(i) for i in back],contactAllowanceMm=.25)
    (OUT/"grain-support.json").write_text(json.dumps(result,indent=2),encoding="utf8")
    print("Grain support",len(groups),len(direct),len(grounded),"back",[(i,groups[i][3]) for i in back[:6]],flush=True)


if __name__=="__main__":
    if "--inspect-grains" in sys.argv:
        inspect_grains()
    elif "--verify-bowl" in sys.argv:
        verify_bowl()
    else:
        main()
