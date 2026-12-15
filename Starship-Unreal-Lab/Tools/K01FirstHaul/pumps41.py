"""ZG-K01-FIRSTHAUL-PUMPS-41 · side equipment of the two power shoulders of K-01.

    from pumps41 import pumps, retained
    new = pumps()                 # list[rib_loft.Skin], pivot 0, ship centimetres
    keep = retained(old_skin)     # bool per triangle of an old skin, True = keep

Replaces pumps40 completely; do not load both. Needs press_die and forming from
Tools/K01FirstHaul (manifold booleans), nothing from the earlier ticket.

Wall coordinates, each side (measured on the flush K01_SageFrame skin):
    N = (0.35183, +-0.93606, 0) outward, N.p = 304.1 on the skin
    T = (0.93606, -+0.35183, 0) along the wall toward the bow
    t along T, z up, d = N.p - 304.1 (0 on the skin, negative into the hull).
Every new part is built in (t, z, d) and stays at d <= 0.

retained() takes away, by slot and position:
  part_02488  the six detached K01_SageFrame sheets of the old pump cover
              (whole mesh islands lying inside t -1072..-583, z 18..192.5,
              d -24..-5) and its seven painted bolts (K01_CastSlate and
              K01_Plenum islands in the same box, d -10.6..-6, more than
              62 cm from the pump centre);
  part_02488 and part_02487  the flat door leaf at d -2 inside the door
              octagon with its four painted bolts and the bar handle.
The hull, the opening frames, the dark backing, the perimeter gasket, the
pump end, its ring, the lock bar and both pivots are not touched.

Starboard pump bay (old sheet outline OLD, backing at d -21.4)
  One pressed surface, cut into five shields:
    plateau d -5.6; edge land d -9.4 with 35 degree returns, the land growing
    toward the bow so the raised field narrows there; aft of t -1004 the
    whole sheet rolls inward 10 degrees with the hull (d -17.7 at the aft
    edge); round the pump a twelve-sided funnel drops to a floor at d -10.6.
  Flange   jade   5.5 cm return round the outer edge of the cover, part of the
                  shields.
  Shield   jade   F forward of a twelve-sided arc 150 cm from the pump centre,
                  Q1..Q4 between rays at 30, 90 and 150 degrees. The rays are
                  fold lines of the funnel. 1.4 thick, 1.6 apart.
  Seal     rim    Dark strip under every seam, 1.5 below the sheet face.
  Carrier  web    Hat stringer under every seal down to the backing, and a
                  post under every fastener.
  Quarter  rail   Captive quarter-turns let into the sheet (forming.quarter).
  Seat     rim    Cast seal seat r 58.6..66.2 standing 7 cm out of the funnel
                  floor, in three segments. The joints at 30 and 150 degrees
                  have paired lugs and a cross bolt; the third is behind the
                  lower frame.
  Band     bronze Rolled warm-metal band r 55.5..58.3 between the old steel
                  ring and the seat.
  Keeper   rim    Catch block on the seat at -19 degrees, notched for the
                  ochre end of the old lock bar.
  Order of work: free the lock bar, undo the two cross bolts, lift the seat
  segments, then each shield after its quarter-turns.
Port boiler bay (louvres, pipe, box, sill kept as they are)
  SillRail, Header rail  Carry the lower and upper pivots of the four blades.
  Pivot rim, pin rail    Bearing block at each end of each leading edge.
  Link rail              Push rod with a clevis per blade, anchored forward.
  Liner rim, strip rail  Three insulation pads on the back wall, two strips.
  Tray rail              Drip tray under the sill face, running into the box.
  Saddle rail            Strap with bolted ears on each pipe leg, stand-offs
                         to the back wall.
Both doors (octagon a..a+115.38 by z 41.3..180.8; a -506.16 / -531.80)
  Leaf   jade  New leaf, face d -1.9, pressed centre panel 0.6 deep.
  Paddle       Two-depth finger well with latch bar on the aft edge, where
               the old bar handle stood proud of the skin (forming.paddle).
  Hinge        Two hinges let into pockets on the forward edge.
Slots: jade web rail rim bronze, plus well and deep from the forming cuts.
"""
from __future__ import annotations
import math,os,sys
from pathlib import Path

def _tools():
    here=Path(__file__).resolve()
    for item in [os.environ.get('K01_TOOLS')]+[str(p/'Starship-Unreal-Lab/Tools/K01FirstHaul') for p in here.parents]+[str(here.parent)]:
        if item and (Path(item)/'press_die.py').exists():
            if item not in sys.path:sys.path.insert(0,item)
            return
    raise RuntimeError('set K01_TOOLS to Starship-Unreal-Lab/Tools/K01FirstHaul')
try:
    import press_die
except ImportError:
    _tools()
from press_die import np,mf,M,D,prism,poly,inset,rect,disc,align,tri_skin
from forming import cutcorner,spun,quarter,paddle

OFF=304.1
def frame(side):
    """Outward normal and along-wall axis of the shoulder wall; side +1 starboard."""
    return np.array([.35183,.93606*side,0.]),np.array([.93606,-.35183*side,0.])
def wall(points,side):
    """(t, z, d) of ship points on the given side."""
    n,t=frame(side);p=np.asarray(points,'f8')
    return np.stack([p@t,p[...,2],p@n-OFF],-1)

PUMP=(-957.2,67.1)
OLD=[(-1071.2,30.2),(-1060.1,19.),(-612.,20.5),(-584.1,37.3),(-584.1,157.3),(-602.,182.4),
     (-625.2,184.6),(-990.,191.5),(-998.6,191.2),(-1071.2,119.8)]
BOX=dict(t=(-1072.,-583.),z=(18.,192.5),d=(-24.,-5.))
DOOR={1:-506.16,-1:-531.8}
def octagon(a):
    b=a+115.38
    return [(a,52.33),(a+9.7,41.29),(b-9.7,41.99),(b,53.39),(b,169.79),(b-9.7,180.82),(a+9.7,177.84),(a,166.43)]

# ---------------------------------------------------------------- old faces
def _inside(poly_,u,v,grow=0.):
    p=np.asarray(poly_,'f8');c=p.mean(0);hit=np.ones(np.shape(u),bool)
    for a,b in zip(p,np.roll(p,-1,0)):
        n=np.array([b[1]-a[1],a[0]-b[0]]);n/=np.linalg.norm(n)
        if n@(c-a)>0:n=-n
        hit&=(u-a[0])*n[0]+(v-a[1])*n[1]<=grow
    return hit
def _islands(tri,pick):
    """Label triangles picked by the mask into islands joined at shared corners."""
    idx=np.where(pick)[0];par=list(range(len(idx)));seen={}
    def find(a):
        while par[a]!=a:par[a]=par[par[a]];a=par[a]
        return a
    for i,j in enumerate(idx):
        for v in np.round(tri[j],2):
            k=tuple(v);q=seen.get(k)
            if q is None:seen[k]=i
            else:par[find(i)]=find(q)
    out={}
    for i,j in enumerate(idx):out.setdefault(find(i),[]).append(j)
    return [np.array(g) for g in out.values()]
def retained(skin):
    keep=np.ones(len(skin.idx),bool)
    side={'part_02488':1,'part_02487':-1}.get(skin.name)
    if side is None:return keep
    tri=np.asarray(skin.xyz,'f8');w=wall(tri,side);t,z,d=w[...,0],w[...,1],w[...,2]
    slot=np.array(skin.slots,dtype=object)[skin.mat]
    if side>0:
        r=np.hypot(t-PUMP[0],z-PUMP[1])
        def boxed(g,lo,hi):
            return (t[g].min()>BOX['t'][0] and t[g].max()<BOX['t'][1] and z[g].min()>BOX['z'][0]
                    and z[g].max()<BOX['z'][1] and d[g].min()>lo and d[g].max()<hi)
        for g in _islands(tri,slot=='K01_SageFrame'):
            if boxed(g,*BOX['d']):keep[g]=False
        for name in ('K01_CastSlate','K01_Plenum'):
            for g in _islands(tri,slot==name):
                if boxed(g,-10.6,-6.) and r[g].min()>62.:keep[g]=False
    n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);n/=np.maximum(1e-12,np.linalg.norm(n,axis=1,keepdims=True))
    inside=_inside(octagon(DOOR[side]),t,z,.3).all(1)
    leaf=(slot=='K01_SageFrame')&inside&(np.abs(d+2.).max(1)<.06)&(n@frame(side)[0]>.99)
    fit=np.isin(slot,('K01_CastSlate','K01_TrimSteel','K01_Plenum'))&inside&(d.min(1)>-2.1)
    return keep&~(leaf|fit)

# ---------------------------------------------------------------- pressed surface
A_TOP=((-610.,150.),(-.0877,-.9962));A_BOT=((-610.,62.),(-.1229,.9924));FORE=-606.
SLOPE=.7;LAND=-9.4;FLAT=-5.6;ROLL=(.18,-1004.);FLOOR=-10.6;R1=78.;CONE=.36;R3=150.
def _planes():
    """(a, b, c) of d = a t + b z + c for every plane of the sheet."""
    pan=[(0.,0.,FLAT)]
    for (pt,pz),(nx,nz) in (A_TOP,A_BOT):pan.append((SLOPE*nx,SLOPE*nz,LAND-SLOPE*(pt*nx+pz*nz)))
    pan.append((-SLOPE,0.,LAND+SLOPE*FORE))
    roll=(ROLL[0],0.,FLAT-ROLL[0]*ROLL[1])
    cone=[]
    for k in range(12):
        a=math.radians(15+30*k);c,s=math.cos(a),math.sin(a)
        cone.append((CONE*c,CONE*s,FLOOR-CONE*R1-CONE*(PUMP[0]*c+PUMP[1]*s)))
    return pan,roll,cone
def height(t,z):
    """d of the sheet face at (t, z)."""
    pan,roll,cone=_planes();f=lambda q:q[0]*t+q[1]*z+q[2]
    a=np.maximum(LAND,np.minimum.reduce([f(q) for q in pan]))
    terr=np.maximum(FLOOR,np.maximum.reduce([f(q) for q in cone]))
    return np.minimum.reduce([a,f(roll),terr])
def _under(q):
    a,b,c=q;top=[(t,z,a*t+b*z+c) for t in (-1300.,-400.) for z in (-120.,340.)]
    low=min(-90.,min(p[2] for p in top)-10.)
    return M.hull_points(np.array(top+[(t,z,low) for t,z,_ in top]))
def _body():
    pan,roll,cone=_planes();flat=lambda v:_under((0.,0.,v))
    a=_under(pan[0])
    for q in pan[1:]:a=a^_under(q)
    terr=flat(FLOOR)
    for q in cone:terr=terr+_under(q)
    return (flat(LAND)+a)^_under(roll)^terr
def _ray(a,r0=0.,r1=700.,half=0.):
    a=math.radians(a);c,s=math.cos(a),math.sin(a)
    return [(PUMP[0]+r*c-h*s,PUMP[1]+r*s+h*c) for r,h in ((r0,-half),(r1,-half),(r1,half),(r0,half))]
def _gon(r):
    return poly([(PUMP[0]+r*math.cos(math.radians(30*k)),PUMP[1]+r*math.sin(math.radians(30*k))) for k in range(12)])
def _wedge(a0,a1):
    pts=[PUMP]+[(PUMP[0]+900*math.cos(math.radians(a)),PUMP[1]+900*math.sin(math.radians(a))) for a in np.linspace(a0,a1,int((a1-a0)/30)+1)]
    return poly(pts)
def outlines():
    """Outline of each shield as a CrossSection in (t, z)."""
    bay=poly(OLD);hole=disc(PUMP[0],PUMP[1],67.,96);arc=_gon(R3);gap=.8
    out={'F':inset(bay-arc,gap)}
    for name,a0,a1 in (('Q1',-90,30),('Q2',30,90),('Q3',90,150),('Q4',150,270)):
        out[name]=inset((bay^arc^_wedge(a0,a1))-hole,gap)
    return out
STUDS=dict(F=[(-597.,60.),(-597.,148.),(-720.,178.),(-720.,29.),(-800.,118.),(-803.,62.)],
    Q1=[(125,-12),(128,22),(88,-24)],Q2=[(132,38),(110,82),(88,60)],Q3=[(108,98),(108,141),(88,120)],Q4=[(100,159),(106,188),(88,176)])
def _spot(k,u,v):
    return (u,v) if k=='F' else (PUMP[0]+u*math.cos(math.radians(v)),PUMP[1]+u*math.sin(math.radians(v)))
def _flat(t,z,e=3.2):
    h=float(height(t,z))
    gt=(float(height(t+e,z))-float(height(t-e,z)))/(2*e);gz=(float(height(t,z+e))-float(height(t,z-e)))/(2*e)
    ok=all(abs(float(height(t+a,z+b))-(h+gt*a+gz*b))<1e-6 for a,b in ((e,0),(-e,0),(0,e),(0,-e),(e,e),(-e,-e),(e,-e),(-e,e)))
    return ok,h,gt,gz
def _settle(cs,t,z):
    """Nearest place to (t, z) that is on one facet and 3.4 inside the outline."""
    room=inset(cs,3.4);spot=disc(0.,0.,.5,8);full=spot.area()
    for r in np.arange(0.,16.,1.):
        for a in np.arange(0.,360.,30.) if r else (0.,):
            u,v=t+r*math.cos(math.radians(a)),z+r*math.sin(math.radians(a))
            if _flat(u,v)[0] and (room^spot.translate((u,v))).area()>.99*full:return u,v
    raise ValueError('no room for a fastener near %.1f %.1f'%(t,z))
def _seatframe(t,z):
    """Frame on the sheet face at (t, z)."""
    ok,h,gt,gz=_flat(t,z)
    if not ok:raise ValueError('fastener on a fold at %.1f %.1f'%(t,z))
    n=np.array([-gt,-gz,1.]);n/=np.linalg.norm(n);x=np.cross([0.,1.,0.],n);x/=np.linalg.norm(x)
    return align((t,z,h),x,np.cross(n,x),n)
def _about(a):
    return lambda s:s.rotate((0.,0.,float(a))).translate((PUMP[0],PUMP[1],0.))

def pump_bay(d):
    body=_body();slab=body-body.translate((0.,0.,-1.4));cuts=outlines()
    # Return flange round the whole outline, as the old sheets had: it closes the reveal of the frame.
    edge=poly(OLD);slab=slab+((body-body.translate((0.,0.,-5.5)))^prism(edge-inset(edge,2.2),-70.,5.))
    for name,cs in cuts.items():
        m=d.die(slab^prism(cs,-70.,5.),'jade')
        for u,v in STUDS[name]:
            S=_seatframe(*_settle(cs,*_spot(name,u,v)))
            m=quarter(d,m,S,0.,0.,1.9,0.)
            d.land(S(prism(disc(0.,0.,3.,16),-24.,-1.42)),'web')
        d.land(m)
    bay=inset(poly(OLD),.3);keep=disc(PUMP[0],PUMP[1],67.8,96)
    def bands(half):
        b=poly(_ray(30,68.,700.,half))+poly(_ray(90,68.,700.,half))+poly(_ray(150,68.,700.,half))
        return ((b+(_gon(R3+half)-_gon(R3-half)))^bay)-keep
    d.land((body.translate((0.,0.,-1.5))-body.translate((0.,0.,-3.2)))^prism(bands(2.2),-70.,5.),'rim')
    d.land(body.translate((0.,0.,-3.2))^prism(bands(1.5),-29.,5.),'web')
    # Seal seat in three segments, split at the shield rays.
    seat=mf.CrossSection([np.array([(58.6,-23.),(66.2,-23.),(66.2,-4.2),(65.4,-3.4),(59.2,-3.4),(58.6,-4.)])])
    sill=prism(rect(-1100.,16.6,-800.,200.),-40.,5.)   # nothing of the pump head below the ticket floor
    for a in (31.1,151.1,271.1):
        d.land(_about(a)(M.revolve(seat,32,117.8))^sill,'rim')
    band=mf.CrossSection([np.array([(55.5,-9.),(58.3,-9.),(58.3,-3.1),(57.6,-2.5),(56.1,-2.5),(55.5,-3.2)])])
    d.land(_about(0)(M.revolve(band,96))^sill,'bronze')
    across=align((70.,0.,-7.4),(0.,0.,1.),(1.,0.,0.),(0.,1.,0.))
    for a in (30.,150.):
        J=_about(a)
        for s in (1.,-1.):
            y0,y1=sorted((s*1.1,s*4.9))
            d.land(J(prism(rect(65.6,y0,74.,y1,.9),-10.2,-4.6)),'rim')
            d.land(J(across(prism(disc(0.,0.,1.9,6),*sorted((s*4.9,s*6.3))))),'rail')
        d.land(J(across(prism(disc(0.,0.,.95,12),-6.,6.))),'rail')
    J=_about(-19.)
    d.land(J(prism(rect(56.5,-7.6,69.,7.6,1.4),-8.,-.9)-prism(rect(50.,-5.3,61.5,5.3),-3.,1.)),'rim')

# ---------------------------------------------------------------- port bay
def lead(z,i):
    """t of the leading edge of louvre i (0 aft .. 3 forward) at height z."""
    return .345*z-925.8+71.5*i
def _bar(t0,z0,t1,z1,rad,dd,n=10):
    a=np.array([t0,z0,dd]);b=np.array([t1,z1,dd]);w=(b-a)/np.linalg.norm(b-a)
    x=np.array([0.,0.,1.]);return align(a,x,np.cross(w,x),w)(prism(disc(0.,0.,rad,n),0.,float(np.linalg.norm(b-a))))
def _strap(r0,r1,ear):
    a=np.radians(np.linspace(-6.,186.,33))
    ring=poly([(r1*math.cos(q),r1*math.sin(q)) for q in a]+[(r0*math.cos(q),r0*math.sin(q)) for q in a[::-1]])
    return ring+rect(r1-.6,-1.8,r1+ear,0.)+rect(-r1-ear,-1.8,-r1+.6,0.)
def boiler_bay(d):
    d.land(prism(rect(-915.,46.5,-588.,49.5,.5),-9.,-5.),'rail')
    d.land(prism(rect(-866.,178.2,-588.,180.6,.5),-11.,-6.4),'rail')
    for i in range(4):
        lo,hi,mid=lead(49.,i),lead(180.,i),lead(166.,i)
        d.land(prism(rect(lo-3.5,45.5,lo+3.5,52.5,1.1),-11.,-3.8),'rim')
        d.land(prism(rect(hi-3.5,177.,hi+3.5,183.,1.1),-12.,-4.),'rim')
        d.land(_bar(lo,44.,lead(54.,i),54.,.9,-7.,8),'rail')
        d.land(_bar(lead(175.5,i),175.5,lead(184.,i),184.,.9,-7.5,8),'rail')
        d.land(prism(rect(mid-1.6,163.5,mid+1.6,168.5,.5),-7.6,-2.3),'rail')
    d.land(_bar(lead(166.,0)-3.,166.,-585.,166.,1.1,-3.4,10),'rail')
    d.land(prism(rect(-589.,162.,-580.4,170.,1.),-7.,-1.6),'rim')
    for a,b in ((-872.,-781.),(-777.,-686.),(-682.,-592.)):d.land(prism(rect(a,68.,b,176.,2.),-59.5,-56.6),'rim')
    for z in (96.,146.):d.land(prism(rect(-872.,z,-592.,z+3.),-57.,-55.8),'rail')
    d.land(prism(rect(-879.6,19.6,-602.,20.8),-14.5,-1.2)+prism(rect(-879.6,19.6,-602.,25.6),-2.2,-1.2)
           +prism(rect(-603.,19.6,-602.,25.6),-12.,-1.2),'rail')
    # Horizontal leg: strap extruded along t, ears bolted to two stand-offs.
    H=align((-935.,136.2,-27.8),(0.,1.,0.),(0.,0.,1.),(1.,0.,0.))
    d.land(H(prism(_strap(22.3,24.,5.6),0.,6.)),'rail')
    for z in (136.2-26.8,136.2+26.8):
        d.land(prism(disc(-932.,z,1.3,10),-63.2,-29.6),'rail')
        d.land(prism(disc(-932.,z,1.8,6),-27.8,-26.9),'rail')
    V=align((-1038.5,97.,-27.8),(0.,0.,1.),(1.,0.,0.),(0.,1.,0.))
    d.land(V(prism(_strap(22.6,24.3,3.4).rotate(-90.),0.,6.)),'rail')
    for t in (-1038.5-25.6,-1038.5+25.6):
        d.land(prism(rect(t-1.,97.,t+1.,103.),-63.2,-29.6),'rail')
        d.land(prism(disc(t,100.,1.8,6),-27.8,-26.9),'rail')

# ---------------------------------------------------------------- doors
def door(d,side):
    a=DOOR[side];b=a+115.38;o=poly(octagon(a));F=-1.9
    leaf=d.die(spun(inset(o,-.4),-6.6,F,.45),'jade')
    leaf-=d.die(prism(inset(o,20.),F-.6,1.),'jade')
    turned=align((a+10.5,106.7,0.),(0.,1.,0.),(-1.,0.,0.),(0.,0.,1.))
    leaf=paddle(d,leaf,turned,0.,0.,F,20.,9.)
    for z in (70.,152.):
        pocket=cutcorner(b-6.6,z,9.,16.,1.2)
        leaf-=d.die(prism(pocket,F-2.6,1.),'well')
        d.land(prism(inset(pocket,.7),F-2.6,F-1.7),'rim')
        hinge=align((b-4.6,z,F-1.05),(0.,0.,1.),(1.,0.,0.),(0.,1.,0.))
        for p,q in ((-6.4,-4.15),(-3.96,3.96),(4.15,6.4)):
            d.land(hinge(prism(disc(0.,0.,.95,16),p,q)),'rail' if p<0<q else 'web')
    d.land(leaf)

# ---------------------------------------------------------------- export
def kits():
    """(name, side, D) with every solid still in wall coordinates."""
    out=[]
    for name,side,make in (('PumpBay_R',1,pump_bay),('BoilerBay_L',-1,boiler_bay),
                           ('Door_R',1,lambda d:door(d,1)),('Door_L',-1,lambda d:door(d,-1))):
        d=D('Pumps41_'+name);make(d);out.append((d.name,side,d))
    return out
def _groups(v,t,limit=.9903):
    """Smoothing groups: faces stay together across edges bent less than 8 degrees."""
    n=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]);n/=np.maximum(1e-15,np.linalg.norm(n,axis=1,keepdims=True))
    par=list(range(len(t)));edge={}
    def find(a):
        while par[a]!=a:par[a]=par[par[a]];a=par[a]
        return a
    for i,(a,b,c) in enumerate(t.tolist()):
        for e in ((a,b),(b,c),(c,a)):
            j=edge.pop((e[1],e[0]),None)
            if j is None:edge[e]=i
            elif n[i]@n[j]>limit:par[find(i)]=find(j)
    return np.array([find(i) for i in range(len(t))])
def mesh(d):
    """Points in wall coordinates, triangles, slot and smoothing group per triangle."""
    vv=[];tt=[];cc=[];gg=[];off=0
    for q in d.s:
        p=q.simplify(.00005).to_mesh64();v=np.asarray(p.vert_properties)[:,:3];t=np.asarray(p.tri_verts).astype('i8')
        for a,b,c in zip(p.run_index,p.run_index[1:],p.run_original_id):cc+=[d.table[c]]*int((b-a)//3)
        vv.append(v);tt.append(t+off);gg.append(_groups(v,t)+off);off+=len(v)
    return np.vstack(vv),np.vstack(tt),cc,np.concatenate(gg)
def pumps():
    out=[]
    for name,side,d in kits():
        v,t,c,g=mesh(d);N,T=frame(side)
        p=np.outer(v[:,0],T)+np.outer(v[:,1],[0.,0.,1.])+np.outer(v[:,2]+OFF,N)
        if side>0:t=t[:,::-1]
        _,g=np.unique(g,return_inverse=True)
        out.append(tri_skin(name,p,t,c,g))
    return out

if __name__=='__main__':
    for s in pumps():print(s.name,len(s.idx),s.slots)
