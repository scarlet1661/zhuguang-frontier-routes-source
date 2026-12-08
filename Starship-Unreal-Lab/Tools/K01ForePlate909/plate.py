"""One tapered contact plate. Only the wells in its upper casting follow the folded hardware."""
import sys,json
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent))
from K01ForeFoot908 import assembly as prior

OUT=prior.OUT.parent/HERE.name
BOTTOM=-11.5
NOMINAL=9.8
STOCK=1.5


def perimeter(xmin,xmax,inner_toe,inner_heel,outer,corner):
    # Right trapezoid in plan. The outboard edge follows the main ankle bearing;
    # the inboard diagonal opens towards the offset drag-stay bearing.
    slope=(inner_heel-inner_toe)/(xmax-xmin)
    return np.array([(xmin+corner,inner_toe+slope*corner),
                     (xmax-corner,inner_heel-slope*corner),(xmax,inner_heel+corner),
                     (xmax,outer-corner),(xmax-corner,outer),(xmin+corner,outer),
                     (xmin,outer-corner),(xmin,inner_toe+corner)])


def casting():
    p=prior.base.Piece()
    def ramp(distance,width):
        a=max(0.,min(1.,distance/width))
        return a*a*(3.-2.*a)
    def height(x,y):
        # Straight die faces, dimensioned against the folded-link survey.
        # Two flat pockets are easier to manufacture than following every
        # individual edge sampled in the moving arms' underside.
        deck=3.52
        toe=deck+(NOMINAL-deck)*ramp(-34.5-x,4.8)
        heel=deck+2.20*ramp(x-36.,6.)
        stay_seat=deck+1.03*ramp(169.-y,3.)
        rib=deck+3.28*min(ramp(y-161.9,2.8),ramp(168.8-y,3.4))
        rim=deck+4.05*ramp(y-217.25,.93)
        h=max(toe,heel,stay_seat,rib,rim)
        # Leave the running strips proud of the deck and preserve both pin bores.
        for rail in (184.65,199.35):
            dist=max(10-x,x-38,abs(y-rail)-3.3,0)
            h=min(h,3.52+dist*1.5)
        h=min(h,7.8+max(0,abs(x+30)-3)*1.4,7.8+max(0,abs(x-40)-3)*1.4)
        return max(3.52,min(NOMINAL,h))
    # Rings share vertices from tread to draft to cap. Material changes once,
    # at the replaceable sole. Raked end faces also give a trapezoid in elevation.
    shapes=[(-45.9,46.,163.4,142.9,217.85,3.15),(-46.6,46.55,162.7,142.15,218.42,3.05),
            (-46.6,46.55,162.7,142.15,218.42,3.05),(-46.45,46.45,162.78,142.22,218.38,3.15),
            (-42.6,43.9,163.7,143.15,218.28,3.6),(-42.12,43.42,163.97,143.38,218.20,3.65)]
    polys=[perimeter(*s) for s in shapes]
    def deck(poly):
        xs=np.r_[np.linspace(poly[6,0],poly[0,0],5)[:-1],
                 np.linspace(poly[0,0],poly[1,0],82)[:-1],np.linspace(poly[1,0],poly[2,0],5)]
        lo=np.interp(xs,poly[[7,0,1,2],0],poly[[7,0,1,2],1])
        hi=np.interp(xs,poly[[6,5,4,3],0],poly[[6,5,4,3],1])
        yy=lo[:,None]+(hi-lo)[:,None]*np.linspace(0,1,69)
        return np.stack((np.broadcast_to(xs[:,None],yy.shape),yy),axis=-1)
    def boundary(grid):
        return np.concatenate((grid[:,0],grid[-1,1:],grid[-2::-1,-1],grid[0,-2:0:-1]))
    grid=deck(polys[-1])
    loops=[boundary(deck(poly)) for poly in polys]
    cap=loops[-1];heights=np.array([height(x,y) for x,y in cap])
    rings=[]
    for xy,z in zip(loops,[0.,.48,1.28,1.48,heights-.40,heights]):
        rings.append(np.column_stack((xy,np.broadcast_to(BOTTOM+z,len(xy)))))
    for i,(a,b) in enumerate(zip(rings,rings[1:])):prior.base.old.band(p,a,b,3 if i<2 else 1)
    # Flat bottom fan with a shared internal centre keeps the ground datum exact.
    for i in range(len(cap)):p.poly([rings[0][(i+1)%len(cap)],rings[0][i],[0,181,BOTTOM]],3)
    zz=np.array([[BOTTOM+height(x,y) for x,y in column] for column in grid])
    top=np.dstack((grid,zz))
    for i in range(len(top)-1):
        for j in range(len(top[0])-1):
            p.poly([top[i,j],top[i+1,j],top[i+1,j+1],top[i,j+1]],1)
    return simplify(p)


def simplify(piece):
    import bmesh
    bm=bmesh.new()
    points,idx=np.unique(np.asarray(piece.tris).reshape(-1,3).round(6),axis=0,return_inverse=True)
    vs=[bm.verts.new(p) for p in points]
    for face,slot in zip(idx.reshape(-1,3),piece.mat):
        bm.faces.new([vs[i] for i in face]).material_index=int(slot)
    bm.normal_update()
    bmesh.ops.dissolve_limit(bm,angle_limit=.002,verts=list(bm.verts),edges=list(bm.edges),delimit={'MATERIAL'})
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges)
    tris=np.array([[tuple(v.co) for v in f.verts] for f in bm.faces])
    slots=np.array([f.material_index for f in bm.faces]);bm.free()
    return tris,slots


def build():
    old=np.load(prior.OUT/'author.npz')
    g={k:(old[k],old[k+'_slots']) for k in old.files if not k.endswith('_slots')}
    # Restore only the fixed clevises, pins and runners from the source shoe.
    # Their ordering is checked against the exact two original slab layers.
    src,sm=prior.base.build()['Shoe'];original=prior.base.Piece()
    prior.base.shoe_layer(original,[(-11.5,43.8,34.35,5.8),(-10.8,44.55,34.9,5.4),(-10.12,44.65,35.,5.3)],3)
    prior.base.shoe_layer(original,[(-10.12,44.65,35.,5.3),(-9.55,44.85,35.1,5.3),(-8.45,44.55,34.85,5.1),(-7.98,43.1,33.55,5.05)],2)
    n=len(original.tris);assert np.array_equal(src[:n],original.tris)
    t,m=casting()
    # Add solid metal beneath both pockets. Move the thin tread together with
    # its lower shoulder so it keeps its own manufactured thickness.
    t[:,:,2]-=STOCK*np.clip((-8.6-t[:,:,2])/1.42,0.,1.)
    g['Shoe']=(np.concatenate([t,src[n:]]),np.r_[m,sm[n:]])
    return g,t


def motion(land):
    pose=prior.motion(land)
    deck=prior.base.old.phase(land,.74,1.)*STOCK
    if deck==0.:return pose
    foot=pose['Shoe'][1].copy();foot[2]+=deck
    pose['Shoe']=(np.eye(3),foot)
    ankle=foot[[0,2]]+[prior.base.ANKLE,0.]
    heel=foot[[0,2]]+[prior.base.HEEL,0.]
    for sleeve,slider,end in [('Box','Fork',ankle),('Brace','BraceSlide',heel)]:
        root=pose[sleeve][1][[0,2]]
        r,loc=prior.base.frame(root,end)
        pose[sleeve]=r,loc
        pose[slider]=r,np.array([end[0],0.,end[1]])
    top=(pose['Fork'][0]@[-32.,0.,0.]+pose['Fork'][1])[[0,2]]
    rail_z=foot[2]-3.9
    slide=np.array([top[0]+np.sqrt(32.5**2-(top[1]-rail_z)**2),rail_z])
    pose['Rocker']=prior.base.frame(top,slide)
    pose['SlideBlock']=np.eye(3),np.array([slide[0],0.,slide[1]])
    return pose

if __name__=='__main__':
    from K01ForeFootYoke903 import check
    g,t=build()
    check.main(lambda:g,motion,OUT)
    np.savez_compressed(OUT/'plate.npz',Shoe=g['Shoe'][0],Shoe_slots=g['Shoe'][1],casting=t)
    expected={}
    for i in range(201):
        expected[str(i)]={k:dict(loc=p.tolist(),forward=r[:,0].tolist(),up=r[:,2].tolist()) for k,(r,p) in motion(i/200).items()}
    (OUT/'expected-poses.json').write_text(json.dumps(expected))
