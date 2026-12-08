"""Two packed layers of short cooked rice, in the existing breakfast's bowl coordinates."""
from collections import defaultdict
from math import atan2, ceil, cos, exp, floor, hypot, pi, sin, sqrt, tau
from random import Random


CELL = .11
HASH = .55
DIVISIONS = 128


class Heap:
    def __init__(self, old):
        self.old=old
        self.radii=[]
        for i in range(DIVISIONS):
            a=tau*i/DIVISIONS
            dx,dy=cos(a),sin(a)
            # The portion under the egg, two narrow portions under stems and dice,
            # and the scooped rice have their own outlines. Bare ceramic shows
            # between them instead of an oval disc out to the bowl wall.
            outer=0.
            for k in range(1,123):
                r=.078*k
                x,y=dx*r,dy*r
                main=1.-((x-1.65)/6.64)**2-((y-3.17)/5.92)**2
                main+=.075*sin(7*a+1.1)+.053*sin(13*a-.8)
                veg=1.-((x+6.05-.16*y)/1.82)**2-((y-.48)/4.24)**2
                sides=1.-((x+3.97)/2.12)**2-((y+1.12)/3.47)**2
                egg=1.-(old.egg_dist(x,y)/.972)**2
                if max(main,veg,sides,egg)>0.:
                    outer=r
            self.radii.append(outer)

    def radius(self,a):
        t=(a/tau%1.)*DIVISIONS
        index=int(t)
        a,b=self.radii[index],self.radii[(index+1)%DIVISIONS]
        return a+(b-a)*(t-index)

    def margin(self,x,y):
        return self.radius(atan2(y,x))-hypot(x,y)

    def top(self,x,y):
        """The internal filling sits below the lowest visible kernel layer."""
        bowl=self.old.floor_z(x,y)
        outline=self.margin(x,y)
        if outline<=.16:
            return bowl+.028
        hidden=1.-self.old.smooth((self.old.egg_dist(x,y)-.82)/.15)
        relief=.12*sin(2.37*x+.61*y)*cos(1.29*y-.24*x)+.09*cos(1.46*x-2.4*y)
        depression=(.39+.15*(.5+.5*sin(1.82*x+1.75*y)))*(1-hidden)
        h=self.old.bed_height(x,y)-depression+(1-hidden)*relief
        edge=self.old.smooth((outline-.16)/.74)
        return bowl+.028+edge*max(.018,h-bowl-.028)

    def mesh(self):
        part=self.old.Food("Rice-bed")
        rings=[]
        n=DIVISIONS
        for j in range(1,29):
            row=[]
            for i in range(n):
                a=tau*i/n
                # An inset lets the loose peripheral grains meet the bare bowl.
                r=(self.radii[i]-.17)*j/28
                x,y=r*cos(a),r*sin(a)
                row.append(part.point(x,y,self.top(x,y)))
            rings.append(row)
        def triangle(ids):
            # One texture repeat is about four centimetres across, similar to
            # the physical kernels. The centre only shows through their interstices.
            coords=[part.verts[v] for v in ids]
            x0=floor(sum(v[0] for v in coords)/len(ids)/4.2)*4.2
            y0=floor(sum(v[1] for v in coords)/len(ids)/4.2)*4.2
            part.face(ids,"RiceBed",[((x-x0)/4.2,(y-y0)/4.2) for x,y,z in coords])
        center=part.point(0.,0.,self.top(0.,0.))
        for a,b in zip(rings,rings[1:]):
            for i in range(n):
                j=(i+1)%n
                triangle((a[i],a[j],b[j],b[i]))
        under=[]
        for frac in (1.,.79,.57,.35):
            verts=[]
            for idx in rings[-1]:
                x,y,_=part.verts[idx]
                verts.append(part.point(x*frac,y*frac,self.old.floor_z(x*frac,y*frac)+.012))
            under.append(verts)
        self.old.rings(part,[rings[-1],*under],"RiceBed")
        lowest=part.point(0,0,self.old.floor_z(0,0)+.012)
        for i in range(n):
            j=(i+1)%n
            triangle((center,rings[0][i],rings[0][j]))
            triangle((lowest,under[-1][i],under[-1][j]))
        return part


class Kernel:
    def __init__(self,x,y,angle,rng):
        self.x,self.y=x,y
        self.c,self.s=cos(angle),sin(angle)
        # Short cooked kernels, with a few swollen or broken ends in the scoop.
        self.length=rng.triangular(.405,.603,.503)/2
        self.width=rng.triangular(.155,.247,.196)/2
        self.height=self.width*rng.uniform(.71,.96)
        if rng.random()<.085:
            self.length*=rng.uniform(.64,.83)
        self.bend=rng.uniform(-.18,.18)
        self.bias=rng.uniform(-.12,.12)
        self.tx=self.ty=self.z=0.

    def xy(self,u,v):
        a,b=u*self.length,v*self.width
        return self.x+self.c*a-self.s*b,self.y+self.s*a+self.c*b

    def cap(self,x,y):
        dx,dy=x-self.x,y-self.y
        u=(dx*self.c+dy*self.s)/self.length
        v=(-dx*self.s+dy*self.c)/self.width
        # The same bent centreline and slightly asymmetric silhouette as the mesh.
        v=(v-self.bend*(1.-u*u))/(1.+self.bias*u)
        d=1.-u*u-v*v
        if d<=0:
            return None
        return self.z+self.tx*dx+self.ty*dy+self.height*sqrt(d)

    def foot(self):
        x,y=self.x,self.y
        n=ceil(self.length/CELL)
        ix,iy=floor(x/CELL),floor(y/CELL)
        cells=[]
        for j in range(iy-n,iy+n+1):
            for i in range(ix-n,ix+n+1):
                if self.cap((i+.5)*CELL,(j+.5)*CELL) is not None:
                    cells.append((i,j))
        return cells

    def emit(self,part,old,buried):
        sides=5 if buried else 6
        stations=(-.58,.56) if buried else (-.70,-.02,.65)
        rings=[]
        def point(u,v,h):
            x,y=self.xy(u,v)
            z=self.z+self.tx*(x-self.x)+self.ty*(y-self.y)+h*self.height
            return part.point(x,y,max(z,old.floor_z(x,y)+.016))
        tips=[point(-1.,0.,-.05),point(1.,0.,.025)]
        for u in stations:
            r=sqrt(1.-u*u)
            ring=[]
            for i in range(sides):
                a=tau*i/sides
                v=r*cos(a)*(1.+self.bias*u)+self.bend*(1-u*u)
                ring.append(point(u,v,r*sin(a)))
            rings.append(ring)
        for k in range(sides):
            j=(k+1)%sides
            for i,(a,b) in enumerate(zip(rings,rings[1:])):
                u,v=(stations[i]+1)*.5,(stations[i+1]+1)*.5
                part.face((a[k],a[j],b[j],b[k]),"RiceGrain",[(u,k/sides),(u,(k+1)/sides),(v,(k+1)/sides),(v,k/sides)])
            for cap,ring,u,side in ((tips[0],rings[0],(stations[0]+1)*.5,0.),(tips[1],rings[-1],(stations[-1]+1)*.5,1.)):
                part.face((cap,ring[k],ring[j]),"RiceGrain",[(side,.5),(u,k/sides),(u,(k+1)/sides)])


class Packing:
    def __init__(self,heap):
        self.heap=heap
        self.rng=Random(82439)
        self.grid=defaultdict(list)
        self.all=[]
        self.cover=set()
        self.centres={}

    def support(self,near,x,y):
        z=self.heap.top(x,y)
        for grain in near:
            h=grain.cap(x,y)
            if h is not None:
                z=max(z,h)
        return z

    def settle(self,grain):
        ix,iy=floor(grain.x/HASH),floor(grain.y/HASH)
        near=[g for j in range(iy-1,iy+2) for i in range(ix-1,ix+2) for g in self.grid[(i,j)]]
        x,y=grain.x,grain.y
        z0=self.heap.top(x,y)
        # A resting kernel follows its support facet, with a little random roll.
        sample=.22
        zx=self.heap.top(x+sample,y)-self.heap.top(x-sample,y)
        zy=self.heap.top(x,y+sample)-self.heap.top(x,y-sample)
        grain.tx=max(-.92,min(.92,zx/(2*sample)))+self.rng.uniform(-.22,.22)
        grain.ty=max(-.92,min(.92,zy/(2*sample)))+self.rng.uniform(-.22,.22)
        bottom=z0
        for u,v in ((0,0),(-.77,0),(.77,0),(0,-.66),(0,.66),
                    (-.45,-.49),(-.45,.49),(.45,-.49),(.45,.49)):
            px,py=grain.xy(u,v)
            h=self.support(near,px,py)
            z=h-grain.tx*(px-x)-grain.ty*(py-y)+grain.height*sqrt(1-u*u-v*v)
            bottom=max(bottom,z)
        grain.z=bottom-self.rng.uniform(.024,.045)
        self.grid[(ix,iy)].append(grain)
        self.all.append(grain)

    def targets(self):
        # Shuffle sub-grain sample cells; placing a grain over an uncovered cell
        # fills a genuine gap without a grid of aligned centres or directions.
        cells=[]
        for j in range(-74,88):
            for i in range(-88,90):
                x,y=(i+.5)*CELL,(j+.5)*CELL
                if self.heap.margin(x,y)<.02 or self.heap.old.egg_dist(x,y)<.938:continue
                # Under the anterior egg and along its lacy rim, stay below the white.
                cells.append((i,j))
        return cells

    def layer(self,targets,buried):
        self.rng.shuffle(targets)
        filled=set()
        number=0
        previous=len(self.all)
        for i,j in targets:
            if (i,j) in filled:continue
            x=(i+self.rng.uniform(.10,.90))*CELL
            y=(j+self.rng.uniform(.10,.90))*CELL
            cx,cy=floor(x/.94),floor(y/.94)
            if (cx,cy) not in self.centres:
                self.centres[(cx,cy)]=self.rng.uniform(0,pi)
            angle=self.centres[(cx,cy)]+self.rng.uniform(-1.53,1.53)
            grain=Kernel(x,y,angle,self.rng)
            foot=grain.foot()
            if not foot:continue
            fresh=sum(cell not in filled for cell in foot)/len(foot)
            margin=self.heap.margin(x,y)
            if not buried:
                # Redistribute the upper layer into small sticky clumps. Valleys
                # between spoonfuls show a second layer of actual rice beneath.
                clump=.5+.5*sin(2.12*x-.57*y)*cos(.71*x+1.87*y)
                if (i,j) in self.cover and self.rng.random()<.12+.31*(1-clump):continue
                if margin<.23 and self.rng.random()<.64:continue
                # Do not bury the fried egg underneath a second rice layer.
                if self.heap.old.egg_dist(x,y)<1.015:continue
            if fresh<(.50 if buried else .64):continue
            self.settle(grain)
            filled.update(foot)
            number+=1
        self.cover.update(filled)
        return self.all[previous:],number


def build(legacy):
    heap=Heap(legacy)
    bed=heap.mesh()
    grains=legacy.Food("Rice-grains")
    packing=Packing(heap)
    targets=packing.targets()
    lower,lo=packing.layer(targets,True)
    upper,hi=packing.layer(targets,False)
    # Both layers go into the editable grain object; its connected components
    # remain individually selectable, including the grains seen down in the gaps.
    for buried,layer in ((True,lower),(False,upper)):
        for grain in layer:
            grain.emit(grains,legacy,buried)
    cover=sum(p in packing.cover for p in targets)/len(targets)
    lengths=sorted(20*g.length for g in packing.all)
    widths=sorted(20*g.width for g in packing.all)
    def quantiles(seq):
        return [round(seq[int((len(seq)-1)*p)],2) for p in (.05,.50,.95)]
    stats=dict(individualGrains=lo+hi,lowerGrains=lo,upperGrains=hi,
               kernelLengthMmP05MedianP95=quantiles(lengths),kernelWidthMmP05MedianP95=quantiles(widths),
               occupiedPlanAreaFraction=round(cover,4),projectedSamplingStepMm=CELL*10,
               riceTriangles=sum(grains.cells.values()),recessedCoreTriangles=sum(bed.cells.values()))
    return bed,grains,stats


def audit_view():
    """Measure the exposed rice at the same near-camera position as the Shipping photos."""
    from collections import Counter
    import json
    from math import radians,tan
    from pathlib import Path
    import bpy
    import numpy as np
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    root=Path(__file__).resolve().parents[2]/"Automation/Evidence"
    sources={"823":root/"K01Breakfast823/model-r2","824":root/"K01Breakfast824/model"}
    eye=Vector((176,-195,125))
    aim=Vector((187,-229,92))
    direction=(aim-eye).normalized()
    right=direction.cross(Vector((0,0,1))).normalized()
    up=right.cross(direction).normalized()
    hscale=tan(radians(48)/2.)
    pixel_step=4
    reports={}
    for version,p in sources.items():
        spec=json.loads((p/"geometry.json").read_bytes())
        bpy.ops.wm.open_mainfile(filepath=str(p/spec["editableScene"]))
        meshes={}
        for o in bpy.data.objects:
            if o.type!="MESH" or not (o.name.startswith("Breakfast-") or o.name=="Stoneware-bowl-and-breakfast"):
                continue
            m=o.data
            m.calc_loop_triangles()
            meshes[o.name]=BVHTree.FromPolygons([v.co for v in m.vertices],
                                                 [t.vertices[:] for t in m.loop_triangles],all_triangles=True)
        seen=Counter()
        nrows,ncols=1080//pixel_step,1920//pixel_step
        bare=np.zeros((nrows+1,ncols+1),dtype=np.int16)
        largest=0
        for y in range(nrows):
            for x in range(ncols):
                rx=2*((x+.5)/ncols)-1
                ry=1-2*((y+.5)/nrows)
                ray=direction+right*(rx*hscale)+up*(ry*hscale*1080/1920)
                hits=[]
                for name,bvh in meshes.items():
                    pnt,_,_,d=bvh.ray_cast(eye,ray)
                    if pnt is not None:hits.append((d,name,pnt))
                if not hits:continue
                _,name,pnt=min(hits,key=lambda item:item[0])
                xfood,yfood=184.2-pnt.x,-227.9-pnt.y
                if xfood<-3.7 or yfood<.2:continue
                seen[name]+=1
                if name=="Breakfast-Rice-bed":
                    value=1+min(bare[y,x],bare[y+1,x],bare[y,x+1])
                    bare[y+1,x+1]=value
                    largest=max(largest,int(value))
        bed,grains=seen["Breakfast-Rice-bed"],seen["Breakfast-Rice-grains"]
        reports[version]=dict(exposedCoreSamples=bed,individualKernelSamples=grains,
                              coreFractionOfRice=round(bed/(bed+grains),4),
                              largestEntirelyCoreSquarePixels=largest*pixel_step)
    result=dict(eyeShipCm=list((176,195,125)),targetShipCm=list((187,229,92)),hfov=48,
                size=[1920,1080],sampleStepPixels=pixel_step,
                region="back and right mound, food-local x >= -3.7, y >= 0.2 cm",geometryProjection=reports)
    (sources["824"]/"rice-view.json").write_text(json.dumps(result,indent=2),encoding="utf8")
    print("RICE CAMERA SECTIONS",reports,flush=True)


if __name__=="__main__":
    audit_view()
