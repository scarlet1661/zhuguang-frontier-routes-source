"""Roll the true section of the shoulder lid and form the fixed panel against the jamb."""
import importlib.util
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
BASE=TOOLS/'K01Shoulder836/model'
spec=importlib.util.spec_from_file_location('base836',BASE/'build.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
s=base.s
baseline=json.loads((BASE/'manifest.json').read_bytes())['parts']


def norm(v):
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1.e-12)


def quadratic(p0,p1,p2,t):
    return p0*(1.-t)**2+2.*p1*t*(1.-t)+p2*t*t


def easing(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)


def spline(xs,values,x):
    """Cubic Hermite interpolation with derivatives in centimetres."""
    i=np.clip(np.searchsorted(xs,x)-1,0,len(xs)-2)
    width=xs[i+1]-xs[i]
    t=(x-xs[i])/width
    im=max(i-1,0);ip=min(i+2,len(xs)-1)
    ma=(values[i+1]-values[im])/(xs[i+1]-xs[im])
    mb=(values[ip]-values[i])/(xs[ip]-xs[i])
    return ((2*t**3-3*t**2+1)*values[i]+(t**3-2*t**2+t)*width*ma+
            (3*t**2-2*t**3)*values[i+1]+(t**3-t**2)*width*mb)


def normals(grid,sign):
    nx,ny=grid.shape[:2]
    a=np.gradient(grid,axis=0);b=np.gradient(grid,axis=1)
    n=norm(np.cross(a,b))*sign
    return n


def patch(form,grid,material,ns=None,skip=()):
    if ns is None:ns=normals(grid,form.sign)
    for i in range(len(grid)-1):
        for j in range(grid.shape[1]-1):
            if (i,j) in skip:continue
            ids=((i,j),(i+1,j),(i+1,j+1),(i,j+1))
            vn=np.array([ns[k] for k in ids])
            form.facet([grid[k] for k in ids],material,vn.mean(0),smooth=vn)


class Capture(base.Form):
    """Collect existing 836 section stations directly from its evaluated panels."""
    def facet(self,points,mat,hint,smooth=None):
        if self.reading and smooth is not None and mat==s.IVORY:
            self.prior_top.append(np.array(points))
        return super().facet(points,mat,hint,smooth)


class Curved(base.Form):
    def apron(self,control):
        sig=self.sign
        # The 836 fixed roof seam and receiving cheek are hard boundaries. The
        # intervening press is a series of tangential quadratic blends, including
        # the outside quarter fold which previously ended in a single edge.
        xs=control[:,0,0]
        extra=np.arange(-515.,-156.,9.)
        xx=np.unique(np.r_[xs,extra])
        ww=np.array([0,.30,.54,.78,1.,1.])
        def section(x):
            old=spline(xs,control,x)
            active=easing((x+525)/95)
            # Five substantial control stations define this shoulder across the
            # beam; microscopic stock intersections must not dictate extra folds.
            p=old[[0,3,5,7,10]]
            depth=np.clip((x+385)/110.,0,1)
            p[1:4,1]+=sig*active*np.array([4.5,8.+3.5*depth,7.])
            p[1:4,2]+=active*np.array([2.5,5.5,4.])
            p[-1,1]+=sig*active*2.
            bottom=p[-1].copy()
            bottom[2]-=np.interp(x,[-525,-432,-285,-225,-155],[10.,25.,36.,42.,28.])
            p=np.vstack((p,bottom))
            out=[p[0]]
            # Leave the long design flats and form the shoulders of the bend.
            for k in range(1,5):
                back,forward=p[k-1]-p[k],p[k+1]-p[k]
                u_in=.40 if k<4 else .54
                u_out=.40 if k<4 else .75
                a=p[k]+u_in*back;b=p[k]+u_out*forward
                for t in (0,.16,.33,.5,.67,.84,1):
                    out.append(quadratic(a,p[k],b,t))
            out.append(bottom)
            return np.asarray(out)
        grid=np.asarray([section(x) for x in xx])
        patch(self,grid,s.IVORY)
        # The side skin below the curved fold shares the entire boundary. It
        # vanishes beneath the original green rim where the rim masks its edge.
        cheek=grid[:,-1].copy();lo=cheek.copy();lo[:,2]=-3.
        mask=xx>=-320
        cheekgrid=np.stack((cheek[mask],lo[mask]),axis=1)
        patch(self,cheekgrid,s.IVORY)
        end=grid[-1]
        back=end.copy(); back[:,0]+=1.2;back[:,1]-=sig*3.2;back[:,2]-=5.
        patch(self,np.array([end,back]),s.IVORY)
        self.apron_tree=s.donor_bvh(self.sheet.faces)
        self.apron_data=(xx,grid)
        self.info['jambApron']=dict(stations=len(xx),sectionVertices=len(grid[0]),endCheekTurnSamples=7)

    def lid(self):
        sig=self.sign
        # Across the shoulder this is an actual pressed radius; the diagonal
        # face has a tangent takeoff at its crown and a second smaller heel.
        ts=np.unique(np.r_[[0,.07,.16,.28,.37,.56,.79,1.],np.linspace(1,2,10),
                           [2.18,2.50,2.78,3.],np.linspace(3,4,7)])
        us=[0.,.12,.20,.29,.44,.61,.70,.79,.88,1.]
        def surf(u,t):
            x=-848+413*u
            top=349.2+6.2*u
            rim=s.height(x,255-15*u)
            off=7+u
            for _ in range(3):
                outer=self.base(x+off)+12.
                hard=outer-.64*(top-rim)
                inner=316+8*u
                if t<=1:
                    y=inner+(hard-15-inner)*t
                    z=top-.65*(1-t)**2
                elif t<=2:
                    y,z=quadratic(np.array([hard-15,top]),np.array([hard,top]),
                                  np.array([hard+.64*15,top-15]),t-1)
                elif t<=3:
                    a=t-2
                    y=(1-a)*(hard+.64*15)+a*(outer-.64*3.8)
                    z=(1-a)*(top-15)+a*(rim+7.0)
                else:
                    y,z=quadratic(np.array([outer-.64*3.8,rim+7.0]),
                                  np.array([outer,rim+3.2]),np.array([outer-.7,rim+1.8]),t-3)
                f=np.clip((y-inner)/(outer-inner),0,1)
                off=7+u+(19+88*u)*(1-f)**1.55
            return np.array([x+off,sig*y,z])
        # End caps are curved in the longitudinal direction too. Roll the
        # existing top down to a receiving front wall with a real tangent.
        angles=np.linspace(0,np.pi/2,9)
        def section(u,angle=0.,end=0):
            out=[]
            for t in ts:
                p=surf(u,t);left=surf(u-.0001,t);right=surf(u+.0001,t)
                di=right-left
                dj=surf(u,min(4,t+.002))-surf(u,max(0,t-.002))
                n=norm(np.cross(di,dj))*sig
                # Unit tangent normal to the rolled x boundary on the surface.
                e=norm(np.cross(dj,n))*sig
                R=(22.0 if end>0 else 8.)*(.55+.45*(1-easing((t-2.3)/1.7)))
                if end:
                    p+=end*e*(R*(np.sin(angle)-1))-n*R*(1-np.cos(angle))
                out.append(p)
            return np.asarray(out)
        grid=np.asarray([*([section(0,a,-1) for a in angles[::-1]]),
                         *[section(u) for u in us[1:-1]],
                         *[section(1,a,1) for a in angles]])
        cs=(8+1,8+6)
        k=int(np.flatnonzero(np.isclose(ts,.28))[0])
        holes=[(i,k) for i in cs]
        patch(self,grid,s.SAGE,skip=holes)
        for i,j in holes:
            p=np.array([grid[i,j],grid[i+1,j],grid[i+1,j+1],grid[i,j+1]])
            ctr=p.mean(0);a=ctr+(p-ctr)*.78;b=ctr+(p-ctr)*.69
            a[:,2]-=.8;b[:,2]-=2.6
            for q in range(4):
                qq=(q+1)%4
                self.facet([p[q],p[qq],a[qq],a[q]],s.SAGE,[0,0,1])
                self.facet([a[q],a[qq],b[qq],b[q]],s.STEEL,[0,0,1])
            self.facet(b,s.SLATE,[0,0,1])
        # Close the inner edge below the roof. The visible side has a short
        # painted lip and a recessed graphite return that lands behind the rim.
        r=grid[:,0];inside=r.copy();inside[:,1]-=sig*1.8;inside[:,2]-=2.2
        patch(self,np.stack((r,inside),axis=1),s.SAGE)
        hem=inside.copy();hem[:,1]-=sig*1.8;hem[:,2]-=4.
        patch(self,np.stack((inside,hem),axis=1),s.GRAPHITE)
        r=grid[:,-1]
        edge=r.copy();edge[:,1]-=sig*.28;edge[:,2]-=1.8
        patch(self,np.stack((r,edge),axis=1),s.SAGE)
        inset=edge.copy();inset[:,1]-=sig*1.10;inset[:,2]-=.25
        patch(self,np.stack((edge,inset),axis=1),s.SLATE)
        seat=inset.copy();seat[:,1]-=sig*.35;seat[:,2]-=7.5
        patch(self,np.stack((inset,seat),axis=1),s.GRAPHITE)
        back=seat.copy();back[:,1]-=sig*11.;back[:,2]-=1.2
        patch(self,np.stack((seat,back),axis=1),s.GRAPHITE)
        for j,hint in [(0,[-1,0,0]),(-1,[1,0,0])]:
            self.facet([edge[j],inset[j],seat[j],back[j]],s.GRAPHITE,hint)
        for r,end in [(grid[0],-1),(grid[-1],1)]:
            foot=r.copy()
            for j,p in enumerate(r):
                hit=self.apron_tree.ray_cast(Vector((p[0],p[1],550)),Vector((0,0,-1)))[0]
                if hit is None or hit.z<167:
                    hit=self.stock_tree.ray_cast(Vector((p[0],p[1],550)),Vector((0,0,-1)))[0]
                z=hit.z-1.5 if hit is not None and hit.z>160 else p[2]-18
                foot[j,2]=min(p[2]-1.2,z);foot[j,0]-=end*1.4
            rows=np.asarray([r,.56*r+.44*foot,foot])
            ns=normals(rows,sig)*(-end)
            if np.mean(ns[:,:,0])*end<0:ns*=-1
            patch(self,rows,s.FRAME,ns=ns)
        self.lid_data=(grid,ts)
        self.info['removableCover']=dict(crownBendProfiles=10,hemBendProfiles=7,foreQuarterTurnProfiles=9,
                                        foreRollRadiusCm=22,afterRollRadiusCm=8)

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    io_spec=importlib.util.spec_from_file_location('m832',TOOLS/'K01Nozzle832/model/build.py')
    io=importlib.util.module_from_spec(io_spec);io_spec.loader.exec_module(io)
    io.HERE=HERE;io.ASSET='/Game/K01ShellMatch830'
    roofdir=TOOLS/'K01Cowl835/model'
    roofrow=json.loads((roofdir/'manifest.json').read_bytes())['parts']['part_02484']
    roofmesh=s.source.batch_models(roofdir/roofrow['fbx'],{'part_02484'})['part_02484']
    roof=s.read_surface(roofmesh,100,np.array(roofrow['pivot']))
    parts={}; checks={}
    for key,sign in [('part_02487',-1),('part_02488',1)]:
        row=baseline[key];src=BASE/row['fbx']
        assert s.digest(src)==row['sha256']
        raw=s.source.batch_models(src,{key})[key]
        mesh=s.read_surface(raw,100,np.array(row['pivot']))
        source_row=base.old[key]
        orig=s.source.batch_models(base.OLD/source_row['fbx'],{key})[key]
        surf=s.read_surface(orig,100,np.array(source_row['pivot']))
        count=len(surf.faces)-sum(source_row['featureTriangles'].values())
        stock=s.donor_bvh(roof.faces+surf.faces[:count])
        ref=Capture(sign,raw['slots']);ref.prior_top=[];ref.reading=True;ref.stock_tree=stock
        ref.permanent_deck();ref.reading=False;ref.hood()
        old_sheet_count=len(ref.sheet.faces)
        idx=len(mesh.faces)-old_sheet_count
        first=mesh.faces[idx][:,:3]
        assert np.max(np.abs(first-ref.sheet.faces[0][:,:3]))<.003,(key,idx,first)
        kept=s.Surface();kept.faces=mesh.faces[:idx];kept.slots=mesh.slots[:idx]
        quads=np.asarray(ref.prior_top).reshape((20,10,4,3))
        control=np.empty((21,11,3));control[:-1,:-1]=quads[:,:,0]
        control[-1,:-1]=quads[-1,:,1];control[:-1,-1]=quads[:,-1,3];control[-1,-1]=quads[-1,-1,2]
        f=Curved(sign,raw['slots']);f.stock_tree=stock;f.info={}
        f.apron(control);f.lid()
        kept.faces+=f.sheet.faces;kept.slots+=f.sheet.slots
        out=io.register(key,kept,row['slotAssets'],list(raw['UV']),row['sha256'],dict(
            preservedPrefixTriangles=idx,curves=f.info))
        parts[key]=out
        grid,ts=f.lid_data
        def chords(points):
            edges=np.diff(points,axis=0)
            theta=np.degrees(np.arccos(np.clip(np.sum(norm(edges[:-1])*norm(edges[1:]),axis=1),-1,1)))
            return [round(float(n),3) for n in theta]
        q=grid[-9:,:, :][:,np.flatnonzero(np.isclose(ts,.16))[0]]
        drift=np.linalg.norm(np.cross(q-q[0],q[-1]-q[0]),axis=1)/np.linalg.norm(q[-1]-q[0])
        xx,ap=f.apron_data
        a=ap[int(np.abs(xx+238).argmin())][-8:-1]
        checks[key]=dict(unchangedPrefixTriangles=idx,foreLidChordDeviationCm=round(float(drift.max()),3),
            foreLidAdjacentSegmentAnglesDeg=chords(q),endApronRollSegmentAnglesDeg=chords(a))
    (HERE/'manifest.json').write_text(json.dumps(dict(parts=parts,base='MAIN836 final geometry'),indent=2),encoding='utf8')
    (HERE/'geometry.json').write_text(json.dumps(checks,indent=2),encoding='utf8')
    print({k:(v['sha256'],v['triangles']) for k,v in parts.items()});print(checks)

if __name__=='__main__':main()

