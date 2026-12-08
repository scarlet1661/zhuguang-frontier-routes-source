"""Press the two shoulder lids and apertures to the selected K-01 side elevation."""
from collections import Counter
from mathutils import Vector
from pathlib import Path
import hashlib
import importlib.util
import json
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]
OLD = LAB / 'Tools/K01ShellMatch830/shoulder'
spec = importlib.util.spec_from_file_location('shoulder830', OLD/'build.py')
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)
old = json.loads((OLD/'manifest.json').read_bytes())['parts']
native = json.loads((LAB/'Automation/Evidence/K01ShellMatch830/assets/539f2259009c/reopen.json').read_bytes())
face_shape = np.array([(-921,-3),(-283,-3),(-236,28),(-236,160),(-260,191),
                       (-432,236),(-827,254),(-900,251),(-951,190),(-951,24)],float)
mouth = np.array([(-899,12),(-463,12),(-435,29),(-435,147),(-453,173),
                  (-476,176),(-827,196),(-836,196),(-912,122),(-912,25)],float)
door = s.rectangle(-397,-278,32,167,10,11)


def ring_scale(points,dx,dv):
    c=points.mean(0)
    return c+(points-c)*(1-np.array([dx,dv])*2/np.ptp(points,axis=0))


class Form(s.Shoulder):
    def __init__(self,sign,slots):
        self.sign=sign
        self.slots=slots
        self.sheet=s.Surface()
        self.tag='zones03-04'
        self.features=Counter()

    def rim(self):
        # A deep upper aft splay exposes the pipe bend with one diagonal wall.
        roll=ring_scale(mouth,3.3,3.0)
        throat=ring_scale(mouth,6.4,5.1)
        back=ring_scale(mouth,18,10)
        # Form a continuous annulus. Cut a second real aperture for the small lid.
        self.seam(face_shape,mouth,9,9,s.FRAME)
        self.punch(door)
        self.seam(mouth,roll,9,6.6,s.FRAME)
        self.seam(roll,throat,6.6,-2.4,s.FRAME)
        self.edge(self.ring(throat,-2.4),self.ring(back,-58),s.SLATE,self.out(throat,back,True))
        self.plane(back,-58,s.GRAPHITE)
        for x in (-766,-646,-526):
            self.box(x-4.5,x+4.5,30,168,1.5,4,-58,-53,s.SLATE)
        # The same folded rim turns over the top and left, then runs behind
        # the ivory station on the door side, without an added edge strip.
        outer=face_shape.copy()
        outer[:,0]+=np.array([-8,8,14,14,8,2,0,-10,-10,-10])
        outer[:,1]+=np.array([-8,-8,-3,3,12,12,9,9,4,-4])
        self.edge(self.ring(face_shape,9),self.ring(outer,-7),s.FRAME,self.out(outer,face_shape))
        self.edge(self.ring(outer,-7),self.ring(outer,-24),s.FRAME,self.out(outer,face_shape))
        for x,v in [(-936,40),(-934,169),(-416,37),(-413,184),(-250,57)]:
            self.sunk_screw(x,v,1.9,9)

    def punch(self,pattern):
        real=pattern.copy()
        real[:,1]=s.height(real[:,0],real[:,1])
        sheet=s.Surface()
        for tri,sl in zip(self.sheet.faces,self.sheet.slots):
            center,pieces=s.clip(tri,real,True)
            if center is None or len(center)<3:
                sheet.faces.append(tri);sheet.slots.append(sl)
            else:
                for piece in pieces:sheet.add(piece,sl)
        self.sheet=sheet

    def small_door(self):
        gasket=ring_scale(door,1.9,2.0)
        lip=ring_scale(door,4.9,4.9)
        paint=ring_scale(door,5.5,5.5)
        self.seam(door,gasket,9,7.1,s.FRAME)
        self.seam(gasket,lip,7.1,4.0,s.GRAPHITE)
        self.seam(lip,paint,4.0,6.9,s.FRAME)
        self.plane(paint,6.9,s.FRAME)
        # Shallow captive fixings and an actual folded finger return at the rear.
        for x in [-383.,-292.]:
            for z in [46.,153.]:self.sunk_screw(x,z,2.2,6.9)
        self.box(-389.,-386.2,86.,108.,.65,1.8,6.9,9.5,s.GRAPHITE)
        self.box(-387.6,-385.7,88.,106.,.4,1.,9.4,10.6,s.SLATE)

    def permanent_deck(self):
        # White stationary shoulder above the small inspection door. Its outer
        # fold follows the falling sage rim, rising towards the inboard roof.
        # The outboard cheek and apron are a single fold at the jamb.
        xx=[-926,-900,-835,-700,-550,-482,-455,-432,-404,-380,-350,-320,
            -285,-260,-244,-236,-218,-198,-180,-167,-156]
        ys=[0,.08,.18,.30,.42,.54,.66,.78,.89,.96,1.]
        def section(x):
            v=np.interp(x,[-926,-900,-827,-432,-260,-236,-180,-156],
                          [225,255,260,244,199,173,146,135])
            reach=np.clip((x+489)/57,0,1)
            outer=self.base(x)-7+reach*8
            outer-=np.interp(x,[-180,-156],[0,15])
            inner=329.2 if x>=-432 else 321.5
            outer_z=s.height(x,v)+2.
            top=[]
            for a in ys:
                y=inner+(outer-inner)*a
                # Both stock skins meet here. Seat the entire new bridge on
                # the upper envelope, with a continuous edge to the roof rim.
                hit=self.stock_tree.ray_cast(Vector((x,self.sign*y,550)),Vector((0,0,-1)))[0]
                stock=hit.z if hit is not None else 0
                line=(1-a)*316+a*outer_z+4.5*np.sin(np.pi*a)
                h=max(line,stock+2.) if reach>0 else line
                if reach<1:
                    rear=outer_z+(1-a)*min(76.,350-outer_z)
                    h=(1-reach)*rear+reach*h
                # Keep the sharp stock chine at y=360 behind the pressing
                # even where it drops through several cm between sample rows.
                skirt=7.5*reach*np.clip((y-inner)/12,0,1)*np.clip((outer-y)/10,0,1)
                top.append([x,self.sign*(y+skirt),h])
            return np.array(top)
        stations=np.asarray([section(x) for x in xx])
        # Smooth only the paint across the pressed top. Each station uses a
        # tangent plane fitted to its neighbouring nodes in physical cm;
        # the cheek, the return and the roof rim have separate corner normals.
        normals=np.empty_like(stations)
        nodes=stations.reshape(-1,3)
        for rowno,row in enumerate(stations):
            for colno,point in enumerate(row):
                delta=nodes-point
                weights=np.exp(-.5*((delta[:,0]/32.)**2+(delta[:,1]/15.)**2))
                keep=weights>.003
                axes=np.column_stack((delta[keep,:2],np.ones(keep.sum())))
                scale=np.sqrt(weights[keep])
                dx,dy,_=np.linalg.lstsq(axes*scale[:,None],delta[keep,2]*scale,rcond=None)[0]
                normals[rowno,colno]=s.norm(np.array([-dx,-dy,1.]))
        for j,(x,y,a,b) in enumerate(zip(xx,xx[1:],stations,stations[1:])):
            for i in range(len(a)-1):
                ns=[normals[j,i],normals[j+1,i],normals[j+1,i+1],normals[j,i+1]]
                self.facet([a[i],b[i],b[i+1],a[i+1]],s.IVORY,[0,self.sign,.85],smooth=ns)
            if y>=-285:
                low=(a[-1].copy(),b[-1].copy())
                low[0][2]=low[1][2]=-3
                self.facet([a[-1],b[-1],low[1],low[0]],s.IVORY,[0,self.sign,0])
        last=stations[-1]
        for j in range(len(last)-1):
            pts=np.array([last[j],last[j+1]])
            inside=pts.copy();inside[:,1]-=self.sign*(1.2+4*ys[j])
            inside[:,2]-=max(5.,15*ys[j]);inside[:,0]+=1.2
            self.facet([*pts,inside[1],inside[0]],s.IVORY,[1,self.sign*.2,0])
        self.apron_tree=s.donor_bvh(self.sheet.faces)

    def hood(self):
        # The two end folds are traced across the crown depth, with a swept
        # forward return. The upper panel and hem share one sheet perimeter.
        us=[0,.016,.048,.14,.23,.32,.5,.69,.78,.88,.953,.982,1]
        ts=[0,.065,.16,.28,.37,.60,.79,.88,1,1.12,1.24,1.32,2.85,3]
        def point(u,t):
            x=-853+u*420
            rim=s.height(x,255-15*u)
            top=349.5+6*u
            offset=np.interp(t,[0,.16,.60,.88,1,1.12,1.32,2.85,3],
                             [26+89*u,25+88*u,16+72*u,10+51*u,4+41*u,
                              4+35*u,4+20*u,5+1.5*u,6+u])
            # Round the corner of the folded footprint over two short facets;
            # no discontinuous black end face intrudes into the white decking.
            tip=max(0.,1.-min(u,1-u)/.048)
            z=np.interp(t,[0,.16,.88,1,1.12,1.24,1.32,2.85,3],
                        [top-2.4,top,top,top-.7,top-1.7,top-4.0,top-8.5,rim+6,rim+2.2*tip])
            xx=x+offset
            outer=self.base(xx)+13
            hard=outer-.64*(top-rim)
            inner=min(316+8*u,hard-80)
            y=np.interp(t,[0,.065,.88,1,1.12,1.24,1.32,2.85,3],
                        [inner+tip*7,inner+11,hard-14,hard-6,hard-2,
                         hard+1.5,hard+5.5,outer-1,outer-2-tip])
            return np.array([xx,self.sign*y,z])
        grid=np.array([[point(u,t) for t in ts] for u in us])
        holes=[]
        for i,(ua,ub) in enumerate(zip(us,us[1:])):
            for j,(ta,tb) in enumerate(zip(ts,ts[1:])):
                p=np.array([grid[i,j],grid[i+1,j],grid[i+1,j+1],grid[i,j+1]])
                if (ua,ub) in ((.14,.23),(.69,.78)) and ta==.28:
                    holes.append(p)
                else:
                    self.facet(p,s.SAGE,[0,self.sign if ta>1.15 else 0,1])
        for p in holes:
            ctr=p.mean(0);a=ctr+(p-ctr)*.78;b=ctr+(p-ctr)*.68
            a[:,2]-=.6;b[:,2]-=2.6
            for i in range(4):
                j=(i+1)%4
                self.facet([p[i],p[j],a[j],a[i]],s.SAGE,[0,0,1])
                self.facet([a[i],a[j],b[j],b[i]],s.STEEL,[0,0,1])
            self.facet(b,s.SLATE,[0,0,1])
        for row,hint,dxy in [(grid[:,0],[0,-self.sign,0],[0,1.5*self.sign]),
                             (grid[:,-1],[0,self.sign,0],[0,-2.9*self.sign]),
                             (grid[0],[-1,0,0],[2.8,0]),(grid[-1],[1,0,0],[-2.8,0])]:
            layers=[row]
            for d,dz in [(0,-2.),(.42,-3.4),(1,-5.9),(1,-9.0)]:
                q=row+np.array([d*dxy[0],d*dxy[1],dz])
                layers.append(q)
            for a,b,mat in zip(layers,layers[1:],[s.SAGE,s.SAGE,s.GRAPHITE,s.GRAPHITE]):
                for i in range(len(a)-1):
                    self.facet([a[i],a[i+1],b[i+1],b[i]],mat,hint)
            # An end sill closes each end down onto its mounting deck. The lower
            # part follows the deck's diagonal rise rather than a vertical slab.
            if abs(hint[0])==1:
                a=layers[-1]
                outer=a[-1,1]*self.sign;inner=a[0,1]*self.sign
                fraction=np.clip((outer-a[:,1]*self.sign)/max(outer-inner,1),0,1)
                b=a.copy();b[:,0]-=hint[0]*3.5
                b[:,2]=a[-1,2]-1+fraction*min(65, (a[0,2]-a[-1,2])*.78)
                for j,q in enumerate(b):
                    hit=self.apron_tree.ray_cast(Vector((q[0],q[1],550)),Vector((0,0,-1)))[0]
                    if hit is not None and hit.z>175:
                        b[j,2]=min(a[j,2]-1.2,hit.z-2.5)
                for i in range(len(a)-1):
                    self.facet([a[i],a[i+1],b[i+1],b[i]],s.FRAME,hint)

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    io_spec=importlib.util.spec_from_file_location('main832', LAB/'Tools/K01Nozzle832/model/build.py')
    io=importlib.util.module_from_spec(io_spec);io_spec.loader.exec_module(io)
    io.HERE=HERE;io.ASSET='/Game/K01ShellMatch830'
    roofdir=LAB/'Tools/K01Cowl835/model'
    roofrow=json.loads((roofdir/'manifest.json').read_bytes())['parts']['part_02484']
    roofmesh=s.source.batch_models(roofdir/roofrow['fbx'],{'part_02484'})['part_02484']
    roof=s.read_surface(roofmesh,100,np.array(roofrow['pivot']))
    parts={}
    for key,sign in [('part_02487',-1),('part_02488',1)]:
        row=old[key];base=OLD/row['fbx']
        assert s.digest(base)==row['sha256']
        source=s.source.batch_models(base,{key})[key]
        mesh=s.read_surface(source,100,np.array(row['pivot']))
        names=list(row['featureTriangles']);counts=list(row['featureTriangles'].values())
        starts=np.cumsum([len(mesh.faces)-sum(counts),*counts]).tolist()
        # Hold all equipment, mounts and the two-part lateral sill at their
        # actual imported triangles. The forward panel has its own real reveal.
        protected=s.Surface()
        for i in (1,2,3,4,6):
            lo,hi=starts[i:i+2]
            protected.faces.extend(mesh.faces[lo:hi]);protected.slots.extend(mesh.slots[lo:hi])
        shell=s.Surface()
        real=mouth.copy()
        real[:,1]=s.height(real[:,0],real[:,1])
        for f,sl in zip(mesh.faces[:starts[0]],mesh.slots[:starts[0]]):
            if (sign*f[:,1]).max()<340 or f[:,2].max()<0 or f[:,2].min()>215:
                shell.faces.append(f);shell.slots.append(sl);continue
            core,outside=s.clip(f,real,True)
            if core is None or len(core)<3:
                shell.faces.append(f);shell.slots.append(sl);continue
            for q in outside:shell.add(q,sl)
            if sign*np.mean(core[:,1])<np.interp(np.mean(core[:,0]),s.FOLD_X,s.FOLD_Y)-58:
                shell.add(core,sl)
        npreserved=len(protected.faces)
        protected.faces+=shell.faces;protected.slots+=shell.slots
        form=Form(sign,source['slots'])
        form.stock_tree=s.donor_bvh(roof.faces+shell.faces)
        form.rim();form.small_door();form.permanent_deck();form.hood()
        protected.faces+=form.sheet.faces;protected.slots+=form.sheet.slots
        mats={n:native[key]['bindings'][n] for n in source['slots']}
        out=io.register(key,protected,mats,list(source['UV']),row['sha256'],dict(
            equipmentAndSillTriangles=npreserved, aperture=mouth.tolist(),outerFrame=face_shape.tolist(),
            protectedFeatureGroups=[names[i] for i in (1,2,3,4,6)]))
        parts[key]=out
    (HERE/'manifest.json').write_text(json.dumps(dict(parts=parts,base='MAIN835 / 5747c1689466',
        upperCoverHinges=0),indent=2)+'\n',encoding='utf-8')
    print([(k,r['sha256'],r['triangles']) for k,r in parts.items()])

if __name__=='__main__':
    main()
