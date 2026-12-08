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
FRAME = "K01_SageFrame"
GRAPHITE = "K01_Plenum"
SLATE = "K01_CastSlate"
STEEL = "K01_TrimSteel"
OCHRE = "K01_SafetyOchre"
IVORY = "K01_PanelPaint"
COATING = {name: "/Game/K01ShellMatch830/Materials/MI_K01_"+label for name,label in
           [(SAGE,"Sage"),(FRAME,"SageFrame"),(GRAPHITE,"Graphite"),(OCHRE,"Amber"),(IVORY,"Ivory")]}
COATING.update({SLATE:"/Game/Wayfarer/Materials/Instances/MI_mat_0240",
                STEEL:"/Game/Wayfarer/Materials/Instances/MI_mat_0238"})
MIRROR = np.array([1.,-1.,1.])
HIDE = [f"part_{n:05d}" for n in [1872,1901,*range(2491,2507)]]
# Longitudinal fold stations of the replacement frame. Between the heel transition
# and the door the visible fascia is ONE plane in plan; no fine triangulation stripes.
STATIONS = np.array([-989.,-970.,-944.,-919.,-898.,-873.,-795.,-625.,-478.,-350.,-245.,-173.])
FOLD_X=np.array([-989.,-970.,-944.,-919.,-898.,-873.,-152.])
FOLD_Y=np.array([582.,610.,636.,647.,648.,644.,373.])
FULL_CUT = rectangle(-929.,-452.,11.,187.,25.,26.)


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def height(x, v):
    """Follow the installed cowl shoulder line. The bottom rail stays longitudinal."""
    return v+.038*(x+875.)*np.clip(v/185.,0.,1.)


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
        return np.interp(x,FOLD_X,FOLD_Y)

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

    def sunk_screw(self,x,v,r,d):
        angles=np.arange(10)*2.*np.pi/10.
        loop=np.stack([np.cos(angles),np.sin(angles)],axis=1)
        center=np.array([x,v])
        self.seam(center+loop*r,center+loop*r*.68,d+.30,d+.39,SLATE)
        self.seam(center+loop*r*.68,center+loop*r*.53,d+.39,d+.18,STEEL)
        self.plane(center+loop*r*.53,d+.2,GRAPHITE)

    def bay(self):
        self.tag="continuous armour frame, folded jambs and rear plenum"
        outer=rectangle(-961,-170,-13,231,38,33)
        face=rectangle(-951,-185,-3,218,30,26)
        lip=rectangle(-927,-455,11,188,28,24)
        chamfer=rectangle(-920,-463,17,181,24,21)
        throat=rectangle(-917,-467,20,178,22,19)
        back=rectangle(-902,-489,26,171,15,14)
        def landing(x,v):
            z=height(x,v)
            return self.side_y(x,z)-self.base(x)-2.7
        self.edge(self.ring(outer,landing),self.ring(face,9.),FRAME,self.out(outer,face))
        self.seam(face,lip,9.,9.,FRAME)
        self.seam(lip,chamfer,9.,4.,FRAME)
        self.seam(chamfer,throat,4.,-2.5,GRAPHITE)
        self.edge(self.ring(throat,-2.5),self.ring(back,-58.),SLATE,self.out(throat,back,True))
        self.plane(back,-58.,GRAPHITE)
        for x,v in [(-940.,40.),(-937.,171.),(-442.,32.),(-435.,179.),(-218.,188.)]:
            self.sunk_screw(x,v,2.2,9.)
        # The rear plenum has just three pressed structural uprights; the four leading
        # edges in front of it must remain distinct at the normal boarding distance.
        for x in (-766,-646,-526):
            self.box(x-4.5,x+4.5,30,168,1.5,4.,-58.,-53.,SLATE)

    def vanes(self):
        self.tag="airflow cassette bed and top retainer"
        # The bank sits in a sheet-metal cassette. Its lower edge turns back under the
        # fins, creating a single dark drip tray instead of an isolated straight rail.
        self.box(-766,-473,21,41,9,5,-55.,-7.,GRAPHITE)
        profile=[(23.,-4.),(23.,-12.),(30.,-17.),(34.,-7.),
                 (49.,2.7),(52.,4.1),(49.,6.),(45.,5.5)]
        rails=[np.array([self.place(x,v,d) for v,d in profile]) for x in (-763.,-750.,-495.,-478.)]
        for a,b in zip(rails,rails[1:]):
            for i in range(len(a)):
                j=(i+1)%len(a)
                pts=np.array([a[i],a[j],b[j],b[i]])
                h=pts.mean(0)-(a.mean(0)+b.mean(0))/2
                self.facet(pts,SLATE if i>=4 else GRAPHITE,h)
        self.facet(rails[0],SLATE,[-1,0,0]); self.facet(rails[-1],SLATE,[1,0,0])
        self.box(-736,-477,159,173,5,4,-55.,-2.,GRAPHITE)
        self.tag="four formed diagonal cooling vanes"
        for x in (-751.,-689.,-627.,-565.):
            # In both elevation and depth the leading edge tilts; the broad web is
            # legible even from a straight side view. A folded steel nose catches light.
            span=[(0.,-3.),(3.,1.),(6.,2.),(10.,-1.),(38.,-49.),(34.,-53.)]
            rings=[]
            for v,shift,taper in [(43.,0.,.94),(52.,2.,1.),(153.,43.,1.),(165.,47.,.89)]:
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
        path=[(-874.,19.,-18.),(-874.,80.,-18.)]
        radius=44.
        for angle in np.linspace(np.pi,np.pi/2,11):
            path.append((-830.+radius*np.cos(angle),83.+radius*np.sin(angle),-18.))
        path.extend([(-794.,127.,-18.),(-782.,127.,-23.),(-769.,127.,-39.),(-764.,127.,-57.)])
        self.tubing(path,[18.]*len(path),SLATE)
        for v in [59.,68.,78.]:
            self.tubing([(-874.,v+s,-18.) for s in [-3.,-2.3,2.3,3.]],[18.1,20.,20.,18.1],OCHRE if v==68 else STEEL)
        for x in [-819.,-809.,-800.]:
            self.tubing([(x+s,127.,-18.) for s in [-2.8,-2.,2.,2.8]],[18.1,20.,20.,18.1],OCHRE if x==-809 else STEEL)
        self.tag="pump housing and captive access cover"
        self.box(-849.,-758.,22.,86.,8.,8.,-51.,-6.,SLATE)
        self.box(-843.,-764.,29.,80.,6.,5.,-6.5,-3.,GRAPHITE)
        self.box(-839.,-768.,33.,76.,5.,4.,-3.4,-1.,SLATE)
        self.box(-831.,-811.,52.,58.,.7,.7,-1.,.1,OCHRE)
        for x in [-799.,-793.,-787.]:
            self.box(x-1.,x+1.,48.,61.,.5,1.,-1.,.15,GRAPHITE)
        for x in [-835.,-775.]:
            for v in [39.,66.]:
                self.box(x-1.5,x+1.5,v-1.5,v+1.5,.8,.8,-1.2,.35,STEEL)

    def access_panel(self):
        self.tag="flush forward inspection panel, reveal and captive catches"
        # Coat and frame share a continuous skin; black elastomer remains inside the gap.
        rim=rectangle(-410.,-248.,26.,171.,12.,11.)
        seal=rectangle(-408.,-250.,28.,169.,11.,10.)
        plate=rectangle(-404.,-254.,31.,166.,9.,8.)
        self.seam(rim,seal,9.5,10.8,FRAME)
        self.seam(seal,plate,10.8,9.9,GRAPHITE)
        self.plane(plate,10.7,FRAME)
        for x in [-393.,-265.]:
            for v in [40.,155.]:
                self.sunk_screw(x,v,2.65,10.7)
        self.box(-397.,-391.5,79.,100.,1.5,1.8,10.8,11.9,GRAPHITE)

    def sill(self):
        self.tag="lower ivory sill with graphite folded return"
        outline=rectangle(-966.,-169.,-40.,8.,27.,11.)
        crest=rectangle(-955.,-176.,-30.,9.,23.,8.)
        middle=rectangle(-948.,-181.,-26.,4.,18.,6.)
        self.edge(self.ring(outline,-4.),self.ring(crest,11.),GRAPHITE,self.out(outline,crest))
        self.seam(crest,middle,11.,15.,IVORY)
        self.plane(middle,15.,IVORY)
        for x,span in ((-887.,21.),(-400.,47.)):
            q=np.array([(x+6,-22),(x+span-3.,-22),(x+span+6.,-5.),(x,-5.)])
            self.plane(q,15.32,OCHRE)

    def roof(self):
        """Press the crown and cheek of one removable cover from a single folded sheet."""
        self.tag="pressed cover: planar cheek, broad crown and continuous folded hem"
        xs=np.array([-907.,-891.,-871.,-858.,-836.,-824.,-777.,-686.,-582.,
                     -564.,-551.,-530.,-518.,-486.,-456.,-448.])
        ts=[0.,.095,.22,.37,.55,1.,1.13,1.27,1.42,2.17,2.85,3.]
        rail_slope=-271./721.
        def cheek(x,z):
            # A brake-formed longitudinal plane across the entire cover. Evaluating it
            # in SHIP coordinates keeps the inclined door-side end from twisting it.
            return 655.4+rail_slope*(x+873.)-.72*(z-216.2-.038*(x+875.))
        def sample(x,t):
            u=(x-xs[0])/(xs[-1]-xs[0])
            corner=max(0.,1.-min(x-xs[0],xs[-1]-x)/20.)
            # The front return recedes inboard beside the central roof. Its side
            # edge stays on the aperture flange, as in the selected boarding view.
            rim=height(x,216.2)+corner*3.
            top=351.+5.*u-corner*3.6
            sweep=20.+87.*u
            front_shift=np.interp(t,[0.,.095,1.,1.27,1.42,2.85,3.],
                                    [sweep,sweep*.94,39.*u+3.,34.*u,32.*u,30.*u,31.*u])
            xx=x+front_shift
            z=np.interp(t,[0.,.095,1.,1.13,1.27,1.42,2.85,3.],
                        [top-4.4,top-1.6,top,top-2.4,top-9.4,top-17.4,rim+5.5,rim])
            bend=cheek(xx,top-17.4)
            inside=max(321.,bend-157.)+corner*8.
            y=cheek(xx,z) if t>=1.42 else np.interp(t,[0.,.095,1.,1.13,1.27,1.42],
                        [inside,inside+7.,bend-22.,bend-12.,bend-5.5,bend])
            if t==3.:y-=1.7
            return np.array([xx,self.sign*y,z])
        seat=np.array([[sample(x,t) for t in ts] for x in xs])
        layers=[]
        for outset,rise in [(0.,-6.2),(0.,-3.3),(.7,-2.),(1.7,-.9),(1.7,0.)]:
            grid=seat.copy();grid[:,:,2]+=rise
            grid[:,:,1] += np.array([min(1.,2.*t/1.42-1.)*outset*self.sign for t in ts])[None,:]
            grid[0,:,0]-=outset;grid[-1,:,0]+=outset
            grid[0,8:,1]-=outset*(rail_slope+.72*.038)*self.sign
            grid[-1,8:,1]+=outset*(rail_slope+.72*.038)*self.sign
            layers.append(grid)
        for i,(a,b) in enumerate(zip(layers,layers[1:])):
            mat=[SAGE,GRAPHITE,GRAPHITE,SAGE][i]
            for k in range(len(a)-1):
                for j,h in [(0,[0,-self.sign,0]),(-1,[0,self.sign,0])]:
                    self.facet([a[k,j],a[k+1,j],b[k+1,j],b[k,j]],mat,h)
            for j in range(len(ts)-1):
                for k,h in [(0,[-1,0,0]),(-1,[1,0,0])]:
                    self.facet([a[k,j],a[k,j+1],b[k,j+1],b[k,j]],mat,h)
        # The high forward return crosses a sloping lower installation sill. Close
        # that end all the way down to the donor shoulder rather than suspending
        # an unsupported bent sheet over the original skin.
        def mount(points,direction):
            band=np.asarray(points)+direction*2.7
            heels=[]
            for q in band:
                foot,normal,_,_=self.tree.find_nearest(Vector(q))
                n=np.array(normal,dtype=float)
                if np.dot(n,q-np.array(foot))<0:n=-n
                heels.append(np.array(foot)-n*1.0)
            for i in range(len(points)-1):
                self.facet([points[i],points[i+1],band[i+1],band[i]],GRAPHITE,-direction)
                self.facet([band[i],band[i+1],heels[i+1],heels[i]],SAGE,-direction)
        mount(layers[0][0],np.array([1.,0.,0.]))
        mount(layers[0][-1],np.array([-1.,0.,0.]))
        mount(layers[0][:,0],np.array([0.,self.sign,0.]))
        top=layers[-1]
        mask=top[:,8:11].reshape(-1,3)
        residual=mask[:,1]*self.sign-np.array([cheek(x,z) for x,_,z in mask])
        assert np.ptp(residual)<1.e-5,np.ptp(residual)
        self.cheek_state={"doorEndCheekUpperUE":top[-1,8].round(4).tolist(),
                          "doorEndCheekLowerUE":top[-1,10].round(4).tolist(),
                          "maxPlaneResidualCm":float(np.ptp(residual))}
        pockets=[]
        for k,(x0,x1) in enumerate(zip(xs,xs[1:])):
            for j,(t0,t1) in enumerate(zip(ts,ts[1:])):
                corners=np.array([top[k,j],top[k+1,j],top[k+1,j+1],top[k,j+1]])
                if t0==.22 and t1==.37 and (x0,x1) in [(-858.,-836.),(-551.,-530.)]:
                    pockets.append(corners)
                else:
                    self.facet(corners,SAGE,[0,self.sign if t0>=1.3 else 0,1])
        for corners in pockets:
            center=corners.mean(0)
            rim=center+(corners-center)*.84;rim[:,2]-=.8
            floor=center+(corners-center)*.75;floor[:,2]-=2.2
            for i in range(4):
                j=(i+1)%4
                self.facet([corners[i],corners[j],rim[j],rim[i]],SAGE,[0,0,1])
                self.facet([rim[i],rim[j],floor[j],floor[i]],STEEL,[0,0,1])
            self.facet(floor,SLATE,[0,0,1])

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
                     clippedSourceTriangles=part.cut_count,featureTriangles=part.features,coverCheek=part.cheek_state,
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
