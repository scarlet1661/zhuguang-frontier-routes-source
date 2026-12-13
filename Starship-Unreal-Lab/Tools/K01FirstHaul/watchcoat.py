"""Private K01 watch jacket. Cut around the existing 3rd peg, cm +X forward.
The hanger and zipper profile, seam allowances, sleeve bend, folded hem and
badge are authored in the same space as the shell, no transparent cards.
"""
from math import pi,sin,cos,exp,sqrt,floor
from pathlib import Path
import sys,json
RED,TWILL,LIME,HEM,LINER,NICKEL,CORD,ELASTIC,POCKET,RANK,THREAD,BACK,SIENA,ZIP,HIDE,SOOT=range(16)
TAU=2*pi
def sat(x):
    return min(1.,max(0.,x))
def bell(x,y,w):return exp(-((x-y)/w)**2)
def step(x):
    t=sat(x);return t*t*(3.-2.*t)
def cut(table,t):
    # unequal station spacing, no overshoot at extrema
    for i in range(len(table)-1):
        a,b=table[i:i+2]
        if t>b[0]:continue
        l,r=table[max(i-1,0)],table[min(i+2,len(table)-1)]
        u=sat((t-a[0])/(b[0]-a[0]));v=step(u)
        def slope(n,j,k,h):
            A,B,C=table[j],table[k],table[h]
            if (B[n]-A[n])*(C[n]-B[n])<=0:return 0.
            return (C[n]-A[n])*(b[0]-a[0])/(C[0]-A[0])
        return [a[n]*(1.-v)+b[n]*v+u*(1.-u)*((1.-u)*slope(n,max(i-1,0),i,i+1)-u*slope(n,i,i+1,min(i+2,len(table)-1))) for n in range(1,len(a))]
    return list(table[-1][1:])

class Cloth:
    def __init__(self):
        self.V=[];self.F=[];self.S=[];self.uv=[];self.parts=[]
    def pattern(self,label,fn,mat,n,m,closed=True,top=None,end=None,rounds=True):
        # Rows descend. Positive azimuth points to starboard from frame left.
        N=n if closed else n+1
        f=len(self.V);a=len(self.F)
        for j in range(m+1):
            for i in range(N):self.V.append(fn(i/n,j/m))
        for j in range(m):
            for i in range(n):
                l=f+j*N+i;r=f+j*N+(i+1)%N
                Q=l,r,r+N,l+N
                t=(i+.5)/n;z=(j+.5)/m
                A=mat(t,z) if callable(mat)else mat
                self.S.append((A,rounds));self.F.append(Q)
                self.uv.append(((i/n,j/m),((i+1)/n,j/m),((i+1)/n,(j+1)/m),(i/n,(j+1)/m)))
        for k,d,j in ((top,-1,0),(end,1,m)):
            if k is None:continue
            assert closed
            first=f+j*N
            mid=len(self.V);self.V.append(tuple(sum(v)/N for v in zip(*self.V[first:first+N])))
            for i in range(n):
                self.F.append((mid,first+i,first+(i+d)%n));self.S.append((k,False))
                self.uv.append(((.5,.5),(.5+.49*cos(i/n*TAU),.5+.49*sin(i/n*TAU)),(.5+.49*cos((i+d)/n*TAU),.5+.49*sin((i+d)/n*TAU))))
        self.parts.append((label,f,len(self.V),a,len(self.F)))
    def band(self,label,fn,x,w,y,h,mat,rise,n=2,m=32):
        def pos(u,v):
            t=y+h*v;l=x(t)if callable(x)else x
            p=fn((u-.5)*w+l,t)
            return (p[0]-rise,p[1],p[2])
        self.pattern(label,pos,mat,n,m,False)
    def round(self,label,X,Y,Z,sx,sy,sz,mat,n=10,m=6):
        def pos(u,v):
            phi=(.02+.96*v)*pi
            return X-sx*cos(TAU*u)*sin(phi),Y+sy*sin(TAU*u)*sin(phi),Z+sz*cos(phi)
        self.pattern(label,pos,mat,n,m,True,mat,mat)

# t, fore, offset, half depth, half width
BODY=[(0,396,0,4.3,5.),(.035,395.2,-.7,5.5,6.7),(.098,394.6,-.3,6.76,9.4),(.20,394.35,.0,7.28,12.4),
      (.28,394.33,.2,7.5,12.8),(.42,394.82,.7,7.7,12.07),(.65,395.14,1.28,7.82,12.6),(.73,395.3,1.4,7.9,13.3),
      (.865,395.45,1.,8.2,13.57),(.92,395.5,1.1,8.6,13.26),(.95,395.3,1.2,7.1,12.85),(.962,395.2,1.12,7.1,12.74),(1.,395.54,1.33,7.21,12.2)]
def stitch():
    c=Cloth()
    def torso(u,t):
        k=TAU*u
        X,B,D,W=cut(BODY,t)
        B+=181.5
        # Convert the hanging yoke into vertical accordion folds at the hem.
        # Irregular half-wave at the bias seam and rolls below the elbows.
        a=k+.13*sin(5*t)-.034*cos(4*k+4.1*t)
        d=sin(7*a+.24*sin(16*t)+.32*sin(2*k+1.7*t))
        rib=sin(11*a+.47*cos(10*t-3*k))
        R=1.+(.26+.74*step(t*6.))*(.078*d+.054*rib+.017*sin(18*a-4*t+sin(31*t)))+.036*sin(4*k-11*t)
        R-=.031*bell(t,.725+.028*cos(3*a),.019)+.042*bell(t,.903-.032*sin(4*a),.011)
        R+=.062*bell(t,.13+.093*abs(sin(k)),.019)*cos(k)**2
        z=170.9-65.6*t+(-2.88*cos(k)-1.44*sin(k)-1.71*abs(sin(k))**2)*(1-t)**3
        z+=(2.*sin(k-.3)-1.59*cos(k)+.76*sin(k*3.))*(t**3)
        return X-D*cos(k)*R,B+W*sin(k)*R,z
    def fabric(u,t):
        a=min(u,1-u)
        if t>.956:return ELASTIC
        if t>.944:return HEM
        if t>.928:return SIENA
        if .889<t<.909:return TWILL
        if t<.184+.047*cos(u*TAU)**2:return TWILL
        if a>.245:return SIENA
        return RED
    c.pattern('field coat',torso,fabric,80,100,True,LINER,ELASTIC)
    def fell(fn,u,t,amount):
        x,y,z=fn(u,t)
        return x-cos(u*TAU)*amount,y+sin(u*TAU)*amount,z
    def stripe(name,fn,m,t1,t2,k,r=.15,drift=lambda a:0.):
        def pos(u,v):
            t=t1+v*(t2-t1)+drift(u*TAU)
            return fell(fn,u,t,r+.064*sin(v*pi))
        c.pattern(name,pos,k,m,4,True)
    stripe('ribbed hem binding',torso,80,.95,.963,HEM)
    shoulder=lambda a:.047*cos(a)**2
    stripe('waterproof yoke facing',torso,80,.178,.2,TWILL,.16,shoulder)
    stripe('heat bonded piping',torso,80,.196,.204,LIME,.205,shoulder)
    # Upturned collar with a visible dark inner lining.
    def collar(u,v):
        t=u*.88+.06;a=TAU*t
        k=1-.083*sin(v*pi)
        return (395.3-(6.4+v*1.1)*cos(a)*k,180.9+7.2*sin(a)*k,173.2-7.11*v-3.*cos(a)-1.17*sin(a)+.53*sin(a*4))
    c.pattern('wind collar',collar,lambda u,v:HEM if v<.11 else TWILL,54,10,False)
    def fold(u,v):
        x,y,z=collar(u,0)
        a=(u*.88+.06)*TAU
        return x+cos(a)*1.44*v,y-sin(a)*1.38*v,z-.63*v+.48*sin(pi*v)
    c.pattern('rolled piping',fold,LINER,54,5,False)
    def lining(u,v):
        x,y,z=fold(u,1)
        return x+.2*v,y,z-v*10.
    c.pattern('standing inside facing',lining,SOOT,54,4,False)
    # The peg has radius .70 at x=401.3..405.9. Tape inner curve sits on its crown.
    def tape(u,v):
        k=(u-.5)*1.48
        if .32<=v<=.68:
            w=(v-.32)/.36*pi
            return 403.52+k,181.5-.702*cos(w),178.+.702*sin(w)
        t=(.32-v)/.32 if v<.32 else (v-.68)/.32
        hand=-1 if v<.32 else 1
        return 403.52+k*(1.-t)+(-3.94+.24*k)*t,181.5+hand*(.702+t*1.38)+k*t,178.-6.98*t
    c.pattern('tape over third peg',tape,lambda u,v:HEM if .12<u<.88 else THREAD,6,50,False)
    # Flexible slide and woven facing, not a texture painted through the jacket.
    def central(t):return .011*sin(10.*t+.73)-.0165*cos(2.85*t)
    for hand in (1,-1):
        c.band('closure guard',torso,lambda t:central(t)+.012*hand,.025,.016,.94,HEM,.22,4,90)
        c.band('fell seam',torso,lambda t:central(t)+.020*hand,.0024,.02,.925,THREAD,.33,1,84)
    c.band('slide',torso,central,.0125,.015,.958,ZIP,.38,2,82)
    for t in (.118,.807):
        x,y,z=torso(central(t),t);c.round('runner',x-.64,y,z,.41,.6,.91,NICKEL)
        c.round('tab',x-.88,y+.16,z-1.37,.26,.43,1.41,HIDE)
    def flap(fn,hand,t):
        center=lambda v:hand*(.133-.176*(v-t))
        c.band('zip facing',fn,center,.066,t,.169,POCKET,.335,8,22)
        c.band('pocket welt',fn,center,.015,t+.011,.148,LINER,.505,3,18)
        c.band('sealed pocket piping',fn,center,.005,t+.011,.148,NICKEL,.561,2,18)
        x,y,z=fn(center(t+.022),t+.022);c.round('pocket tab',x-.78,y,z-.5,.24,.53,1.11,HEM)
    for hand in (-1,1):flap(torso,hand,.633+.031*hand)
    c.band('chest patch',torso,-.081,.088,.272,.091,RANK,.34,11,9)
    c.band('pencil pocket',torso,.097,.102,.287,.117,POCKET,.4,13,18)
    c.band('pen closure',torso,.097,.112,.278,.035,SIENA,.57,12,5)
    for d in [-1,1]:
        x,y,z=torso(.097+d*.032,.297)
        c.round('snap',x-.73,y,z,.13,.26,.24,NICKEL)
    sleeves(c)
    def hang(p):
        # Bias of the gathered back: cloth rotates around the shoulder strap.
        x,y,z=p
        q=181.5-y
        t=sat((171.-z)/70.)
        lean=step((171.-z)/22.)
        amp=(1.-step((x-399.)/4.))*lean
        y+=amp*(-1.4*sin(5.*t)-2.*bell(t,.9,.22))
        x-=amp*(.117*q-1.51*sin(5.1*t)+.5)
        z+=amp*(.135*q+1.11*sin(5*t+y*.19))
        return x,y,z
    c.V=[hang(p) for p in c.V]
    return c

def sleeves(c):
    for h in (-1,1):
        # Offset the cuffs to the outboard side of the torso where the cloth gathers.
        d=1. if h>0 else -1.
        table=[(0,393.8,6.6,1.34,1.68),
          (.04,393.33,9.05,3.93,3.85),(.128,392.51,12.5,5.81,4.73),
          (.219,392.6,14.14,5.47,4.9),(.416,392.32+2.*d,14.83,5.82,4.53),
          (.515,391.4+1.16*d,14.88,5.28,4.4),(.55,390.7+d,14.64,5.7,4.56),
          (.704,388.6+2.5*d,14.8,4.41,4.86),(.841,386.3+3.8*d,12.73,4.42,4.17),
          (.876,386.66+3.96*d,10.72,4.77,4.44),(.9,386.71+4.1*d,10.54,3.68,3.96),
          (.98,386.7+4.38*d,9.36,3.57,3.95),(1.,386.48+4.41*d,9.17,3.47,3.71)]
        def arm(u,t):
            x,b,r,w=cut(table,t)
            k=TAU*u
            f=t-.037*h*cos(k+6*t)-.018*sin(3*k+2*t)
            p=.052*sin(6.*k+1.6*sin(15.*t+.92*cos(k)))+.048*cos(4*k+11*t)
            p+=(.087*bell(t,.51,.09)+.126*bell(t,.813,.056))*sin(96*f+cos(2*k)+1.24*sin(19.*f)+.67*h*cos(33*t+k))
            p+=.024*sin(51*f+cos(2*k)+.32*h)+.046*bell(t,.61,.08)*cos(k*3.-27*t)
            R=1.+p*(1.-step((t-.85)/.075))
            z=165.28-(65.7+1.95*h)*t-2.66*h*sin(k)*(1.-t)**3+.92*sin(k+1.1*h)*t**3
            y=181.5+step(3*t)*.58+h*b
            return x-r*R*cos(k),y+w*R*sin(k),z
        def material(u,t):
            if t<.187:return TWILL
            if t>.883:return ELASTIC
            if .426<t<.628 and .38<min(u,1.-u):return HIDE
            if .24<t<.3:return HEM
            return SIENA if u>.66 else RED
        c.pattern('dropped sleeve',arm,material,40,96,True,TWILL,LINER)
        for T,W,k in ((.182,.012,HEM),(.202,.034,LIME),(.246,.049,TWILL),(.294,.008,LIME),(.88,.016,HEM),(.973,.019,HEM)):
            def stripe(u,v):
                t=T+W*v;a=TAU*u
                x,y,z=arm(u,t)
                depth=.24+.075*sin(v*pi)
                return x-depth*cos(a),y+depth*sin(a),z
            c.pattern('reflector tape',stripe,k,40,4)
        c.band('arm shield',arm,-h*.026,.237,.32,.082,BACK,.25,11,10)
        c.band('rank tab',arm,-h*.026,.15,.348,.023,LIME,.4,5,3)

def summary(c):
    import numpy as np
    V=np.array(c.V)
    assert np.all(np.isfinite(V))
    tips={k:[float(x) for x in fn(V,axis=0)] for k,fn in [('lo',np.min),('hi',np.max)]}
    # All lengths in ship cm. These are solid keep-outs of the installed H86A set.
    zones=dict(locker=(397.5,113.6,120.,406.5,154.4,172.),
           charging=(401.3,163.4,119.,406.5,168.6,138.4),
           table=(165,156.1,42.5,391.5,308.,88.5),
           poster=(406.5,202.4,93.,407.7,303.5,209.1),
           rail=(405.9,154.,175.5,406.5,198.,180.5))
    gaps={}
    for name,b in zones.items():
        dist=np.linalg.norm(np.maximum(0,np.maximum(np.asarray(b[:3])-V,V-np.asarray(b[3:]))),axis=1)
        assert min(dist)>.18,(name,min(dist))
        gaps[name]=round(float(min(dist)),3)
    for z,a,b,_,_ in c.parts:
        if 'tape over third' in z:
            strap=V[a:b]
            top=strap[strap[:,2]>=178.]
            ring=np.linalg.norm(top[:,1:3]-(181.5,178.),axis=1)
            assert np.all(ring>.7) and abs(np.min(ring)-.702)<.001
            assert np.min(top[:,0])>401.32 and np.max(top[:,0])<405.84
            gaps["peg_crown"]=float(min(ring)-.70)
    return dict(components=len(c.parts),triangles=sum(len(f)-2 for f in c.F),
            **tips,clearance=gaps,anchor=[403.52,181.5,178.702])

def export(c,target):
    import bpy,bmesh
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mesh=bpy.data.meshes.new('SM_Watchcoat')
    # Model origin at the hanger so the garment re-exports independently.
    mesh.from_pydata([((x-403.52)*.01,(181.5-y)*.01,(z-178.702)*.01)for x,y,z in c.V],[],[f[::-1]for f in c.F])
    mesh.materials.append(bpy.data.materials.new('M_Mariner'))
    assert not mesh.validate()
    mesh.update()
    size=mesh.uv_layers.new(name='UVMap')
    for i,p in enumerate(mesh.polygons):
        n,s=c.S[i];p.use_smooth=s
        for k,(x,y) in zip(p.loop_indices,c.uv[i][::-1]):
            size.data[k].uv=((n%4+.036+x*.928)*.25,1.-(n//4+.036+.928*y)*.25)
    bm=bmesh.new();bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='SHORT_EDGE')
    bm.normal_update()
    assert min(f.calc_area() for f in bm.faces)>1e-12
    bm.to_mesh(mesh);bm.free()
    mesh.update()
    obj=bpy.data.objects.new(mesh.name,mesh);bpy.context.collection.objects.link(obj)
    obj.select_set(True);bpy.context.view_layer.objects.active=obj
    bpy.ops.export_scene.fbx(filepath=str(target/(obj.name+'.fbx')),use_selection=True,object_types={'MESH'},
        axis_forward='-Y',axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',
        bake_space_transform=False,mesh_smooth_type='OFF',bake_anim=False,use_tspace=True)

if __name__=='__main__':
    pattern=stitch()
    print(summary(pattern))
    if '--' in sys.argv:
        where=Path(sys.argv[sys.argv.index('--')+1])
        assert where.is_absolute() and where.name.startswith('wardrobe')
        export(pattern,where)
