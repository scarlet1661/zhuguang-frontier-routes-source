"""Robust sheet tooling for the freighter. Profile frames take cm and can shear.
Retain the colour break at milled faces. Angles are exported, not shader bevels.
"""
from presswork import *
from rib_loft import OUT,Skin
import sys
sys.path.insert(0,str(OUT/'loftlib'))
import manifold3d as mf  # 3.5.5, local per-project wheel
M=mf.Manifold
def checked(m,name=''):
    if m.status()!=mf.Error.NoError or m.is_empty() or m.volume()<=0:
        raise RuntimeError((name,m.status(),m.num_tri(),m.volume()))
    return m
def sheet(skin):
    return checked(M(mf.Mesh64(np.ascontiguousarray(skin.p,np.float64),np.ascontiguousarray(skin.idx,np.uint64))),skin.name)
def prism(w,lo,hi):
    return M.extrude(w,hi-lo).translate((0,0,lo))
def poly(points):
    return mf.CrossSection([np.array(points,dtype='f8')],mf.FillRule.NonZero)
def inset(polyline,gap):
    return polyline.offset(-gap,mf.JoinType.Miter)
def rect(x0,y0,x1,y1,c=0):
    c=min(c,(x1-x0)*.499,(y1-y0)*.499)
    if c>0:return poly([(x0+c,y0),(x1-c,y0),(x1,y0+c),(x1,y1-c),
                      (x1-c,y1),(x0+c,y1),(x0,y1-c),(x0,y0+c)])
    return poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1)])
def disc(x,y,r,n=24):
    return mf.CrossSection.circle(r,n).translate([x,y])
def align(o,x,y,z=None):
    a=np.column_stack([x,y,z if z is not None else unit(np.cross(x,y)),o]).astype('f8')
    return lambda shape:shape.transform(a)
def band(a,b,c):return prism(a,b,c)

def shape_skin(tag,points,idx,materials,colour):
    t=np.array(idx,'i4')
    v=points.astype('f8')
    d=v[t];u=d[:,1]-d[:,0];w=d[:,2]-d[:,0]
    A=np.cross(u,w);length=norm(A)
    n=unit(A)
    ok=length[:,0]>1.e-8
    if not np.all(ok):
        raise ValueError(tag+' collapsed facets '+str(int((~ok).sum())))
    # Smooth within a rolled area only. Do not let tiny returns pull
    # the normal of the main plate around a cut.
    # A large flat must retain its true normal right out to the rolled edge.
    # Weight by corner, never a raw count of triangles at a seam.
    e=np.roll(d,-1,axis=1)-d;f=np.roll(d,1,axis=1)-d
    cornerWeights=np.arctan2(norm(np.cross(e,f)),(e*f).sum(-1,keepdims=True))
    strength=np.clip(length**.52,.00001,42.)
    weights=strength[:,None]*cornerWeights
    ng=np.zeros_like(v);scale=np.zeros((len(v),1))
    np.add.at(ng,t.ravel(),(n[:,None]*weights).reshape(-1,3))
    np.add.at(scale,t.ravel(),weights.reshape(-1,1))
    mean=unit(ng)[t]
    dcos=(mean*n[:,None]).sum(axis=-1,keepdims=True)
    smoothOK=(dcos>.958)&(norm(ng)[t]>.932*scale[t])
    nor=np.where(smoothOK,mean,n[:,None])
    return Skin(tag,np.zeros(3),v,nor[:,::-1],t,materials,colour)
class D:
    def __init__(self,name):
        self.name=name;self.table={};self.s=[]
    def die(self,m,colour):
        m=checked(m,self.name).as_original()
        self.table[m.original_id()]=colour
        return m
    def stamp(self,s):
        order=np.argsort(s.mat,kind='stable')
        keys,at=np.unique(s.mat[order],return_index=True)
        ids=np.arange(len(keys),dtype=np.uint32)+M.reserve_ids(len(keys))
        for k,c in zip(ids,keys):self.table[int(k)]=s.slots[c]
        runs=np.r_[at,len(s.idx)].astype('u8')*3
        return checked(M(mf.Mesh64(np.ascontiguousarray(s.p,'f8'),
                 np.ascontiguousarray(s.idx[order],'u8'),run_index=runs,run_original_id=ids)),self.name)
    def land(self,m,colour=None):
        self.s.append(self.die(m,colour) if colour else checked(m,self.name))
    def result(self):
        vv=[];tt=[];offset=0;cc=[];slots=list(dict.fromkeys(self.table.values()))
        for q in self.s:
            p=q.simplify(.00005).to_mesh64()
            vv.append(p.vert_properties[:,:3]);tt.append(p.tri_verts.astype('i4')+offset)
            offset+=len(vv[-1])
            for a,b,c in zip(p.run_index,p.run_index[1:],p.run_original_id):cc.extend([slots.index(self.table[c])]*((b-a)//3))
        return shape_skin(self.name,np.vstack(vv),np.vstack(tt),np.array(cc),slots)
def mirror(s,lookup='_L'):
    from dataclasses import replace
    return replace(s,name=s.name+lookup,p=s.p*[1,-1,1],n=s.n[:,::-1,:]*[1,-1,1],idx=s.idx[:,::-1])
def mate(s):return [s,mirror(s)]
