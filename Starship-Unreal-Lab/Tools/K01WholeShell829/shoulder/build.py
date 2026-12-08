"""Build both cutaway drive shoulders on the installed MAIN828 skins from ship-space cm.

Run with Blender --background --factory-startup --python-exit-code 1 --python build.py.
The two FBXs retain their original component-local origins and two stock UV sets.
"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

OUT = Path(__file__).resolve().parent
LAB = OUT.parents[2]
ROOT = LAB / "Automation/Evidence/K01FacetedShell828"
sys.path.insert(0, str(LAB / "Tools/Exterior748"))
from model import Surface, clip, norm, read_surface, rectangle, source, export_surface

SAGE = "K01_Sage"
GRAPHITE = "K01_Plenum"
SLATE = "K01_CastSlate"
STEEL = "K01_TrimSteel"
OCHRE = "K01_SafetyOchre"
IVORY = "K01_PanelPaint"
COATING = {
    SAGE: "/Game/K01WholeShell829/Materials/MI_K01_Sage",
    **{name: f"/Game/Wayfarer/Materials/Instances/MI_mat_{index:04d}"
       for name, index in [(GRAPHITE,237), (SLATE,240), (STEEL,238), (OCHRE,236), (IVORY,234)]},
}
MIRROR = np.array([1.,-1.,1.])
HIDE = [f"part_{n:05d}" for n in [1872,1901,*range(2491,2507)]]
STATIONS = np.array([-958.,-944.,-926.,-900.,-870.,-855.,-837.,-791.,-740.,-665.,
                     -580.,-515.,-445.,-375.,-311.,-245.])
FULL_CUT = rectangle(-929.,-478.,11.,188.,21.,19.)


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def height(x, v):
    """Follow the installed cowl shoulder line. The bottom rail stays longitudinal."""
    return v-.071*(x+875.)*np.clip(v/185.,0.,1.)


def donor_bvh(faces):
    p=np.asarray(faces)[:,:,:3].reshape(-1,3)
    idx=np.arange(len(p)).reshape(-1,3)
    return BVHTree.FromPolygons(p.tolist(),idx.tolist(),all_triangles=True)


def poly_normal(points):
    p=np.asarray(points)
    return norm(np.cross(p-p[0],np.roll(p,-1,axis=0)-p[0]).sum(axis=0))


def split_x(poly,x):
    """Divide the flat pattern wherever the longitudinal support plane changes yaw."""
    left=[];right=[]
    for j,b in enumerate(poly):
        a=poly[j-1]
        da,db=a[0]-x,b[0]-x
        if da*db<0:
            join=a+da/(da-db)*(b-a)
            left.append(join);right.append(join)
        if db<=0:left.append(b)
        if db>=0:right.append(b)
    return left,right


class Shoulder:
    def __init__(self, donor, sign, slots):
        self.sign=sign
        self.slots=slots
        self.tree=donor_bvh(donor.faces)
        self.sheet=Surface()
        self.features=Counter()
        self.tag="shoulder"
        # Sample the actual side on an uninterrupted band below the old covers.
        self.widths=[self.side_y(x,2.) for x in STATIONS]
        self.cut_count=0
        real=FULL_CUT.copy()
        real[:,1]=height(real[:,0],real[:,1])
        low=real.min(0); high=real.max(0)
        for f,sl in zip(donor.faces,donor.slots):
            q=f[:,[0,2]]
            if (q.min(0)>high).any() or (q.max(0)<low).any() or (sign*f[:,1]).max()<326.:
                self.sheet.faces.append(f);self.sheet.slots.append(sl)
                continue
            core, outside=clip(f,real,True)
            if core is None or len(core)<3:
                self.sheet.faces.append(f);self.sheet.slots.append(sl)
                continue
            for fragment in outside:self.sheet.add(fragment,sl)
            # Leave the inboard skin and its longitudinal joins intact. All sideward
            # triangles above the rear plenum get physically trimmed at the aperture.
            p=core[:,1]*sign - np.interp(core[:,0],STATIONS,self.widths) + 71.
            kept=[]
            for j in range(len(core)):
                i=j-1
                if p[i]*p[j]<0:
                    kept.append(core[i]+p[i]/(p[i]-p[j])*(core[j]-core[i]))
                if p[j]<=0:kept.append(core[j])
            if len(kept)>=3:self.sheet.add(kept,sl)
            self.cut_count+=1
        assert self.cut_count>40

    def side_y(self,x,z):
        pt,_,_,_=self.tree.ray_cast(Vector((x,self.sign*930.,z)),Vector((0.,-self.sign,0.)))
        if pt is None:raise ValueError(("missing side",x,z))
        return self.sign*pt.y

    def top(self,x,y):
        pt,_,_,_=self.tree.ray_cast(Vector((x,self.sign*y,680.)),Vector((0.,0.,-1.)))
        if pt is None or pt.z<150:raise ValueError(("missing roof",x,y,pt))
        return pt.z

    def base(self,x):
        return np.interp(x,STATIONS,self.widths)

    def place(self,x,v,d):
        return np.array([x,self.sign*(self.base(x)+d),height(x,v)])

    def facet(self,points,mat,hint,smooth=None):
        p=np.asarray(points,dtype=float)
        n=poly_normal(p)
        if n@hint<0:n=-n
        axes=np.delete(np.arange(3),np.argmax(abs(n)))
        uv=p[:,axes]/87.
        normals=np.tile(n,(len(p),1)) if smooth is None else np.asarray(smooth)
        count=len(self.sheet.faces)
        self.sheet.add(np.column_stack((p,normals,uv,uv)),self.slots.index(mat))
        self.features[self.tag]+=len(self.sheet.faces)-count

    def edge(self,a,b,mat,hint):
        """Loft paired octagonal sections, following the stock footprint in X."""
        for i in range(len(a)):
            j=(i+1)%len(a)
            u0,u1,v0,v1=(np.asarray(p,float) for p in (a[i],a[j],b[i],b[j]))
            poly=[u0,u1,v1,v0] if not np.array_equal(v0,v1) else [u0,u1,v0]
            xs=[p[0] for p in poly]
            stops=STATIONS[(STATIONS>min(xs)+.0001)&(STATIONS<max(xs)-.0001)]
            patches=[]
            for x in stops:
                left,poly=split_x(poly,x)
                if len(left)>=3:patches.append(left)
            if len(poly)>=3:patches.append(poly)
            for params in patches:
                pts=[self.place(*p) for p in params]
                direction=np.asarray(hint(i,pts) if callable(hint) else hint)
                self.facet(pts,mat,direction)

    def ring(self,outline,depth):
        return [(x,v,depth(x,v) if callable(depth) else depth) for x,v in outline]

    def plane(self,outline,depth,mat):
        center=np.mean(outline,axis=0)
        boundary=self.ring(outline,depth)
        tip=self.ring([center],depth)*len(boundary)
        self.edge(boundary,tip,mat,[0,self.sign,0])

    def seam(self,outer,inner,d0,d1,mat):
        self.edge(self.ring(outer,d0),self.ring(inner,d1),mat,[0,self.sign,0])

    def out(self,start,end,interior=False):
        center=np.array([*np.mean(start,axis=0)])
        def hint(i,pts):
            p=(np.asarray(start[i])+start[(i+1)%len(start)])*.5-center
            return [p[0]*(-1 if interior else 1),self.sign*.06,p[1]*(-1 if interior else 1)]
        return hint

    def box(self,x0,x1,v0,v1,chx,chz,a,b,mat,front=None):
        rect=rectangle(x0,x1,v0,v1,chx,chz)
        self.edge(self.ring(rect,a),self.ring(rect,b),mat,self.out(rect,rect))
        self.plane(rect,b,front or mat)

    def bay(self):
        self.tag="continuous armour frame, folded jambs and rear plenum"
        outer=rectangle(-953,-299,-8,225,30,23)
        face=rectangle(-946,-304,-2,218,25,20)
        lip=rectangle(-927,-481,11,189,21,19)
        chamfer=rectangle(-920,-489,17,182,19,16)
        throat=rectangle(-916,-494,19,179,17,15)
        back=rectangle(-900,-512,29,169,13,12)
        def landing(x,v):
            z=height(x,v)
            return self.side_y(x,z)-self.base(x)-2.7
        self.edge(self.ring(outer,landing),self.ring(face,9.),SAGE,self.out(outer,face))
        self.seam(face,lip,9.,9.,SAGE)
        self.seam(lip,chamfer,9.,4.,SAGE)
        self.seam(chamfer,throat,4.,-2.5,GRAPHITE)
        self.edge(self.ring(throat,-2.5),self.ring(back,-58.),SLATE,self.out(throat,back,True))
        self.plane(back,-58.,GRAPHITE)
        # The rear plenum has just three pressed structural uprights; the four leading
        # edges in front of it must remain distinct at the normal boarding distance.
        for x in (-773,-663,-553):
            self.box(x-4.5,x+4.5,30,168,1.5,4.,-58.,-53.,SLATE)

    def vanes(self):
        self.tag="airflow cassette bed and top retainer"
        self.box(-763,-503,24,49,11,6,-55.,-1.,GRAPHITE)
        self.box(-751,-509,29,46,6,4,-2.,2.,SLATE)
        self.box(-738,-497,159,172,4,4,-55.,-2.,GRAPHITE)
        self.tag="four formed diagonal cooling vanes"
        for x in (-749.,-691.,-633.,-575.):
            # In both elevation and depth the leading edge tilts; the broad web is
            # legible even from a straight side view. A folded steel nose catches light.
            span=[(0.,-5.),(3.,-1.5),(7.,-1.5),(10.,-4.),(35.,-51.),(29.,-54.)]
            rings=[]
            for v,shift,taper in [(43.,0.,.94),(53.,2.,1.),(152.,37.,1.),(164.,41.,.88)]:
                rings.append(np.array([self.place(x+shift+u*taper,v,d) for u,d in span]))
            for a,b in zip(rings,rings[1:]):
                ctr=(a.mean(0)+b.mean(0))*.5
                for i in range(len(a)):
                    j=(i+1)%len(a)
                    pts=np.array([a[i],a[j],b[j],b[i]])
                    self.facet(pts,STEEL if i in (0,1,2) else SLATE,pts.mean(0)-ctr)
            for pts,dz in [(rings[0],-1),(rings[-1],1)]: self.facet(pts,SLATE,[0,0,dz])

    def tubing(self,path,radii,mat):
        xyz=np.array([self.place(*p) for p in path])
        ts=norm(np.gradient(xyz,axis=0))
        rings=[]; ns=[]
        for p,t,r in zip(xyz,ts,radii):
            a=norm(np.cross(t,[0.,self.sign,0.]))
            b=norm(np.cross(t,a))
            if np.linalg.norm(a)<.1: raise ValueError("ill-conditioned bend")
            n=np.array([np.cos(theta)*a+np.sin(theta)*b for theta in np.arange(20)*2*np.pi/20])
            rings.append(p+n*r);ns.append(n)
        for k,(a,b) in enumerate(zip(rings,rings[1:])):
            for i in range(len(a)):
                j=(i+1)%len(a)
                normal=np.array([ns[k][i],ns[k][j],ns[k+1][j],ns[k+1][i]])
                self.facet([a[i],a[j],b[j],b[i]],mat,normal.mean(0),normal)
        for p,t in [(rings[0],-ts[0]),(rings[-1],ts[-1])]:self.facet(p,mat,t)

    def pump(self):
        self.tag="formed coolant elbow with stepped clamped couplings"
        path=[(-882.,22.,-22.),(-882.,85.,-22.)]
        radius=37.
        for angle in np.linspace(np.pi,np.pi/2,11):
            path.append((-845.+radius*np.cos(angle),88.+radius*np.sin(angle),-22.))
        path.extend([(-806.,125.,-22.),(-787.,125.,-26.),(-775.,125.,-39.),(-769.,125.,-57.)])
        self.tubing(path,[15.]*len(path),SLATE)
        for v in [57.,72.]:
            self.tubing([(-882.,v+s,-22.) for s in [-2.8,-2.,2.,2.8]],[15.1,17.,17.,15.1],STEEL if v==72 else OCHRE)
        for x in [-830.,-819.]:
            self.tubing([(x+s,125.,-22.) for s in [-2.8,-2.,2.,2.8]],[15.1,17.5,17.5,15.1],OCHRE if x==-830 else STEEL)
        self.tag="pump housing and captive access cover"
        self.box(-862.,-770.,23.,79.,8.,8.,-51.,-6.,SLATE)
        self.box(-853.,-777.,31.,74.,5.,5.,-6.5,-3.,GRAPHITE)
        self.box(-849.,-781.,35.,70.,4.,4.,-3.4,-1.,SLATE)
        self.box(-844.,-826.,47.,52.,.7,.7,-1.,.1,OCHRE)
        for x in [-845.,-786.]:
            for v in [39.,66.]:
                self.box(x-1.5,x+1.5,v-1.5,v+1.5,.8,.8,-1.2,.35,STEEL)

    def access_panel(self):
        self.tag="flush forward inspection panel, reveal and captive catches"
        # Coat and frame share a continuous skin; black elastomer remains inside the gap.
        rim=rectangle(-453.,-336.,24.,171.,9.,10.)
        seal=rectangle(-451.,-338.,26.,169.,8.,9.)
        plate=rectangle(-445.5,-343.5,30.,165.,7.,8.)
        self.seam(rim,seal,9.5,10.8,SAGE)
        self.seam(seal,plate,10.8,9.9,GRAPHITE)
        self.plane(plate,10.7,SAGE)
        for x in [-436.,-353.]:
            for v in [40.,155.]:
                self.box(x-2.5,x+2.5,v-2.5,v+2.5,1.1,1.1,10.5,11.4,STEEL)
        self.box(-440.5,-435.,76.,97.,1.5,1.8,10.8,11.9,GRAPHITE)

    def sill(self):
        self.tag="lower ivory sill with graphite folded return"
        outline=rectangle(-947.,-259.,-38.,8.,23.,11.)
        crest=rectangle(-935.,-270.,-28.,9.,19.,8.)
        middle=rectangle(-929.,-275.,-24.,4.,16.,6.)
        self.edge(self.ring(outline,-4.),self.ring(crest,11.),GRAPHITE,self.out(outline,crest))
        self.seam(crest,middle,11.,15.,IVORY)
        self.plane(middle,15.,IVORY)
        for x in (-857.,-500.):
            q=np.array([(x,-17),(x+27.,-17),(x+33.,-6.),(x+5.,-6.)])
            self.plane(q,15.32,OCHRE)

    def roof(self):
        """A closed cap with a continuous folded return around sides, bow and heel."""
        self.tag="uninterrupted shoulder cover with four-sided hem and recessed gasket"
        station=[(-937.,18.),(-927.,6.),(-910.,0.),(-868.,0.),(-820.,0.),
                 (-764.,0.),(-706.,0.),(-648.,0.),(-588.,0.),(-543.,0.),(-510.,5.),(-496.,15.)]
        # Keep the accepted crown. From the last crown facet the cap wraps down
        # over the old fairing and lands on the side frame's 218 cm upper fold.
        xs=np.array([x for x,_ in station])
        outer=np.interp(xs,[-937.,-870.,-800.,-700.,-600.,-496.],[581.,597.,567.,535.,505.,474.])
        cross=np.array([0.,.105,.56,.72,.84,.94,1.])
        section=[]
        for (x,corner),out in zip(station,outer):
            a,b=365.+corner,out-corner
            row=[]
            for t in cross[:4]:
                y=a+(b-a)*t
                z=self.top(x,y)
                row.append(np.array([x,self.sign*y,z]))
            # The *lower* reveal lies 1 cm in front of the existing bay face,
            # overlapping its upper edge in elevation. Only the end chamfers rise
            # slightly. The old shoulder paint cannot show through this joint.
            end_z=height(x,215.6)+corner*.29
            end_y=self.base(x)+10.2
            bend_z=row[-1][2]
            for fraction,clearance in [(.38,1.5),(.79,4.5)]:
                z=bend_z+(end_z-bend_z)*fraction
                y=self.side_y(x,z)+clearance
                row.append(np.array([x,self.sign*y,z]))
            row.append(np.array([x,self.sign*end_y,end_z]))
            section.append(np.array(row))
        seat=np.array(section)
        layers=[]
        # Extend the closed cover down to the old metal. The dark reveal is visible at
        # the hem of both longitudinal sides as well as the two chamfered returns.
        for swell,rise in [(0,-1.1),(0,1.8),(.5,3.4),(1.7,5.4),(1.7,8.4),(0.,10.0)]:
            grid=seat.copy()
            grid[:,:,2]+=rise
            width=np.array([r[-1,1]-r[0,1] for r in seat])
            grid[:,:,1]+=(2*cross-1)[None,:]*np.sign(width)[:,None]*swell
            grid[0,:,0]-=swell
            grid[-1,:,0]+=swell
            layers.append(grid)
        # Top crown consists of quiet longitudinal facets; a definite side fold
        # picks up light near the broad flat centre.
        layers[-1][:,:,2]+=np.array([0.,2.1,4.,4.5,3.,1.3,0.])[None,:]
        for i,(a,b) in enumerate(zip(layers,layers[1:])):
            mat=[SAGE,GRAPHITE,GRAPHITE,SAGE,SAGE][i]
            for k in range(len(a)-1):
                for j,normal in [(0,[0,-self.sign,0]),(-1,[0,self.sign,0])]:
                    self.facet([a[k,j],a[k+1,j],b[k+1,j],b[k,j]],mat,normal)
            for j in range(len(cross)-1):
                for k,normal in [(0,[-1,0,0]),(-1,[1,0,0])]:
                    self.facet([a[k,j],a[k,j+1],b[k,j+1],b[k,j]],mat,normal)
        top=layers[-1]
        for k in range(len(top)-1):
            for j in range(len(cross)-1):
                self.facet([top[k,j],top[k+1,j],top[k+1,j+1],top[k,j+1]],SAGE,[0,0,1])

    def build(self):
        self.bay()
        self.vanes()
        self.pump()
        self.access_panel()
        self.sill()
        self.roof()


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    source_info=json.loads((ROOT/"selection.json").read_bytes())["sources"]
    geometry=json.loads((ROOT/"shoulders/geometry.json").read_bytes())["parts"]
    stock=json.loads((ROOT/"reopen.json").read_bytes())
    (OUT/"fbx").mkdir(exist_ok=True)
    results={}
    for key,sign in [("part_02487",-1),("part_02488",1)]:
        info=source_info[key]
        filename=ROOT/info["path"]
        assert digest(filename)==info["sha256"]
        origin=np.array(geometry[key]["pivot"])
        model=source.batch_models(filename,{key})[key]
        initial=read_surface(model,100,origin)
        slots=model["slots"]+list(COATING)
        part=Shoulder(initial,sign,slots)
        part.build()
        # Original skin includes finely cut sub-mm seams. Remove only tiny fragments
        # created on the new aperture edge that would collapse under the UE weld.
        polys=np.array(part.sheet.faces)
        size=np.linalg.norm(np.cross(polys[:,1,:3]-polys[:,0,:3],polys[:,2,:3]-polys[:,0,:3]),axis=1)
        span=np.linalg.norm(polys[:,:,:3]-np.roll(polys[:,:,:3],1,axis=1),axis=2).max(1)
        good=(size/np.maximum(span,1.e-12)>.00008)
        part.sheet.faces=[face for face,yes in zip(part.sheet.faces,good) if yes]
        part.sheet.slots=[idx for idx,yes in zip(part.sheet.slots,good) if yes]
        dest=OUT/"fbx"/(key+".fbx")
        stats=export_surface(key,part.sheet,origin,slots,list(model["UV"]),dest)
        recovered=source.batch_models(dest,{key})[key]
        assert recovered["slots"]==slots and len(recovered["mat"])==stats["triangles"]
        mapped=dict(stock[key]["materials"])|COATING
        assert set(mapped)==set(slots)
        counts=dict(Counter(slots[i] for i in part.sheet.slots))
        assert counts=={name:int(sum(recovered["mat"]==i)) for i,name in enumerate(slots)}
        stats.update(name=key,fbx=dest.relative_to(OUT).as_posix(),asset=info["asset"],pivot=origin.tolist(),
                     source=str(filename.relative_to(LAB)),sourceSha256=info["sha256"],sourceTriangles=len(initial.faces),
                     slotAssets=mapped,sectionTrianglesBySlot=counts,uvLayers=list(recovered["UV"]),
                     clippedSourceTriangles=part.cut_count,featureTriangles=part.features,
                     boundsShipCm=(np.array(stats["boundsLocalCm"])+origin).round(4).tolist())
        results[key]=stats
    data=dict(parts=results,hideVisualIds=HIDE,hideLabelIds=["text_part_01871","text_part_01900"],
              coordinateSystem="Vessel UE cm. FBX metres = (UE - original component pivot) * (0.01,-0.01,0.01).",
              binding="Retain each installed shoulder owner, local transform and zero collision.",
              recessDepthCm=67.,vanesPerSide=4,capHinges=0)
    (OUT/"manifest.json").write_text(json.dumps(data,indent=2),encoding="utf-8")
    print([(k,v["triangles"],v["clippedSourceTriangles"]) for k,v in results.items()])


if __name__=="__main__":
    main()
