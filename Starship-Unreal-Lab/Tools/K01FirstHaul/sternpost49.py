"""ZG-K01-FIRSTHAUL-STERNPOST-49. Aft side-shell close-out, hull cm.

    skins = shoes(base)        # base = cladding.foundation()

Returns four new rib_loft.Skin (pivot 0): SternPost_R, SternSill_R, SternPost_L,
SternSill_L. Nothing in `base` is changed and no file is read.

What the source has (README has the numbers): the aft side shell part_02479 /
part_02478 is a single sheet. Its aft edge simply stops about x -1066 with a 4 cm
hook, 14 cm outboard of the engine barrel at the waist and 60-70 cm at top and
bottom, so from astern one looks past a free sheet edge into the bay. Its lower
lip at z -40 is open to the barrel in the same way from below. Those two openings
are what makes the sheet read as a hanging flap.

Each side gets
  SternPost  a pressed spandrel frame set back inside the sheet edge: upper and
             lower gusset with forward-turned flanges, a cast waist node where
             the sheet is closest to the barrel, a seal on the barrel line and a
             heel plate down the chamfered lower edge.
  SternSill  a flanged pan from the lower lip to the barrel line, between the
             original foot pod and the forward barrel ring.
Every landing is measured on that side's own sheet, so the two sides differ where
the originals do.
"""
import numpy as np
from rib_loft import Skin

BARREL=(470.,78.,146.)   # engine barrel axis y, z and outer radius (still(): part_02511/02512)
RING_AFT=-968.           # aft face of the forward barrel ring (still(): part_02485/02486)
HAUNCH_LOW=208.4         # underside of the white Haunch cover above the frame face (fixed(): Haunch)
SEAL=1.6                 # frame edge to barrel skin; the seal fills 0.3..1.6
FIT=.4                   # frame edge to the inside of the sheet
SETBACK=2.5              # frame face forward of the sheet's aft edge
PLATE=.8                 # pressed plate thickness
TOP=196.                 # post top: 2 cm under the hull frame of part_02484 that carries the Haunch
WAIST=(72.,84.)          # cast node height range, the barrel axis is at 78
FOOT=1.                  # lower gusset bottom, where the sheet edge starts to chamfer
HEEL=-18.                # heel plate bottom, above the original foot pod flange
SILL_Z=-38.4             # underside of the sill pan, inside the lip (lip is z -40..-38)

def _cut(tri,ax,a):
    d=tri[:,:,ax]-a
    out=[]
    for i,j in ((0,1),(1,2),(2,0)):
        m=d[:,i]*d[:,j]<0
        k=d[m,i]/(d[m,i]-d[m,j])
        out.append(tri[m,i]+k[:,None]*(tri[m,j]-tri[m,i]))
    return np.concatenate(out)

def _barrel(z,gap=0.):
    y,zc,r=BARREL
    return y+np.sqrt(np.maximum((r+gap)**2-(np.asarray(z,float)-zc)**2,0.))

def survey(base,side):
    """Landings for one side, measured on base and returned in starboard-handed
    coordinates (y > 0). side = +1 starboard, -1 port."""
    k=np.array([1.,side,1.])
    name='part_02479' if side>0 else 'part_02478'
    sheet=next(s for s in base if s.name==name).xyz*k
    hull=next(s for s in base if s.name=='part_02484').xyz*k
    tri=np.concatenate([sheet,hull])
    shell=tri[(tri[:,:,1].min(1)>596)&(tri[:,:,0].max(1)<-850)&(tri[:,:,0].min(1)>-1150)&(tri[:,:,2].max(1)<262)]
    # Aft edge of the sheet by height.
    # Sample off the round numbers: a cut through mesh vertices returns nothing.
    zs=[];edge=[]
    for z in np.arange(HEEL-2,141.,3.)+.37:
        c=_cut(shell,2,z)
        c=c[(c[:,0]<-1030)&(c[:,1]>600)]
        if len(c):zs.append(z);edge.append(c[c[:,0].argmin()])
    zs=np.array(zs);edge=np.array(edge)
    plane=float(edge[zs>=FOOT+1][:,0].max()+SETBACK)       # frame face
    # Inside of the sheet on the frame face.
    c=np.concatenate([_cut(shell,0,plane+d) for d in (-.9,.4,1.7,3.,4.5)])
    c=c[c[:,1]>600]
    zi=np.arange(FOOT,TOP+.1,3.)
    zi=np.array([z for z in zi if (np.abs(c[:,2]-z)<4).any()])
    inner=np.array([c[np.abs(c[:,2]-z)<4][:,1].min() for z in zi])
    # The edge carries a return hook low down. Take the most inboard surface within
    # 9 cm of each height, so the frame steps inside the hook instead of cutting it.
    inner=np.array([inner[np.abs(zi-z)<=9.].min() for z in zi])
    # Original foot pod (closed graphite body under the barrel).
    pod=hull[(hull[:,:,0].min(1)>-1115)&(hull[:,:,0].max(1)<-1030)&(hull[:,:,1].min(1)>540)&(hull[:,:,1].max(1)<630)&(hull[:,:,2].max(1)<2)]
    v=pod.reshape(-1,3)
    high=v[(v[:,2]>HEEL-4)&(v[:,1]<590)]          # pod body; its outboard wing is measured below
    wing=v[v[:,1]>=590]
    # Lower lip: inner edge of the flange at z -38.
    lx=[];lip=[]
    for x in np.arange(-1040.,RING_AFT+1,6.)+.37:
        c=_cut(shell,0,x)
        c=c[(c[:,2]<-36)&(c[:,1]>596)]
        if len(c):lx.append(x);lip.append(c[:,1].min())
    lx=np.array(lx)
    return dict(side=side,plane=plane,edge_z=zs,edge=edge,inner_z=zi,inner=inner,
        pod_front=float(v[:,0].max()),pod_out=float(high[:,1].max()),wing_top=float(wing[:,2].max()),wing_aft=float(wing[:,0].min()),pod_top=float(v[:,2].max()),
        lip_x=lx,lip=np.array(lip),sheet_low=float(sheet[sheet[:,:,1].min(1)>596][:,:,2].min()))

class _Mesh:
    def __init__(self):
        self.tri=[];self.slot=[]
    def cell(self,c,slot,ends=(True,True)):
        """Hexahedron from 8 corners c[u][v][w]; ends = keep the u = 0 / u = 1 faces."""
        c=np.asarray(c,float).reshape(2,2,2,3)
        mid=c.reshape(-1,3).mean(0)
        faces=[(c[0,0,0],c[0,1,0],c[0,1,1],c[0,0,1]),(c[1,0,0],c[1,1,0],c[1,1,1],c[1,0,1]),
               (c[0,0,0],c[1,0,0],c[1,0,1],c[0,0,1]),(c[0,1,0],c[1,1,0],c[1,1,1],c[0,1,1]),
               (c[0,0,0],c[1,0,0],c[1,1,0],c[0,1,0]),(c[0,0,1],c[1,0,1],c[1,1,1],c[0,1,1])]
        for j,q in enumerate(faces):
            if j==0 and not ends[0] or j==1 and not ends[1]:continue
            for t in ((q[0],q[1],q[2]),(q[0],q[2],q[3])):
                t=np.array(t)
                n=np.cross(t[1]-t[0],t[2]-t[0])
                if n@n<1e-14:continue
                if n@(t.mean(0)-mid)<0:t=t[::-1]
                self.tri.append(t);self.slot.append(slot)
    def strip(self,A,B,T,slot):
        """Closed plate between polylines A and B, thickness vector(s) T."""
        A=np.asarray(A,float);B=np.asarray(B,float)
        T=np.broadcast_to(np.asarray(T,float),A.shape)
        for i in range(len(A)-1):
            self.cell([[[A[i],A[i]+T[i]],[B[i],B[i]+T[i]]],[[A[i+1],A[i+1]+T[i+1]],[B[i+1],B[i+1]+T[i+1]]]],
                      slot,(i==0,i==len(A)-2))
    def box(self,lo,hi,slot):
        (x0,y0,z0),(x1,y1,z1)=lo,hi
        self.cell([[[(x0,y0,z0),(x0,y0,z1)],[(x0,y1,z0),(x0,y1,z1)]],[[(x1,y0,z0),(x1,y0,z1)],[(x1,y1,z0),(x1,y1,z1)]]],slot)
    def skin(self,name,side):
        t=np.array(self.tri)
        if side<0:t=(t*[1.,-1.,1.])[:,::-1]
        n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        n/=np.linalg.norm(n,axis=1,keepdims=True)
        slots=sorted(set(self.slot))
        return Skin(name,np.zeros(3),t.reshape(-1,3).copy(),np.repeat(n[:,None],3,1),
                    np.arange(len(t)*3).reshape(-1,3),np.array([slots.index(s) for s in self.slot]),slots)

def _post(m):
    g=_Mesh();x=m['plane']
    yin=lambda z:np.interp(z,m['inner_z'],m['inner'])-FIT
    fwd=np.array([PLATE,0,0.])
    for lo,hi in ((FOOT,WAIST[0]),(WAIST[1],TOP)):
        z=np.linspace(lo,hi,int((hi-lo)/4)+2)
        out=np.c_[np.full_like(z,x),yin(z),z]
        arc=np.c_[np.full_like(z,x),_barrel(z,SEAL),z]
        g.strip(out,arc,fwd,'jade')                                    # gusset web, hull paint
        g.strip(out+fwd,out+[4.2,0,0],[0,-PLATE,0],'toolSteel')        # flange riveted to the sheet
        rad=np.c_[0*z,arc[:,1]-BARREL[0],z-BARREL[1]];rad/=np.linalg.norm(rad,axis=1,keepdims=True)
        g.strip(arc+fwd,arc+[3.2,0,0],rad*PLATE,'toolCast')            # stiffening flange on the barrel line
        skin=np.c_[np.full_like(z,x-.5),_barrel(z,.3),z]
        g.strip(skin,skin+[1.8,0,0],rad*(SEAL-.3),'toolGrip')          # wiper seal, barrel stays free to pull aft
    z0,z1=WAIST                                                         # waist node: sheet edge tied to barrel band
    yn=float(min(yin(z0),yin(78.),yin(z1)))
    g.box((x-.6,float(_barrel(78.,SEAL)),z0),(x+4.2,yn,z1),'toolCast')
    g.box((x-1.,yn-3.4,z0+2.2),(x-.6,yn-1.2,z1-2.2),'toolBand')   # split-line clamp bar
    # Heel plate down the chamfered lower edge, between sheet and the original foot pod.
    e=lambda z:np.array([np.interp(z,m['edge_z'],m['edge'][:,i]) for i in range(3)])
    zz=np.linspace(FOOT,HEEL,5)
    out=[];inn=[]
    for z in zz:
        p=e(z)
        px=max(x,p[0]+SETBACK)
        out.append((px,(yin(FOOT) if z>=FOOT else min(yin(FOOT),p[1]-FIT-3.6)),z))
        inn.append((px,max(float(_barrel(z,SEAL)),m['pod_out']+1.5),z))
    out=np.array(out);inn=np.array(inn)
    d=out[-1]-out[0];nrm=np.cross([0,1.,0],d);nrm/=np.linalg.norm(nrm)
    if nrm[0]<0:nrm=-nrm
    g.strip(out,inn,nrm*PLATE,'toolCast')
    g.strip(out+nrm*PLATE,out+nrm*3.4,[0,-PLATE,0],'toolSteel')
    return g

def _sill(m):
    g=_Mesh()
    xa=m['pod_front']+.8;xf=RING_AFT-.8
    x=np.linspace(xa,xf,9)
    out=np.c_[x,np.interp(x,m['lip_x'],m['lip'])-FIT,np.full_like(x,SILL_Z)]
    yb=float(_barrel(SILL_Z+PLATE,SEAL))
    inn=np.c_[x,np.full_like(x,yb),np.full_like(x,SILL_Z)]
    up=np.array([0,0,PLATE])
    g.strip(out,inn,up,'toolBand')                                      # pan
    g.strip(out+up,out+[0,0,3.6],[0,-PLATE,0],'toolLip')                # upturned flange inside the lip
    top=np.c_[x,np.full_like(x,float(_barrel(SILL_Z+3.,SEAL))),np.full_like(x,SILL_Z+3.)]
    g.strip(inn+up,top,[0,PLATE,0],'toolLip')                           # upturned flange, leaning with the barrel
    s0=np.c_[x,np.full_like(x,float(_barrel(SILL_Z-.2,.3))),np.full_like(x,SILL_Z-.2)]
    s1=np.c_[x,np.full_like(x,float(_barrel(SILL_Z+1.4,.3))),np.full_like(x,SILL_Z+1.4)]
    g.strip(s0,s1,[0,SEAL-.3,0],'toolGrip')                             # seal
    for f in (1/3,2/3):                                                 # pressed cross swages, 55 cm span
        xs=xa+(xf-xa)*f
        yo=float(np.interp(xs,m['lip_x'],m['lip']))-FIT-3.
        g.box((xs-1.6,yb+3.,SILL_Z-.7),(xs+1.6,yo,SILL_Z),'toolBand')
    return g

def shoes(base):
    out=[]
    for side,tag in ((1,'R'),(-1,'L')):
        m=survey(base,side)
        out.append(_post(m).skin('SternPost_'+tag,side))
        out.append(_sill(m).skin('SternSill_'+tag,side))
    return out
