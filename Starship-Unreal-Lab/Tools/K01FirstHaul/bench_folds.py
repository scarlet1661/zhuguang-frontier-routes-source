"""Sheet returns and sockets at the maintenance wall. All dimensions in vessel cm."""
import numpy as np
import re

def loft(sections,closed=False):
    rings=np.array(sections,float)
    assert np.isfinite(rings).all()
    tri=[]
    for a,b in zip(rings,np.roll(rings,-1,axis=0)):
        if not closed and np.array_equal(b,rings[0]):break
        for j in range(len(a)):
            tri.extend(((a[j-1],a[j],b[j]),(b[j],b[j-1],a[j-1])))
    if not closed:
        for a in (rings[0,::-1],rings[-1]):
            for j in range(1,len(a)-1):tri.append((a[0],a[j],a[j+1]))
    return np.array(tri)

def square(y0,y1,z0,z1,r):
    return np.array([[y0+r,z0],[y1-r,z0],[y1,z0+r],[y1,z1-r],
        [y1-r,z1],[y0+r,z1],[y0,z1-r],[y0,z0+r]])

def leaf(t):
    # One pierced pressing: one continuous outer chamfer and a recessed grip.
    x,y,z=t.min((0,1));X,Y,Z=t.max((0,1))
    _,a,b=np.split(t,4)[2].min((0,1));_,A,B=np.split(t,4)[3].max((0,1))
    b=np.split(t,4)[2][:,:,2].max();B=np.split(t,4)[3][:,:,2].min()
    assert abs((A-a)-11)<.01 and abs((B-b)-6)<.01
    outer=square(y,Y,z,Z,1.03);inner=square(a,A,b,B,.62)
    land=square(y+.24,Y-.24,z+.24,Z-.24,.87)
    edge=square(a-.23,A+.23,b-.23,B+.23,.75)
    # Clockwise around the cross-section. All four corner quads remain
    # planar, even on the two ends where the handle is off centre.
    return loft([np.column_stack((np.full(8,u),p)) for u,p in
        [(x,outer),(X-.24,outer),(X,land),(X,edge),(X-.23,inner),(x,inner)]],True)

def strip(edges,left,right,r):
    # Each station gives both inner and outer points. Changing gauge at
    # the rolled heel avoids self-intersecting sharp mitres.
    rows=[]
    for a,b in edges:
        a,b=np.array(a),np.array(b)
        w=np.linalg.norm(b-a)
        sec=square(0,w,left,right,r)
        xy=a+(b-a)*(sec[:,0:1]/w)
        rows.append(np.column_stack((xy[:,0],sec[:,1],xy[:,1])))
    return loft(rows)

def tube(path,axis,r,sides):
    ang=np.linspace(0,2*np.pi,sides,endpoint=False)
    d=np.diff(path,axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True)
    ds=np.vstack((d[0],d[:-1]+d[1:],d[-1]));ds/=np.linalg.norm(ds,axis=1,keepdims=True)
    return loft([v+r*(np.cos(ang)[:,None]*axis+np.sin(ang)[:,None]*np.cross(axis,t))for v,t in zip(path,ds)])

def form(key,t):
    x,y,z=t.min((0,1));X,Y,Z=t.max((0,1))
    if re.fullmatch('locker door [12]',key):return leaf(t)
    if key.endswith('latch pan'):
        # The stamped cup is behind the aperture, not a solid block behind the paddle.
        p=square(y,Y,z,Z,.8);q=square(y+.32,Y-.32,z+.32,Z-.32,.57)
        return loft([np.column_stack((np.full(8,u),h)) for u,h in
                    [(x,p),(-940.,p),(-940.,q),(x+.18,q)]])
    if key=='work light cradle':
        return strip([[(x,Z),(-963.,Z)],[(x,130.75),(-963.,130.75)],
            [(x+.42,z+.42),(-962.8,130.14)],[(-962.38,z),(-962.38,130.)],[(X,z),(X,130.)]],y,Y,.15)
    if key=='test lead coil':
        # Close the cable into one bend. Segmented cylinders left two lids
        # on every joint, producing a jagged, self-intersecting terminal.
        angle=np.linspace(0,2*np.pi,16,endpoint=False)
        return loft([np.column_stack((-960.8+1.9*np.sin(angle),
               -62+(9.+1.9*np.cos(angle))*np.cos(theta),
               137+(9.+1.9*np.cos(angle))*np.sin(theta)))
               for theta in np.linspace(0,2*np.pi,64,endpoint=False)],True)
    if key=='lead saddle hook':
        # Inside the cable loop. Narrow enough to bear on the inside radius.
        return strip([[(x,Z),(-963.4,Z)],[(x,144.2),(-963.4,144.2)],
            [(x+.32,143.0),(-963.1,144.0)],[(-962.7,142.66),(-962.7,143.99)],
            [(-958.7,142.66),(-958.7,143.99)],[(-957.75,143.1),(-958.38,144.05)],
            [(X,144.25),(-958.3,144.25)],[(X,149),(-958.3,149)]],-62.38,-61.62,.105)
    if re.fullmatch('case strap 0[12]',key):
        return strip([[(x,Z),(x,146.)],[(-946.7,Z),(-946.7,146.)],
            [(-945.6,146.57),(-946.,146.)],[(X,145.6),(-946.,145.6)],[(X,z),(-946.,z)]],y,Y,.12)
    if key=='rail feed conduit':
        a=np.linspace(np.pi,1.5*np.pi,13)
        return tube([[-965.1,-92.6,180.]]+[[-965.1,-90.65+1.95*np.cos(u),105.45+1.95*np.sin(u)]for u in a]+[[-965.1,-90,103.5]],[1,0,0],.8,16)
    if re.fullmatch('canister [123] clamp',key):
        # The steel band meets each upright at X=-956 and bears against
        # the 7 cm vessel. One continuous cross section around the bottle.
        c=(y+Y)/2
        a=np.linspace(-np.pi/2,np.pi/2,43)
        return tube([[-956,c-7.71,181.5]]+[[-955+7.71*np.cos(u),c+7.71*np.sin(u),181.5]for u in a]+[[-956,c+7.71,181.5]],[0,0,1],.7,12)
    if re.fullmatch('canister [123] saddle',key):
        # The rubber layer finishes on the rear tangent, not inside the can.
        t[:,:,0]=x+(t[:,:,0]-x)*(-961.894-x)/(X-x)
    return t
