"""The two doors between cargo deck and landing. Same hinge pins and press pattern
as Belly966. All dimensions in ship cm here. One return around each full skin.
"""
import sys, math, hashlib
import numpy as np
from boarding_press import mesh, upright, g, area
from kiln import HERE, OUT, load, digest, issue

# Stations taken across the original seal (690,693,705,707) with the covers
# shut. The two leaves have different hinge heights and open in sequence.
EXTENT=np.array([-149.,-111.,-.4,111.,149.])
FWD='SM_Skirt_Forward'
AFT='SM_Skirt_Aft'
ASSETS=(FWD,AFT)
def identity():
    return {f:digest(HERE/f) for f in ('valance.py','boarding_press.py','locks_import.py','kiln.py','lookout.py')}

def soft(t):
    x=np.clip(t,0.,1.)
    return x*x*(3.-2.*x)

def hinge(aft):
    return np.array([0.,220.,-77.5 if aft else -70.5])

def turn(degrees):
    c,s=np.cos(np.deg2rad(degrees)),np.sin(np.deg2rad(degrees))
    return np.array([[1,0,0],[0,c,-s],[0,s,c]])

def section(x,travel):
    at=lambda row:np.interp(x,EXTENT,row)
    # Inboard seal, break at stringer, outer coaming. The outer foot of the
    # forward door also closes the short exposed side of the sill.
    z0=at([-74.92,-72.,-68.51,-65.,-65.])
    knee=at([294.9,279.9,263.46,246.3,244.8])
    end=at([433.66,411.3,390.09,365.,363.48])
    heel=at([-28.2,-25.4,-20.51,-17.,-18.2])
    # The wide end has 4cm more metal. Taper the rolled return, including
    # the cropped rear heel. Full height only inside the forward recess.
    back=soft((-x-105.)/6.)
    front=soft((x-110.98)/1.05)
    lip=back*3.35+front*1.42
    rise=4.40*back+13.1*front
    pin=min(abs(abs(x)-22.),abs(abs(x)-130.))
    relief=2.00*soft((5.25-pin)/.95)+3.39*soft((3.35-abs(abs(x)-111.))/.98)
    ys=[220.1+relief+travel,knee-1.2,knee+.45,knee+1.98,knee+3.6]
    zz=[z0,z0,z0+.068,z0+.298,z0+.706]
    # Project both swages from the free edge, closing the die progressively
    # before the seam and the side frame. Do not bolt separate strips on top.
    die=soft((abs(x)-8.)/16.)*soft((103.-abs(x))/14.)
    for centre in (81.,37.):
        for a in (-1.,-.79,-.53,-.27,0.,.27,.53,.79,1.):
            y=end-centre+(2.+3.8*die)*a
            ys.append(y)
            zz.append(z0+.706+(y-knee-3.6)*(heel-z0-.706)/(end-knee-3.6)-die*1.05*(1.+math.cos(math.pi*a)))
    for d in (8.,6.35,5.3,4.15,3.,1.85,1.34):
        ys.append(end-d)
        zz.append(heel-d*(heel-z0-.706)/(end-knee-3.6)-.51*soft((abs(x)-.8)/4.2)*(1+math.cos(math.pi*min(1,abs(d-3.)/3.35))))
    # Turn through a short swept bend with a constant radial wall where the
    # section stands up. A vertical offset alone collapses sheet at that bend.
    t=soft(front+back)
    for a,b in ((.18,.04),(.36,.17),(.56,.35),(.76,.69),(1.,1.)):
        ys.append(end-1.22+(1.22+lip)*a)
        zz.append(heel-.47+.47*a+rise*b)
    curve=np.column_stack([ys,zz])
    assert np.all(np.diff(curve[:,0])>0)
    tangent=np.gradient(curve,axis=0)
    tangent/=np.linalg.norm(tangent,axis=1,keepdims=True)
    normal=tangent[:,::-1]*[-1,1]
    # Offset the shallow swages in the pressing direction. A normal offset
    # at their inside bend can fold a one-centimetre blank back over itself.
    normal[:-4]=[0.,1.]
    normal[-4:]=normal[-4:]*t+np.array([0.,1.])*(1.-t)
    curve[-1]-=travel*tangent[-1]
    return curve,normal

def blank(aft):
    # Rounded exposed edges turn over onto the inside. Both skins are cut
    # in one tool so every corner, including the relief at 111 cm, closes.
    stops=[5.,8.,13.,16.6,17.7,26.3,27.4,89.,92.,96.,100.,103.,105.,107.,108.7,109.,110.98,111.3,111.75,112.03,113.3,114.6,124.6,125.7,134.3,135.4,139.]
    lo,hi=(-148.42,-.82) if aft else (.02,145.64)
    grid=[lo]+sorted([-v for v in stops] if aft else stops)+[hi]
    def sheet(inset,depth):
        rows=[]
        for x in grid:
            x=x+inset*(int(x==lo)-int(x==hi))
            p,n=section(x,inset)
            p=p-n*depth
            rows.append(np.column_stack([np.full(len(p),x),p]))
        return np.array(rows)
    # Distinguishable limbs in side light even without a double-sided shader.
    # One cm wall. Rounded edges are confined to the outer contour.
    layers=[sheet(i,d) for i,d in ((.235,.00),(.067,.067),(0,.235),(0,.805),(.067,.973),(.235,1.04))]
    out=[]
    def quad(a,b,c,d):
        out.extend(([a,b,c],[a,c,d]))
    def edge(p):
        return np.concatenate([p[:,0],p[-1,1:],p[-2::-1,-1],p[0,-2:0:-1]])
    for p in [layers[0],layers[-1]]:
        for a,b in zip(p,p[1:]):
            for j in range(len(a)-1):
                quad(a[j],b[j],b[j+1],a[j+1])
    for a,b in zip(layers,layers[1:]):
        p,q=edge(a),edge(b)
        for j in range(len(p)):quad(p[j-1],p[j],q[j],q[j-1])
    tri,count,flat,twin=upright(np.array(out))
    assert count==1 and flat==twin==0
    return tri

def placed(aft, extension):
    p=hinge(aft)
    a=-34.*soft((extension-(.035 if aft else 0.))/.065)
    return (blank(aft)-p)@turn(a).T+p

def packet():
    slot='mat_0040'
    out=g.File([dict(name=slot,pbrMetallicRoughness=dict(baseColorFactor=[.08,.12,.14,1],metallicFactor=.33,roughnessFactor=.42))])
    plan={};stats={}
    for aft,key in enumerate(ASSETS):
        tri=placed(aft,1.)-hinge(aft)
        v,i=mesh(tri)
        out.attach(key,mesh=out.mesh(key,[(0,v,i)]))
        plan[key]=dict(bounds=[tri.min((0,1)).tolist(),tri.max((0,1)).tolist()],materials=[slot],triangles=len(tri))
        stats[key]=dict(litSides=2,volumeCm3=float((area(tri)*tri[:,0]).sum()/6),hingeCm=hinge(aft).tolist())
    return out.bytes(),plan,stats

def cook():
    before=identity()
    data,plan,stats=packet()
    sha=hashlib.sha256(data).hexdigest()
    def setup(host):
        (host/'wharf.glb').write_bytes(data)
        (host/'wharf.json').write_text(g.js(plan),'utf8')
        task=host/'valance_panel.py'
        s=(HERE/'locks_import.py').read_text('utf-8')
        assert s.count('/Game/FirstHaulLocks')==1
        task.write_text(s.replace('/Game/FirstHaulLocks','/Game/FirstHaulSkirt'),'utf8')
        return task
    mark='apronleaf-'+sha[:12]
    assert before==identity()
    issue(mark,976,'FirstHaulSkirt','FIRST_HAUL_LOCKS',identity,setup,tuple(plan),dict(assets=plan,glb=sha,sections=stats))
    receipt=load(OUT/mark/'receipt.json')
    assert receipt['inputs']==before and receipt['glb']==sha and receipt['assets']==plan
    g.write(OUT/'valance-current.json',g.js(dict(key=mark,glb=sha,assets=plan)))
    print(mark,len(plan),sum(x['triangles']for x in plan.values()))

if __name__=='__main__':
    if sys.argv[1:]==['cook']:cook()
    else:print(packet()[2])
