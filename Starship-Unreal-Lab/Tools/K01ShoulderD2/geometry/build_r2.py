"""Close the inner end of both D2 cheek panels onto the adjacent stern shell."""
import sys
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build
from build_r1 import PlanarEndframe
import json
polar_point=build.Endframe.point


class ClosedEndframe(PlanarEndframe):
    def __init__(self,p,pivot,side):
        super().__init__(p,pivot,side)
        source=build.LAB/"Automation/Evidence/K01FacetedShell828/stern-r1/fbx/part_02484.fbx"
        rows={r['id']:r for r in json.loads((build.LAB/'SourceData/import-manifest.json').read_bytes())['parts']}
        shell=build.source.batch_models(source)["part_02484"]
        self.shell=self.bvh(shell,rows['part_02484']['origin'])
        self.old=self.bvh(p,pivot)

    def bvh(self,mesh,pivot):
        v=mesh['V']*[100,-100,100]+pivot
        tri=mesh['corners'][build.source.triangles(mesh)]
        return BVHTree.FromPolygons(v.tolist(),tri.tolist(),all_triangles=True)

    def up_hit(self,x,y,tree):
        p=tree.ray_cast(Vector((x,self.side*y,460.)),Vector((0,0,-1)),460.)[0]
        return np.nan if p is None else float(p[2])

    def debug(self):
        for f in [0,.04,.12,.22,.40,.6,.78,.90,1.]:
            x,y,z=self.skin(f,build.LOW);y*=self.side
            print(round(f,2), np.round([x,y,z],1),"near",[(round(y-d,1),
            round(self.up_hit(x,y-d,self.old),1),round(self.up_hit(x,y-d,self.shell),1))
              for d in [-3,0,3,8,15,22,32,44,65]])

    def bridge_row(self,f):
        # Follow the donor land's tangent initially, then fall gently onto the
        # first actual adjacent face. Cast on both the old shoulder and the
        # fitted central stern; at the rear of the nozzle the latter is the
        # ONLY geometry available to land on.
        x,y,z=self.skin(f,build.LOW);y*=self.side
        outer_facet=self.planes[0]
        slope=outer_facet[0]/outer_facet[1]
        def height(d):
            return z+slope*d-.20*(d-9.*(1.-np.exp(-d/9)))
        def floor(d):
            hits=[self.up_hit(float(x),float(y-d),t) for t in (self.old,self.shell)]
            return max([h for h in hits if np.isfinite(h)],default=-999.)
        crossing=next(d for d in np.arange(.3,119.,.65) if floor(d)>height(d)+.16)
        lo=max(0.,crossing-.65);hi=crossing
        for _ in range(10):
            mid=(lo+hi)/2
            if floor(mid)>height(mid)+.16:hi=mid
            else:lo=mid
        return float(x),float(y),float(hi),height

    def close_inner(self):
        fractions=sorted(set([0.,.012,.045,.12,.20,.30,.40,.53,.63,.70,.77,.84,.92,.975,1.,*np.linspace(0,1,29)]))
        rows=[self.bridge_row(f) for f in fractions]
        bands=np.array([0.,.05,.15,.30,.50,.70,.86,1.])
        patches=[]
        for f,(x,y,w,height) in zip(fractions,rows):
            d=w*bands
            p=np.stack(np.broadcast_arrays(x,(y-d)*self.side,height(d)),-1)
            uv=np.stack(np.broadcast_arrays(.16+.8*f,.04+.09*d/80.),-1)
            patches.append((p,uv))
        # Angle-weighted shared normals avoid stripes from the varying widths
        # at the buried inner edge. Clamp outward seam normals to precisely
        # the same normal as the existing pale crown facet.
        pts=np.array([p for p,_ in patches]);ns=np.zeros_like(pts)
        for i in range(len(rows)-1):
            for j in range(len(bands)-1):
                n=np.cross(pts[i+1,j]-pts[i,j],pts[i,j+1]-pts[i,j])
                if n[2]<0:n=-n
                ns[i:i+2,j:j+2]+=build.norm(n)
        ns=build.norm(ns)
        for i,f in enumerate(fractions):ns[i,0]=self.normal(f,build.LOW)
        for i,((p,uv),(q,st)) in enumerate(zip(patches,patches[1:])):
            for j in range(len(bands)-1):
                self.quad([p[j],q[j],q[j+1],p[j+1]],[uv[j],st[j],st[j+1],uv[j+1]],
                          2,"inner-cheek",[ns[i,j],ns[i+1,j],ns[i+1,j+1],ns[i,j+1]])
        self.inner_land_widths_cm=[(round(float(f),3),round(float(r[2]),3)) for f,r in zip(fractions,rows)]
        # Continue the *end face* around the inside quadrant of the original
        # ring, into the central panel. The added top bridge would otherwise
        # still be open when seen edge-on from the opposite shoulder.
        xx,y,width,height=rows[0]; wall=y-width
        angles=np.linspace(build.LOW,-89.5,70)
        top=[]
        for a in angles:
            sin,cos=np.sin(np.radians(a)),np.cos(np.radians(a))
            y_stop=(470.-wall)/-sin
            lo,hi=160.,y_stop
            for _ in range(18):
                r=(lo+hi)/2
                if 78.+r*cos < height(y-(470.+r*sin)):lo=r
                else:hi=r
            top.append(min(y_stop,(lo+hi)/2))
        top=np.array(top)
        st=[(xx,top,.16),(xx-.57,top-.6,.151),(xx-.70,top-1.7,.145),
            (xx-.70,np.full_like(angles,174.55),.061),(xx+.10,np.full_like(angles,173.58),.046),
            (xx+1.45,np.full_like(angles,173.30),.04)]
        for (x,r,u),(x1,s,v) in zip(st,st[1:]):
            p=polar_point(self,x,angles,r)
            q=polar_point(self,x1,angles,s)
            for j in range(len(angles)-1):
                k=j+1;vtx=np.array([p[j],p[k],q[k],q[j]])
                n=build.norm(np.cross(vtx[1]-vtx[0],vtx[3]-vtx[0]))
                if n[0]>0:n=-n
                v0=.04+(build.LOW-angles[j])*.0014;v1=.04+(build.LOW-angles[k])*.0014
                self.quad(vtx,[[u,v0],[u,v1],[v,v1],[v,v0]],2,"inner-endface",n)

    def build(self):
        super().build()
        self.close_inner()
        return self.added


if __name__=="__main__":
    if '--sample-test' in sys.argv:
        manifest=json.loads((build.OUT/'r1/geometry.json').read_bytes())['parts']['part_02479']
        key='part_02479'
        ClosedEndframe(build.source.batch_models(Path(manifest['source']))[key],manifest['componentPivotCm'],1).debug()
    else:
        build.OUT=build.OUT/'r2'
        build.Endframe=ClosedEndframe
        build.main()
