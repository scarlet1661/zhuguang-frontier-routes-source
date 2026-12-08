"""Build the D2 shoulder-end skins around the installed engine flange, in vessel cm."""
from pathlib import Path
import hashlib
import json
import sys

import bpy
import numpy as np

OUT = Path(__file__).resolve().parent
LAB = OUT.parents[2]
sys.path.insert(0, str(LAB / "Tools/Exterior748"))
from model import Surface, read_surface, export_surface, source

# The design review utility uses Pillow only for its image sheets.  The actual
# section reconstruction below is geometry-only, and is evaluated from triangles.
CHEEK = "K01_D2_Cheek"
LINER = "K01_D2_Liner"
LOW, HIGH = -32., 74.
SPLITS = (-13.5, 23.25)
LATCH_F, LATCH_A = .225, 52.
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def norm(vec):return vec / np.maximum(np.linalg.norm(vec,axis=-1,keepdims=True),1.e-12)
def smooth(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)


class Endframe:
    def __init__(self, data, pivot, side):
        self.side = side
        triangles = (data['V']*[100,-100,100]+pivot)[data['corners'][source.triangles(data)]]
        triangles[:,:,1] = triangles[:,:,1]*side-470
        triangles[:,:,2] -= 78
        self.angles=np.arange(LOW-1,HIGH+1,.20)
        self.stations=np.arange(-1103.,-1033.,.5)
        dirs=np.array([np.sin(np.radians(self.angles)),np.cos(np.radians(self.angles))]).T
        sections=[]
        for x in self.stations:
            pairs=[]
            for tri in triangles[(triangles[:,:,0].min(axis=1)<=x) & (triangles[:,:,0].max(axis=1)>x)]:
                cut=[]
                for a,b in zip(tri,np.roll(tri,-1,axis=0)):
                    if (a[0]<=x) != (b[0]<=x):
                        cut.append((a+(b-a)*(x-a[0])/(b[0]-a[0]))[1:])
                if len(cut)==2:pairs.append(cut)
            origin,end=np.asarray(pairs).transpose(1,0,2)
            edge=end-origin
            det = dirs[:,0,None]*edge[:,1]-dirs[:,1,None]*edge[:,0]
            det[np.abs(det)<1.e-9]=np.nan
            radius=(origin[:,0]*edge[:,1]-origin[:,1]*edge[:,0])/det
            along=(origin[:,0]*dirs[:,1,None]-origin[:,1]*dirs[:,0,None])/det
            hit=np.where((along>=-1.e-6)&(along<=1.000001)&(radius>100),radius,-1.).max(axis=1)
            assert (hit>0).all()
            sections.append(hit)
        self.sections=np.array(sections)
        self.added=Surface()
        self.tags=[]

    def old_radius(self,x,angle):
        u=np.clip((x-self.stations[0])/.5,0,len(self.stations)-1.001)
        v=np.clip((angle-self.angles[0])/.2,0,len(self.angles)-1.001)
        i,j=u.astype(int),v.astype(int)
        a,b=u-i,v-j
        s=self.sections
        return (1-a)*((1-b)*s[i,j]+b*s[i,j+1])+a*((1-b)*s[i+1,j]+b*s[i+1,j+1])

    def bounds(self,angle):
        # Return smoothly onto the shoulder at both ends; the heel gets longer
        # over the original steep facet but ends before the maintenance hatch.
        edge=-1114.+5*smooth((abs(angle-18)-40)/13)
        heel=-1042.+3.5*np.cos(np.radians(angle*1.4))
        return edge,heel

    def octagon(self,ang):
        # Three real planar lands on the visible upper half, with a small
        # industrial edge break across each change of normal.
        a=np.radians(ang)
        return np.minimum(np.minimum(191./np.cos(a),187./np.cos(a-np.radians(45))),169./np.maximum(np.sin(a),.01))

    def point(self,x,a,r):
        t=np.radians(a)
        x,a,r=np.broadcast_arrays(x,a,r)
        return np.stack((x,(470+r*np.sin(t))*self.side,78+r*np.cos(t)),axis=-1)

    def outside(self,f,angle):
        edge,heel=self.bounds(angle)
        x=edge+(heel-edge)*f
        old=self.old_radius(x,angle)
        tip=self.octagon(angle)
        # The forward lip starts on octagonal planes. The heel lands on the
        # real installed metal and its last 16 cm follows the same normal.
        mid=self.old_radius(edge+(heel-edge)*.62, angle)
        straight=tip+(mid+2.0-tip)*np.clip(f/.62,0,1)
        blend=smooth((f-.15)/.50)
        outer=(1-blend)*straight+blend*(old+1.50)
        outer=np.maximum(outer,old+.82+1.10*(1-f))
        allowance=1.45*smooth((f-.75)/.25)
        return x,outer-allowance

    def cheek_uv(self,f,a):
        return np.stack(np.broadcast_arrays(.16+.80*f,.04+.92*(a-LOW)/(HIGH-LOW)),axis=-1)

    def ring_uv(self,x,a):
        return np.stack(np.broadcast_arrays(.015+.97*(a-LOW)/(HIGH-LOW),np.clip((x+1120)/13,.035,.965)),axis=-1)

    def quad(self,pts,uv,slot,tag,normal):
        # Preserve a separate corner normal on a fold. Light-facing normals
        # are derived from the *oriented* surface, never from camera direction.
        pts=np.asarray(pts)
        n=np.asarray(normal)
        if n.ndim==1:n=np.tile(n,(len(pts),1))
        before=len(self.added.faces)
        self.added.add(np.column_stack([pts,n,uv,uv]),slot)
        self.tags.extend([tag]*(len(self.added.faces)-before))

    def skin(self,f,a,offset=0):
        x,r=self.outside(f,a)
        return self.point(x,a,r+offset)

    def normal(self,f,a):
        a=np.asarray(a)
        p=self.skin(f,a)
        v=np.cross(self.skin(f+.002,a)-p,self.skin(f,a+.04)-p)
        v=norm(v)*self.side
        rad=norm(p-np.stack(np.broadcast_arrays(p[...,0],470.*self.side,78.),axis=-1))
        return v*np.where((v*rad).sum(axis=-1)>=0,1,-1)[...,None]

    def skin_patch(self,a0,a1):
        edge_trim=.12
        # Rectangular UV cuts around the oblong folded latch are triangulated
        # in (fore/aft, angle) space and mapped to the curved cheek below.
        af=LATCH_F; aa=LATCH_A
        f0,f1=af-.103,af+.103
        b0,b1=aa-2.75,aa+2.75
        holes=a0<aa<a1
        angles=sorted(set([a0,a1,*np.arange(a0+2,a1,2.0),*[v for v in (-22,0,19,22.5,41,45,62,67.5,*getattr(self,"extra_angles",())) if a0<v<a1],*([b0,b1] if holes else [])]))
        fs=sorted(set([0,.012,.045,.12,.20,.30,.40,.53,.63,.70,.77,.84,.92,.975,1,*([f0,f1] if holes else [])]))
        A=np.array(angles)
        for h,k in zip(fs,fs[1:]):
            Ah=np.full_like(A,h)
            Ak=np.full_like(A,k)
            ph,pk=self.skin(Ah,A),self.skin(Ak,A)
            nh,nk=self.normal(Ah,A),self.normal(Ak,A)
            for i,(a,b) in enumerate(zip(A,A[1:])):
                if holes and h>=f0 and k<=f1 and a>=b0 and b<=b1:continue
                points=[ph[i],ph[i+1],pk[i+1],pk[i]]
                normals=[nh[i],nh[i+1],nk[i+1],nk[i]]
                self.quad(points,self.cheek_uv(np.array([h,h,k,k]),np.array([a,b,b,a])),2,"paint",normals)
        edge,heel=self.bounds(A)
        outer=self.outside(np.zeros_like(A),A)[1]
        stations=[(edge,outer,.16),(edge-.57,outer-.6,.151),(edge-.7,outer-1.7,.145),
                  (edge-.7,np.full_like(A,174.55),.061),(edge+.10,np.full_like(A,173.58),.046),
                  (edge+1.45,np.full_like(A,173.30),.04)]
        for (x,r,u),(y,s,v) in zip(stations,stations[1:]):
            p,q=self.point(x,A,r),self.point(y,A,s)
            for i,(a,b) in enumerate(zip(A,A[1:])):
                points=[p[i],p[i+1],q[i+1],q[i]]
                out=norm(np.cross(points[1]-points[0],points[3]-points[0]))
                if out[0]>0:out=-out
                vv=.04+.92*(np.array([a,b,b,a])-LOW)/(HIGH-LOW)
                self.quad(points,np.column_stack(([u,u,v,v],vv)),2,"edge",out)
        for aa,sign in [(a0,-1),(a1,1)]:
            angle=np.radians(aa)
            enddir=sign*np.array([0,self.side*np.cos(angle),-np.sin(angle)])
            for f,g in zip(fs,fs[1:]):
                # The cut edge turns into its bed: layer reads as thickness
                # at the gaps but converges flush at the shoulder.
                oa=1.40*(1-smooth((f-.74)/.26))+.10
                ob=1.40*(1-smooth((g-.74)/.26))+.10
                q=[self.skin(f,aa),self.skin(g,aa),self.skin(g,aa,-ob),self.skin(f,aa,-oa)]
                self.quad(q,self.cheek_uv(np.array([f,g,g,f]),np.array([aa]*4)),2,"return",enddir)
        if holes:self.latch(f0,f1,b0,b1)

    def latch(self,f0,f1,b0,b1):
        # Rounded continuous pocket and flush thumb paddle with a seat and
        # bottom. The radius never crosses the retained under-skin here.
        q=[];outer=[]
        for i in range(32):
            s,t=np.cos(i*np.pi/16),np.sin(i*np.pi/16)
            sq=max(abs(s),abs(t))
            outer.append([LATCH_F+(f1-f0)*s/sq/2,LATCH_A+(b1-b0)*t/sq/2])
            q.append([np.sign(s)*abs(s)**.56,np.sign(t)*abs(t)**.56])
        outer=np.array(outer);q=np.array(q)
        count=len(q)
        def ring(w,h,z):
            f=LATCH_F+w*q[:,0];a=LATCH_A+h*q[:,1]
            return self.skin(f,a,z),f,a
        rings=[(self.skin(outer[:,0],outer[:,1]),outer[:,0],outer[:,1],2),
               (*ring(.083,2.13,0),2),(*ring(.079,1.89,-.38),3),
               (*ring(.068,1.58,-1.46),3),(*ring(.051,.77,-1.46),3),
               (*ring(.049,.71,-.48),3),(*ring(.047,.62,-.33),3)]
        for (p,f,a,sl),(v,g,b,_) in zip(rings,rings[1:]):
            for i in range(count):
                j=(i+1)%count
                vtx=np.array([p[i],p[j],v[j],v[i]])
                uv=self.cheek_uv(np.array([f[i],f[j],g[j],g[i]]),np.array([a[i],a[j],b[j],b[i]]))
                if sl==3:uv=.20+(uv-uv[0])*.6
                n=norm(np.cross(vtx[1]-vtx[0],vtx[3]-vtx[0]))
                if n@self.normal(LATCH_F,LATCH_A)<0:n=-n
                self.quad(vtx,uv,sl,"latch",n)
        v,f,a,_=rings[-1]
        center=self.skin(LATCH_F,LATCH_A,-.33)
        for i in range(count):
            j=(i+1)%count
            self.quad([center,v[i],v[j]],np.array([[.80,.5],[.80+q[i,0]*.09,.5+q[i,1]*.12],[.80+q[j,0]*.09,.5+q[j,1]*.12]]),3,"latch-paddle",self.normal(LATCH_F,LATCH_A))

    def liner(self):
        a=np.linspace(LOW,HIGH,110)
        edge,_=self.bounds(a)
        # Narrow recessed backing and a turned bore lip, just outside the
        # unchanged installed collar. A circumferential finish follows it.
        rows=[(edge+1.9,173.20),(edge-1.65,173.14),(edge-2.10,173.04),
              (edge-2.46,172.69),(edge-2.46,172.17),(edge-2.1,172.00)]
        for (x,r),(y,s) in zip(rows,rows[1:]):
            p,q=self.point(x,a,r),self.point(y,a,s)
            for i in range(len(a)-1):
                j=i+1
                pts=np.array([p[i],p[j],q[j],q[i]])
                n=norm(np.cross(pts[1]-pts[0],pts[3]-pts[0]))
                rad=norm(np.mean(pts,axis=0)-[np.mean(pts[:,0]),470*self.side,78])
                if n@(rad-np.array([.7,0,0]))<0:n=-n
                self.quad(pts,self.ring_uv(np.array([x[i],x[j],y[j],y[i]]),np.array([a[i],a[j],a[j],a[i]])),3,"liner",n)

    def build(self):
        self.liner()
        edges=[LOW,*SPLITS,HIGH]
        for i,(a,b) in enumerate(zip(edges,edges[1:])):
            self.skin_patch(a+(.11 if i else 0),b-(.11 if i<2 else 0))
        return self.added


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fbxs=OUT/"fbx";fbxs.mkdir(parents=True,exist_ok=True)
    rows={p["id"]:p for p in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}
    base=LAB.parent/"Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1"
    check={};tr=[];ns=[];uv=[];mats=[];owners=[];tags=[]
    for key,sign in (("part_02478",-1),("part_02479",1)):
        section="candidate-port-section-p0" if sign<0 else "candidate-starboard-section-p0"
        src=base/section/"fbx"/(key+".fbx")
        p=source.batch_models(src,{key})[key]
        origin=np.array(rows[key]["origin"])
        obj=Endframe(p,origin,sign)
        mesh=read_surface(p,100,origin)
        before=np.array(mesh.faces)
        add=obj.build();faces=np.array(add.faces)
        mesh.faces+=add.faces; mesh.slots+=add.slots
        slotnames=p["slots"]+[CHEEK,LINER]
        dest=fbxs/(key+".fbx")
        report=export_surface(key,mesh,origin,slotnames,list(p["UV"]),dest)
        out=source.batch_models(dest,{key})[key]
        back=read_surface(out,100,origin)
        assert out["slots"]==slotnames and list(out["UV"])==list(p["UV"])
        assert len(mesh.faces)==len(back.faces)
        recovered=np.array(back.faces)
        error=np.max(np.abs(recovered[:len(before),:,:3]-before[:,:,:3]))
        uv_err=np.max(np.abs(recovered[:len(before),:,6:]-before[:,:,6:]))
        assert error<.002 and uv_err<.00002
        assert np.isfinite(faces).all()
        assert (faces[:,:,6:8]>=0).all() and (faces[:,:,6:8]<=1).all()
        report.update(source=str(src),sourceSha=sha(src),sourceTriangles=len(before),addedTriangles=len(faces),
                      stockMaxPositionErrorCm=float(error),stockMaxUVError=float(uv_err),componentPivotCm=origin.tolist(),
                      stockMaterialSlots=p["slots"],UVLayers=list(out["UV"]))
        check[key]=report
        tr.extend(faces[:,:,:3]);ns.extend(faces[:,:,3:6]);uv.extend(faces[:,:,6:8])
        mats.extend([slotnames[i] for i in add.slots]);owners.extend([int(key[-4:])]*len(faces));tags.extend(obj.tags)
    np.savez_compressed(OUT/"new-only.npz",triangles=np.array(tr),normals=np.array(ns),uv0=np.array(uv),
                        materials=np.array(mats),owners=np.array(owners),groups=np.array(tags))
    (OUT/"geometry.json").write_text(json.dumps(dict(parts=check,
        geometry="Mirrored, flush octagonal three-piece cap, locally pressed latch and continuous metal bore liner. Original visual and its UVs retained underneath.",
        materialUV=dict(paint=dict(apertureU=.04,frontFoldU=.16,heelU=.96,catchUV=[.16+.8*LATCH_F,.04+.92*(LATCH_A-LOW)/(HIGH-LOW)],
                                   splitV=[.04+.92*(a-LOW)/(HIGH-LOW) for a in SPLITS]),liner="U circumferential, V axial"),
        collision="Visual only. Keep installed collision/query owner.",nativeVerified=False),indent=2),encoding="utf-8")
    print("D2 EXPORTED",[(k,v["triangles"],v["addedTriangles"]) for k,v in check.items()])


if __name__=="__main__":main()
