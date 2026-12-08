"""Grey geometry in K-01 body cm. Two opposed folding knees, common level sole."""
from pathlib import Path
import sys, math
import numpy as np
from mathutils import Vector,geometry
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'K01ForeFootBay900'))
import sweep as bay
OUT=bay.OUT.parent/HERE.name
UP=np.array([0.,0.,1.])
PARAMS={'Heel':(524.5,-34.5,80.,78.,1, (147.5,212.5),(158.5,201.5),153.0),
        'Toe':(599.,34.5,82.,78.5,-1,(167.8,192.2),(176.9,183.1),187.65)}
class Piece:
    def __init__(self):self.tris=[];self.mat=[]
    def poly(self,p,mat):
        for j in range(1,len(p)-1):
            self.tris.append([p[0],p[j],p[j+1]]);self.mat.append(mat)
def capsule(length,r0,r1):
    def end(x,r,angles):return [[x+r*math.cos(i),r*math.sin(i)] for i in angles]
    return end(0,r0,np.linspace(math.pi/2,1.5*math.pi,13))+end(length,r1,np.linspace(-math.pi/2,math.pi/2,13))
def circle(x,z,r,n=24):
    return [[x+r*math.cos(i*math.tau/n),z+r*math.sin(i*math.tau/n)] for i in range(n)]
def inside(p,loop):
    x,z=p;hit=False
    for j,(u,v) in enumerate(loop):
        s,t=loop[j-1]
        if (v>z)!=(t>z) and x<(s-u)*(z-v)/(t-v)+u:hit=not hit
    return hit
def plate(g,outer,holes,y,w,mat):
    loops=[outer]+holes;xy=[];edges=[]
    for loop in loops:
        n=len(xy);xy.extend(loop);edges.extend((n+i,n+(i+1)%len(loop)) for i in range(len(loop)))
    vs,_,fs,*_=geometry.delaunay_2d_cdt([Vector(v) for v in xy],edges,[],0,1e-6)
    def at(q,side):return [q[0],y+side*w/2,q[1]]
    for f in fs:
        pts=[vs[i] for i in f];c=np.mean(pts,axis=0)
        if inside(c,outer) and not any(inside(c,h) for h in holes):
            g.poly([at(p,-1) for p in pts],mat);g.poly([at(p,1) for p in reversed(pts)],mat)
    for loop in loops:
        for i,a in enumerate(loop):
            b=loop[i-1];g.poly([at(a,-1),at(b,-1),at(b,1),at(a,1)],mat)
def tube(g,p,q,r,bore,mat):
    p=np.array(p,float);q=np.array(q,float);u=q-p;u/=np.linalg.norm(u)
    v=np.cross(u,UP);v/=np.linalg.norm(v);w=np.cross(u,v)
    dirs=np.array([v*math.cos(a)+w*math.sin(a) for a in np.arange(20)*math.tau/20])
    rings=[p+dirs*(r-.13),p+u*.16+dirs*r,q-u*.16+dirs*r,q+dirs*(r-.13),q+dirs*bore,p+dirs*bore]
    for i,a in enumerate(rings):
        b=rings[(i+1)%len(rings)]
        for j in range(len(a)):g.poly([a[j-1],a[j],b[j],b[j-1]],mat)
def pin(g,x,z,y1,y2,r,mat=1):
    tube(g,[x,y1,z],[x,y2,z],r,.38,mat)
def slot(x0,x1,r):
    return [[x+x0,z] for x,z in capsule(x1-x0,r,r)]
def bearing(g,x,z,y,w,up):
    if up:shape=[(-4,-1.2),(-3,-3.1),(3,-3.1),(4,-1.2),(5.2,6.9),(4.5,8.16),(-4.5,8.16),(-5.2,6.9)]
    else:shape=[(-4.65,-7.55),(4.65,-7.55),(4.5,-6.0),(3.5,1.3),(2.,2.9),(-2.,2.9),(-3.5,1.3),(-4.5,-6.)]
    plate(g,[[x+i,z+j] for i,j in shape],[circle(x,z,2.05)],y,w,2)
def gear():
    src=dict(np.load(bay.OUT/'groups.npz'));g={}
    shoe=Piece();g['Shoe']=shoe
    t=src['Shoe'];keep=(t[:,:,2].max(1)<-6.16)&(abs(t[:,:,2].max(1)-t[:,:,2].min(1))>.00001)
    # Keep both complete original pad islands, including horizontal faces.
    keep=(t[:,:,2].max(1)<-6.16)&~np.all(np.isclose(t[:,:,2],-8.8,atol=.003),axis=1)
    assert keep.sum()==2103,keep.sum()
    shoe.tris.extend(t[keep]+[0,180,0]);shoe.mat.extend(np.where(t[keep,:,2].max(1)<-10.24,3,2))
    fixed=Piece();g['Mount']=fixed
    for key,(ax,dx,L,M,sgn,yu,yl,ramy) in PARAMS.items():
        upper=Piece();lower=Piece();g[key+'Upper']=upper;g[key+'Lower']=lower
        cyl=Piece();rod=Piece();g[key+'Barrel']=cyl;g[key+'Rod']=rod
        for y,h in zip(yu,yl):
            for obj,length,width,offset,isupper in [(upper,L,3.4,y,True),(lower,M,3.3,h,False)]:
                r=4.4 if isupper else 4.2
                # Broad load web, end bosses, pierced waist and chamfered shoulders.
                outer=capsule(length,r,r)
                # Straight plate edge breaks at the wider web shoulders.
                outer=outer[:13]+[[length*.15,-5.7],[length*.72,-5.7],[length*.88,-4.9]]+outer[13:]+[[length*.86,4.8],[length*.70,5.6],[length*.18,5.6]]
                if key=='Heel' and isupper:
                    outer[13:16]=[[length*.085,-1.0],[length*.14,.15],[length*.31,.15],[length*.37,-1.45],[length*.49,-5.7],[length*.72,-5.7],[length*.88,-4.9]]
                holes=[circle(0,0,2.12),circle(length,0,2.12),slot(length*(.46 if key=='Heel' and isupper else .29),length*.69,1.75)]
                plate(obj,outer,holes,offset,width,0 if isupper else 2)
                for x in (0.,length):
                    for side in (-1.,1.):
                        tube(obj,[x,offset+side*width/2,0],[x,offset+side*(width/2+.52),0],3.18,2.12,1)
            # Real transverse pins with narrow gaps to the concentric bores.
            pin(upper,L,0,min(y,h)-2.45,max(y,h)+2.45,1.98)
            # Clevises on the roof and shoe; select a free lane on the outside.
            offset= -1 if y<180 else 1
            # At the folded endpoint, the other blade passes on the inboard side.
            roofy=y+offset*3.9; footy=h-offset*3.9
            bearing(fixed,ax,-46.6,roofy,2.,True)
            pin(fixed,ax,-46.6,min(y,roofy)-1.65,max(y,roofy)+1.65,1.99)
            bearing(shoe,dx,0,footy,1.95,False)
            pin(shoe,dx,0,min(h,footy)-1.8,max(h,footy)+1.8,1.99)
        # One short actuator per knee. Its ears are rooted in the adjacent web.
        nearu=min(yu,key=lambda t:abs(t-ramy));nearl=min(yl,key=lambda t:abs(t-ramy))
        off=-sgn*2.65
        pin(upper,L-33,off,min(nearu,ramy)-1.55,max(nearu,ramy)+1.55,1.25)
        pin(lower,6.5,off,min(nearl,ramy)-1.55,max(nearl,ramy)+1.55,1.25)
        plate(cyl,capsule(3.35,2.05,1.4),[circle(0,0,1.35)],ramy,2.45,1)
        tube(cyl,[2.9,ramy,0],[21.,ramy,0],2.40,1.50,2)
        # Rod authored relative to its lower-link eye, pointing toward the barrel.
        plate(rod,[[ -x,z] for x,z in capsule(2.7,2.,1.35)],[circle(0,0,1.35)],ramy,2.4,1)
        tube(rod,[-2.55,ramy,0],[-19.9,ramy,0],1.37,.3,1)
    for k in ('DoorIn','DoorOut'):
        ob=Piece();ob.tris=list(src[k]);ob.mat=[4]*len(src[k]);g[k]=ob
    return {k:(np.array(v.tris,float),np.array(v.mat)) for k,v in g.items()}
def knee(root,tip,l,m,sign):
    delta=tip-root;d=np.linalg.norm(delta);u=delta/d
    along=(l*l-m*m+d*d)/(2*d)
    assert abs(along)<=l+.00001,(tip,along)
    return root+along*u+sign*math.sqrt(max(0,l*l-along*along))*np.array([-u[1],u[0]])
def rot(ang):return np.array([[math.cos(ang),0,-math.sin(ang)],[0,1,0],[math.sin(ang),0,math.cos(ang)]])
def frame(p,q):
    d=q-p;return rot(math.atan2(d[1],d[0])),np.array([p[0],0,p[1]])
def pose(landing):
    t=np.clip((landing-.22)/.78,0,1);t=t*t*(3-2*t)
    A=np.array([599.,-46.6]);D=np.array([479.5,-152.])
    B=knee(A,D,82,78.5,-1)
    alpha=math.atan2(*(B-A)[::-1])+math.tau
    beta=math.atan2(*(D-B)[::-1])
    a=math.pi+(alpha-math.pi)*t**4;b=beta*t
    fore=A+82*np.array([math.cos(a),math.sin(a)])+78.5*np.array([math.cos(b),math.sin(b)])
    mid=fore-[34.5,0]
    poses={'Mount':(np.eye(3),np.zeros(3)),'Shoe':(np.eye(3),np.array([mid[0],0.,mid[1]]))}
    for key,(ax,dx,L,M,sgn,yu,yl,ry) in PARAMS.items():
        root=np.array([ax,-46.6]);end=mid+[dx,0];el=knee(root,end,L,M,sgn)
        poses[key+'Upper']=frame(root,el);poses[key+'Lower']=frame(el,end)
        u=(el-root)/L;v=(end-el)/M
        off=-sgn*2.65
        base=el-33*u+off*np.array([-u[1],u[0]]);tip=el+6.5*v+off*np.array([-v[1],v[0]])
        poses[key+'Barrel']=frame(base,tip);poses[key+'Rod']=(frame(base,tip)[0],np.array([tip[0],0,tip[1]]))
    poses.update({k:v for k,v in bay.motion(landing).items() if k.startswith('Door')})
    return poses
