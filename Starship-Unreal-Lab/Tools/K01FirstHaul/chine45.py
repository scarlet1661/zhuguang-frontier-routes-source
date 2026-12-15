"""ZG-K01-FIRSTHAUL-CHINE-45 · the K-01 rubbing strake (Rocker).

    from chine45 import rails
    skin = rails('tern')        # one Skin named 'Rocker', ship cm, both sides

Replaces foils.rails(kind). Does not import foils. Ship centimetres, X forward,
Y starboard, Z up. The strake runs from the starboard door (x 165) round the
nose to the port ladder (x 416), as before.

Kept from foils.rails
  the survey rows (plan line, top, bottom, land against the hull) for both
  kinds, the nose lamp sockets, the nose inspection lid, the slot names.

Changed, and why
  Section      Fourteen corners instead of eleven. The face ends on a 3.2 cm
               return (the turned edge), so the black shoe starts behind a
               step and not as a colour change on one surface. Along the
               hull under the shoe runs a flat hold-down foot with its own
               riser, bolted from below. Bend radii .25..1 cm.
  Fold lines   The two lines of the face (z1, z2) blend linearly between
               stations 649 and 949, not on a smoothstep.
  Segments     The strake is cut right through, 0.5 cm, into pieces that each
               are one straight folded part or one casting: two end castings,
               three starboard side lengths, one port side length, two nose
               diagonals, the nose casting with the lamps (3.3 m, one
               part because it carries both lamp sockets and the lid).
               Every folded length is shorter than 2.9 m and carries its
               own bolts beside each joint, so a scraped length comes off
               alone.
  Ends         Each end is a casting. Top and face carry on, the lower part
               is metal (rim), and the black shoe of the neighbouring length
               runs 17 cm into it as a tongue under the casting's face: the
               joint steps along the return, drops on a slope, and goes to
               the foot. The last 10 cm of each casting slope down onto the
               hull instead of ending in a flat cap.

Nothing stands outside the old section except where a hollow in the old
tapered ends has been filled (see README).
"""
import os,sys
from pathlib import Path
try:
    import crowns
except ImportError:
    for _p in [os.environ.get('K01_TOOLS')]+[str(p/'Starship-Unreal-Lab/Tools/K01FirstHaul') for p in Path(__file__).resolve().parents]:
        if _p and (Path(_p)/'crowns.py').exists():sys.path.insert(0,_p);break
    else:raise RuntimeError('set K01_TOOLS to Starship-Unreal-Lab/Tools/K01FirstHaul')
from crowns import *

TOTAL=2274.                 # the port side is the starboard survey read backwards from here
GAP=.5                      # joint between pieces
RETURN=3.2                  # turned edge under the face
TONGUE=(11.,17.,8.)         # shoe runs 11 level, ends at 17, dropping 8
# joints by survey length s: starboard scarf, three side joints, nose; then port
JOINTS=(340.,587.,751.,975.,TOTAL-975.,TOTAL-751.,TOTAL-587.)
SCARFS=((58.,-1),(TOTAL-305.,1))      # (s, direction of the end along s)
RADII=[1,1,.9,.9,.5,.4,.25,.25,.6,.8,.8,.25,.25,.5]

def ramp(q):return float(np.clip(q,0.,1.))

def survey(kind):
    """foils.rails rows, unchanged, plus a last column: 1 is the full
    section, less squeezes it onto the hull (the sloped ends)."""
    slim=kind=='tern'
    rows=np.array([
    [0,  165,376,   62,  28,   0.,      29],
    [29, 195,394,   89,   6,   0.,      33],
    [55, 220,402,   93,  -2,   .038,    49],
    [88, 253,405,   93,  -3,   .038,    49],
    [282,447,393,   92,  -3,   .069,    49],
    [340,505,387,   92,  -3,   .089,    49],
    [405,570,376,   78,  -8,   .094,    49],
    [506,671,359,   71, -13,   .117,    49],
    [587,752,348,   54, -16,   .127,    49],
    [660,825,330,   44, -19,   .19,     49],
    [721,886,310,   52, -24,   .28,     49],
    [782,943,283,   61, -28,   .48,     49],
    [880,1017,228,  62, -40,   .58,     58],
    [960,1081,167,  63, -50,   .795,    63],
    [991,1098,143,  64, -54,   .91,     69],
    [1021,1104,116, 64, -57,   1.,      73],
    [1137,1104,0,   64, -57,   1.,      73]],float)
    if slim:
        rows[:,2]-=np.array([0,5,7,8,8,8,6,5,4,3,3,1,0,0,0,0,0])
        rows[10:,1]-=[2,5,9,13,14,15,15]
        rows[:,3]-=[0,6,9,9,8,8,6,4,4,2,4,7,9,11,12,13,13]
        rows[:,4]+=[0,2,4,5,5,5,4,3,2,2,3,4,6,8,8,9,9]
        rows[7:,1:6]=np.array([
            [671,349,65,-10,.117],[752,337,56,-14,.125],
            [825,322.5,47,-16,.143],[898,303,54,-18,.163],
            [923,294,59,-22,.36],[994,231,56,-31,.49],
            [1063,169,49,-38,.49],[1081,152,46,-41,.74],
            [1082,130,46,-41,1.],[1082,0,46,-41,1.]])
    left=np.vstack([[[251,416,354,60,27,.033,22],
                      [262,427,372,62,17,.048,32],
                      [297,462,384,76,2,.072,50]],rows[5:]])
    nose=rows[-1,1]
    rows=np.vstack([rows,np.array([[TOTAL-s,x,-y,z,b,2-u,v]for s,x,y,z,b,u,v in left[-2::-1]])])
    rows=np.column_stack([rows,np.ones(len(rows))])
    # Sloped ends. Starboard: the old end section moves 10 along, the tip is squeezed.
    full=rows[0]+(rows[1]-rows[0])*10./29.
    tip=rows[0].copy();tip[3]-=3;tip[4]+=3;tip[7]=.12
    rows=np.vstack([tip,full,rows[1:]])
    rows[-1,3]-=3;rows[-1,4]+=3;rows[-1,7]=.12     # port: slope between the last two survey rows
    return rows,nose,slim

def blend(s):return ramp((min(s,TOTAL-s)-649.)/300.)

def lines(s,z,b,slim):
    """Upper and lower fold of the face."""
    a=blend(s)
    if not slim:b=b-a*6
    z1=z-(10+6*a);z2=z1-min((z1-b)*.47,22.+a*5)
    return z1,z2,b

def section(s,z,b,v,slim):
    """(inward from the plan line, height), from the hull over the top,
    down the face, under the shoe, back along the foot."""
    z1,z2,b=lines(s,z,b,slim)
    w=min(8.,.3*v)
    return [(v,max(z-21,b+1)),(v-2,max(z-8,b+3)),(.54*v,z+.4),(9,z+1),(2,z-5),
            (0,z1),(0,z2),(RETURN,z2),(5,z2-6),(11,max(b+.8,min(b+10,z2-7.5))),(.59*v,b),
            (v-w,b+2.6),(v-w,b+3.8),(v,b+4.4)]

def coats(slim,casting):
    shoe='rim' if casting else 'deep'
    return ['primer']*4+(['web','rim'] if slim else ['primer','primer'])+['rim']+[shoe]*4+['rim','rim','web']

class Track:
    def __init__(self,kind,form=None):
        table=survey(kind)
        rows,self.nose,self.slim=form(table) if form else table
        self.st=corner(rows,3.1 if self.slim else 13)
        d=np.linalg.norm(np.diff(self.st[:,1:3],axis=0),axis=1)
        self.L=np.r_[0,np.cumsum(d)]
    def length(self,s):return float(np.interp(s,self.st[:,0],self.L))
    def row(self,L):return np.array([np.interp(L,self.L,c) for c in self.st.T])
    def frame(self,L,toward=None):
        """Origin on the plan line at height 0. Local x along the strake,
        y up, z out of the face. Returns the transform, the row and the sign
        of local x against increasing length."""
        r=self.row(L);a=self.row(max(L-1.5,0));c=self.row(min(L+1.5,self.L[-1]))
        t=unit(np.array([c[1]-a[1],c[2]-a[2],0.]));out=np.array([np.sin(np.pi*r[5]*.5),np.cos(np.pi*r[5]*.5),0.])
        n=np.array([t[1],-t[0],0.]);sign=1.
        if n@out<0:t=-t;n=-n;sign=-1.
        return align([r[1],r[2],0.],t,[0,0,1.],n),r,sign
    def sections(self):
        out=[]
        for s,x,y,z,b,u,v,k in self.st:
            dx=np.sin(np.pi*u*.5);dy=np.cos(np.pi*u*.5)
            out.append([(x-dx*(v-(v-q)*k),y-dy*(v-(v-q)*k),j) for q,j in section(s,z,b,v,self.slim)])
        return out

def pieces(kind,form=None):
    """Where the joints are, for the check and the hand-over."""
    k=Track(kind,form)
    return k,[k.length(s) for s in JOINTS],[(k.length(s),e) for s,e in SCARFS]

def rails(kind,form=None):
    k,joints,scarfs=pieces(kind,form);slim=k.slim
    d=D('Rocker')
    sections=k.sections()
    m=d.stamp(loft('Lower',sections,coats(slim,False),rad=RADII))
    cast=d.stamp(loft('EndCasting',sections,coats(slim,True),rad=RADII))
    # End castings and the tongue of the shoe let into them.
    ends=None
    for L,way in scarfs:
        A,r,sign=k.frame(L)
        far=k.row(L+way*TONGUE[0])
        za=lines(r[0],r[3],r[4],slim)[1]+.2;zb=lines(far[0],far[3],far[4],slim)[1]+.2
        g=sign*way
        region=poly([(0,300),(0,za),(g*TONGUE[0],zb),(g*TONGUE[1],zb-TONGUE[2]),(g*TONGUE[1],-200),(g*170,-200),(g*170,300)])
        piece=cast^d.die(A(prism(region,-110,30)),'well')
        ends=piece if ends is None else ends+piece
        m-=d.die(A(prism(region.offset(GAP,mf.JoinType.Miter),-110,30)),'well')
    # Through joints.
    for L in joints:
        A,r,_=k.frame(L)
        m-=d.die(A(prism(rect(-GAP/2,-200,GAP/2,300),-110,30)),'well')
    # Bolts: two in the face and one up through the foot, 9 cm either side of a joint.
    marks=[L+o for L in joints for o in (-9.,9.)]+[L+o for L,way in scarfs for o in (-9.*way,(TONGUE[1]+10.)*way)]
    holes=[]
    for L in marks:
        A,r,_=k.frame(L);s,x,y,z,b,u,v,_k=r
        z1,z2,b=lines(s,z,b,slim);h=z1-z2
        for zc in ([(z1+z2)/2-h*.27,(z1+z2)/2+h*.27] if h>15 else [(z1+z2)/2]):
            holes.append(A(prism(disc(0,zc,1.55,20),-.7,3.)))
            d.land(A(prism(disc(0,zc,1.05,6),-1.6,-.15)),'rail')
        w=min(8.,.3*v);q=v-w/2
        B=align([x-np.sin(np.pi*u*.5)*q,y-np.cos(np.pi*u*.5)*q,b+4.1],[1,0,0],[0,-1,0],[0,0,-1])
        d.land(B(prism(disc(0,0,1.05,6),-.8,.45)),'rail')
    for h in holes:
        h=d.die(h,'well');m-=h;ends-=h
    # Nose: lamp sockets and inspection lid exactly as installed.
    T=align([k.nose,0,0],[0,1,0],[0,0,1],[1,0,0])
    for sign in (-1,1):
        cut=rect(54,0,100,30,5)
        if sign<0:cut=cut.mirror([1,0])
        m=m-d.die(T(prism(cut,-16,4)),'deep')
        socket=inset(cut,1.9)
        inner=inset(socket,1.8)
        d.land(T(prism(socket-inner,-16,-2.1)),'rail')
        d.land(T(prism(inner,-16,-14)),'well')
        for j,r in [(70,10.15),(89.2,5.45)]:
            a=disc(sign*j,15,r)
            d.land(T(prism(a,-14,-12)),'deep')
            d.land(T(prism(a-inset(a,1.35),-12,-5.2)),'rail')
            d.land(T(prism(inset(a,1.38),-12,-10)),'window')
            d.land(T(prism(inset(a,1.57)-inset(a,2.05),-10,-9.3)),'bronze')
    m=panel_cut(m,d,T,rect(-43,0,43,30,6),('rim','deep'),latches=[(-35,22),(35,22),(-35,7),(35,7)],
          notch=rect(-13,7,13,22,3))
    d.land(T(prism(rect(-11,9,11,20,1),-4.5,-2.5)),'deep')
    d.land(ends)
    d.land(m)
    return d.result()

if __name__=='__main__':
    for kind in ('tern','kite'):
        s=rails(kind);print(kind,s.name,len(s.idx),s.slots,s.p.min(0).round(1),s.p.max(0).round(1))
